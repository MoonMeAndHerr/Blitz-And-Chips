"""Russian Roulette — High-Tension Retro Arcade Revolver Duel."""

import math
import random
import sys
from pathlib import Path
import pygame

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import audio
from core.paths import game_asset
from core.retro_ui import (
    BG_PANEL,
    BG_PANEL_DARK,
    BG_VOID,
    CYAN,
    DARK_SLATE,
    GOLD,
    GREEN,
    ORANGE,
    RED,
    SLATE,
    WHITE,
    ParticleSystem,
    RetroButton,
    apply_crt_overlay,
    draw_footer_hint,
    draw_hud_bar,
    draw_panel,
    draw_retro_text,
    get_font,
    scale_color,
)


def _draw_revolver_cylinder(surface, cx: int, cy: int, radius: int, max_chambers: int, fired_count: int, rot_deg: float):
    """Draw a large animated retro revolver cylinder showing spent & live chambers."""
    # Outer metallic glow & casing
    pygame.draw.circle(surface, (42, 18, 22), (cx, cy), radius + 12)
    pygame.draw.circle(surface, (62, 66, 82), (cx, cy), radius)
    pygame.draw.circle(surface, (110, 118, 142), (cx, cy), radius, 3)
    pygame.draw.circle(surface, (36, 38, 50), (cx, cy), radius - 8, 2)

    # Top firing-pin pointer arrow
    pygame.draw.polygon(
        surface,
        GOLD,
        [(cx, cy - radius - 2), (cx - 10, cy - radius - 18), (cx + 10, cy - radius - 18)],
    )

    orbit = radius * 0.56
    ch_r = max(12, int(radius * (0.22 if max_chambers <= 6 else 0.17)))

    for i in range(max_chambers):
        # Chamber 0 starts at top (-90 deg)
        angle = math.radians(-90 + i * (360.0 / max_chambers) - rot_deg)
        px = cx + int(math.cos(angle) * orbit)
        py = cy + int(math.sin(angle) * orbit)

        spent = i < fired_count
        is_current = i == fired_count
        if spent:
            fill = (35, 16, 20)
            ring = RED
        elif is_current:
            fill = (24, 24, 34)
            ring = GOLD
        else:
            fill = (16, 18, 26)
            ring = SLATE

        pygame.draw.circle(surface, fill, (px, py), ch_r)
        pygame.draw.circle(surface, ring, (px, py), ch_r, 3 if is_current else 2)
        if spent:
            # Cross out spent blank chamber
            d = ch_r // 2
            pygame.draw.line(surface, RED, (px - d, py - d), (px + d, py + d), 2)
            pygame.draw.line(surface, RED, (px + d, py - d), (px - d, py + d), 2)

    # Center axle bolt
    pygame.draw.circle(surface, (30, 32, 44), (cx, cy), 14)
    pygame.draw.circle(surface, SLATE, (cx, cy), 14, 2)
    pygame.draw.circle(surface, GOLD, (cx, cy), 4)


def start_roulette(screen, is_muted, players, p1_name="Player 1", p2_name="Player 2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    # Silence arcade background music for suspense
    music = audio.GameMusicSession(is_muted, silence=True)
    music.start()

    blank_sfx = audio.load_sound(game_asset("russian_roulette", "blank.wav"), 0.75)
    bang_sfx = audio.load_sound(game_asset("russian_roulette", "gunshot.wav"), 0.85)
    game_over_music = audio.load_sound(game_asset("russian_roulette", "game_over.wav"), 0.55)

    title_font = get_font(56, bold=True)
    font = get_font(36, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=False)

    cx = WIDTH // 2
    btn_4 = RetroButton(cx - 260, 340, 140, 86, "4", RED, (42, 14, 18), get_font(44))
    btn_6 = RetroButton(cx - 70, 340, 140, 86, "6", GOLD, (42, 30, 14), get_font(44))
    btn_8 = RetroButton(cx + 120, 340, 140, 86, "8", ORANGE, (42, 22, 14), get_font(44))

    heads_btn = RetroButton(cx - 230, 360, 200, 80, "HEADS", GOLD, (38, 30, 14), font)
    tails_btn = RetroButton(cx + 30, 360, 200, 80, "TAILS", CYAN, (14, 30, 40), font)

    do_or_die_btn = RetroButton(cx - 190, HEIGHT - 146, 380, 68, "PULL THE TRIGGER", RED, (56, 14, 18), font)

    shoot_self_btn = RetroButton(cx - 265, HEIGHT - 150, 240, 74, "SHOOT SELF", GOLD, (38, 30, 16), small_font)
    shoot_enemy_btn = RetroButton(cx + 25, HEIGHT - 150, 240, 74, "SHOOT ENEMY", RED, (52, 14, 18), small_font)

    game_state = "CHAMBER_SELECT"
    max_chambers = 6
    bullet_chamber = 1
    current_chamber = 1
    current_turn = 1
    coin_message = ""
    message = ""
    winner = ""
    ai_timer = 0
    ai_is_thinking = False

    # Visual polish timers
    frame_count = 0
    cylinder_angle = 0.0
    target_angle = 0.0
    flash_timer = 0
    flash_color = WHITE
    shake = 0
    particles = ParticleSystem()

    def stop_game_over_audio():
        if game_over_music:
            try:
                game_over_music.stop()
            except Exception:
                pass

    def fire_gun(target):
        nonlocal current_chamber, current_turn, game_state, message, winner, ai_is_thinking
        nonlocal target_angle, flash_timer, flash_color, shake

        is_bullet = current_chamber == bullet_chamber
        shooter = p1_name if current_turn == 1 else (p2_name if players == 2 else "AI")
        enemy = (p2_name if players == 2 else "AI") if current_turn == 1 else p1_name

        if is_bullet:
            if bang_sfx and not is_muted:
                bang_sfx.play()
            else:
                audio.play_sfx("hit", is_muted)

            flash_timer = 22
            flash_color = RED
            shake = 18
            particles.emit(cx, 310, RED, count=42, speed=9.0, life=36, size=6)
            particles.emit(cx, 310, GOLD, count=24, speed=7.0, life=28, size=5)

            if target == "SELF":
                message = f"BANG! {shooter.upper()} SHOT THEMSELVES!" if shooter != "AI" else "BANG! AI SHOT ITSELF!"
                winner = f"{enemy.upper()} SURVIVES & WINS!"
            else:
                message = f"BANG! {shooter.upper()} ELIMINATED {enemy.upper()}!"
                winner = f"{shooter.upper()} WINS THE DUEL!"

            game_state = "GAME_OVER"
            if game_over_music and not is_muted:
                game_over_music.play(loops=-1)
        else:
            if blank_sfx and not is_muted:
                blank_sfx.play()
            else:
                audio.play_sfx("tick", is_muted)

            flash_timer = 8
            flash_color = GOLD
            current_chamber += 1
            target_angle = (current_chamber - 1) * (360.0 / max_chambers)

            if target == "SELF":
                message = "*CLICK* ... BLANK! EXTRA TURN GRANTED."
            else:
                message = "*CLICK* ... BLANK! TURN PASSED."
                current_turn = 2 if current_turn == 1 else 1

        ai_is_thinking = False

    try:
        while True:
            frame_count += 1
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        stop_game_over_audio()
                        return
                    if event.key == pygame.K_r and game_state == "GAME_OVER":
                        stop_game_over_audio()
                        game_state = "CHAMBER_SELECT"
                        cylinder_angle = 0.0
                        target_angle = 0.0

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if game_state == "CHAMBER_SELECT":
                        for btn, size in ((btn_4, 4), (btn_6, 6), (btn_8, 8)):
                            if btn.is_hovered:
                                audio.play_click(is_muted)
                                max_chambers = size
                                game_state = "COIN_TOSS"
                                break

                    elif game_state == "COIN_TOSS":
                        if heads_btn.is_hovered or tails_btn.is_hovered:
                            audio.play_click(is_muted)
                            choice = "HEADS" if heads_btn.is_hovered else "TAILS"
                            toss_result = random.choice(["HEADS", "TAILS"])
                            if choice == toss_result:
                                coin_message = f"COIN: {toss_result}! {p1_name.upper()} WINS TOSS — ENEMY GOES FIRST."
                                current_turn = 2
                            else:
                                coin_message = f"COIN: {toss_result}! {p1_name.upper()} LOSES TOSS — {p1_name.upper()} GOES FIRST."
                                current_turn = 1
                            bullet_chamber = random.randint(1, max_chambers)
                            current_chamber = 1
                            cylinder_angle = 0.0
                            target_angle = 0.0
                            game_state = "RULES"

                    elif game_state == "RULES":
                        if do_or_die_btn.is_hovered:
                            audio.play_click(is_muted)
                            game_state = "PLAYING"
                            message = "MAKE YOUR CHOICE."

                    elif game_state == "PLAYING" and not ai_is_thinking:
                        if not (players == 1 and current_turn == 2):
                            if shoot_self_btn.is_hovered:
                                fire_gun("SELF")
                            elif shoot_enemy_btn.is_hovered:
                                fire_gun("ENEMY")

            # AI thinking turn
            if game_state == "PLAYING" and players == 1 and current_turn == 2:
                if not ai_is_thinking:
                    ai_is_thinking = True
                    ai_timer = pygame.time.get_ticks()
                    message = "AI IS CALCULATING THE ODDS..."
                elif pygame.time.get_ticks() - ai_timer > 1700:
                    chambers_left = max_chambers - current_chamber + 1
                    ai_choice = "ENEMY" if chambers_left == 1 else random.choice(["SELF", "ENEMY"])
                    fire_gun(ai_choice)

            # Smooth cylinder rotation
            cylinder_angle += (target_angle - cylinder_angle) * 0.18
            if flash_timer > 0:
                flash_timer -= 1
            if shake > 0:
                shake -= 1

            # ================= DRAWING =================
            screen.fill((14, 7, 10))
            # Subtle crimson grid lines
            for gx in range(0, WIDTH, 64):
                pygame.draw.line(screen, (26, 12, 16), (gx, 0), (gx, HEIGHT), 1)
            for gy in range(0, HEIGHT, 64):
                pygame.draw.line(screen, (26, 12, 16), (0, gy), (WIDTH, gy), 1)

            draw_hud_bar(screen, 58, RED)
            draw_retro_text(screen, "RUSSIAN ROULETTE  //  HIGH-STAKES DUEL", small_font, RED, midleft=(26, 29))
            versus = f"{p1_name.upper()}  VS  {p2_name.upper() if players == 2 else 'AI'}"
            draw_retro_text(screen, versus, small_font, GOLD, midright=(WIDTH - 26, 29))

            ox = random.randint(-shake, shake) if shake > 0 else 0
            oy = random.randint(-shake, shake) if shake > 0 else 0

            if game_state == "CHAMBER_SELECT":
                panel = pygame.Rect(cx - 380, 120, 760, 420)
                draw_panel(screen, panel, bg_color=(20, 10, 14), border_color=RED, title="LOAD REVOLVER")
                draw_retro_text(screen, "SELECT CHAMBER SIZE", title_font, RED, center=(cx, 200), glow=True)
                draw_retro_text(screen, "1 LIVE ROUND HIDDEN AMONG EMPTY CHAMBERS", tiny_font, SLATE, center=(cx, 265))
                draw_retro_text(screen, "EXTREME (25%)", tiny_font, RED, center=(cx - 190, 452))
                draw_retro_text(screen, "CLASSIC (17%)", tiny_font, GOLD, center=(cx, 452))
                draw_retro_text(screen, "TENSE (13%)", tiny_font, ORANGE, center=(cx + 190, 452))
                for b in (btn_4, btn_6, btn_8):
                    if b.check_hover(mouse_pos):
                        audio.play_sfx("hover", is_muted)
                    b.draw(screen, frame_count)

            elif game_state == "COIN_TOSS":
                panel = pygame.Rect(cx - 380, 120, 760, 420)
                draw_panel(screen, panel, bg_color=(20, 12, 16), border_color=GOLD, title="FIRST TURN TOSS")
                draw_retro_text(screen, f"{p1_name.upper()}: CALL THE COIN", get_font(44), GOLD, center=(cx, 195), glow=True)
                draw_retro_text(
                    screen,
                    "WINNER OF THE COIN TOSS FORCES THE OPPONENT TO GO FIRST",
                    tiny_font,
                    SLATE,
                    center=(cx, 250),
                )
                # Animated spinning retro gold coin icon
                coin_w = max(8, int(abs(math.cos(frame_count * 0.08)) * 56))
                pygame.draw.ellipse(screen, GOLD, (cx - coin_w // 2, 278, coin_w, 56))
                pygame.draw.ellipse(screen, WHITE, (cx - coin_w // 2, 278, coin_w, 56), 2)

                for b in (heads_btn, tails_btn):
                    if b.check_hover(mouse_pos):
                        audio.play_sfx("hover", is_muted)
                    b.draw(screen, frame_count)

            elif game_state == "RULES":
                panel = pygame.Rect(cx - 420, 102, 840, 430)
                draw_panel(screen, panel, bg_color=(20, 10, 14), border_color=RED, title="DUEL BRIEFING")
                draw_retro_text(screen, "THE RULES OF SURVIVAL", get_font(44), RED, center=(cx, 164), glow=True)
                draw_retro_text(screen, coin_message, small_font, GOLD, center=(cx, 224))

                rules = [
                    (f"* 1 REVOLVER  |  {max_chambers} CHAMBERS  |  1 LIVE BULLET", WHITE),
                    ("* SHOOT SELF: IF BLANK, YOU KEEP THE TURN!", GREEN),
                    ("* SHOOT ENEMY: IF BLANK, TURN PASSES TO OPPONENT.", CYAN),
                    ("* IF THE LIVE CHAMBER FIRES ... GAME OVER.", RED),
                ]
                for i, (txt, col) in enumerate(rules):
                    draw_retro_text(screen, txt, small_font, col, center=(cx, 290 + i * 48))

                if do_or_die_btn.check_hover(mouse_pos):
                    audio.play_sfx("hover", is_muted)
                do_or_die_btn.draw(screen, frame_count)

            elif game_state == "PLAYING":
                turn_name = p1_name if current_turn == 1 else (p2_name if players == 2 else "AI")
                turn_col = CYAN if current_turn == 1 else RED
                draw_retro_text(
                    screen,
                    f"{turn_name.upper()}'S TURN",
                    title_font,
                    turn_col,
                    center=(cx + ox, 118 + oy),
                    glow=True,
                )

                # Live Chamber Cylinder & Odds
                chambers_left = max(1, max_chambers - current_chamber + 1)
                odds_pct = int(round(100.0 / chambers_left))
                _draw_revolver_cylinder(screen, cx + ox, 296 + oy, 108, max_chambers, current_chamber - 1, cylinder_angle)

                odds_box = pygame.Rect(cx - 210, 424, 420, 38)
                pygame.draw.rect(screen, BG_PANEL_DARK, odds_box, border_radius=6)
                pygame.draw.rect(screen, RED if odds_pct >= 50 else GOLD, odds_box, 1, border_radius=6)
                draw_retro_text(
                    screen,
                    f"CHAMBER {current_chamber}/{max_chambers}   |   LETHAL ODDS: {odds_pct}%",
                    tiny_font,
                    RED if odds_pct >= 50 else GOLD,
                    center=odds_box.center,
                )

                draw_retro_text(screen, message, get_font(28), WHITE, center=(cx + ox, 496 + oy))

                if not (players == 1 and current_turn == 2):
                    for b in (shoot_self_btn, shoot_enemy_btn):
                        if b.check_hover(mouse_pos):
                            audio.play_sfx("hover", is_muted)
                        b.draw(screen, frame_count)
                else:
                    dots = "." * ((frame_count // 18) % 4)
                    draw_retro_text(screen, f"AWAITING AI DECISION{dots}", small_font, ORANGE, center=(cx, HEIGHT - 115))

            elif game_state == "GAME_OVER":
                panel = pygame.Rect(cx - 420, 145, 840, 390)
                draw_panel(screen, panel, bg_color=(24, 10, 12), border_color=RED, title="DUEL CONCLUDED")
                draw_retro_text(screen, message, get_font(38), RED, center=(cx + ox, 240 + oy), glow=True)
                draw_retro_text(screen, winner, get_font(44), GOLD, center=(cx + ox, 322 + oy), glow=True)
                draw_retro_text(
                    screen,
                    f"BULLET WAS IN CHAMBER #{bullet_chamber} OF {max_chambers}",
                    small_font,
                    SLATE,
                    center=(cx, 392),
                )
                blink = (frame_count // 28) % 2 == 0
                draw_retro_text(
                    screen,
                    "PRESS [R] TO PLAY AGAIN   |   [ESC] FOR MENU",
                    small_font,
                    WHITE if blink else DARK_SLATE,
                    center=(cx, 472),
                )

            particles.update_and_draw(screen)

            if flash_timer > 0:
                fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                fl.fill((*flash_color, min(140, flash_timer * 7)))
                screen.blit(fl, (0, 0))

            draw_footer_hint(screen, "CLICK OPTIONS TO PLAY  |  [ESC] RETURN TO MENU")
            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        stop_game_over_audio()
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Russian Roulette — Blitz and Chips")
    start_roulette(scr, False, 1, "PLAYER 1", "AI")
    pygame.quit()

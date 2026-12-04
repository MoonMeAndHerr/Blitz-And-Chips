"""Axiom Realm — Pure Math TRUE/FALSE Energy Gate Flyer."""

import math
import random
import sys
from pathlib import Path
import pygame

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import audio
from core.retro_ui import (
    BG_VOID,
    CYAN,
    GOLD,
    GREEN,
    MAGENTA,
    PURPLE,
    RED,
    SLATE,
    WHITE,
    FloatingTextManager,
    ParticleSystem,
    RetroButton,
    RetroStarfield,
    apply_crt_overlay,
    blend_color,
    draw_footer_hint,
    draw_game_over_modal,
    draw_heart,
    draw_hud_bar,
    draw_panel,
    draw_retro_text,
    get_font,
    scale_color,
)

QUESTIONS = [
    {"q": "There are infinitely many prime numbers.", "ans": True},
    {"q": "Every continuous function is differentiable.", "ans": False},
    {"q": "The set of real numbers is countable.", "ans": False},
    {"q": "e^(i * pi) + 1 = 0", "ans": True},
    {"q": "The empty set is a subset of every set.", "ans": True},
    {"q": "A matrix with determinant 0 is invertible.", "ans": False},
    {"q": "The intersection of two open sets is always open.", "ans": True},
    {"q": "The union of infinitely many closed sets is always closed.", "ans": False},
    {"q": "Every positive integer is a sum of 4 squares.", "ans": True},
    {"q": "Pi is a rational number.", "ans": False},
    {"q": "Every vector space has a basis (assuming AC).", "ans": True},
    {"q": "1 is a prime number.", "ans": False},
    {"q": "The set of rational numbers is countable.", "ans": True},
    {"q": "Every differentiable function is continuous.", "ans": True},
    {"q": "Matrix multiplication is always commutative (AB = BA).", "ans": False},
    {"q": "The harmonic series 1 + 1/2 + 1/3 + ... converges.", "ans": False},
    {"q": "Every square matrix satisfies its own characteristic polynomial.", "ans": True},
    {"q": "Zero is an even integer.", "ans": True},
    {"q": "There exists a largest prime number.", "ans": False},
    {"q": "The square root of 2 is irrational.", "ans": True},
    {"q": "Every bounded sequence of real numbers converges.", "ans": False},
    {"q": "Two sets with a bijection between them have equal cardinality.", "ans": True},
]


def start_game(screen, is_muted):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    BG_COLOR = (12, 8, 22)
    hud_h = 58
    play_top = hud_h
    play_bottom = HEIGHT - 34
    mid_y = (play_top + play_bottom) // 2

    title_font = get_font(54, bold=True)
    math_font = get_font(30, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(17, bold=False)

    cx = WIDTH // 2
    start_btn = RetroButton(cx - 210, HEIGHT - 150, 420, 68, "ENTER AXIOM REALM", PURPLE, (30, 16, 48), get_font(28))

    starfield = RetroStarfield(WIDTH, HEIGHT, count=100, direction="left")
    particles = ParticleSystem()
    popups = FloatingTextManager()

    orb_x = 180
    orb_radius = 20
    orb_speed = 8.5
    wall_width = 48

    game_state = "INSTRUCTIONS"
    orb_y = float(mid_y)
    score = 0
    streak = 0
    lives = 3
    wall_speed = 5.6
    wall_x = float(WIDTH + 40)
    current_q = random.choice(QUESTIONS)
    last_q = current_q
    trail = []
    flash_timer = 0
    flash_color = GREEN
    frame_count = 0

    def next_question():
        nonlocal current_q, last_q, wall_x
        choices = [q for q in QUESTIONS if q is not last_q]
        current_q = random.choice(choices)
        last_q = current_q
        wall_x = float(WIDTH + 40)

    def reset_run():
        nonlocal orb_y, score, streak, lives, wall_speed, flash_timer
        orb_y = float(mid_y)
        score = 0
        streak = 0
        lives = 3
        wall_speed = 5.6
        flash_timer = 0
        trail.clear()
        next_question()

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
                        return None if game_state == "INSTRUCTIONS" else score
                    if game_state == "INSTRUCTIONS" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"
                    elif event.key == pygame.K_r and game_state == "GAME_OVER":
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if game_state == "INSTRUCTIONS" and start_btn.is_hovered:
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"

            if flash_timer > 0:
                flash_timer -= 1

            if game_state == "PLAYING":
                keys = pygame.key.get_pressed()
                if (keys[pygame.K_w] or keys[pygame.K_UP]) and orb_y - orb_radius > play_top + 6:
                    orb_y -= orb_speed
                if (keys[pygame.K_s] or keys[pygame.K_DOWN]) and orb_y + orb_radius < play_bottom - 6:
                    orb_y += orb_speed

                trail.append((orb_x, orb_y))
                if len(trail) > 18:
                    trail.pop(0)

                prev_x = wall_x
                wall_x -= wall_speed

                if wall_x <= orb_x < prev_x:
                    chose_true = orb_y < mid_y
                    if chose_true == current_q["ans"]:
                        score += 10
                        streak += 1
                        wall_speed = min(10.5, wall_speed + 0.22)
                        flash_color = GREEN
                        flash_timer = 10
                        audio.play_sfx("score", is_muted)
                        particles.emit(orb_x, orb_y, GREEN, count=20, speed=5.5, life=24)
                        popups.add("Q.E.D.! +10", orb_x + 50, orb_y - 24, GREEN, 24)
                    else:
                        lives -= 1
                        streak = 0
                        flash_color = RED
                        flash_timer = 14
                        audio.play_sfx("wrong", is_muted)
                        particles.emit(orb_x, orb_y, RED, count=24, speed=6.0, life=26)
                        correct_str = "TRUE" if current_q["ans"] else "FALSE"
                        popups.add(f"WRONG! IT WAS {correct_str}", orb_x + 110, orb_y - 24, RED, 22)

                    if lives <= 0:
                        game_state = "GAME_OVER"
                    else:
                        next_question()

            # ================= DRAWING =================
            screen.fill(BG_COLOR)
            if game_state == "INSTRUCTIONS":
                starfield.update_and_draw(screen, frame_count, speed_mult=0.7)
            draw_hud_bar(screen, hud_h, PURPLE)
            draw_retro_text(screen, "AXIOM REALM  //  PURE MATHEMATICS", small_font, PURPLE, midleft=(24, 29), glow=True)

            if game_state == "INSTRUCTIONS":
                panel = pygame.Rect(cx - 430, 108, 860, 410)
                draw_panel(screen, panel, bg_color=(18, 12, 32), border_color=PURPLE, title="THEOREM TRIALS")
                draw_retro_text(screen, "AXIOM REALM", title_font, PURPLE, center=(cx, 174), glow=True)
                rules = [
                    ("OBJECTIVE: PROVE OR REFUTE PURE MATHEMATICS STATEMENTS", WHITE),
                    ("1. READ THE THEOREM CARD AT THE TOP OF THE REALM.", GOLD),
                    ("2. FLY INTO THE UPPER [TRUE] ZONE OR LOWER [FALSE] ZONE.", GREEN),
                    ("3. PASS THROUGH THE APPROACHING ENERGY GATE TO SCORE +10!", CYAN),
                    ("CONTROLS: [W / S] OR [UP / DOWN] TO PILOT THE AXIOM ORB", SLATE),
                ]
                for i, (txt, col) in enumerate(rules):
                    draw_retro_text(screen, txt, tiny_font, col, center=(cx, 250 + i * 44))

                if start_btn.check_hover(mouse_pos):
                    audio.play_sfx("hover", is_muted)
                start_btn.draw(screen, frame_count)

            else:
                draw_retro_text(screen, f"THEOREMS PROVEN: {score}", small_font, GOLD, center=(cx - 50, 29))
                draw_retro_text(screen, f"STREAK: x{streak}", small_font, CYAN, center=(cx + 185, 29))
                for i in range(lives):
                    draw_heart(screen, WIDTH - 44 - i * 32, 29, size=11, color=PURPLE)

                # Subtle upper/lower zone tints & dashed horizon
                pygame.draw.rect(screen, (8, 22, 18), (0, play_top, WIDTH, mid_y - play_top))
                pygame.draw.rect(screen, (22, 10, 18), (0, mid_y, WIDTH, play_bottom - mid_y))
                starfield.update_and_draw(screen, frame_count, speed_mult=1.2)
                for dx in range(0, WIDTH, 28):
                    pygame.draw.line(screen, (95, 75, 145), (dx, mid_y), (dx + 14, mid_y), 2)

                # Side zone watermarks
                draw_retro_text(screen, "TRUE ZONE", small_font, (25, 85, 58), midleft=(26, (play_top + mid_y) // 2), shadow_offset=0)
                draw_retro_text(screen, "FALSE ZONE", small_font, (95, 28, 46), midleft=(26, (mid_y + play_bottom) // 2), shadow_offset=0)

                # Approaching TRUE / FALSE Energy Gates (fill first, neon border second!)
                wx = int(wall_x)
                top_gate = pygame.Rect(wx, play_top, wall_width, mid_y - play_top)
                bot_gate = pygame.Rect(wx, mid_y, wall_width, play_bottom - mid_y)
                pygame.draw.rect(screen, (14, 78, 48), top_gate)
                pygame.draw.rect(screen, GREEN, top_gate, 3)
                pygame.draw.rect(screen, (92, 18, 34), bot_gate)
                pygame.draw.rect(screen, RED, bot_gate, 3)

                draw_retro_text(screen, "TRUE", small_font, GREEN, midright=(wx - 12, top_gate.centery), glow=True)
                draw_retro_text(screen, "FALSE", small_font, RED, midright=(wx - 12, bot_gate.centery), glow=True)

                # Theorem Statement Card at top
                q_surf = math_font.render(current_q["q"], True, WHITE)
                card_w = max(560, q_surf.get_width() + 72)
                card = pygame.Rect(cx - card_w // 2, play_top + 14, card_w, 66)
                draw_panel(screen, card, bg_color=(14, 10, 28), border_color=PURPLE, corner_accents=True)
                draw_retro_text(screen, current_q["q"], math_font, WHITE, center=card.center)

                # Plasma Orb Trail
                for i, (tx, ty) in enumerate(trail):
                    ratio = (i + 1) / len(trail)
                    rad = max(3, int(orb_radius * ratio * 0.85))
                    tcol = blend_color(PURPLE, CYAN, ratio)
                    pygame.draw.circle(screen, scale_color(tcol, ratio * 0.65), (int(tx - (len(trail) - i) * 4), int(ty)), rad)

                # Axiom Orb with zone-aware outer halo
                halo_col = GREEN if orb_y < mid_y else RED
                pulse = int(abs(math.sin(frame_count * 0.16)) * 4)
                pygame.draw.circle(screen, scale_color(halo_col, 0.35), (orb_x, int(orb_y)), orb_radius + 8 + pulse)
                pygame.draw.circle(screen, PURPLE, (orb_x, int(orb_y)), orb_radius)
                pygame.draw.circle(screen, WHITE, (orb_x, int(orb_y)), orb_radius - 6)
                pygame.draw.circle(screen, halo_col, (orb_x, int(orb_y)), orb_radius, 2)

                particles.update_and_draw(screen)
                popups.update_and_draw(screen)

                if flash_timer > 0:
                    fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    fl.fill((*flash_color, min(90, flash_timer * 7)))
                    screen.blit(fl, (0, 0))

                if game_state == "GAME_OVER":
                    draw_game_over_modal(
                        screen,
                        "LOGIC PARADOX!",
                        [(f"THEOREMS PROVEN:  {score}", PURPLE)],
                        accent_color=RED,
                    )

            draw_footer_hint(screen, "[W / S] OR [UP / DOWN] FLY TRUE / FALSE  |  [ESC] MENU")
            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Axiom Realm — Blitz and Chips")
    start_game(scr, False)
    pygame.quit()

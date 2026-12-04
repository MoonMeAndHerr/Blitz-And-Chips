"""Compute Core — Computational Math Retro Mainframe Lane Catcher."""

import random
import sys
from pathlib import Path
import pygame

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import audio
from core.retro_ui import (
    BG_PANEL_DARK,
    CYAN,
    GOLD,
    GREEN,
    RED,
    SLATE,
    WHITE,
    FloatingTextManager,
    ParticleSystem,
    RetroButton,
    apply_crt_overlay,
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
    {"q": "Positive root of x^2 - 16 = 0", "c": "4", "w1": "8", "w2": "2"},
    {"q": "Derivative of x^3 at x = 2", "c": "12", "w1": "6", "w2": "8"},
    {"q": "Det of Matrix [[3, 1], [0, 2]]", "c": "6", "w1": "5", "w2": "3"},
    {"q": "Binary 1010 in Decimal", "c": "10", "w1": "12", "w2": "8"},
    {"q": "Integral of 2x dx from 0 to 2", "c": "4", "w1": "2", "w2": "8"},
    {"q": "Value of 5! (Factorial)", "c": "120", "w1": "60", "w2": "24"},
    {"q": "Log base 2 of 8", "c": "3", "w1": "4", "w2": "16"},
    {"q": "Next in Fibonacci: 1, 1, 2, 3, 5, ?", "c": "8", "w1": "7", "w2": "9"},
    {"q": "Root of f(x) = 2x - 10", "c": "5", "w1": "-5", "w2": "10"},
    {"q": "Hexadecimal 'A' in Decimal", "c": "10", "w1": "11", "w2": "16"},
    {"q": "Binary 1111 in Decimal", "c": "15", "w1": "14", "w2": "16"},
    {"q": "Det of Matrix [[4, 2], [1, 3]]", "c": "10", "w1": "14", "w2": "8"},
    {"q": "17 mod 5 (Remainder)", "c": "2", "w1": "3", "w2": "4"},
    {"q": "Log base 2 of 32", "c": "5", "w1": "6", "w2": "4"},
    {"q": "Derivative of 5x^2 at x = 3", "c": "30", "w1": "15", "w2": "45"},
    {"q": "Hexadecimal 'F' in Decimal", "c": "15", "w1": "16", "w2": "14"},
    {"q": "Value of 4! (Factorial)", "c": "24", "w1": "16", "w2": "12"},
    {"q": "Sum of integers 1 + 2 + ... + 10", "c": "55", "w1": "45", "w2": "50"},
    {"q": "2^6 in Decimal", "c": "64", "w1": "32", "w2": "128"},
    {"q": "Dot product of [2, 3] and [4, 1]", "c": "11", "w1": "14", "w2": "9"},
    {"q": "Integral of 3x^2 dx from 0 to 2", "c": "8", "w1": "12", "w2": "6"},
    {"q": "Trace of Matrix [[7, 2], [9, 5]]", "c": "12", "w1": "35", "w2": "17"},
]


def start_game(screen, is_muted):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    BG_COLOR = (7, 16, 13)
    CORE_COLOR = GREEN
    LANE_COLOR = (13, 28, 22)
    LANE_ACTIVE = (20, 46, 34)

    title_font = get_font(54, bold=True)
    math_font = get_font(34, bold=True)
    ans_font = get_font(38, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(17, bold=False)

    cx = WIDTH // 2
    hud_h = 58
    lane_w = 270
    lane_x = [cx - (lane_w * 3) // 2 + i * lane_w for i in range(3)]

    start_btn = RetroButton(cx - 210, HEIGHT - 150, 420, 68, "BOOT COMPUTE CORE", GREEN, (14, 38, 26), get_font(28))

    # Decorative background binary columns on outer flanks
    bin_cols = []
    for x in list(range(28, lane_x[0] - 24, 34)) + list(range(lane_x[-1] + lane_w + 26, WIDTH - 24, 34)):
        bin_cols.append([x, random.uniform(60, HEIGHT), random.uniform(1.2, 2.8), random.choice(["0", "1"])])

    game_state = "INSTRUCTIONS"
    current_lane = 1
    visual_x = float(lane_x[current_lane] + 35)
    score = 0
    streak = 0
    best_streak = 0
    lives = 3
    fall_speed = 3.8
    blocks = []
    current_q = None
    last_q = None
    flash_timer = 0
    flash_color = GREEN
    frame_count = 0

    particles = ParticleSystem()
    popups = FloatingTextManager()

    def generate_question(inc_speed=True):
        nonlocal current_q, last_q, blocks, fall_speed
        choices = [q for q in QUESTIONS if q is not last_q]
        current_q = random.choice(choices)
        last_q = current_q
        answers = [current_q["c"], current_q["w1"], current_q["w2"]]
        random.shuffle(answers)
        blocks = []
        for i in range(3):
            blocks.append(
                {
                    "rect": pygame.Rect(lane_x[i] + 35, hud_h + 74, lane_w - 70, 78),
                    "text": answers[i],
                    "is_correct": answers[i] == current_q["c"],
                }
            )
        if inc_speed:
            fall_speed = min(9.5, fall_speed + 0.18)

    def reset_run():
        nonlocal current_lane, visual_x, score, streak, best_streak, lives, fall_speed, flash_timer
        current_lane = 1
        visual_x = float(lane_x[current_lane] + 35)
        score = 0
        streak = 0
        best_streak = 0
        lives = 3
        fall_speed = 3.8
        flash_timer = 0
        generate_question(inc_speed=False)

    reset_run()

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
                    elif game_state == "PLAYING":
                        if event.key in (pygame.K_LEFT, pygame.K_a) and current_lane > 0:
                            current_lane -= 1
                            audio.play_sfx("tick", is_muted)
                        elif event.key in (pygame.K_RIGHT, pygame.K_d) and current_lane < 2:
                            current_lane += 1
                            audio.play_sfx("tick", is_muted)

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if game_state == "INSTRUCTIONS" and start_btn.is_hovered:
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"

            target_x = lane_x[current_lane] + 35
            visual_x += (target_x - visual_x) * 0.35
            core_rect = pygame.Rect(int(visual_x), HEIGHT - 108, lane_w - 70, 44)

            if flash_timer > 0:
                flash_timer -= 1

            if game_state == "PLAYING":
                for b in blocks:
                    b["rect"].y += fall_speed
                    if core_rect.colliderect(b["rect"]):
                        if b["is_correct"]:
                            score += 10
                            streak += 1
                            best_streak = max(best_streak, streak)
                            flash_color = GREEN
                            flash_timer = 10
                            audio.play_sfx("score", is_muted)
                            particles.emit(core_rect.centerx, core_rect.top, GREEN, count=18, speed=5.5, life=24)
                            tag = f"+10  STREAK x{streak}!" if streak >= 3 else "+10 MINED!"
                            popups.add(tag, core_rect.centerx, core_rect.top - 16, GOLD if streak >= 3 else GREEN, 24)
                        else:
                            lives -= 1
                            streak = 0
                            flash_color = RED
                            flash_timer = 14
                            audio.play_sfx("wrong", is_muted)
                            particles.emit(core_rect.centerx, core_rect.top, RED, count=22, speed=6.0, life=26)
                            popups.add(f"WRONG! ANS: {current_q['c']}", core_rect.centerx, core_rect.top - 16, RED, 22)
                        if lives <= 0:
                            game_state = "GAME_OVER"
                        else:
                            generate_question()
                        break
                    elif b["rect"].top > HEIGHT - 40:
                        lives -= 1
                        streak = 0
                        flash_color = RED
                        flash_timer = 14
                        audio.play_sfx("wrong", is_muted)
                        if lives <= 0:
                            game_state = "GAME_OVER"
                        else:
                            generate_question()
                        break

            # ================= DRAWING =================
            screen.fill(BG_COLOR)

            # Scrolling binary flank streams
            for col in bin_cols:
                col[1] += col[2]
                if col[1] > HEIGHT:
                    col[1] = hud_h
                    col[3] = random.choice(["0", "1"])
                draw_retro_text(screen, col[3], tiny_font, (22, 68, 46), center=(int(col[0]), int(col[1])), shadow_offset=0)

            draw_hud_bar(screen, hud_h, GREEN)
            draw_retro_text(screen, "COMPUTE CORE  //  COMPUTATIONAL MATH", small_font, GREEN, midleft=(24, 29), glow=True)

            if game_state == "INSTRUCTIONS":
                panel = pygame.Rect(cx - 420, 108, 840, 410)
                draw_panel(screen, panel, bg_color=(10, 24, 18), border_color=GREEN, title="MODULE BRIEFING")
                draw_retro_text(screen, "COMPUTE CORE", title_font, GREEN, center=(cx, 174), glow=True)
                rules = [
                    ("OBJECTIVE: SOLVE COMPUTATIONAL MATH EXPRESSIONS ON THE FLY", WHITE),
                    ("1. READ THE EQUATION DISPLAYED IN THE MAINFRAME HEADER.", CYAN),
                    ("2. SHIFT YOUR PROCESSOR CORE INTO THE CORRECT ANSWER LANE.", CYAN),
                    ("3. EACH CORRECT PACKET MINES +10 DATA & SPEEDS UP THE CLOCK!", GOLD),
                    ("WRONG PACKETS COST 1 INTEGRITY HEART. CONTROLS: [A/D] OR [LEFT/RIGHT]", SLATE),
                ]
                for i, (txt, col) in enumerate(rules):
                    draw_retro_text(screen, txt, tiny_font, col, center=(cx, 250 + i * 44))

                if start_btn.check_hover(mouse_pos):
                    audio.play_sfx("hover", is_muted)
                start_btn.draw(screen, frame_count)

            else:
                # HUD Stats
                draw_retro_text(screen, f"DATA MINED: {score:,}", small_font, GOLD, center=(cx - 50, 29))
                draw_retro_text(screen, f"STREAK: x{streak}", small_font, CYAN, center=(cx + 180, 29))
                for i in range(lives):
                    draw_heart(screen, WIDTH - 44 - i * 32, 29, size=11, color=GREEN)

                # Draw 3 Data Lanes
                for i, lx in enumerate(lane_x):
                    is_active = i == current_lane
                    l_rect = pygame.Rect(lx, hud_h, lane_w, HEIGHT - hud_h - 32)
                    pygame.draw.rect(screen, LANE_ACTIVE if is_active else LANE_COLOR, l_rect)
                    # Subtle horizontal scan grid inside lanes
                    for gy in range(hud_h + 100, HEIGHT - 32, 48):
                        pygame.draw.line(screen, (20, 46, 36), (lx, gy), (lx + lane_w, gy), 1)
                    pygame.draw.line(screen, (36, 95, 68), (lx, hud_h), (lx, HEIGHT - 32), 2)
                pygame.draw.line(
                    screen,
                    (36, 95, 68),
                    (lane_x[-1] + lane_w, hud_h),
                    (lane_x[-1] + lane_w, HEIGHT - 32),
                    2,
                )

                # Falling Answer Packet Blocks
                for b in blocks:
                    r = b["rect"]
                    pygame.draw.rect(screen, (14, 34, 28), r, border_radius=8)
                    pygame.draw.rect(screen, CORE_COLOR, r, 2, border_radius=8)
                    pygame.draw.rect(screen, scale_color(CORE_COLOR, 0.4), r.inflate(-8, -8), 1, border_radius=6)
                    draw_retro_text(screen, b["text"], ans_font, WHITE, center=r.center, glow=True)

                # Question Terminal Banner (drawn on top of upper lane so packets emerge cleanly below it)
                q_rect = pygame.Rect(lane_x[0] - 20, hud_h + 10, lane_w * 3 + 40, 68)
                draw_panel(screen, q_rect, bg_color=(8, 22, 18), border_color=GOLD, corner_accents=True)
                draw_retro_text(screen, current_q["q"], math_font, GOLD, center=q_rect.center, glow=True)

                # Player Compute Core Processor Pad
                pygame.draw.rect(screen, scale_color(CORE_COLOR, 0.3), core_rect.inflate(10, 10), border_radius=12)
                pygame.draw.rect(screen, CORE_COLOR, core_rect, border_radius=10)
                pygame.draw.rect(screen, WHITE, core_rect.inflate(-10, -10), 2, border_radius=7)
                draw_retro_text(screen, "CORE", tiny_font, (6, 20, 14), center=core_rect.center, shadow_offset=0)

                particles.update_and_draw(screen)
                popups.update_and_draw(screen)

                if flash_timer > 0:
                    fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    fl.fill((*flash_color, min(90, flash_timer * 7)))
                    screen.blit(fl, (0, 0))

                if game_state == "GAME_OVER":
                    draw_game_over_modal(
                        screen,
                        "SYSTEM FAILURE",
                        [
                            (f"FINAL DATA MINED:  {score:,}", GREEN),
                            (f"BEST STREAK:  x{best_streak}", GOLD),
                        ],
                        accent_color=RED,
                    )

            draw_footer_hint(screen, "[A / D] OR [LEFT / RIGHT] SWITCH LANES  |  [ESC] MENU")
            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Compute Core — Blitz and Chips")
    start_game(scr, False)
    pygame.quit()

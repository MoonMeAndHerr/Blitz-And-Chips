"""Stochastic Space — Statistics Confidence-Interval Balance Arcade."""

import math
import random
import sys
from pathlib import Path
import pygame

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import audio
from core.retro_ui import (
    BG_PANEL_DARK,
    BG_VOID,
    CYAN,
    DARK_SLATE,
    GOLD,
    GREEN,
    MAGENTA,
    ORANGE,
    RED,
    SLATE,
    WHITE,
    FloatingTextManager,
    ParticleSystem,
    RetroButton,
    RetroStarfield,
    apply_crt_overlay,
    draw_footer_hint,
    draw_game_over_modal,
    draw_heart,
    draw_hud_bar,
    draw_panel,
    draw_retro_text,
    draw_warning_triangle,
    get_font,
    scale_color,
)


def start_game(screen, is_muted):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    BG_COLOR = (7, 9, 20)
    hud_h = 62
    cx = WIDTH // 2

    title_font = get_font(54, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(17, bold=False)
    orb_font = get_font(22, bold=True)

    start_btn = RetroButton(cx - 210, HEIGHT - 134, 420, 68, "BEGIN SAMPLING", MAGENTA, (40, 14, 46), get_font(28))

    starfield = RetroStarfield(WIDTH, HEIGHT, count=90, direction="down")
    particles = ParticleSystem()
    popups = FloatingTextManager()

    target_mean = 50.0
    player_rect = pygame.Rect(cx - 58, HEIGHT - 104, 116, 22)

    game_state = "INSTRUCTIONS"
    score = 0
    lives = 3
    margin_of_error = 10.0
    sample_sum = 0.0
    sample_count = 0
    current_mean = 50.0
    data_points = []
    fall_speed = 5.4
    spawn_timer = 0
    flash_timer = 0
    flash_color = RED
    frame_count = 0

    def reset_run():
        nonlocal score, lives, margin_of_error, sample_sum, sample_count, current_mean, fall_speed, spawn_timer, flash_timer
        score = 0
        lives = 3
        margin_of_error = 10.0
        sample_sum = 0.0
        sample_count = 0
        current_mean = 50.0
        fall_speed = 5.4
        spawn_timer = 0
        flash_timer = 0
        data_points.clear()
        player_rect.centerx = cx

    def spawn_data():
        val = random.randint(10, 90)
        is_outlier = random.random() < 0.15
        if is_outlier:
            val = random.choice([5, 95])
        x_pos = random.randint(60, WIDTH - 100)
        data_points.append(
            {
                "rect": pygame.Rect(x_pos, hud_h - 40, 44, 44),
                "val": val,
                "outlier": is_outlier,
            }
        )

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
                if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and player_rect.left > 14:
                    player_rect.x -= 12
                if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and player_rect.right < WIDTH - 14:
                    player_rect.x += 12

                spawn_interval = max(12, 40 - (sample_count // 4) * 2)
                spawn_timer += 1
                if spawn_timer > spawn_interval:
                    spawn_data()
                    spawn_timer = 0

                current_speed = min(11.0, fall_speed + (sample_count // 15) * 0.7)

                for d in data_points[:]:
                    d["rect"].y += current_speed
                    if player_rect.colliderect(d["rect"]):
                        sample_count += 1
                        sample_sum += d["val"]
                        current_mean = sample_sum / sample_count
                        score += 10

                        if d["outlier"]:
                            margin_of_error = max(2.0, margin_of_error - 1.5)
                            flash_color = ORANGE
                            flash_timer = 14
                            audio.play_sfx("hit", is_muted)
                            particles.emit(d["rect"].centerx, d["rect"].centery, ORANGE, count=22, speed=5.5, life=24)
                            popups.add("OUTLIER! CI SHRUNK!", d["rect"].centerx, d["rect"].top - 12, ORANGE, 22)
                        else:
                            audio.play_sfx("pickup", is_muted)
                            particles.emit(d["rect"].centerx, d["rect"].centery, CYAN, count=12, speed=4.2, life=18)
                            popups.add("+10", d["rect"].centerx, d["rect"].top - 10, GREEN, 20, life=26)
                        data_points.remove(d)
                    elif d["rect"].top > HEIGHT:
                        data_points.remove(d)

                if sample_count > 3 and abs(current_mean - target_mean) > margin_of_error:
                    lives -= 1
                    flash_color = RED
                    flash_timer = 18
                    audio.play_sfx("wrong", is_muted)
                    particles.emit(cx, HEIGHT - 150, RED, count=26, speed=6.0, life=28)
                    popups.add("OUTSIDE CONFIDENCE INTERVAL!", cx, HEIGHT - 230, RED, 26)
                    sample_sum = target_mean * sample_count
                    current_mean = target_mean
                    if lives <= 0:
                        game_state = "GAME_OVER"

            # ================= DRAWING =================
            screen.fill(BG_COLOR)
            starfield.update_and_draw(screen, frame_count, speed_mult=0.7)
            draw_hud_bar(screen, hud_h, MAGENTA)
            draw_retro_text(screen, "STOCHASTIC SPACE  //  STATISTICAL INFERENCE", small_font, MAGENTA, midleft=(24, 31), glow=True)

            if game_state == "INSTRUCTIONS":
                panel = pygame.Rect(cx - 460, 88, 920, 464)
                draw_panel(screen, panel, bg_color=(14, 12, 30), border_color=MAGENTA, title="SAMPLING PROTOCOL")
                draw_retro_text(screen, "STOCHASTIC SPACE", title_font, MAGENTA, center=(cx, 146), glow=True)

                rules = [
                    ("OBJECTIVE: KEEP YOUR RUNNING SAMPLE MEAN NEAR 50.0", WHITE, False),
                    ("1. STAY INSIDE THE GREEN CONFIDENCE INTERVAL SAFE ZONE AT THE BOTTOM.", GREEN, False),
                    ("2. BALANCE YOUR CATCHES TO KEEP SIGNIFICANCE:", GOLD, False),
                    ("   * MEAN DRIFTING RIGHT (>50)? CATCH LOW NUMBERS TO PULL IT LEFT.", GOLD, False),
                    ("   * MEAN DRIFTING LEFT (<50)? CATCH HIGH NUMBERS TO PULL IT RIGHT.", GOLD, False),
                    ("HIDDEN OUTLIERS (5 OR 95) LOOK NORMAL — READ BEFORE CATCHING!", RED, True),
                    ("CATCHING AN OUTLIER PERMANENTLY SHRINKS YOUR SAFE ZONE!", ORANGE, False),
                    ("CONTROLS: [A / D] OR [LEFT / RIGHT]", CYAN, False),
                ]
                for i, (txt, col, warn) in enumerate(rules):
                    ry = 212 + i * 40
                    if warn:
                        draw_warning_triangle(screen, cx - 355, ry, size=10, color=RED)
                    draw_retro_text(screen, txt, tiny_font, col, center=(cx, ry))

                if start_btn.check_hover(mouse_pos):
                    audio.play_sfx("hover", is_muted)
                start_btn.draw(screen, frame_count)

            else:
                draw_retro_text(screen, f"SAMPLES (n): {sample_count}   |   SCORE: {score:,}", small_font, WHITE, center=(cx - 40, 22))
                draw_retro_text(screen, f"CONFIDENCE INTERVAL: 50.0 +/- {margin_of_error:.1f}", tiny_font, GREEN, center=(cx - 40, 46))
                for i in range(lives):
                    draw_heart(screen, WIDTH - 44 - i * 32, 31, size=11, color=RED)

                # Confidence Interval Safe Zone + Live Gaussian Bell Curve
                px_per_unit = 12.0
                safe_half = margin_of_error * px_per_unit
                safe_left = int(cx - safe_half)
                safe_right = int(cx + safe_half)
                zone_top = HEIGHT - 165
                zone_bot = HEIGHT - 52

                # Horizontal axis baseline
                pygame.draw.line(screen, DARK_SLATE, (60, zone_bot), (WIDTH - 60, zone_bot), 2)
                pygame.draw.line(screen, (45, 70, 88), (cx, zone_top - 22), (cx, zone_bot), 1)

                # Safe zone shaded rect
                zone_surf = pygame.Surface((max(2, safe_right - safe_left), zone_bot - zone_top), pygame.SRCALPHA)
                zone_surf.fill((35, 210, 120, 32))
                screen.blit(zone_surf, (safe_left, zone_top))
                pygame.draw.line(screen, GREEN, (safe_left, zone_top), (safe_left, zone_bot), 3)
                pygame.draw.line(screen, GREEN, (safe_right, zone_top), (safe_right, zone_bot), 3)

                # Retro Bell Curve plotted over the safe zone!
                sigma = max(24.0, safe_half * 0.45)
                bell_pts = []
                for bx in range(max(60, cx - 320), min(WIDTH - 60, cx + 321), 6):
                    z = (bx - cx) / sigma
                    by = zone_bot - int(96 * math.exp(-0.5 * z * z))
                    bell_pts.append((bx, by))
                if len(bell_pts) >= 2:
                    pygame.draw.lines(screen, (40, 130, 165), False, bell_pts, 2)

                draw_retro_text(screen, f"{target_mean - margin_of_error:.1f}", tiny_font, GREEN, center=(safe_left, zone_bot + 14))
                draw_retro_text(screen, "50.0", tiny_font, SLATE, center=(cx, zone_bot + 14))
                draw_retro_text(screen, f"{target_mean + margin_of_error:.1f}", tiny_font, GREEN, center=(safe_right, zone_bot + 14))

                # Dynamic Mean Needle Indicator
                drift_ratio = abs(current_mean - target_mean) / max(0.1, margin_of_error)
                mean_col = GREEN if drift_ratio < 0.5 else (GOLD if drift_ratio < 0.8 else RED)
                mean_x = int(max(60, min(WIDTH - 60, cx + (current_mean - target_mean) * px_per_unit)))
                pygame.draw.polygon(
                    screen,
                    mean_col,
                    [(mean_x, zone_top - 4), (mean_x - 11, zone_top - 26), (mean_x + 11, zone_top - 26)],
                )
                pygame.draw.line(screen, mean_col, (mean_x, zone_top - 4), (mean_x, zone_bot), 2)
                draw_retro_text(screen, f"MEAN: {current_mean:.1f}", small_font, mean_col, center=(mean_x, zone_top - 44), glow=True)

                # Falling Data Orbs (Outliers remain visually hidden as part of the challenge!)
                for d in data_points:
                    r = d["rect"]
                    pygame.draw.circle(screen, (38, 60, 105), r.center, 24)
                    pygame.draw.circle(screen, WHITE, r.center, 20)
                    pygame.draw.circle(screen, CYAN, r.center, 20, 2)
                    draw_retro_text(screen, str(d["val"]), orb_font, BG_VOID, center=r.center, shadow_offset=0)

                # Neon Collector Paddle
                pygame.draw.rect(screen, scale_color(MAGENTA, 0.35), player_rect.inflate(10, 8), border_radius=10)
                pygame.draw.rect(screen, MAGENTA, player_rect, border_radius=8)
                pygame.draw.rect(screen, WHITE, player_rect.inflate(-8, -8), 2, border_radius=5)

                particles.update_and_draw(screen)
                popups.update_and_draw(screen)

                if flash_timer > 0:
                    fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    fl.fill((*flash_color, min(95, flash_timer * 6)))
                    screen.blit(fl, (0, 0))

                if game_state == "GAME_OVER":
                    draw_game_over_modal(
                        screen,
                        "INSIGNIFICANT RESULT",
                        [
                            (f"FINAL SCORE:  {score:,}", GOLD),
                            (f"SAMPLES COLLECTED (n):  {sample_count}", CYAN),
                        ],
                        accent_color=RED,
                    )

            draw_footer_hint(screen, "[A / D] OR [LEFT / RIGHT] COLLECT BALANCED SAMPLES  |  [ESC] MENU")
            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Stochastic Space — Blitz and Chips")
    start_game(scr, False)
    pygame.quit()

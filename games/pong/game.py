"""Pong — Neon Retro CRT Paddle Showdown (1P vs AI / 2P Battle)."""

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
    DARK_SLATE,
    GOLD,
    MAGENTA,
    SLATE,
    WHITE,
    FloatingTextManager,
    ParticleSystem,
    apply_crt_overlay,
    blend_color,
    draw_footer_hint,
    draw_game_over_modal,
    draw_hud_bar,
    draw_retro_text,
    get_font,
    scale_color,
)


def start_pong(screen, is_muted, players, max_points, p1_name="P1", p2_name="P2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    hud_h = 68
    court = pygame.Rect(28, hud_h + 14, WIDTH - 56, HEIGHT - hud_h - 48)

    score_font = get_font(46, bold=True)
    name_font = get_font(22, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=False)

    p_w, p_h = 16, 108
    p_speed = 9

    particles = ParticleSystem()
    popups = FloatingTextManager()

    def make_state():
        p1 = pygame.Rect(court.left + 26, court.centery - p_h // 2, p_w, p_h)
        p2 = pygame.Rect(court.right - 26 - p_w, court.centery - p_h // 2, p_w, p_h)
        return p1, p2, 0, 0, False, "", 0, 0

    p1, p2, score1, score2, game_over, winner_text, rally, best_rally = make_state()

    ball_size = 18
    ball_x = float(court.centerx)
    ball_y = float(court.centery)
    ball_vx = 0.0
    ball_vy = 0.0
    serve_timer = 45
    trail = []
    p1_flash = 0
    p2_flash = 0
    shake = 0
    frame_count = 0

    def reset_ball(direction=None):
        nonlocal ball_x, ball_y, ball_vx, ball_vy, serve_timer, rally
        ball_x = float(court.centerx)
        ball_y = float(court.centery)
        d = direction if direction in (-1, 1) else random.choice((-1, 1))
        angle = random.uniform(-0.42, 0.42)
        base_spd = 7.8
        ball_vx = math.cos(angle) * base_spd * d
        ball_vy = math.sin(angle) * base_spd
        serve_timer = 40
        rally = 0
        trail.clear()

    reset_ball()
    limit_label = f"FIRST TO {max_points}" if max_points > 0 else "ENDLESS RALLY"

    try:
        while True:
            frame_count += 1
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return
                    if event.key == pygame.K_r and game_over:
                        p1, p2, score1, score2, game_over, winner_text, rally, best_rally = make_state()
                        frame_count = 0
                        reset_ball()

            if p1_flash > 0:
                p1_flash -= 1
            if p2_flash > 0:
                p2_flash -= 1
            if shake > 0:
                shake -= 1

            if not game_over:
                keys = pygame.key.get_pressed()
                # Player 1 movement (1P supports both W/S and UP/DOWN)
                up_p1 = keys[pygame.K_w] or (players == 1 and keys[pygame.K_UP])
                dn_p1 = keys[pygame.K_s] or (players == 1 and keys[pygame.K_DOWN])
                if up_p1:
                    p1.y = max(court.top + 6, p1.y - p_speed)
                if dn_p1:
                    p1.y = min(court.bottom - 6 - p1.height, p1.y + p_speed)

                # Player 2 / AI movement
                if players == 2:
                    if keys[pygame.K_UP]:
                        p2.y = max(court.top + 6, p2.y - p_speed)
                    if keys[pygame.K_DOWN]:
                        p2.y = min(court.bottom - 6 - p2.height, p2.y + p_speed)
                else:
                    target_y = ball_y if ball_vx > 0 else court.centery
                    diff = target_y - p2.centery
                    ai_spd = min(p_speed - 1.2, abs(diff) * 0.22 + 3.5)
                    if abs(diff) > 10:
                        step = int(ai_spd) if diff > 0 else -int(ai_spd)
                        p2.y = max(court.top + 6, min(court.bottom - 6 - p2.height, p2.y + step))

                # Ball physics
                if serve_timer > 0:
                    serve_timer -= 1
                else:
                    ball_x += ball_vx
                    ball_y += ball_vy
                    trail.append((ball_x, ball_y))
                    if len(trail) > 12:
                        trail.pop(0)

                    half = ball_size / 2
                    if ball_y - half <= court.top + 4:
                        ball_y = court.top + 4 + half
                        ball_vy = abs(ball_vy)
                        audio.play_sfx("wall", is_muted)
                        particles.emit(ball_x, court.top + 6, CYAN, count=8, speed=3.5, life=16)
                    elif ball_y + half >= court.bottom - 4:
                        ball_y = court.bottom - 4 - half
                        ball_vy = -abs(ball_vy)
                        audio.play_sfx("wall", is_muted)
                        particles.emit(ball_x, court.bottom - 6, MAGENTA, count=8, speed=3.5, life=16)

                    ball_rect = pygame.Rect(int(ball_x - half), int(ball_y - half), ball_size, ball_size)

                    # Paddle 1 hit
                    if ball_vx < 0 and ball_rect.colliderect(p1):
                        offset = (ball_y - p1.centery) / (p1.height / 2)
                        offset = max(-1.0, min(1.0, offset))
                        spd = min(16.5, math.hypot(ball_vx, ball_vy) * 1.065)
                        bounce_angle = offset * 0.92
                        ball_vx = abs(math.cos(bounce_angle) * spd)
                        ball_vy = math.sin(bounce_angle) * spd
                        ball_x = p1.right + half + 1
                        p1_flash = 8
                        rally += 1
                        best_rally = max(best_rally, rally)
                        audio.play_sfx("paddle", is_muted)
                        particles.emit(p1.right, ball_y, CYAN, count=14, speed=5.0, life=20)

                    # Paddle 2 hit
                    elif ball_vx > 0 and ball_rect.colliderect(p2):
                        offset = (ball_y - p2.centery) / (p2.height / 2)
                        offset = max(-1.0, min(1.0, offset))
                        spd = min(16.5, math.hypot(ball_vx, ball_vy) * 1.065)
                        bounce_angle = offset * 0.92
                        ball_vx = -abs(math.cos(bounce_angle) * spd)
                        ball_vy = math.sin(bounce_angle) * spd
                        ball_x = p2.left - half - 1
                        p2_flash = 8
                        rally += 1
                        best_rally = max(best_rally, rally)
                        audio.play_sfx("paddle", is_muted)
                        particles.emit(p2.left, ball_y, MAGENTA, count=14, speed=5.0, life=20)

                    # Scoring
                    if ball_x < court.left - 8:
                        score2 += 1
                        shake = 8
                        audio.play_sfx("score", is_muted)
                        particles.emit(court.left + 12, ball_y, MAGENTA, count=24, speed=6.5, life=28)
                        popups.add(f"+1 {p2_name.upper()}", court.centerx + 120, court.centery - 20, MAGENTA, 28)
                        reset_ball(direction=-1)
                    elif ball_x > court.right + 8:
                        score1 += 1
                        shake = 8
                        audio.play_sfx("score", is_muted)
                        particles.emit(court.right - 12, ball_y, CYAN, count=24, speed=6.5, life=28)
                        popups.add(f"+1 {p1_name.upper()}", court.centerx - 120, court.centery - 20, CYAN, 28)
                        reset_ball(direction=1)

                    if max_points > 0:
                        if score1 >= max_points:
                            game_over = True
                            winner_text = f"{p1_name.upper()} WINS!"
                            audio.play_sfx("levelup", is_muted)
                        elif score2 >= max_points:
                            game_over = True
                            winner_text = f"{p2_name.upper()} WINS!" if players == 2 else "AI WINS!"
                            audio.play_sfx("levelup", is_muted)

            # ================= DRAWING =================
            screen.fill(BG_VOID)
            sx = random.randint(-shake, shake) if shake > 0 else 0
            sy = random.randint(-shake, shake) if shake > 0 else 0

            # Top HUD
            draw_hud_bar(screen, hud_h, CYAN)
            draw_retro_text(screen, p1_name.upper(), name_font, CYAN, midleft=(34, 24))
            draw_retro_text(screen, str(score1), score_font, CYAN, midright=(WIDTH // 2 - 140, 34), glow=True)

            draw_retro_text(screen, limit_label, tiny_font, GOLD, center=(WIDTH // 2, 22))
            draw_retro_text(screen, f"RALLY: {rally}  |  BEST: {best_rally}", tiny_font, SLATE, center=(WIDTH // 2, 46))

            p2_label = p2_name.upper() if players == 2 else "AI OPPONENT"
            draw_retro_text(screen, p2_label, name_font, MAGENTA, midright=(WIDTH - 34, 24))
            draw_retro_text(screen, str(score2), score_font, MAGENTA, midleft=(WIDTH // 2 + 140, 34), glow=True)

            # Retro Court
            c_draw = court.move(sx, sy)
            pygame.draw.rect(screen, (10, 14, 28), c_draw, border_radius=8)
            # Subtle horizontal grid lines
            for gy in range(c_draw.top + 48, c_draw.bottom, 48):
                pygame.draw.line(screen, (16, 22, 42), (c_draw.left + 4, gy), (c_draw.right - 4, gy), 1)
            # Center circle & dashed retro net
            pygame.draw.circle(screen, (28, 36, 68), c_draw.center, 72, 2)
            for ny in range(c_draw.top + 10, c_draw.bottom - 10, 26):
                pygame.draw.rect(screen, (45, 58, 96), (c_draw.centerx - 3, ny, 6, 14), border_radius=2)
            # Glowing top & bottom neon rails
            pygame.draw.rect(screen, CYAN, c_draw, 2, border_radius=8)
            pygame.draw.line(screen, blend_color(CYAN, WHITE, 0.3), (c_draw.left + 6, c_draw.top + 3), (c_draw.right - 6, c_draw.top + 3), 2)
            pygame.draw.line(screen, blend_color(MAGENTA, WHITE, 0.3), (c_draw.left + 6, c_draw.bottom - 4), (c_draw.right - 6, c_draw.bottom - 4), 2)

            # Paddles with neon glow & hit flash
            for rect, base_col, fl in ((p1, CYAN, p1_flash), (p2, MAGENTA, p2_flash)):
                r = rect.move(sx, sy)
                col = WHITE if fl > 0 else base_col
                glow_r = r.inflate(8, 8)
                pygame.draw.rect(screen, scale_color(base_col, 0.32), glow_r, border_radius=6)
                pygame.draw.rect(screen, col, r, border_radius=4)
                pygame.draw.rect(screen, WHITE, r.inflate(-6, -12), border_radius=2)

            # Ball trail & glowing ball
            for idx, (tx, ty) in enumerate(trail):
                ratio = (idx + 1) / len(trail)
                sz = max(4, int(ball_size * ratio * 0.85))
                tcol = blend_color(CYAN, MAGENTA, 1.0 - ratio) if ball_vx >= 0 else blend_color(MAGENTA, CYAN, 1.0 - ratio)
                pygame.draw.rect(
                    screen,
                    scale_color(tcol, ratio * 0.7),
                    (int(tx + sx - sz // 2), int(ty + sy - sz // 2), sz, sz),
                    border_radius=2,
                )

            bx, by = int(ball_x + sx), int(ball_y + sy)
            pygame.draw.rect(screen, scale_color(GOLD, 0.4), (bx - 13, by - 13, 26, 26), border_radius=6)
            pygame.draw.rect(screen, WHITE, (bx - ball_size // 2, by - ball_size // 2, ball_size, ball_size), border_radius=4)

            # Serve countdown callout
            if serve_timer > 0 and not game_over:
                draw_retro_text(screen, "READY!", small_font, GOLD, center=(c_draw.centerx, c_draw.centery - 46), glow=True)

            # Initial control hints
            if frame_count <= 260 and not game_over:
                p1_hint = "[W/S] OR [UP/DOWN]" if players == 1 else "[W / S] MOVE"
                draw_retro_text(screen, p1_hint, tiny_font, CYAN, midleft=(p1.right + 18, p1.centery))
                if players == 2:
                    draw_retro_text(screen, "[UP / DOWN] MOVE", tiny_font, MAGENTA, midright=(p2.left - 18, p2.centery))
                else:
                    draw_retro_text(screen, "CPU GUARDIAN", tiny_font, DARK_SLATE, midright=(p2.left - 18, p2.centery))

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)
            draw_footer_hint(screen, "PRESS [ESC] TO RETURN TO ARCADE MENU")

            if game_over:
                win_col = CYAN if score1 >= score2 else MAGENTA
                draw_game_over_modal(
                    screen,
                    winner_text,
                    [
                        (f"FINAL SCORE:  {score1}  -  {score2}", WHITE),
                        (f"LONGEST RALLY:  {best_rally} HITS", GOLD),
                    ],
                    accent_color=win_col,
                )

            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Pong — Blitz and Chips")
    start_pong(scr, False, 1, 5, "PLAYER 1", "AI")
    pygame.quit()

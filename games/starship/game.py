"""Starship — Retro Deep-Space Star Collector & Asteroid Dodger (1P / 2P Co-op)."""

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
    ORANGE,
    RED,
    SLATE,
    WHITE,
    FloatingTextManager,
    ParticleSystem,
    RetroStarfield,
    apply_crt_overlay,
    draw_footer_hint,
    draw_game_over_modal,
    draw_heart,
    draw_hud_bar,
    draw_retro_text,
    get_font,
    scale_color,
)


def _make_asteroid_shape(radius: int):
    pts = []
    verts = random.randint(7, 10)
    for i in range(verts):
        ang = (math.tau * i) / verts
        r = radius * random.uniform(0.72, 1.08)
        pts.append((math.cos(ang) * r, math.sin(ang) * r))
    return pts


def _draw_starship(surface, rect: pygame.Rect, color, frame: int, invuln: int):
    if invuln > 0 and (invuln // 4) % 2 == 0:
        return
    cx, cy = rect.centerx, rect.centery
    # Flickering retro thruster flame
    flame_len = 10 + (frame % 7) * 2
    pygame.draw.polygon(
        surface,
        ORANGE,
        [(cx - 7, rect.bottom - 2), (cx + 7, rect.bottom - 2), (cx, rect.bottom + flame_len)],
    )
    pygame.draw.polygon(
        surface,
        GOLD,
        [(cx - 4, rect.bottom - 2), (cx + 4, rect.bottom - 2), (cx, rect.bottom + flame_len - 5)],
    )
    # Main fuselage & wings
    hull = [
        (cx, rect.top - 4),
        (rect.right + 4, rect.bottom - 2),
        (cx + 6, rect.bottom - 8),
        (cx - 6, rect.bottom - 8),
        (rect.left - 4, rect.bottom - 2),
    ]
    pygame.draw.polygon(surface, scale_color(color, 0.35), [(x, y + 3) for x, y in hull])
    pygame.draw.polygon(surface, color, hull)
    pygame.draw.polygon(surface, WHITE, hull, 2)
    # Cockpit canopy
    pygame.draw.polygon(surface, WHITE, [(cx, rect.top + 8), (cx + 5, cy + 4), (cx - 5, cy + 4)])


def _draw_spinning_star(surface, cx: float, cy: float, radius: float, angle: float):
    pts = []
    for i in range(8):
        a = angle + i * (math.pi / 4)
        r = radius if i % 2 == 0 else radius * 0.42
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    pygame.draw.circle(surface, scale_color(GOLD, 0.3), (int(cx), int(cy)), int(radius + 4))
    pygame.draw.polygon(surface, GOLD, pts)
    pygame.draw.polygon(surface, WHITE, pts, 1)


def _draw_asteroid(surface, ast):
    cx, cy = ast["rect"].centerx, ast["rect"].centery
    ang = ast["angle"]
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in ast["shape"]]
    pygame.draw.polygon(surface, (150, 42, 54), pts)
    pygame.draw.polygon(surface, (255, 110, 120), pts, 2)
    # Crater highlight
    pygame.draw.circle(surface, (95, 25, 36), (int(cx - 4), int(cy - 3)), max(3, ast["radius"] // 4))


def start_starship(screen, is_muted, players, p1_name="P1", p2_name="P2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    hud_h = 62
    score_font = get_font(34, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=True)

    starfield = RetroStarfield(WIDTH, HEIGHT, count=120, direction="down")
    particles = ParticleSystem()
    popups = FloatingTextManager()

    def reset_game():
        p1 = pygame.Rect(WIDTH // 3 if players == 2 else WIDTH // 2 - 16, HEIGHT - 110, 32, 42)
        p2 = pygame.Rect(2 * WIDTH // 3, HEIGHT - 110, 32, 42) if players == 2 else None
        return p1, p2, [], [], 0, 3, (3 if players == 2 else 0), 0, 0, False, 4.8, 44

    p1, p2, stars, asts, score, l1, l2, inv1, inv2, game_over, base_spd, base_rate = reset_game()
    frame_count = 0
    shake = 0

    try:
        while True:
            frame_count += 1
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return score
                    if event.key == pygame.K_r and game_over:
                        p1, p2, stars, asts, score, l1, l2, inv1, inv2, game_over, base_spd, base_rate = reset_game()
                        frame_count = 0
                        shake = 0

            if inv1 > 0:
                inv1 -= 1
            if inv2 > 0:
                inv2 -= 1
            if shake > 0:
                shake -= 1

            wave = 1 + score // 10
            cur_spd = base_spd + (score // 10) * 0.85

            if not game_over:
                keys = pygame.key.get_pressed()
                ship_spd = 9

                # Player 1 (supports WASD + ARROWS in 1P mode)
                if l1 > 0:
                    up = keys[pygame.K_w] or (players == 1 and keys[pygame.K_UP])
                    dn = keys[pygame.K_s] or (players == 1 and keys[pygame.K_DOWN])
                    lt = keys[pygame.K_a] or (players == 1 and keys[pygame.K_LEFT])
                    rt = keys[pygame.K_d] or (players == 1 and keys[pygame.K_RIGHT])
                    if up and p1.top > hud_h + 10:
                        p1.y -= ship_spd
                    if dn and p1.bottom < HEIGHT - 34:
                        p1.y += ship_spd
                    if lt and p1.left > 12:
                        p1.x -= ship_spd
                    if rt and p1.right < WIDTH - 12:
                        p1.x += ship_spd

                # Player 2
                if players == 2 and l2 > 0 and p2 is not None:
                    if keys[pygame.K_UP] and p2.top > hud_h + 10:
                        p2.y -= ship_spd
                    if keys[pygame.K_DOWN] and p2.bottom < HEIGHT - 34:
                        p2.y += ship_spd
                    if keys[pygame.K_LEFT] and p2.left > 12:
                        p2.x -= ship_spd
                    if keys[pygame.K_RIGHT] and p2.right < WIDTH - 12:
                        p2.x += ship_spd

                # Spawn asteroids & collectible stars
                spawn_every = max(14, base_rate - (score // 5) * 2)
                if frame_count % spawn_every == 0:
                    rad = random.randint(19, 28)
                    ax = random.randint(rad + 10, WIDTH - rad - 10)
                    asts.append(
                        {
                            "rect": pygame.Rect(ax - rad, hud_h - rad * 2, rad * 2, rad * 2),
                            "radius": rad,
                            "shape": _make_asteroid_shape(rad),
                            "angle": random.uniform(0, math.tau),
                            "rot": random.uniform(-0.07, 0.07),
                            "spd": cur_spd * random.uniform(0.9, 1.18),
                        }
                    )

                if frame_count % 38 == 0:
                    sx = random.randint(30, WIDTH - 30)
                    stars.append(
                        {
                            "rect": pygame.Rect(sx - 14, hud_h - 28, 28, 28),
                            "angle": random.uniform(0, math.tau),
                        }
                    )

                # Update stars
                for s in stars[:]:
                    s["rect"].y += max(3.5, cur_spd - 0.8)
                    s["angle"] += 0.08
                    if s["rect"].top > HEIGHT:
                        stars.remove(s)
                    elif (l1 > 0 and p1.colliderect(s["rect"])) or (
                        players == 2 and l2 > 0 and p2 is not None and p2.colliderect(s["rect"])
                    ):
                        stars.remove(s)
                        score += 1
                        audio.play_sfx("pickup", is_muted)
                        particles.emit(s["rect"].centerx, s["rect"].centery, GOLD, count=14, speed=4.8, life=20)
                        popups.add("+1", s["rect"].centerx, s["rect"].centery - 10, GOLD, 22, life=28)

                # Update asteroids
                for a in asts[:]:
                    a["rect"].y += a["spd"]
                    a["angle"] += a["rot"]
                    hitbox = a["rect"].inflate(-10, -10)
                    if a["rect"].top > HEIGHT:
                        asts.remove(a)
                    elif l1 > 0 and inv1 == 0 and p1.colliderect(hitbox):
                        asts.remove(a)
                        l1 -= 1
                        inv1 = 75
                        shake = 10
                        audio.play_sfx("hit", is_muted)
                        particles.emit(p1.centerx, p1.centery, RED, count=24, speed=6.5, life=28)
                        popups.add("HULL HIT!", p1.centerx, p1.top - 12, RED, 22)
                    elif players == 2 and l2 > 0 and inv2 == 0 and p2 is not None and p2.colliderect(hitbox):
                        asts.remove(a)
                        l2 -= 1
                        inv2 = 75
                        shake = 10
                        audio.play_sfx("hit", is_muted)
                        particles.emit(p2.centerx, p2.centery, RED, count=24, speed=6.5, life=28)
                        popups.add("HULL HIT!", p2.centerx, p2.top - 12, RED, 22)

                if l1 <= 0 and (players == 1 or l2 <= 0):
                    game_over = True
                    audio.play_sfx("wrong", is_muted)

            # ================= DRAWING =================
            screen.fill(BG_VOID)
            starfield.update_and_draw(screen, frame_count, speed_mult=1.2 + wave * 0.18)

            ox = random.randint(-shake, shake) if shake > 0 else 0
            oy = random.randint(-shake, shake) if shake > 0 else 0

            for s in stars:
                _draw_spinning_star(screen, s["rect"].centerx + ox, s["rect"].centery + oy, 13, s["angle"])

            for a in asts:
                _draw_asteroid(screen, a)

            if not game_over:
                if l1 > 0:
                    _draw_starship(screen, p1.move(ox, oy), CYAN, frame_count, inv1)
                if players == 2 and l2 > 0 and p2 is not None:
                    _draw_starship(screen, p2.move(ox, oy), GREEN, frame_count, inv2)

                # Controls / Name Tag above ship
                if frame_count <= 260:
                    if l1 > 0:
                        lbl = "[WASD / ARROWS]" if players == 1 else "[WASD] MOVE"
                        draw_retro_text(screen, lbl, tiny_font, SLATE, center=(p1.centerx, p1.top - 18))
                    if players == 2 and l2 > 0 and p2 is not None:
                        draw_retro_text(screen, "[ARROWS] MOVE", tiny_font, SLATE, center=(p2.centerx, p2.top - 18))
                else:
                    if l1 > 0:
                        draw_retro_text(screen, p1_name.upper(), tiny_font, CYAN, center=(p1.centerx, p1.top - 18))
                    if players == 2 and l2 > 0 and p2 is not None:
                        draw_retro_text(screen, p2_name.upper(), tiny_font, GREEN, center=(p2.centerx, p2.top - 18))

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)

            # Top HUD
            draw_hud_bar(screen, hud_h, CYAN)
            draw_retro_text(screen, p1_name.upper(), small_font, CYAN, midleft=(24, 22))
            for i in range(l1):
                draw_heart(screen, 38 + i * 28, 44, size=10, color=CYAN)

            title_lbl = f"TEAM SCORE: {score}" if players == 2 else f"STARS COLLECTED: {score}"
            draw_retro_text(screen, title_lbl, score_font, GOLD, center=(WIDTH // 2, 24), glow=True)
            draw_retro_text(screen, f"SECTOR WAVE {wave}", tiny_font, SLATE, center=(WIDTH // 2, 49))

            if players == 2:
                draw_retro_text(screen, p2_name.upper(), small_font, GREEN, midright=(WIDTH - 24, 22))
                for i in range(l2):
                    draw_heart(screen, WIDTH - 38 - i * 28, 44, size=10, color=GREEN)

            draw_footer_hint(screen, "COLLECT GOLDEN STARS  |  DODGE ASTEROIDS  |  [ESC] MENU")

            if game_over:
                draw_game_over_modal(
                    screen,
                    "MISSION COMPLETE",
                    [
                        (f"FINAL SCORE:  {score} STARS", GOLD),
                        (f"REACHED SECTOR WAVE {wave}", CYAN),
                    ],
                    accent_color=GOLD,
                )

            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Starship — Blitz and Chips")
    start_starship(scr, False, 1, "PILOT 1", "PILOT 2")
    pygame.quit()

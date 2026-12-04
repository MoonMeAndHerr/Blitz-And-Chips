"""Asteroids — 360-Degree Neon Vector Space Shooter (1P / 2P Co-op)."""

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
    ORANGE,
    PURPLE,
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

ROCK_TIERS = {
    3: {"radius": 44, "points": 20, "speed": (1.2, 2.2), "color": MAGENTA},
    2: {"radius": 25, "points": 50, "speed": (1.8, 3.1), "color": PURPLE},
    1: {"radius": 14, "points": 100, "speed": (2.5, 4.0), "color": ORANGE},
}


def _make_rock_shape(radius: int):
    verts = random.randint(8, 12)
    pts = []
    for i in range(verts):
        ang = (math.tau * i) / verts
        r = radius * random.uniform(0.72, 1.12)
        pts.append((math.cos(ang) * r, math.sin(ang) * r))
    return pts


def _make_rock(x: float, y: float, tier: int, wave: int):
    spec = ROCK_TIERS[tier]
    spd_lo, spd_hi = spec["speed"]
    spd = random.uniform(spd_lo, spd_hi) * (1.0 + min(0.75, (wave - 1) * 0.09))
    ang = random.uniform(0, math.tau)
    return {
        "x": float(x),
        "y": float(y),
        "vx": math.cos(ang) * spd,
        "vy": math.sin(ang) * spd,
        "tier": tier,
        "radius": spec["radius"],
        "points": spec["points"],
        "color": spec["color"],
        "angle": random.uniform(0, math.tau),
        "rot": random.uniform(-0.045, 0.045),
        "shape": _make_rock_shape(spec["radius"]),
    }


def _make_ship(x: float, y: float, color, pid: int):
    return {
        "pid": pid,
        "x": float(x),
        "y": float(y),
        "vx": 0.0,
        "vy": 0.0,
        "angle": -math.pi / 2,
        "radius": 14,
        "color": color,
        "lives": 3,
        "invuln": 115,
        "shoot_cd": 0,
        "hyper_cd": 0,
        "thrusting": False,
    }


def _draw_vector_ship(surface, ship, frame: int, ox: int, oy: int):
    if ship["lives"] <= 0:
        return
    inv = ship["invuln"]
    if inv > 0 and (inv // 4) % 2 == 0:
        return

    cx = ship["x"] + ox
    cy = ship["y"] + oy
    a = ship["angle"]
    ca, sa = math.cos(a), math.sin(a)

    def xform(lx, ly):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca)

    # Shield ring while invulnerable
    if inv > 0:
        pulse_r = 22 + int(math.sin(frame * 0.3) * 2)
        pygame.draw.circle(surface, scale_color(ship["color"], 0.65), (int(cx), int(cy)), pulse_r, 1)

    # Thruster flame
    if ship["thrusting"]:
        fl = 17 + (frame % 6) * 2
        flame_pts = [xform(-11, -5), xform(-11 - fl, 0), xform(-11, 5)]
        pygame.draw.polygon(surface, ORANGE, flame_pts)
        pygame.draw.polygon(surface, GOLD, [xform(-11, -3), xform(-11 - fl * 0.6, 0), xform(-11, 3)])

    # Classic vector delta hull
    hull = [xform(18, 0), xform(-13, -12), xform(-7, 0), xform(-13, 12)]
    pygame.draw.polygon(surface, scale_color(ship["color"], 0.22), hull)
    pygame.draw.polygon(surface, ship["color"], hull, 3)
    pygame.draw.polygon(surface, WHITE, hull, 1)


def _draw_rock(surface, rock, ox: int, oy: int):
    cx = rock["x"] + ox
    cy = rock["y"] + oy
    ca, sa = math.cos(rock["angle"]), math.sin(rock["angle"])
    pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in rock["shape"]]
    pygame.draw.polygon(surface, scale_color(rock["color"], 0.18), pts)
    pygame.draw.polygon(surface, rock["color"], pts, 3)
    pygame.draw.polygon(surface, WHITE, pts, 1)


def _draw_saucer(surface, saucer, frame: int, ox: int, oy: int):
    cx, cy = int(saucer["x"] + ox), int(saucer["y"] + oy)
    body = [
        (cx - 24, cy),
        (cx - 12, cy - 10),
        (cx + 12, cy - 10),
        (cx + 24, cy),
        (cx + 14, cy + 9),
        (cx - 14, cy + 9),
    ]
    pygame.draw.polygon(surface, scale_color(RED, 0.28), body)
    pygame.draw.polygon(surface, RED, body, 2)
    pygame.draw.line(surface, GOLD, (cx - 22, cy), (cx + 22, cy), 2)
    dome = [(cx - 9, cy - 10), (cx - 5, cy - 17), (cx + 5, cy - 17), (cx + 9, cy - 10)]
    pygame.draw.polygon(surface, WHITE if (frame // 8) % 2 == 0 else CYAN, dome, 2)


def start_asteroids(screen, is_muted, players, p1_name="P1", p2_name="P2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    hud_h = 62
    play_top = hud_h + 6
    play_bottom = HEIGHT - 34
    play_h = play_bottom - play_top

    score_font = get_font(32, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=True)

    starfield = RetroStarfield(WIDTH, HEIGHT, count=115, direction="left")
    particles = ParticleSystem()
    popups = FloatingTextManager()

    def wrap_pos(obj):
        if obj["x"] < 0:
            obj["x"] += WIDTH
        elif obj["x"] >= WIDTH:
            obj["x"] -= WIDTH
        if obj["y"] < play_top:
            obj["y"] += play_h
        elif obj["y"] >= play_bottom:
            obj["y"] -= play_h

    def spawn_wave_rocks(wave_num: int, ships):
        count = min(11, 4 + wave_num)
        rocks = []
        for _ in range(count):
            for _attempt in range(40):
                rx = random.uniform(40, WIDTH - 40)
                ry = random.uniform(play_top + 40, play_bottom - 40)
                if all(math.hypot(rx - s["x"], ry - s["y"]) > 175 for s in ships if s["lives"] > 0):
                    rocks.append(_make_rock(rx, ry, 3, wave_num))
                    break
            else:
                rocks.append(_make_rock(random.choice((50, WIDTH - 50)), play_top + 60, 3, wave_num))
        return rocks

    def reset_game():
        if players == 2:
            ships = [
                _make_ship(WIDTH * 0.38, play_top + play_h * 0.5, CYAN, 1),
                _make_ship(WIDTH * 0.62, play_top + play_h * 0.5, GREEN, 2),
            ]
        else:
            ships = [_make_ship(WIDTH * 0.5, play_top + play_h * 0.5, CYAN, 1)]
        wave = 1
        rocks = spawn_wave_rocks(wave, ships)
        return ships, wave, rocks, [], [], None, 0, 560, False

    ships, wave, rocks, bullets, enemy_bullets, saucer, score, saucer_timer, game_over = reset_game()
    frame_count = 0
    shake = 0
    wave_banner = 90

    def trigger_hyperspace(ship):
        if ship["hyper_cd"] > 0 or ship["lives"] <= 0:
            return
        particles.emit(ship["x"], ship["y"], ship["color"], count=18, speed=5.5, life=20)
        for _ in range(25):
            nx = random.uniform(70, WIDTH - 70)
            ny = random.uniform(play_top + 60, play_bottom - 60)
            if all(math.hypot(nx - r["x"], ny - r["y"]) > r["radius"] + 55 for r in rocks):
                ship["x"], ship["y"] = nx, ny
                break
        ship["vx"] *= 0.25
        ship["vy"] *= 0.25
        ship["invuln"] = max(ship["invuln"], 30)
        ship["hyper_cd"] = 180
        audio.play_sfx("shield", is_muted)
        particles.emit(ship["x"], ship["y"], WHITE, count=18, speed=5.5, life=22)
        popups.add("HYPERSPACE!", ship["x"], ship["y"] - 22, ship["color"], 19, life=30)

    def fire_laser(ship):
        if ship["shoot_cd"] > 0 or ship["lives"] <= 0:
            return
        own_count = sum(1 for b in bullets if b["pid"] == ship["pid"])
        if own_count >= 6:
            return
        a = ship["angle"]
        spd = 12.0
        bullets.append(
            {
                "pid": ship["pid"],
                "x": ship["x"] + math.cos(a) * 18,
                "y": ship["y"] + math.sin(a) * 18,
                "vx": math.cos(a) * spd + ship["vx"] * 0.25,
                "vy": math.sin(a) * spd + ship["vy"] * 0.25,
                "life": 52,
                "color": ship["color"],
            }
        )
        ship["shoot_cd"] = 10
        audio.play_sfx("laser", is_muted)

    def damage_ship(ship):
        nonlocal shake
        ship["lives"] -= 1
        shake = 12
        audio.play_sfx("explosion", is_muted)
        particles.emit(ship["x"], ship["y"], ship["color"], count=28, speed=6.8, life=30)
        popups.add("HULL BREACH!", ship["x"], ship["y"] - 22, RED, 24)
        if ship["lives"] > 0:
            ship["x"] = WIDTH * (0.38 if ship["pid"] == 1 and players == 2 else (0.62 if ship["pid"] == 2 else 0.5))
            ship["y"] = play_top + play_h * 0.5
            ship["vx"] = 0.0
            ship["vy"] = 0.0
            ship["angle"] = -math.pi / 2
            ship["invuln"] = 130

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
                        ships, wave, rocks, bullets, enemy_bullets, saucer, score, saucer_timer, game_over = reset_game()
                        frame_count = 0
                        shake = 0
                        wave_banner = 90
                    elif not game_over:
                        if event.key == pygame.K_s or (players == 1 and event.key == pygame.K_DOWN):
                            trigger_hyperspace(ships[0])
                        elif players == 2 and event.key == pygame.K_DOWN:
                            trigger_hyperspace(ships[1])

            if shake > 0:
                shake -= 1
            if wave_banner > 0:
                wave_banner -= 1

            if not game_over:
                keys = pygame.key.get_pressed()

                # Ship controls & physics
                for ship in ships:
                    if ship["invuln"] > 0:
                        ship["invuln"] -= 1
                    if ship["shoot_cd"] > 0:
                        ship["shoot_cd"] -= 1
                    if ship["hyper_cd"] > 0:
                        ship["hyper_cd"] -= 1
                    if ship["lives"] <= 0:
                        continue

                    if ship["pid"] == 1:
                        rot_l = keys[pygame.K_a] or (players == 1 and keys[pygame.K_LEFT])
                        rot_r = keys[pygame.K_d] or (players == 1 and keys[pygame.K_RIGHT])
                        thrust = keys[pygame.K_w] or (players == 1 and keys[pygame.K_UP])
                        shoot = keys[pygame.K_SPACE] or keys[pygame.K_f]
                    else:
                        rot_l = keys[pygame.K_LEFT]
                        rot_r = keys[pygame.K_RIGHT]
                        thrust = keys[pygame.K_UP]
                        shoot = keys[pygame.K_RETURN] or keys[pygame.K_RSHIFT]

                    if rot_l:
                        ship["angle"] -= 0.082
                    if rot_r:
                        ship["angle"] += 0.082

                    ship["thrusting"] = bool(thrust)
                    if thrust:
                        ship["vx"] += math.cos(ship["angle"]) * 0.27
                        ship["vy"] += math.sin(ship["angle"]) * 0.27
                        spd = math.hypot(ship["vx"], ship["vy"])
                        if spd > 7.8:
                            ship["vx"] = (ship["vx"] / spd) * 7.8
                            ship["vy"] = (ship["vy"] / spd) * 7.8
                        if frame_count % 3 == 0:
                            bx = ship["x"] - math.cos(ship["angle"]) * 14
                            by = ship["y"] - math.sin(ship["angle"]) * 14
                            particles.emit(bx, by, ORANGE, count=2, speed=2.2, life=12, size=3)

                    ship["vx"] *= 0.986
                    ship["vy"] *= 0.986
                    ship["x"] += ship["vx"]
                    ship["y"] += ship["vy"]
                    wrap_pos(ship)

                    if shoot:
                        fire_laser(ship)

                # Update asteroids
                for r in rocks:
                    r["x"] += r["vx"]
                    r["y"] += r["vy"]
                    r["angle"] += r["rot"]
                    wrap_pos(r)

                # Saucer spawning & AI
                if saucer is None:
                    saucer_timer -= 1
                    if saucer_timer <= 0:
                        d = random.choice((-1, 1))
                        saucer = {
                            "x": -30.0 if d == 1 else float(WIDTH + 30),
                            "y": random.uniform(play_top + 65, play_bottom - 65),
                            "vx": 3.4 * d,
                            "vy": random.uniform(-0.8, 0.8),
                            "fire_cd": 65,
                            "turn_cd": 90,
                        }
                        saucer_timer = random.randint(680, 1020)
                else:
                    saucer["x"] += saucer["vx"]
                    saucer["y"] += saucer["vy"]
                    if saucer["y"] < play_top + 36 or saucer["y"] > play_bottom - 36:
                        saucer["vy"] *= -1
                    saucer["turn_cd"] -= 1
                    if saucer["turn_cd"] <= 0:
                        saucer["vy"] = random.uniform(-1.7, 1.7)
                        saucer["turn_cd"] = random.randint(60, 120)
                    if frame_count % 24 == 0:
                        audio.play_sfx("ufo", is_muted)

                    saucer["fire_cd"] -= 1
                    living = [s for s in ships if s["lives"] > 0]
                    if saucer["fire_cd"] <= 0 and living:
                        tgt = random.choice(living)
                        ang = math.atan2(tgt["y"] - saucer["y"], tgt["x"] - saucer["x"]) + random.uniform(-0.18, 0.18)
                        enemy_bullets.append(
                            {
                                "x": saucer["x"],
                                "y": saucer["y"],
                                "vx": math.cos(ang) * 6.2,
                                "vy": math.sin(ang) * 6.2,
                                "life": 95,
                            }
                        )
                        saucer["fire_cd"] = max(42, 85 - wave * 4)
                        audio.play_sfx("laser", is_muted)

                    if saucer["x"] < -60 or saucer["x"] > WIDTH + 60:
                        saucer = None

                # Update player bullets
                for b in bullets[:]:
                    b["x"] += b["vx"]
                    b["y"] += b["vy"]
                    b["life"] -= 1
                    wrap_pos(b)
                    if b["life"] <= 0:
                        bullets.remove(b)
                        continue

                    # Bullet hits saucer
                    if saucer is not None and math.hypot(b["x"] - saucer["x"], b["y"] - saucer["y"]) < 24:
                        bullets.remove(b)
                        score += 250
                        shake = 9
                        audio.play_sfx("explosion", is_muted)
                        particles.emit(saucer["x"], saucer["y"], RED, count=28, speed=6.8, life=30)
                        popups.add("SAUCER +250!", saucer["x"], saucer["y"] - 14, GOLD, 26)
                        saucer = None
                        continue

                    # Bullet hits rock
                    hit_rock = None
                    for r in rocks:
                        if math.hypot(b["x"] - r["x"], b["y"] - r["y"]) < r["radius"] + 3:
                            hit_rock = r
                            break
                    if hit_rock is not None:
                        bullets.remove(b)
                        rocks.remove(hit_rock)
                        score += hit_rock["points"]
                        audio.play_sfx("explosion" if hit_rock["tier"] == 3 else "hit", is_muted)
                        particles.emit(hit_rock["x"], hit_rock["y"], hit_rock["color"], count=16, speed=5.2, life=24)
                        popups.add(f"+{hit_rock['points']}", hit_rock["x"], hit_rock["y"], hit_rock["color"], 19, life=24)
                        if hit_rock["tier"] > 1:
                            for _ in range(2):
                                rocks.append(_make_rock(hit_rock["x"], hit_rock["y"], hit_rock["tier"] - 1, wave))

                # Update enemy saucer bullets
                for eb in enemy_bullets[:]:
                    eb["x"] += eb["vx"]
                    eb["y"] += eb["vy"]
                    eb["life"] -= 1
                    wrap_pos(eb)
                    if eb["life"] <= 0:
                        enemy_bullets.remove(eb)
                        continue
                    for ship in ships:
                        if ship["lives"] > 0 and ship["invuln"] == 0:
                            if math.hypot(eb["x"] - ship["x"], eb["y"] - ship["y"]) < ship["radius"] + 5:
                                enemy_bullets.remove(eb)
                                damage_ship(ship)
                                break

                # Ship vs Rock & Ship vs Saucer collisions
                for ship in ships:
                    if ship["lives"] <= 0 or ship["invuln"] > 0:
                        continue
                    for r in rocks[:]:
                        if math.hypot(ship["x"] - r["x"], ship["y"] - r["y"]) < r["radius"] + ship["radius"] - 3:
                            rocks.remove(r)
                            if r["tier"] > 1:
                                for _ in range(2):
                                    rocks.append(_make_rock(r["x"], r["y"], r["tier"] - 1, wave))
                            damage_ship(ship)
                            break
                    if ship["lives"] > 0 and ship["invuln"] == 0 and saucer is not None:
                        if math.hypot(ship["x"] - saucer["x"], ship["y"] - saucer["y"]) < 26:
                            saucer = None
                            damage_ship(ship)

                # Check game over
                if all(s["lives"] <= 0 for s in ships):
                    game_over = True
                    audio.play_sfx("wrong", is_muted)

                # Next wave when all rocks & saucer cleared
                if not rocks and saucer is None and not game_over:
                    wave += 1
                    bonus = 300 * wave
                    score += bonus
                    rocks = spawn_wave_rocks(wave, ships)
                    for s in ships:
                        if s["lives"] > 0:
                            s["invuln"] = max(s["invuln"], 60)
                    wave_banner = 95
                    audio.play_sfx("levelup", is_muted)
                    popups.add(f"SECTOR {wave}! +{bonus}", WIDTH // 2, HEIGHT // 2 - 40, GOLD, 36, life=70)

            # ================= DRAWING =================
            screen.fill(BG_VOID)
            starfield.update_and_draw(screen, frame_count, speed_mult=0.55)

            ox = random.randint(-shake, shake) if shake > 0 else 0
            oy = random.randint(-shake, shake) if shake > 0 else 0

            # Subtle vector sector perimeter frame
            arena_rect = pygame.Rect(4, play_top, WIDTH - 8, play_h)
            pygame.draw.rect(screen, scale_color(MAGENTA, 0.35), arena_rect, 1)

            # Rocks
            for r in rocks:
                _draw_rock(screen, r, ox, oy)

            # Saucer
            if saucer is not None:
                _draw_saucer(screen, saucer, frame_count, ox, oy)

            # Bullets
            for b in bullets:
                bx, by = int(b["x"] + ox), int(b["y"] + oy)
                pygame.draw.circle(screen, scale_color(b["color"], 0.45), (bx, by), 6)
                pygame.draw.circle(screen, WHITE, (bx, by), 3)

            for eb in enemy_bullets:
                bx, by = int(eb["x"] + ox), int(eb["y"] + oy)
                pygame.draw.circle(screen, RED, (bx, by), 5)
                pygame.draw.circle(screen, GOLD, (bx, by), 2)

            # Ships
            if not game_over:
                for ship in ships:
                    _draw_vector_ship(screen, ship, frame_count, ox, oy)
                    if ship["lives"] > 0 and frame_count <= 260:
                        if ship["pid"] == 1:
                            lbl = "[WASD/ARROWS] + [SPACE]" if players == 1 else "[WASD] + [SPACE]"
                        else:
                            lbl = "[ARROWS] + [ENTER]"
                        draw_retro_text(screen, lbl, tiny_font, SLATE, center=(int(ship["x"]), int(ship["y"] - 28)))

            if wave_banner > 0 and not game_over:
                draw_retro_text(
                    screen,
                    f"ASTEROID BELT — WAVE {wave}",
                    get_font(40, bold=True),
                    MAGENTA,
                    center=(WIDTH // 2, HEIGHT // 2 + 88),
                    glow=True,
                )

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)

            # Top HUD
            draw_hud_bar(screen, hud_h, MAGENTA)
            draw_retro_text(screen, p1_name.upper(), small_font, CYAN, midleft=(24, 21))
            for i in range(ships[0]["lives"]):
                draw_heart(screen, 38 + i * 26, 44, size=10, color=CYAN)

            draw_retro_text(screen, f"SCORE: {score:,}", score_font, GOLD, center=(WIDTH // 2, 24), glow=True)
            draw_retro_text(
                screen,
                f"WAVE {wave}   |   ROCKS: {len(rocks)}",
                tiny_font,
                SLATE,
                center=(WIDTH // 2, 48),
            )

            if players == 2:
                draw_retro_text(screen, p2_name.upper(), small_font, GREEN, midright=(WIDTH - 24, 21))
                for i in range(ships[1]["lives"]):
                    draw_heart(screen, WIDTH - 38 - i * 26, 44, size=10, color=GREEN)
            else:
                hyp_txt = "HYPERSPACE: READY [S]" if ships[0]["hyper_cd"] == 0 else f"WARP: {ships[0]['hyper_cd'] / 60:.1f}s"
                hyp_col = CYAN if ships[0]["hyper_cd"] == 0 else SLATE
                draw_retro_text(screen, hyp_txt, tiny_font, hyp_col, midright=(WIDTH - 24, 32))

            ctrl_hint = (
                "[A/D] ROTATE  |  [W] THRUST  |  [SPACE] FIRE  |  [S] HYPERSPACE  |  [ESC] MENU"
                if players == 1
                else "P1 [WASD + SPACE]  |  P2 [ARROWS + ENTER]  |  [S/DOWN] HYPERSPACE  |  [ESC] MENU"
            )
            draw_footer_hint(screen, ctrl_hint)

            if game_over:
                draw_game_over_modal(
                    screen,
                    "DRIFTING IN SPACE",
                    [
                        (f"FINAL SCORE:  {score:,}", GOLD),
                        (f"SURVIVED TO WAVE {wave}", MAGENTA),
                    ],
                    accent_color=MAGENTA,
                )

            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Asteroids — Blitz and Chips")
    start_asteroids(scr, False, 1, "ACE 1", "ACE 2")
    pygame.quit()

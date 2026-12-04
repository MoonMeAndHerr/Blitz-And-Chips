"""Breakout — Neon Brick Breaker with Power-Ups & Multi-Ball (1P / 2P Co-op)."""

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
    blend_color,
    draw_beveled_block,
    draw_footer_hint,
    draw_game_over_modal,
    draw_heart,
    draw_hud_bar,
    draw_retro_text,
    get_font,
    scale_color,
)

ROW_COLORS = [RED, ORANGE, GOLD, GREEN, CYAN, PURPLE]

POWERUP_META = {
    "WIDE": ("W", CYAN, "WIDE PADDLE!"),
    "MULTI": ("M", MAGENTA, "MULTI-BALL!"),
    "FIRE": ("F", ORANGE, "FIREBALL!"),
    "SLOW": ("S", GOLD, "TIME SLOW!"),
    "LIFE": ("+", GREEN, "+1 LIFE!"),
}


def _build_level_bricks(court: pygame.Rect, level: int):
    """Build colorful retro brick formations that scale with level number."""
    cols = 12
    rows = 6
    pad_x = 34
    gap_x = 6
    gap_y = 6
    usable_w = court.width - pad_x * 2
    brick_w = (usable_w - gap_x * (cols - 1)) // cols
    brick_h = 26
    start_x = court.left + (court.width - (cols * brick_w + (cols - 1) * gap_x)) // 2
    start_y = court.top + 48

    pattern_idx = (level - 1) % 5
    loop_bonus = (level - 1) // 5
    bricks = []

    for r in range(rows):
        for c in range(cols):
            hp = 1
            include = True

            if pattern_idx == 0:
                # Classic full neon rainbow wall
                if r == 0 and level >= 2:
                    hp = 2
            elif pattern_idx == 1:
                # Fortress with battlements & armored upper wall
                if r == 0 and c % 2 == 1:
                    include = False
                elif r in (2, 3) and c in (5, 6):
                    hp = 2
                elif r == 1:
                    hp = 2
            elif pattern_idx == 2:
                # Twin cyber towers with center core
                if c in (3, 8) and r not in (2, 3):
                    include = False
                elif r in (2, 3) and c in (5, 6):
                    hp = 2
                elif r == 0 and c in (0, 1, 2, 9, 10, 11):
                    hp = 2
            elif pattern_idx == 3:
                # Retro alien chevron wave
                dist = abs(c - 5.5)
                if r == 0 and dist > 4.6:
                    include = False
                elif r == 4 and dist < 1.6:
                    include = False
                elif r == 5 and (c % 2 == 0):
                    include = False
                elif r == 2 and dist < 2.6:
                    hp = 2
            else:
                # Diamond matrix with armored shell
                dist = abs(c - 5.5) + abs(r - 2.5) * 1.45
                if dist > 6.2:
                    include = False
                elif 3.2 <= dist <= 4.6:
                    hp = 2
                elif dist < 1.8:
                    hp = 3

            if not include:
                continue

            if loop_bonus > 0 and r == 0:
                hp = min(3, hp + loop_bonus)

            bx = start_x + c * (brick_w + gap_x)
            by = start_y + r * (brick_h + gap_y)
            pts = (rows - r) * 20 + (hp - 1) * 40
            bricks.append(
                {
                    "rect": pygame.Rect(bx, by, brick_w, brick_h),
                    "hp": hp,
                    "max_hp": hp,
                    "color": ROW_COLORS[r % len(ROW_COLORS)],
                    "points": pts,
                    "flash": 0,
                }
            )

    return bricks


def start_breakout(screen, is_muted, players, p1_name="P1", p2_name="P2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    hud_h = 62
    court = pygame.Rect(70, hud_h + 14, WIDTH - 140, HEIGHT - hud_h - 48)

    score_font = get_font(32, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=True)

    starfield = RetroStarfield(WIDTH, HEIGHT, count=75, direction="down")
    particles = ParticleSystem()
    popups = FloatingTextManager()

    base_pad_w = 136 if players == 1 else 124
    pad_h = 16
    pad_spd = 11

    def make_ball(x, y, stuck=True, speed=7.4):
        ang = random.uniform(-0.48, 0.48)
        return {
            "x": float(x),
            "y": float(y),
            "vx": math.sin(ang) * speed,
            "vy": -abs(math.cos(ang) * speed),
            "r": 8,
            "stuck": stuck,
            "trail": [],
        }

    def reset_game():
        p1 = pygame.Rect(court.centerx - base_pad_w // 2, court.bottom - 34, base_pad_w, pad_h)
        p2 = (
            pygame.Rect(court.centerx - base_pad_w // 2, court.bottom - 62, base_pad_w, pad_h)
            if players == 2
            else None
        )
        lvl = 1
        bricks = _build_level_bricks(court, lvl)
        balls = [make_ball(p1.centerx, p1.top - 10, stuck=True, speed=7.4)]
        lives = 3 if players == 1 else 4
        return p1, p2, lvl, bricks, balls, [], 0, lives, 0, 0, 0, 0, False, 0

    (
        p1,
        p2,
        level,
        bricks,
        balls,
        powerups,
        score,
        lives,
        combo,
        wide_timer,
        fire_timer,
        slow_timer,
        game_over,
        clear_banner,
    ) = reset_game()

    frame_count = 0
    shake = 0
    p1_flash = 0
    p2_flash = 0

    def apply_paddle_width():
        target_w = base_pad_w + (50 if wide_timer > 0 else 0)
        for pad in (p1, p2):
            if pad is None:
                continue
            cx = pad.centerx
            pad.width = target_w
            pad.centerx = max(court.left + 8 + target_w // 2, min(court.right - 8 - target_w // 2, cx))

    def launch_stuck_balls():
        launched = False
        for b in balls:
            if b["stuck"]:
                b["stuck"] = False
                spd = 7.4 + min(3.2, (level - 1) * 0.45)
                ang = random.uniform(-0.42, 0.42)
                b["vx"] = math.sin(ang) * spd
                b["vy"] = -abs(math.cos(ang) * spd)
                launched = True
        if launched:
            audio.play_sfx("paddle", is_muted)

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
                        (
                            p1,
                            p2,
                            level,
                            bricks,
                            balls,
                            powerups,
                            score,
                            lives,
                            combo,
                            wide_timer,
                            fire_timer,
                            slow_timer,
                            game_over,
                            clear_banner,
                        ) = reset_game()
                        frame_count = 0
                        shake = 0
                    elif not game_over and event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP, pygame.K_RETURN):
                        launch_stuck_balls()

            if shake > 0:
                shake -= 1
            if p1_flash > 0:
                p1_flash -= 1
            if p2_flash > 0:
                p2_flash -= 1
            if clear_banner > 0:
                clear_banner -= 1

            if not game_over:
                if wide_timer > 0:
                    wide_timer -= 1
                    if wide_timer == 0:
                        apply_paddle_width()
                if fire_timer > 0:
                    fire_timer -= 1
                if slow_timer > 0:
                    slow_timer -= 1

                keys = pygame.key.get_pressed()
                # P1 movement (A/D, plus Arrows in 1P)
                lt1 = keys[pygame.K_a] or (players == 1 and keys[pygame.K_LEFT])
                rt1 = keys[pygame.K_d] or (players == 1 and keys[pygame.K_RIGHT])
                if lt1:
                    p1.x = max(court.left + 8, p1.x - pad_spd)
                if rt1:
                    p1.x = min(court.right - 8 - p1.width, p1.x + pad_spd)

                # P2 movement (Arrows)
                if players == 2 and p2 is not None:
                    if keys[pygame.K_LEFT]:
                        p2.x = max(court.left + 8, p2.x - pad_spd)
                    if keys[pygame.K_RIGHT]:
                        p2.x = min(court.right - 8 - p2.width, p2.x + pad_spd)

                # Update balls with 2 physics substeps to prevent tunneling
                speed_scale = 0.72 if slow_timer > 0 else 1.0
                active_paddles = [(p1, CYAN, 1)] + ([(p2, GREEN, 2)] if players == 2 and p2 is not None else [])

                for b in balls[:]:
                    if b["stuck"]:
                        b["x"] = float(p1.centerx)
                        b["y"] = float(p1.top - b["r"] - 2)
                        continue

                    b["trail"].append((b["x"], b["y"]))
                    if len(b["trail"]) > 10:
                        b["trail"].pop(0)

                    substeps = 2
                    for _ in range(substeps):
                        prev_x, prev_y = b["x"], b["y"]
                        b["x"] += (b["vx"] * speed_scale) / substeps
                        b["y"] += (b["vy"] * speed_scale) / substeps
                        r = b["r"]

                        # Wall bounces
                        if b["x"] - r <= court.left + 4:
                            b["x"] = court.left + 4 + r
                            b["vx"] = abs(b["vx"])
                            audio.play_sfx("wall", is_muted)
                            particles.emit(court.left + 6, b["y"], CYAN, count=6, speed=3.0, life=14)
                        elif b["x"] + r >= court.right - 4:
                            b["x"] = court.right - 4 - r
                            b["vx"] = -abs(b["vx"])
                            audio.play_sfx("wall", is_muted)
                            particles.emit(court.right - 6, b["y"], CYAN, count=6, speed=3.0, life=14)

                        if b["y"] - r <= court.top + 4:
                            b["y"] = court.top + 4 + r
                            b["vy"] = abs(b["vy"])
                            audio.play_sfx("wall", is_muted)
                            particles.emit(b["x"], court.top + 6, ORANGE, count=6, speed=3.0, life=14)

                        ball_rect = pygame.Rect(int(b["x"] - r), int(b["y"] - r), r * 2, r * 2)

                        # Paddle bounces
                        if b["vy"] > 0:
                            for pad, pcol, pid in active_paddles:
                                if ball_rect.colliderect(pad) and prev_y <= pad.bottom:
                                    offset = (b["x"] - pad.centerx) / (pad.width / 2)
                                    offset = max(-1.0, min(1.0, offset))
                                    cur_spd = min(13.0, max(7.2, math.hypot(b["vx"], b["vy"]) * 1.015))
                                    angle = offset * 1.12
                                    b["vx"] = math.sin(angle) * cur_spd
                                    b["vy"] = -max(3.4, abs(math.cos(angle) * cur_spd))
                                    b["y"] = pad.top - r - 1
                                    combo = 0
                                    if pid == 1:
                                        p1_flash = 7
                                    else:
                                        p2_flash = 7
                                    audio.play_sfx("paddle", is_muted)
                                    particles.emit(b["x"], pad.top, pcol, count=10, speed=4.2, life=18)
                                    break

                        # Brick collisions
                        hit_brick = None
                        for br in bricks:
                            if ball_rect.colliderect(br["rect"]):
                                hit_brick = br
                                break

                        if hit_brick is not None:
                            br = hit_brick
                            brect = br["rect"]
                            pierce = fire_timer > 0 and br["hp"] == 1

                            if not pierce:
                                # Determine bounce axis from previous position
                                overlap_l = (b["x"] + r) - brect.left
                                overlap_r = brect.right - (b["x"] - r)
                                overlap_t = (b["y"] + r) - brect.top
                                overlap_b = brect.bottom - (b["y"] - r)
                                min_overlap = min(overlap_l, overlap_r, overlap_t, overlap_b)
                                if min_overlap in (overlap_l, overlap_r):
                                    b["vx"] = -b["vx"]
                                else:
                                    b["vy"] = -b["vy"]

                            br["hp"] -= 2 if fire_timer > 0 else 1
                            br["flash"] = 6
                            if br["hp"] <= 0:
                                bricks.remove(br)
                                combo += 1
                                mult = min(5, 1 + combo // 4)
                                gain = br["points"] * mult
                                score += gain
                                audio.play_sfx("brick", is_muted)
                                particles.emit(brect.centerx, brect.centery, br["color"], count=14, speed=5.2, life=22)
                                if mult > 1 and combo % 4 == 0:
                                    popups.add(f"x{mult} COMBO!", brect.centerx, brect.centery - 10, GOLD, 24)
                                else:
                                    popups.add(f"+{gain}", brect.centerx, brect.centery, br["color"], 19, life=26)

                                # Chance to drop power-up
                                if random.random() < 0.21:
                                    kind = random.choices(
                                        ["WIDE", "MULTI", "FIRE", "SLOW", "LIFE"],
                                        weights=[28, 30, 22, 14, 6],
                                        k=1,
                                    )[0]
                                    powerups.append(
                                        {
                                            "rect": pygame.Rect(brect.centerx - 16, brect.centery - 10, 32, 20),
                                            "kind": kind,
                                            "vy": 3.4,
                                        }
                                    )
                            else:
                                audio.play_sfx("wall", is_muted)
                                particles.emit(brect.centerx, brect.centery, WHITE, count=8, speed=3.8, life=16)
                            break

                    # Ball lost below court
                    if b["y"] - b["r"] > court.bottom + 14:
                        balls.remove(b)

                # All balls lost -> lose a life
                if not balls:
                    lives -= 1
                    combo = 0
                    shake = 10
                    wide_timer = 0
                    fire_timer = 0
                    slow_timer = 0
                    apply_paddle_width()
                    if lives <= 0:
                        game_over = True
                        audio.play_sfx("wrong", is_muted)
                    else:
                        audio.play_sfx("hit", is_muted)
                        popups.add("BALL LOST!", court.centerx, court.centery, RED, 30)
                        balls.append(make_ball(p1.centerx, p1.top - 10, stuck=True))

                # Update falling power-ups
                for pu in powerups[:]:
                    pu["rect"].y += int(pu["vy"])
                    if pu["rect"].top > court.bottom:
                        powerups.remove(pu)
                        continue
                    caught_by = None
                    for pad, pcol, _ in active_paddles:
                        if pu["rect"].colliderect(pad):
                            caught_by = (pad, pcol)
                            break
                    if caught_by:
                        powerups.remove(pu)
                        kind = pu["kind"]
                        _, pcol, label = POWERUP_META[kind]
                        score += 100
                        audio.play_sfx("power", is_muted)
                        particles.emit(pu["rect"].centerx, pu["rect"].centery, pcol, count=18, speed=5.5, life=24)
                        popups.add(label, pu["rect"].centerx, pu["rect"].top - 14, pcol, 24)
                        if kind == "WIDE":
                            wide_timer = 600
                            apply_paddle_width()
                        elif kind == "FIRE":
                            fire_timer = 420
                        elif kind == "SLOW":
                            slow_timer = 420
                        elif kind == "LIFE":
                            lives = min(5, lives + 1)
                        elif kind == "MULTI":
                            base_b = balls[0] if balls else make_ball(p1.centerx, p1.top - 12, stuck=False)
                            base_b["stuck"] = False
                            cur_spd = max(7.4, math.hypot(base_b["vx"], base_b["vy"]))
                            for da in (-0.38, 0.38):
                                if len(balls) < 5:
                                    ang = math.atan2(base_b["vy"], base_b["vx"]) + da
                                    nb = make_ball(base_b["x"], base_b["y"], stuck=False, speed=cur_spd)
                                    nb["vx"] = math.cos(ang) * cur_spd
                                    nb["vy"] = -abs(math.sin(ang) * cur_spd) if abs(math.sin(ang)) > 0.35 else -cur_spd * 0.7
                                    balls.append(nb)

                # Stage clear!
                if not bricks:
                    level += 1
                    stage_bonus = 500 + (level - 1) * 150
                    score += stage_bonus
                    bricks = _build_level_bricks(court, level)
                    powerups.clear()
                    balls = [make_ball(p1.centerx, p1.top - 10, stuck=True, speed=7.4 + min(3.0, (level - 1) * 0.45))]
                    clear_banner = 110
                    audio.play_sfx("levelup", is_muted)
                    popups.add(f"STAGE {level}! +{stage_bonus}", court.centerx, court.centery - 20, GOLD, 34, life=70)

                for br in bricks:
                    if br["flash"] > 0:
                        br["flash"] -= 1

            # ================= DRAWING =================
            screen.fill(BG_VOID)
            starfield.update_and_draw(screen, frame_count, speed_mult=0.65)

            sx = random.randint(-shake, shake) if shake > 0 else 0
            sy = random.randint(-shake, shake) if shake > 0 else 0
            c_draw = court.move(sx, sy)

            # Court backdrop
            pygame.draw.rect(screen, (10, 13, 26), c_draw, border_radius=8)
            for gx in range(c_draw.left + 60, c_draw.right, 60):
                pygame.draw.line(screen, (16, 20, 38), (gx, c_draw.top + 4), (gx, c_draw.bottom - 4), 1)
            for gy in range(c_draw.top + 60, c_draw.bottom, 60):
                pygame.draw.line(screen, (16, 20, 38), (c_draw.left + 4, gy), (c_draw.right - 4, gy), 1)
            pygame.draw.rect(screen, ORANGE, c_draw, 2, border_radius=8)

            # Bricks
            for br in bricks:
                r = br["rect"].move(sx, sy)
                col = WHITE if br["flash"] > 0 else br["color"]
                if br["max_hp"] >= 3:
                    col = GOLD if br["hp"] == 3 else (ORANGE if br["hp"] == 2 else RED)
                elif br["max_hp"] == 2 and br["hp"] == 2:
                    col = blend_color(br["color"], WHITE, 0.32)
                draw_beveled_block(screen, r, col)
                if br["hp"] >= 2:
                    # Armored metallic rim & bolts
                    pygame.draw.rect(screen, WHITE, r.inflate(-4, -4), 1)
                    pygame.draw.rect(screen, WHITE, (r.left + 4, r.centery - 1, 3, 3))
                    pygame.draw.rect(screen, WHITE, (r.right - 7, r.centery - 1, 3, 3))
                elif br["max_hp"] >= 2 and br["hp"] == 1:
                    # Visible crack line on damaged armored brick
                    pygame.draw.lines(
                        screen,
                        BG_VOID,
                        False,
                        [(r.centerx - 8, r.top + 2), (r.centerx - 2, r.centery), (r.centerx + 7, r.bottom - 3)],
                        2,
                    )

            # Falling power-ups
            for pu in powerups:
                r = pu["rect"].move(sx, sy)
                sym, pcol, _ = POWERUP_META[pu["kind"]]
                pygame.draw.rect(screen, scale_color(pcol, 0.3), r.inflate(4, 4), border_radius=8)
                pygame.draw.rect(screen, pcol, r, border_radius=6)
                pygame.draw.rect(screen, WHITE, r, 1, border_radius=6)
                draw_retro_text(screen, sym, tiny_font, BG_VOID, center=r.center, shadow_offset=0)

            # Paddles
            for pad, base_col, fl in ((p1, CYAN, p1_flash), (p2, GREEN, p2_flash)):
                if pad is None:
                    continue
                r = pad.move(sx, sy)
                col = WHITE if fl > 0 else base_col
                pygame.draw.rect(screen, scale_color(base_col, 0.32), r.inflate(8, 6), border_radius=8)
                pygame.draw.rect(screen, col, r, border_radius=5)
                pygame.draw.rect(screen, WHITE, r.inflate(-14, -8), border_radius=3)
                # Glowing end caps
                pygame.draw.rect(screen, GOLD, (r.left + 2, r.top + 3, 6, r.height - 6), border_radius=2)
                pygame.draw.rect(screen, GOLD, (r.right - 8, r.top + 3, 6, r.height - 6), border_radius=2)

            # Balls & trails
            is_fire = fire_timer > 0
            for b in balls:
                for idx, (tx, ty) in enumerate(b["trail"]):
                    ratio = (idx + 1) / len(b["trail"])
                    tr = max(2, int(b["r"] * ratio * 0.8))
                    tcol = ORANGE if is_fire else CYAN
                    pygame.draw.circle(screen, scale_color(tcol, ratio * 0.65), (int(tx + sx), int(ty + sy)), tr)
                bx, by = int(b["x"] + sx), int(b["y"] + sy)
                halo = ORANGE if is_fire else GOLD
                pygame.draw.circle(screen, scale_color(halo, 0.45), (bx, by), b["r"] + 4)
                pygame.draw.circle(screen, GOLD if is_fire else WHITE, (bx, by), b["r"])

            # Launch prompt when ball is stuck
            if not game_over and any(b["stuck"] for b in balls):
                blink = (frame_count // 24) % 2 == 0
                if blink:
                    draw_retro_text(
                        screen,
                        "PRESS [SPACE] TO LAUNCH BALL",
                        small_font,
                        GOLD,
                        center=(c_draw.centerx, c_draw.bottom - 105),
                        glow=True,
                    )

            # Brief stage banner
            if clear_banner > 0 and not game_over:
                draw_retro_text(
                    screen,
                    f"STAGE {level} — READY!",
                    get_font(42, bold=True),
                    GOLD,
                    center=(c_draw.centerx, c_draw.centery + 36),
                    glow=True,
                )

            # Active power-up status pills in bottom-left of court
            pill_x = c_draw.left + 16
            pill_y = c_draw.bottom - 18
            for lbl, tmr, col in (
                ("WIDE", wide_timer, CYAN),
                ("FIRE", fire_timer, ORANGE),
                ("SLOW", slow_timer, GOLD),
            ):
                if tmr > 0:
                    sec = tmr / 60.0
                    draw_retro_text(screen, f"[{lbl} {sec:.1f}s]", tiny_font, col, midleft=(pill_x, pill_y))
                    pill_x += 126

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)

            # Top HUD
            draw_hud_bar(screen, hud_h, ORANGE)
            title_lbl = f"{p1_name.upper()} & {p2_name.upper()}" if players == 2 else p1_name.upper()
            draw_retro_text(screen, title_lbl, small_font, CYAN, midleft=(24, 21))
            for i in range(lives):
                draw_heart(screen, 38 + i * 26, 44, size=10, color=RED)

            draw_retro_text(screen, f"SCORE: {score:,}", score_font, GOLD, center=(WIDTH // 2, 24), glow=True)
            combo_txt = f"STAGE {level}   |   COMBO x{min(5, 1 + combo // 4)}"
            draw_retro_text(screen, combo_txt, tiny_font, SLATE, center=(WIDTH // 2, 48))

            draw_retro_text(screen, f"BRICKS: {len(bricks)}", small_font, ORANGE, midright=(WIDTH - 24, 32))

            ctrl_hint = (
                "[A/D or ARROWS] MOVE  |  [SPACE] LAUNCH  |  [ESC] SAVE & MENU"
                if players == 1
                else "P1 [A/D]  |  P2 [ARROWS]  |  [SPACE] LAUNCH  |  [ESC] SAVE & MENU"
            )
            draw_footer_hint(screen, ctrl_hint)

            if game_over:
                draw_game_over_modal(
                    screen,
                    "GAME OVER",
                    [
                        (f"FINAL SCORE:  {score:,}", GOLD),
                        (f"REACHED STAGE {level}", ORANGE),
                    ],
                    accent_color=ORANGE,
                )

            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Breakout — Blitz and Chips")
    start_breakout(scr, False, 1, "PLAYER 1", "PLAYER 2")
    pygame.quit()

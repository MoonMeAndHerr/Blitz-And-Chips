"""Bomber Blast — Tactical Neon Grid Bomb Arena (1P Drone Waves / 2P Battle)."""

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

CORAL = (255, 105, 85)
TILE_EMPTY = 0
TILE_STEEL = 1
TILE_CRATE = 2

POWERUP_META = {
    "B": ("+BOMB", CYAN),
    "F": ("+FLAME", ORANGE),
    "S": ("+SPEED", GOLD),
}


def start_bomber_blast(screen, is_muted, players, p1_name="P1", p2_name="P2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    hud_h = 64
    cols, rows = 19, 11
    tile = 52
    board_w = cols * tile  # 988
    board_h = rows * tile  # 572
    board_x = (WIDTH - board_w) // 2
    board_y = hud_h + 14
    board_rect = pygame.Rect(board_x, board_y, board_w, board_h)

    score_font = get_font(32, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=True)
    pu_font = get_font(20, bold=True)

    particles = ParticleSystem()
    popups = FloatingTextManager()

    def tile_center(c: int, r: int):
        return (board_x + c * tile + tile // 2, board_y + r * tile + tile // 2)

    def build_arena(stage_num: int):
        grid = [[TILE_EMPTY] * cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                if r == 0 or r == rows - 1 or c == 0 or c == cols - 1 or (r % 2 == 0 and c % 2 == 0):
                    grid[r][c] = TILE_STEEL

        # Keep spawn corners safe for players (and enemies in 1P)
        safe = {
            (1, 1), (2, 1), (1, 2),
            (cols - 2, rows - 2), (cols - 3, rows - 2), (cols - 2, rows - 3),
            (cols - 2, 1), (cols - 3, 1), (cols - 2, 2),
            (1, rows - 2), (2, rows - 2), (1, rows - 3),
        }
        crate_chance = 0.56 if players == 2 else min(0.62, 0.46 + stage_num * 0.03)
        for r in range(1, rows - 1):
            for c in range(1, cols - 1):
                if grid[r][c] == TILE_EMPTY and (c, r) not in safe:
                    if random.random() < crate_chance:
                        grid[r][c] = TILE_CRATE
        return grid

    def make_player(pid: int, c: int, r: int, color):
        cx, cy = tile_center(c, r)
        return {
            "pid": pid,
            "x": float(cx),
            "y": float(cy),
            "color": color,
            "alive": True,
            "lives": 3 if players == 1 else 1,
            "invuln": 60,
            "max_bombs": 1,
            "flame": 2,
            "speed": 3.4,
            "facing": (0, 1),
        }

    def spawn_drones(grid, stage_num: int):
        drones = []
        count = min(9, 3 + stage_num)
        candidates = [
            (c, r)
            for r in range(1, rows - 1)
            for c in range(1, cols - 1)
            if grid[r][c] == TILE_EMPTY and (c + r) >= 8
        ]
        random.shuffle(candidates)
        for i, (dc, dr) in enumerate(candidates[:count]):
            cx, cy = tile_center(dc, dr)
            hunter = stage_num >= 2 and i % 3 == 0
            d = random.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
            drones.append(
                {
                    "x": float(cx),
                    "y": float(cy),
                    "dx": d[0],
                    "dy": d[1],
                    "speed": (2.35 if hunter else 1.85) + min(1.0, (stage_num - 1) * 0.14),
                    "hunter": hunter,
                    "color": RED if hunter else PURPLE,
                }
            )
        return drones

    def setup_stage(stage_num: int, keep_stats=None):
        grid = build_arena(stage_num)
        p_list = [make_player(1, 1, 1, CYAN)]
        if players == 2:
            p_list.append(make_player(2, cols - 2, rows - 2, MAGENTA))
        elif keep_stats is not None:
            p_list[0]["lives"] = keep_stats["lives"]
            p_list[0]["max_bombs"] = keep_stats["max_bombs"]
            p_list[0]["flame"] = keep_stats["flame"]
            p_list[0]["speed"] = keep_stats["speed"]
        drones = [] if players == 2 else spawn_drones(grid, stage_num)
        return grid, p_list, drones, [], [], []

    def reset_match():
        stg = 1
        grid, p_list, drones, bombs, flames, powerups = setup_stage(stg)
        return stg, grid, p_list, drones, bombs, flames, powerups, 0, 0, 0, 0, "", False

    (
        stage,
        grid,
        p_list,
        drones,
        bombs,
        flames,
        powerups,
        score,
        p1_wins,
        p2_wins,
        between_timer,
        banner_msg,
        game_over,
    ) = reset_match()

    win_target = 3
    frame_count = 0
    shake = 0
    stage_banner = 85

    def pixel_to_tile(px: float, py: float):
        c = max(0, min(cols - 1, int((px - board_x) // tile)))
        r = max(0, min(rows - 1, int((py - board_y) // tile)))
        return c, r

    def is_blocked_for(c: int, r: int, pid: int = 0) -> bool:
        if not (0 <= c < cols and 0 <= r < rows):
            return True
        if grid[r][c] != TILE_EMPTY:
            return True
        for bm in bombs:
            if bm["c"] == c and bm["r"] == r and pid not in bm["passable"]:
                return True
        return False

    def move_player(p, dx: int, dy: int):
        if not p["alive"] or (dx == 0 and dy == 0):
            return
        p["facing"] = (dx, dy)
        spd = p["speed"]
        half = 17

        # Try moving along requested axis with smooth Bomberman corner-assist
        nx = p["x"] + dx * spd
        ny = p["y"] + dy * spd

        def collides(tx: float, ty: float) -> bool:
            rect = pygame.Rect(int(tx - half), int(ty - half), half * 2, half * 2)
            c0 = max(0, (rect.left - board_x) // tile)
            c1 = min(cols - 1, (rect.right - 1 - board_x) // tile)
            r0 = max(0, (rect.top - board_y) // tile)
            r1 = min(rows - 1, (rect.bottom - 1 - board_y) // tile)
            for rr in range(r0, r1 + 1):
                for cc in range(c0, c1 + 1):
                    if is_blocked_for(cc, rr, p["pid"]):
                        return True
            return False

        if not collides(nx, ny):
            p["x"], p["y"] = nx, ny
            return

        # Corner nudge assist: slide gently toward tile center perpendicular to motion
        tc, tr = pixel_to_tile(p["x"], p["y"])
        cx, cy = tile_center(tc, tr)
        if dx != 0 and abs(p["y"] - cy) <= 18:
            step = math.copysign(min(spd, abs(cy - p["y"])), cy - p["y"])
            if not collides(p["x"], p["y"] + step):
                p["y"] += step
        elif dy != 0 and abs(p["x"] - cx) <= 18:
            step = math.copysign(min(spd, abs(cx - p["x"])), cx - p["x"])
            if not collides(p["x"] + step, p["y"]):
                p["x"] += step

    def plant_bomb(p):
        if not p["alive"] or between_timer > 0 or game_over:
            return
        active = sum(1 for bm in bombs if bm["owner"] == p["pid"])
        if active >= p["max_bombs"]:
            return
        c, r = pixel_to_tile(p["x"], p["y"])
        if grid[r][c] != TILE_EMPTY or any(bm["c"] == c and bm["r"] == r for bm in bombs):
            return
        # Allow any player currently standing on this tile to walk off cleanly
        passable = {
            pl["pid"]
            for pl in p_list
            if pl["alive"] and pixel_to_tile(pl["x"], pl["y"]) == (c, r)
        }
        bombs.append(
            {
                "c": c,
                "r": r,
                "owner": p["pid"],
                "color": p["color"],
                "fuse": 135,
                "flame": p["flame"],
                "passable": passable,
            }
        )
        audio.play_sfx("bomb", is_muted)

    def detonate_bomb(bm):
        nonlocal score, shake
        if bm not in bombs:
            return
        bombs.remove(bm)
        shake = max(shake, 8)
        audio.play_sfx("explosion", is_muted)
        cx, cy = tile_center(bm["c"], bm["r"])
        particles.emit(cx, cy, ORANGE, count=20, speed=5.5, life=24)

        flame_cells = [(bm["c"], bm["r"])]
        chain_targets = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for step in range(1, bm["flame"] + 1):
                nc, nr = bm["c"] + dx * step, bm["r"] + dy * step
                if not (0 <= nc < cols and 0 <= nr < rows):
                    break
                if grid[nr][nc] == TILE_STEEL:
                    break
                flame_cells.append((nc, nr))
                if grid[nr][nc] == TILE_CRATE:
                    grid[nr][nc] = TILE_EMPTY
                    bx, by = tile_center(nc, nr)
                    particles.emit(bx, by, CORAL, count=12, speed=4.2, life=20)
                    if players == 1:
                        score += 25
                    # Chance to reveal a glowing power-up
                    if random.random() < 0.34:
                        kind = random.choice(("B", "F", "S"))
                        powerups.append({"c": nc, "r": nr, "kind": kind})
                    break
                # Chain-detonate other bombs caught in flame
                for other in bombs:
                    if other["c"] == nc and other["r"] == nr and other not in chain_targets:
                        chain_targets.append(other)

        for fc, fr in flame_cells:
            flames.append({"c": fc, "r": fr, "life": 24, "color": bm["color"]})

        for other in chain_targets:
            detonate_bomb(other)

    try:
        while True:
            frame_count += 1
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return score if players == 1 else None
                    if event.key == pygame.K_r and game_over:
                        (
                            stage,
                            grid,
                            p_list,
                            drones,
                            bombs,
                            flames,
                            powerups,
                            score,
                            p1_wins,
                            p2_wins,
                            between_timer,
                            banner_msg,
                            game_over,
                        ) = reset_match()
                        frame_count = 0
                        shake = 0
                        stage_banner = 85
                    elif not game_over:
                        if event.key in (pygame.K_SPACE, pygame.K_f):
                            plant_bomb(p_list[0])
                        elif players == 2 and event.key in (pygame.K_RETURN, pygame.K_RSHIFT, pygame.K_KP0):
                            plant_bomb(p_list[1])

            if shake > 0:
                shake -= 1
            if stage_banner > 0:
                stage_banner -= 1

            if not game_over:
                if between_timer > 0:
                    between_timer -= 1
                    if between_timer == 0:
                        keep = p_list[0] if players == 1 else None
                        grid, p_list, drones, bombs, flames, powerups = setup_stage(stage, keep_stats=keep)
                        banner_msg = ""
                        stage_banner = 75
                else:
                    keys = pygame.key.get_pressed()

                    # Player 1 movement (WASD + Arrows in 1P)
                    p1 = p_list[0]
                    if p1["invuln"] > 0:
                        p1["invuln"] -= 1
                    dx1 = (1 if (keys[pygame.K_d] or (players == 1 and keys[pygame.K_RIGHT])) else 0) - (
                        1 if (keys[pygame.K_a] or (players == 1 and keys[pygame.K_LEFT])) else 0
                    )
                    dy1 = (1 if (keys[pygame.K_s] or (players == 1 and keys[pygame.K_DOWN])) else 0) - (
                        1 if (keys[pygame.K_w] or (players == 1 and keys[pygame.K_UP])) else 0
                    )
                    if dx1 != 0:
                        move_player(p1, dx1, 0)
                    if dy1 != 0:
                        move_player(p1, 0, dy1)

                    # Player 2 movement (Arrows)
                    if players == 2:
                        p2 = p_list[1]
                        if p2["invuln"] > 0:
                            p2["invuln"] -= 1
                        dx2 = (1 if keys[pygame.K_RIGHT] else 0) - (1 if keys[pygame.K_LEFT] else 0)
                        dy2 = (1 if keys[pygame.K_DOWN] else 0) - (1 if keys[pygame.K_UP] else 0)
                        if dx2 != 0:
                            move_player(p2, dx2, 0)
                        if dy2 != 0:
                            move_player(p2, 0, dy2)

                    # Update bombs passable flags & fuse timers
                    for bm in bombs[:]:
                        b_rect = pygame.Rect(board_x + bm["c"] * tile, board_y + bm["r"] * tile, tile, tile)
                        for pl in p_list:
                            if pl["pid"] in bm["passable"]:
                                p_rect = pygame.Rect(int(pl["x"] - 16), int(pl["y"] - 16), 32, 32)
                                if not p_rect.colliderect(b_rect):
                                    bm["passable"].discard(pl["pid"])
                        bm["fuse"] -= 1
                        if bm["fuse"] <= 0:
                            detonate_bomb(bm)

                    # Update flames
                    for fl in flames[:]:
                        fl["life"] -= 1
                        if fl["life"] <= 0:
                            flames.remove(fl)

                    flame_set = {(fl["c"], fl["r"]) for fl in flames}

                    # Power-up collection (and flames don't instantly burn newly dropped ones unless lingering)
                    for pu in powerups[:]:
                        for pl in p_list:
                            if pl["alive"] and pixel_to_tile(pl["x"], pl["y"]) == (pu["c"], pu["r"]):
                                powerups.remove(pu)
                                lbl, pcol = POWERUP_META[pu["kind"]]
                                if pu["kind"] == "B":
                                    pl["max_bombs"] = min(5, pl["max_bombs"] + 1)
                                elif pu["kind"] == "F":
                                    pl["flame"] = min(6, pl["flame"] + 1)
                                elif pu["kind"] == "S":
                                    pl["speed"] = min(5.0, pl["speed"] + 0.45)
                                if players == 1:
                                    score += 75
                                audio.play_sfx("power", is_muted)
                                px, py = tile_center(pu["c"], pu["r"])
                                particles.emit(px, py, pcol, count=14, speed=4.2, life=20)
                                popups.add(lbl, px, py - 12, pcol, 22)
                                break

                    # Update drones (1P arcade waves)
                    for dr in drones[:]:
                        dc, dr_r = pixel_to_tile(dr["x"], dr["y"])
                        cx, cy = tile_center(dc, dr_r)
                        # Choose turns at tile centers
                        if abs(dr["x"] - cx) <= dr["speed"] and abs(dr["y"] - cy) <= dr["speed"]:
                            opts = []
                            for ndx, ndy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                                if not is_blocked_for(dc + ndx, dr_r + ndy, pid=-1):
                                    opts.append((ndx, ndy))
                            if not opts:
                                dr["dx"], dr["dy"] = 0, 0
                            else:
                                non_rev = [o for o in opts if o != (-dr["dx"], -dr["dy"])] or opts
                                if dr["hunter"] and p1["alive"] and random.random() < 0.65:
                                    # Steer toward Player 1
                                    non_rev.sort(
                                        key=lambda o: math.hypot(
                                            (cx + o[0] * tile) - p1["x"],
                                            (cy + o[1] * tile) - p1["y"],
                                        )
                                    )
                                    chosen = non_rev[0]
                                elif (dr["dx"], dr["dy"]) in non_rev and random.random() < 0.72:
                                    chosen = (dr["dx"], dr["dy"])
                                else:
                                    chosen = random.choice(non_rev)
                                if chosen != (dr["dx"], dr["dy"]):
                                    dr["x"], dr["y"] = float(cx), float(cy)
                                    dr["dx"], dr["dy"] = chosen

                        nx = dr["x"] + dr["dx"] * dr["speed"]
                        ny = dr["y"] + dr["dy"] * dr["speed"]
                        nc, nr = pixel_to_tile(nx + dr["dx"] * 18, ny + dr["dy"] * 18)
                        if is_blocked_for(nc, nr, pid=-1):
                            dr["dx"], dr["dy"] = -dr["dx"], -dr["dy"]
                        else:
                            dr["x"], dr["y"] = nx, ny

                        # Drone caught in explosion!
                        if pixel_to_tile(dr["x"], dr["y"]) in flame_set:
                            drones.remove(dr)
                            pts = 250 if dr["hunter"] else 200
                            score += pts
                            audio.play_sfx("score", is_muted)
                            particles.emit(dr["x"], dr["y"], dr["color"], count=20, speed=5.5, life=24)
                            popups.add(f"+{pts}", dr["x"], dr["y"] - 10, GOLD, 22)

                    # Player hazard checks (flames + drones)
                    for pl in p_list:
                        if not pl["alive"] or pl["invuln"] > 0:
                            continue
                        ptile = pixel_to_tile(pl["x"], pl["y"])
                        hit = ptile in flame_set
                        if not hit and players == 1:
                            for dr in drones:
                                if math.hypot(pl["x"] - dr["x"], pl["y"] - dr["y"]) < 28:
                                    hit = True
                                    break
                        if hit:
                            shake = 11
                            audio.play_sfx("hit", is_muted)
                            particles.emit(pl["x"], pl["y"], pl["color"], count=26, speed=6.0, life=28)
                            if players == 1:
                                pl["lives"] -= 1
                                if pl["lives"] <= 0:
                                    pl["alive"] = False
                                    game_over = True
                                    audio.play_sfx("wrong", is_muted)
                                else:
                                    cx, cy = tile_center(1, 1)
                                    pl["x"], pl["y"] = float(cx), float(cy)
                                    pl["invuln"] = 120
                                    popups.add("BLASTED!", pl["x"], pl["y"] - 18, RED, 24)
                            else:
                                pl["alive"] = False
                                popups.add("ELIMINATED!", pl["x"], pl["y"] - 18, RED, 24)

                    # Round / Stage completion checks
                    if players == 1 and not drones and not game_over:
                        bonus = 500 * stage
                        score += bonus
                        stage += 1
                        banner_msg = f"STAGE CLEAR! +{bonus}"
                        between_timer = 85
                        audio.play_sfx("levelup", is_muted)
                    elif players == 2:
                        a1, a2 = p_list[0]["alive"], p_list[1]["alive"]
                        if not a1 or not a2:
                            if a1 and not a2:
                                p1_wins += 1
                                banner_msg = f"{p1_name.upper()} WINS ROUND {stage}!"
                            elif a2 and not a1:
                                p2_wins += 1
                                banner_msg = f"{p2_name.upper()} WINS ROUND {stage}!"
                            else:
                                banner_msg = "DOUBLE KO — DRAW ROUND!"

                            if p1_wins >= win_target or p2_wins >= win_target:
                                game_over = True
                                audio.play_sfx("levelup", is_muted)
                            else:
                                stage += 1
                                between_timer = 85
                                audio.play_sfx("score", is_muted)

            # ================= DRAWING =================
            screen.fill(BG_VOID)
            ox = random.randint(-shake, shake) if shake > 0 else 0
            oy = random.randint(-shake, shake) if shake > 0 else 0

            b_draw = board_rect.move(ox, oy)
            pygame.draw.rect(screen, (11, 15, 28), b_draw)

            # Grid floor + steel pillars + destructible crates
            for r in range(rows):
                for c in range(cols):
                    rect = pygame.Rect(b_draw.left + c * tile, b_draw.top + r * tile, tile, tile)
                    cell_val = grid[r][c]
                    if cell_val == TILE_STEEL:
                        draw_beveled_block(screen, rect, (52, 62, 92))
                        pygame.draw.rect(screen, (88, 102, 145), rect.inflate(-14, -14), 1)
                    elif cell_val == TILE_CRATE:
                        draw_beveled_block(screen, rect.inflate(-4, -4), (175, 82, 54))
                        pygame.draw.line(
                            screen,
                            (235, 138, 92),
                            (rect.left + 8, rect.top + 8),
                            (rect.right - 8, rect.bottom - 8),
                            2,
                        )
                        pygame.draw.line(
                            screen,
                            (235, 138, 92),
                            (rect.right - 8, rect.top + 8),
                            (rect.left + 8, rect.bottom - 8),
                            2,
                        )
                    else:
                        if (r + c) % 2 == 0:
                            pygame.draw.rect(screen, (15, 20, 36), rect)

            # Power-ups
            for pu in powerups:
                px, py = tile_center(pu["c"], pu["r"])
                px += ox
                py += oy
                _, pcol = POWERUP_META[pu["kind"]]
                bob = int(math.sin(frame_count * 0.15 + pu["c"]) * 3)
                pr = pygame.Rect(px - 15, py - 15 + bob, 30, 30)
                pygame.draw.rect(screen, scale_color(pcol, 0.3), pr.inflate(6, 6), border_radius=7)
                pygame.draw.rect(screen, (16, 20, 38), pr, border_radius=6)
                pygame.draw.rect(screen, pcol, pr, 2, border_radius=6)
                draw_retro_text(screen, pu["kind"], pu_font, pcol, center=pr.center, shadow_offset=1)

            # Ticking Bombs
            for bm in bombs:
                bx, by = tile_center(bm["c"], bm["r"])
                bx += ox
                by += oy
                urg = 1.0 - (bm["fuse"] / 135.0)
                pulse = int(abs(math.sin(frame_count * (0.18 + urg * 0.35))) * 4)
                rad = 15 + pulse
                body_col = RED if (bm["fuse"] < 32 and (frame_count // 4) % 2 == 0) else (34, 38, 58)
                pygame.draw.circle(screen, scale_color(bm["color"], 0.4), (bx, by), rad + 4)
                pygame.draw.circle(screen, body_col, (bx, by), rad)
                pygame.draw.circle(screen, bm["color"], (bx, by), rad, 2)
                pygame.draw.circle(screen, WHITE, (bx - 5, by - 5), 3)
                # Burning spark fuse
                pygame.draw.line(screen, SLATE, (bx + 4, by - rad + 2), (bx + 11, by - rad - 6), 2)
                pygame.draw.circle(screen, GOLD if frame_count % 4 < 2 else ORANGE, (bx + 12, by - rad - 7), 4)

            # Plasma Blast Flames
            for fl in flames:
                ratio = fl["life"] / 24.0
                fx = b_draw.left + fl["c"] * tile
                fy = b_draw.top + fl["r"] * tile
                pad = int((1.0 - ratio) * 10)
                outer = pygame.Rect(fx + pad, fy + pad, tile - pad * 2, tile - pad * 2)
                inner = outer.inflate(-12, -12)
                pygame.draw.rect(screen, ORANGE, outer, border_radius=6)
                if inner.width > 4 and inner.height > 4:
                    pygame.draw.rect(screen, GOLD if ratio > 0.45 else RED, inner, border_radius=4)
                core = outer.inflate(-24, -24)
                if core.width > 2 and core.height > 2:
                    pygame.draw.rect(screen, WHITE, core, border_radius=2)

            # Drones (1P)
            for dr in drones:
                dx_p, dy_p = int(dr["x"] + ox), int(dr["y"] + oy)
                bob = int(math.sin(frame_count * 0.2 + dx_p * 0.05) * 2)
                col = dr["color"]
                pygame.draw.circle(screen, scale_color(col, 0.35), (dx_p, dy_p + bob), 21)
                pygame.draw.circle(screen, col, (dx_p, dy_p + bob), 16)
                pygame.draw.circle(screen, WHITE, (dx_p, dy_p + bob), 16, 2)
                # Glowing visor eyes
                pygame.draw.rect(screen, BG_VOID, (dx_p - 10, dy_p - 5 + bob, 20, 8), border_radius=3)
                eye_col = GOLD if dr["hunter"] else CYAN
                pygame.draw.rect(screen, eye_col, (dx_p - 7, dy_p - 3 + bob, 5, 4))
                pygame.draw.rect(screen, eye_col, (dx_p + 2, dy_p - 3 + bob, 5, 4))

            # Players (Retro cyber bomber avatars)
            for pl in p_list:
                if not pl["alive"]:
                    continue
                if pl["invuln"] > 0 and (pl["invuln"] // 4) % 2 == 0:
                    continue
                px, py = int(pl["x"] + ox), int(pl["y"] + oy)
                col = pl["color"]
                pygame.draw.circle(screen, scale_color(col, 0.35), (px, py), 22)
                # Helmet & body
                pygame.draw.circle(screen, WHITE, (px, py - 2), 16)
                pygame.draw.circle(screen, col, (px, py - 2), 16, 3)
                # Antenna bobble
                pygame.draw.line(screen, col, (px, py - 17), (px, py - 23), 2)
                pygame.draw.circle(screen, GOLD, (px, py - 24), 3)
                # Visor face
                pygame.draw.rect(screen, (18, 22, 42), (px - 10, py - 7, 20, 10), border_radius=4)
                pygame.draw.rect(screen, col, (px - 7, py - 4, 4, 5))
                pygame.draw.rect(screen, col, (px + 3, py - 4, 4, 5))

            pygame.draw.rect(screen, CORAL, b_draw, 2, border_radius=4)

            if not game_over:
                if between_timer > 0 and banner_msg:
                    draw_retro_text(screen, banner_msg, get_font(42, bold=True), GOLD, center=b_draw.center, glow=True)
                elif stage_banner > 0:
                    msg = f"STAGE {stage}  —  BLAST ALL DRONES!" if players == 1 else f"ROUND {stage}  —  BOMBS AWAY!"
                    draw_retro_text(screen, msg, get_font(38, bold=True), CORAL, center=b_draw.center, glow=True)

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)

            # Top HUD
            draw_hud_bar(screen, hud_h, CORAL)
            p1 = p_list[0]
            draw_retro_text(screen, p1_name.upper(), small_font, CYAN, midleft=(24, 20))
            draw_retro_text(
                screen,
                f"BOMBS:{p1['max_bombs']}  FLAME:{p1['flame']}",
                get_font(16, bold=True),
                SLATE,
                midleft=(24, 46),
            )

            if players == 1:
                draw_retro_text(screen, f"SCORE: {score:,}", score_font, GOLD, center=(WIDTH // 2, 23), glow=True)
                draw_retro_text(
                    screen,
                    f"STAGE {stage}   |   DRONES LEFT: {len(drones)}",
                    tiny_font,
                    SLATE,
                    center=(WIDTH // 2, 49),
                )
                draw_retro_text(screen, "LIVES", tiny_font, CYAN, midright=(WIDTH - 125, 32))
                for i in range(p1["lives"]):
                    draw_heart(screen, WIDTH - 98 + i * 28, 32, size=10, color=CYAN)
            else:
                p2 = p_list[1]
                draw_retro_text(
                    screen,
                    f"{p1_wins}   -   {p2_wins}",
                    get_font(40, bold=True),
                    GOLD,
                    center=(WIDTH // 2, 24),
                    glow=True,
                )
                draw_retro_text(screen, f"FIRST TO {win_target} WINS  |  ROUND {stage}", tiny_font, SLATE, center=(WIDTH // 2, 50))
                draw_retro_text(screen, p2_name.upper(), small_font, MAGENTA, midright=(WIDTH - 24, 20))
                draw_retro_text(
                    screen,
                    f"BOMBS:{p2['max_bombs']}  FLAME:{p2['flame']}",
                    get_font(16, bold=True),
                    SLATE,
                    midright=(WIDTH - 24, 46),
                )

            ctrl_hint = (
                "[WASD or ARROWS] MOVE  |  [SPACE] DROP BOMB  |  BLAST CRATES FOR POWER-UPS  |  [ESC] MENU"
                if players == 1
                else "P1 [WASD + SPACE]  |  P2 [ARROWS + ENTER]  |  COLLECT [B][F][S] POWER-UPS  |  [ESC] MENU"
            )
            draw_footer_hint(screen, ctrl_hint)

            if game_over:
                if players == 1:
                    draw_game_over_modal(
                        screen,
                        "OUT OF LIVES",
                        [
                            (f"FINAL SCORE:  {score:,}", GOLD),
                            (f"REACHED STAGE {stage}", CORAL),
                        ],
                        accent_color=CORAL,
                    )
                else:
                    winner = p1_name.upper() if p1_wins >= win_target else p2_name.upper()
                    w_col = CYAN if p1_wins >= win_target else MAGENTA
                    draw_game_over_modal(
                        screen,
                        f"{winner} WINS!",
                        [
                            (f"FINAL MATCH SCORE:  {p1_wins}  -  {p2_wins}", WHITE),
                            ("EXPLOSIVE ARENA CHAMPION!", GOLD),
                        ],
                        accent_color=w_col,
                    )

            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Bomber Blast — Blitz and Chips")
    start_bomber_blast(scr, False, 1, "BOMBER 1", "BOMBER 2")
    pygame.quit()

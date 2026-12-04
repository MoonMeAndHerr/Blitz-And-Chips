"""Light Cycles — Neon Grid Trail Arena with Turbo Boost (1P Tournament / 2P Duel)."""

from collections import deque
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
    draw_footer_hint,
    draw_game_over_modal,
    draw_heart,
    draw_hud_bar,
    draw_retro_text,
    get_font,
    scale_color,
)

LASER_BLUE = (50, 165, 255)
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def _flood_score(grid, cols: int, rows: int, sx: int, sy: int, limit: int = 85) -> int:
    """Fast bounded BFS estimating reachable open area from (sx, sy)."""
    if not (0 <= sx < cols and 0 <= sy < rows) or grid[sy][sx] != 0:
        return 0
    seen = {(sx, sy)}
    q = deque([(sx, sy)])
    while q and len(seen) < limit:
        x, y = q.popleft()
        for dx, dy in DIRS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < cols and 0 <= ny < rows and grid[ny][nx] == 0 and (nx, ny) not in seen:
                seen.add((nx, ny))
                q.append((nx, ny))
    return len(seen)


def _ray_dist(grid, cols: int, rows: int, sx: int, sy: int, dx: int, dy: int, max_d: int = 18) -> int:
    dist = 0
    x, y = sx, sy
    while dist < max_d:
        x += dx
        y += dy
        if not (0 <= x < cols and 0 <= y < rows) or grid[y][x] != 0:
            break
        dist += 1
    return dist


def _choose_ai_dir(cycle, grid, cols: int, rows: int, orbs):
    cx, cy = cycle["x"], cycle["y"]
    cdx, cdy = cycle["dx"], cycle["dy"]
    candidates = []
    for dx, dy in DIRS:
        if (dx, dy) == (-cdx, -cdy):
            continue
        nx, ny = cx + dx, cy + dy
        if not (0 <= nx < cols and 0 <= ny < rows) or grid[ny][nx] != 0:
            continue
        area = _flood_score(grid, cols, rows, nx, ny, limit=90)
        ray = _ray_dist(grid, cols, rows, nx, ny, dx, dy, max_d=16)
        straight_bonus = 2.5 if (dx, dy) == (cdx, cdy) else 0.0
        orb_bonus = 0.0
        if orbs:
            nearest = min(orbs, key=lambda o: abs(o[0] - nx) + abs(o[1] - ny))
            old_d = abs(nearest[0] - cx) + abs(nearest[1] - cy)
            new_d = abs(nearest[0] - nx) + abs(nearest[1] - ny)
            if new_d < old_d:
                orb_bonus = 6.0
        val = area * 2.2 + ray * 1.4 + straight_bonus + orb_bonus + random.uniform(0.0, 2.5)
        candidates.append((val, (dx, dy)))

    if not candidates:
        return (cdx, cdy)
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def start_light_cycles(screen, is_muted, players, p1_name="P1", p2_name="P2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    hud_h = 64
    cell = 10
    cols = 114
    rows = 56
    arena_w = cols * cell  # 1140
    arena_h = rows * cell  # 560
    arena_x = (WIDTH - arena_w) // 2
    arena_y = hud_h + 16
    arena_rect = pygame.Rect(arena_x, arena_y, arena_w, arena_h)

    score_font = get_font(32, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=True)
    big_font = get_font(48, bold=True)

    particles = ParticleSystem()
    popups = FloatingTextManager()

    def make_cycle(cid: int, x: int, y: int, dx: int, dy: int, color, name: str, is_ai: bool):
        return {
            "id": cid,
            "x": x,
            "y": y,
            "dx": dx,
            "dy": dy,
            "turn_q": deque(maxlen=2),
            "color": color,
            "name": name,
            "is_ai": is_ai,
            "alive": True,
            "trail": [(x, y)],
            "boost": 100.0,
            "boosting": False,
        }

    def spawn_orbs(grid, count: int):
        orbs = []
        for _ in range(count * 12):
            if len(orbs) >= count:
                break
            ox = random.randint(6, cols - 7)
            oy = random.randint(6, rows - 7)
            if grid[oy][ox] == 0 and (ox, oy) not in orbs:
                orbs.append((ox, oy))
        return orbs

    def setup_round(round_num: int):
        grid = [[0] * cols for _ in range(rows)]
        cycles = []
        if players == 2:
            c1 = make_cycle(1, 20, rows // 2, 1, 0, CYAN, p1_name.upper(), False)
            c2 = make_cycle(2, cols - 21, rows // 2, -1, 0, MAGENTA, p2_name.upper(), False)
            cycles = [c1, c2]
        else:
            c1 = make_cycle(1, 18, rows // 2, 1, 0, CYAN, p1_name.upper(), False)
            cycles.append(c1)
            ai_count = min(3, round_num)
            ai_spawns = [
                (cols - 19, rows // 2, -1, 0, MAGENTA, "CPU ALPHA"),
                (cols // 2, 10, 0, 1, ORANGE, "CPU BETA"),
                (cols // 2, rows - 11, 0, -1, PURPLE, "CPU GAMMA"),
            ]
            for i in range(ai_count):
                ax, ay, adx, ady, acol, aname = ai_spawns[i]
                cycles.append(make_cycle(i + 2, ax, ay, adx, ady, acol, aname, True))

        for c in cycles:
            grid[c["y"]][c["x"]] = c["id"]

        orbs = spawn_orbs(grid, 3 if players == 1 else 2)
        return grid, cycles, orbs

    def reset_match():
        rnd = 1
        grid, cycles, orbs = setup_round(rnd)
        return rnd, grid, cycles, orbs, 0, 3, 0, 0, 65, 0, "", False

    (
        round_num,
        grid,
        cycles,
        orbs,
        score,
        lives,
        p1_wins,
        p2_wins,
        ready_timer,
        between_timer,
        round_msg,
        match_over,
    ) = reset_match()

    win_target = 3
    frame_count = 0
    move_accum = 0.0
    shake = 0

    def queue_turn(cycle, ndx: int, ndy: int):
        if not cycle["alive"]:
            return
        last_dx, last_dy = cycle["turn_q"][-1] if cycle["turn_q"] else (cycle["dx"], cycle["dy"])
        if (ndx, ndy) == (last_dx, last_dy) or (ndx, ndy) == (-last_dx, -last_dy):
            return
        cycle["turn_q"].append((ndx, ndy))

    def step_cycle(c):
        nonlocal score, shake
        if not c["alive"]:
            return
        if c["is_ai"]:
            c["dx"], c["dy"] = _choose_ai_dir(c, grid, cols, rows, orbs)
        elif c["turn_q"]:
            c["dx"], c["dy"] = c["turn_q"].popleft()

        nx = c["x"] + c["dx"]
        ny = c["y"] + c["dy"]

        if not (0 <= nx < cols and 0 <= ny < rows) or grid[ny][nx] != 0:
            c["alive"] = False
            shake = 10
            px = arena_x + c["x"] * cell + cell // 2
            py = arena_y + c["y"] * cell + cell // 2
            audio.play_sfx("explosion", is_muted)
            particles.emit(px, py, c["color"], count=32, speed=7.0, life=30)
            if players == 1 and c["is_ai"]:
                score += 300
                popups.add("DEREZZED! +300", px, py - 14, GOLD, 24)
            else:
                popups.add("CRASH!", px, py - 14, RED, 24)
            return

        c["x"], c["y"] = nx, ny
        grid[ny][nx] = c["id"]
        c["trail"].append((nx, ny))

        # Check orb pickup (3x3 generous magnetic radius around cell)
        for orb in orbs[:]:
            if abs(orb[0] - nx) <= 1 and abs(orb[1] - ny) <= 1:
                orbs.remove(orb)
                c["boost"] = min(100.0, c["boost"] + 45.0)
                px = arena_x + orb[0] * cell + cell // 2
                py = arena_y + orb[1] * cell + cell // 2
                audio.play_sfx("pickup", is_muted)
                particles.emit(px, py, GOLD, count=14, speed=4.5, life=20)
                if not c["is_ai"] and players == 1:
                    score += 150
                    popups.add("+150 & BOOST", px, py - 10, GOLD, 20)
                else:
                    popups.add("BOOST+", px, py - 10, GOLD, 20)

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
                    if event.key == pygame.K_r and match_over:
                        (
                            round_num,
                            grid,
                            cycles,
                            orbs,
                            score,
                            lives,
                            p1_wins,
                            p2_wins,
                            ready_timer,
                            between_timer,
                            round_msg,
                            match_over,
                        ) = reset_match()
                        frame_count = 0
                        shake = 0
                    elif not match_over and between_timer == 0:
                        # Player 1 turns (WASD + Arrows in 1P)
                        if event.key == pygame.K_w or (players == 1 and event.key == pygame.K_UP):
                            queue_turn(cycles[0], 0, -1)
                        elif event.key == pygame.K_s or (players == 1 and event.key == pygame.K_DOWN):
                            queue_turn(cycles[0], 0, 1)
                        elif event.key == pygame.K_a or (players == 1 and event.key == pygame.K_LEFT):
                            queue_turn(cycles[0], -1, 0)
                        elif event.key == pygame.K_d or (players == 1 and event.key == pygame.K_RIGHT):
                            queue_turn(cycles[0], 1, 0)

                        # Player 2 turns (Arrows)
                        if players == 2:
                            if event.key == pygame.K_UP:
                                queue_turn(cycles[1], 0, -1)
                            elif event.key == pygame.K_DOWN:
                                queue_turn(cycles[1], 0, 1)
                            elif event.key == pygame.K_LEFT:
                                queue_turn(cycles[1], -1, 0)
                            elif event.key == pygame.K_RIGHT:
                                queue_turn(cycles[1], 1, 0)

            if shake > 0:
                shake -= 1

            if not match_over:
                if ready_timer > 0:
                    ready_timer -= 1
                    if ready_timer in (40, 20):
                        audio.play_sfx("tick", is_muted)
                    elif ready_timer == 0:
                        audio.play_sfx("boost", is_muted)
                elif between_timer > 0:
                    between_timer -= 1
                    if between_timer == 0:
                        grid, cycles, orbs = setup_round(round_num)
                        ready_timer = 55
                        round_msg = ""
                else:
                    keys = pygame.key.get_pressed()
                    # Handle turbo boost input & regeneration
                    for c in cycles:
                        if not c["alive"]:
                            c["boosting"] = False
                            continue
                        if c["id"] == 1:
                            want_boost = keys[pygame.K_SPACE] or keys[pygame.K_LSHIFT]
                        elif players == 2 and c["id"] == 2:
                            want_boost = keys[pygame.K_RETURN] or keys[pygame.K_RSHIFT]
                        else:
                            want_boost = False

                        if want_boost and c["boost"] > 4.0:
                            if not c["boosting"]:
                                audio.play_sfx("boost", is_muted)
                            c["boosting"] = True
                            c["boost"] = max(0.0, c["boost"] - 1.5)
                        else:
                            c["boosting"] = False
                            c["boost"] = min(100.0, c["boost"] + 0.35)

                    # Speed scales smoothly with round number
                    base_step = 0.44 + min(0.24, (round_num - 1) * 0.03)
                    move_accum += base_step
                    if move_accum >= 1.0:
                        move_accum -= 1.0
                        for c in cycles:
                            if c["alive"]:
                                step_cycle(c)
                                if c["alive"] and c["boosting"]:
                                    step_cycle(c)
                        if players == 1 and cycles[0]["alive"]:
                            score += 4

                    # Replenish glowing boost orbs periodically
                    if len(orbs) < (3 if players == 1 else 2) and frame_count % 140 == 0:
                        orbs.extend(spawn_orbs(grid, 1))

                    # Check round outcome
                    if players == 1:
                        p1_alive = cycles[0]["alive"]
                        ai_alive = any(c["alive"] for c in cycles[1:])
                        if not p1_alive:
                            lives -= 1
                            if lives <= 0:
                                match_over = True
                                round_msg = "SYSTEM DEREZZED"
                                audio.play_sfx("wrong", is_muted)
                            else:
                                round_msg = f"CRASHED! {lives} LIVES LEFT"
                                between_timer = 75
                        elif not ai_alive:
                            bonus = 400 + round_num * 100
                            score += bonus
                            round_num += 1
                            round_msg = f"GRID CLEARED! +{bonus}"
                            between_timer = 85
                            audio.play_sfx("levelup", is_muted)
                    else:
                        a1, a2 = cycles[0]["alive"], cycles[1]["alive"]
                        if not a1 or not a2:
                            if a1 and not a2:
                                p1_wins += 1
                                round_msg = f"{p1_name.upper()} TAKES ROUND {round_num}!"
                            elif a2 and not a1:
                                p2_wins += 1
                                round_msg = f"{p2_name.upper()} TAKES ROUND {round_num}!"
                            else:
                                round_msg = "DOUBLE DEREZ — DRAW ROUND!"

                            if p1_wins >= win_target or p2_wins >= win_target:
                                match_over = True
                                audio.play_sfx("levelup", is_muted)
                            else:
                                round_num += 1
                                between_timer = 80
                                audio.play_sfx("score", is_muted)

            # ================= DRAWING =================
            screen.fill(BG_VOID)
            ox = random.randint(-shake, shake) if shake > 0 else 0
            oy = random.randint(-shake, shake) if shake > 0 else 0

            a_draw = arena_rect.move(ox, oy)
            pygame.draw.rect(screen, (8, 12, 24), a_draw)

            # Synthwave laser grid lines inside arena
            grid_step = cell * 4
            for gx in range(a_draw.left + grid_step, a_draw.right, grid_step):
                pygame.draw.line(screen, (16, 26, 52), (gx, a_draw.top), (gx, a_draw.bottom), 1)
            for gy in range(a_draw.top + grid_step, a_draw.bottom, grid_step):
                pygame.draw.line(screen, (16, 26, 52), (a_draw.left, gy), (a_draw.right, gy), 1)
            pygame.draw.rect(screen, LASER_BLUE, a_draw, 2, border_radius=4)

            # Glowing boost orbs
            for ox_c, oy_c in orbs:
                px = a_draw.left + ox_c * cell + cell // 2
                py = a_draw.top + oy_c * cell + cell // 2
                pulse = 5 + int(abs(math.sin(frame_count * 0.16)) * 3)
                pygame.draw.circle(screen, scale_color(GOLD, 0.35), (px, py), pulse + 5)
                pygame.draw.circle(screen, GOLD, (px, py), pulse)
                pygame.draw.circle(screen, WHITE, (px, py), 3)

            # Draw glowing light ribbons & cycles
            for c in cycles:
                trail = c["trail"]
                col = c["color"]
                glow_col = scale_color(col, 0.35)
                if len(trail) >= 2:
                    pts = [(a_draw.left + tx * cell + cell // 2, a_draw.top + ty * cell + cell // 2) for tx, ty in trail]
                    pygame.draw.lines(screen, glow_col, False, pts, cell + 4)
                    pygame.draw.lines(screen, col, False, pts, cell - 2)
                    pygame.draw.lines(screen, blend_color(col, WHITE, 0.55), False, pts, 2)

                if c["alive"]:
                    hx = a_draw.left + c["x"] * cell + cell // 2
                    hy = a_draw.top + c["y"] * cell + cell // 2
                    head_col = WHITE if c["boosting"] else blend_color(col, WHITE, 0.35)
                    pygame.draw.circle(screen, scale_color(col, 0.5), (hx, hy), 11 if c["boosting"] else 8)
                    pygame.draw.rect(screen, head_col, (hx - 5, hy - 5, 10, 10), border_radius=2)

            # Countdown / Round Banner overlay
            if not match_over:
                if ready_timer > 0:
                    num = 3 if ready_timer > 40 else (2 if ready_timer > 20 else 1)
                    draw_retro_text(
                        screen,
                        f"ROUND {round_num}  —  GET READY: {num}",
                        big_font,
                        GOLD,
                        center=a_draw.center,
                        glow=True,
                    )
                elif between_timer > 0 and round_msg:
                    draw_retro_text(screen, round_msg, get_font(40, bold=True), GOLD, center=a_draw.center, glow=True)

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)

            # Top HUD
            draw_hud_bar(screen, hud_h, LASER_BLUE)
            draw_retro_text(screen, p1_name.upper(), small_font, CYAN, midleft=(24, 20))
            # P1 Boost bar
            b1_w = 130
            pygame.draw.rect(screen, (18, 24, 44), (24, 40, b1_w, 11), border_radius=3)
            pygame.draw.rect(screen, CYAN, (25, 41, int((b1_w - 2) * (cycles[0]["boost"] / 100.0)), 9), border_radius=2)
            draw_retro_text(screen, "BOOST", get_font(14, bold=True), SLATE, midleft=(24 + b1_w + 8, 45))

            if players == 1:
                draw_retro_text(screen, f"SCORE: {score:,}", score_font, GOLD, center=(WIDTH // 2, 23), glow=True)
                ai_left = sum(1 for c in cycles[1:] if c["alive"])
                draw_retro_text(
                    screen,
                    f"ROUND {round_num}   |   CPU RIVALS LEFT: {ai_left}",
                    tiny_font,
                    SLATE,
                    center=(WIDTH // 2, 49),
                )
                draw_retro_text(screen, "LIVES", tiny_font, CYAN, midright=(WIDTH - 125, 32))
                for i in range(lives):
                    draw_heart(screen, WIDTH - 98 + i * 28, 32, size=10, color=CYAN)
            else:
                draw_retro_text(
                    screen,
                    f"{p1_wins}   -   {p2_wins}",
                    get_font(40, bold=True),
                    GOLD,
                    center=(WIDTH // 2, 24),
                    glow=True,
                )
                draw_retro_text(screen, f"FIRST TO {win_target} WINS  |  ROUND {round_num}", tiny_font, SLATE, center=(WIDTH // 2, 50))
                draw_retro_text(screen, p2_name.upper(), small_font, MAGENTA, midright=(WIDTH - 24, 20))
                b2_x = WIDTH - 24 - b1_w
                pygame.draw.rect(screen, (18, 24, 44), (b2_x, 40, b1_w, 11), border_radius=3)
                pygame.draw.rect(
                    screen,
                    MAGENTA,
                    (b2_x + 1, 41, int((b1_w - 2) * (cycles[1]["boost"] / 100.0)), 9),
                    border_radius=2,
                )
                draw_retro_text(screen, "BOOST", get_font(14, bold=True), SLATE, midright=(b2_x - 8, 45))

            ctrl_hint = (
                "[WASD or ARROWS] TURN  |  HOLD [SPACE] TURBO BOOST  |  BOX IN CPU RIVALS  |  [ESC] MENU"
                if players == 1
                else "P1 [WASD + SPACE]  |  P2 [ARROWS + ENTER]  |  CUT OFF YOUR RIVAL  |  [ESC] MENU"
            )
            draw_footer_hint(screen, ctrl_hint)

            if match_over:
                if players == 1:
                    draw_game_over_modal(
                        screen,
                        "DEREZZED",
                        [
                            (f"FINAL SCORE:  {score:,}", GOLD),
                            (f"REACHED GRID ROUND {round_num}", CYAN),
                        ],
                        accent_color=LASER_BLUE,
                    )
                else:
                    winner = p1_name.upper() if p1_wins >= win_target else p2_name.upper()
                    w_col = CYAN if p1_wins >= win_target else MAGENTA
                    draw_game_over_modal(
                        screen,
                        f"{winner} WINS!",
                        [
                            (f"FINAL MATCH SCORE:  {p1_wins}  -  {p2_wins}", WHITE),
                            ("CHAMPION OF THE LIGHT GRID!", GOLD),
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
    pygame.display.set_caption("Light Cycles — Blitz and Chips")
    start_light_cycles(scr, False, 1, "RIDER 1", "RIDER 2")
    pygame.quit()

"""Frogger — Cyber-Highway & Neon River Hopper (1P / 2P Co-op Race)."""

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

MINT = (45, 240, 185)


def _draw_frog(surface, cx: int, cy: int, color, facing: tuple, hop_anim: int, invuln: int):
    if invuln > 0 and (invuln // 4) % 2 == 0:
        return
    dx, dy = facing
    stretch = 3 if hop_anim > 0 else 0

    # Glow halo
    pygame.draw.circle(surface, scale_color(color, 0.3), (cx, cy), 18 + stretch // 2)

    # Legs tucked or extended based on hop
    leg_col = scale_color(color, 0.72)
    leg_off = 12 + stretch
    if abs(dy) >= abs(dx):
        # Vertical facing
        for sx in (-11, 11):
            pygame.draw.rect(surface, leg_col, (cx + sx - 4, cy - 11, 8, 8), border_radius=2)
            pygame.draw.rect(surface, leg_col, (cx + sx - 4, cy + 4, 8, 9), border_radius=2)
        body = pygame.Rect(cx - 10, cy - 11 - stretch // 2, 20, 22 + stretch)
        pygame.draw.rect(surface, color, body, border_radius=6)
        pygame.draw.rect(surface, WHITE, body, 1, border_radius=6)
        eye_y = cy - 9 if dy <= 0 else cy + 7
        pygame.draw.circle(surface, GOLD, (cx - 5, eye_y), 3)
        pygame.draw.circle(surface, GOLD, (cx + 5, eye_y), 3)
        pygame.draw.circle(surface, BG_VOID, (cx - 5, eye_y), 1)
        pygame.draw.circle(surface, BG_VOID, (cx + 5, eye_y), 1)
    else:
        # Horizontal facing
        for sy in (-11, 11):
            pygame.draw.rect(surface, leg_col, (cx - 11, cy + sy - 4, 8, 8), border_radius=2)
            pygame.draw.rect(surface, leg_col, (cx + 4, cy + sy - 4, 9, 8), border_radius=2)
        body = pygame.Rect(cx - 11 - stretch // 2, cy - 10, 22 + stretch, 20)
        pygame.draw.rect(surface, color, body, border_radius=6)
        pygame.draw.rect(surface, WHITE, body, 1, border_radius=6)
        eye_x = cx + 8 if dx > 0 else cx - 8
        pygame.draw.circle(surface, GOLD, (eye_x, cy - 5), 3)
        pygame.draw.circle(surface, GOLD, (eye_x, cy + 5), 3)
        pygame.draw.circle(surface, BG_VOID, (eye_x, cy - 5), 1)
        pygame.draw.circle(surface, BG_VOID, (eye_x, cy + 5), 1)


def _draw_vehicle(surface, item, board_rect: pygame.Rect):
    r = pygame.Rect(int(item["x"]), item["y"], item["w"], item["h"])
    clipped = r.clip(board_rect)
    if clipped.width <= 0:
        return
    col = item["color"]
    pygame.draw.rect(surface, scale_color(col, 0.3), r.inflate(4, 4), border_radius=7)
    pygame.draw.rect(surface, col, r, border_radius=6)
    pygame.draw.rect(surface, WHITE, r, 1, border_radius=6)

    # Windshield & cab details
    moving_right = item["speed"] > 0
    if item["kind"] == "truck":
        cab_x = r.right - 26 if moving_right else r.left + 4
        pygame.draw.rect(surface, blend_color(col, WHITE, 0.35), (cab_x, r.top + 4, 22, r.height - 8), border_radius=3)
        cargo_x = r.left + 6 if moving_right else r.left + 30
        pygame.draw.rect(surface, scale_color(col, 0.6), (cargo_x, r.top + 5, r.width - 36, r.height - 10), border_radius=2)
    else:
        win_x = r.centerx + (2 if moving_right else -16)
        pygame.draw.rect(surface, (20, 28, 52), (win_x, r.top + 5, 14, r.height - 10), border_radius=3)

    # Headlights & Taillights
    hl_x = r.right - 4 if moving_right else r.left + 1
    tl_x = r.left + 1 if moving_right else r.right - 4
    pygame.draw.rect(surface, GOLD, (hl_x, r.top + 4, 3, 6))
    pygame.draw.rect(surface, GOLD, (hl_x, r.bottom - 10, 3, 6))
    pygame.draw.rect(surface, RED, (tl_x, r.top + 5, 3, 5))
    pygame.draw.rect(surface, RED, (tl_x, r.bottom - 10, 3, 5))


def _draw_river_ride(surface, item, frame: int):
    r = pygame.Rect(int(item["x"]), item["y"], item["w"], item["h"])
    if item["kind"] == "log":
        pygame.draw.rect(surface, (135, 76, 38), r, border_radius=9)
        pygame.draw.rect(surface, (188, 114, 58), r.inflate(-4, -6), border_radius=7)
        pygame.draw.rect(surface, (230, 165, 95), r, 1, border_radius=9)
        # Neon grain stripes
        for gx in range(r.left + 16, r.right - 14, 28):
            pygame.draw.line(surface, (110, 58, 28), (gx, r.top + 8), (gx + 10, r.top + 8), 2)
            pygame.draw.line(surface, (110, 58, 28), (gx + 4, r.bottom - 9), (gx + 14, r.bottom - 9), 2)
    else:
        # Diving turtle pack (2 or 3 turtles)
        state = item["dive_state"]  # "up", "warn", "down"
        count = item["turtles"]
        seg_w = r.width // count
        for i in range(count):
            tcx = r.left + seg_w * i + seg_w // 2
            tcy = r.centery
            if state == "down":
                # Subtle water ripple bubbles where submerged
                rad = 6 + (frame // 8 + i) % 4
                pygame.draw.circle(surface, (60, 175, 220), (tcx, tcy), rad, 1)
            else:
                shell_col = GOLD if (state == "warn" and (frame // 6) % 2 == 0) else (240, 82, 108)
                # Flippers
                pygame.draw.circle(surface, GREEN, (tcx - 10, tcy - 8), 4)
                pygame.draw.circle(surface, GREEN, (tcx - 10, tcy + 8), 4)
                pygame.draw.circle(surface, GREEN, (tcx + 10, tcy - 8), 4)
                pygame.draw.circle(surface, GREEN, (tcx + 10, tcy + 8), 4)
                # Head pointing in swim direction
                hx = tcx + (15 if item["speed"] > 0 else -15)
                pygame.draw.circle(surface, GREEN, (hx, tcy), 5)
                # Shell
                pygame.draw.ellipse(surface, shell_col, (tcx - 13, tcy - 11, 26, 22))
                pygame.draw.ellipse(surface, WHITE, (tcx - 13, tcy - 11, 26, 22), 1)


def start_frogger(screen, is_muted, players, p1_name="P1", p2_name="P2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    hud_h = 62
    cell = 44
    cols = 24
    rows = 13
    board_w = cols * cell  # 1056
    board_h = rows * cell  # 572
    board_x = (WIDTH - board_w) // 2
    board_y = hud_h + 14
    board_rect = pygame.Rect(board_x, board_y, board_w, board_h)

    score_font = get_font(32, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=True)

    particles = ParticleSystem()
    popups = FloatingTextManager()

    # 5 evenly spaced Home Bay centers along row 0
    bay_cols = [2, 7, 12, 16, 21]
    bay_rects = [
        pygame.Rect(board_x + bc * cell - 10, board_y + 4, cell + 20, cell - 8)
        for bc in bay_cols
    ]

    def build_lanes(level: int):
        spd_mult = 1.0 + (level - 1) * 0.16
        # River rows: 1..5
        river_specs = [
            # (row, kind, count, width, base_speed, dir, diver_indices)
            (1, "log", 3, 176, 2.3, 1, ()),
            (2, "turtle", 4, 118, 2.5, -1, (0, 2)),
            (3, "log", 3, 210, 3.0, 1, ()),
            (4, "log", 4, 132, 2.0, -1, ()),
            (5, "turtle", 4, 136, 2.2, 1, (1, 3)),
        ]
        river_items = []
        for row, kind, cnt, w, bspd, d, divers in river_specs:
            spacing = (board_w + w + 110) / cnt
            for i in range(cnt):
                is_diver = i in divers
                river_items.append(
                    {
                        "row": row,
                        "kind": kind,
                        "x": float(board_x - w + i * spacing),
                        "y": board_y + row * cell + 6,
                        "w": w,
                        "h": cell - 12,
                        "speed": bspd * spd_mult * d,
                        "turtles": 3 if w >= 130 else 2,
                        "is_diver": is_diver,
                        "dive_phase": random.randint(0, 340),
                        "dive_state": "up",
                    }
                )

        # Highway rows: 7..11
        road_specs = [
            # (row, kind, count, width, base_speed, dir, color)
            (7, "truck", 3, 126, 2.4, -1, ORANGE),
            (8, "car", 3, 74, 4.0, 1, MAGENTA),
            (9, "car", 4, 68, 2.8, -1, CYAN),
            (10, "truck", 3, 116, 2.2, 1, PURPLE),
            (11, "car", 4, 66, 2.6, -1, RED),
        ]
        road_items = []
        for row, kind, cnt, w, bspd, d, col in road_specs:
            spacing = (board_w + w + 120) / cnt
            for i in range(cnt):
                road_items.append(
                    {
                        "row": row,
                        "kind": kind,
                        "x": float(board_x - w + i * spacing),
                        "y": board_y + row * cell + 6,
                        "w": w,
                        "h": cell - 12,
                        "speed": bspd * spd_mult * d,
                        "color": col,
                    }
                )
        return river_items, road_items

    def make_frog(pid: int, col_color):
        start_col = 8 if (players == 2 and pid == 1) else (15 if pid == 2 else 11)
        return {
            "pid": pid,
            "x": float(board_x + start_col * cell + cell // 2),
            "row": 12,
            "best_row": 12,
            "color": col_color,
            "facing": (0, -1),
            "hop_anim": 0,
            "lives": 3,
            "invuln": 50,
            "score": 0,
        }

    def reset_frog_pos(f):
        start_col = 8 if (players == 2 and f["pid"] == 1) else (15 if f["pid"] == 2 else 11)
        f["x"] = float(board_x + start_col * cell + cell // 2)
        f["row"] = 12
        f["best_row"] = 12
        f["facing"] = (0, -1)
        f["invuln"] = 65

    def reset_game():
        lvl = 1
        river, road = build_lanes(lvl)
        frogs = [make_frog(1, MINT if players == 1 else CYAN)]
        if players == 2:
            frogs.append(make_frog(2, GOLD))
        bays_filled = [False] * 5
        return lvl, river, road, frogs, bays_filled, 0, 35 * 60, -1, 180, False

    level, river_items, road_items, frogs, bays_filled, score, round_timer, fly_bay, fly_timer, game_over = reset_game()
    frame_count = 0
    shake = 0
    stage_banner = 80

    def kill_frog(f, reason: str):
        nonlocal shake
        f["lives"] -= 1
        shake = 9
        audio.play_sfx("hit", is_muted)
        fy = board_y + f["row"] * cell + cell // 2
        particles.emit(f["x"], fy, RED if reason == "SPLAT!" else CYAN, count=22, speed=5.5, life=24)
        popups.add(reason, f["x"], fy - 14, RED, 22)
        if f["lives"] > 0:
            reset_frog_pos(f)

    def try_hop(f, dx: int, dy: int):
        nonlocal score, round_timer, fly_bay
        if f["lives"] <= 0 or game_over:
            return
        nx = f["x"] + dx * cell
        nrow = f["row"] + dy
        if nrow < 0 or nrow >= rows:
            return
        if nx < board_rect.left + 16 or nx > board_rect.right - 16:
            return
        f["x"] = nx
        f["row"] = nrow
        f["facing"] = (dx, dy)
        f["hop_anim"] = 6
        audio.play_sfx("hop", is_muted)

        # Forward progress reward
        if nrow < f["best_row"]:
            f["best_row"] = nrow
            score += 10
            f["score"] += 10

        # Check landing in Home Bay row 0
        if nrow == 0:
            landed = -1
            for idx, br in enumerate(bay_rects):
                if abs(f["x"] - br.centerx) <= cell * 0.85:
                    landed = idx
                    break
            if landed != -1 and not bays_filled[landed]:
                bays_filled[landed] = True
                time_bonus = (round_timer // 60) * 8
                pts = 150 + time_bonus
                if fly_bay == landed:
                    pts += 200
                    fly_bay = -1
                    popups.add("BONUS FLY +200!", bay_rects[landed].centerx, board_y + 42, GOLD, 24)
                score += pts
                f["score"] += pts
                round_timer = 35 * 60
                audio.play_sfx("score", is_muted)
                particles.emit(bay_rects[landed].centerx, bay_rects[landed].centery, MINT, count=24, speed=5.5, life=26)
                popups.add(f"DOCKED! +{pts}", bay_rects[landed].centerx, board_y + 18, MINT, 24)
                reset_frog_pos(f)
            else:
                kill_frog(f, "BLOCKED!")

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
                        level, river_items, road_items, frogs, bays_filled, score, round_timer, fly_bay, fly_timer, game_over = (
                            reset_game()
                        )
                        frame_count = 0
                        shake = 0
                        stage_banner = 80
                    elif not game_over:
                        # Player 1 hops (WASD + Arrows in 1P)
                        if event.key == pygame.K_w or (players == 1 and event.key == pygame.K_UP):
                            try_hop(frogs[0], 0, -1)
                        elif event.key == pygame.K_s or (players == 1 and event.key == pygame.K_DOWN):
                            try_hop(frogs[0], 0, 1)
                        elif event.key == pygame.K_a or (players == 1 and event.key == pygame.K_LEFT):
                            try_hop(frogs[0], -1, 0)
                        elif event.key == pygame.K_d or (players == 1 and event.key == pygame.K_RIGHT):
                            try_hop(frogs[0], 1, 0)

                        # Player 2 hops (Arrows)
                        if players == 2:
                            if event.key == pygame.K_UP:
                                try_hop(frogs[1], 0, -1)
                            elif event.key == pygame.K_DOWN:
                                try_hop(frogs[1], 0, 1)
                            elif event.key == pygame.K_LEFT:
                                try_hop(frogs[1], -1, 0)
                            elif event.key == pygame.K_RIGHT:
                                try_hop(frogs[1], 1, 0)

            if shake > 0:
                shake -= 1
            if stage_banner > 0:
                stage_banner -= 1

            if not game_over:
                # Countdown timer
                round_timer -= 1
                if round_timer <= 0:
                    round_timer = 35 * 60
                    for f in frogs:
                        if f["lives"] > 0:
                            kill_frog(f, "TIME UP!")

                # Bonus cyber-fly in empty home bays
                fly_timer -= 1
                if fly_timer <= 0:
                    open_bays = [i for i, filled in enumerate(bays_filled) if not filled]
                    if fly_bay == -1 and open_bays:
                        fly_bay = random.choice(open_bays)
                        fly_timer = 270
                    else:
                        fly_bay = -1
                        fly_timer = 210

                # Move river logs & diving turtles
                for it in river_items:
                    it["x"] += it["speed"]
                    if it["speed"] > 0 and it["x"] > board_rect.right + 40:
                        it["x"] = board_rect.left - it["w"] - 30
                    elif it["speed"] < 0 and it["x"] + it["w"] < board_rect.left - 40:
                        it["x"] = board_rect.right + 30

                    if it["kind"] == "turtle" and it["is_diver"]:
                        it["dive_phase"] = (it["dive_phase"] + 1) % 360
                        if it["dive_phase"] < 235:
                            it["dive_state"] = "up"
                        elif it["dive_phase"] < 285:
                            it["dive_state"] = "warn"
                        else:
                            it["dive_state"] = "down"

                # Move highway traffic
                for v in road_items:
                    v["x"] += v["speed"]
                    if v["speed"] > 0 and v["x"] > board_rect.right + 40:
                        v["x"] = board_rect.left - v["w"] - 30
                    elif v["speed"] < 0 and v["x"] + v["w"] < board_rect.left - 40:
                        v["x"] = board_rect.right + 30

                # Update frogs & collisions
                for f in frogs:
                    if f["hop_anim"] > 0:
                        f["hop_anim"] -= 1
                    if f["invuln"] > 0:
                        f["invuln"] -= 1
                    if f["lives"] <= 0:
                        continue

                    fy = board_y + f["row"] * cell + cell // 2
                    f_rect = pygame.Rect(int(f["x"] - 13), fy - 13, 26, 26)

                    # Highway rows 7..11
                    if 7 <= f["row"] <= 11 and f["invuln"] == 0:
                        for v in road_items:
                            if v["row"] == f["row"]:
                                v_rect = pygame.Rect(int(v["x"] + 3), v["y"] + 3, v["w"] - 6, v["h"] - 6)
                                if f_rect.colliderect(v_rect):
                                    kill_frog(f, "SPLAT!")
                                    break

                    # River rows 1..5
                    elif 1 <= f["row"] <= 5:
                        on_ride = None
                        for it in river_items:
                            if it["row"] == f["row"] and it["dive_state"] != "down":
                                if it["x"] - 6 <= f["x"] <= it["x"] + it["w"] + 6:
                                    on_ride = it
                                    break
                        if on_ride is not None:
                            f["x"] += on_ride["speed"]
                            if f["x"] < board_rect.left + 10 or f["x"] > board_rect.right - 10:
                                kill_frog(f, "SWEPT AWAY!")
                        elif f["invuln"] == 0:
                            kill_frog(f, "SPLASH!")

                # Stage clear when all 5 bays filled!
                if all(bays_filled):
                    level += 1
                    bonus = 500 + (level - 1) * 150
                    score += bonus
                    bays_filled = [False] * 5
                    fly_bay = -1
                    round_timer = 35 * 60
                    river_items, road_items = build_lanes(level)
                    for f in frogs:
                        if f["lives"] > 0:
                            reset_frog_pos(f)
                    stage_banner = 95
                    audio.play_sfx("levelup", is_muted)
                    popups.add(f"LEVEL {level}! +{bonus}", WIDTH // 2, HEIGHT // 2 - 20, GOLD, 36, life=70)

                if all(f["lives"] <= 0 for f in frogs):
                    game_over = True
                    audio.play_sfx("wrong", is_muted)

            # ================= DRAWING =================
            screen.fill(BG_VOID)
            ox = random.randint(-shake, shake) if shake > 0 else 0
            oy = random.randint(-shake, shake) if shake > 0 else 0

            b_draw = board_rect.move(ox, oy)
            # Clip gameplay art cleanly inside board frame
            screen.set_clip(b_draw)

            # Row 0: Home bay hedges
            pygame.draw.rect(screen, (14, 48, 42), (b_draw.left, b_draw.top, board_w, cell))
            # Rows 1..5: Deep cyber river
            pygame.draw.rect(screen, (10, 26, 62), (b_draw.left, b_draw.top + cell, board_w, cell * 5))
            # Animated water shimmer lines
            for r_i in range(1, 6):
                wy = b_draw.top + r_i * cell + cell // 2
                shift = (frame_count * (1 if r_i % 2 == 0 else -1)) % 64
                for wx in range(b_draw.left - 64, b_draw.right + 64, 64):
                    pygame.draw.line(screen, (18, 48, 102), (wx + shift, wy), (wx + shift + 22, wy), 2)

            # Row 6: Safe median
            med_y = b_draw.top + 6 * cell
            pygame.draw.rect(screen, (26, 22, 54), (b_draw.left, med_y, board_w, cell))
            for cx_m in range(b_draw.left + 12, b_draw.right, 36):
                pygame.draw.polygon(
                    screen,
                    (46, 36, 92),
                    [(cx_m, med_y + 10), (cx_m + 14, med_y + cell // 2), (cx_m, med_y + cell - 10)],
                )

            # Rows 7..11: Cyber highway asphalt + dashed neon lines
            pygame.draw.rect(screen, (15, 17, 28), (b_draw.left, b_draw.top + 7 * cell, board_w, cell * 5))
            for r_i in range(8, 12):
                ly = b_draw.top + r_i * cell
                for lx in range(b_draw.left + 8, b_draw.right, 44):
                    pygame.draw.rect(screen, (48, 56, 86), (lx, ly - 1, 22, 3))

            # Row 12: Safe starting bank
            start_y = b_draw.top + 12 * cell
            pygame.draw.rect(screen, (22, 32, 52), (b_draw.left, start_y, board_w, cell))
            pygame.draw.line(screen, MINT, (b_draw.left, start_y), (b_draw.right, start_y), 2)

            # Home bays (row 0)
            for idx, br in enumerate(bay_rects):
                r = br.move(ox, oy)
                pygame.draw.rect(screen, (8, 22, 50), r, border_radius=6)
                pygame.draw.rect(screen, MINT if not bays_filled[idx] else GOLD, r, 2, border_radius=6)
                if bays_filled[idx]:
                    _draw_frog(screen, r.centerx, r.centery, GOLD, (0, 1), 0, 0)
                elif fly_bay == idx:
                    # Pulsing bonus cyber-fly
                    pulse = 5 + int(abs(math.sin(frame_count * 0.2)) * 3)
                    pygame.draw.circle(screen, GOLD, r.center, pulse)
                    pygame.draw.circle(screen, WHITE, (r.centerx - 5, r.centery - 3), 3)
                    pygame.draw.circle(screen, WHITE, (r.centerx + 5, r.centery - 3), 3)

            # River logs & turtles
            for it in river_items:
                _draw_river_ride(screen, it, frame_count)

            # Highway vehicles
            for v in road_items:
                _draw_vehicle(screen, v, b_draw)

            # Frogs
            if not game_over:
                for f in frogs:
                    if f["lives"] > 0:
                        fy = b_draw.top + f["row"] * cell + cell // 2
                        _draw_frog(screen, int(f["x"] + ox), fy, f["color"], f["facing"], f["hop_anim"], f["invuln"])

            screen.set_clip(None)
            pygame.draw.rect(screen, MINT, b_draw, 2, border_radius=6)

            # Timer bar right beneath board
            bar_w = 340
            bar_x = WIDTH // 2 - bar_w // 2
            bar_y = board_rect.bottom + 8
            ratio = max(0.0, round_timer / (35 * 60))
            bar_col = MINT if ratio > 0.35 else (GOLD if ratio > 0.18 else RED)
            pygame.draw.rect(screen, (18, 22, 38), (bar_x, bar_y, bar_w, 12), border_radius=4)
            pygame.draw.rect(screen, bar_col, (bar_x + 2, bar_y + 2, int((bar_w - 4) * ratio), 8), border_radius=3)
            pygame.draw.rect(screen, SLATE, (bar_x, bar_y, bar_w, 12), 1, border_radius=4)
            draw_retro_text(screen, "TIME", tiny_font, bar_col, midright=(bar_x - 10, bar_y + 6))

            if stage_banner > 0 and not game_over:
                draw_retro_text(
                    screen,
                    f"LEVEL {level}  —  FILL ALL 5 LILY BAYS!",
                    get_font(36, bold=True),
                    GOLD,
                    center=(WIDTH // 2, b_draw.top + 6 * cell + cell // 2),
                    glow=True,
                )

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)

            # Top HUD
            draw_hud_bar(screen, hud_h, MINT)
            p1_lbl = f"{p1_name.upper()} ({frogs[0]['score']:,})" if players == 2 else p1_name.upper()
            draw_retro_text(screen, p1_lbl, small_font, frogs[0]["color"], midleft=(24, 21))
            for i in range(frogs[0]["lives"]):
                draw_heart(screen, 38 + i * 26, 44, size=10, color=frogs[0]["color"])

            draw_retro_text(screen, f"SCORE: {score:,}", score_font, GOLD, center=(WIDTH // 2, 24), glow=True)
            filled_cnt = sum(bays_filled)
            draw_retro_text(
                screen,
                f"LEVEL {level}   |   HOME BAYS: {filled_cnt} / 5",
                tiny_font,
                SLATE,
                center=(WIDTH // 2, 48),
            )

            if players == 2:
                p2_lbl = f"{p2_name.upper()} ({frogs[1]['score']:,})"
                draw_retro_text(screen, p2_lbl, small_font, GOLD, midright=(WIDTH - 24, 21))
                for i in range(frogs[1]["lives"]):
                    draw_heart(screen, WIDTH - 38 - i * 26, 44, size=10, color=GOLD)
            else:
                draw_retro_text(screen, "WATCH DIVING TURTLES!", tiny_font, ORANGE, midright=(WIDTH - 24, 32))

            ctrl_hint = (
                "[WASD or ARROWS] HOP  |  RIDE LOGS & TURTLES  |  [ESC] SAVE & MENU"
                if players == 1
                else "P1 [WASD]  |  P2 [ARROWS]  |  TEAM UP TO FILL ALL 5 BAYS  |  [ESC] MENU"
            )
            draw_footer_hint(screen, ctrl_hint)

            if game_over:
                lines = [
                    (f"FINAL SCORE:  {score:,}", GOLD),
                    (f"REACHED LEVEL {level}", MINT),
                ]
                if players == 2:
                    lines.append((f"{p1_name.upper()}: {frogs[0]['score']:,}   vs   {p2_name.upper()}: {frogs[1]['score']:,}", CYAN))
                draw_game_over_modal(screen, "GAME OVER", lines, accent_color=MINT)

            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Frogger — Blitz and Chips")
    start_frogger(scr, False, 1, "HOPPER 1", "HOPPER 2")
    pygame.quit()

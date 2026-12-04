"""Pacman — 5-Level Neon Retro Maze Chaser (1P / 2P Co-op)."""

import math
import random
import sys
from pathlib import Path
import pygame

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import audio
from core.paths import game_asset
from core.retro_ui import (
    BG_VOID,
    CYAN,
    GOLD,
    GREEN,
    MAGENTA,
    ORANGE,
    RED,
    SLATE,
    WHITE,
    FloatingTextManager,
    ParticleSystem,
    apply_crt_overlay,
    draw_footer_hint,
    draw_game_over_modal,
    draw_hud_bar,
    draw_retro_text,
    get_font,
    scale_color,
)

HALF_MAPS = [
    # Level 1
    [
        "WWWWWWWWWWWWWWWW",
        "W..O..........WW",
        "W.WWWW.WWWWWW.WW",
        "W.WWWW.WWWWWW.WW",
        "W...............",
        "W.WWWW.WW.WWWWWW",
        "W......WW......W",
        "WWWWWW.WWWWWWW W",
        "WWWWWW.WW       ",
        "WWWWWW.WW WWWW  ",
        "W.....    W     ",
        "WWWWWW.WW WWWWWW",
        "W..............W",
        "W.WWWW.WWWWWWW.W",
        "W..O.W.........W",
        "WWWW.W.WW.WWWWWW",
        "W......WW......W",
        "WWWWWWWWWWWWWWWW",
    ],
    # Level 2
    [
        "WWWWWWWWWWWWWWWW",
        "W..O.W........WW",
        "W.WW.W.WWWWWW.WW",
        "W.WW.W.W......WW",
        "W.WW...W.WWWWWWW",
        "W.WWWW.W.......W",
        "W......WWWWWWW.W",
        "WWWWWW.WWWWWWW W",
        "WWWWWW.WW       ",
        "WWWWWW.WW WWWW  ",
        "W.....    W     ",
        "WWWWWW.WW WWWWWW",
        "W......WW......W",
        "W.WWWWWWWWWWWW.W",
        "W..O.....WWWWW.W",
        "WWWWWWWW.W.....W",
        "W........W.WWWWW",
        "WWWWWWWWWWWWWWWW",
    ],
    # Level 3
    [
        "WWWWWWWWWWWWWWWW",
        "W..O.....W....WW",
        "W.WWWWWW.W.WWW.W",
        "W.W......W.W...W",
        "W.W.WWWWWW.W.WWW",
        "W.W......W.W...W",
        "W.WWWWWW.W.WWW.W",
        "WWWWWW.WWWWWWW W",
        "WWWWWW.WW       ",
        "WWWWWW.WW WWWW  ",
        "W.....    W     ",
        "WWWWWW.WW WWWWWW",
        "W.W......W.W...W",
        "W.W.WWWWWW.W.W.W",
        "W.W........W.W.W",
        "W.WWWWWWWWWW.W.W",
        "W..O.........W.W",
        "WWWWWWWWWWWWWWWW",
    ],
    # Level 4
    [
        "WWWWWWWWWWWWWWWW",
        "W..O.W....W...WW",
        "W.WW.W.WW.W.WW.W",
        "W.WW.W.WW.W.WW.W",
        "W..............W",
        "W.WW.W.WW.W.WW.W",
        "W.WW.W.WW.W.WW.W",
        "WWWWWW.WWWWWWW W",
        "WWWWWW.WW       ",
        "WWWWWW.WW WWWW  ",
        "W.....    W     ",
        "WWWWWW.WW WWWWWW",
        "W..............W",
        "W.WW.W.WW.W.WW.W",
        "W.WW.W.WW.W.WW.W",
        "W.WW.W.WW.W.WW.W",
        "W..O.W....W....W",
        "WWWWWWWWWWWWWWWW",
    ],
    # Level 5
    [
        "WWWWWWWWWWWWWWWW",
        "W..O..........WW",
        "W.WWWWWWWWWWWW.W",
        "W.W..........W.W",
        "W.W.WWWWWWWW.W.W",
        "W.W.W......W.W.W",
        "W.W.W.WWWW.W.W.W",
        "WWWWWW.WWWWWWW W",
        "WWWWWW.WW       ",
        "WWWWWW.WW WWWW  ",
        "W.....    W     ",
        "WWWWWW.WW WWWWWW",
        "W.W.W.WWWW.W.W.W",
        "W.W.W......W.W.W",
        "W.W.WWWWWWWW.W.W",
        "W.W..........W.W",
        "W.WWWWWWWWWWWW.W",
        "WWWWWWWWWWWWWWWW",
    ],
]


def start_pacman(screen, is_muted, players, p1_name="Player 1", p2_name="Player 2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted, track_path=game_asset("pacman", "pacman_bg.mp3"), volume=0.4)
    music.start()

    BG_COLOR = (5, 7, 15)
    WALL_FILL = (14, 28, 92)
    WALL_NEON = (55, 130, 255)
    DOT_COLOR = (255, 215, 155)
    P1_COLOR = (255, 230, 45)
    P2_COLOR = (55, 255, 135)
    GHOST_COLORS = [RED, (255, 130, 210), CYAN, ORANGE]
    SCARED_COLOR = (45, 95, 255)

    hud_h = 60
    TILE_SIZE = 34
    MAZE_COLS = 32
    MAZE_ROWS = 18
    MAZE_OX = (WIDTH - MAZE_COLS * TILE_SIZE) // 2
    MAZE_OY = hud_h + 10
    ENTITY_SIZE = 26
    PAD = (TILE_SIZE - ENTITY_SIZE) // 2

    score_font = get_font(30, bold=True)
    small_font = get_font(20, bold=True)
    tiny_font = get_font(16, bold=True)

    particles = ParticleSystem()
    popups = FloatingTextManager()

    def build_level(level_idx):
        layout = [h + h[::-1] for h in HALF_MAPS[level_idx]]
        walls, dots, powers = [], [], []
        for row_idx, row in enumerate(layout):
            for col_idx, tile in enumerate(row):
                x = MAZE_OX + col_idx * TILE_SIZE
                y = MAZE_OY + row_idx * TILE_SIZE
                if tile == "W":
                    walls.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
                elif tile == ".":
                    dots.append(pygame.Rect(x + TILE_SIZE // 2 - 3, y + TILE_SIZE // 2 - 3, 6, 6))
                elif tile == "O":
                    powers.append(pygame.Rect(x + TILE_SIZE // 2 - 8, y + TILE_SIZE // 2 - 8, 16, 16))
        return walls, dots, powers

    def draw_pacman(surface, color, rect, direction, frame):
        center = rect.center
        radius = rect.width // 2
        pygame.draw.circle(surface, scale_color(color, 0.35), center, radius + 3)
        pygame.draw.circle(surface, color, center, radius)

        if direction != (0, 0):
            mouth = abs(math.sin(frame * 0.28)) * 42
            if mouth > 4:
                base_deg = {(1, 0): 0, (-1, 0): 180, (0, 1): 270, (0, -1): 90}.get(direction, 0)
                a1 = math.radians(base_deg + mouth)
                a2 = math.radians(base_deg - mouth)
                r2 = radius + 3
                p1 = (center[0] + r2 * math.cos(a1), center[1] - r2 * math.sin(a1))
                p2 = (center[0] + r2 * math.cos(a2), center[1] - r2 * math.sin(a2))
                pygame.draw.polygon(surface, BG_COLOR, [center, p1, p2])

    def draw_ghost(surface, color, rect, state, direction, frame, scared_left):
        cx, cy = rect.centerx, rect.centery
        r = rect.width // 2
        look_x, look_y = direction[0] * 2, direction[1] * 2

        if state == "DEAD":
            for ex in (rect.left + 8, rect.right - 8):
                pygame.draw.circle(surface, WHITE, (ex, rect.top + 10), 4)
                pygame.draw.circle(surface, (35, 95, 255), (ex + look_x, rect.top + 10 + look_y), 2)
            return

        if state == "SCARED":
            flash_white = scared_left < 120 and (frame // 8) % 2 == 0
            c = WHITE if flash_white else SCARED_COLOR
        else:
            c = color

        pygame.draw.circle(surface, c, (cx, cy - 1), r)
        pygame.draw.rect(surface, c, (rect.left, cy - 1, rect.width, r))
        # Animated wavy skirt
        wobble = 2 if (frame // 7) % 2 == 0 else 0
        sr = max(3, rect.width // 6)
        for idx, fx in enumerate((rect.left + sr, cx, rect.right - sr)):
            dy = wobble if idx % 2 == 0 else -wobble
            pygame.draw.circle(surface, c, (fx, rect.bottom - 2 + dy), sr)

        if state == "SCARED":
            eye_col = RED if (scared_left < 120 and (frame // 8) % 2 == 0) else WHITE
            pygame.draw.circle(surface, eye_col, (rect.left + 8, rect.top + 10), 2)
            pygame.draw.circle(surface, eye_col, (rect.right - 8, rect.top + 10), 2)
            # Wavy scared mouth
            pts = [(rect.left + 5 + i * 4, rect.bottom - 7 + (2 if i % 2 else -1)) for i in range(5)]
            pygame.draw.lines(surface, eye_col, False, pts, 2)
        else:
            for ex in (rect.left + 8, rect.right - 8):
                pygame.draw.circle(surface, WHITE, (ex, rect.top + 10), 4)
                pygame.draw.circle(surface, (20, 45, 190), (ex + look_x, rect.top + 10 + look_y), 2)

    current_level = 1
    max_level = 5
    score = 0
    p1_lives = 3
    p2_lives = 3 if players == 2 else 0
    game_over = False
    game_won = False
    frame_count = 0
    scared_timer = 0
    inv1 = 0
    inv2 = 0

    walls, dots, powers = build_level(0)

    def p1_spawn():
        return (MAZE_OX + 1 * TILE_SIZE + PAD, MAZE_OY + 1 * TILE_SIZE + PAD)

    def p2_spawn():
        return (MAZE_OX + 30 * TILE_SIZE + PAD, MAZE_OY + 1 * TILE_SIZE + PAD)

    p1_rect = pygame.Rect(*p1_spawn(), ENTITY_SIZE, ENTITY_SIZE)
    p2_rect = pygame.Rect(*p2_spawn(), ENTITY_SIZE, ENTITY_SIZE) if players == 2 else None
    p1_dir, p2_dir = (1, 0), (-1, 0)
    p_speed = 4

    ghosts = []

    def spawn_ghosts(level):
        nonlocal ghosts
        ghosts = []
        num_ghosts = 3 + level
        for i in range(num_ghosts):
            gx = MAZE_OX + (14 + i % 4) * TILE_SIZE + PAD
            gy = MAZE_OY + 8 * TILE_SIZE + PAD
            ghosts.append(
                {
                    "id": i,
                    "rect": pygame.Rect(gx, gy, ENTITY_SIZE, ENTITY_SIZE),
                    "dir": random.choice([(1, 0), (-1, 0), (0, 1), (0, -1)]),
                    "color": GHOST_COLORS[i % len(GHOST_COLORS)],
                    "state": "NORMAL",
                    "dead_timer": 0,
                }
            )

    spawn_ghosts(current_level)

    def move_entity(rect, dx, dy, speed):
        rect.x += int(round(dx * speed))
        for wall in walls:
            if rect.colliderect(wall):
                if dx > 0:
                    rect.right = wall.left
                elif dx < 0:
                    rect.left = wall.right

        rect.y += int(round(dy * speed))
        for wall in walls:
            if rect.colliderect(wall):
                if dy > 0:
                    rect.bottom = wall.top
                elif dy < 0:
                    rect.top = wall.bottom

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
                    if event.key == pygame.K_r and (game_over or game_won):
                        current_level, score, game_over, game_won, frame_count = 1, 0, False, False, 0
                        p1_lives = 3
                        p2_lives = 3 if players == 2 else 0
                        scared_timer = 0
                        inv1 = inv2 = 0
                        walls, dots, powers = build_level(0)
                        spawn_ghosts(current_level)
                        p1_rect.topleft = p1_spawn()
                        if players == 2 and p2_rect is not None:
                            p2_rect.topleft = p2_spawn()

            if inv1 > 0:
                inv1 -= 1
            if inv2 > 0:
                inv2 -= 1

            keys = pygame.key.get_pressed()

            if not game_over and not game_won:
                # Player 1 movement (1P supports WASD + Arrows)
                if p1_lives > 0:
                    dx1, dy1 = 0, 0
                    if keys[pygame.K_w] or (players == 1 and keys[pygame.K_UP]):
                        dy1 = -1
                        p1_dir = (0, -1)
                    elif keys[pygame.K_s] or (players == 1 and keys[pygame.K_DOWN]):
                        dy1 = 1
                        p1_dir = (0, 1)
                    if keys[pygame.K_a] or (players == 1 and keys[pygame.K_LEFT]):
                        dx1 = -1
                        p1_dir = (-1, 0)
                    elif keys[pygame.K_d] or (players == 1 and keys[pygame.K_RIGHT]):
                        dx1 = 1
                        p1_dir = (1, 0)
                    move_entity(p1_rect, dx1, dy1, p_speed)

                # Player 2 movement
                if players == 2 and p2_lives > 0 and p2_rect is not None:
                    dx2, dy2 = 0, 0
                    if keys[pygame.K_UP]:
                        dy2 = -1
                        p2_dir = (0, -1)
                    elif keys[pygame.K_DOWN]:
                        dy2 = 1
                        p2_dir = (0, 1)
                    if keys[pygame.K_LEFT]:
                        dx2 = -1
                        p2_dir = (-1, 0)
                    elif keys[pygame.K_RIGHT]:
                        dx2 = 1
                        p2_dir = (1, 0)
                    move_entity(p2_rect, dx2, dy2, p_speed)

                if scared_timer > 0:
                    scared_timer -= 1
                    if scared_timer == 0:
                        for g in ghosts:
                            if g["state"] == "SCARED":
                                g["state"] = "NORMAL"

                # Eat dots
                for dot in dots[:]:
                    if (p1_lives > 0 and p1_rect.colliderect(dot)) or (
                        players == 2 and p2_lives > 0 and p2_rect is not None and p2_rect.colliderect(dot)
                    ):
                        dots.remove(dot)
                        score += 10

                # Eat power pellets
                for p_pellet in powers[:]:
                    if (p1_lives > 0 and p1_rect.colliderect(p_pellet)) or (
                        players == 2 and p2_lives > 0 and p2_rect is not None and p2_rect.colliderect(p_pellet)
                    ):
                        powers.remove(p_pellet)
                        score += 50
                        scared_timer = 540
                        audio.play_sfx("power", is_muted)
                        particles.emit(p_pellet.centerx, p_pellet.centery, CYAN, count=18, speed=5.0, life=24)
                        popups.add("POWER MODE!", p_pellet.centerx, p_pellet.centery - 12, CYAN, 22)
                        for g in ghosts:
                            if g["state"] == "NORMAL":
                                g["state"] = "SCARED"

                # Level clear
                if not dots and not powers:
                    current_level += 1
                    audio.play_sfx("levelup", is_muted)
                    if current_level > max_level:
                        game_won = True
                    else:
                        walls, dots, powers = build_level(current_level - 1)
                        spawn_ghosts(current_level)
                        if p1_lives > 0:
                            p1_rect.topleft = p1_spawn()
                        if players == 2 and p2_lives > 0 and p2_rect is not None:
                            p2_rect.topleft = p2_spawn()
                        scared_timer = 0
                        popups.add(f"LEVEL {current_level}!", WIDTH // 2, HEIGHT // 2, GOLD, 38, life=55)

                # Ghosts AI & collisions
                ghost_base_speed = 2.6 + (current_level - 1) * 0.45
                for g in ghosts:
                    if g["state"] == "DEAD":
                        g["dead_timer"] -= 1
                        if g["dead_timer"] <= 0:
                            g["state"] = "NORMAL"
                            g["rect"].topleft = (
                                MAZE_OX + (14 + g["id"] % 4) * TILE_SIZE + PAD,
                                MAZE_OY + 8 * TILE_SIZE + PAD,
                            )
                        continue

                    spd = ghost_base_speed * 0.65 if g["state"] == "SCARED" else ghost_base_speed
                    old_x, old_y = g["rect"].x, g["rect"].y
                    move_entity(g["rect"], g["dir"][0], g["dir"][1], spd)

                    if g["rect"].x == old_x and g["rect"].y == old_y:
                        directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
                        if g["dir"] in directions:
                            directions.remove(g["dir"])
                        rev = (-g["dir"][0], -g["dir"][1])
                        if rev in directions:
                            directions.remove(rev)
                        g["dir"] = random.choice(directions) if directions else rev

                    # P1 collision
                    if p1_lives > 0 and g["rect"].colliderect(p1_rect):
                        if g["state"] == "SCARED":
                            g["state"] = "DEAD"
                            g["dead_timer"] = 280
                            score += 200
                            audio.play_sfx("score", is_muted)
                            particles.emit(g["rect"].centerx, g["rect"].centery, CYAN, count=18, speed=5.0, life=24)
                            popups.add("+200", g["rect"].centerx, g["rect"].top - 8, GOLD, 24)
                        elif g["state"] == "NORMAL" and inv1 == 0:
                            p1_lives -= 1
                            inv1 = 80
                            audio.play_sfx("hit", is_muted)
                            particles.emit(p1_rect.centerx, p1_rect.centery, P1_COLOR, count=22, speed=5.5, life=26)
                            if p1_lives > 0:
                                p1_rect.topleft = p1_spawn()

                    # P2 collision
                    if players == 2 and p2_lives > 0 and p2_rect is not None and g["rect"].colliderect(p2_rect):
                        if g["state"] == "SCARED":
                            g["state"] = "DEAD"
                            g["dead_timer"] = 280
                            score += 200
                            audio.play_sfx("score", is_muted)
                            particles.emit(g["rect"].centerx, g["rect"].centery, CYAN, count=18, speed=5.0, life=24)
                            popups.add("+200", g["rect"].centerx, g["rect"].top - 8, GOLD, 24)
                        elif g["state"] == "NORMAL" and inv2 == 0:
                            p2_lives -= 1
                            inv2 = 80
                            audio.play_sfx("hit", is_muted)
                            particles.emit(p2_rect.centerx, p2_rect.centery, P2_COLOR, count=22, speed=5.5, life=26)
                            if p2_lives > 0:
                                p2_rect.topleft = p2_spawn()

                if p1_lives <= 0 and (players == 1 or p2_lives <= 0):
                    game_over = True
                    audio.play_sfx("wrong", is_muted)

            # ================= DRAWING =================
            screen.fill(BG_COLOR)

            # Maze outer neon frame
            maze_rect = pygame.Rect(MAZE_OX - 4, MAZE_OY - 4, MAZE_COLS * TILE_SIZE + 8, MAZE_ROWS * TILE_SIZE + 8)
            pygame.draw.rect(screen, (8, 12, 26), maze_rect, border_radius=6)
            pygame.draw.rect(screen, WALL_NEON, maze_rect, 2, border_radius=6)

            for wall in walls:
                pygame.draw.rect(screen, WALL_FILL, wall, border_radius=5)
                pygame.draw.rect(screen, WALL_NEON, wall.inflate(-4, -4), 2, border_radius=4)

            for dot in dots:
                pygame.draw.rect(screen, DOT_COLOR, dot, border_radius=2)

            pulse = 1 + int(abs(math.sin(frame_count * 0.14)) * 3)
            for p in powers:
                pygame.draw.circle(screen, scale_color(CYAN, 0.35), p.center, 10 + pulse)
                pygame.draw.circle(screen, WHITE, p.center, 6 + pulse // 2)

            if not game_over and not game_won:
                if p1_lives > 0 and (inv1 == 0 or (inv1 // 4) % 2 == 0):
                    draw_pacman(screen, P1_COLOR, p1_rect, p1_dir, frame_count)
                if players == 2 and p2_lives > 0 and p2_rect is not None and (inv2 == 0 or (inv2 // 4) % 2 == 0):
                    draw_pacman(screen, P2_COLOR, p2_rect, p2_dir, frame_count)
                for g in ghosts:
                    draw_ghost(screen, g["color"], g["rect"], g["state"], g["dir"], frame_count, scared_timer)

                # Controls / Name Tag
                if frame_count <= 260:
                    if p1_lives > 0:
                        lbl = "[WASD/ARROWS]" if players == 1 else "[WASD]"
                        draw_retro_text(screen, lbl, tiny_font, SLATE, center=(p1_rect.centerx, p1_rect.top - 12))
                    if players == 2 and p2_lives > 0 and p2_rect is not None:
                        draw_retro_text(screen, "[ARROWS]", tiny_font, SLATE, center=(p2_rect.centerx, p2_rect.top - 12))
                else:
                    if p1_lives > 0:
                        draw_retro_text(screen, p1_name.upper(), tiny_font, P1_COLOR, center=(p1_rect.centerx, p1_rect.top - 12))
                    if players == 2 and p2_lives > 0 and p2_rect is not None:
                        draw_retro_text(screen, p2_name.upper(), tiny_font, P2_COLOR, center=(p2_rect.centerx, p2_rect.top - 12))

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)

            # Top HUD Bar (cleanly above the maze!)
            draw_hud_bar(screen, hud_h, GOLD)
            draw_retro_text(screen, f"SCORE: {score:,}", score_font, WHITE, midleft=(26, 30))

            # P1 mini Pac-Man lives
            for i in range(p1_lives):
                lx, ly = 285 + i * 32, 30
                pygame.draw.circle(screen, P1_COLOR, (lx, ly), 11)
                pygame.draw.polygon(screen, (8, 10, 22), [(lx, ly), (lx + 12, ly - 6), (lx + 12, ly + 6)])

            draw_retro_text(screen, f"LEVEL {current_level} / {max_level}", score_font, GOLD, center=(WIDTH // 2, 24), glow=True)
            if scared_timer > 0:
                ratio = scared_timer / 540.0
                bar_w = 180
                bar_x = WIDTH // 2 - bar_w // 2
                pygame.draw.rect(screen, (25, 32, 55), (bar_x, 45, bar_w, 8), border_radius=3)
                pygame.draw.rect(screen, CYAN, (bar_x, 45, int(bar_w * ratio), 8), border_radius=3)
            else:
                draw_retro_text(screen, f"PELLETS LEFT: {len(dots) + len(powers)}", tiny_font, SLATE, center=(WIDTH // 2, 48))

            if players == 2:
                draw_retro_text(screen, p2_name.upper(), small_font, P2_COLOR, midright=(WIDTH - 24, 22))
                for i in range(p2_lives):
                    lx, ly = WIDTH - 36 - i * 32, 44
                    pygame.draw.circle(screen, P2_COLOR, (lx, ly), 9)
                    pygame.draw.polygon(screen, (8, 10, 22), [(lx, ly), (lx - 10, ly - 5), (lx - 10, ly + 5)])

            draw_footer_hint(screen, "EAT ALL DOTS & HUNT SCARED GHOSTS  |  [ESC] MENU")

            if game_over or game_won:
                draw_game_over_modal(
                    screen,
                    "MAZE CONQUERED!" if game_won else "GAME OVER",
                    [
                        (f"FINAL SCORE:  {score:,}", GOLD),
                        (f"REACHED LEVEL {min(current_level, max_level)} / {max_level}", CYAN),
                    ],
                    accent_color=GOLD if game_won else RED,
                )

            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Pacman — Blitz and Chips")
    start_pacman(scr, False, 1, "PLAYER 1", "PLAYER 2")
    pygame.quit()

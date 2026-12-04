"""Tetris — Retro Arcade Block Stacker (1P / 2P Garbage Attack Battle)."""

import random
import sys
from pathlib import Path
import pygame

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from core import audio
from core.paths import game_asset
from core.retro_ui import (
    BG_PANEL_DARK,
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
    draw_beveled_block,
    draw_footer_hint,
    draw_game_over_modal,
    draw_hud_bar,
    draw_panel,
    draw_retro_text,
    get_font,
    scale_color,
)

SHAPES = [
    [(-1, 0), (0, 0), (1, 0), (2, 0)],    # I (Cyan)
    [(-1, -1), (-1, 0), (0, 0), (1, 0)],  # J (Blue)
    [(1, -1), (-1, 0), (0, 0), (1, 0)],   # L (Orange)
    [(0, 0), (1, 0), (0, 1), (1, 1)],     # O (Yellow)
    [(0, -1), (1, -1), (-1, 0), (0, 0)],  # S (Green)
    [(0, -1), (-1, 0), (0, 0), (1, 0)],   # T (Purple)
    [(-1, -1), (0, -1), (0, 0), (1, 0)],  # Z (Red)
]
COLORS = [
    CYAN,
    (75, 130, 255),
    ORANGE,
    GOLD,
    GREEN,
    PURPLE,
    RED,
]
GARBAGE_COLOR = (105, 112, 135)
CLEAR_LABELS = {1: "SINGLE +100", 2: "DOUBLE +300", 3: "TRIPLE +500", 4: "TETRIS!! +800"}


def start_tetris(screen, is_muted, players, p1_name="Player 1", p2_name="Player 2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted, track_path=game_asset("tetris", "tetris_bg.wav"), volume=0.38)
    music.start()

    name_font = get_font(24, bold=True)
    small_font = get_font(20, bold=True)
    tiny_font = get_font(17, bold=False)

    particles = ParticleSystem()
    popups = FloatingTextManager()

    class TetrisBoard:
        def __init__(self, offset_x, offset_y, title, accent):
            self.cols, self.rows = 10, 20
            self.cell_size = 27
            self.offset_x = offset_x
            self.offset_y = offset_y
            self.title = title
            self.accent = accent
            self.reset()

        def reset(self):
            self.grid = [[None for _ in range(self.cols)] for _ in range(self.rows)]
            self.score = 0
            self.lines_total = 0
            self.level = 1
            self.game_over = False
            self.fall_time = 0
            self.fall_speed = 500
            self.clear_flash = 0
            self.bag = []
            self.next_idx = self._draw_from_bag()
            self.spawn_piece()

        def _draw_from_bag(self):
            if not self.bag:
                self.bag = list(range(7))
                random.shuffle(self.bag)
            return self.bag.pop()

        def spawn_piece(self):
            idx = self.next_idx
            self.piece_idx = idx
            self.piece = [list(pos) for pos in SHAPES[idx]]
            self.piece_color = COLORS[idx]
            self.piece_x, self.piece_y = 4, 1
            self.next_idx = self._draw_from_bag()

            if not self.is_valid(self.piece_x, self.piece_y, self.piece):
                self.game_over = True
                audio.play_sfx("wrong", is_muted)

        def is_valid(self, px, py, shape):
            for dx, dy in shape:
                x, y = px + dx, py + dy
                if x < 0 or x >= self.cols or y >= self.rows:
                    return False
                if y >= 0 and self.grid[y][x] is not None:
                    return False
            return True

        def rotate(self):
            if self.piece_idx == 3:  # O-shape
                return
            new_shape = [[-dy, dx] for dx, dy in self.piece]
            # Try basic wall-kicks for snappy arcade rotation
            for kick_x in (0, -1, 1, -2, 2):
                if self.is_valid(self.piece_x + kick_x, self.piece_y, new_shape):
                    self.piece_x += kick_x
                    self.piece = new_shape
                    audio.play_sfx("rotate", is_muted)
                    return

        def move(self, dx, dy):
            if self.is_valid(self.piece_x + dx, self.piece_y + dy, self.piece):
                self.piece_x += dx
                self.piece_y += dy
                return True
            return False

        def ghost_y(self):
            gy = self.piece_y
            while self.is_valid(self.piece_x, gy + 1, self.piece):
                gy += 1
            return gy

        def hard_drop(self):
            dropped = 0
            while self.move(0, 1):
                dropped += 1
            self.score += dropped
            audio.play_sfx("drop", is_muted)
            return self.lock_piece()

        def lock_piece(self):
            for dx, dy in self.piece:
                if self.piece_y + dy >= 0:
                    self.grid[self.piece_y + dy][self.piece_x + dx] = self.piece_color
            return self.clear_lines()

        def clear_lines(self):
            full_rows = [r for r, row in enumerate(self.grid) if all(cell is not None for cell in row)]
            lines_cleared = len(full_rows)
            if lines_cleared > 0:
                cx = self.offset_x + (self.cols * self.cell_size) // 2
                for r in full_rows:
                    ry = self.offset_y + r * self.cell_size + self.cell_size // 2
                    particles.emit(cx, ry, GOLD if lines_cleared == 4 else self.accent, count=18, speed=6.5, life=24)

                new_grid = [row for r, row in enumerate(self.grid) if r not in full_rows]
                for _ in range(lines_cleared):
                    new_grid.insert(0, [None for _ in range(self.cols)])
                self.grid = new_grid

                pts = {1: 100, 2: 300, 3: 500, 4: 800}.get(lines_cleared, 800)
                self.score += pts
                self.lines_total += lines_cleared
                new_level = 1 + self.lines_total // 10
                if new_level > self.level:
                    self.level = new_level
                    self.fall_speed = max(110, 500 - (self.level - 1) * 42)
                    audio.play_sfx("levelup", is_muted)
                    popups.add(f"LEVEL {self.level}!", cx, self.offset_y + 120, GOLD, 28)
                else:
                    audio.play_sfx("clear", is_muted)

                self.clear_flash = 10
                popups.add(
                    CLEAR_LABELS.get(lines_cleared, f"+{pts}"),
                    cx,
                    self.offset_y + full_rows[0] * self.cell_size,
                    GOLD if lines_cleared == 4 else CYAN,
                    24,
                )

            self.spawn_piece()
            return lines_cleared

        def add_garbage(self, lines):
            if lines <= 0 or self.game_over:
                return
            for _ in range(lines):
                self.grid.pop(0)
                hole = random.randint(0, self.cols - 1)
                self.grid.append([GARBAGE_COLOR if i != hole else None for i in range(self.cols)])
            cx = self.offset_x + (self.cols * self.cell_size) // 2
            popups.add(f"+{lines} GARBAGE!", cx, self.offset_y + 220, RED, 24)

        def draw(self, surface):
            bw = self.cols * self.cell_size
            bh = self.rows * self.cell_size

            # Player Header
            draw_retro_text(surface, self.title, name_font, self.accent, topleft=(self.offset_x, self.offset_y - 34))

            # Board Frame & subtle grid
            well = pygame.Rect(self.offset_x, self.offset_y, bw, bh)
            frame_col = GOLD if self.clear_flash > 0 else self.accent
            pygame.draw.rect(surface, (8, 10, 22), well)
            for gx in range(1, self.cols):
                x = self.offset_x + gx * self.cell_size
                pygame.draw.line(surface, (18, 22, 42), (x, self.offset_y), (x, self.offset_y + bh), 1)
            for gy in range(1, self.rows):
                y = self.offset_y + gy * self.cell_size
                pygame.draw.line(surface, (18, 22, 42), (self.offset_x, y), (self.offset_x + bw, y), 1)

            # Locked Blocks
            for y in range(self.rows):
                for x in range(self.cols):
                    col = self.grid[y][x]
                    if col:
                        r = pygame.Rect(
                            self.offset_x + x * self.cell_size,
                            self.offset_y + y * self.cell_size,
                            self.cell_size,
                            self.cell_size,
                        )
                        draw_beveled_block(surface, r, col)

            # Ghost Piece & Active Falling Piece
            if not self.game_over:
                gy = self.ghost_y()
                for dx, dy in self.piece:
                    x, y = self.piece_x + dx, gy + dy
                    if y >= 0:
                        r = pygame.Rect(
                            self.offset_x + x * self.cell_size + 2,
                            self.offset_y + y * self.cell_size + 2,
                            self.cell_size - 4,
                            self.cell_size - 4,
                        )
                        pygame.draw.rect(surface, scale_color(self.piece_color, 0.45), r, 2)

                for dx, dy in self.piece:
                    x, y = self.piece_x + dx, self.piece_y + dy
                    if y >= 0:
                        r = pygame.Rect(
                            self.offset_x + x * self.cell_size,
                            self.offset_y + y * self.cell_size,
                            self.cell_size,
                            self.cell_size,
                        )
                        draw_beveled_block(surface, r, self.piece_color)

            # Glowing Well Border
            pygame.draw.rect(surface, frame_col, well.inflate(4, 4), 2, border_radius=4)

            if self.game_over:
                dim = pygame.Surface((bw, bh), pygame.SRCALPHA)
                dim.fill((8, 6, 14, 175))
                surface.blit(dim, (self.offset_x, self.offset_y))
                draw_retro_text(surface, "TOP OUT", get_font(38), RED, center=well.center, glow=True)

            # Side Panel: NEXT + SCORE + LEVEL + LINES
            sx = self.offset_x + bw + 18
            sw = 152

            next_panel = pygame.Rect(sx, self.offset_y, sw, 134)
            draw_panel(surface, next_panel, bg_color=BG_PANEL_DARK, border_color=self.accent, title="NEXT", corner_accents=False)
            ns = SHAPES[self.next_idx]
            nc = COLORS[self.next_idx]
            min_x = min(p[0] for p in ns)
            max_x = max(p[0] for p in ns)
            min_y = min(p[1] for p in ns)
            max_y = max(p[1] for p in ns)
            ps = 22
            pw = (max_x - min_x + 1) * ps
            ph = (max_y - min_y + 1) * ps
            bx = next_panel.centerx - pw // 2
            by = next_panel.centery - ph // 2 + 8
            for dx, dy in ns:
                r = pygame.Rect(bx + (dx - min_x) * ps, by + (dy - min_y) * ps, ps, ps)
                draw_beveled_block(surface, r, nc)

            stats_panel = pygame.Rect(sx, self.offset_y + 150, sw, 210)
            draw_panel(surface, stats_panel, bg_color=BG_PANEL_DARK, border_color=DARK_SLATE, corner_accents=False)
            draw_retro_text(surface, "SCORE", tiny_font, SLATE, center=(stats_panel.centerx, stats_panel.top + 26))
            draw_retro_text(surface, f"{self.score:,}", small_font, GOLD, center=(stats_panel.centerx, stats_panel.top + 54))

            draw_retro_text(surface, "LEVEL", tiny_font, SLATE, center=(stats_panel.centerx, stats_panel.top + 96))
            draw_retro_text(surface, str(self.level), small_font, CYAN, center=(stats_panel.centerx, stats_panel.top + 124))

            draw_retro_text(surface, "LINES", tiny_font, SLATE, center=(stats_panel.centerx, stats_panel.top + 162))
            draw_retro_text(surface, str(self.lines_total), small_font, GREEN, center=(stats_panel.centerx, stats_panel.top + 188))

            if self.clear_flash > 0:
                self.clear_flash -= 1

    board_y = 104
    if players == 1:
        board1 = TetrisBoard(WIDTH // 2 - 220, board_y, p1_name.upper(), CYAN)
        board2 = None
        boards = [board1]
    else:
        board1 = TetrisBoard(112, board_y, p1_name.upper(), CYAN)
        board2 = TetrisBoard(724, board_y, p2_name.upper(), MAGENTA)
        boards = [board1, board2]

    frame_count = 0

    try:
        while True:
            dt = clock.tick(60)
            frame_count += 1

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return max(b.score for b in boards)
                    if event.key == pygame.K_r and all(b.game_over for b in boards):
                        for b in boards:
                            b.reset()
                        frame_count = 0

                    if not board1.game_over:
                        if event.key == pygame.K_a or (players == 1 and event.key == pygame.K_LEFT):
                            board1.move(-1, 0)
                        elif event.key == pygame.K_d or (players == 1 and event.key == pygame.K_RIGHT):
                            board1.move(1, 0)
                        elif event.key == pygame.K_w or (players == 1 and event.key == pygame.K_UP):
                            board1.rotate()
                        elif event.key == pygame.K_SPACE:
                            lines = board1.hard_drop()
                            if players == 2 and board2 is not None and lines >= 2:
                                garbage = 1 if lines == 2 else (2 if lines == 3 else 4)
                                board2.add_garbage(garbage)

                    if players == 2 and board2 is not None and not board2.game_over:
                        if event.key == pygame.K_LEFT:
                            board2.move(-1, 0)
                        elif event.key == pygame.K_RIGHT:
                            board2.move(1, 0)
                        elif event.key == pygame.K_UP:
                            board2.rotate()
                        elif event.key == pygame.K_RETURN:
                            lines = board2.hard_drop()
                            if lines >= 2:
                                garbage = 1 if lines == 2 else (2 if lines == 3 else 4)
                                board1.add_garbage(garbage)

            keys = pygame.key.get_pressed()
            if not board1.game_over and frame_count % 3 == 0:
                if keys[pygame.K_s] or (players == 1 and keys[pygame.K_DOWN]):
                    board1.move(0, 1)
            if players == 2 and board2 is not None and not board2.game_over and frame_count % 3 == 0:
                if keys[pygame.K_DOWN]:
                    board2.move(0, 1)

            for b in boards:
                if not b.game_over:
                    b.fall_time += dt
                    if b.fall_time >= b.fall_speed:
                        b.fall_time = 0
                        if not b.move(0, 1):
                            lines = b.lock_piece()
                            if players == 2 and board2 is not None and lines >= 2:
                                garbage = 1 if lines == 2 else (2 if lines == 3 else 4)
                                target = board2 if b == board1 else board1
                                target.add_garbage(garbage)

            # ================= DRAWING =================
            screen.fill(BG_VOID)
            draw_hud_bar(screen, 56, PURPLE)
            draw_retro_text(screen, "TETRIS  //  NEON BLOCK ARCADE", name_font, PURPLE, midleft=(26, 28), glow=True)
            mode_txt = "2P BATTLE — CLEAR 2+ LINES TO SEND GARBAGE!" if players == 2 else "SOLO MARATHON — CLEAR LINES TO LEVEL UP"
            draw_retro_text(screen, mode_txt, tiny_font, GOLD, midright=(WIDTH - 26, 28))

            if players == 2:
                pygame.draw.line(screen, (32, 38, 66), (WIDTH // 2, 74), (WIDTH // 2, HEIGHT - 46), 2)

            for b in boards:
                b.draw(screen)

            # Controls bar below each board
            p1_ctrl = "[WASD / ARROWS] MOVE & ROTATE  |  [SPACE] DROP" if players == 1 else "[A/D] MOVE  [W] ROTATE  [S] SOFT  [SPACE] DROP"
            draw_retro_text(screen, p1_ctrl, tiny_font, SLATE, topleft=(board1.offset_x, board_y + 20 * 27 + 12))
            if players == 2 and board2 is not None:
                p2_ctrl = "[ARROWS] MOVE & ROTATE  |  [ENTER] DROP"
                draw_retro_text(screen, p2_ctrl, tiny_font, SLATE, topleft=(board2.offset_x, board_y + 20 * 27 + 12))

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)
            draw_footer_hint(screen, "PRESS [ESC] TO SAVE SCORE & RETURN TO MENU")

            if all(b.game_over for b in boards):
                lines_out = [(f"TOP SCORE:  {max(b.score for b in boards):,}", GOLD)]
                if players == 2 and board2 is not None:
                    if board1.score > board2.score:
                        lines_out.append((f"WINNER: {p1_name.upper()}", CYAN))
                    elif board2.score > board1.score:
                        lines_out.append((f"WINNER: {p2_name.upper()}", MAGENTA))
                    else:
                        lines_out.append(("DRAW BATTLE!", WHITE))
                draw_game_over_modal(screen, "GAME OVER", lines_out, accent_color=RED)

            apply_crt_overlay(screen)
            pygame.display.flip()
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Tetris — Blitz and Chips")
    start_tetris(scr, False, 1, "PLAYER 1", "PLAYER 2")
    pygame.quit()

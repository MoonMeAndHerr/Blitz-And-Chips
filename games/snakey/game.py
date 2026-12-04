"""Snakey — Retro Neon Grid Snake (Solo / Split-Screen / Royal Rumble + Hard Swap Mode)."""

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
    GOLD,
    GREEN,
    ORANGE,
    RED,
    SLATE,
    WHITE,
    FloatingTextManager,
    ParticleSystem,
    RetroButton,
    apply_crt_overlay,
    blend_color,
    draw_beveled_block,
    draw_footer_hint,
    draw_game_over_modal,
    draw_hud_bar,
    draw_panel,
    draw_retro_text,
    get_font,
    scale_color,
)


class Snake:
    def __init__(self, start_x, start_y, bounds, color, is_p2=False):
        self.bounds = bounds
        self.color = color
        self.is_p2 = is_p2
        self.dead = False
        self.grow = False
        self.score = 0
        self.turned = False

        if is_p2:
            self.body = [(start_x, start_y), (start_x + 1, start_y), (start_x + 2, start_y)]
            self.dx, self.dy = -1, 0
        else:
            self.body = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
            self.dx, self.dy = 1, 0
        self.next_dx, self.next_dy = self.dx, self.dy

    def set_dir(self, ndx, ndy):
        if self.turned:
            return
        if (ndx != 0 and self.dx == 0) or (ndy != 0 and self.dy == 0):
            self.next_dx, self.next_dy = ndx, ndy
            self.turned = True

    def move(self):
        if self.dead:
            return
        self.dx, self.dy = self.next_dx, self.next_dy
        self.turned = False
        head_x, head_y = self.body[0]
        new_x, new_y = head_x + self.dx, head_y + self.dy

        min_c, max_c, min_r, max_r = self.bounds
        if new_x >= max_c:
            new_x = min_c
        elif new_x < min_c:
            new_x = max_c - 1
        if new_y >= max_r:
            new_y = min_r
        elif new_y < min_r:
            new_y = max_r - 1

        self.body.insert(0, (new_x, new_y))
        if self.grow:
            self.grow = False
        else:
            self.body.pop()

    def check_self_collision(self):
        if not self.dead and self.body[0] in self.body[1:]:
            self.dead = True

    def trigger_hard_mode_swap(self):
        self.body.reverse()
        if len(self.body) >= 2:
            hx, hy = self.body[0]
            nx, ny = self.body[1]
            dx, dy = hx - nx, hy - ny
            if dx > 1:
                dx = -1
            elif dx < -1:
                dx = 1
            if dy > 1:
                dy = -1
            elif dy < -1:
                dy = 1
            if dx == 0 and dy == 0:
                dx = 1
            self.dx, self.dy = dx, dy
            self.next_dx, self.next_dy = dx, dy
        else:
            self.dx, self.dy = -self.dx, -self.dy
            self.next_dx, self.next_dy = self.dx, self.dy
        self.turned = False


class Apple:
    def __init__(self, bounds, snake1, snake2=None):
        self.bounds = bounds
        self.pos = (0, 0)
        self.respawn(snake1, snake2)

    def respawn(self, s1, s2=None):
        min_c, max_c, min_r, max_r = self.bounds
        occupied = set(s1.body) | (set(s2.body) if s2 else set())
        free = [(x, y) for x in range(min_c, max_c) for y in range(min_r, max_r) if (x, y) not in occupied]
        if free:
            self.pos = random.choice(free)


def start_snakey(screen, is_muted, players, p1_name="P1", p2_name="P2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    title_font = get_font(54, bold=True)
    btn_font = get_font(28, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=False)

    CELL_SIZE, COLS, ROWS = 30, 40, 18
    OFFSET_X, OFFSET_Y = 40, 114
    FULL_BOUNDS = (0, COLS, 0, ROWS)
    INDEP_P1_BOUNDS = (0, 19, 0, ROWS)
    INDEP_P2_BOUNDS = (21, COLS, 0, ROWS)

    game_state = "MODE_SELECT" if players == 2 else "DIFFICULTY_SELECT"
    play_mode, difficulty = "RUMBLE", "NORMAL"

    cx = WIDTH // 2
    btn_indep = RetroButton(cx - 280, 296, 560, 74, "INDEPENDENT (SPLIT SCREEN)", CYAN, (14, 32, 38), btn_font)
    btn_rumble = RetroButton(cx - 280, 396, 560, 74, "ROYAL RUMBLE (SHARED ARENA)", RED, (44, 16, 20), btn_font)
    btn_norm = RetroButton(cx - 280, 296, 560, 74, "NORMAL (CLASSIC SNAKE)", GREEN, (14, 36, 22), btn_font)
    btn_hard = RetroButton(cx - 280, 396, 560, 74, "HARD MODE (HEAD-TAIL SWAP!)", RED, (44, 16, 20), btn_font)

    p1 = p2 = apple1 = apple2 = None
    frame_count = 0
    move_timer = 0
    winner_text = ""
    swap_flash = 0
    particles = ParticleSystem()
    popups = FloatingTextManager()

    def setup_game():
        nonlocal p1, p2, apple1, apple2, frame_count, move_timer
        frame_count = 0
        move_timer = 0
        if players == 1:
            p1 = Snake(20, 9, FULL_BOUNDS, CYAN)
            p2 = None
            apple1 = Apple(FULL_BOUNDS, p1)
            apple2 = None
        else:
            if play_mode == "INDEPENDENT":
                p1 = Snake(5, 9, INDEP_P1_BOUNDS, CYAN)
                p2 = Snake(35, 9, INDEP_P2_BOUNDS, GREEN, is_p2=True)
                apple1 = Apple(INDEP_P1_BOUNDS, p1)
                apple2 = Apple(INDEP_P2_BOUNDS, p2)
            else:
                p1 = Snake(10, 9, FULL_BOUNDS, CYAN)
                p2 = Snake(30, 9, FULL_BOUNDS, GREEN, is_p2=True)
                apple1 = Apple(FULL_BOUNDS, p1, p2)
                apple2 = None

    def draw_apple(surface, pos, tick):
        ax = OFFSET_X + pos[0] * CELL_SIZE + CELL_SIZE // 2
        ay = OFFSET_Y + pos[1] * CELL_SIZE + CELL_SIZE // 2
        pulse = int(abs(math.sin(tick * 0.14)) * 2)
        pygame.draw.circle(surface, scale_color(RED, 0.35), (ax, ay), 14 + pulse)
        pygame.draw.circle(surface, RED, (ax, ay), 11 + pulse // 2)
        pygame.draw.circle(surface, (255, 160, 160), (ax - 3, ay - 3), 3)
        # Pixel leaf & stem
        pygame.draw.rect(surface, GREEN, (ax, ay - 14, 6, 4))
        pygame.draw.rect(surface, ORANGE, (ax - 2, ay - 13, 3, 5))

    def draw_snake(surface, snake: Snake, tick: int):
        total = max(1, len(snake.body))
        for i, (c, r) in enumerate(snake.body):
            rect = pygame.Rect(OFFSET_X + c * CELL_SIZE + 2, OFFSET_Y + r * CELL_SIZE + 2, CELL_SIZE - 4, CELL_SIZE - 4)
            if i == 0:
                draw_beveled_block(surface, rect, WHITE if swap_flash > 0 else blend_color(snake.color, WHITE, 0.45))
                # Directional pixel eyes
                ex1, ey1, ex2, ey2 = rect.centerx - 5, rect.centery - 5, rect.centerx + 5, rect.centery - 5
                if snake.dx == 1:
                    ex1, ey1, ex2, ey2 = rect.right - 7, rect.top + 6, rect.right - 7, rect.bottom - 6
                elif snake.dx == -1:
                    ex1, ey1, ex2, ey2 = rect.left + 7, rect.top + 6, rect.left + 7, rect.bottom - 6
                elif snake.dy == 1:
                    ex1, ey1, ex2, ey2 = rect.left + 6, rect.bottom - 7, rect.right - 6, rect.bottom - 7
                elif snake.dy == -1:
                    ex1, ey1, ex2, ey2 = rect.left + 6, rect.top + 7, rect.right - 6, rect.top + 7
                pygame.draw.rect(surface, BG_VOID, (ex1 - 2, ey1 - 2, 4, 4))
                pygame.draw.rect(surface, BG_VOID, (ex2 - 2, ey2 - 2, 4, 4))
                # Flickering forked tongue
                if (tick // 14) % 2 == 0:
                    tx = rect.centerx + snake.dx * 16
                    ty = rect.centery + snake.dy * 16
                    pygame.draw.line(surface, RED, rect.center, (tx, ty), 2)
            else:
                fade = 1.0 - (i / (total + 6)) * 0.45
                col = scale_color(snake.color, fade)
                draw_beveled_block(surface, rect, col)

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
                        if game_state in ("MODE_SELECT", "DIFFICULTY_SELECT"):
                            return None
                        if p2:
                            return (f"SNAKEY ({difficulty})", max(p1.score, p2.score))
                        return (f"SNAKEY ({difficulty})", p1.score if p1 else 0)

                    if event.key == pygame.K_r and game_state == "GAME_OVER":
                        setup_game()
                        game_state = "PLAYING"

                    if game_state == "PLAYING":
                        if p1 and not p1.dead:
                            if event.key == pygame.K_w or (players == 1 and event.key == pygame.K_UP):
                                p1.set_dir(0, -1)
                            elif event.key == pygame.K_s or (players == 1 and event.key == pygame.K_DOWN):
                                p1.set_dir(0, 1)
                            elif event.key == pygame.K_a or (players == 1 and event.key == pygame.K_LEFT):
                                p1.set_dir(-1, 0)
                            elif event.key == pygame.K_d or (players == 1 and event.key == pygame.K_RIGHT):
                                p1.set_dir(1, 0)
                        if p2 and not p2.dead:
                            if event.key == pygame.K_UP:
                                p2.set_dir(0, -1)
                            elif event.key == pygame.K_DOWN:
                                p2.set_dir(0, 1)
                            elif event.key == pygame.K_LEFT:
                                p2.set_dir(-1, 0)
                            elif event.key == pygame.K_RIGHT:
                                p2.set_dir(1, 0)

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if game_state == "MODE_SELECT":
                        if btn_indep.is_hovered:
                            audio.play_click(is_muted)
                            play_mode = "INDEPENDENT"
                            game_state = "DIFFICULTY_SELECT"
                        elif btn_rumble.is_hovered:
                            audio.play_click(is_muted)
                            play_mode = "RUMBLE"
                            game_state = "DIFFICULTY_SELECT"
                    elif game_state == "DIFFICULTY_SELECT":
                        if btn_norm.is_hovered:
                            audio.play_click(is_muted)
                            difficulty = "NORMAL"
                            setup_game()
                            game_state = "PLAYING"
                        elif btn_hard.is_hovered:
                            audio.play_click(is_muted)
                            difficulty = "HARD"
                            setup_game()
                            game_state = "PLAYING"

            if swap_flash > 0:
                swap_flash -= 1

            if game_state == "PLAYING":
                move_timer += 1
                if move_timer >= 5:
                    move_timer = 0
                    if p1:
                        p1.move()
                    if p2:
                        p2.move()

                    if p1 and not p1.dead and p1.body[0] == apple1.pos:
                        p1.grow = True
                        p1.score += 100
                        ax = OFFSET_X + apple1.pos[0] * CELL_SIZE + 15
                        ay = OFFSET_Y + apple1.pos[1] * CELL_SIZE + 15
                        particles.emit(ax, ay, RED, count=16, speed=4.8, life=20)
                        if difficulty == "HARD":
                            p1.trigger_hard_mode_swap()
                            swap_flash = 8
                            audio.play_sfx("power", is_muted)
                            popups.add("SWAP! +100", ax, ay - 12, GOLD, 22)
                        else:
                            audio.play_sfx("pickup", is_muted)
                            popups.add("+100", ax, ay - 12, CYAN, 22)
                        apple1.respawn(p1, p2 if play_mode == "RUMBLE" else None)

                    if play_mode == "INDEPENDENT" and p2 and not p2.dead and apple2 and p2.body[0] == apple2.pos:
                        p2.grow = True
                        p2.score += 100
                        ax = OFFSET_X + apple2.pos[0] * CELL_SIZE + 15
                        ay = OFFSET_Y + apple2.pos[1] * CELL_SIZE + 15
                        particles.emit(ax, ay, RED, count=16, speed=4.8, life=20)
                        if difficulty == "HARD":
                            p2.trigger_hard_mode_swap()
                            swap_flash = 8
                            audio.play_sfx("power", is_muted)
                            popups.add("SWAP! +100", ax, ay - 12, GOLD, 22)
                        else:
                            audio.play_sfx("pickup", is_muted)
                            popups.add("+100", ax, ay - 12, GREEN, 22)
                        apple2.respawn(p2)

                    elif play_mode == "RUMBLE" and p2 and not p2.dead and p2.body[0] == apple1.pos:
                        p2.grow = True
                        p2.score += 100
                        ax = OFFSET_X + apple1.pos[0] * CELL_SIZE + 15
                        ay = OFFSET_Y + apple1.pos[1] * CELL_SIZE + 15
                        particles.emit(ax, ay, RED, count=16, speed=4.8, life=20)
                        if difficulty == "HARD":
                            p2.trigger_hard_mode_swap()
                            swap_flash = 8
                            audio.play_sfx("power", is_muted)
                            popups.add("SWAP! +100", ax, ay - 12, GOLD, 22)
                        else:
                            audio.play_sfx("pickup", is_muted)
                            popups.add("+100", ax, ay - 12, GREEN, 22)
                        apple1.respawn(p1, p2)

                    if p1:
                        p1.check_self_collision()
                    if p2:
                        p2.check_self_collision()

                    if play_mode == "RUMBLE" and p2 and not p1.dead and not p2.dead:
                        p1_hit = p1.body[0] in p2.body
                        p2_hit = p2.body[0] in p1.body
                        if p1_hit:
                            p1.dead = True
                        if p2_hit:
                            p2.dead = True

                    if players == 1 and p1.dead:
                        game_state = "GAME_OVER"
                        winner_text = "SNAKE CRASHED!"
                        audio.play_sfx("hit", is_muted)
                    elif players == 2:
                        if play_mode == "INDEPENDENT":
                            if p1.dead and p2.dead:
                                game_state = "GAME_OVER"
                                audio.play_sfx("hit", is_muted)
                                if p1.score > p2.score:
                                    winner_text = f"{p1_name.upper()} WINS!"
                                elif p2.score > p1.score:
                                    winner_text = f"{p2_name.upper()} WINS!"
                                else:
                                    winner_text = "DRAW GAME!"
                        elif play_mode == "RUMBLE":
                            if p1.dead and p2.dead:
                                game_state = "GAME_OVER"
                                winner_text = "DOUBLE K.O.!"
                                audio.play_sfx("hit", is_muted)
                            elif p1.dead:
                                game_state = "GAME_OVER"
                                winner_text = f"{p2_name.upper()} WINS RUMBLE!"
                                audio.play_sfx("hit", is_muted)
                            elif p2.dead:
                                game_state = "GAME_OVER"
                                winner_text = f"{p1_name.upper()} WINS RUMBLE!"
                                audio.play_sfx("hit", is_muted)

            # ================= DRAWING =================
            screen.fill((10, 16, 14))
            draw_hud_bar(screen, 60, GREEN if difficulty == "NORMAL" else RED)
            draw_retro_text(screen, "SNAKEY  //  NEON MATRIX ARENA", small_font, GREEN, midleft=(26, 30), glow=True)

            if game_state in ("MODE_SELECT", "DIFFICULTY_SELECT"):
                panel = pygame.Rect(cx - 340, 118, 680, 420)
                draw_panel(screen, panel, bg_color=(12, 22, 18), border_color=GREEN, title="SNAKEY SETUP")
                draw_retro_text(screen, "SNAKEY", title_font, GREEN, center=(cx, 184), glow=True)
                if game_state == "MODE_SELECT":
                    draw_retro_text(screen, "SELECT 2-PLAYER ARENA FORMAT", small_font, GOLD, center=(cx, 244))
                    for b in (btn_indep, btn_rumble):
                        if b.check_hover(mouse_pos):
                            audio.play_sfx("hover", is_muted)
                        b.draw(screen, frame_count)
                else:
                    draw_retro_text(screen, "SELECT DIFFICULTY MODE", small_font, GOLD, center=(cx, 244))
                    draw_retro_text(screen, "HARD MODE REVERSES HEAD & TAIL EVERY TIME YOU EAT!", tiny_font, ORANGE, center=(cx, 496))
                    for b in (btn_norm, btn_hard):
                        if b.check_hover(mouse_pos):
                            audio.play_sfx("hover", is_muted)
                        b.draw(screen, frame_count)

            elif game_state in ("PLAYING", "GAME_OVER"):
                mode_col = RED if difficulty == "HARD" else GREEN
                draw_retro_text(screen, f"{difficulty} MODE", small_font, mode_col, center=(cx, 30), glow=True)
                draw_retro_text(screen, f"{p1_name.upper()}: {p1.score:,}", small_font, CYAN, midleft=(OFFSET_X, 88))
                if p2:
                    draw_retro_text(screen, f"{p2_name.upper()}: {p2.score:,}", small_font, GREEN, midright=(WIDTH - OFFSET_X, 88))
                else:
                    draw_retro_text(screen, f"LENGTH: {len(p1.body)}", small_font, GOLD, midright=(WIDTH - OFFSET_X, 88))

                # Matrix Arena Floor (checkered dark green retro grid)
                arena = pygame.Rect(OFFSET_X, OFFSET_Y, COLS * CELL_SIZE, ROWS * CELL_SIZE)
                pygame.draw.rect(screen, (14, 24, 18), arena)
                for r in range(ROWS):
                    for c in range(COLS):
                        if (r + c) % 2 == 0:
                            pygame.draw.rect(
                                screen,
                                (18, 30, 22),
                                (OFFSET_X + c * CELL_SIZE, OFFSET_Y + r * CELL_SIZE, CELL_SIZE, CELL_SIZE),
                            )

                if players == 2 and play_mode == "INDEPENDENT":
                    wall_x = OFFSET_X + 19 * CELL_SIZE
                    pygame.draw.rect(screen, (36, 48, 42), (wall_x, OFFSET_Y, CELL_SIZE * 2, ROWS * CELL_SIZE))
                    pygame.draw.rect(screen, GOLD, (wall_x, OFFSET_Y, CELL_SIZE * 2, ROWS * CELL_SIZE), 2)

                pygame.draw.rect(screen, mode_col, arena.inflate(4, 4), 2, border_radius=4)

                if apple1:
                    draw_apple(screen, apple1.pos, frame_count)
                if players == 2 and play_mode == "INDEPENDENT" and apple2:
                    draw_apple(screen, apple2.pos, frame_count)

                for snake in (p1, p2):
                    if snake and not snake.dead:
                        draw_snake(screen, snake, frame_count)

                if frame_count <= 240 and game_state == "PLAYING":
                    if players == 1:
                        draw_retro_text(screen, "[WASD] OR [ARROWS] TO STEER", small_font, CYAN, center=arena.center)
                    elif play_mode == "INDEPENDENT":
                        draw_retro_text(screen, "[WASD] STEER", small_font, CYAN, center=(OFFSET_X + 9 * CELL_SIZE, arena.centery))
                        draw_retro_text(screen, "[ARROWS] STEER", small_font, GREEN, center=(OFFSET_X + 31 * CELL_SIZE, arena.centery))
                    else:
                        draw_retro_text(screen, f"{p1_name.upper()}: [WASD]", small_font, CYAN, center=(arena.centerx, arena.centery - 28))
                        draw_retro_text(screen, f"{p2_name.upper()}: [ARROWS]", small_font, GREEN, center=(arena.centerx, arena.centery + 28))

                particles.update_and_draw(screen)
                popups.update_and_draw(screen)

                if game_state == "GAME_OVER":
                    lines_out = [(f"{p1_name.upper()} SCORE: {p1.score:,}", CYAN)]
                    if p2:
                        lines_out.append((f"{p2_name.upper()} SCORE: {p2.score:,}", GREEN))
                    draw_game_over_modal(screen, winner_text, lines_out, accent_color=GOLD)

            draw_footer_hint(screen, "WRAP AROUND WALLS  |  DON'T BITE YOURSELF  |  [ESC] MENU")
            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Snakey — Blitz and Chips")
    start_snakey(scr, False, 1, "PLAYER 1", "PLAYER 2")
    pygame.quit()

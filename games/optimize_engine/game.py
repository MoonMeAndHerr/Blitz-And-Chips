"""Optimize Engine — Operations Research 4-Lane Network Optimizer."""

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
    draw_footer_hint,
    draw_game_over_modal,
    draw_heart,
    draw_hud_bar,
    draw_panel,
    draw_retro_text,
    get_font,
    scale_color,
)


def start_game(screen, is_muted):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    BG_COLOR = (9, 10, 24)
    LANE_COLOR = (14, 17, 36)
    LANE_ACTIVE = (24, 32, 64)

    title_font = get_font(54, bold=True)
    font = get_font(34, bold=True)
    node_font = get_font(38, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(17, bold=False)

    cx = WIDTH // 2
    hud_h = 58
    banner_h = 64
    play_top = hud_h + banner_h
    lane_count = 4
    lane_w = WIDTH // lane_count

    start_btn = RetroButton(cx - 210, HEIGHT - 146, 420, 68, "START OPTIMIZATION", GREEN, (14, 38, 24), get_font(28))

    game_state = "INSTRUCTIONS"
    score = 0
    streak = 0
    lives = 3
    level = 1
    current_lane = 1
    visual_x = float(current_lane * lane_w + 34)
    nodes = []
    constraint = "MIN"
    fall_speed = 3.8
    flash_timer = 0
    flash_color = GREEN
    frame_count = 0

    particles = ParticleSystem()
    popups = FloatingTextManager()

    def generate_row():
        nonlocal nodes, constraint
        constraint = random.choice(["MIN", "MAX"])
        new_nodes = []
        for i in range(lane_count):
            if level < 3:
                val = random.randint(1, 25)
                display = str(val)
            elif level < 5:
                a, b = random.randint(1, 12), random.randint(1, 12)
                op = random.choice(["+", "-"])
                val = a + b if op == "+" else a - b
                display = f"{a} {op} {b}"
            else:
                op = random.choice(["+", "-", "*"])
                if op == "*":
                    a, b = random.randint(2, 7), random.randint(2, 6)
                    val = a * b
                else:
                    a, b = random.randint(3, 18), random.randint(2, 14)
                    val = a + b if op == "+" else a - b
                display = f"{a} {op} {b}"

            new_nodes.append(
                {
                    "val": val,
                    "text": display,
                    "rect": pygame.Rect(i * lane_w + 34, play_top - 86, lane_w - 68, 76),
                }
            )
        nodes = new_nodes

    def reset_run():
        nonlocal score, streak, lives, level, current_lane, visual_x, fall_speed, flash_timer
        score = 0
        streak = 0
        lives = 3
        level = 1
        current_lane = 1
        visual_x = float(current_lane * lane_w + 34)
        fall_speed = 3.8
        flash_timer = 0
        generate_row()

    reset_run()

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
                        return None if game_state == "INSTRUCTIONS" else score
                    if game_state == "INSTRUCTIONS" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"
                    elif event.key == pygame.K_r and game_state == "GAME_OVER":
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"
                    elif game_state == "PLAYING":
                        if event.key in (pygame.K_LEFT, pygame.K_a) and current_lane > 0:
                            current_lane -= 1
                            audio.play_sfx("tick", is_muted)
                        elif event.key in (pygame.K_RIGHT, pygame.K_d) and current_lane < lane_count - 1:
                            current_lane += 1
                            audio.play_sfx("tick", is_muted)

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if game_state == "INSTRUCTIONS" and start_btn.is_hovered:
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"

            target_x = current_lane * lane_w + 34
            visual_x += (target_x - visual_x) * 0.36
            player_rect = pygame.Rect(int(visual_x), HEIGHT - 114, lane_w - 68, 52)

            if flash_timer > 0:
                flash_timer -= 1

            if game_state == "PLAYING":
                for n in nodes:
                    n["rect"].y += fall_speed

                hit_rect = pygame.Rect(current_lane * lane_w + 34, HEIGHT - 114, lane_w - 68, 52)
                if any(hit_rect.colliderect(n["rect"]) for n in nodes):
                    values = [n["val"] for n in nodes]
                    target_val = min(values) if constraint == "MIN" else max(values)
                    chosen = nodes[current_lane]["val"]

                    if chosen == target_val:
                        score += 10
                        streak += 1
                        flash_color = GREEN
                        flash_timer = 10
                        particles.emit(player_rect.centerx, player_rect.top, GREEN, count=18, speed=5.5, life=24)
                        if score % 50 == 0:
                            level += 1
                            fall_speed = min(9.2, fall_speed + 0.5)
                            audio.play_sfx("levelup", is_muted)
                            popups.add(f"LEVEL {level}!", cx, HEIGHT // 2, GOLD, 34)
                        else:
                            audio.play_sfx("score", is_muted)
                            popups.add("+10 OPTIMAL!", player_rect.centerx, player_rect.top - 16, GREEN, 24)
                    else:
                        lives -= 1
                        streak = 0
                        flash_color = RED
                        flash_timer = 14
                        audio.play_sfx("wrong", is_muted)
                        particles.emit(player_rect.centerx, player_rect.top, RED, count=22, speed=6.0, life=26)
                        popups.add(f"SUBOPTIMAL! BEST: {target_val}", player_rect.centerx, player_rect.top - 16, RED, 22)

                    if lives <= 0:
                        game_state = "GAME_OVER"
                    else:
                        generate_row()

                elif nodes and nodes[0]["rect"].top > HEIGHT - 36:
                    lives -= 1
                    streak = 0
                    flash_color = RED
                    flash_timer = 14
                    audio.play_sfx("wrong", is_muted)
                    if lives <= 0:
                        game_state = "GAME_OVER"
                    else:
                        generate_row()

            # ================= DRAWING =================
            screen.fill(BG_COLOR)
            draw_hud_bar(screen, hud_h, ORANGE)
            draw_retro_text(screen, "OPTIMIZE ENGINE  //  OPERATIONS RESEARCH", small_font, ORANGE, midleft=(24, 29), glow=True)

            if game_state == "INSTRUCTIONS":
                panel = pygame.Rect(cx - 440, 102, 880, 424)
                draw_panel(screen, panel, bg_color=(14, 16, 36), border_color=ORANGE, title="NETWORK OPTIMIZATION")
                draw_retro_text(screen, "OPTIMIZE ENGINE", title_font, CYAN, center=(cx, 168), glow=True)
                rules = [
                    ("OBJECTIVE: ROUTE THROUGH THE OPTIMAL NODE IN EACH NETWORK WAVE", WHITE),
                    ("1. CHECK THE OBJECTIVE CONSTRAINT BANNER AT THE TOP (MIN OR MAX).", GOLD),
                    ("2. SHIFT YOUR ROUTER POD INTO THE LANE WITH THE OPTIMAL VALUE.", CYAN),
                    ("3. HIGHER LEVELS INTRODUCE LIVE ARITHMETIC EXPRESSIONS (+, -, *)!", ORANGE),
                    ("SUBOPTIMAL ROUTING COSTS 1 LIFE. CONTROLS: [A/D] OR [LEFT/RIGHT]", SLATE),
                ]
                for i, (txt, col) in enumerate(rules):
                    draw_retro_text(screen, txt, tiny_font, col, center=(cx, 246 + i * 44))

                if start_btn.check_hover(mouse_pos):
                    audio.play_sfx("hover", is_muted)
                start_btn.draw(screen, frame_count)

            else:
                draw_retro_text(screen, f"EFFICIENCY: {score:,}", small_font, WHITE, center=(cx - 90, 29))
                draw_retro_text(screen, f"LVL {level}  |  STREAK x{streak}", small_font, GOLD, center=(cx + 150, 29))
                for i in range(lives):
                    draw_heart(screen, WIDTH - 44 - i * 32, 29, size=11, color=RED)

                # Draw 4 Fiber-Optic Network Lanes
                for i in range(lane_count):
                    lx = i * lane_w
                    is_act = i == current_lane
                    pygame.draw.rect(screen, LANE_ACTIVE if is_act else LANE_COLOR, (lx, play_top, lane_w, HEIGHT - play_top - 32))
                    # Center vertical bus line with scrolling data ticks
                    mid_x = lx + lane_w // 2
                    bus_col = (55, 85, 145) if is_act else (24, 30, 58)
                    pygame.draw.line(screen, bus_col, (mid_x, play_top), (mid_x, HEIGHT - 32), 2)
                    offset = (frame_count * 4) % 48
                    for ty in range(play_top + offset, HEIGHT - 46, 48):
                        pygame.draw.rect(screen, CYAN if is_act else (34, 44, 82), (mid_x - 3, ty, 6, 10))
                    pygame.draw.line(screen, (42, 52, 92), (lx, play_top), (lx, HEIGHT - 32), 2)

                # Draw Falling Network Nodes
                for idx, n in enumerate(nodes):
                    r = n["rect"]
                    border_c = GOLD if idx == current_lane else CYAN
                    pygame.draw.rect(screen, (22, 28, 58), r, border_radius=8)
                    pygame.draw.rect(screen, border_c, r, 2, border_radius=8)
                    # Side connector pins
                    pygame.draw.rect(screen, border_c, (r.left - 5, r.centery - 6, 5, 12))
                    pygame.draw.rect(screen, border_c, (r.right, r.centery - 6, 5, 12))
                    draw_retro_text(screen, n["text"], node_font, WHITE, center=r.center, glow=True)

                # Constraint Objective Banner (drawn cleanly over upper lane edge)
                is_min = constraint == "MIN"
                c_col = RED if is_min else GREEN
                c_bg = (36, 12, 18) if is_min else (12, 34, 22)
                c_txt = "<<<   CONSTRAINT: MINIMIZE COST (PICK LOWEST)   >>>" if is_min else ">>>   CONSTRAINT: MAXIMIZE THROUGHPUT (PICK HIGHEST)   <<<"
                pygame.draw.rect(screen, c_bg, (0, hud_h, WIDTH, banner_h))
                pygame.draw.line(screen, c_col, (0, play_top - 2), (WIDTH, play_top - 2), 3)
                draw_retro_text(screen, c_txt, font, c_col, center=(cx, hud_h + banner_h // 2), glow=True)

                # Player Router Pod
                pygame.draw.rect(screen, scale_color(CYAN, 0.3), player_rect.inflate(10, 10), border_radius=12)
                pygame.draw.rect(screen, CYAN, player_rect, border_radius=10)
                pygame.draw.rect(screen, WHITE, player_rect.inflate(-10, -10), 2, border_radius=7)
                draw_retro_text(screen, f"NODE {current_lane + 1}", small_font, BG_VOID, center=player_rect.center, shadow_offset=0)

                particles.update_and_draw(screen)
                popups.update_and_draw(screen)

                if flash_timer > 0:
                    fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    fl.fill((*flash_color, min(90, flash_timer * 7)))
                    screen.blit(fl, (0, 0))

                if game_state == "GAME_OVER":
                    draw_game_over_modal(
                        screen,
                        "OPTIMIZATION FAILED",
                        [
                            (f"FINAL EFFICIENCY:  {score:,}", CYAN),
                            (f"REACHED LEVEL {level}", GOLD),
                        ],
                        accent_color=RED,
                    )

            draw_footer_hint(screen, "[A / D] OR [LEFT / RIGHT] SELECT OPTIMAL LANE  |  [ESC] MENU")
            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Optimize Engine — Blitz and Chips")
    start_game(scr, False)
    pygame.quit()

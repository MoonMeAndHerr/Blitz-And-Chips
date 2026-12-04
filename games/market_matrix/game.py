"""Market Matrix — Financial Math Retro CRT Trading Terminal."""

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
    CYAN,
    DARK_SLATE,
    GOLD,
    GREEN,
    ORANGE,
    RED,
    SLATE,
    WHITE,
    FloatingTextManager,
    RetroButton,
    apply_crt_overlay,
    draw_footer_hint,
    draw_game_over_modal,
    draw_hud_bar,
    draw_panel,
    draw_retro_text,
    draw_warning_triangle,
    get_font,
    scale_color,
)


def start_game(screen, is_muted):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    BG_COLOR = (7, 13, 18)
    GRID_COLOR = (16, 30, 40)

    title_font = get_font(54, bold=True)
    font = get_font(30, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(17, bold=False)

    cx = WIDTH // 2
    hud_h = 60
    chart_rect = pygame.Rect(30, 178, WIDTH - 140, HEIGHT - 230)
    CHART_POINTS = chart_rect.width

    start_btn = RetroButton(cx - 210, HEIGHT - 142, 420, 68, "OPEN TRADING DESK", GREEN, (14, 38, 26), get_font(28))

    starting_capital = 10000.0
    target_capital = 15000.0
    leverage = 60.0
    spread_fee = 100.0
    max_frames = 3600  # 60 seconds

    game_state = "INSTRUCTIONS"
    capital = starting_capital
    position = 0
    fee_flash_timer = 0
    frame_count = 0
    game_won = False
    news_timer = random.randint(300, 600)
    news_triggering = False
    news_countdown = 0
    shock_flash = 0
    time_t = 0.0
    current_price = float(chart_rect.centery)
    price_history = [current_price] * CHART_POINTS
    markers = []  # list of [x_idx, y_val, color]
    popups = FloatingTextManager()

    def reset_run():
        nonlocal capital, position, fee_flash_timer, frame_count, game_won
        nonlocal news_timer, news_triggering, news_countdown, shock_flash
        nonlocal time_t, current_price, price_history
        capital = starting_capital
        position = 0
        fee_flash_timer = 0
        frame_count = 0
        game_won = False
        news_timer = random.randint(300, 600)
        news_triggering = False
        news_countdown = 0
        shock_flash = 0
        time_t = 0.0
        current_price = float(chart_rect.centery)
        price_history = [current_price] * CHART_POINTS
        markers.clear()

    try:
        while True:
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return None if game_state == "INSTRUCTIONS" else int(capital)
                    if game_state == "INSTRUCTIONS" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"
                    elif event.key == pygame.K_r and game_state == "GAME_OVER":
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if game_state == "INSTRUCTIONS" and start_btn.is_hovered:
                        audio.play_click(is_muted)
                        reset_run()
                        game_state = "PLAYING"

            if shock_flash > 0:
                shock_flash -= 1
            if fee_flash_timer > 0:
                fee_flash_timer -= 1

            if game_state == "PLAYING":
                frame_count += 1
                keys = pygame.key.get_pressed()

                new_position = 0
                if keys[pygame.K_w] or keys[pygame.K_UP]:
                    new_position = 1
                elif keys[pygame.K_s] or keys[pygame.K_DOWN]:
                    new_position = -1

                if new_position != position:
                    if new_position != 0:
                        capital -= spread_fee
                        fee_flash_timer = 35
                        audio.play_sfx("tick", is_muted)
                        mcol = GREEN if new_position == 1 else RED
                        markers.append([CHART_POINTS - 1, current_price, mcol])
                        popups.add("-$100 FEE", chart_rect.right - 60, current_price - 22, ORANGE, 20, life=30)
                    position = new_position

                # Market price generator
                time_t += 0.03
                trend = math.sin(time_t) * 1.5 + math.cos(time_t * 0.5) * 2.5 + math.sin(time_t * 2.1) * 1.5
                noise = random.uniform(-3.5, 3.5)
                delta = trend + noise

                # High-impact news flash crashes / spikes
                if not news_triggering:
                    news_timer -= 1
                    if news_timer <= 0:
                        news_triggering = True
                        news_countdown = 180
                        audio.play_sfx("power", is_muted)
                else:
                    news_countdown -= 1
                    if news_countdown <= 0:
                        spike = random.choice([-35, -25, 25, 35])
                        delta += spike
                        news_triggering = False
                        news_timer = random.randint(300, 600)
                        shock_flash = 14
                        audio.play_sfx("hit", is_muted)
                        popups.add("FLASH SPIKE!" if spike < 0 else "FLASH CRASH!", cx, chart_rect.centery, GOLD, 30)

                if current_price + delta > chart_rect.bottom - 26:
                    delta = -abs(delta)
                if current_price + delta < chart_rect.top + 26:
                    delta = abs(delta)

                current_price += delta
                price_history.pop(0)
                price_history.append(current_price)

                # Shift entry markers left with chart
                for m in markers:
                    m[0] -= 1
                markers = [m for m in markers if m[0] >= 0]

                # Calculate P&L
                price_movement = -delta
                if position == 1:
                    pnl_tick = price_movement * leverage
                elif position == -1:
                    pnl_tick = -price_movement * leverage
                else:
                    pnl_tick = price_movement * (leverage * 0.25) if price_movement < 0 else 0.0

                capital += pnl_tick

                if capital <= 0:
                    capital = 0.0
                    game_state = "GAME_OVER"
                    audio.play_sfx("wrong", is_muted)
                elif frame_count >= max_frames:
                    game_won = capital >= target_capital
                    game_state = "GAME_OVER"
                    audio.play_sfx("levelup" if game_won else "wrong", is_muted)

            # ================= DRAWING =================
            screen.fill(BG_COLOR)
            draw_hud_bar(screen, hud_h, CYAN)
            draw_retro_text(screen, "MARKET MATRIX  //  FINANCIAL MATH TERMINAL", small_font, CYAN, midleft=(24, 29), glow=True)

            if game_state == "INSTRUCTIONS":
                panel = pygame.Rect(cx - 460, 92, 920, 444)
                draw_panel(screen, panel, bg_color=(10, 20, 26), border_color=CYAN, title="TRADING DESK BRIEFING")
                draw_retro_text(screen, "MARKET MATRIX", title_font, CYAN, center=(cx, 152), glow=True)
                draw_retro_text(
                    screen,
                    f"CAPITAL: ${starting_capital:,.0f}   |   TARGET: ${target_capital:,.0f}   |   SESSION: 60s",
                    small_font,
                    GOLD,
                    center=(cx, 206),
                )

                rules = [
                    ("HOLD [UP / W]    = LONG POSITION (+ Profit when chart rises)", GREEN, False),
                    ("HOLD [DOWN / S]  = SHORT POSITION (+ Profit when chart drops)", RED, False),
                    ("RELEASE KEYS     = FLAT (Capital bleeds slowly during crashes)", SLATE, False),
                    ("SPREAD FEE: Opening a trade deducts $100 broker spread.", ORANGE, True),
                    ("VOLATILITY: Watch for HIGH IMPACT NEWS — sudden flash spikes!", ORANGE, True),
                    ("BANKRUPTCY ($0) ENDS THE TRADING SESSION IMMEDIATELY.", RED, False),
                ]
                for i, (txt, col, warn) in enumerate(rules):
                    ry = 262 + i * 42
                    if warn:
                        draw_warning_triangle(screen, cx - 355, ry, size=10, color=ORANGE)
                    draw_retro_text(screen, txt, tiny_font, col, center=(cx, ry))

                if start_btn.check_hover(mouse_pos):
                    audio.play_sfx("hover", is_muted)
                start_btn.draw(screen, pygame.time.get_ticks() // 16)

            else:
                # Top Dashboard Cards
                dash_y = hud_h + 12
                dash_h = 92
                port_rect = pygame.Rect(30, dash_y, 440, dash_h)
                pos_rect = pygame.Rect(488, dash_y, 355, dash_h)
                time_rect = pygame.Rect(861, dash_y, WIDTH - 891, dash_h)

                cap_col = GREEN if capital >= starting_capital else RED
                draw_panel(screen, port_rect, bg_color=BG_PANEL_DARK, border_color=cap_col, corner_accents=False)
                pct = ((capital - starting_capital) / starting_capital) * 100.0
                sign = "+" if pct >= 0 else ""
                draw_retro_text(screen, f"PORTFOLIO: ${capital:,.2f}", font, cap_col, topleft=(46, dash_y + 12))
                draw_retro_text(
                    screen,
                    f"TARGET: ${target_capital:,.0f}   ({sign}{pct:.1f}%)",
                    tiny_font,
                    GOLD,
                    topleft=(46, dash_y + 52),
                )
                # Mini target progress bar
                prog = max(0.0, min(1.0, capital / target_capital))
                pygame.draw.rect(screen, (22, 32, 44), (46, dash_y + 76, 408, 8), border_radius=3)
                pygame.draw.rect(screen, cap_col, (46, dash_y + 76, int(408 * prog), 8), border_radius=3)

                if position == 1:
                    pos_txt, pos_col = "LONG  [+]", GREEN
                elif position == -1:
                    pos_txt, pos_col = "SHORT [-]", RED
                else:
                    pos_txt, pos_col = "FLAT  [ ]", SLATE
                draw_panel(screen, pos_rect, bg_color=BG_PANEL_DARK, border_color=pos_col, corner_accents=False)
                draw_retro_text(screen, "ACTIVE POSITION", tiny_font, SLATE, center=(pos_rect.centerx, dash_y + 22))
                draw_retro_text(screen, pos_txt, font, pos_col, center=(pos_rect.centerx, dash_y + 58), glow=(position != 0))
                if fee_flash_timer > 0:
                    draw_retro_text(screen, "-$100 SPREAD", tiny_font, ORANGE, topright=(pos_rect.right - 12, dash_y + 12))

                time_left = max(0, (max_frames - frame_count) // 60)
                t_col = RED if time_left <= 10 else CYAN
                draw_panel(screen, time_rect, bg_color=BG_PANEL_DARK, border_color=t_col, corner_accents=False)
                draw_retro_text(screen, "MARKET CLOSE", tiny_font, SLATE, center=(time_rect.centerx, dash_y + 22))
                draw_retro_text(screen, f"{time_left:02d} SEC", font, t_col, center=(time_rect.centerx, dash_y + 58), glow=(time_left <= 10))

                # Chart Viewport
                pygame.draw.rect(screen, (8, 16, 22), chart_rect)
                for gx in range(chart_rect.left, chart_rect.right, 64):
                    pygame.draw.line(screen, GRID_COLOR, (gx, chart_rect.top), (gx, chart_rect.bottom), 1)
                for gy in range(chart_rect.top, chart_rect.bottom, 54):
                    pygame.draw.line(screen, GRID_COLOR, (chart_rect.left, gy), (chart_rect.right, gy), 1)
                    # Right-side synthetic index ticks
                    idx_val = int(1000 + (chart_rect.bottom - gy) * 1.5)
                    draw_retro_text(screen, f"{idx_val}", tiny_font, DARK_SLATE, midleft=(chart_rect.right + 12, gy), shadow_offset=0)

                # Center equilibrium dashed line
                for dx in range(chart_rect.left, chart_rect.right, 20):
                    pygame.draw.line(screen, (45, 58, 72), (dx, chart_rect.centery), (dx + 10, chart_rect.centery), 1)

                # Dynamic curve color & subtle filled area beneath curve
                line_col = GREEN if position == 1 else (RED if position == -1 else CYAN)
                pts = [(chart_rect.left + x, price_history[x]) for x in range(0, CHART_POINTS, 2)]
                if len(pts) >= 2:
                    poly = [(chart_rect.left, chart_rect.bottom - 1)] + pts + [(pts[-1][0], chart_rect.bottom - 1)]
                    fill_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    pygame.draw.polygon(fill_surf, (*line_col, 26), poly)
                    screen.blit(fill_surf, (0, 0))
                    pygame.draw.lines(screen, line_col, False, pts, 3)

                # Trade Entry Markers
                for mx, my, mc in markers:
                    pygame.draw.circle(screen, mc, (chart_rect.left + mx, int(my)), 5)
                    pygame.draw.circle(screen, WHITE, (chart_rect.left + mx, int(my)), 5, 1)

                # Live Price Head Pulse
                pulse = int(math.sin(pygame.time.get_ticks() * 0.012) * 3 + 7)
                hx, hy = chart_rect.right - 1, int(current_price)
                pygame.draw.circle(screen, scale_color(line_col, 0.45), (hx, hy), pulse + 5)
                pygame.draw.circle(screen, WHITE, (hx, hy), max(4, pulse - 2))

                pygame.draw.rect(screen, CYAN, chart_rect, 2)

                # High Impact News Flashing Banner
                if news_triggering:
                    secs = math.ceil(news_countdown / 60)
                    banner = pygame.Rect(cx - 270, chart_rect.bottom - 66, 540, 48)
                    blink = (news_countdown // 8) % 2 == 0
                    pygame.draw.rect(screen, (72, 18, 22) if blink else (32, 12, 16), banner, border_radius=6)
                    pygame.draw.rect(screen, ORANGE if blink else RED, banner, 2, border_radius=6)
                    draw_warning_triangle(screen, banner.left + 28, banner.centery, size=11, color=GOLD)
                    draw_retro_text(
                        screen,
                        f"HIGH IMPACT NEWS EVENT IN {secs}s!",
                        small_font,
                        GOLD if blink else ORANGE,
                        center=(banner.centerx + 10, banner.centery),
                    )

                popups.update_and_draw(screen)

                if shock_flash > 0:
                    fl = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                    fl.fill((255, 180, 40, min(110, shock_flash * 8)))
                    screen.blit(fl, (0, 0))

                if game_state == "GAME_OVER":
                    if game_won:
                        go_title, go_col = "PROFIT TARGET REACHED!", GREEN
                    else:
                        go_title, go_col = ("BANKRUPT!" if capital <= 0 else "TARGET MISSED"), RED
                    draw_game_over_modal(
                        screen,
                        go_title,
                        [
                            (f"FINAL PORTFOLIO:  ${capital:,.2f}", WHITE),
                            (f"NET P&L:  {sign}{pct:.1f}%", cap_col),
                        ],
                        accent_color=go_col,
                    )

            draw_footer_hint(screen, "HOLD [W/UP] LONG  |  HOLD [S/DOWN] SHORT  |  RELEASE FLAT  |  [ESC] MENU")
            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Market Matrix — Blitz and Chips")
    start_game(scr, False)
    pygame.quit()

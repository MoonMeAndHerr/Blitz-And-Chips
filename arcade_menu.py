"""Blitz and Chips — Retro CRT Main Menu & Game Launcher."""

import math
import sys
import pygame

from core import audio, database
from core.retro_ui import (
    BG_PANEL,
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
    RetroButton,
    RetroStarfield,
    apply_crt_overlay,
    blend_color,
    draw_beveled_block,
    draw_panel,
    draw_retro_text,
    draw_synthwave_grid,
    get_font,
    is_crt_enabled,
    scale_color,
    set_crt_enabled,
)
from games.asteroids import start_asteroids
from games.bomber_blast import start_bomber_blast
from games.breakout import start_breakout
from games.frogger import start_frogger
from games.light_cycles import start_light_cycles
from games.pacman import start_pacman
from games.pong import start_pong
from games.russian_roulette import start_roulette
from games.snakey import start_snakey
from games.space_invaders import start_space_invaders
from games.starship import start_starship
from games.tetris import start_tetris

WIDTH, HEIGHT = 1280, 720

RETRO_CATALOG_LEFT = [
    {
        "id": "Pong",
        "label": "PONG",
        "badge": "1P / 2P",
        "icon": "pong",
        "accent": CYAN,
        "score_key": None,
        "mode_2p": "BATTLE",
        "desc": "Neon paddle showdown — 1P vs AI or 2P Battle with rally counter & angled shots.",
    },
    {
        "id": "Starship",
        "label": "STARSHIP",
        "badge": "1P / 2P",
        "icon": "starship",
        "accent": (75, 195, 255),
        "score_key": "STARSHIP",
        "mode_2p": "CO-OP",
        "desc": "Co-op deep space survival — Collect golden stars and weave past spinning asteroids.",
    },
    {
        "id": "Russian Roulette",
        "label": "RUSSIAN ROULETTE",
        "badge": "1P / 2P",
        "icon": "russian_roulette",
        "accent": RED,
        "score_key": None,
        "mode_2p": "DUEL",
        "desc": "High-tension revolver duel — Coin toss, rotating cylinder, live survival odds.",
    },
    {
        "id": "Pacman",
        "label": "PACMAN",
        "badge": "1P / 2P",
        "icon": "pacman",
        "accent": GOLD,
        "score_key": "PACMAN",
        "mode_2p": "CO-OP",
        "desc": "5-level neon maze chaser — Grab power pellets and hunt down scared ghosts.",
    },
    {
        "id": "Tetris",
        "label": "TETRIS",
        "badge": "1P / 2P",
        "icon": "tetris",
        "accent": PURPLE,
        "score_key": "TETRIS",
        "mode_2p": "BATTLE",
        "desc": "Classic falling tetrominoes — Ghost drop guide, rising levels & 2P garbage attacks.",
    },
    {
        "id": "Snakey",
        "label": "SNAKEY",
        "badge": "1P / 2P",
        "icon": "snakey",
        "accent": GREEN,
        "score_key": "SNAKEY (NORMAL)",
        "mode_2p": "BATTLE",
        "desc": "Normal & Hard head-swap modes — Solo, Split-Screen, or Royal Rumble arena.",
    },
]

RETRO_CATALOG_RIGHT = [
    {
        "id": "Breakout",
        "label": "BREAKOUT",
        "badge": "1P / 2P",
        "icon": "breakout",
        "accent": ORANGE,
        "score_key": "BREAKOUT",
        "mode_2p": "CO-OP",
        "desc": "Neon brick breaker — 5 stages, armored walls, multi-ball, fireball & wide paddle.",
    },
    {
        "id": "Space Invaders",
        "label": "SPACE INVADERS",
        "badge": "1P / 2P",
        "icon": "space_invaders",
        "accent": (135, 255, 70),
        "score_key": "SPACE INVADERS",
        "mode_2p": "CO-OP",
        "desc": "Alien wave shooter — Marching pixel armada, destructible bunkers & rapid-fire UFOs.",
    },
    {
        "id": "Asteroids",
        "label": "ASTEROIDS",
        "badge": "1P / 2P",
        "icon": "asteroids",
        "accent": MAGENTA,
        "score_key": "ASTEROIDS",
        "mode_2p": "CO-OP",
        "desc": "360-degree vector thruster shooter — Split boulders, warp dodge & alien saucers.",
    },
    {
        "id": "Frogger",
        "label": "FROGGER",
        "badge": "1P / 2P",
        "icon": "frogger",
        "accent": (45, 240, 185),
        "score_key": "FROGGER",
        "mode_2p": "CO-OP",
        "desc": "Cyber-highway & river hopper — Dodge racers, ride logs & fill all 5 lily pads.",
    },
    {
        "id": "Light Cycles",
        "label": "LIGHT CYCLES",
        "badge": "1P / 2P",
        "icon": "light_cycles",
        "accent": (50, 165, 255),
        "score_key": "LIGHT CYCLES",
        "mode_2p": "DUEL",
        "desc": "Neon trail arena — Cut off rivals with turbo boost & glowing recharge orbs.",
    },
    {
        "id": "Bomber Blast",
        "label": "BOMBER BLAST",
        "badge": "1P / 2P",
        "icon": "bomber_blast",
        "accent": (255, 105, 85),
        "score_key": "BOMBER BLAST",
        "mode_2p": "BATTLE",
        "desc": "Tactical grid bomb arena — Chain-react crates, stack flame upgrades & blast foes.",
    },
]


def draw_parade(surface, anim_state, sprite_x, frame_count):
    """Draw the signature animated retro character parade along the bottom strip."""
    ground_y = HEIGHT - 22
    pygame.draw.line(surface, (40, 48, 88), (24, ground_y + 4), (WIDTH - 24, ground_y + 4), 2)

    if anim_state == 1:
        # Pac-Man chased by Blinky & Clyde with dots
        sprite_x += 4
        for dx in range(40, 220, 32):
            dot_x = int(sprite_x) + dx
            if 30 < dot_x < WIDTH - 30:
                pygame.draw.rect(surface, (255, 220, 160), (dot_x, ground_y - 16, 4, 4))

        for offset, g_col in ((-110, ORANGE), (-58, RED)):
            gx = int(sprite_x + offset)
            gy = ground_y - 14
            pygame.draw.circle(surface, g_col, (gx, gy), 13)
            pygame.draw.rect(surface, g_col, (gx - 13, gy, 26, 13))
            # Wavy skirt feet
            wobble = 2 if (frame_count // 6) % 2 == 0 else 0
            for fx in (-9, 0, 9):
                pygame.draw.circle(surface, g_col, (gx + fx, gy + 13 - wobble), 4)
            # Eyes looking right
            for ex in (-4, 6):
                pygame.draw.circle(surface, WHITE, (gx + ex, gy - 3), 4)
                pygame.draw.circle(surface, (30, 80, 255), (gx + ex + 2, gy - 3), 2)

        mouth_angle = abs(math.sin(frame_count * 0.18)) * 38
        px, py = int(sprite_x), ground_y - 14
        pygame.draw.circle(surface, GOLD, (px, py), 17)
        if mouth_angle > 3:
            dy = int(20 * math.tan(math.radians(mouth_angle)))
            pygame.draw.polygon(surface, BG_VOID, [(px, py), (px + 20, py - dy), (px + 20, py + dy)])
        if sprite_x > WIDTH + 260:
            return 2, WIDTH + 150

    elif anim_state == 2:
        # Starship blasting a retro asteroid
        sprite_x -= 5
        a_x, s_x = int(sprite_x - 160), int(sprite_x)
        cy = ground_y - 16
        # Jagged asteroid
        ast_pts = [
            (a_x, cy - 12),
            (a_x + 14, cy - 15),
            (a_x + 26, cy - 6),
            (a_x + 22, cy + 12),
            (a_x + 6, cy + 14),
            (a_x - 4, cy + 4),
        ]
        pygame.draw.polygon(surface, (190, 60, 75), ast_pts)
        pygame.draw.polygon(surface, (255, 130, 140), ast_pts, 2)
        # Starship facing left
        ship_pts = [(s_x - 20, cy), (s_x + 18, cy - 14), (s_x + 10, cy), (s_x + 18, cy + 14)]
        pygame.draw.polygon(surface, CYAN, ship_pts)
        pygame.draw.polygon(surface, WHITE, ship_pts, 1)
        # Thruster flicker
        fl = 8 + (frame_count % 6)
        pygame.draw.polygon(surface, ORANGE, [(s_x + 14, cy - 5), (s_x + 14 + fl, cy), (s_x + 14, cy + 5)])
        # Laser bolts
        if (frame_count // 6) % 2 == 0:
            pygame.draw.line(surface, GOLD, (s_x - 22, cy), (a_x + 26, cy), 3)
            pygame.draw.line(surface, WHITE, (s_x - 22, cy), (a_x + 26, cy), 1)
        if sprite_x < -280:
            return 3, -150

    elif anim_state == 3:
        # Classic beveled Tetris blocks marching
        sprite_x += 3
        i_x = int(sprite_x)
        for i in range(4):
            draw_beveled_block(surface, pygame.Rect(i_x + i * 18, ground_y - 16, 18, 18), CYAN)
        o_x = int(sprite_x - 95)
        for i in range(2):
            for j in range(2):
                draw_beveled_block(surface, pygame.Rect(o_x + i * 18, ground_y - 34 + j * 18, 18, 18), GOLD)
        t_x = int(sprite_x - 200)
        for dx, dy in ((0, 0), (-18, 0), (18, 0), (0, -18)):
            draw_beveled_block(surface, pygame.Rect(t_x + dx, ground_y - 16 + dy, 18, 18), PURPLE)
        if sprite_x > WIDTH + 280:
            return 4, WIDTH + 150

    elif anim_state == 4:
        # Neon Pong mini-rally
        sprite_x -= 4
        p1_x, p2_x = int(sprite_x), int(sprite_x - 160)
        ball_x = int(sprite_x - 80 + math.sin(frame_count * 0.12) * 68)
        ball_y = ground_y - 16 + int(math.cos(frame_count * 0.24) * 6)
        pygame.draw.rect(surface, MAGENTA, (p2_x, ground_y - 30, 8, 28), border_radius=2)
        pygame.draw.rect(surface, CYAN, (p1_x, ground_y - 30, 8, 28), border_radius=2)
        pygame.draw.rect(surface, WHITE, (ball_x - 4, ball_y - 4, 8, 8))
        if sprite_x < -280:
            return 5, -150

    elif anim_state == 5:
        # Spinning 6-chamber revolver cylinder
        sprite_x += 3
        c_x, c_y = int(sprite_x), ground_y - 18
        pygame.draw.circle(surface, (85, 92, 115), (c_x, c_y), 19)
        pygame.draw.circle(surface, WHITE, (c_x, c_y), 19, 2)
        for i in range(6):
            angle = math.radians(frame_count * 4.5 + i * 60)
            cx = c_x + int(math.cos(angle) * 11)
            cy = c_y + int(math.sin(angle) * 11)
            pygame.draw.circle(surface, RED if i == 0 else BG_VOID, (cx, cy), 4)
        pygame.draw.circle(surface, BG_VOID, (c_x, c_y), 3)
        if sprite_x > WIDTH + 260:
            return 6, WIDTH + 150

    elif anim_state == 6:
        # Pixel Snakey slithering left toward a pulsing apple
        sprite_x -= 4
        head_x = int(sprite_x)
        apple_x = head_x - 75
        pulse = 6 + int(abs(math.sin(frame_count * 0.15)) * 2)
        pygame.draw.circle(surface, RED, (apple_x, ground_y - 14), pulse)
        pygame.draw.rect(surface, GREEN, (apple_x - 1, ground_y - 23, 4, 4))
        for seg in range(7):
            sx = head_x + seg * 16
            sy = ground_y - 20 + int(math.sin(frame_count * 0.25 + seg * 0.7) * 3)
            col = WHITE if seg == 0 else blend_color(GREEN, CYAN, seg / 8.0)
            draw_beveled_block(surface, pygame.Rect(sx, sy, 15, 15), col)
        if sprite_x < -260:
            return 7, -150

    elif anim_state == 7:
        # Breakout paddle bouncing a glowing orb against neon bricks
        sprite_x += 3.5
        bx = int(sprite_x)
        for bi, bcol in enumerate((RED, ORANGE, GOLD, GREEN)):
            draw_beveled_block(surface, pygame.Rect(bx - 52 + bi * 26, ground_y - 36, 24, 10), bcol)
        orb_y = ground_y - 16 - int(abs(math.sin(frame_count * 0.16)) * 12)
        orb_x = bx + int(math.cos(frame_count * 0.08) * 28)
        pygame.draw.rect(surface, CYAN, (bx - 24, ground_y - 9, 48, 8), border_radius=3)
        pygame.draw.circle(surface, WHITE, (orb_x, orb_y), 4)
        if sprite_x > WIDTH + 260:
            return 8, WIDTH + 150

    elif anim_state == 8:
        # Space Invaders mini pixel alien patrol + defender shot
        sprite_x -= 3.5
        ix = int(sprite_x)
        bob = 3 if (frame_count // 12) % 2 == 0 else 0
        for idx_a, acol in enumerate((MAGENTA, CYAN, GREEN)):
            ax = ix + idx_a * 42
            ay = ground_y - 24 - bob
            pygame.draw.rect(surface, acol, (ax - 9, ay - 5, 18, 10), border_radius=2)
            pygame.draw.rect(surface, BG_VOID, (ax - 5, ay - 2, 3, 3))
            pygame.draw.rect(surface, BG_VOID, (ax + 2, ay - 2, 3, 3))
            pygame.draw.line(surface, acol, (ax - 7, ay + 5), (ax - 10, ay + 9), 2)
            pygame.draw.line(surface, acol, (ax + 7, ay + 5), (ax + 10, ay + 9), 2)
        if sprite_x < -260:
            return 9, -150

    elif anim_state == 9:
        # Asteroids vector fighter weaving past a spinning boulder
        sprite_x += 4
        sx = int(sprite_x)
        cy = ground_y - 18
        ang = frame_count * 0.06
        rx = sx + 75
        rock = [(rx + math.cos(ang + i * 1.05) * 14, cy + math.sin(ang + i * 1.05) * 13) for i in range(6)]
        pygame.draw.polygon(surface, MAGENTA, rock, 2)
        ship = [(sx + 16, cy), (sx - 12, cy - 10), (sx - 6, cy), (sx - 12, cy + 10)]
        pygame.draw.polygon(surface, CYAN, ship, 2)
        if (frame_count // 8) % 2 == 0:
            pygame.draw.circle(surface, GOLD, (sx + 36, cy), 3)
        if sprite_x > WIDTH + 260:
            return 10, WIDTH + 150

    elif anim_state == 10:
        # Frogger hopping left across the neon strip
        sprite_x -= 3.5
        fx = int(sprite_x)
        hop = int(abs(math.sin(frame_count * 0.18)) * 14)
        fy = ground_y - 12 - hop
        pygame.draw.circle(surface, (45, 240, 185), (fx, fy), 10)
        pygame.draw.circle(surface, GOLD, (fx - 6, fy - 4), 3)
        pygame.draw.circle(surface, GOLD, (fx - 6, fy + 4), 3)
        pygame.draw.rect(surface, RED, (fx + 56, ground_y - 20, 36, 16), border_radius=4)
        pygame.draw.circle(surface, GOLD, (fx + 58, ground_y - 15), 2)
        if sprite_x < -260:
            return 11, -150

    elif anim_state == 11:
        # Light Cycles racing with glowing neon ribbons
        sprite_x += 5.2
        lx = int(sprite_x)
        pygame.draw.line(surface, CYAN, (lx - 110, ground_y - 22), (lx, ground_y - 22), 4)
        pygame.draw.rect(surface, WHITE, (lx - 3, ground_y - 25, 8, 6))
        pygame.draw.line(surface, MAGENTA, (lx - 145, ground_y - 10), (lx - 36, ground_y - 10), 4)
        pygame.draw.rect(surface, WHITE, (lx - 39, ground_y - 13, 8, 6))
        if sprite_x > WIDTH + 280:
            return 12, WIDTH + 150

    elif anim_state == 12:
        # Bomber Blast character dashing ahead of a ticking bomb
        sprite_x -= 4
        bx = int(sprite_x)
        cy = ground_y - 16
        # Bomber sprite
        pygame.draw.circle(surface, CYAN, (bx, cy), 12)
        pygame.draw.circle(surface, WHITE, (bx, cy), 12, 1)
        pygame.draw.rect(surface, BG_VOID, (bx - 8, cy - 4, 12, 7), border_radius=2)
        pygame.draw.rect(surface, GOLD, (bx - 6, cy - 2, 3, 3))
        # Ticking bomb behind
        bomb_x = bx + 54
        b_rad = 10 + (2 if (frame_count // 6) % 2 == 0 else 0)
        pygame.draw.circle(surface, (48, 54, 78), (bomb_x, cy + 2), b_rad)
        pygame.draw.circle(surface, ORANGE, (bomb_x, cy + 2), b_rad, 2)
        pygame.draw.circle(surface, GOLD if (frame_count // 4) % 2 == 0 else RED, (bomb_x + 7, cy - 10), 4)
        if sprite_x < -260:
            return 1, -150

    return anim_state, sprite_x


def main():
    pygame.init()
    try:
        pygame.mixer.init()
    except Exception:
        pass

    database.init_db()
    audio.init_main_audio()

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Blitz and Chips — Retro Arcade")
    clock = pygame.time.Clock()

    # Fonts
    title_font = get_font(54, bold=True)
    sub_title_font = get_font(44, bold=True)
    btn_font = get_font(26, bold=True)
    small_font = get_font(20, bold=True)
    tiny_font = get_font(17, bold=False)

    # Background starfield
    starfield = RetroStarfield(WIDTH, HEIGHT, count=110, direction="down")

    # Build main menu cartridge buttons (6 Retro Classics + 6 Arcade Legends)
    left_buttons = []
    for i, item in enumerate(RETRO_CATALOG_LEFT):
        left_buttons.append(
            RetroButton(
                58,
                152 + i * 56,
                548,
                48,
                item["label"],
                accent_color=item["accent"],
                bg_color=(16, 20, 42),
                font=btn_font,
                badge=item["badge"],
                icon_key=item["icon"],
                description=item["desc"],
                action_id=item["id"],
            )
        )

    right_buttons = []
    for i, item in enumerate(RETRO_CATALOG_RIGHT):
        right_buttons.append(
            RetroButton(
                674,
                152 + i * 56,
                548,
                48,
                item["label"],
                accent_color=item["accent"],
                bg_color=(24, 16, 40),
                font=btn_font,
                badge=item["badge"],
                icon_key=item["icon"],
                description=item["desc"],
                action_id=item["id"],
            )
        )

    all_game_buttons = left_buttons + right_buttons
    catalog_by_id = {item["id"]: item for item in RETRO_CATALOG_LEFT + RETRO_CATALOG_RIGHT}

    # Bottom utility dock buttons
    mute_btn = RetroButton(40, 568, 175, 44, "AUDIO: ON", GREEN, (16, 30, 26), small_font)
    crt_btn = RetroButton(228, 568, 155, 44, "CRT: ON", CYAN, (16, 24, 40), small_font)
    hof_btn = RetroButton(396, 568, 198, 44, "HALL OF FAME", GOLD, (32, 26, 14), small_font)
    exit_btn = RetroButton(1055, 568, 185, 44, "EXIT ARCADE", RED, (40, 14, 18), small_font)

    # Sub-screen buttons
    cx = WIDTH // 2
    sel_1p = RetroButton(cx - 210, 278, 420, 68, "1 PLAYER ARCADE", CYAN, (16, 24, 48), get_font(30))
    sel_2p = RetroButton(cx - 210, 366, 420, 68, "2 PLAYERS BATTLE", MAGENTA, (38, 16, 44), get_font(30))
    back_btn = RetroButton(cx - 125, 496, 250, 50, "BACK TO MENU", RED, (40, 16, 20), small_font)

    pts_5 = RetroButton(cx - 200, 248, 400, 58, "FIRST TO 5 POINTS", CYAN, (16, 24, 48), get_font(28))
    pts_10 = RetroButton(cx - 200, 322, 400, 58, "FIRST TO 10 POINTS", GOLD, (34, 28, 16), get_font(28))
    pts_inf = RetroButton(cx - 200, 396, 400, 58, "ENDLESS RALLY", PURPLE, (28, 18, 46), get_font(28))

    cont_btn = RetroButton(cx - 165, 622, 330, 48, "RETURN TO MENU", CYAN, (16, 24, 48), small_font)
    prev_sb_btn = RetroButton(120, 118, 140, 42, "< PREV", GOLD, (32, 26, 14), small_font)
    next_sb_btn = RetroButton(WIDTH - 260, 118, 140, 42, "NEXT >", GOLD, (32, 26, 14), small_font)

    # Menu state
    is_muted = False
    current_state = "MAIN_MENU"
    target_game = ""
    temp_players = 1
    p1_name, p2_name = "", ""
    active_input = 1
    selected_idx = 0

    pending_game = "STARSHIP"
    pending_score = 0
    hs_name = ""
    sb_message = ""
    sb_game_idx = 0
    sb_return_from_hof = False

    # Cache top score per game for fast footer preview
    top_score_cache = {}

    def refresh_top_score_cache():
        top_score_cache.clear()
        for g_name in database.SCOREBOARD_GAMES:
            rows = database.get_top_10(g_name)
            top_score_cache[g_name] = rows[0] if rows else None

    refresh_top_score_cache()

    sprite_x = -150
    anim_state = 1
    frame_count = 0

    def check_score_return(game_id, score_returned):
        nonlocal current_state, pending_game, pending_score, hs_name, sb_message, sb_game_idx, sb_return_from_hof
        sb_return_from_hof = False
        if score_returned is not None:
            if isinstance(score_returned, tuple):
                pending_game = score_returned[0]
                pending_score = score_returned[1]
            else:
                pending_game = game_id.upper()
                pending_score = score_returned

            if pending_game in database.SCOREBOARD_GAMES:
                sb_game_idx = database.SCOREBOARD_GAMES.index(pending_game)

            if database.is_high_score(pending_game, pending_score):
                current_state = "NEW_HIGH_SCORE"
                hs_name = ""
                audio.play_sfx("levelup", is_muted)
            else:
                current_state = "SCOREBOARD"
                sb_message = f"FINAL SCORE: {pending_score:,}  —  DID NOT REACH TOP 10"
        else:
            current_state = "MAIN_MENU"

    def launch_retro_game(game_name, players, n1, n2):
        nonlocal current_state
        if game_name == "Starship":
            check_score_return("STARSHIP", start_starship(screen, is_muted, players, n1, n2))
        elif game_name == "Russian Roulette":
            start_roulette(screen, is_muted, players, n1, n2)
            current_state = "MAIN_MENU"
        elif game_name == "Pacman":
            check_score_return("PACMAN", start_pacman(screen, is_muted, players, n1, n2))
        elif game_name == "Tetris":
            check_score_return("TETRIS", start_tetris(screen, is_muted, players, n1, n2))
        elif game_name == "Snakey":
            check_score_return("SNAKEY", start_snakey(screen, is_muted, players, n1, n2))
        elif game_name == "Breakout":
            check_score_return("BREAKOUT", start_breakout(screen, is_muted, players, n1, n2))
        elif game_name == "Space Invaders":
            check_score_return("SPACE INVADERS", start_space_invaders(screen, is_muted, players, n1, n2))
        elif game_name == "Asteroids":
            check_score_return("ASTEROIDS", start_asteroids(screen, is_muted, players, n1, n2))
        elif game_name == "Frogger":
            check_score_return("FROGGER", start_frogger(screen, is_muted, players, n1, n2))
        elif game_name == "Light Cycles":
            check_score_return("LIGHT CYCLES", start_light_cycles(screen, is_muted, players, n1, n2))
        elif game_name == "Bomber Blast":
            check_score_return("BOMBER BLAST", start_bomber_blast(screen, is_muted, players, n1, n2))

    def activate_game_by_id(game_id):
        nonlocal target_game, current_state
        target_game = game_id
        meta = catalog_by_id.get(game_id, {})
        mode_2p = meta.get("mode_2p", "BATTLE")
        sel_2p.text = f"2 PLAYERS {mode_2p}"
        current_state = f"{game_id.upper()}_SELECT"

    def toggle_mute():
        nonlocal is_muted
        is_muted = not is_muted
        audio.set_main_music_muted(is_muted)
        mute_btn.text = "AUDIO: OFF" if is_muted else "AUDIO: ON"
        mute_btn.accent_color = RED if is_muted else GREEN
        mute_btn.bg_color = (40, 14, 18) if is_muted else (16, 30, 26)

    def toggle_crt():
        new_val = not is_crt_enabled()
        set_crt_enabled(new_val)
        crt_btn.text = "CRT: ON" if new_val else "CRT: OFF"
        crt_btn.accent_color = CYAN if new_val else SLATE

    running = True
    while running:
        frame_count += 1
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # --- KEYBOARD HANDLING ---
            if event.type == pygame.KEYDOWN:
                if current_state == "MAIN_MENU":
                    if event.key == pygame.K_m:
                        toggle_mute()
                    elif event.key == pygame.K_c:
                        toggle_crt()
                    elif event.key == pygame.K_h:
                        audio.play_click(is_muted)
                        sb_return_from_hof = True
                        pending_game = database.SCOREBOARD_GAMES[sb_game_idx]
                        sb_message = "BLITZ AND CHIPS ALL-TIME LEADERBOARDS  (< / > TO BROWSE)"
                        current_state = "SCOREBOARD"
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        selected_idx = (selected_idx + 1) % len(all_game_buttons)
                        audio.play_sfx("hover", is_muted)
                    elif event.key in (pygame.K_UP, pygame.K_w):
                        selected_idx = (selected_idx - 1) % len(all_game_buttons)
                        audio.play_sfx("hover", is_muted)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        if selected_idx < len(left_buttons):
                            selected_idx = len(left_buttons) + min(selected_idx, len(right_buttons) - 1)
                            audio.play_sfx("hover", is_muted)
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        if selected_idx >= len(left_buttons):
                            selected_idx = selected_idx - len(left_buttons)
                            audio.play_sfx("hover", is_muted)
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        audio.play_click(is_muted)
                        activate_game_by_id(all_game_buttons[selected_idx].action_id)
                    elif event.key == pygame.K_ESCAPE:
                        running = False

                elif current_state == "NEW_HIGH_SCORE":
                    if event.key == pygame.K_RETURN and hs_name.strip() != "":
                        database.add_score(pending_game, hs_name.strip(), pending_score)
                        refresh_top_score_cache()
                        audio.play_sfx("score", is_muted)
                        current_state = "SCOREBOARD"
                        sb_message = f"SCORE SAVED! {hs_name.strip().upper()} ENTERED THE HALL OF FAME!"
                    elif event.key == pygame.K_BACKSPACE:
                        hs_name = hs_name[:-1]
                    elif event.key == pygame.K_ESCAPE:
                        current_state = "MAIN_MENU"
                    else:
                        if event.unicode.isprintable() and len(hs_name) < 12:
                            hs_name += event.unicode

                elif current_state == "NAME_INPUT":
                    if event.key == pygame.K_RETURN:
                        if active_input == 1:
                            active_input = 2
                            audio.play_sfx("hover", is_muted)
                        else:
                            n1 = p1_name.strip() or "Player 1"
                            n2 = p2_name.strip() or "Player 2"
                            p1_name, p2_name = n1, n2
                            audio.play_click(is_muted)
                            if target_game == "Pong":
                                current_state = "PONG_POINTS"
                            else:
                                launch_retro_game(target_game, 2, p1_name, p2_name)
                    elif event.key == pygame.K_BACKSPACE:
                        if active_input == 1:
                            p1_name = p1_name[:-1]
                        else:
                            p2_name = p2_name[:-1]
                    elif event.key == pygame.K_TAB:
                        active_input = 2 if active_input == 1 else 1
                    elif event.key == pygame.K_ESCAPE:
                        audio.play_sfx("back", is_muted)
                        current_state = f"{target_game.upper()}_SELECT"
                    else:
                        if event.unicode.isprintable():
                            if active_input == 1 and len(p1_name) < 10:
                                p1_name += event.unicode
                            elif active_input == 2 and len(p2_name) < 10:
                                p2_name += event.unicode

                elif "_SELECT" in current_state:
                    if event.key == pygame.K_ESCAPE:
                        audio.play_sfx("back", is_muted)
                        current_state = "MAIN_MENU"
                    elif event.key == pygame.K_1:
                        audio.play_click(is_muted)
                        temp_players, p1_name, p2_name = 1, "Player 1", "AI"
                        if target_game == "Pong":
                            current_state = "PONG_POINTS"
                        else:
                            launch_retro_game(target_game, 1, p1_name, p2_name)
                    elif event.key == pygame.K_2:
                        audio.play_click(is_muted)
                        temp_players, p1_name, p2_name, active_input = 2, "", "", 1
                        current_state = "NAME_INPUT"

                elif current_state == "PONG_POINTS":
                    if event.key == pygame.K_ESCAPE:
                        audio.play_sfx("back", is_muted)
                        current_state = "NAME_INPUT" if temp_players == 2 else "PONG_SELECT"

                elif current_state == "SCOREBOARD":
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                        audio.play_sfx("back", is_muted)
                        current_state = "MAIN_MENU"
                    elif event.key in (pygame.K_LEFT, pygame.K_a):
                        sb_game_idx = (sb_game_idx - 1) % len(database.SCOREBOARD_GAMES)
                        pending_game = database.SCOREBOARD_GAMES[sb_game_idx]
                        if sb_return_from_hof:
                            sb_message = "BLITZ AND CHIPS ALL-TIME LEADERBOARDS  (< / > TO BROWSE)"
                        audio.play_sfx("hover", is_muted)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        sb_game_idx = (sb_game_idx + 1) % len(database.SCOREBOARD_GAMES)
                        pending_game = database.SCOREBOARD_GAMES[sb_game_idx]
                        if sb_return_from_hof:
                            sb_message = "BLITZ AND CHIPS ALL-TIME LEADERBOARDS  (< / > TO BROWSE)"
                        audio.play_sfx("hover", is_muted)

            # --- MOUSE HANDLING ---
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if current_state == "MAIN_MENU":
                    if mute_btn.is_hovered:
                        toggle_mute()
                        audio.play_click(is_muted)
                    elif crt_btn.is_hovered:
                        audio.play_click(is_muted)
                        toggle_crt()
                    elif hof_btn.is_hovered:
                        audio.play_click(is_muted)
                        sb_return_from_hof = True
                        pending_game = database.SCOREBOARD_GAMES[sb_game_idx]
                        sb_message = "BLITZ AND CHIPS ALL-TIME LEADERBOARDS  (< / > TO BROWSE)"
                        current_state = "SCOREBOARD"
                    elif exit_btn.is_hovered:
                        audio.play_sfx("back", is_muted)
                        running = False
                    else:
                        for idx, b in enumerate(all_game_buttons):
                            if b.is_hovered:
                                selected_idx = idx
                                audio.play_click(is_muted)
                                activate_game_by_id(b.action_id)
                                break

                elif "_SELECT" in current_state:
                    if back_btn.is_hovered:
                        audio.play_sfx("back", is_muted)
                        current_state = "MAIN_MENU"
                    elif sel_1p.is_hovered:
                        audio.play_click(is_muted)
                        temp_players, p1_name, p2_name = 1, "Player 1", "AI"
                        if target_game == "Pong":
                            current_state = "PONG_POINTS"
                        else:
                            launch_retro_game(target_game, 1, p1_name, p2_name)
                    elif sel_2p.is_hovered:
                        audio.play_click(is_muted)
                        temp_players, p1_name, p2_name, active_input = 2, "", "", 1
                        current_state = "NAME_INPUT"

                elif current_state == "PONG_POINTS":
                    if back_btn.is_hovered:
                        audio.play_sfx("back", is_muted)
                        current_state = "NAME_INPUT" if temp_players == 2 else "PONG_SELECT"
                    elif pts_5.is_hovered:
                        audio.play_click(is_muted)
                        start_pong(screen, is_muted, temp_players, 5, p1_name, p2_name)
                        current_state = "MAIN_MENU"
                    elif pts_10.is_hovered:
                        audio.play_click(is_muted)
                        start_pong(screen, is_muted, temp_players, 10, p1_name, p2_name)
                        current_state = "MAIN_MENU"
                    elif pts_inf.is_hovered:
                        audio.play_click(is_muted)
                        start_pong(screen, is_muted, temp_players, 0, p1_name, p2_name)
                        current_state = "MAIN_MENU"

                elif current_state == "SCOREBOARD":
                    if cont_btn.is_hovered:
                        audio.play_click(is_muted)
                        current_state = "MAIN_MENU"
                    elif prev_sb_btn.is_hovered:
                        audio.play_sfx("hover", is_muted)
                        sb_game_idx = (sb_game_idx - 1) % len(database.SCOREBOARD_GAMES)
                        pending_game = database.SCOREBOARD_GAMES[sb_game_idx]
                    elif next_sb_btn.is_hovered:
                        audio.play_sfx("hover", is_muted)
                        sb_game_idx = (sb_game_idx + 1) % len(database.SCOREBOARD_GAMES)
                        pending_game = database.SCOREBOARD_GAMES[sb_game_idx]

        # ================= BACKGROUND =================
        screen.fill(BG_VOID)
        starfield.update_and_draw(screen, frame_count, speed_mult=0.8)
        draw_synthwave_grid(screen, 520, frame_count * 0.015, color=(42, 26, 86))

        # ================= FOREGROUND UI =================
        if current_state == "MAIN_MENU":
            # Marquee Header Box
            header_rect = pygame.Rect(40, 14, WIDTH - 80, 92)
            draw_panel(screen, header_rect, bg_color=(12, 15, 32), border_color=CYAN)

            # Animated subtle neon rainbow bar across marquee top
            bar_colors = [CYAN, PURPLE, MAGENTA, GOLD, GREEN]
            seg_w = (header_rect.width - 20) // len(bar_colors)
            for idx, col in enumerate(bar_colors):
                pulse = 0.65 + 0.35 * math.sin(frame_count * 0.08 + idx * 0.9)
                pygame.draw.rect(
                    screen,
                    scale_color(col, pulse),
                    (header_rect.left + 10 + idx * seg_w, header_rect.top + 6, seg_w - 4, 3),
                )

            draw_retro_text(
                screen,
                "BLITZ AND CHIPS",
                title_font,
                CYAN,
                center=(cx, 51),
                shadow_offset=3,
                glow=True,
            )

            blink = (frame_count // 32) % 2 == 0
            sub_col = GOLD if blink else SLATE
            draw_retro_text(
                screen,
                "*  RETRO ARCADE CABINET  //  INSERT COIN OR SELECT A CARTRIDGE  *",
                tiny_font,
                sub_col,
                center=(cx, 88),
                shadow_offset=1,
            )

            # Side tags inside marquee
            draw_retro_text(screen, "SYS: BLITZ OS v2.0", tiny_font, SLATE, topleft=(64, 26), shadow_offset=1)
            draw_retro_text(screen, "CREDITS: FREE PLAY", tiny_font, GREEN, topleft=(64, 48), shadow_offset=1)
            draw_retro_text(screen, "12 RETRO GAMES", tiny_font, SLATE, topright=(WIDTH - 64, 26), shadow_offset=1)
            draw_retro_text(screen, "60 FPS // CRT MODE", tiny_font, MAGENTA, topright=(WIDTH - 64, 48), shadow_offset=1)

            # Two Column Panels
            left_panel = pygame.Rect(40, 120, 584, 386)
            right_panel = pygame.Rect(656, 120, 584, 386)
            draw_panel(screen, left_panel, bg_color=(11, 14, 28), border_color=CYAN, title="RETRO CLASSICS")
            draw_panel(screen, right_panel, bg_color=(18, 12, 30), border_color=MAGENTA, title="ARCADE LEGENDS")

            # Hover tracking + keyboard highlight
            hovered_game = None
            for idx, b in enumerate(all_game_buttons):
                if b.check_hover(mouse_pos):
                    audio.play_sfx("hover", is_muted)
                if b.is_hovered:
                    selected_idx = idx
                    hovered_game = b
                b.is_selected = idx == selected_idx
                b.draw(screen, frame_count)

            active_btn = hovered_game if hovered_game else all_game_buttons[selected_idx]
            active_meta = catalog_by_id[active_btn.action_id]

            # Info Ticker Bar
            info_rect = pygame.Rect(40, 518, WIDTH - 80, 38)
            pygame.draw.rect(screen, (10, 12, 24), info_rect, border_radius=6)
            pygame.draw.rect(screen, scale_color(active_meta["accent"], 0.75), info_rect, 1, border_radius=6)
            draw_retro_text(
                screen,
                f"[{active_meta['label']}]  {active_meta['desc']}",
                tiny_font,
                WHITE,
                midleft=(56, info_rect.centery),
                shadow_offset=1,
            )

            # Live Top-1 Score badge on right of info bar
            sk = active_meta.get("score_key")
            if sk and top_score_cache.get(sk):
                champ, pts = top_score_cache[sk]
                hs_text = f"HI-SCORE: {champ.upper()} ({pts:,})"
                draw_retro_text(screen, hs_text, tiny_font, GOLD, midright=(WIDTH - 56, info_rect.centery), shadow_offset=1)
            else:
                draw_retro_text(screen, "VERSUS DUEL MODE", tiny_font, SLATE, midright=(WIDTH - 56, info_rect.centery), shadow_offset=1)

            # Bottom Control Dock
            for util_btn in (mute_btn, crt_btn, hof_btn, exit_btn):
                if util_btn.check_hover(mouse_pos):
                    audio.play_sfx("hover", is_muted)
                util_btn.draw(screen, frame_count)

            draw_retro_text(
                screen,
                "ARROWS/MOUSE  |  [M] MUTE  |  [C] CRT  |  [H] SCORES",
                tiny_font,
                SLATE,
                center=(824, 590),
                shadow_offset=1,
            )

        elif "_SELECT" in current_state or current_state == "PONG_POINTS":
            modal = pygame.Rect(cx - 320, 105, 640, 470)
            meta = catalog_by_id.get(target_game, {"accent": CYAN, "desc": ""})
            accent = meta["accent"]
            draw_panel(screen, modal, bg_color=BG_PANEL_DARK, border_color=accent, title="CARTRIDGE SETUP")

            draw_retro_text(
                screen,
                target_game.upper(),
                title_font,
                accent,
                center=(cx, 170),
                shadow_offset=3,
                glow=True,
            )
            sub_txt = "CHOOSE WINNING POINT LIMIT" if "POINTS" in current_state else "SELECT NUMBER OF PLAYERS"
            draw_retro_text(screen, sub_txt, small_font, GOLD, center=(cx, 218))

            btns = [pts_5, pts_10, pts_inf, back_btn] if "POINTS" in current_state else [sel_1p, sel_2p, back_btn]
            for b in btns:
                if b.check_hover(mouse_pos):
                    audio.play_sfx("hover", is_muted)
                b.draw(screen, frame_count)

            draw_retro_text(screen, meta["desc"], tiny_font, SLATE, center=(cx, 600), shadow_offset=1)

        elif current_state == "NAME_INPUT":
            modal = pygame.Rect(cx - 340, 110, 680, 440)
            draw_panel(screen, modal, bg_color=BG_PANEL_DARK, border_color=MAGENTA, title="2P VERSUS SETUP")

            draw_retro_text(
                screen,
                "ENTER PLAYER NAMES",
                sub_title_font,
                CYAN,
                center=(cx, 178),
                shadow_offset=3,
                glow=True,
            )

            for i, (name_val, act, col) in enumerate(((p1_name, 1, CYAN), (p2_name, 2, GREEN))):
                is_act = active_input == act
                box = pygame.Rect(cx - 250, 238 + i * 98, 500, 64)
                fill = blend_color(BG_PANEL, col, 0.22) if is_act else BG_PANEL
                pygame.draw.rect(screen, fill, box, border_radius=8)
                pygame.draw.rect(screen, WHITE if is_act else scale_color(col, 0.6), box, 2, border_radius=8)

                cursor = "_" if (is_act and (frame_count // 22) % 2 == 0) else ""
                draw_retro_text(
                    screen,
                    f"PLAYER {act}:",
                    small_font,
                    col,
                    midleft=(box.left + 18, box.centery),
                )
                draw_retro_text(
                    screen,
                    f"{name_val}{cursor}",
                    get_font(28, bold=True),
                    WHITE,
                    midleft=(box.left + 155, box.centery),
                )

            draw_retro_text(
                screen,
                "TYPE NAME   |   [TAB] SWITCH   |   [ENTER] CONTINUE   |   [ESC] BACK",
                tiny_font,
                GOLD,
                center=(cx, 488),
            )

        elif current_state == "NEW_HIGH_SCORE":
            modal = pygame.Rect(cx - 360, 115, 720, 450)
            draw_panel(screen, modal, bg_color=(18, 15, 30), border_color=GOLD, title="HALL OF FAME")

            draw_retro_text(
                screen,
                "NEW HIGH SCORE!",
                title_font,
                GOLD,
                center=(cx, 188),
                shadow_offset=3,
                glow=True,
            )
            draw_retro_text(
                screen,
                f"{pending_game}   //   SCORE: {pending_score:,}",
                get_font(30, bold=True),
                CYAN,
                center=(cx, 255),
            )

            box = pygame.Rect(cx - 250, 315, 500, 68)
            pygame.draw.rect(screen, (24, 22, 46), box, border_radius=8)
            pygame.draw.rect(screen, GOLD, box, 2, border_radius=8)
            cursor = "_" if (frame_count // 20) % 2 == 0 else ""
            draw_retro_text(
                screen,
                f"INITIALS / NAME: {hs_name}{cursor}",
                get_font(28, bold=True),
                WHITE,
                midleft=(box.left + 22, box.centery),
            )
            draw_retro_text(
                screen,
                "TYPE YOUR NAME AND PRESS [ENTER] TO SAVE TO LEADERBOARD",
                tiny_font,
                SLATE,
                center=(cx, 435),
            )

        elif current_state == "SCOREBOARD":
            board_rect = pygame.Rect(105, 36, WIDTH - 210, 566)
            draw_panel(screen, board_rect, bg_color=BG_PANEL_DARK, border_color=GOLD, title="HALL OF FAME")

            draw_retro_text(
                screen,
                f"{pending_game}  TOP 10",
                sub_title_font,
                GOLD,
                center=(cx, 82),
                shadow_offset=3,
                glow=True,
            )

            if prev_sb_btn.check_hover(mouse_pos):
                audio.play_sfx("hover", is_muted)
            if next_sb_btn.check_hover(mouse_pos):
                audio.play_sfx("hover", is_muted)
            prev_sb_btn.draw(screen, frame_count)
            next_sb_btn.draw(screen, frame_count)

            if sb_message:
                msg_col = GREEN if "SAVED" in sb_message else (GOLD if "BROWSE" in sb_message else RED)
                draw_retro_text(screen, sb_message, tiny_font, msg_col, center=(cx, 138))

            # Table header
            hdr_y = 178
            draw_retro_text(screen, "RANK", tiny_font, CYAN, midleft=(225, hdr_y))
            draw_retro_text(screen, "PLAYER", tiny_font, CYAN, midleft=(340, hdr_y))
            draw_retro_text(screen, "SCORE", tiny_font, CYAN, midright=(WIDTH - 225, hdr_y))
            pygame.draw.line(screen, DARK_SLATE, (205, hdr_y + 18), (WIDTH - 205, hdr_y + 18), 2)

            top_10 = database.get_top_10(pending_game)
            rank_colors = [GOLD, (210, 220, 235), (218, 145, 75)]
            row_font = get_font(24, bold=True)
            for i, (name, sc) in enumerate(top_10):
                ry = 216 + i * 37
                if i % 2 == 0:
                    pygame.draw.rect(screen, (16, 20, 38), (205, ry - 15, WIDTH - 410, 32), border_radius=4)
                col = rank_colors[i] if i < 3 else WHITE
                rank_lbl = f"#{i + 1:02d}"
                draw_retro_text(screen, rank_lbl, row_font, col, midleft=(225, ry))
                draw_retro_text(screen, str(name), row_font, col, midleft=(340, ry))
                draw_retro_text(screen, f"{sc:,}", row_font, col, midright=(WIDTH - 225, ry))

            if cont_btn.check_hover(mouse_pos):
                audio.play_sfx("hover", is_muted)
            cont_btn.draw(screen, frame_count)

        # ================= BOTTOM CHARACTER PARADE =================
        if current_state == "MAIN_MENU" or "_SELECT" in current_state or current_state in ("NAME_INPUT", "PONG_POINTS"):
            anim_state, sprite_x = draw_parade(screen, anim_state, sprite_x, frame_count)

        apply_crt_overlay(screen)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()

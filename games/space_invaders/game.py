"""Space Invaders — Classic Neon Alien Wave Shooter (1P / 2P Co-op)."""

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
    RetroStarfield,
    apply_crt_overlay,
    draw_footer_hint,
    draw_game_over_modal,
    draw_heart,
    draw_hud_bar,
    draw_retro_text,
    get_font,
    scale_color,
)

LIME = (135, 255, 70)

# Authentic 2-frame pixel-art sprites for 3 classic alien tiers
ALIEN_SPRITES = {
    "squid": [
        [
            "...XX...",
            "..XXXX..",
            ".XXXXXX.",
            "XX.XX.XX",
            "XXXXXXXX",
            "..X..X..",
            ".X.XX.X.",
            "X.X..X.X",
        ],
        [
            "...XX...",
            "..XXXX..",
            ".XXXXXX.",
            "XX.XX.XX",
            "XXXXXXXX",
            ".X.XX.X.",
            "X......X",
            ".X....X.",
        ],
    ],
    "crab": [
        [
            "..X.....X..",
            "...X...X...",
            "..XXXXXXX..",
            ".XX.XXX.XX.",
            "XXXXXXXXXXX",
            "X.XXXXXXX.X",
            "X.X.....X.X",
            "...XX.XX...",
        ],
        [
            "..X.....X..",
            "X..X...X..X",
            "X.XXXXXXX.X",
            "XXX.XXX.XXX",
            "XXXXXXXXXXX",
            ".XXXXXXXXX.",
            "..X.....X..",
            ".X.......X.",
        ],
    ],
    "octopus": [
        [
            "....XXXX....",
            ".XXXXXXXXXX.",
            "XXXXXXXXXXXX",
            "XXX..XX..XXX",
            "XXXXXXXXXXXX",
            "...XX..XX...",
            "..XX.XX.XX..",
            "XX........XX",
        ],
        [
            "....XXXX....",
            ".XXXXXXXXXX.",
            "XXXXXXXXXXXX",
            "XXX..XX..XXX",
            "XXXXXXXXXXXX",
            "..XXX..XXX..",
            ".XX..XX..XX.",
            "..XX....XX..",
        ],
    ],
}

BUNKER_TEMPLATE = [
    "...XXXXXXXX...",
    "..XXXXXXXXXX..",
    ".XXXXXXXXXXXX.",
    "XXXXXXXXXXXXXX",
    "XXXXXXXXXXXXXX",
    "XXXXXXXXXXXXXX",
    "XXXX......XXXX",
    "XXX........XXX",
    "XXX........XXX",
]


def _draw_pixel_sprite(surface, sprite, x, y, pixel_size, color):
    for r, row in enumerate(sprite):
        for c, ch in enumerate(row):
            if ch == "X":
                pygame.draw.rect(
                    surface,
                    color,
                    (x + c * pixel_size, y + r * pixel_size, pixel_size, pixel_size),
                )


def _draw_cannon(surface, rect: pygame.Rect, color, invuln: int, rapid: bool):
    if invuln > 0 and (invuln // 4) % 2 == 0:
        return
    cx = rect.centerx
    glow_col = GOLD if rapid else color
    pygame.draw.rect(surface, scale_color(glow_col, 0.28), rect.inflate(8, 6), border_radius=5)
    # Barrel tip
    pygame.draw.rect(surface, WHITE, (cx - 3, rect.top - 7, 6, 9))
    # Upper turret
    pygame.draw.rect(surface, color, (cx - 11, rect.top, 22, 8), border_radius=2)
    # Base hull
    pygame.draw.rect(surface, color, (rect.left, rect.top + 7, rect.width, rect.height - 7), border_radius=3)
    pygame.draw.rect(surface, WHITE, (rect.left + 6, rect.top + 11, rect.width - 12, 4))
    if rapid:
        pygame.draw.rect(surface, GOLD, rect, 2, border_radius=3)


def _draw_ufo(surface, rect: pygame.Rect, frame: int):
    cx, cy = rect.centerx, rect.centery
    pygame.draw.ellipse(surface, scale_color(RED, 0.35), rect.inflate(10, 8))
    pygame.draw.ellipse(surface, RED, rect)
    pygame.draw.ellipse(surface, MAGENTA, (cx - 16, rect.top - 6, 32, 14))
    pygame.draw.ellipse(surface, WHITE, rect, 2)
    # Rotating beacon lights
    for i in range(4):
        lx = rect.left + 10 + i * 14
        col = GOLD if ((frame // 6) + i) % 2 == 0 else CYAN
        pygame.draw.circle(surface, col, (lx, cy + 1), 3)


def _build_bunkers(width: int, bunker_y: int):
    block_sz = 6
    bunker_w = len(BUNKER_TEMPLATE[0]) * block_sz
    xs = [
        int(width * 0.20) - bunker_w // 2,
        int(width * 0.40) - bunker_w // 2,
        int(width * 0.60) - bunker_w // 2,
        int(width * 0.80) - bunker_w // 2,
    ]
    blocks = []
    for bx in xs:
        for r, row in enumerate(BUNKER_TEMPLATE):
            for c, ch in enumerate(row):
                if ch == "X":
                    blocks.append(pygame.Rect(bx + c * block_sz, bunker_y + r * block_sz, block_sz, block_sz))
    return blocks


def _build_wave(width: int, hud_h: int, wave: int):
    cols = 11
    rows = 5
    cell_w = 62
    cell_h = 44
    total_w = (cols - 1) * cell_w + 40
    start_x = (width - total_w) // 2
    start_y = hud_h + 62 + min(88, (wave - 1) * 16)

    aliens = []
    for r in range(rows):
        if r == 0:
            kind, col, pts = "squid", MAGENTA, 30
        elif r in (1, 2):
            kind, col, pts = "crab", CYAN, 20
        else:
            kind, col, pts = "octopus", LIME, 10
        spr = ALIEN_SPRITES[kind][0]
        w = len(spr[0]) * 3
        h = len(spr) * 3
        for c in range(cols):
            ax = start_x + c * cell_w + (40 - w) // 2
            ay = start_y + r * cell_h
            aliens.append(
                {
                    "rect": pygame.Rect(ax, ay, w, h),
                    "kind": kind,
                    "color": col,
                    "points": pts,
                    "row": r,
                    "col": c,
                }
            )
    return aliens


def start_space_invaders(screen, is_muted, players, p1_name="P1", p2_name="P2"):
    clock = pygame.time.Clock()
    WIDTH, HEIGHT = screen.get_size()

    music = audio.GameMusicSession(is_muted)
    music.start()

    hud_h = 62
    ground_y = HEIGHT - 48
    player_y = ground_y - 26
    bunker_y = ground_y - 106

    score_font = get_font(32, bold=True)
    small_font = get_font(22, bold=True)
    tiny_font = get_font(18, bold=True)

    starfield = RetroStarfield(WIDTH, HEIGHT, count=105, direction="down")
    particles = ParticleSystem()
    popups = FloatingTextManager()

    def reset_game():
        p1 = pygame.Rect(WIDTH // 3 if players == 2 else WIDTH // 2 - 24, player_y, 48, 22)
        p2 = pygame.Rect(2 * WIDTH // 3 - 24, player_y, 48, 22) if players == 2 else None
        wave = 1
        aliens = _build_wave(WIDTH, hud_h, wave)
        bunkers = _build_bunkers(WIDTH, bunker_y)
        return (
            p1,
            p2,
            wave,
            aliens,
            bunkers,
            [],  # p_bullets
            [],  # e_bullets
            [],  # drops
            None,  # ufo
            0,  # score
            3,  # l1
            3 if players == 2 else 0,  # l2
            0,  # inv1
            0,  # inv2
            0,  # cd1
            0,  # cd2
            0,  # rapid1
            0,  # rapid2
            1,  # alien_dir
            0,  # alien_anim
            0,  # march_timer
            480,  # ufo_timer
            False,  # game_over
            "",  # over_reason
        )

    (
        p1,
        p2,
        wave,
        aliens,
        bunkers,
        p_bullets,
        e_bullets,
        drops,
        ufo,
        score,
        l1,
        l2,
        inv1,
        inv2,
        cd1,
        cd2,
        rapid1,
        rapid2,
        alien_dir,
        alien_anim,
        march_timer,
        ufo_timer,
        game_over,
        over_reason,
    ) = reset_game()

    frame_count = 0
    shake = 0
    wave_banner = 85

    def erode_bunker(cx: int, cy: int, radius: int):
        nonlocal bunkers
        r2 = radius * radius
        bunkers = [b for b in bunkers if (b.centerx - cx) ** 2 + (b.centery - cy) ** 2 > r2]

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
                            wave,
                            aliens,
                            bunkers,
                            p_bullets,
                            e_bullets,
                            drops,
                            ufo,
                            score,
                            l1,
                            l2,
                            inv1,
                            inv2,
                            cd1,
                            cd2,
                            rapid1,
                            rapid2,
                            alien_dir,
                            alien_anim,
                            march_timer,
                            ufo_timer,
                            game_over,
                            over_reason,
                        ) = reset_game()
                        frame_count = 0
                        shake = 0
                        wave_banner = 85

            if shake > 0:
                shake -= 1
            if inv1 > 0:
                inv1 -= 1
            if inv2 > 0:
                inv2 -= 1
            if cd1 > 0:
                cd1 -= 1
            if cd2 > 0:
                cd2 -= 1
            if rapid1 > 0:
                rapid1 -= 1
            if rapid2 > 0:
                rapid2 -= 1
            if wave_banner > 0:
                wave_banner -= 1

            if not game_over:
                keys = pygame.key.get_pressed()
                ship_spd = 7.5

                # Player 1 movement & laser fire
                if l1 > 0:
                    lt1 = keys[pygame.K_a] or (players == 1 and keys[pygame.K_LEFT])
                    rt1 = keys[pygame.K_d] or (players == 1 and keys[pygame.K_RIGHT])
                    fire1 = keys[pygame.K_SPACE] or keys[pygame.K_w] or (players == 1 and keys[pygame.K_UP])
                    if lt1:
                        p1.x = max(24, int(p1.x - ship_spd))
                    if rt1:
                        p1.x = min(WIDTH - 24 - p1.width, int(p1.x + ship_spd))
                    if fire1 and cd1 == 0:
                        if rapid1 > 0:
                            p_bullets.append({"rect": pygame.Rect(p1.centerx - 9, p1.top - 12, 4, 14), "col": GOLD})
                            p_bullets.append({"rect": pygame.Rect(p1.centerx + 5, p1.top - 12, 4, 14), "col": GOLD})
                            cd1 = 11
                        else:
                            p_bullets.append({"rect": pygame.Rect(p1.centerx - 2, p1.top - 14, 4, 16), "col": CYAN})
                            cd1 = 16
                        audio.play_sfx("laser", is_muted)

                # Player 2 movement & laser fire
                if players == 2 and l2 > 0 and p2 is not None:
                    if keys[pygame.K_LEFT]:
                        p2.x = max(24, int(p2.x - ship_spd))
                    if keys[pygame.K_RIGHT]:
                        p2.x = min(WIDTH - 24 - p2.width, int(p2.x + ship_spd))
                    if (keys[pygame.K_UP] or keys[pygame.K_RETURN] or keys[pygame.K_RSHIFT]) and cd2 == 0:
                        if rapid2 > 0:
                            p_bullets.append({"rect": pygame.Rect(p2.centerx - 9, p2.top - 12, 4, 14), "col": GOLD})
                            p_bullets.append({"rect": pygame.Rect(p2.centerx + 5, p2.top - 12, 4, 14), "col": GOLD})
                            cd2 = 11
                        else:
                            p_bullets.append({"rect": pygame.Rect(p2.centerx - 2, p2.top - 14, 4, 16), "col": MAGENTA})
                            cd2 = 16
                        audio.play_sfx("laser", is_muted)

                # Classic accelerating alien march
                if aliens:
                    alive_ratio = len(aliens) / 55.0
                    march_interval = max(3, int(3 + alive_ratio * max(12, 26 - wave * 2)))
                    march_timer += 1
                    if march_timer >= march_interval:
                        march_timer = 0
                        alien_anim = 1 - alien_anim
                        step_x = (10 + min(8, wave)) * alien_dir
                        hit_edge = any(
                            (a["rect"].right + step_x >= WIDTH - 26 and alien_dir > 0)
                            or (a["rect"].left + step_x <= 26 and alien_dir < 0)
                            for a in aliens
                        )
                        if hit_edge:
                            alien_dir *= -1
                            for a in aliens:
                                a["rect"].y += 22
                        else:
                            for a in aliens:
                                a["rect"].x += step_x
                        audio.play_sfx("tick", is_muted)

                        # Aliens crush bunkers they descend into
                        for a in aliens:
                            if a["rect"].bottom >= bunker_y:
                                bunkers = [b for b in bunkers if not a["rect"].colliderect(b)]
                            if a["rect"].bottom >= player_y - 2:
                                game_over = True
                                over_reason = "INVADERS BREACHED EARTH DEFENSE!"
                                audio.play_sfx("wrong", is_muted)
                                break

                # Alien shooting from bottom-most invaders per column
                if aliens and not game_over:
                    fire_chance = min(0.055, 0.015 + wave * 0.004 + (55 - len(aliens)) * 0.0003)
                    if len(e_bullets) < 5 + wave and random.random() < fire_chance:
                        cols_bottom = {}
                        for a in aliens:
                            col_i = a["col"]
                            if col_i not in cols_bottom or a["rect"].bottom > cols_bottom[col_i]["rect"].bottom:
                                cols_bottom[col_i] = a
                        shooter = random.choice(list(cols_bottom.values()))
                        e_bullets.append(
                            {
                                "rect": pygame.Rect(shooter["rect"].centerx - 2, shooter["rect"].bottom, 5, 14),
                                "vy": 5.2 + min(2.8, wave * 0.35),
                                "col": ORANGE if shooter["kind"] == "squid" else RED,
                            }
                        )

                # Mystery UFO logic
                if ufo is None:
                    ufo_timer -= 1
                    if ufo_timer <= 0:
                        d = random.choice((-1, 1))
                        ux = -68 if d == 1 else WIDTH + 10
                        ufo = {
                            "rect": pygame.Rect(ux, hud_h + 18, 60, 22),
                            "vx": 3.8 * d,
                            "pts": random.choice((150, 200, 300)),
                        }
                        ufo_timer = random.randint(580, 920)
                else:
                    ufo["rect"].x += int(ufo["vx"])
                    if frame_count % 22 == 0:
                        audio.play_sfx("ufo", is_muted)
                    if ufo["rect"].right < -80 or ufo["rect"].left > WIDTH + 80:
                        ufo = None

                # Update player lasers
                for pb in p_bullets[:]:
                    pb["rect"].y -= 13
                    if pb["rect"].bottom < hud_h:
                        p_bullets.remove(pb)
                        continue

                    # Hit bunker
                    hit_bunk = False
                    for bk in bunkers:
                        if pb["rect"].colliderect(bk):
                            erode_bunker(pb["rect"].centerx, pb["rect"].top, 10)
                            hit_bunk = True
                            break
                    if hit_bunk:
                        p_bullets.remove(pb)
                        particles.emit(pb["rect"].centerx, pb["rect"].top, GREEN, count=6, speed=2.8, life=14)
                        continue

                    # Hit UFO
                    if ufo is not None and pb["rect"].colliderect(ufo["rect"]):
                        score += ufo["pts"]
                        shake = 8
                        audio.play_sfx("explosion", is_muted)
                        particles.emit(ufo["rect"].centerx, ufo["rect"].centery, RED, count=26, speed=6.5, life=30)
                        popups.add(f"UFO +{ufo['pts']}!", ufo["rect"].centerx, ufo["rect"].centery, GOLD, 28)
                        drops.append(
                            {
                                "rect": pygame.Rect(ufo["rect"].centerx - 14, ufo["rect"].centery, 28, 20),
                                "kind": random.choice(("RAPID", "REPAIR")),
                            }
                        )
                        ufo = None
                        p_bullets.remove(pb)
                        continue

                    # Hit alien
                    hit_alien = None
                    for a in aliens:
                        if pb["rect"].colliderect(a["rect"]):
                            hit_alien = a
                            break
                    if hit_alien is not None:
                        aliens.remove(hit_alien)
                        p_bullets.remove(pb)
                        score += hit_alien["points"]
                        audio.play_sfx("hit", is_muted)
                        particles.emit(
                            hit_alien["rect"].centerx,
                            hit_alien["rect"].centery,
                            hit_alien["color"],
                            count=14,
                            speed=4.8,
                            life=22,
                        )
                        popups.add(
                            f"+{hit_alien['points']}",
                            hit_alien["rect"].centerx,
                            hit_alien["rect"].centery - 6,
                            hit_alien["color"],
                            18,
                            life=24,
                        )

                # Update enemy plasma bolts
                for eb in e_bullets[:]:
                    eb["rect"].y += int(eb["vy"])
                    if eb["rect"].bottom >= ground_y:
                        e_bullets.remove(eb)
                        particles.emit(eb["rect"].centerx, ground_y - 2, ORANGE, count=6, speed=3.0, life=14)
                        continue

                    # Hit bunker
                    hit_bunk = False
                    for bk in bunkers:
                        if eb["rect"].colliderect(bk):
                            erode_bunker(eb["rect"].centerx, eb["rect"].bottom, 13)
                            hit_bunk = True
                            break
                    if hit_bunk:
                        e_bullets.remove(eb)
                        particles.emit(eb["rect"].centerx, eb["rect"].bottom, GREEN, count=8, speed=3.2, life=16)
                        continue

                    # Hit Player 1
                    if l1 > 0 and inv1 == 0 and eb["rect"].colliderect(p1):
                        e_bullets.remove(eb)
                        l1 -= 1
                        inv1 = 90
                        shake = 10
                        audio.play_sfx("explosion", is_muted)
                        particles.emit(p1.centerx, p1.centery, CYAN, count=24, speed=6.0, life=28)
                        popups.add("SHIELD HIT!", p1.centerx, p1.top - 16, RED, 22)
                        continue

                    # Hit Player 2
                    if players == 2 and l2 > 0 and inv2 == 0 and p2 is not None and eb["rect"].colliderect(p2):
                        e_bullets.remove(eb)
                        l2 -= 1
                        inv2 = 90
                        shake = 10
                        audio.play_sfx("explosion", is_muted)
                        particles.emit(p2.centerx, p2.centery, MAGENTA, count=24, speed=6.0, life=28)
                        popups.add("SHIELD HIT!", p2.centerx, p2.top - 16, RED, 22)
                        continue

                # Update UFO power-up drops
                for dr in drops[:]:
                    dr["rect"].y += 3
                    if dr["rect"].bottom >= ground_y:
                        drops.remove(dr)
                        continue
                    if l1 > 0 and dr["rect"].colliderect(p1):
                        drops.remove(dr)
                        audio.play_sfx("power", is_muted)
                        if dr["kind"] == "RAPID":
                            rapid1 = 420
                            popups.add("TWIN RAPID LASER!", p1.centerx, p1.top - 22, GOLD, 24)
                        else:
                            bunkers = _build_bunkers(WIDTH, bunker_y)
                            popups.add("BUNKERS REPAIRED!", WIDTH // 2, bunker_y - 16, GREEN, 24)
                    elif players == 2 and l2 > 0 and p2 is not None and dr["rect"].colliderect(p2):
                        drops.remove(dr)
                        audio.play_sfx("power", is_muted)
                        if dr["kind"] == "RAPID":
                            rapid2 = 420
                            popups.add("TWIN RAPID LASER!", p2.centerx, p2.top - 22, GOLD, 24)
                        else:
                            bunkers = _build_bunkers(WIDTH, bunker_y)
                            popups.add("BUNKERS REPAIRED!", WIDTH // 2, bunker_y - 16, GREEN, 24)

                # Check defeat
                if l1 <= 0 and (players == 1 or l2 <= 0):
                    game_over = True
                    over_reason = "ALL DEFENSE CANNONS DESTROYED"
                    audio.play_sfx("wrong", is_muted)

                # Next wave when all invaders cleared
                if not aliens and not game_over:
                    wave += 1
                    bonus = 250 * wave
                    score += bonus
                    aliens = _build_wave(WIDTH, hud_h, wave)
                    bunkers = _build_bunkers(WIDTH, bunker_y)
                    e_bullets.clear()
                    alien_dir = 1
                    wave_banner = 95
                    audio.play_sfx("levelup", is_muted)
                    popups.add(f"WAVE {wave}! +{bonus}", WIDTH // 2, HEIGHT // 2 - 40, GOLD, 36, life=70)

            # ================= DRAWING =================
            screen.fill(BG_VOID)
            starfield.update_and_draw(screen, frame_count, speed_mult=0.75)

            sx = random.randint(-shake, shake) if shake > 0 else 0
            sy = random.randint(-shake, shake) if shake > 0 else 0

            # Ground horizon defense rail
            pygame.draw.line(screen, LIME, (20, ground_y), (WIDTH - 20, ground_y), 2)
            pygame.draw.line(screen, scale_color(LIME, 0.35), (20, ground_y + 3), (WIDTH - 20, ground_y + 3), 2)

            # Destructible pixel bunkers
            for bk in bunkers:
                pygame.draw.rect(screen, GREEN, bk.move(sx, sy))

            # Aliens
            for a in aliens:
                spr = ALIEN_SPRITES[a["kind"]][alien_anim]
                _draw_pixel_sprite(screen, spr, a["rect"].x + sx, a["rect"].y + sy, 3, a["color"])

            # Mystery UFO
            if ufo is not None:
                _draw_ufo(screen, ufo["rect"].move(sx, sy), frame_count)

            # UFO drops
            for dr in drops:
                r = dr["rect"].move(sx, sy)
                col = GOLD if dr["kind"] == "RAPID" else GREEN
                lbl = "R" if dr["kind"] == "RAPID" else "S"
                pygame.draw.rect(screen, col, r, border_radius=5)
                pygame.draw.rect(screen, WHITE, r, 1, border_radius=5)
                draw_retro_text(screen, lbl, tiny_font, BG_VOID, center=r.center, shadow_offset=0)

            # Lasers & bolts
            for pb in p_bullets:
                r = pb["rect"].move(sx, sy)
                pygame.draw.rect(screen, scale_color(pb["col"], 0.4), r.inflate(4, 4), border_radius=2)
                pygame.draw.rect(screen, WHITE, r, border_radius=1)

            for eb in e_bullets:
                r = eb["rect"].move(sx, sy)
                # Classic jagged lightning bolt look
                zig = -3 if (frame_count // 4) % 2 == 0 else 3
                pts = [
                    (r.centerx, r.top),
                    (r.centerx + zig, r.top + 5),
                    (r.centerx - zig, r.top + 10),
                    (r.centerx, r.bottom),
                ]
                pygame.draw.lines(screen, eb["col"], False, pts, 3)
                pygame.draw.lines(screen, WHITE, False, pts, 1)

            # Player cannons
            if not game_over:
                if l1 > 0:
                    _draw_cannon(screen, p1.move(sx, sy), CYAN, inv1, rapid1 > 0)
                    if frame_count <= 240:
                        lbl = "[A/D] + [SPACE]" if players == 1 else "[A/D] + [SPACE]"
                        draw_retro_text(screen, lbl, tiny_font, SLATE, center=(p1.centerx, p1.top - 16))
                if players == 2 and l2 > 0 and p2 is not None:
                    _draw_cannon(screen, p2.move(sx, sy), MAGENTA, inv2, rapid2 > 0)
                    if frame_count <= 240:
                        draw_retro_text(screen, "[ARROWS] + [ENTER]", tiny_font, SLATE, center=(p2.centerx, p2.top - 16))

            if wave_banner > 0 and not game_over:
                draw_retro_text(
                    screen,
                    f"WAVE {wave}  —  DEFEND THE SECTOR!",
                    get_font(38, bold=True),
                    LIME,
                    center=(WIDTH // 2, HEIGHT // 2 + 80),
                    glow=True,
                )

            particles.update_and_draw(screen)
            popups.update_and_draw(screen)

            # Top HUD
            draw_hud_bar(screen, hud_h, LIME)
            draw_retro_text(screen, p1_name.upper(), small_font, CYAN, midleft=(24, 21))
            for i in range(l1):
                draw_heart(screen, 38 + i * 26, 44, size=10, color=CYAN)

            draw_retro_text(screen, f"SCORE: {score:,}", score_font, GOLD, center=(WIDTH // 2, 24), glow=True)
            draw_retro_text(
                screen,
                f"WAVE {wave}   |   INVADERS LEFT: {len(aliens)}",
                tiny_font,
                SLATE,
                center=(WIDTH // 2, 48),
            )

            if players == 2:
                draw_retro_text(screen, p2_name.upper(), small_font, MAGENTA, midright=(WIDTH - 24, 21))
                for i in range(l2):
                    draw_heart(screen, WIDTH - 38 - i * 26, 44, size=10, color=MAGENTA)
            else:
                draw_retro_text(screen, "UFO BONUS: 150-300", tiny_font, RED, midright=(WIDTH - 24, 32))

            ctrl_hint = (
                "[A/D or ARROWS] MOVE  |  [SPACE / W / UP] FIRE  |  [ESC] SAVE & MENU"
                if players == 1
                else "P1 [A/D + SPACE]  |  P2 [ARROWS + UP/ENTER]  |  [ESC] SAVE & MENU"
            )
            draw_footer_hint(screen, ctrl_hint)

            if game_over:
                draw_game_over_modal(
                    screen,
                    "EARTH INVADED",
                    [
                        (over_reason, RED),
                        (f"FINAL SCORE:  {score:,}   |   WAVE {wave}", GOLD),
                    ],
                    accent_color=LIME,
                )

            apply_crt_overlay(screen)
            pygame.display.flip()
            clock.tick(60)
    finally:
        music.stop()


if __name__ == "__main__":
    pygame.init()
    scr = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("Space Invaders — Blitz and Chips")
    start_space_invaders(scr, False, 1, "DEFENDER 1", "DEFENDER 2")
    pygame.quit()

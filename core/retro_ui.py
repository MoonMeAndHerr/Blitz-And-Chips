"""Shared retro CRT arcade UI components, effects, and drawing primitives.

Provides a unified 1980s/90s neon arcade cabinet aesthetic across the main
launcher and all 12 games while keeping rendering fast at a locked 60 FPS.
"""

import math
import random
import pygame

# --- Retro Neon Arcade Palette ---
BG_VOID = (8, 9, 18)
BG_DEEP = (12, 15, 28)
BG_PANEL = (18, 22, 42)
BG_PANEL_DARK = (10, 12, 24)

CYAN = (0, 245, 255)
CYAN_DIM = (0, 130, 165)
MAGENTA = (255, 55, 175)
MAGENTA_DIM = (150, 30, 105)
GOLD = (255, 208, 48)
GOLD_DIM = (165, 125, 25)
GREEN = (55, 255, 135)
GREEN_DIM = (25, 125, 70)
RED = (255, 68, 88)
RED_DIM = (145, 32, 46)
PURPLE = (170, 95, 255)
PURPLE_DIM = (88, 48, 150)
ORANGE = (255, 150, 45)
WHITE = (240, 246, 255)
SLATE = (135, 148, 178)
DARK_SLATE = (58, 66, 94)

_FONT_CACHE = {}
_CRT_CACHE = {}
_CRT_ENABLED = True
_RESOLVED_MONO_FONT = None


def set_crt_enabled(enabled: bool):
    global _CRT_ENABLED
    _CRT_ENABLED = bool(enabled)


def is_crt_enabled() -> bool:
    return _CRT_ENABLED


def _resolve_mono_font():
    global _RESOLVED_MONO_FONT
    if _RESOLVED_MONO_FONT is not None:
        return _RESOLVED_MONO_FONT
    preferred = [
        "consolas",
        "lucidaconsole",
        "couriernew",
        "dejavusansmono",
        "liberationmono",
        "cascadiamono",
        "monospace",
    ]
    try:
        available = set(pygame.font.get_fonts())
        for name in preferred:
            if name in available:
                _RESOLVED_MONO_FONT = name
                return _RESOLVED_MONO_FONT
    except Exception:
        pass
    _RESOLVED_MONO_FONT = ""
    return _RESOLVED_MONO_FONT


def get_font(size: int, bold: bool = True) -> pygame.font.Font:
    """Return a cached crisp retro monospace font."""
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]

    mono = _resolve_mono_font()
    font = None
    if mono:
        try:
            # SysFont renders slightly larger than Font(None, size), scale cleanly
            scaled = max(10, int(size * 0.78))
            font = pygame.font.SysFont(mono, scaled, bold=bold)
        except Exception:
            font = None
    if font is None:
        font = pygame.font.Font(None, size)

    _FONT_CACHE[key] = font
    return font


def clamp_color(r, g, b):
    return (max(0, min(255, int(r))), max(0, min(255, int(g))), max(0, min(255, int(b))))


def scale_color(color, factor: float):
    return clamp_color(color[0] * factor, color[1] * factor, color[2] * factor)


def blend_color(c1, c2, t: float):
    t = max(0.0, min(1.0, t))
    return clamp_color(
        c1[0] + (c2[0] - c1[0]) * t,
        c1[1] + (c2[1] - c1[1]) * t,
        c1[2] + (c2[2] - c1[2]) * t,
    )


def apply_crt_overlay(surface: pygame.Surface):
    """Blit a cached subtle CRT scanline & bezel vignette overlay."""
    if not _CRT_ENABLED:
        return
    size = surface.get_size()
    overlay = _CRT_CACHE.get(size)
    if overlay is None:
        w, h = size
        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        # Subtle horizontal scanlines every 3px
        for y in range(0, h, 3):
            pygame.draw.line(overlay, (0, 0, 0, 26), (0, y), (w, y))
        # Subtle CRT bezel edge frame
        for i in range(6):
            alpha = max(0, 42 - i * 7)
            pygame.draw.rect(overlay, (0, 0, 0, alpha), (i, i, w - 2 * i, h - 2 * i), 1)
        _CRT_CACHE[size] = overlay
    surface.blit(overlay, (0, 0))


def draw_retro_text(
    surface: pygame.Surface,
    text: str,
    font: pygame.font.Font,
    color,
    center=None,
    topleft=None,
    topright=None,
    midleft=None,
    midright=None,
    shadow_offset: int = 2,
    shadow_color=(4, 4, 10),
    glow: bool = False,
):
    """Render text with crisp pixel shadow and optional retro neon glow."""
    main_surf = font.render(text, True, color)
    if center is not None:
        rect = main_surf.get_rect(center=center)
    elif topleft is not None:
        rect = main_surf.get_rect(topleft=topleft)
    elif topright is not None:
        rect = main_surf.get_rect(topright=topright)
    elif midleft is not None:
        rect = main_surf.get_rect(midleft=midleft)
    elif midright is not None:
        rect = main_surf.get_rect(midright=midright)
    else:
        rect = main_surf.get_rect()

    if glow:
        glow_col = scale_color(color, 0.42)
        glow_surf = font.render(text, True, glow_col)
        for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            surface.blit(glow_surf, (rect.x + ox, rect.y + oy))

    if shadow_offset > 0:
        sh_surf = font.render(text, True, shadow_color)
        surface.blit(sh_surf, (rect.x + shadow_offset, rect.y + shadow_offset))

    surface.blit(main_surf, rect)
    return rect


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    bg_color=BG_PANEL,
    border_color=CYAN,
    title: str = None,
    title_color=None,
    corner_accents: bool = True,
):
    """Draw a sleek retro arcade cabinet panel with pixel-bevel border & corner ticks."""
    # Drop shadow
    shadow = rect.move(4, 5)
    pygame.draw.rect(surface, (4, 4, 10), shadow, border_radius=8)

    # Body fill
    pygame.draw.rect(surface, bg_color, rect, border_radius=8)

    # Subtle inner border
    inner = rect.inflate(-6, -6)
    if inner.width > 4 and inner.height > 4:
        pygame.draw.rect(surface, scale_color(border_color, 0.35), inner, 1, border_radius=6)

    # Main glowing border
    pygame.draw.rect(surface, border_color, rect, 2, border_radius=8)

    # Bright retro corner brackets
    if corner_accents:
        c = blend_color(border_color, WHITE, 0.45)
        L = 12
        x1, y1, x2, y2 = rect.left, rect.top, rect.right - 1, rect.bottom - 1
        pygame.draw.line(surface, c, (x1 + 2, y1 + 2), (x1 + L, y1 + 2), 2)
        pygame.draw.line(surface, c, (x1 + 2, y1 + 2), (x1 + 2, y1 + L), 2)
        pygame.draw.line(surface, c, (x2 - L, y1 + 2), (x2 - 2, y1 + 2), 2)
        pygame.draw.line(surface, c, (x2 - 2, y1 + 2), (x2 - 2, y1 + L), 2)
        pygame.draw.line(surface, c, (x1 + 2, y2 - 2), (x1 + L, y2 - 2), 2)
        pygame.draw.line(surface, c, (x1 + 2, y2 - L), (x1 + 2, y2 - 2), 2)
        pygame.draw.line(surface, c, (x2 - L, y2 - 2), (x2 - 2, y2 - 2), 2)
        pygame.draw.line(surface, c, (x2 - 2, y2 - L), (x2 - 2, y2 - 2), 2)

    if title:
        t_font = get_font(22, bold=True)
        t_col = title_color if title_color else border_color
        t_surf = t_font.render(f" {title} ", True, t_col)
        t_rect = t_surf.get_rect(midleft=(rect.left + 18, rect.top))
        pygame.draw.rect(surface, BG_VOID, t_rect.inflate(6, 4))
        surface.blit(t_surf, t_rect)


def draw_beveled_block(surface: pygame.Surface, rect: pygame.Rect, color, border_color=(8, 8, 16)):
    """Draw a classic 80s/90s shaded 3D pixel block (Tetris, Snakey, meters)."""
    pygame.draw.rect(surface, color, rect)
    hi = blend_color(color, WHITE, 0.42)
    lo = scale_color(color, 0.55)
    # Top and left highlights
    pygame.draw.line(surface, hi, (rect.left + 1, rect.top + 1), (rect.right - 2, rect.top + 1), 2)
    pygame.draw.line(surface, hi, (rect.left + 1, rect.top + 1), (rect.left + 1, rect.bottom - 2), 2)
    # Bottom and right shading
    pygame.draw.line(surface, lo, (rect.left + 1, rect.bottom - 2), (rect.right - 2, rect.bottom - 2), 2)
    pygame.draw.line(surface, lo, (rect.right - 2, rect.top + 1), (rect.right - 2, rect.bottom - 2), 2)
    # Crisp outer pixel border
    pygame.draw.rect(surface, border_color, rect, 1)


def draw_heart(surface: pygame.Surface, cx: int, cy: int, size: int = 12, color=RED):
    """Draw a crisp retro pixel heart icon for lives indicators."""
    p = max(2, size // 5)
    pattern = [
        ".XX.XX.",
        "XXXXXXX",
        "XXXXXXX",
        ".XXXXX.",
        "..XXX..",
        "...X...",
    ]
    ox = cx - (len(pattern[0]) * p) // 2
    oy = cy - (len(pattern) * p) // 2
    hi = blend_color(color, WHITE, 0.45)
    for r, row in enumerate(pattern):
        for c, ch in enumerate(row):
            if ch == "X":
                col = hi if (r == 1 and c in (1, 2)) else color
                pygame.draw.rect(surface, col, (ox + c * p, oy + r * p, p, p))


def draw_warning_triangle(surface: pygame.Surface, cx: int, cy: int, size: int = 14, color=GOLD):
    """Draw a crisp retro warning triangle icon (avoids missing Unicode glyphs)."""
    pts = [(cx, cy - size), (cx - size, cy + size - 3), (cx + size, cy + size - 3)]
    pygame.draw.polygon(surface, scale_color(color, 0.3), pts)
    pygame.draw.polygon(surface, color, pts, 2)
    pygame.draw.line(surface, color, (cx, cy - size // 2 + 2), (cx, cy + size // 4), 2)
    pygame.draw.circle(surface, color, (cx, cy + size // 2 + 1), 2)


def draw_hud_bar(surface: pygame.Surface, height: int = 58, accent_color=CYAN):
    """Draw a standard top arcade cabinet HUD strip."""
    w = surface.get_width()
    pygame.draw.rect(surface, (8, 10, 22), (0, 0, w, height))
    pygame.draw.line(surface, scale_color(accent_color, 0.35), (0, height - 3), (w, height - 3), 1)
    pygame.draw.line(surface, accent_color, (0, height - 1), (w, height - 1), 2)


def draw_footer_hint(surface: pygame.Surface, text: str, color=SLATE):
    """Draw a crisp centered retro footer control hint."""
    w, h = surface.get_size()
    font = get_font(20, bold=False)
    draw_retro_text(surface, text, font, color, center=(w // 2, h - 20), shadow_offset=1)


def draw_game_over_modal(
    surface: pygame.Surface,
    title: str,
    subtitle_lines,
    accent_color=RED,
    hint: str = "PRESS [R] TO PLAY AGAIN   |   [ESC] FOR MENU",
):
    """Draw a unified retro arcade Game Over / Victory modal box."""
    w, h = surface.get_size()
    dim = pygame.Surface((w, h), pygame.SRCALPHA)
    dim.fill((4, 5, 12, 200))
    surface.blit(dim, (0, 0))

    box_w = min(780, w - 120)
    box_h = 250 + len(subtitle_lines) * 42
    box_rect = pygame.Rect(w // 2 - box_w // 2, h // 2 - box_h // 2, box_w, box_h)
    draw_panel(surface, box_rect, bg_color=(12, 14, 28), border_color=accent_color)

    title_font = get_font(64, bold=True)
    sub_font = get_font(32, bold=True)
    hint_font = get_font(22, bold=False)

    draw_retro_text(
        surface,
        title,
        title_font,
        accent_color,
        center=(w // 2, box_rect.top + 68),
        shadow_offset=3,
        glow=True,
    )

    pygame.draw.line(
        surface,
        scale_color(accent_color, 0.5),
        (box_rect.left + 40, box_rect.top + 112),
        (box_rect.right - 40, box_rect.top + 112),
        2,
    )

    y = box_rect.top + 148
    for line in subtitle_lines:
        if isinstance(line, tuple):
            txt, col = line
        else:
            txt, col = line, WHITE
        draw_retro_text(surface, txt, sub_font, col, center=(w // 2, y))
        y += 42

    # Blinking arcade prompt
    blink = (pygame.time.get_ticks() // 450) % 2 == 0
    hint_col = WHITE if blink else SLATE
    draw_retro_text(surface, hint, hint_font, hint_col, center=(w // 2, box_rect.bottom - 38))


def draw_mini_game_icon(surface: pygame.Surface, icon_key: str, cx: int, cy: int, color):
    """Draw a tiny retro pixel/vector icon representing each game on menu buttons."""
    if icon_key == "pong":
        pygame.draw.rect(surface, color, (cx - 12, cy - 8, 4, 16))
        pygame.draw.rect(surface, WHITE, (cx + 8, cy - 8, 4, 16))
        pygame.draw.rect(surface, GOLD, (cx - 2, cy - 2, 4, 4))
    elif icon_key == "starship":
        pygame.draw.polygon(surface, color, [(cx, cy - 11), (cx - 10, cy + 9), (cx, cy + 4), (cx + 10, cy + 9)])
        pygame.draw.rect(surface, GOLD, (cx - 2, cy + 7, 4, 4))
    elif icon_key == "russian_roulette":
        pygame.draw.circle(surface, SLATE, (cx, cy), 11)
        pygame.draw.circle(surface, color, (cx, cy), 11, 2)
        for i in range(6):
            a = math.radians(i * 60)
            px = cx + int(math.cos(a) * 6)
            py = cy + int(math.sin(a) * 6)
            pygame.draw.circle(surface, RED if i == 0 else BG_VOID, (px, py), 2)
    elif icon_key == "pacman":
        pygame.draw.circle(surface, GOLD, (cx, cy), 10)
        pygame.draw.polygon(surface, BG_PANEL, [(cx, cy), (cx + 12, cy - 7), (cx + 12, cy + 7)])
    elif icon_key == "tetris":
        b = 6
        for dx, dy in [(-1, 0), (0, 0), (1, 0), (0, -1)]:
            r = pygame.Rect(cx + dx * b - 3, cy + dy * b - 1, b, b)
            pygame.draw.rect(surface, PURPLE, r)
            pygame.draw.rect(surface, WHITE, r, 1)
    elif icon_key == "snakey":
        for i, (dx, dy) in enumerate([(-9, 3), (-3, 3), (3, 3), (3, -3)]):
            c = WHITE if i == 3 else GREEN
            pygame.draw.rect(surface, c, (cx + dx - 3, cy + dy - 3, 6, 6))
        pygame.draw.circle(surface, RED, (cx + 10, cy - 5), 3)
    elif icon_key == "breakout":
        # Mini neon brick rows + paddle + ball
        for i, col in enumerate((RED, ORANGE, GOLD)):
            pygame.draw.rect(surface, col, (cx - 11 + i * 8, cy - 10, 6, 4))
            pygame.draw.rect(surface, CYAN if i % 2 == 0 else MAGENTA, (cx - 11 + i * 8, cy - 4, 6, 4))
        pygame.draw.circle(surface, WHITE, (cx + 2, cy + 3), 2)
        pygame.draw.rect(surface, color, (cx - 9, cy + 8, 18, 3))
    elif icon_key == "space_invaders":
        # Classic pixel alien silhouette
        pat = [
            "..X...X..",
            "...X.X...",
            "..XXXXX..",
            ".XX.X.XX.",
            "XXXXXXXXX",
            "X.XXXXX.X",
            "X.X...X.X",
        ]
        ox, oy = cx - 9, cy - 7
        for r, row in enumerate(pat):
            for c, ch in enumerate(row):
                if ch == "X":
                    pygame.draw.rect(surface, color, (ox + c * 2, oy + r * 2, 2, 2))
    elif icon_key == "asteroids":
        # Jagged vector rock + tiny delta ship
        pts = [(cx - 10, cy - 6), (cx - 2, cy - 11), (cx + 8, cy - 7), (cx + 11, cy + 2), (cx + 4, cy + 10), (cx - 7, cy + 8)]
        pygame.draw.polygon(surface, color, pts, 2)
        pygame.draw.polygon(surface, WHITE, [(cx + 2, cy - 4), (cx - 4, cy + 4), (cx + 5, cy + 3)], 1)
    elif icon_key == "frogger":
        # Pixel neon frog top-down
        pygame.draw.rect(surface, color, (cx - 6, cy - 5, 12, 10), border_radius=2)
        pygame.draw.rect(surface, scale_color(color, 0.75), (cx - 10, cy - 7, 4, 5))
        pygame.draw.rect(surface, scale_color(color, 0.75), (cx + 6, cy - 7, 4, 5))
        pygame.draw.rect(surface, scale_color(color, 0.75), (cx - 10, cy + 2, 4, 6))
        pygame.draw.rect(surface, scale_color(color, 0.75), (cx + 6, cy + 2, 4, 6))
        pygame.draw.rect(surface, GOLD, (cx - 4, cy - 6, 2, 2))
        pygame.draw.rect(surface, GOLD, (cx + 2, cy - 6, 2, 2))
    elif icon_key == "light_cycles":
        # Two crisp neon 90-degree light ribbons
        pygame.draw.lines(surface, CYAN, False, [(cx - 11, cy + 7), (cx - 2, cy + 7), (cx - 2, cy - 6), (cx + 6, cy - 6)], 2)
        pygame.draw.lines(surface, MAGENTA, False, [(cx + 11, cy - 7), (cx + 11, cy + 2), (cx + 3, cy + 2), (cx + 3, cy + 9)], 2)
        pygame.draw.rect(surface, WHITE, (cx + 5, cy - 7, 3, 3))
        pygame.draw.rect(surface, WHITE, (cx + 2, cy + 8, 3, 3))
    elif icon_key == "bomber_blast":
        # Round pixel bomb + burning spark fuse
        pygame.draw.circle(surface, (42, 46, 68), (cx - 1, cy + 2), 8)
        pygame.draw.circle(surface, WHITE, (cx - 1, cy + 2), 8, 2)
        pygame.draw.rect(surface, SLATE, (cx - 3, cy - 8, 4, 3))
        pygame.draw.line(surface, GOLD, (cx + 1, cy - 8), (cx + 7, cy - 11), 2)
        pygame.draw.circle(surface, ORANGE, (cx + 8, cy - 11), 3)
        pygame.draw.circle(surface, WHITE, (cx + 8, cy - 11), 1)


class RetroButton:
    """Interactive retro arcade button with hover glow, icon, badge, and keyboard focus."""

    def __init__(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        text: str,
        accent_color=CYAN,
        bg_color=BG_PANEL,
        font=None,
        badge: str = None,
        icon_key: str = None,
        description: str = "",
        action_id: str = "",
    ):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.accent_color = accent_color
        self.bg_color = bg_color
        self.font = font if font else get_font(26, bold=True)
        self.badge = badge
        self.icon_key = icon_key
        self.description = description
        self.action_id = action_id or text
        self.is_hovered = False
        self.is_selected = False

    def check_hover(self, pos) -> bool:
        was = self.is_hovered
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered and not was

    def draw(self, surface: pygame.Surface, tick: int = 0):
        active = self.is_hovered or self.is_selected
        draw_rect = self.rect.move(0, -1) if active else self.rect

        # Pixel shadow
        pygame.draw.rect(surface, (4, 4, 10), self.rect.move(3, 4), border_radius=6)

        # Fill
        if active:
            fill = blend_color(self.bg_color, self.accent_color, 0.28)
            border = blend_color(self.accent_color, WHITE, 0.35)
        else:
            fill = self.bg_color
            border = scale_color(self.accent_color, 0.72)

        pygame.draw.rect(surface, fill, draw_rect, border_radius=6)

        # Top bevel highlight strip
        hi = blend_color(fill, WHITE, 0.25 if active else 0.12)
        pygame.draw.line(
            surface,
            hi,
            (draw_rect.left + 6, draw_rect.top + 2),
            (draw_rect.right - 6, draw_rect.top + 2),
            2,
        )

        # Outer border
        pygame.draw.rect(surface, border, draw_rect, 2, border_radius=6)

        # Left accent bar
        bar_col = WHITE if active else self.accent_color
        pygame.draw.rect(surface, bar_col, (draw_rect.left + 3, draw_rect.top + 6, 4, draw_rect.height - 12), border_radius=2)

        # Icon + text alignment
        if self.icon_key or self.badge:
            left_x = draw_rect.left + 18
            if active and (tick // 18) % 2 == 0:
                arrow_font = get_font(22, bold=True)
                draw_retro_text(surface, ">", arrow_font, GOLD, midleft=(left_x - 4, draw_rect.centery), shadow_offset=1)
            if self.icon_key:
                draw_mini_game_icon(surface, self.icon_key, left_x + 22, draw_rect.centery, self.accent_color)
                text_x = left_x + 46
            else:
                text_x = left_x + 14

            txt_col = WHITE if active else blend_color(WHITE, self.accent_color, 0.18)
            draw_retro_text(surface, self.text, self.font, txt_col, midleft=(text_x, draw_rect.centery), shadow_offset=2)

            if self.badge:
                badge_font = get_font(17, bold=True)
                b_surf = badge_font.render(self.badge, True, WHITE if active else self.accent_color)
                b_rect = b_surf.get_rect(midright=(draw_rect.right - 14, draw_rect.centery))
                pill = b_rect.inflate(14, 8)
                pygame.draw.rect(surface, scale_color(self.accent_color, 0.28 if active else 0.16), pill, border_radius=4)
                pygame.draw.rect(surface, scale_color(self.accent_color, 0.8), pill, 1, border_radius=4)
                surface.blit(b_surf, b_rect)
        else:
            txt_col = WHITE if active else blend_color(WHITE, self.accent_color, 0.15)
            label = f"> {self.text} <" if active else self.text
            draw_retro_text(surface, label, self.font, txt_col, center=draw_rect.center, shadow_offset=2)


class RetroStarfield:
    """Multi-layered parallax pixel starfield for arcade backgrounds."""

    def __init__(self, width: int, height: int, count: int = 95, direction: str = "down"):
        self.width = width
        self.height = height
        self.direction = direction
        self.stars = []
        colors = [
            (130, 180, 255),
            (200, 235, 255),
            (0, 220, 240),
            (255, 190, 120),
            (190, 130, 255),
        ]
        for _ in range(count):
            layer = random.choice([1, 1, 2, 2, 3])
            self.stars.append(
                [
                    random.uniform(0, width),
                    random.uniform(0, height),
                    layer * 0.55 + random.uniform(0.1, 0.35),
                    layer,  # size 1..3
                    random.choice(colors),
                    random.uniform(0, math.tau),
                ]
            )

    def update_and_draw(self, surface: pygame.Surface, tick: int, speed_mult: float = 1.0):
        for s in self.stars:
            if self.direction == "down":
                s[1] += s[2] * speed_mult
                if s[1] > self.height:
                    s[1] = -4
                    s[0] = random.uniform(0, self.width)
            elif self.direction == "left":
                s[0] -= s[2] * speed_mult
                if s[0] < -4:
                    s[0] = self.width + 4
                    s[1] = random.uniform(0, self.height)

            twinkle = 0.65 + 0.35 * math.sin(tick * 0.08 + s[5])
            col = scale_color(s[4], twinkle)
            sz = s[3]
            pygame.draw.rect(surface, col, (int(s[0]), int(s[1]), sz, sz))


def draw_synthwave_grid(surface: pygame.Surface, horizon_y: int, scroll: float, color=(45, 28, 95)):
    """Draw a subtle animated 1980s synthwave perspective grid below horizon_y."""
    w, h = surface.get_size()
    # Horizon glow line
    pygame.draw.line(surface, blend_color(color, MAGENTA, 0.4), (0, horizon_y), (w, horizon_y), 2)

    # Horizontal perspective lines moving toward the viewer
    num_h = 10
    span = max(1, h - horizon_y)
    for i in range(num_h):
        t = ((i + (scroll % 1.0)) / num_h)
        y = horizon_y + int((t * t) * span)
        fade = 0.25 + 0.75 * t
        pygame.draw.line(surface, scale_color(color, fade), (0, y), (w, y), 1)

    # Converging vertical perspective rails
    cx = w // 2
    for idx in range(-9, 10):
        top_x = cx + idx * 42
        bot_x = cx + idx * 175
        pygame.draw.line(surface, scale_color(color, 0.7), (top_x, horizon_y), (bot_x, h), 1)


class ParticleSystem:
    """Lightweight square-pixel particle bursts for retro game juice."""

    def __init__(self):
        self.particles = []

    def emit(self, x: float, y: float, color, count: int = 14, speed: float = 4.5, life: int = 24, size: int = 4):
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(speed * 0.3, speed)
            self.particles.append(
                {
                    "x": float(x),
                    "y": float(y),
                    "vx": math.cos(ang) * spd,
                    "vy": math.sin(ang) * spd,
                    "color": color,
                    "life": random.randint(max(6, life // 2), life),
                    "max_life": life,
                    "size": random.randint(max(2, size - 1), size + 1),
                }
            )

    def update_and_draw(self, surface: pygame.Surface):
        alive = []
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vx"] *= 0.94
            p["vy"] *= 0.94
            p["life"] -= 1
            if p["life"] > 0:
                ratio = p["life"] / p["max_life"]
                col = scale_color(p["color"], max(0.2, ratio))
                sz = max(2, int(p["size"] * ratio))
                pygame.draw.rect(surface, col, (int(p["x"]), int(p["y"]), sz, sz))
                alive.append(p)
        self.particles = alive


class FloatingTextManager:
    """Retro floating score/status popups (+100, TETRIS!, PROVEN!, etc.)."""

    def __init__(self):
        self.items = []

    def add(self, text: str, x: float, y: float, color=GOLD, size: int = 26, life: int = 42):
        self.items.append(
            {
                "text": text,
                "x": float(x),
                "y": float(y),
                "color": color,
                "size": size,
                "life": life,
                "max_life": life,
            }
        )

    def update_and_draw(self, surface: pygame.Surface):
        alive = []
        for it in self.items:
            it["y"] -= 1.0
            it["life"] -= 1
            if it["life"] > 0:
                ratio = it["life"] / it["max_life"]
                col = scale_color(it["color"], min(1.0, ratio * 1.4))
                font = get_font(it["size"], bold=True)
                draw_retro_text(surface, it["text"], font, col, center=(int(it["x"]), int(it["y"])), shadow_offset=2)
                alive.append(it)
        self.items = alive

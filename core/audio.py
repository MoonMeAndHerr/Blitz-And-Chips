"""Unified audio manager & procedural 8-bit chiptune SFX synthesizer.

Provides safe loading of music/SFX assets plus lightweight synthesized retro
square/triangle/noise effects (zero external dependencies) so every game
sounds alive like a classic arcade cabinet.
"""

from array import array
import math
import os
import random
import pygame
from core.paths import shared_asset

_SFX_CACHE = {}
_CLICK_SOUND = None
_MAIN_MUSIC_LOADED = False


def init_main_audio():
    """Load and loop the main arcade background music and menu click sound."""
    global _CLICK_SOUND, _MAIN_MUSIC_LOADED
    if not pygame.mixer.get_init():
        try:
            pygame.mixer.init()
        except Exception:
            return

    bg_path = shared_asset("bg_music.mp3")
    if os.path.exists(bg_path):
        try:
            pygame.mixer.music.load(bg_path)
            pygame.mixer.music.set_volume(0.45)
            pygame.mixer.music.play(-1)
            _MAIN_MUSIC_LOADED = True
        except Exception:
            _MAIN_MUSIC_LOADED = False

    click_path = shared_asset("click.wav")
    if os.path.exists(click_path):
        try:
            _CLICK_SOUND = pygame.mixer.Sound(click_path)
            _CLICK_SOUND.set_volume(0.65)
        except Exception:
            _CLICK_SOUND = None


def set_main_music_muted(is_muted: bool):
    """Pause or unpause the main background music cleanly."""
    if not pygame.mixer.get_init() or not _MAIN_MUSIC_LOADED:
        return
    try:
        if is_muted:
            pygame.mixer.music.pause()
        else:
            pygame.mixer.music.unpause()
    except Exception:
        pass


def set_main_music_volume(volume: float):
    """Adjust main background music volume (e.g., ducking inside mini-games)."""
    if not pygame.mixer.get_init() or not _MAIN_MUSIC_LOADED:
        return
    try:
        pygame.mixer.music.set_volume(max(0.0, min(1.0, volume)))
    except Exception:
        pass


def load_sound(filepath: str, volume: float = 0.6):
    """Safely load a pygame Sound from disk, returning None if unavailable."""
    if not pygame.mixer.get_init() or not os.path.exists(filepath):
        return None
    try:
        snd = pygame.mixer.Sound(filepath)
        snd.set_volume(volume)
        return snd
    except Exception:
        return None


def play_click(is_muted: bool = False):
    """Play the menu click sound (or synthesized retro blip fallback)."""
    if is_muted:
        return
    if _CLICK_SOUND is not None:
        try:
            _CLICK_SOUND.play()
            return
        except Exception:
            pass
    play_sfx("select", is_muted)


def _synth_tone(
    freq_start: float,
    freq_end: float,
    duration: float,
    wave: str = "square",
    volume: float = 0.16,
):
    """Synthesize a crisp 8-bit chiptune Sound matching current mixer format."""
    mixer_info = pygame.mixer.get_init()
    if not mixer_info:
        return None
    sample_rate, size, channels = mixer_info
    # Only synthesize for standard 16-bit signed PCM mixers (default in pygame)
    if size != -16 or channels not in (1, 2):
        return None

    n_samples = max(1, int(sample_rate * duration))
    amp = int(32767 * max(0.0, min(0.5, volume)))
    buf = array("h")
    phase = 0.0

    for i in range(n_samples):
        t = i / n_samples
        freq = freq_start + (freq_end - freq_start) * t
        env = 1.0 - t
        if t < 0.05:
            env *= t / 0.05

        phase += (2.0 * math.pi * freq) / sample_rate
        if wave == "square":
            sample_val = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave == "triangle":
            sample_val = (2.0 / math.pi) * math.asin(math.sin(phase))
        elif wave == "noise":
            sample_val = random.uniform(-1.0, 1.0)
        else:
            sample_val = math.sin(phase)

        val = int(sample_val * amp * env)
        if channels == 2:
            buf.append(val)
            buf.append(val)
        else:
            buf.append(val)

    try:
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception:
        return None


def _build_sfx(name: str):
    presets = {
        "hover": (520, 620, 0.035, "square", 0.08),
        "select": (440, 880, 0.075, "square", 0.14),
        "back": (420, 220, 0.085, "square", 0.13),
        "paddle": (480, 560, 0.055, "square", 0.16),
        "wall": (290, 240, 0.045, "triangle", 0.14),
        "score": (523, 1046, 0.16, "square", 0.16),
        "pickup": (660, 1180, 0.09, "square", 0.14),
        "power": (330, 1320, 0.24, "square", 0.17),
        "hit": (190, 65, 0.16, "noise", 0.18),
        "clear": (440, 990, 0.18, "square", 0.16),
        "drop": (180, 95, 0.06, "triangle", 0.15),
        "rotate": (560, 700, 0.04, "square", 0.10),
        "wrong": (260, 120, 0.18, "square", 0.16),
        "levelup": (523, 1568, 0.28, "square", 0.16),
        "tick": (820, 760, 0.03, "square", 0.10),
        "laser": (980, 260, 0.085, "square", 0.13),
        "explosion": (160, 42, 0.24, "noise", 0.20),
        "brick": (620, 420, 0.055, "square", 0.15),
        "hop": (340, 680, 0.06, "triangle", 0.15),
        "boost": (260, 920, 0.12, "square", 0.13),
        "bomb": (240, 140, 0.07, "triangle", 0.14),
        "ufo": (740, 520, 0.14, "triangle", 0.12),
        "shield": (420, 1120, 0.16, "triangle", 0.15),
    }
    params = presets.get(name)
    if not params:
        return None
    return _synth_tone(*params)


def play_sfx(name: str, is_muted: bool = False):
    """Play a named procedural 8-bit chiptune sound effect."""
    if is_muted or not pygame.mixer.get_init():
        return
    if name not in _SFX_CACHE:
        _SFX_CACHE[name] = _build_sfx(name)
    snd = _SFX_CACHE.get(name)
    if snd is not None:
        try:
            snd.play()
        except Exception:
            pass


class GameMusicSession:
    """Context helper for games that override or duck the main menu music."""

    def __init__(self, is_muted: bool, track_path: str = None, volume: float = 0.4, silence: bool = False):
        self.is_muted = is_muted
        self.track_path = track_path
        self.volume = volume
        self.silence = silence
        self.track_sound = None

    def start(self):
        if self.silence or self.track_path:
            if not self.is_muted:
                set_main_music_muted(True)
            if self.track_path:
                self.track_sound = load_sound(self.track_path, self.volume)
                if self.track_sound and not self.is_muted:
                    try:
                        self.track_sound.play(loops=-1)
                    except Exception:
                        pass
        else:
            # Gently lower main arcade BGM inside games without reloading MP3 into RAM
            set_main_music_volume(0.25)

    def stop(self):
        if self.track_sound:
            try:
                self.track_sound.stop()
            except Exception:
                pass
            self.track_sound = None
        if self.silence or self.track_path:
            if not self.is_muted:
                set_main_music_muted(False)
        set_main_music_volume(0.45)

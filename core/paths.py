"""Centralized path resolution for Blitz and Chips Retro Arcade.

Keeps database and asset loading reliable whether launched from the project
root or from inside an individual game folder.
"""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
GAMES_DIR = ROOT_DIR / "games"
DB_PATH = ROOT_DIR / "arcade_scores.db"


def shared_asset(filename: str) -> str:
    """Return absolute string path to a shared asset in /assets."""
    return str(ASSETS_DIR / filename)


def game_asset(game_slug: str, filename: str) -> str:
    """Return absolute string path to an asset inside games/<game_slug>/assets."""
    return str(GAMES_DIR / game_slug / "assets" / filename)

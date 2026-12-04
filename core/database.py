"""SQLite leaderboard storage for Blitz and Chips Retro Arcade."""

import random
import sqlite3
from core.paths import DB_PATH

DB_FILE = str(DB_PATH)

SCOREBOARD_GAMES = [
    "STARSHIP",
    "PACMAN",
    "TETRIS",
    "SNAKEY (NORMAL)",
    "SNAKEY (HARD)",
    "BREAKOUT",
    "SPACE INVADERS",
    "ASTEROIDS",
    "FROGGER",
    "LIGHT CYCLES",
    "BOMBER BLAST",
]

LEGACY_REMOVED_GAMES = (
    "COMPUTE CORE",
    "AXIOM REALM",
    "MARKET MATRIX",
    "OPTIMIZE ENGINE",
    "STOCHASTIC SPACE",
)


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        """CREATE TABLE IF NOT EXISTS scores (
            game_name TEXT,
            player_name TEXT,
            score INTEGER
        )"""
    )

    # Remove deprecated educational leaderboard entries if upgrading an existing DB
    c.executemany("DELETE FROM scores WHERE game_name=?", [(g,) for g in LEGACY_REMOVED_GAMES])

    base_names = [
        "Jay",
        "Yand",
        "Kay",
        "Noh",
        "Randy",
        "Meran",
        "snz",
        "b#sting0#",
        "102AM",
        "Amedin",
    ]

    realistic_scores = {
        "STARSHIP": [142, 115, 98, 85, 76, 62, 54, 45, 38, 29],
        "PACMAN": [4250, 3800, 3120, 2750, 2100, 1850, 1420, 1150, 980, 850],
        "TETRIS": [12500, 10200, 8800, 7500, 6100, 5300, 4200, 3100, 2500, 1800],
        "SNAKEY (NORMAL)": [35000, 31200, 28500, 25000, 21000, 18500, 15000, 12500, 10000, 8500],
        "SNAKEY (HARD)": [28000, 25500, 21000, 18000, 15500, 12000, 9500, 8000, 6500, 5000],
        "BREAKOUT": [9800, 8450, 7200, 6350, 5400, 4650, 3900, 3150, 2400, 1750],
        "SPACE INVADERS": [6400, 5650, 4900, 4250, 3600, 3050, 2550, 2100, 1650, 1200],
        "ASTEROIDS": [11200, 9600, 8350, 7100, 6050, 5100, 4250, 3400, 2650, 1900],
        "FROGGER": [5400, 4750, 4100, 3550, 3000, 2550, 2100, 1700, 1300, 950],
        "LIGHT CYCLES": [4800, 4200, 3650, 3100, 2650, 2200, 1800, 1450, 1100, 800],
        "BOMBER BLAST": [7600, 6700, 5850, 5050, 4300, 3600, 2950, 2350, 1800, 1300],
    }

    preset_data = []
    for game, scores in realistic_scores.items():
        c.execute("SELECT COUNT(*) FROM scores WHERE game_name=?", (game,))
        if c.fetchone()[0] == 0:
            current_names = base_names.copy()
            if "SNAKEY" not in game:
                random.shuffle(current_names)
            for i in range(10):
                preset_data.append((game, current_names[i], scores[i]))

    if preset_data:
        c.executemany(
            "INSERT INTO scores (game_name, player_name, score) VALUES (?, ?, ?)",
            preset_data,
        )

    conn.commit()
    conn.close()


def get_top_10(game_name: str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "SELECT player_name, score FROM scores WHERE game_name=? ORDER BY score DESC LIMIT 10",
        (game_name,),
    )
    results = c.fetchall()
    conn.close()
    return results


def is_high_score(game_name: str, score: int) -> bool:
    top_10 = get_top_10(game_name)
    if len(top_10) < 10:
        return True
    return score > top_10[-1][1]


def add_score(game_name: str, player_name: str, score: int):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(
        "INSERT INTO scores (game_name, player_name, score) VALUES (?, ?, ?)",
        (game_name, player_name, score),
    )
    conn.commit()
    conn.close()

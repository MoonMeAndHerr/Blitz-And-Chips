# 🕹️ Blitz and Chips

Welcome to **Blitz and Chips**! A custom-built, neon CRT retro arcade written in Python & Pygame for **Team Hijoe's** exhibition booth at the **Data Challenge 5.0** live pitching event at UKM.

Featuring **6 Retro Classics** (with 1P and 2P versus/co-op modes) and **5 Educational Math & Data Science Modules**, all unified under an 80s/90s synthwave arcade cabinet UI with CRT scanlines, procedural 8-bit chiptune SFX, and a persistent SQLite Hall of Fame.

---

## ✨ Features

* 📺 **Retro CRT Cabinet Hub:** Neon marquee banner, animated synthwave horizon grid, pixel starfield, toggleable CRT scanlines (`[C]`), mini pixel icons for every game, live cartridge info ticker, and a 6-scene animated arcade character parade.
* 🏆 **Browsable Hall of Fame:** Persistent SQLite Top-10 leaderboards (`arcade_scores.db`) accessible directly from the Main Menu (`[H]` or **Hall of Fame** button) as well as after scorable runs.
* 🎵 **Integrated Audio + 8-Bit Chiptune SFX:** Seamless background tracks, dedicated music/SFX inside game folders, procedural retro chiptune sound effects, and instant mute toggle (`[M]`).
* ⌨️ **Keyboard & Mouse Support:** Navigate menus with Mouse or Arrow Keys + Enter, and play every 1P game with either `WASD` or Arrow Keys.
* 📂 **Modular Per-Game Architecture:** Every game lives cleanly in its own folder under `games/` and can even be launched standalone!

---

## 📁 Project Structure

```text
Blitz-and-Chips/
├── arcade_menu.py              # Main retro CRT arcade launcher
├── main.py                     # Convenience entry point
├── arcade_scores.db            # Persistent SQLite Hall of Fame database
├── requirements.txt            # Python dependencies
├── assets/                     # Shared menu music & UI audio
│   ├── bg_music.mp3
│   └── click.wav
├── core/                       # Shared arcade engine & CRT UI toolkit
│   ├── paths.py                # Safe project-root & per-game asset paths
│   ├── database.py             # SQLite Top-10 leaderboard storage
│   ├── audio.py                # Audio session manager & 8-bit SFX synth
│   └── retro_ui.py             # Retro fonts, CRT scanlines, buttons, HUDs, particles
└── games/                      # Every game in its own dedicated folder
    ├── pong/                   # 1P vs AI / 2P Neon Paddle Showdown
    ├── starship/               # 1P / 2P Co-op Space Survival
    ├── russian_roulette/       # 1P vs AI / 2P Revolver Duel (+ assets/)
    ├── pacman/                 # 5-Level Neon Maze Chaser (+ assets/)
    ├── tetris/                 # Classic Blocks + 2P Garbage Battle (+ assets/)
    ├── snakey/                 # Normal & Hard Swap Snake (Solo / Split / Rumble)
    ├── compute_core/           # Computational Math — 3-Lane Mainframe Catcher
    ├── axiom_realm/            # Pure Math — TRUE/FALSE Theorem Gate Flyer
    ├── market_matrix/          # Financial Math — Real-Time CRT Trading Terminal
    ├── optimize_engine/        # Operations Research — 4-Lane MIN/MAX Router
    └── stochastic_space/       # Statistics — Confidence Interval Balance
```

---

## 🚀 Running the Arcade

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Launch the arcade hub (double-click `play.bat` on Windows, or run):
   ```bash
   .\play.bat
   ```
   Or directly with Python:
   ```bash
   python arcade_menu.py
   ```
   *(You can also run any individual game directly, e.g. `python games/tetris/game.py`.)*

---

## 🛠️ Technology Stack

* **Language:** Python 3
* **Graphics & Audio Engine:** `pygame-ce` (Pygame Community Edition — supports Python 3.14 & 3.15 prebuilt wheels)
* **Leaderboard Storage:** `SQLite3`

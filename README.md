# 🕹️ Blitz and Chips

Welcome to **Blitz and Chips**! A custom-built, neon CRT retro arcade written in Python & Pygame.

Featuring **12 Retro Arcade Classics** — every single game playable in both **1P Arcade** and **2P Versus / Co-op** modes — all unified under an 80s/90s synthwave arcade cabinet UI with CRT scanlines, procedural 8-bit chiptune SFX, and a persistent SQLite Hall of Fame.

---

## 🎮 Included Games (12 Retro Classics)

### Retro Classics
1. **Pong** — Neon paddle showdown (1P vs AI / 2P Battle) with angled shots & rally counter.
2. **Starship** — Deep-space survival (1P / 2P Co-op): collect golden stars and weave past spinning asteroids.
3. **Russian Roulette** — High-tension revolver duel (1P vs AI / 2P Duel) with coin toss, spinning cylinder & live odds.
4. **Pacman** — 5-level neon maze chaser (1P / 2P Co-op) with power pellets and scared ghosts.
5. **Tetris** — Falling tetrominoes (1P Marathon / 2P Garbage Battle) with ghost drop guide & rising speed levels.
6. **Snakey** — Normal & Hard head-swap modes (Solo, Split-Screen, or Royal Rumble arena).

### Arcade Legends
7. **Breakout** — 5-stage neon brick breaker (1P / 2P Co-op) with armored walls, multi-ball, fireball & wide-paddle power-ups.
8. **Space Invaders** — Marching pixel-art alien armada (1P / 2P Co-op) with destructible bunker shields & rapid-fire Mystery UFOs.
9. **Asteroids** — 360° neon vector thruster shooter (1P / 2P Co-op) with splitting boulders, warp dodge & alien saucers.
10. **Frogger** — Cyber-highway & river hopper (1P / 2P Co-op): dodge racers, ride drifting logs & diving turtles, and fill all 5 lily pads.
11. **Light Cycles** — Neon trail grid arena (1P Tournament vs AI / 2P Best-of-5 Duel) with rechargeable turbo boost & glowing orbs.
12. **Bomber Blast** — Tactical grid bomb arena (1P Drone Waves / 2P Best-of-5 Battle) with chain-reaction explosions & `+Bomb`/`+Flame`/`+Speed` upgrades.

---

## ✨ Features

* 📺 **Retro CRT Cabinet Hub:** Neon marquee banner, animated synthwave horizon grid, pixel starfield, toggleable CRT scanlines (`[C]`), mini pixel icons for every game, live cartridge info ticker, and a 12-scene animated arcade character parade.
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
    ├── breakout/               # 5-Stage Neon Brick Breaker + Power-Ups
    ├── space_invaders/         # Marching Pixel Alien Wave Shooter + Bunkers
    ├── asteroids/              # 360° Vector Thruster Shooter + Saucers
    ├── frogger/                # Cyber-Highway & River-Log Hopper
    ├── light_cycles/           # Neon Light-Cycle Trail Arena + Turbo Boost
    └── bomber_blast/           # Tactical Grid Bomb Arena + Chain Blasts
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
   *(You can also run any individual game directly, e.g. `python games/breakout/game.py`.)*

---

## 🛠️ Technology Stack

* **Language:** Python 3
* **Graphics & Audio Engine:** `pygame-ce` (Pygame Community Edition — supports Python 3.14 & 3.15 prebuilt wheels)
* **Leaderboard Storage:** `SQLite3`

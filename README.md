*Built as part of the 1337 / 42 curriculum by yjamili & masbane.*

# Pixel Pac-Man Engine

> Procedural multi-level Pac-Man arcade game in Python featuring BFS ghost AI, pixel-rotated directional sprites, a bitmap font atlas, and standalone PyInstaller packaging.

Guide Pac-Man through procedurally generated multi-level mazes, collect every pellet, grab corner power pellets to turn the tables on four BFS-powered ghosts, and climb the persistent top-10 leaderboard.

---

## Highlights

- **Procedural Multi-Level Mazes**: Uses the supplied `mazegenerator` wheel (`PERFECT=False`) with wall-consistency validation, center-area spawn detection (never spawning inside the closed 42 emblem), and reachable pellet placement.
- **Smooth Arcade Movement & Directional Sprites**: Sub-cell gliding, queued corner turns, instant mid-cell U-turns, and pixel-rotated directional Pac-Man sprites.
- **Smart Ghost AI**: Four ghosts with distinct sight ranges that wander corridors, chase Pac-Man via Breadth-First Search (BFS), reverse and flee when edible, blink during the final two seconds of power mode, and respawn from home corners.
- **Retro Neon Arcade Visuals & Upgraded HUD**: Classic cobalt-blue maze walls, golden pellets, crimson 42 emblem, mini Pac-Man life icons, remaining pellet counter, and a live power-up progress bar — rendered entirely through an MLX-equivalent pixel/image abstraction (`pacman/graphics.py`) with a bitmap font atlas.
- **Atomic Top-10 Highscores**: Safe temp-file + `os.replace` persistence with ASCII name entry and graceful error handling.
- **Standalone Packaging**: Includes `package.py` (`make package`) to bundle a self-contained PyInstaller archive.

---

## Quick Start

Requires Python 3.10+, `pip`, and `make`.

```bash
python3 -m venv .venv
source .venv/bin/activate
make install
make run
```

### Makefile Targets

| Command | Purpose |
| --- | --- |
| `make install` | Install the supplied `mazegenerator` wheel and project dependencies |
| `make run` | Launch Pac-Man with `config.json` |
| `make run CONFIG=other.json` | Launch with a custom configuration file |
| `make test` | Run unit & headless SDL gameplay/rendering tests |
| `make lint` | Run Flake8 and mypy with project flags |
| `make lint-strict` | Run Flake8 and `mypy --strict` |
| `make package` | Build a standalone executable ZIP with PyInstaller |
| `make clean` | Remove caches and build artifacts |

---

## Controls

| Key | Action |
| --- | --- |
| Arrow keys or `WASD` | Move & queue turns |
| `Up` / `Down` + `Enter` | Navigate and select menu items |
| `Escape` | Pause, resume, or return to menu |
| `C` (on main menu) | Toggle cheat mode |
| `F1` – `F7` (cheat mode) | `F1` invincible · `F2` skip level · `F3` freeze ghosts · `F4` +1 life · `F5` fast mode · `F6` power-up · `F7` timer to 5s |

---

## Configuration (`config.json`)

Pass one UTF-8 `.json` file. Supports `#`, `//`, and `/* ... */` comments outside strings. Missing or out-of-range settings safely fall back to defaults with clear messages.

| Key | Default | Description |
| --- | --- | --- |
| `highscore_filename` | `"highscores.json"` | Leaderboard file path (relative to config directory) |
| `lives` | `3` | Starting lives (`1`–`99`) |
| `pacgum` | `0` | Regular pellet count (`0` fills all eligible reachable cells) |
| `points_per_pacgum` | `10` | Points per regular pellet |
| `points_per_super_pacgum` | `50` | Points per corner power pellet |
| `points_per_ghost` | `200` | Points per edible ghost caught |
| `seed` | `42` | Seed for level 1 (subsequent levels are random) |
| `level_max_time` | `90` | Seconds per level (`10`–`3600`) |
| `power_time` | `8` | Edible ghost duration in seconds (`1`–`60`) |
| `ghost_respawn_time` | `5` | Respawn delay for eaten ghosts (`1`–`60`) |
| `cheat_mode` | `false` | Start with cheat keys enabled |
| `level` | 10 levels | List of `{"width": W, "height": H}` (`15`–`60` cells, padded to 10–100 levels) |

---

## Architecture

```text
pac-man/
├── pac-man.py                  # Entry point
├── config.json                 # Default game configuration
├── highscores.json             # Persistent top-10 leaderboard
├── package.py                  # PyInstaller release bundler
├── pacman/
│   ├── app.py                  # Screen state machine, menus & main loop
│   ├── game.py                 # Level lifecycle, scoring, HUD & timers
│   ├── entities.py             # Mover, Player & Ghost AI classes
│   ├── maze.py                 # mazegenerator adapter & BFS helpers
│   ├── graphics.py             # Isolated Pygame/MLX-equivalent pixel layer
│   ├── assets.py               # Layout, sprite cache & maze renderer
│   ├── config.py               # Commented JSON parser & bounds validator
│   ├── highscores.py           # Atomic top-10 leaderboard storage
│   └── constants.py            # Shared dimensions, colors & gameplay tuning
├── assets/                     # Sprites, bitmap font atlas & license
├── project_management/
│   └── pygame_mlx_equivalence.md  # Graphics primitive mapping to MiniLibX
├── packaging/
│   └── PLAYING.txt             # End-user guide bundled into releases
├── tests/
│   └── test_pacman.py          # Unit & headless graphics test suite
├── pyproject.toml
└── Makefile
```

See [pygame_mlx_equivalence.md](project_management/pygame_mlx_equivalence.md) for the graphics primitive mapping between `pacman/graphics.py` and MiniLibX.

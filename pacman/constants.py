"""Constants shared by the whole game (sizes, speeds, colors, directions)."""

import random

# ---- types ---------------------------------------------------------------
Color = tuple[int, int, int]
Cell = tuple[int, int]

# ---- screen --------------------------------------------------------------
SCREEN_W = 1500
PLAY_H = 800  # height of the maze area
HUD_HEIGHT = 56  # two rows: game info, then cheat info
SCREEN_H = PLAY_H + HUD_HEIGHT + 100
CENTER_X = SCREEN_W // 2
BIG_BANNER = (320, 130)
SMALL_BANNER = (240, 44)
HUD_ICON = (22, 22)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
GREY = (150, 150, 150)
SCARED_BLUE = (33, 33, 255)
WALL_BLUE = (33, 85, 255)
PELLET_GOLD = (255, 224, 130)
SUPER_GOLD = (255, 190, 40)
EMBLEM_RED = (210, 45, 65)

# ---- files and texts -------------------------------------------------------
PLAYER_FILE = "pacman.png"
GHOST_FILES = ["ghost1.png", "ghost2.png", "ghost3.png", "ghost4.png"]
USAGE = "Usage: python3 pac-man.py config.json"
MENU_ITEMS = ["Start Game", "View Highscores", "Instructions", "Exit"]
PAUSE_ITEMS = ["Resume", "Return to main menu"]
ON_OFF = {True: "ON", False: "off"}
BACK_HINT = "Enter or Esc: back"

# ---- limits ----------------------------------------------------------------
MIN_MAZE_SIZE = 15
MAX_MAZE_SIZE = 60
MAX_LEVELS = 100
MAX_LIVES = 99
MAX_SCORES = 10
MAX_NAME = 10
DEFAULT_NAME = "Player"

# ---- gameplay (not in the config file) ----------------------------------
MOVE_DELAY = 0.15  # seconds for the player to cross one cell
GHOST_MOVE_DELAY = 0.20  # ghosts are a bit slower than the player
GHOST_SCARED_DELAY = 0.28  # edible ghosts are slower
GHOST_START_WAIT = 2.0  # seconds before the first ghost leaves its corner
GHOST_WAIT_STEP = 1.5  # extra seconds for each following ghost
GHOST_SIGHT = [8, 7, 6, 5]  # cells at which each ghost notices Pac-Man
GHOST_LOSE_SIGHT = 2  # extra cells before a chasing ghost gives up
# Contact distance between centers, in cells. Half a cell, so a pellet in
# a corner is eaten before a ghost waiting there can touch the player.
TOUCH_DISTANCE = 0.5
READY_TIME = 2.0  # freeze at a level start and after losing a life
POWER_BLINK_TIME = 2.0  # edible ghosts blink during the last seconds
LOW_TIME = 10  # the timer turns red below this many seconds

# ---- cheat mode ----------------------------------------------------------
CHEAT_KEYS = tuple(f"f{number}" for number in range(1, 8))
CHEAT_FAST = 0.5  # the player crosses a cell in half the time
CHEAT_TIME = 5.0  # F7 sets the level timer to this many seconds

# ---- directions and keys -------------------------------------------------
# direction -> (dx, dy, wall bit that blocks it)
DIRECTIONS: dict[str, tuple[int, int, int]] = {
    "up": (0, -1, 1),
    "right": (1, 0, 2),
    "down": (0, 1, 4),
    "left": (-1, 0, 8),
}
OPPOSITE: dict[str, str] = {
    "up": "down",
    "down": "up",
    "left": "right",
    "right": "left",
}
WASD: dict[str, str] = {"w": "up", "a": "left", "s": "down", "d": "right"}

# The A-Maze-ing package calls random.seed() on the global generator, so
# with a fixed seed the global `random` becomes predictable. Ghosts use
# their own generator and are not affected.
RNG = random.Random()

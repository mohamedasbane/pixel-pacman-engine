"""Images, screen layout and drawing helpers."""

import sys
from pathlib import Path
from typing import NamedTuple

from .constants import (
    BIG_BANNER, BLACK, Cell, Color, EMBLEM_RED, GHOST_FILES, HUD_ICON,
    PELLET_GOLD, PLAYER_FILE, PLAY_H, POWER_BLINK_TIME, SCARED_BLUE,
    SCREEN_W, SMALL_BANNER, SUPER_GOLD, WALL_BLUE, WHITE, YELLOW,
)
from .graphics import Image, Renderer
from .entities import Ghost


def asset_dirs() -> list[Path]:
    """Folders searched for the image files, in order.

    A packaged build keeps its files in sys._MEIPASS; otherwise the
    project folder is used, then the current directory.
    """
    here = Path(__file__).resolve().parent.parent
    root = Path(getattr(sys, "_MEIPASS", here))
    return [root / "assets", root, Path.cwd() / "assets", Path.cwd()]


def asset_path(name: str) -> str:
    """Full path of an image file, or the bare name if it is not found."""
    for folder in asset_dirs():
        if (folder / name).is_file():
            return str(folder / name)
    return name


class Layout:
    """Where the maze sits on screen and how big its parts are."""

    def __init__(self, width: int, height: int) -> None:
        """Fit a width x height maze in the play area, centered."""
        self.width = width
        self.height = height
        self.cell = max(4, min(SCREEN_W // width, PLAY_H // height))
        self.ox = (SCREEN_W - self.cell * width) // 2
        self.oy = (PLAY_H - self.cell * height) // 2
        self.wall = max(1, self.cell // 12)
        self.dot = max(2, self.cell // 12)
        self.super_size = max(4, self.cell // 3)
        self.icon = max(8, self.cell * 3 // 4)


def banner_origin(size: tuple[int, int]) -> Cell:
    """Top-left corner that centers a box of this size in the play area."""
    return (SCREEN_W - size[0]) // 2, (PLAY_H - size[1]) // 2


def cell_center(cell: Cell, lay: Layout) -> Cell:
    """Pixel at the center of a cell, inside the maze image."""
    return (cell[0] * lay.cell + lay.cell // 2,
            cell[1] * lay.cell + lay.cell // 2)


def draw_dot(r: Renderer, img: Image, cell: Cell, color: Color,
             lay: Layout) -> None:
    """Draw (or erase, with the background color) a pacgum in a cell."""
    cx, cy = cell_center(cell, lay)
    half = lay.dot // 2
    r.fill_rect(img, cx - half, cy - half, lay.dot, lay.dot, color)


def draw_super(r: Renderer, img: Image, cell: Cell, color: Color,
               lay: Layout) -> None:
    """Draw (or erase) a super-pacgum: a big rounded dot in a cell."""
    cx, cy = cell_center(cell, lay)
    size = lay.super_size
    half = size // 2
    r.fill_rect(img, cx - half, cy - half + 1, size, size - 2, color)
    r.fill_rect(img, cx - half + 1, cy - half, size - 2, size, color)


def build_maze_image(r: Renderer, maze: list[list[int]],
                     pacgums: set[Cell], supers: set[Cell],
                     lay: Layout) -> Image:
    """Draw walls, pacgums and super-pacgums once into an image."""
    c = lay.cell
    img = r.new_image(c * lay.width, c * lay.height)
    r.fill_rect(img, 0, 0, img.width, img.height, BLACK)
    for y, row in enumerate(maze):
        for x, walls in enumerate(row):
            left = x * c
            top = y * c
            if walls == 15:
                r.fill_rect(img, left, top, c, c, EMBLEM_RED)
                continue
            if walls & 1:
                r.fill_rect(img, left, top, c, lay.wall, WALL_BLUE)
            if walls & 2:
                r.fill_rect(img, left + c - lay.wall, top,
                            lay.wall, c, WALL_BLUE)
            if walls & 4:
                r.fill_rect(img, left, top + c - lay.wall,
                            c, lay.wall, WALL_BLUE)
            if walls & 8:
                r.fill_rect(img, left, top, lay.wall, c, WALL_BLUE)
    for cell in pacgums:
        draw_dot(r, img, cell, PELLET_GOLD, lay)
    for cell in supers:
        draw_super(r, img, cell, SUPER_GOLD, lay)
    return img


def build_banner(r: Renderer, size: tuple[int, int]) -> Image:
    """Build a black box with a white border for messages and menus."""
    w, h = size
    img = r.new_image(w, h)
    r.fill_rect(img, 0, 0, w, h, BLACK)
    r.fill_rect(img, 0, 0, w, 2, WHITE)
    r.fill_rect(img, 0, h - 2, w, 2, WHITE)
    r.fill_rect(img, 0, 0, 2, h, WHITE)
    r.fill_rect(img, w - 2, 0, 2, h, WHITE)
    return img


class Sprites(NamedTuple):
    """The character images for one cell size."""

    icon: Image
    icons: dict[str, Image]
    ghosts: list[Image]
    scared: list[Image]


class Assets:
    """Every image the game needs, loaded once at start."""

    def __init__(self, r: Renderer) -> None:
        """Load and build all images (may raise GraphicsError)."""
        self.renderer = r
        self.raw_icon = r.load_image(asset_path(PLAYER_FILE))
        self.raw_ghosts = [r.load_image(asset_path(name))
                           for name in GHOST_FILES]
        self.hud_icon = r.resize_image(self.raw_icon, HUD_ICON)
        self.big_banner = build_banner(r, BIG_BANNER)
        self.small_banner = build_banner(r, SMALL_BANNER)
        self.title = r.text_image("PAC-MAN", YELLOW, 6)
        self.cache: dict[int, Sprites] = {}

    def sprites(self, size: int) -> Sprites:
        """Character images at `size` pixels (built once per size)."""
        if size not in self.cache:
            r = self.renderer
            icon_right = r.resize_image(self.raw_icon, (size, size))
            icons = {
                "right": icon_right,
                "down": r.rotate_image(icon_right, 1),
                "left": r.flip_horizontal(icon_right),
                "up": r.rotate_image(icon_right, 3),
            }
            ghosts = [r.resize_image(g, (size, size))
                      for g in self.raw_ghosts]
            self.cache[size] = Sprites(
                icon_right,
                icons,
                ghosts,
                [r.tint_image(ghosts[0], SCARED_BLUE),
                 r.tint_image(ghosts[0], WHITE)])
        return self.cache[size]


def ghost_sprite(ghost: Ghost, scared: list[Image],
                 power_left: float) -> Image:
    """Pick the image to show: normal, blue, or white when blinking."""
    if not ghost.edible:
        return ghost.image
    blinking = power_left < POWER_BLINK_TIME
    if blinking and int(power_left * 4) % 2 == 0:
        return scared[1]
    return scared[0]

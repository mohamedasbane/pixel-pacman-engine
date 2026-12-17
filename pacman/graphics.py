"""The graphics layer: the only module that imports pygame."""

import os
import sys
from pathlib import Path

from .constants import Color

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")  # no banner

import pygame  # noqa: E402


CHAR_PREFIX = "char:"


def char_action(char: str) -> str:
    """The action meaning "the player typed this character"."""
    return CHAR_PREFIX + char


def typed_char(action: str) -> str | None:
    """The character of a typing action, or None for any other action."""
    if action.startswith(CHAR_PREFIX):
        return action[len(CHAR_PREFIX):]
    return None


class GraphicsError(Exception):
    """A graphics problem (window, font or image file) in plain words."""


class Image:
    """A picture in memory. Only the Renderer looks inside it.

    An MLX image is just a pointer, so its size is stored next to it.
    """

    def __init__(self, surface: pygame.surface.Surface) -> None:
        """Wrap a library surface."""
        self.surface = surface

    @property
    def width(self) -> int:
        """Width in pixels."""
        return self.surface.get_width()

    @property
    def height(self) -> int:
        """Height in pixels."""
        return self.surface.get_height()


class Renderer:
    """Window, images and input; see the MLX operation mapping."""

    def __init__(self, width: int, height: int, title: str) -> None:
        """Open the window (mlx_init + mlx_new_window)."""
        try:
            pygame.display.init()
            self.screen = pygame.display.set_mode((width, height))
            pygame.display.set_caption(title)
            root = Path(getattr(sys, "_MEIPASS",
                                Path(__file__).resolve().parent.parent))
            self.font = self.load_image(str(root / "assets" / "font.png"))
            self.text_cache: dict[tuple[str, Color, int], Image] = {}
        except (pygame.error, OSError, GraphicsError) as exc:
            pygame.quit()
            raise GraphicsError(f"cannot open the window: {exc}") from exc

    def new_image(self, width: int, height: int) -> Image:
        """Create an off-screen image (mlx_new_image)."""
        return Image(pygame.Surface((width, height)))

    def load_image(self, path: str) -> Image:
        """Load an image file (mlx_xpm_file_to_image)."""
        try:
            return Image(pygame.image.load(path))
        except (pygame.error, OSError,
                FileNotFoundError, PermissionError) as exc:
            raise GraphicsError(f"cannot load image {path}: {exc}")

    def resize_image(self, img: Image, size: tuple[int, int]) -> Image:
        """Copy an image at another size, pixel by pixel (nearest)."""
        w, h = size
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            for x in range(w):
                r, g, b, a = img.surface.get_at((x * img.width // w,
                                                 y * img.height // h))
                if a >= 128:
                    out.set_at((x, y), (r, g, b, 255))
        return Image(out)

    def tint_image(self, img: Image, color: Color) -> Image:
        """Copy an image with every visible pixel set to one color.
        Pixel read and write only (mlx_get_data_addr buffer access).
        """
        w, h = img.width, img.height
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            for x in range(w):
                alpha = img.surface.get_at((x, y))[3]
                if alpha > 0:
                    out.set_at((x, y), (*color, alpha))
        return Image(out)

    def rotate_image(self, img: Image, quarter_turns: int) -> Image:
        """Rotate an image clockwise by ``quarter_turns * 90`` degrees.

        Uses pixel reads and writes only (MLX buffer equivalent).
        """
        turns = quarter_turns % 4
        if turns == 0:
            return img
        w, h = img.width, img.height
        out_w, out_h = (h, w) if turns in (1, 3) else (w, h)
        out = pygame.Surface((out_w, out_h), pygame.SRCALPHA)
        for y in range(h):
            for x in range(w):
                color = img.surface.get_at((x, y))
                if color[3] == 0:
                    continue
                if turns == 1:
                    nx, ny = h - 1 - y, x
                elif turns == 2:
                    nx, ny = w - 1 - x, h - 1 - y
                else:
                    nx, ny = y, w - 1 - x
                out.set_at((nx, ny), color)
        return Image(out)

    def flip_horizontal(self, img: Image) -> Image:
        """Mirror an image left-to-right using pixel reads/writes only."""
        w, h = img.width, img.height
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(h):
            for x in range(w):
                color = img.surface.get_at((x, y))
                if color[3] > 0:
                    out.set_at((w - 1 - x, y), color)
        return Image(out)

    def text_image(self, text: str, color: Color, scale: int) -> Image:
        """Compose text from a bitmap atlas using pixel reads/writes only."""
        key = (text, color, scale)
        if key in self.text_cache:
            return self.text_cache[key]
        out = pygame.Surface((max(1, len(text) * 12 * scale),
                              24 * scale), pygame.SRCALPHA)
        for index, char in enumerate(text):
            glyph = ord(char) - 32 if 32 <= ord(char) <= 126 else 31
            for y in range(24):
                for x in range(12):
                    if self.font.surface.get_at((glyph * 12 + x, y))[3] > 100:
                        for dy in range(scale):
                            for dx in range(scale):
                                out.set_at(((index * 12 + x) * scale + dx,
                                            y * scale + dy), (*color, 255))
        if len(self.text_cache) >= 256:
            self.text_cache.clear()
        image = Image(out)
        self.text_cache[key] = image
        return image

    def put_pixel(self, img: Image, x: int, y: int, color: Color) -> None:
        """Write one pixel in an image buffer."""
        if 0 <= x < img.width and 0 <= y < img.height:
            img.surface.set_at((x, y), color)

    def fill_rect(self, img: Image, x: int, y: int,
                  w: int, h: int, color: Color) -> None:
        """Fill a rectangle pixel by pixel (replaces draw.rect/line)."""
        for py in range(y, y + h):
            for px in range(x, x + w):
                self.put_pixel(img, px, py, color)

    def clear(self, color: Color) -> None:
        """Clear the window (mlx_clear_window)."""
        self.screen.fill(color)

    def draw_image(self, img: Image, x: int, y: int) -> None:
        """Show an image on the window (mlx_put_image_to_window)."""
        self.screen.blit(img.surface, (x, y))

    def draw_text(self, text: str, x: int, y: int, color: Color) -> None:
        """Write a string on the window (mlx_string_put)."""
        self.draw_image(self.text_image(text, color, 1), x, y)

    def draw_text_centered(self, text: str, cx: int, y: int,
                           color: Color) -> None:
        """Write a string centered horizontally around cx."""
        img = self.text_image(text, color, 1)
        self.draw_image(img, cx - img.width // 2, y)

    def present(self) -> None:
        """Push the frame to the screen."""
        pygame.display.flip()

    def close(self) -> None:
        """Close the window (mlx_destroy_window)."""
        pygame.quit()


class InputHandler:
    """Translate library key events into neutral strings.

    Actions: 'quit', 'up', 'down', 'left', 'right', 'enter', 'escape',
    'backspace', 'f1' to 'f7', and 'char:<c>' for any printable character.
    """

    KEY_MAP: dict[int, str] = {
        pygame.K_UP: "up",
        pygame.K_RIGHT: "right",
        pygame.K_DOWN: "down",
        pygame.K_LEFT: "left",
        pygame.K_RETURN: "enter",
        pygame.K_KP_ENTER: "enter",
        pygame.K_ESCAPE: "escape",
        pygame.K_BACKSPACE: "backspace",
        pygame.K_F1: "f1",
        pygame.K_F2: "f2",
        pygame.K_F3: "f3",
        pygame.K_F4: "f4",
        pygame.K_F5: "f5",
        pygame.K_F6: "f6",
        pygame.K_F7: "f7",
    }

    def poll(self) -> list[str]:
        """Return the pending actions, oldest first."""
        actions: list[str] = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                actions.append("quit")
            elif event.type == pygame.KEYDOWN:
                action = self.KEY_MAP.get(event.key)
                if action:
                    actions.append(action)
                elif event.unicode and event.unicode.isprintable():
                    actions.append("char:" + event.unicode)
        return actions

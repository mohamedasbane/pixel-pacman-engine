"""Read commented JSON and normalize unsafe game settings."""

import json
import math
from dataclasses import dataclass, field, fields
from typing import TypeVar

from .constants import MAX_LEVELS, MAX_LIVES, MAX_MAZE_SIZE, MIN_MAZE_SIZE

T = TypeVar("T")
LEVELS = [{"width": size, "height": size}
          for size in (16, 20, 22, 22, 24, 24, 26, 26, 28, 30)]
MIN_LEVELS = 10
MAX_CONFIG_BYTES = 1_000_000


class ConfigError(Exception):
    """The configuration file cannot be read as a JSON object."""


@dataclass
class Config:
    """Validated game parameters; each instance owns its level list."""

    highscore_filename: str = "highscores.json"
    lives: int = 3
    pacgum: int = 0
    points_per_pacgum: int = 10
    points_per_super_pacgum: int = 50
    points_per_ghost: int = 200
    seed: int = 42
    level_max_time: int = 90
    power_time: float = 8.0
    ghost_respawn_time: float = 5.0
    cheat_mode: bool = False
    level: list[dict[str, int]] = field(
        default_factory=lambda: [item.copy() for item in LEVELS])


KNOWN_KEYS = {item.name for item in fields(Config)}
_MISSING = object()


def strip_comments(text: str) -> str:
    """Replace #, // and /* */ comments with spaces, preserving strings.

    Preserved newlines keep JSON error line numbers accurate. Backslashes
    inside strings escape exactly the following character.
    """
    result: list[str] = []
    i = 0
    quoted = False
    while i < len(text):
        char = text[i]
        if quoted:
            result.append(char)
            i += 1
            if char == "\\" and i < len(text):
                result.append(text[i])
                i += 1
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
            result.append(char)
            i += 1
        elif char == "#" or text.startswith("//", i):
            while i < len(text) and text[i] != "\n":
                result.append(" ")
                i += 1
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end == -1:
                raise ConfigError("unterminated /* comment")
            result.extend("\n" if c == "\n" else " "
                          for c in text[i:end + 2])
            i = end + 2
        else:
            result.append(char)
            i += 1
    return "".join(result)


class ConfigReader:
    """Validate fields and collect readable fallback messages."""

    def __init__(self, data: dict[str, object]) -> None:
        """Keep the parsed object and an initially empty warning list."""
        self.data = data
        self.notes: list[str] = []

    def fallback(self, label: str, default: T) -> T:
        """Report a missing/invalid value and return its safe default."""
        self.notes.append(f"{label} missing or invalid; using {default!r}")
        return default

    def integer(self, source: dict[str, object], key: str, default: int,
                low: int, high: int, label: str | None = None) -> int:
        """Read an integer in the inclusive bounds; otherwise use default."""
        value = source.get(key, _MISSING)
        if (isinstance(value, int) and not isinstance(value, bool)
                and low <= value <= high):
            return value
        return self.fallback(label or key, default)

    def real(self, key: str, default: float) -> float:
        """Read a finite duration between one and sixty seconds."""
        value = self.data.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            try:
                number = float(value)
                if math.isfinite(number) and 1.0 <= number <= 60.0:
                    return number
            except OverflowError:
                pass
        return self.fallback(key, default)

    def boolean(self, key: str, default: bool) -> bool:
        """Read a JSON boolean without accepting numbers or strings."""
        value = self.data.get(key)
        if isinstance(value, bool):
            return value
        return self.fallback(key, default)

    def text(self, key: str, default: str) -> str:
        """Read a nonempty path without control characters."""
        value = self.data.get(key)
        if (isinstance(value, str) and value.strip()
                and all(ord(c) >= 32 for c in value)):
            return value
        return self.fallback(key, default)

    def levels(self) -> list[dict[str, int]]:
        """Normalize sizes and keep between ten and MAX_LEVELS levels."""
        raw = self.data.get("level")
        if not isinstance(raw, list):
            return self.fallback("level", [v.copy() for v in LEVELS])
        if len(raw) > MAX_LEVELS:
            self.notes.append(f"level: keeping the first {MAX_LEVELS}")
        result: list[dict[str, int]] = []
        for index, item in enumerate(raw[:MAX_LEVELS]):
            default = LEVELS[min(index, len(LEVELS) - 1)]
            if not isinstance(item, dict):
                result.append(self.fallback(f"level[{index}]",
                                            default.copy()))
                continue
            result.append({
                key: self.integer(item, key, default[key],
                                  MIN_MAZE_SIZE, MAX_MAZE_SIZE,
                                  f"level[{index}].{key}")
                for key in ("width", "height")
            })
        if len(result) < MIN_LEVELS:
            self.notes.append("level: adding defaults to reach 10 levels")
            result.extend(v.copy() for v in LEVELS[len(result):])
        return result


def read_config(data: dict[str, object]) -> tuple[Config, list[str]]:
    """Return validated parameters and messages for every fallback."""
    default = Config()
    reader = ConfigReader(data)
    cfg = Config(
        highscore_filename=reader.text("highscore_filename",
                                       default.highscore_filename),
        level=reader.levels(),
        lives=reader.integer(data, "lives", default.lives, 1, MAX_LIVES),
        pacgum=reader.integer(data, "pacgum", default.pacgum, 0, 10**6),
        points_per_pacgum=reader.integer(
            data, "points_per_pacgum", default.points_per_pacgum, 0, 10**6),
        points_per_super_pacgum=reader.integer(
            data, "points_per_super_pacgum",
            default.points_per_super_pacgum, 0, 10**6),
        points_per_ghost=reader.integer(
            data, "points_per_ghost", default.points_per_ghost, 0, 10**6),
        seed=reader.integer(data, "seed", default.seed, 1, 2**31 - 1),
        level_max_time=reader.integer(
            data, "level_max_time", default.level_max_time, 10, 3600),
        power_time=reader.real("power_time", default.power_time),
        ghost_respawn_time=reader.real("ghost_respawn_time",
                                       default.ghost_respawn_time),
        cheat_mode=reader.boolean("cheat_mode", default.cheat_mode),
    )
    reader.notes.extend(f"unknown key {key!r} ignored" for key in data
                        if key not in KNOWN_KEYS)
    return cfg, reader.notes


def load_config(path: str) -> tuple[Config, list[str]]:
    """Load a bounded UTF-8 JSON file, or raise a readable ConfigError."""
    if not path.endswith(".json"):
        raise ConfigError("the configuration file must be a .json file")
    try:
        with open(path, encoding="utf-8") as handle:
            content = handle.read(MAX_CONFIG_BYTES + 1)
        if len(content) > MAX_CONFIG_BYTES:
            raise ConfigError("configuration is too large (limit 1 MB)")
        data = json.loads(strip_comments(content))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"invalid JSON at line {exc.lineno}, "
                          f"column {exc.colno}: {exc.msg}") from exc
    except (OSError, ValueError, RecursionError) as exc:
        raise ConfigError(f"cannot read configuration: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError("configuration must be a JSON object { ... }")
    return read_config(data)

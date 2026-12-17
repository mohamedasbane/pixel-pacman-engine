"""Persistent top 10 scores kept in a JSON file."""

import json
import sys
import os
import tempfile
from pathlib import Path

from .constants import DEFAULT_NAME, MAX_NAME, MAX_SCORES


class HighScores:
    """Top 10 scores kept in a JSON file; robust to any file error."""

    def __init__(self, path: str) -> None:
        """Remember the file path (nothing is read yet)."""
        self.path = path
        self.entries: list[tuple[str, int]] = []

    @staticmethod
    def clean_name(raw: str) -> str:
        """Keep letters, digits and spaces only, max MAX_NAME chars."""
        kept = "".join(c for c in raw
                       if c.isascii() and (c.isalnum() or c == " "))
        return kept[:MAX_NAME].strip()

    def load(self) -> None:
        """Read the file; ignore bad entries; never raise."""
        self.entries = []
        try:
            with open(self.path, encoding="utf-8") as handle:
                content = handle.read(1_000_001)
                if len(content) > 1_000_000:
                    raise ValueError("highscore file exceeds 1 MB")
                data = json.loads(content)
        except FileNotFoundError:
            return
        except (OSError, ValueError, RecursionError) as exc:
            print(f"Warning: cannot read {self.path} ({exc}); "
                  "starting with an empty list.", file=sys.stderr)
            return
        if not isinstance(data, list):
            print(f"Warning: {self.path} has an invalid format; ignored.",
                  file=sys.stderr)
            return
        for item in data:
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            score = item.get("score")
            if (isinstance(name, str) and isinstance(score, int)
                    and not isinstance(score, bool) and score >= 0):
                self.entries.append(
                    (self.clean_name(name) or DEFAULT_NAME, score))
        self.rank()

    def rank(self) -> None:
        """Sort from best to worst and keep only the top MAX_SCORES."""
        self.entries.sort(key=lambda e: e[1], reverse=True)
        del self.entries[MAX_SCORES:]

    def save(self) -> None:
        """Write the file; report a failure without crashing."""
        data = [{"name": n, "score": s} for n, s in self.entries]
        temporary: str | None = None
        try:
            destination = Path(self.path)
            with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", delete=False,
                    dir=destination.absolute().parent,
                    prefix=".pacman-scores-", suffix=".tmp") as handle:
                temporary = handle.name
                json.dump(data, handle, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, destination)
        except (OSError, ValueError) as exc:
            print(f"Warning: cannot save {self.path} ({exc}).",
                  file=sys.stderr)
        finally:
            if temporary is not None:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass

    def add(self, name: str, score: int) -> None:
        """Insert a score, keep the best MAX_SCORES, and save."""
        self.entries.append((self.clean_name(name) or DEFAULT_NAME,
                             max(0, score)))
        self.rank()
        self.save()

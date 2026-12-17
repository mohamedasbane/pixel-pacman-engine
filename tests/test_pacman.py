"""Unit and headless graphics smoke tests for Pac-Man."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from pacman.assets import Assets, Layout, build_maze_image  # noqa: E402
from pacman.config import (  # noqa: E402
    Config,
    ConfigError,
    load_config,
    strip_comments,
)
from pacman.entities import Ghost, Player, touches  # noqa: E402
from pacman.game import Game  # noqa: E402
from pacman.graphics import Renderer  # noqa: E402
from pacman.highscores import HighScores  # noqa: E402
from pacman.maze import (  # noqa: E402
    MazeError,
    check_maze,
    find_start,
    path_info,
    reachable_cells,
)


def make_open_maze(width: int, height: int) -> list[list[int]]:
    """Build a valid open grid with outer border walls only."""
    grid: list[list[int]] = []
    for y in range(height):
        row: list[int] = []
        for x in range(width):
            bits = 0
            if y == 0:
                bits |= 1
            if x == width - 1:
                bits |= 2
            if y == height - 1:
                bits |= 4
            if x == 0:
                bits |= 8
            row.append(bits)
        grid.append(row)
    return grid


class TestConfigAndHighScores(unittest.TestCase):
    """Tests for commented JSON config parsing and atomic highscores."""

    def test_strip_comments_preserves_strings(self) -> None:
        raw = (
            '{\n'
            '  // line comment\n'
            '  "highscore_filename": "a//b#c.json", # inline\n'
            '  /* block\n'
            '     comment */\n'
            '  "lives": 4\n'
            '}\n'
        )
        cleaned = strip_comments(raw)
        self.assertIn('"a//b#c.json"', cleaned)
        self.assertNotIn("block", cleaned)

    def test_load_config_validation_and_fallbacks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_file = Path(tmp) / "c.json"
            cfg_file.write_text(
                '{"lives": -5, "unknown_key": 1, "level": []}',
                encoding="utf-8",
            )
            cfg, notes = load_config(str(cfg_file))
            self.assertEqual(cfg.lives, 3)
            self.assertEqual(len(cfg.level), 10)
            self.assertTrue(any("lives" in n for n in notes))
            self.assertTrue(any("unknown_key" in n for n in notes))

            bad_ext = Path(tmp) / "c.txt"
            bad_ext.write_text("{}", encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_config(str(bad_ext))

    def test_highscores_ranking_and_atomic_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            score_path = Path(tmp) / "scores.json"
            hs = HighScores(str(score_path))
            for i in range(12):
                hs.add(f"P{i}!!!", i * 100)
            self.assertEqual(len(hs.entries), 10)
            self.assertEqual(hs.entries[0], ("P11", 1100))

            reloaded = HighScores(str(score_path))
            reloaded.load()
            self.assertEqual(reloaded.entries, hs.entries)


class TestMazeAndEntities(unittest.TestCase):
    """Tests for maze validation, BFS pathfinding, Player and Ghost."""

    def test_check_maze_detects_inconsistent_walls(self) -> None:
        maze = make_open_maze(5, 5)
        self.assertEqual(check_maze(maze, 5, 5), maze)
        maze[0][0] |= 2  # east wall without matching west wall on (1, 0)
        with self.assertRaises(MazeError):
            check_maze(maze, 5, 5)

    def test_find_start_and_bfs_path_info(self) -> None:
        maze = make_open_maze(15, 15)
        start = find_start(maze)
        self.assertEqual(start, (7, 7))
        self.assertEqual(len(reachable_cells(maze, start)), 225)
        step, dist = path_info(maze, (0, 0), (3, 0))
        self.assertEqual(step, "right")
        self.assertEqual(dist, 3)

    def test_player_gliding_turning_and_facing(self) -> None:
        maze = make_open_maze(5, 5)
        player = Player(2, 2)
        player.next_direction = "down"
        player.update(maze, player.move_delay)
        self.assertEqual(player.cell, (2, 3))
        self.assertEqual(player.facing, "down")

        # Mid-cell U-turn
        player.update(maze, player.move_delay * 0.4)
        player.next_direction = "up"
        player.update(maze, player.move_delay * 0.1)
        self.assertEqual(player.direction, "up")
        self.assertEqual(player.facing, "up")


class TestHeadlessGameplayAndGraphics(unittest.TestCase):
    """Headless SDL dummy-driver tests for Renderer, Assets, and Game."""

    def test_headless_game_loop_rotation_and_cheats(self) -> None:
        renderer = Renderer(1500, 956, "Pac-Man Test")
        try:
            assets = Assets(renderer)
            cfg = Config(
                lives=2,
                pacgum=5,
                level=[{"width": 15, "height": 15}] * 10,
            )
            fake_maze = make_open_maze(15, 15)
            with patch("pacman.game.generate_maze", return_value=fake_maze):
                game = Game(renderer, assets, cfg, cheat=True)

            # Verify directional sprites are built for all 4 directions
            self.assertEqual(
                set(game.sprites.icons.keys()),
                {"up", "down", "left", "right"},
            )
            self.assertEqual(game.total_pacgums, 5)

            # Verify pixel rotation & flip keep dimensions
            img = game.sprites.icon
            self.assertEqual(
                renderer.rotate_image(img, 1).width, img.height
            )
            self.assertEqual(
                renderer.flip_horizontal(img).width, img.width
            )

            # Exercise cheat actions & rendering
            game.cheat_action("f6")  # power-up
            self.assertGreater(game.power_left, 0.0)
            game.freeze = 0.0
            game.steer("right")
            game.update(0.16)
            game.draw()

            # Ghost touch & eat check
            ghost: Ghost = game.ghosts[0]
            ghost.wait = 0.0
            ghost.x, ghost.y = game.player.x, game.player.y
            ghost.progress = game.player.progress
            ghost.direction = game.player.direction
            self.assertTrue(touches(game.player, ghost))

            # Maze image builds cleanly
            lay = Layout(15, 15)
            built = build_maze_image(
                renderer, fake_maze, game.pacgums, game.supers, lay
            )
            self.assertEqual(built.width, lay.cell * 15)
        finally:
            renderer.close()


if __name__ == "__main__":
    unittest.main()

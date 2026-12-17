"""One play session: levels, lives, score, timer."""

import math
import random

from .constants import (
    BLACK, CENTER_X, CHEAT_FAST, CHEAT_TIME, Cell, GHOST_SIGHT,
    GHOST_START_WAIT, GHOST_WAIT_STEP, GREY, LOW_TIME, MAX_LIVES,
    MOVE_DELAY, ON_OFF, PLAY_H, READY_TIME, RED, RNG, SCARED_BLUE,
    SMALL_BANNER, WHITE, YELLOW,
)
from .config import Config
from .graphics import Image, Renderer
from .maze import corners, find_start, generate_maze, reachable_cells
from .entities import Ghost, Player, touches
from .assets import (
    Assets, Layout, banner_origin, build_maze_image, draw_dot, draw_super,
    ghost_sprite,
)


class Game:
    """One play session: all levels, with score and lives kept."""

    def __init__(self, renderer: Renderer, assets: Assets,
                 config: Config, cheat: bool = False) -> None:
        """Start level 1 (raises if its maze cannot be built)."""
        self.renderer = renderer
        self.assets = assets
        self.config = config
        self.level_index = 0
        self.score = 0
        self.lives = config.lives
        self.outcome: str | None = None  # 'won' or 'lost'
        self.error: str | None = None  # a later level could not be built
        self.cheat = cheat
        self.king = False  # cheat: ghosts cannot hurt the player
        self.ghosts_frozen = False  # cheat: ghosts do not move
        self.fast = False  # cheat: the player moves faster
        self.note = ""  # short message about the last cheat used
        self.note_time = 0.0
        self._power_bar = renderer.new_image(140, 14)
        self._power_bar_w = -1
        self.load_level(0)

    def load_level(self, index: int) -> None:
        """Build the maze, items and characters of level `index`."""
        spec = self.config.level[index]
        seed = self.config.seed if index == 0 else 0
        maze = generate_maze(spec["width"], spec["height"], seed)
        lay = Layout(spec["width"], spec["height"])
        start = find_start(maze)
        cells = reachable_cells(maze, start)
        cells.discard(start)
        supers = {c for c in corners(maze) if c in cells}
        cells -= supers  # corners hold a super-pacgum
        pacgums = self.limit_pacgums(cells, index)
        if not pacgums:
            raise ValueError("no pacgum can be placed in this maze")
        sprites = self.assets.sprites(lay.icon)
        self.maze = maze
        self.lay = lay
        self.sprites = sprites
        self.start = start
        self.pacgums = pacgums
        self.total_pacgums = len(pacgums)
        self.supers = supers
        self.maze_img = build_maze_image(self.renderer, maze, pacgums,
                                         supers, lay)
        self.player = self.new_player()
        self.ghosts = [
            Ghost(cx, cy, sprites.ghosts[i], self.ghost_wait(i),
                  GHOST_SIGHT[i])
            for i, (cx, cy) in enumerate(corners(maze))
        ]
        self.power_left = 0.0
        self.reset_timer()
        self.freeze = READY_TIME
        self.ready_text = f"LEVEL {index + 1}  GET READY!"

    def limit_pacgums(self, cells: set[Cell], index: int) -> set[Cell]:
        """Keep only `config.pacgum` pacgums (0 = all of them)."""
        wanted = self.config.pacgum
        if wanted <= 0 or wanted >= len(cells):
            return cells
        seed = self.config.seed
        rng = random.Random(seed + index) if seed > 0 else RNG
        return set(rng.sample(sorted(cells), wanted))

    @staticmethod
    def ghost_wait(index: int) -> float:
        """Seconds ghost number `index` waits in its corner."""
        return GHOST_START_WAIT + GHOST_WAIT_STEP * index

    def reset_timer(self) -> None:
        """Give the level its full time again."""
        self.time_left = float(self.config.level_max_time)

    def player_delay(self) -> float:
        """Seconds the player needs for one cell (less with the cheat)."""
        return MOVE_DELAY * (CHEAT_FAST if self.fast else 1.0)

    def new_player(self) -> Player:
        """A player on the start cell, at the current speed."""
        player = Player(*self.start)
        player.move_delay = self.player_delay()
        return player

    def say(self, text: str) -> None:
        """Show a short message in the cheat row of the HUD."""
        self.note = text
        self.note_time = 3.0

    def start_power(self) -> None:
        """Make every ghost that is on the maze edible."""
        self.power_left = self.config.power_time
        for ghost in self.ghosts:
            if not ghost.hidden:
                ghost.set_edible(True)

    def cheat_action(self, key: str) -> None:
        """Apply a cheat key ('f1' to 'f7'); ignored if cheats are off."""
        if (not self.cheat or self.outcome is not None
                or self.error is not None):
            return
        if key == "f1":
            self.king = not self.king
            self.say(f"Invincible {ON_OFF[self.king]}")
        elif key == "f2":
            self.say("Level skipped")
            self.finish_level()
        elif key == "f3":
            self.ghosts_frozen = not self.ghosts_frozen
            self.say(f"Ghosts frozen {ON_OFF[self.ghosts_frozen]}")
        elif key == "f4":
            self.lives = min(MAX_LIVES, self.lives + 1)
            self.say(f"Lives: {self.lives}")
        elif key == "f5":
            self.fast = not self.fast
            self.player.move_delay = self.player_delay()
            self.say(f"Fast player {ON_OFF[self.fast]}")
        elif key == "f6":
            self.start_power()
            self.say("Power-up")
        elif key == "f7":
            self.time_left = min(self.time_left, CHEAT_TIME)
            self.say("Timer set to 5 s")

    def steer(self, direction: str) -> None:
        """Queue a direction for the player."""
        self.player.next_direction = direction

    def lose_life(self, text: str, reset_time: bool = False) -> None:
        """Take a life; respawn in the middle or end the game."""
        self.lives -= 1
        if self.lives <= 0:
            self.outcome = "lost"
            return
        self.player = self.new_player()
        for i, ghost in enumerate(self.ghosts):
            ghost.reset(self.ghost_wait(i))
        self.power_left = 0.0
        self.freeze = READY_TIME
        self.ready_text = text
        if reset_time:
            self.reset_timer()

    def finish_level(self) -> None:
        """Go to the next level, or win if it was the last one."""
        if self.level_index + 1 >= len(self.config.level):
            self.outcome = "won"
            return
        self.level_index += 1
        try:
            self.load_level(self.level_index)
        except Exception as exc:  # the generator is third-party code
            self.error = f"level {self.level_index + 1} failed: {exc}"

    def eat_at(self, cell: Cell) -> None:
        """Eat the pacgum or super-pacgum in `cell`, if any."""
        r = self.renderer
        if cell in self.pacgums:
            self.pacgums.remove(cell)
            self.score += self.config.points_per_pacgum
            draw_dot(r, self.maze_img, cell, BLACK, self.lay)
        elif cell in self.supers:
            self.supers.remove(cell)
            self.score += self.config.points_per_super_pacgum
            draw_super(r, self.maze_img, cell, BLACK, self.lay)
            self.start_power()

    def update(self, dt: float) -> None:
        """Advance the game by dt seconds."""
        self.note_time = max(0.0, self.note_time - dt)
        if self.outcome is not None or self.error is not None:
            return
        if self.freeze > 0.0:
            self.freeze -= dt
            return
        self.time_left -= dt
        if self.time_left <= 0.0:
            self.lose_life("TIME UP!", reset_time=True)
            return
        self.player.update(self.maze, dt)
        self.eat_at(self.player.current_cell())
        if not self.pacgums:
            self.finish_level()
            return
        if self.power_left > 0.0:
            self.power_left -= dt
            if self.power_left <= 0.0:
                self.power_left = 0.0
                for ghost in self.ghosts:
                    ghost.set_edible(False)
        if not self.ghosts_frozen:
            for ghost in self.ghosts:
                hidden = ghost.hidden
                ghost.update(self.maze, dt, self.player.current_cell())
                if hidden and not ghost.hidden and self.power_left > 0:
                    ghost.set_edible(True)
        for ghost in self.ghosts:
            if ghost.hidden or not touches(self.player, ghost):
                continue
            if ghost.edible:
                ghost.eat(self.config.ghost_respawn_time)
                self.score += self.config.points_per_ghost
            elif not self.king:
                self.lose_life("GET READY!")
                return

    def place(self, img: Image, pos: tuple[float, float]) -> None:
        """Draw an image centered on a position given in cell units."""
        lay = self.lay
        x = lay.ox + round(pos[0] * lay.cell) + (lay.cell - img.width) // 2
        y = lay.oy + round(pos[1] * lay.cell) + (lay.cell - img.height) // 2
        self.renderer.draw_image(img, x, y)

    def draw_cheat_row(self) -> None:
        """Second HUD row: cheat flags and the last cheat message."""
        r = self.renderer
        y = PLAY_H + 32
        r.draw_text("CHEAT", 10, y, RED)
        active = self.king or self.ghosts_frozen or self.fast
        r.draw_text(f"king:{ON_OFF[self.king]} freeze:"
                    f"{ON_OFF[self.ghosts_frozen]} fast:{ON_OFF[self.fast]}",
                    75, y, YELLOW if active else GREY)
        if self.note_time > 0.0:
            r.draw_text(self.note, 680, y, WHITE)

    def draw(self) -> None:
        """Draw the maze, characters and HUD."""
        r = self.renderer
        a = self.assets
        r.clear(BLACK)
        r.draw_image(self.maze_img, self.lay.ox, self.lay.oy)
        player_img = self.sprites.icons.get(
            self.player.facing, self.sprites.icon
        )
        self.place(player_img, self.player.position())
        for ghost in self.ghosts:
            if not ghost.hidden:
                sprite = ghost_sprite(ghost, self.sprites.scared,
                                      self.power_left)
                self.place(sprite, ghost.position())
        hud_y = PLAY_H + 6
        r.draw_text(f"Score: {self.score}", 10, hud_y, WHITE)
        r.draw_text("Lives:", 230, hud_y, WHITE)
        shown_icons = min(self.lives, 5)
        for i in range(shown_icons):
            r.draw_image(a.hud_icon, 310 + i * 26, hud_y + 1)
        if self.lives > 5:
            r.draw_text(f"+{self.lives - 5}", 310 + 5 * 26 + 4, hud_y, YELLOW)
        r.draw_text(f"Level {self.level_index + 1}/"
                    f"{len(self.config.level)}", 500, hud_y, WHITE)
        r.draw_text(f"Dots: {len(self.pacgums)}/{self.total_pacgums}",
                    690, hud_y, YELLOW)
        seconds = max(0, math.ceil(self.time_left))
        r.draw_text(f"Time: {seconds}s", 920, hud_y,
                    RED if seconds <= LOW_TIME else WHITE)
        if self.power_left > 0.0:
            r.draw_text(f"Power: {self.power_left:.1f}s", 1110, hud_y,
                        SCARED_BLUE)
            ratio = min(
                1.0, self.power_left / max(0.1, self.config.power_time)
            )
            fill_w = int(136 * ratio)
            if fill_w != self._power_bar_w:
                r.fill_rect(self._power_bar, 0, 0, 140, 14, GREY)
                r.fill_rect(self._power_bar, 2, 2, 136, 10, BLACK)
                if fill_w > 0:
                    r.fill_rect(
                        self._power_bar, 2, 2, fill_w, 10, SCARED_BLUE
                    )
                self._power_bar_w = fill_w
            r.draw_image(self._power_bar, 1280, hud_y + 5)
        if self.cheat:
            self.draw_cheat_row()
        if self.freeze > 0.0 and self.outcome is None:
            x, y = banner_origin(SMALL_BANNER)
            r.draw_image(a.small_banner, x, y)
            r.draw_text_centered(self.ready_text, CENTER_X, y + 13, YELLOW)

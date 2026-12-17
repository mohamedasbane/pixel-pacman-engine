"""Moving characters: the player and the four ghosts."""

import math

from .constants import (
    Cell, DIRECTIONS, GHOST_LOSE_SIGHT, GHOST_MOVE_DELAY,
    GHOST_SCARED_DELAY, MOVE_DELAY, OPPOSITE, RNG, TOUCH_DISTANCE,
)
from .graphics import Image
from .maze import can_move, next_cell, open_directions, path_info


class Mover:
    """Anything that glides from cell to cell (player and ghosts).

    (x, y) is the cell being left. `progress` (0.0 to 1.0) is how far the
    mover has travelled toward the next cell in `direction`.
    """

    def __init__(self, x: int, y: int, move_delay: float) -> None:
        """Place the mover on a cell."""
        self.x = x
        self.y = y
        self.move_delay = move_delay
        self.direction: str | None = None
        self.progress = 0.0

    @property
    def cell(self) -> Cell:
        """The cell being left (the one the mover is on, or leaving)."""
        return self.x, self.y

    def choose_direction(self, maze: list[list[int]]) -> None:
        """Pick `self.direction` at a cell center (set by subclasses)."""
        raise NotImplementedError

    def advance(self, maze: list[list[int]], dt: float) -> None:
        """Advance the glide by dt seconds, cell after cell if needed."""
        remaining = dt / self.move_delay
        while remaining > 0.0:
            if self.progress == 0.0:
                self.choose_direction(maze)
            direction = self.direction
            if direction is None:
                return
            left_in_cell = 1.0 - self.progress
            if remaining >= left_in_cell:
                remaining -= left_in_cell
                self.x, self.y = next_cell(self.cell, direction)
                self.progress = 0.0
            else:
                self.progress += remaining
                remaining = 0.0

    def reverse(self) -> None:
        """Turn around in the middle of a cell."""
        if self.direction is None:
            return
        self.x, self.y = next_cell(self.cell, self.direction)
        self.direction = OPPOSITE[self.direction]
        self.progress = 1.0 - self.progress

    def current_cell(self) -> Cell:
        """Return the cell the mover is closest to."""
        if self.direction and self.progress >= 0.5:
            return next_cell(self.cell, self.direction)
        return self.cell

    def position(self) -> tuple[float, float]:
        """Position in cell units, in between cells while gliding."""
        fx = float(self.x)
        fy = float(self.y)
        if self.direction:
            dx, dy, _ = DIRECTIONS[self.direction]
            fx += dx * self.progress
            fy += dy * self.progress
        return fx, fy


class Player(Mover):
    """Pac-Man: glides until a wall stops it, turns when asked."""

    def __init__(self, x: int, y: int) -> None:
        """Place the player on a cell."""
        super().__init__(x, y, MOVE_DELAY)
        self.next_direction: str | None = None
        self.facing: str = "right"

    def choose_direction(self, maze: list[list[int]]) -> None:
        """At a cell center: take the queued turn if open, else go on."""
        if (self.next_direction
                and can_move(maze, self.x, self.y, self.next_direction)):
            self.direction = self.next_direction
            self.next_direction = None
        if self.direction and not can_move(maze, self.x, self.y,
                                           self.direction):
            self.direction = None  # wall ahead: stop
        if self.direction is not None:
            self.facing = self.direction

    def update(self, maze: list[list[int]], dt: float) -> None:
        """Handle a mid-cell U-turn, then glide."""
        if (self.direction and self.progress > 0.0
                and self.next_direction == OPPOSITE[self.direction]):
            self.reverse()
            self.next_direction = None
            if self.direction is not None:
                self.facing = self.direction
        self.advance(maze, dt)


class Ghost(Mover):
    """A ghost: wanders, chases when Pac-Man is near, flees when edible."""

    wait: float  # seconds left before it may leave its corner
    chasing: bool
    edible: bool
    respawn_wait: float  # seconds left hidden after being eaten

    def __init__(self, x: int, y: int, image: Image,
                 wait: float, sight: int) -> None:
        """Place the ghost on its home corner.

        `wait` is the delay before it starts moving and `sight` the path
        distance (in cells) at which it notices the player.
        """
        super().__init__(x, y, GHOST_MOVE_DELAY)
        self.home: Cell = (x, y)
        self.image = image
        self.sight = sight
        self.target: Cell = (x, y)
        self.reset(wait)

    @property
    def hidden(self) -> bool:
        """True while an eaten ghost waits to respawn."""
        return self.respawn_wait > 0.0

    def reset(self, wait: float) -> None:
        """Back to the corner, calm, waiting `wait` seconds to leave."""
        self.x, self.y = self.home
        self.direction = None
        self.progress = 0.0
        self.wait = wait
        self.chasing = False
        self.edible = False
        self.respawn_wait = 0.0
        self.move_delay = GHOST_MOVE_DELAY

    def set_edible(self, edible: bool) -> None:
        """Start or stop the edible (scared) state."""
        was_edible = self.edible
        self.edible = edible
        self.move_delay = GHOST_SCARED_DELAY if edible else GHOST_MOVE_DELAY
        self.chasing = False
        if edible and not was_edible and self.progress > 0.0:
            self.reverse()  # scared ghosts turn around

    def eat(self, respawn_time: float) -> None:
        """The player ate this ghost: send it home and hide it."""
        self.reset(0.0)
        self.respawn_wait = respawn_time

    def forward_options(self, options: list[str]) -> list[str]:
        """The options without the U-turn, unless it is the only way."""
        if self.direction and len(options) > 1:
            back = OPPOSITE[self.direction]
            return [d for d in options if d != back]
        return options

    def wander(self, options: list[str]) -> None:
        """Pick a random direction, avoiding a U-turn when possible."""
        self.direction = RNG.choice(self.forward_options(options))

    def flee(self, maze: list[list[int]], options: list[str]) -> None:
        """Take the direction that ends farthest from the player."""
        def distance(name: str) -> float:
            """Shortest-path distance from a candidate cell to the player."""
            _, dist = path_info(maze, next_cell(self.cell, name), self.target)
            return math.inf if dist is None else dist

        choices = options
        self.direction = max(RNG.sample(choices, len(choices)),
                             key=distance)

    def choose_direction(self, maze: list[list[int]]) -> None:
        """At a cell center: flee, chase or wander."""
        options = open_directions(maze, self.cell)
        if not options:
            self.direction = None
            return
        step, dist = path_info(maze, self.cell, self.target)
        if self.edible:
            self.flee(maze, options)
            return
        if dist is None:
            self.chasing = False
        else:
            limit = self.sight
            if self.chasing:
                limit += GHOST_LOSE_SIGHT
            self.chasing = dist <= limit
        if self.chasing:
            self.direction = step
        else:
            self.wander(options)

    def update(self, maze: list[list[int]], dt: float,
               target: Cell) -> None:
        """Handle respawn and start delays, then move."""
        if self.respawn_wait > 0.0:
            self.respawn_wait = max(0.0, self.respawn_wait - dt)
            return
        if self.wait > 0.0:
            self.wait -= dt
            return
        self.target = target
        self.advance(maze, dt)


def touches(player: Player, ghost: Ghost) -> bool:
    """Return True if the ghost and the player are in contact."""
    px, py = player.position()
    gx, gy = ghost.position()
    return (px - gx) ** 2 + (py - gy) ** 2 < TOUCH_DISTANCE ** 2

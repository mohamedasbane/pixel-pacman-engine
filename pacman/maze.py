"""Maze: adapter for the A-Maze-ing package and path finding."""

from collections import deque

from .constants import Cell, DIRECTIONS


class MazeError(Exception):
    """The maze could not be generated or cannot be used."""


def generate_maze(width: int, height: int, seed: int) -> list[list[int]]:
    """Ask the assigned A-Maze-ing package for a maze (PERFECT=False).

    `seed` > 0 gives the same maze every time, 0 gives a random one.
    Raises MazeError with a readable message if the package is missing
    or fails. The maze is used as the package returns it.
    """
    try:
        from mazegenerator import MazeGenerator
    except ImportError as exc:
        raise MazeError("the A-Maze-ing package is not installed") from exc
    try:
        maze: list[list[int]] = MazeGenerator(
            size=(width, height), perfect=False, seed=seed).maze
    except Exception as exc:  # third-party code: anything can happen
        raise MazeError(f"the generator failed: {exc}") from exc
    return check_maze(maze, width, height)


def next_cell(cell: Cell, direction: str) -> Cell:
    """The cell reached by one step in `direction` (walls not checked)."""
    dx, dy, _ = DIRECTIONS[direction]
    return cell[0] + dx, cell[1] + dy


def can_move(maze: list[list[int]], x: int, y: int, action: str) -> bool:
    """Return True if there is no wall and no border in that direction."""
    nx, ny = next_cell((x, y), action)
    return (0 <= ny < len(maze) and 0 <= nx < len(maze[0])
            and (maze[y][x] & DIRECTIONS[action][2]) == 0)


def open_directions(maze: list[list[int]], cell: Cell) -> list[str]:
    """Return the directions in which a move from `cell` is possible."""
    return [d for d in DIRECTIONS if can_move(maze, cell[0], cell[1], d)]


def corners(maze: list[list[int]]) -> list[Cell]:
    """Return the four corner cells of the maze."""
    w, h = len(maze[0]), len(maze)
    return [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]


def reachable_cells(maze: list[list[int]], start: Cell) -> set[Cell]:
    """Return every cell the player can reach from start (BFS)."""
    seen: set[Cell] = {start}
    queue: deque[Cell] = deque([start])
    while queue:
        cell = queue.popleft()
        for name in open_directions(maze, cell):
            nxt = next_cell(cell, name)
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def find_start(maze: list[list[int]]) -> Cell:
    """Pick the start cell: the open cell nearest to the maze center.
    Only cells of the largest connected open area are considered, so the
    player never starts inside the closed "42" pattern or in an isolated
    pocket. Raises ValueError if the maze has no usable area.
    """
    w, h = len(maze[0]), len(maze)
    remaining = {(x, y) for y in range(h) for x in range(w)
                 if maze[y][x] != 15}
    largest: set[Cell] = set()
    while remaining:
        component = reachable_cells(maze, min(remaining))
        remaining -= component
        if len(component) > len(largest):
            largest = component
    if not largest or not set(corners(maze)) <= largest:
        raise MazeError("the four corners must share a usable corridor area")
    cx, cy = (w - 1) / 2, (h - 1) / 2
    return min(largest, key=lambda c: (
        (c[0] - cx) ** 2 + (c[1] - cy) ** 2, c[1], c[0]))


def path_info(maze: list[list[int]], start: Cell,
              goal: Cell) -> tuple[str | None, int | None]:
    """Return (first direction, length) of a shortest path (BFS).
    The direction is None if start is the goal. The length is None if
    the goal cannot be reached.
    """
    if start == goal:
        return None, 0
    seen: set[Cell] = {start}
    queue: deque[tuple[Cell, str | None, int]] = deque([(start, None, 0)])
    while queue:
        cell, first, dist = queue.popleft()
        for name in open_directions(maze, cell):
            nxt = next_cell(cell, name)
            if nxt in seen:
                continue
            seen.add(nxt)
            step = first if first is not None else name
            if nxt == goal:
                return step, dist + 1
            queue.append((nxt, step, dist + 1))
    return None, None


def check_maze(value: object, width: int,
               height: int) -> list[list[int]]:
    """Validate the assigned output without carving or modifying walls.

    Open border exits are allowed in the data; can_move enforces bounds.
    Adjacent cells must agree about their shared wall.
    """
    if not isinstance(value, list) or len(value) != height:
        raise MazeError("generator returned an invalid maze height")
    maze: list[list[int]] = []
    for row in value:
        if not isinstance(row, list) or len(row) != width:
            raise MazeError("generator returned an invalid maze row")
        checked: list[int] = []
        for cell in row:
            if (not isinstance(cell, int) or isinstance(cell, bool)
                    or not 0 <= cell <= 15):
                raise MazeError("maze cells must be integers from 0 to 15")
            checked.append(cell)
        maze.append(checked)
    for y in range(height):
        for x in range(width):
            if (x + 1 < width and bool(maze[y][x] & 2)
                    != bool(maze[y][x + 1] & 8)):
                raise MazeError("neighboring east/west walls disagree")
            if (y + 1 < height and bool(maze[y][x] & 4)
                    != bool(maze[y + 1][x] & 1)):
                raise MazeError("neighboring north/south walls disagree")
    return maze

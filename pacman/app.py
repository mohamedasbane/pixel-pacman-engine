"""Screens, menus, game flow and the command line entry point."""

import sys
import time
from pathlib import Path
from .config import Config, ConfigError, load_config
from .graphics import GraphicsError, InputHandler, Renderer, typed_char
from .highscores import HighScores
from .assets import Assets, banner_origin
from .game import Game
from .constants import (
    BACK_HINT, BIG_BANNER, BLACK, CENTER_X, CHEAT_KEYS, Color, DIRECTIONS,
    GREY, MAX_NAME, MAX_SCORES, MENU_ITEMS, ON_OFF, PAUSE_ITEMS, RED,
    SCREEN_H, SCREEN_W, USAGE, WASD, WHITE, YELLOW,
)


def instruction_lines(config: Config,
                      cheat: bool = False) -> list[tuple[str, Color]]:
    """The text of the Instructions screen, using the current config."""
    lines = [
        ("CONTROLS", YELLOW),
        ("Arrow keys or WASD: move", WHITE),
        ("Esc: pause the game", WHITE),
        ("", WHITE),
        ("RULES", YELLOW),
        ("Eat every pacgum to clear the level.", WHITE),
        (f"You have {config.lives} lives. A ghost takes one.", WHITE),
        (f"Each level lasts {config.level_max_time} s.", WHITE),
        (f"Big dots make ghosts edible for {config.power_time:.0f} s.",
         WHITE),
        (f"Eating a ghost gives {config.points_per_ghost} points.", WHITE),
    ]
    if cheat:
        lines += [
            ("", WHITE),
            ("CHEAT KEYS (cheat mode is on)", RED),
            ("F1 invincible      F2 skip the level", WHITE),
            ("F3 freeze ghosts   F4 extra life", WHITE),
            ("F5 faster player   F6 power-up", WHITE),
            ("F7 timer to 5 seconds", WHITE),
        ]
    return lines


class App:
    """Screens and flow: menu, game, pause, name entry, highscores."""

    def __init__(self, renderer: Renderer, inputs: InputHandler,
                 assets: Assets, scores: HighScores,
                 config: Config) -> None:
        """Start on the main menu."""
        self.renderer = renderer
        self.inputs = inputs
        self.assets = assets
        self.scores = scores
        self.config = config
        self.cheat = config.cheat_mode
        self.state = "menu"
        self.index = 0
        self.message = ""
        self.game: Game | None = None
        self.name = ""
        self.running = True

    def run(self) -> None:
        """Main loop: input, update, draw."""
        last = time.perf_counter()
        while self.running:
            now = time.perf_counter()
            dt = min(now - last, 0.1)
            last = now
            actions = self.inputs.poll()
            if "quit" in actions:
                break
            for action in actions:
                self.handle(action)
            if self.state == "playing" and self.game is not None:
                self.game.update(dt)
                if self.game.error is not None:
                    self.message = self.game.error[:56]
                    self.leave_game()
                elif self.game.outcome is not None:
                    self.state = "name_entry"
                    self.name = ""
            self.draw()
            self.renderer.present()
            time.sleep(0.016)

    # ---- input -------------------------------------------------------

    def handle(self, action: str) -> None:
        """Send one action to the handler of the current screen."""
        if self.state == "menu":
            self.handle_menu(action)
        elif self.state in ("highscores", "instructions"):
            if action in ("enter", "escape"):
                self.state = "menu"
        elif self.state == "playing":
            self.handle_playing(action)
        elif self.state == "paused":
            self.handle_paused(action)
        elif self.state == "name_entry":
            self.handle_name(action)

    def move_index(self, action: str, count: int) -> None:
        """Move the menu selection with the up and down keys."""
        if action == "up":
            self.index = (self.index - 1) % count
        elif action == "down":
            self.index = (self.index + 1) % count

    def handle_menu(self, action: str) -> None:
        """Main menu: choose an item, or toggle the cheat mode (C)."""
        if (typed_char(action) or "").lower() == "c":
            self.cheat = not self.cheat
            return
        self.move_index(action, len(MENU_ITEMS))
        if action != "enter":
            return
        if self.index == 0:
            self.start_game()
        elif self.index == 1:
            self.state = "highscores"
        elif self.index == 2:
            self.state = "instructions"
        else:
            self.running = False

    def start_game(self) -> None:
        """Build level 1 and begin; show an error instead of crashing."""
        self.message = ""
        try:
            game = Game(self.renderer, self.assets, self.config,
                        self.cheat)
        except Exception as exc:  # the generator is third-party code
            self.message = f"Cannot start the game: {exc}"[:56]
            return
        self.game = game
        self.state = "playing"

    def handle_playing(self, action: str) -> None:
        """During the game: steer or pause."""
        if self.game is None:
            return
        letter = (typed_char(action) or "").lower()
        if action == "escape":
            self.state = "paused"
            self.index = 0
        elif action in DIRECTIONS:
            self.game.steer(action)
        elif action in CHEAT_KEYS:
            self.game.cheat_action(action)
        elif letter in WASD:
            self.game.steer(WASD[letter])

    def handle_paused(self, action: str) -> None:
        """Pause menu: resume or go back to the main menu."""
        self.move_index(action, len(PAUSE_ITEMS))
        if action == "escape":
            self.state = "playing"
        elif action == "enter":
            if self.index == 0:
                self.state = "playing"
            else:
                self.leave_game()

    def handle_name(self, action: str) -> None:
        """Name entry after the game ends (win or lose)."""
        if action == "backspace":
            self.name = self.name[:-1]
        elif action.startswith("char:"):
            char = action[5:]
            if (len(self.name) < MAX_NAME
                    and len(char) == 1 and char.isascii()
                    and (char.isalnum() or char == " ")):
                self.name += char
        elif action == "enter":
            if self.game is not None:
                self.scores.add(self.name, self.game.score)
            self.leave_game()
        elif action == "escape":
            self.leave_game()

    def leave_game(self) -> None:
        """Return to the main menu."""
        self.game = None
        self.state = "menu"
        self.index = 0

    # ---- drawing -----------------------------------------------------

    def draw(self) -> None:
        """Draw the current screen."""
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "highscores":
            self.draw_highscores()
        elif self.state == "instructions":
            self.draw_instructions()
        elif self.game is not None:
            self.game.draw()
            if self.state == "paused":
                self.draw_pause()
            elif self.state == "name_entry":
                self.draw_name_entry(self.game)

    def draw_choices(self, items: list[str], top: int, step: int) -> None:
        """Draw a centered vertical menu, the chosen item highlighted."""
        for i, item in enumerate(items):
            selected = i == self.index
            self.renderer.draw_text_centered(
                f"> {item} <" if selected else item, CENTER_X,
                top + i * step, YELLOW if selected else WHITE)

    def draw_scores(self, count: int, top: int, step: int) -> None:
        """Draw the best `count` scores, or a message if there is none."""
        r = self.renderer
        if not self.scores.entries:
            r.draw_text_centered("No scores yet", CENTER_X, top, GREY)
        for i, (name, score) in enumerate(self.scores.entries[:count]):
            r.draw_text_centered(f"{i + 1}. {name} - {score} pts", CENTER_X,
                                 top + i * step, WHITE)

    def draw_hint(self, text: str, y: int = SCREEN_H - 30) -> None:
        """Draw a small grey line of help."""
        self.renderer.draw_text_centered(text, CENTER_X, y, GREY)

    def draw_menu(self) -> None:
        """Title, menu items, and the best scores."""
        r = self.renderer
        r.clear(BLACK)
        r.draw_image(self.assets.title,
                     CENTER_X - self.assets.title.width // 2, 50)
        self.draw_choices(MENU_ITEMS, 190, 38)
        if self.message:
            r.draw_text_centered(self.message, CENTER_X, 360, RED)
        r.draw_text_centered("Highscores", CENTER_X, 410, YELLOW)
        self.draw_scores(3, 442, 28)
        r.draw_text_centered(f"Cheat mode: {ON_OFF[self.cheat]}  (press C)",
                             CENTER_X, SCREEN_H - 60,
                             RED if self.cheat else GREY)
        self.draw_hint("Up / Down + Enter")

    def draw_highscores(self) -> None:
        """The top 10 list."""
        self.renderer.clear(BLACK)
        self.renderer.draw_text_centered("TOP 10 HIGHSCORES", CENTER_X, 50,
                                         YELLOW)
        self.draw_scores(MAX_SCORES, 110, 34)
        self.draw_hint(BACK_HINT)

    def draw_instructions(self) -> None:
        """Controls and rules."""
        r = self.renderer
        r.clear(BLACK)
        r.draw_text_centered("INSTRUCTIONS", CENTER_X, 50, YELLOW)
        for i, (line, color) in enumerate(
                instruction_lines(self.config, self.cheat)):
            r.draw_text(line, 70, 110 + i * 28, color)
        self.draw_hint(BACK_HINT)

    def draw_box(self) -> int:
        """Draw the big message box; return the y of its top edge."""
        x, y = banner_origin(BIG_BANNER)
        self.renderer.draw_image(self.assets.big_banner, x, y)
        return y

    def draw_pause(self) -> None:
        """Pause menu over the frozen game."""
        top = self.draw_box()
        self.renderer.draw_text_centered("PAUSED", CENTER_X, top + 14,
                                         YELLOW)
        self.draw_choices(PAUSE_ITEMS, top + 52, 30)

    def draw_name_entry(self, game: Game) -> None:
        """Game over / victory screen with name entry."""
        r = self.renderer
        top = self.draw_box()
        won = game.outcome == "won"
        r.draw_text_centered("CONGRATULATIONS!" if won else "GAME OVER",
                             CENTER_X, top + 12, YELLOW if won else RED)
        r.draw_text_centered(f"Final score: {game.score}", CENTER_X,
                             top + 40, WHITE)
        r.draw_text_centered(f"Name: {self.name}_", CENTER_X, top + 70,
                             YELLOW)
        self.draw_hint("Enter: save   Esc: skip", top + 100)


def fail(message: str) -> int:
    """Print an error on the standard error output; return the status 1."""
    print(f"Error: {message}", file=sys.stderr)
    return 1


def main(data: list[str] | None = None) -> int:
    """Check the arguments and the config, then run the game.
    Returns the exit status: 0 normal, 1 a problem was reported,
    2 wrong command line. Nothing here ever prints a traceback.
    """
    args = sys.argv[1:] if data is None else data
    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    path = args[0]
    try:
        config, notes = load_config(path)
    except ConfigError as exc:
        return fail(str(exc))
    for note in notes:
        print(f"Config: {note}", file=sys.stderr)
    try:
        renderer = Renderer(SCREEN_W, SCREEN_H, "Pac-Man")
    except GraphicsError as exc:
        return fail(str(exc))
    status = 0
    try:
        assets = Assets(renderer)
        # a relative highscore file lives next to the configuration file
        folder = Path(path).absolute().parent
        scores = HighScores(str(folder / config.highscore_filename))
        scores.load()
        App(renderer, InputHandler(), assets, scores, config).run()
    except KeyboardInterrupt:
        pass
    except GraphicsError as exc:
        status = fail(str(exc))
    except Exception as exc:  # last safety net: no traceback for players
        status = fail(f"unexpected problem ({type(exc).__name__}: {exc})")
    finally:
        renderer.close()
    return status

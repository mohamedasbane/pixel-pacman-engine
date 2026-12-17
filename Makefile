PYTHON ?= python3
CONFIG ?= config.json
MAZE_PACKAGE ?= mazegenerator-2.1.0-py3-none-any.whl

.PHONY: install run debug clean lint lint-strict test package

install:
	$(PYTHON) -m pip install "$(MAZE_PACKAGE)"
	$(PYTHON) -m pip install -e '.[dev]'

run:
	$(PYTHON) pac-man.py "$(CONFIG)"

debug:
	$(PYTHON) -m pdb pac-man.py "$(CONFIG)"

test:
	SDL_VIDEODRIVER=dummy $(PYTHON) -m unittest discover -s tests -v

clean:
	find pacman tests -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
	rm -rf __pycache__ .mypy_cache .pytest_cache build dist *.egg-info

lint:
	$(PYTHON) -m flake8 pacman tests pac-man.py package.py
	$(PYTHON) -m mypy pacman tests pac-man.py package.py --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	$(PYTHON) -m flake8 pacman tests pac-man.py package.py
	$(PYTHON) -m mypy pacman tests pac-man.py package.py --strict --ignore-missing-imports

package:
	$(PYTHON) package.py

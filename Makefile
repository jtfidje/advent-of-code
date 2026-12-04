.PHONY: clean lint format sync readme stars test test-all example

sync:
	uv sync --all-packages

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete

lint:
	uv run ruff check src puzzles tests conftest.py
	uv run ty check src puzzles conftest.py

format:
	uv run ruff format src puzzles tests conftest.py
	uv run ruff check --fix src puzzles tests conftest.py

# Shared utils tests and every puzzle's example tests
test:
	uv run pytest

# Also every puzzle's real input, in parallel. Can be slow
test-all:
	uv run pytest --real-input -n auto

# Regenerate the puzzle overview in README.md from the puzzle READMEs and stars.json
readme:
	uv run python -m aoc_template.overview

# Refresh puzzles/stars.json from AoC (one request per year), then the overview
stars:
	uv run src/aoc_template/main.py --sync-stars

# Paste a new example for the puzzle you last saved a file in: make example PART=2
PART ?= 1
example:
	uv run src/aoc_template/main.py --example $(PART)

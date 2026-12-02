.PHONY: clean lint format sync readme

sync:
	uv sync --all-packages

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete

lint:
	uv run ruff check src puzzles
	uv run ty check src puzzles

format:
	uv run ruff format src puzzles
	uv run ruff check --fix src puzzles

# Regenerate the puzzle overview in README.md from each puzzle's README.rst
readme:
	uv run python -m aoc_template.overview

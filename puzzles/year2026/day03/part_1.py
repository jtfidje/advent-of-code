# flake8: noqa: F401

from pathlib import Path

from advent_of_code import utils
from puzzles.year2026.day03 import DATA_PATH


def solve(path: str | Path):
    data = utils.read_lines(path)  # noqa: F841
    result = 0

    grid = [list(line.strip()) for line in data]

    HEIGHT = len(grid)
    WIDTH = len(grid[0])

    for col_i in range(HEIGHT - 1):
        for row_i in range(WIDTH - 1):
            char = grid[col_i][row_i]
            if char != "#":
                continue

            for j in range(1, WIDTH - row_i):
                if col_i + j >= HEIGHT:
                    break

                if all(
                    (
                        grid[col_i][row_i + j] == "#",
                        grid[col_i + j][row_i] == "#",
                        grid[col_i + j][row_i + j] == "#",
                    )
                ):
                    result += 1

    return result


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    if answer is not None:
        print(f"Problem 1: {answer}")

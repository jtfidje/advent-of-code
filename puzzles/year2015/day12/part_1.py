# flake8: noqa: F401

from pathlib import Path

from advent_of_code import utils
from puzzles.year2015.day12 import DATA_PATH


def solve(path: str | Path):
    return sum(utils.read_numbers(path))


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    print(f"Problem 1: {answer}")

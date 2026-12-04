# flake8: noqa: F401

from pathlib import Path

from advent_of_code import utils
from puzzles.year2015.day01 import DATA_PATH


def solve(path: str | Path):
    data = utils.read_data(path)
    floor = 0
    for pos, char in enumerate(data, start=1):
        match char:
            case "(":
                floor += 1
            case ")":
                floor -= 1

        if floor == -1:
            return pos


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    if answer is not None:
        print(f"Problem 2: {answer}")

# flake8: noqa: F401
from collections import Counter
from pathlib import Path

from advent_of_code import utils
from puzzles.year2026.day01 import DATA_PATH


def solve(path: str | Path):
    data = utils.read_numbers(path)
    c = Counter(data)
    res = sorted(c.items(), key=lambda x: x[1])
    return res[0][0] * res[1][0] * res[2][0]


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    if answer is not None:
        print(f"Problem 2: {answer}")

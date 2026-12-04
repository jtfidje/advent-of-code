# flake8: noqa: F401

from pathlib import Path

from advent_of_code import utils
from puzzles.year2026.day02 import DATA_PATH


def solve(path: str | Path):
    data = list(utils.read_data(path))
    waypoints = list("roygbv")
    i = 0
    distance = 0
    while data:
        pos = data.pop(0)
        j = 1
        while True:
            k = (i + j) % len(waypoints)
            if waypoints[k] == pos:
                distance += j
                i = k
                break
            j += 1
    return distance


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    print(f"Problem 1: {answer}")

# flake8: noqa: F401

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from advent_of_code import utils
from puzzles.year2026.day02 import DATA_PATH


@dataclass
class Longest:
    char: str
    distance: int
    index: int


WAYPOINTS: list[str] = list("roygbv")


def find_longest(cur_i: int, data: list[str]) -> Longest:
    letters = set(data)
    longest: Longest | None = None

    for char in letters:
        j = 1
        while True:
            k = (cur_i + j) % len(WAYPOINTS)
            if WAYPOINTS[k] == char:
                x = Longest(char=char, distance=j, index=k)
                if longest is None:
                    longest = x
                else:
                    longest = max((longest, x), key=lambda a: a.distance)
                break
            j += 1

    return cast(Longest, longest)


def solve(path: str | Path):
    data = list(utils.read_data(path))
    i = 0
    distance = 0
    while data:
        longest = find_longest(cur_i=i, data=data)
        i = longest.index
        distance += longest.distance + (len(WAYPOINTS) * (data.count(longest.char) - 1))
        data = [d for d in data if d != longest.char]

    return distance


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    if answer is not None:
        print(f"Problem 2: {answer}")

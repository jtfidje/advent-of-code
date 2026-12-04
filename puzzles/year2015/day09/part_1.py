# flake8: noqa: F401
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Self

from advent_of_code import utils
from puzzles.year2015.day09 import DATA_PATH

distance_map: dict[str, dict[str, int]]


def worker(city: str, cost: int, visited: set[str]) -> float:
    best_cost = math.inf
    for dest in distance_map[city].keys():
        if dest in visited:
            continue

        new_visited = {dest, *visited}
        dest_cost = cost + distance_map[city][dest]

        if dest_cost > best_cost:
            continue

        new_cost = worker(city=dest, cost=dest_cost, visited=new_visited)

        best_cost = min(best_cost, new_cost)

    if best_cost == math.inf:
        return cost

    return best_cost


def solve(path: str | Path):
    global distance_map
    distance_map = defaultdict(dict)

    data = utils.read_lines(path)

    for line in data:
        match = re.search(r"(.+) to (.+) = (\d+)", line)
        assert match is not None
        x, y, d = match.groups()
        distance_map[x][y] = int(d)
        distance_map[y][x] = int(d)

    best_cost = math.inf

    for city in distance_map.keys():
        cost = worker(city=city, cost=0, visited={city})
        best_cost = min(best_cost, cost)

    return best_cost


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    print(f"Problem 1: {answer}")

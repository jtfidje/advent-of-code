from collections import defaultdict
from pathlib import Path

from advent_of_code import utils
from puzzles.year2026.day02 import DATA_PATH

type DistanceMap = dict[str, dict[str, int]]

COLORS = list("roygbv")


def _build_distance_map() -> DistanceMap:
    distance_map: DistanceMap = defaultdict(dict)

    for color in COLORS:
        i_color = COLORS.index(color)

        for target in COLORS:
            i_target = COLORS.index(target)

            if i_target > i_color:
                distance = i_target - i_color
            else:
                distance = len(COLORS) + i_target - i_color

            distance_map[color][target] = distance

    return distance_map


@utils.performance_timer
def solve_1(path: Path):
    data = list(utils.read_data(path))
    distance_map = _build_distance_map()
    position = "r"
    distance = 0

    while data:
        target = data.pop(0)
        distance += distance_map[position][target]
        position = target

    return distance


@utils.performance_timer
def solve_2(path: Path):
    data = list(utils.read_data(path))
    distance_map = _build_distance_map()

    position = "r"
    remaining_colors = set(data)
    total_distance = 0
    while data:
        possible_targets = [
            item
            for item in distance_map[position].items()
            if item[0] in remaining_colors
        ]

        target, distance = max(possible_targets, key=lambda x: x[1])
        total_distance += distance + (len(COLORS) * (data.count(target) - 1))

        data = [d for d in data if d != target]
        remaining_colors.remove(target)
        position = target

    return total_distance


if __name__ == "__main__":
    answer = solve_1(DATA_PATH / "input.txt")
    print(f"Problem 1: {answer}")
    print()
    answer = solve_2(DATA_PATH / "input.txt")
    print(f"Problem 2: {answer}")

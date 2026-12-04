from collections import Counter
from functools import reduce
from pathlib import Path

from advent_of_code import utils
from puzzles.year2026.day01 import DATA_PATH


def _sort_by_occurrence(id_list: list[int]) -> list[int]:
    return [
        item[0] for item in sorted(Counter(id_list).items(), key=lambda count: count[1])
    ]


@utils.performance_timer
def solve_1(path: Path):
    data = utils.read_numbers(path)
    id_list = _sort_by_occurrence(data)

    return reduce(
        lambda a, b: a * b,
        id_list[-3:],
        initial=1,
    )


@utils.performance_timer
def solve_2(path: Path):
    data = utils.read_numbers(path)
    id_list = _sort_by_occurrence(data)

    return reduce(lambda a, b: a * b, id_list[:3], initial=1)


if __name__ == "__main__":
    answer = solve_1(DATA_PATH / "input.txt")
    print(f"Problem 1: {answer}")
    print()
    answer = solve_2(DATA_PATH / "input.txt")
    print(f"Problem 2: {answer}")

# flake8: noqa: F401

from itertools import permutations
from pathlib import Path

from advent_of_code import utils
from puzzles.year2026.day04 import DATA_PATH


def check_solution(line: str, perm: str) -> int:
    for window in utils.sliding_window(
        array=line, window_size=len(perm), step=len(perm), include_remainder=True
    ):
        for x, y in zip(perm, window):
            if x == y or y == "?":
                continue

            break

        else:
            continue

        return 0

    return len(perm)


def worker(perm: str, line: str, unique_chars: set[str], n: int) -> int:
    if n:
        for char in unique_chars:
            res = worker(
                perm=perm + char, line=line, unique_chars=unique_chars, n=n - 1
            )
            if res:
                return res

        return 0

    return check_solution(line, perm)


def solve(path: str | Path):
    data = utils.read_lines(path)
    total = 0

    for line in data:
        unique_chars = set(line.replace("?", ""))
        num_unique = len(unique_chars)
        if num_unique <= 1:
            total += 1
            continue

        for i in range(num_unique, len(line) + 1):
            res = worker(perm="", line=line, unique_chars=unique_chars, n=i)

            if res:
                total += res
                break

    return total


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    if answer is not None:
        print(f"Problem 1: {answer}")

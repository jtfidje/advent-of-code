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


def worker(
    perm: str, line: str, unique_chars: set[str], start_constraint: str, n: int
) -> int:
    if n:
        for char in unique_chars:
            res = worker(
                perm=perm + char,
                line=line,
                unique_chars=unique_chars,
                start_constraint=start_constraint,
                n=n - 1,
            )

            if res:
                return res

        return 0

    if not perm.startswith(start_constraint):
        return 0

    return check_solution(line, perm)


def solve(path: str | Path):
    data = utils.read_lines(path)
    line = "".join(data)

    start_constraint = ""
    for char in line:
        if char == "?":
            break
        start_constraint += char

    unique_chars = set(line.replace("?", ""))
    num_unique = len(unique_chars)
    if num_unique <= 1:
        return 1

    for i in range(num_unique, len(line) + 1):
        res = worker(
            perm="",
            line=line,
            unique_chars=unique_chars,
            start_constraint=start_constraint,
            n=i,
        )

        if res:
            return res

    return 0


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    if answer is not None:
        print(f"Problem 2: {answer}")

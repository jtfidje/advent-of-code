from pathlib import Path

from advent_of_code import utils
from puzzles.year2025.day04 import DATA_PATH


def solve_1(path: str | Path):
    data = utils.read_lines(path)

    result = 0
    for x in range(len(data)):
        for y in range(len(data[0])):
            if data[x][y] != "@":
                continue

            box = utils.get_adjacent(
                x, y, data, include_corners=True, return_values=True
            )
            result += box.count("@") < 4

    return result


def solve_2(path: str | Path):
    data = [list(line) for line in utils.read_lines(path)]
    positions = set()
    for x, row in enumerate(data):
        for y, value in enumerate(row):
            if value == "@":
                positions.add((x, y))

    result = 0
    repeat = True
    while repeat:
        repeat = False
        for pos in list(positions):
            x, y = pos
            box = utils.get_adjacent(
                x, y, data, include_corners=True, return_values=True
            )

            if box.count("@") < 4:
                repeat = True
                data[x][y] = "."
                positions.remove((x, y))
                result += 1

    return result


if __name__ == "__main__":
    answer = solve_1(DATA_PATH / "input.txt")
    print(f"Problem 1: {answer}")

    answer = solve_2(DATA_PATH / "input.txt")
    print(f"Problem 2: {answer}")

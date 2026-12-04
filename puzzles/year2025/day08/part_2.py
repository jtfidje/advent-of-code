# flake8: noqa: F401
import math
from pathlib import Path
from typing import Self

from advent_of_code import utils
from puzzles.year2025.day08 import DATA_PATH


class Node:
    def __init__(self, id: int, point: tuple[int, ...]):
        self.id = id
        self.point = point


def solve(path: str | Path):
    data = utils.read_lines(path)

    nodes: dict[int, Node] = {
        i: Node(id=i, point=tuple(utils.parse_integers(line)))
        for i, line in enumerate(data)
    }

    distances: list[tuple[float, tuple[int, ...]]] = []
    for i, node in nodes.items():
        for other in list(nodes.values())[i + 1 :]:
            d = math.sqrt(
                ((node.point[0] - other.point[0]) ** 2)
                + ((node.point[1] - other.point[1]) ** 2)
                + ((node.point[2] - other.point[2]) ** 2)
            )

            distances.append((d, (node.id, other.id)))

    circuits: dict[int, set[int]] = {node.id: {node.id} for node in nodes.values()}
    for _, (xi, yi) in sorted(distances, key=lambda x: x[0]):
        new_c = set([*circuits[xi], *circuits[yi]])

        if len(new_c) == len(nodes):
            return nodes[xi].point[0] * nodes[yi].point[0]

        for i in new_c:
            circuits[i] = new_c

    return 0


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    if answer is not None:
        print(f"Problem 2: {answer}")

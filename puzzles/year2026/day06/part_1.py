# flake8: noqa: F401

from collections import defaultdict
from pathlib import Path
from typing import Self

from advent_of_code import utils
from puzzles.year2026.day06 import DATA_PATH


class Node:
    def __init__(self, name: str):
        self.name = name
        self.connections: set[Self] = set()

    def add_connection(self, node: Self):
        self.connections.add(node)
        node.connections.add(self)

    @property
    def num_connections(self) -> int:
        return len(self.connections)

    def __hash__(self) -> int:
        return hash(self.name)

    def __repr__(self) -> str:
        return self.name


def solve(path: str | Path):
    data = utils.read_lines(path)

    connections: dict[str, set[str]] = defaultdict(set)

    for line in data:
        source, line = line.split("-")
        destinations = line.split(",")
        for dest in destinations:
            connections[source].add(dest)
            connections[dest].add(source)

    node_map = {key: Node(name=key) for key in connections}
    for name, conns in connections.items():
        for conn_name in conns:
            node_map[name].add_connection(node_map[conn_name])

    current_layer: set[Node] = set()
    for node in node_map.values():
        if node.num_connections <= 3:
            current_layer.add(node)

    visited: set[Node] = set()
    while True:
        next_layer: set[Node] = set()
        for node in current_layer:
            for conn in node.connections:
                if conn in visited:
                    continue

                next_layer.add(conn)

        if not next_layer:
            return int(node.name)

        visited |= current_layer
        current_layer = next_layer


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    # answer = solve(DATA_PATH / "example_1_1.txt")
    if answer is not None:
        print(f"Problem 1: {answer}")

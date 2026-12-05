# flake8: noqa: F401

from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Self

from advent_of_code import utils
from puzzles.year2026.day05 import DATA_PATH


class Node:
    def __init__(self, btn: str, display: int, parent: Self | None = None):
        self.parent = parent
        self.btn = btn
        self.display = display

        self.depth = 1 if parent is None else parent.depth + 1


def solve(path: str | Path):
    data = utils.read_data(path)
    buttons = data.split(" ")
    buttons = {part[1:-1] for part in buttons}

    button_map: dict[str, Callable[[int], int]] = {}
    for btn in buttons:
        if btn == "oct":
            button_map[btn] = lambda a: int(oct(int(a))[2:])
        elif btn == "bksp":
            button_map[btn] = lambda a: int(str(a)[:-1] or 0)
        elif "->" in btn:
            button_map[btn] = partial(
                lambda a, b, c: int(str(c).replace(a, b)), *btn.split("->")
            )
        elif btn.startswith("/"):
            button_map[btn] = partial(lambda a, b: int(b / a), int(btn[1:]))
        elif btn.startswith("*"):
            button_map[btn] = partial(lambda a, b: b * a, int(btn[1:]))
        else:
            button_map[btn] = partial(lambda a, b: int(f"{b}{a}"), btn)

    displays: set[int] = set()
    seen: set[tuple[int, str]] = set()
    nodes: list[Node] = []
    for btn in buttons:
        func = button_map[btn]
        node = Node(btn=btn, display=func(0), parent=None)
        nodes.append(node)
        seen.add((0, btn))

    while nodes:
        node = nodes.pop()

        if len(str(node.display)) > 4:
            continue

        displays.add(node.display)

        for btn in buttons:
            x = (node.display, btn)
            if x in seen:
                continue

            seen.add(x)

            func = button_map[btn]
            nodes.append(
                Node(
                    btn=btn,
                    display=func(node.display),
                    parent=node,
                )
            )

    return sum(displays)


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    if answer is not None:
        print(f"Problem 2: {answer}")

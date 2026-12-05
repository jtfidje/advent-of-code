# flake8: noqa: F401

import re
from collections.abc import Callable
from functools import partial
from pathlib import Path

from numpy import number

from advent_of_code import utils
from puzzles.year2026.day05 import DATA_PATH


def solve(path: str | Path):
    data = utils.read_data(path)
    buttons = data.split(" ")
    buttons = [part[1:-1] for part in buttons]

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

    numbers = {0}
    for btn1 in buttons:
        func1 = button_map[btn1]
        disp1 = func1(0)
        numbers.add(disp1)
        for btn2 in buttons:
            func2 = button_map[btn2]
            disp2 = func2(disp1)
            numbers.add(disp2)

            for btn3 in buttons:
                func3 = button_map[btn3]
                disp3 = func3(disp2)
                numbers.add(disp3)

    return sum(numbers)


if __name__ == "__main__":
    answer = solve(DATA_PATH / "input.txt")
    if answer is not None:
        print(f"Problem 1: {answer}")

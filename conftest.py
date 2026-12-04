import re
import time
from collections import defaultdict
from pathlib import Path
from typing import cast

import pytest

from advent_of_code import utils

PUZZLES_PATH = Path(__file__).resolve().parent / "puzzles"

# user_properties key for the elapsed seconds of a real-input test. It travels
# on the test report, so it also reaches the main process with pytest-xdist
ELAPSED_PROPERTY = "elapsed"
# The real-input tests of the puzzle template: test_solve_<part>_<run|cleaned>_input
REAL_INPUT_TEST = re.compile(r"::test_solve_(\d)_(run|cleaned)_input$")
# Elapsed seconds per (puzzle, part), then per solution: "run" (dirty) or "cleaned"
TIMINGS: defaultdict[tuple[str, int], dict[str, float]] = defaultdict(dict)


def is_real_input_test(item: pytest.Item) -> bool:
    """Whether the item is a puzzle test on the real input (test_*_input)"""
    return (
        isinstance(item, pytest.Function)
        and item.originalname.endswith("_input")
        and item.path.is_relative_to(PUZZLES_PATH)
    )


def pytest_addoption(parser: pytest.Parser):
    parser.addoption(
        "--real-input",
        action="store_true",
        help="also run the puzzle tests on the real input (test_*_input), "
        "which can be slow",
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]):
    """Deselect real-input puzzle tests unless --real-input is given

    By default only the example tests run, so the full suite stays quick.
    """
    if config.getoption("--real-input"):
        return

    selected, deselected = [], []
    for item in items:
        (deselected if is_real_input_test(item) else selected).append(item)

    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = selected


@pytest.hookimpl(wrapper=True)
def pytest_pyfunc_call(pyfuncitem: pytest.Function):
    """Skip, rather than fail, tests whose gitignored puzzle data is missing"""
    try:
        return (yield)
    except FileNotFoundError as err:
        path = Path(err.filename or "").resolve()
        if path.parent.name == "data" and path.is_relative_to(PUZZLES_PATH):
            pytest.skip(f"missing {path.relative_to(PUZZLES_PATH)}")
        raise


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item: pytest.Item):
    """Time the real-input tests, and keep performance_timer quiet in all tests"""
    start = time.perf_counter()
    try:
        with utils.record_timings():
            return (yield)
    finally:
        if is_real_input_test(item):
            elapsed = time.perf_counter() - start
            item.user_properties.append((ELAPSED_PROPERTY, elapsed))


def pytest_runtest_logreport(report: pytest.TestReport):
    if report.when != "call" or not report.passed:
        return
    if (match := REAL_INPUT_TEST.search(report.nodeid)) is None:
        return

    part, solution = int(match[1]), match[2]
    puzzle = Path(report.nodeid.partition("::")[0]).parent
    for key, value in report.user_properties:
        if key == ELAPSED_PROPERTY:
            TIMINGS[f"{puzzle.parent.name}/{puzzle.name}", part][solution] = cast(
                float, value
            )


def _format_elapsed(elapsed: float | None) -> str:
    return "-" if elapsed is None else utils.format_elapsed(elapsed)


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter):
    """Report the dirty and cleaned timings of the real-input tests side by side"""
    if not TIMINGS:
        return

    tr = terminalreporter
    tr.write_sep("=", "performance timer")
    tr.write_line(
        f"{'puzzle':<14}  {'part':>4}  {'dirty':>11}  {'cleaned':>11}  cleaned is",
        bold=True,
    )
    for (puzzle, part), times in sorted(TIMINGS.items()):
        dirty, cleaned = times.get("run"), times.get("cleaned")
        tr.write(
            f"{puzzle:<14}  {part:>4}  "
            f"{_format_elapsed(dirty):>11}  {_format_elapsed(cleaned):>11}  "
        )
        if dirty is None or cleaned is None:
            tr.write_line("-")
        elif (speedup := dirty / cleaned) >= 1:
            tr.write_line(f"{speedup:.2f}x faster", green=True)
        else:
            tr.write_line(f"{1 / speedup:.2f}x slower", red=True)

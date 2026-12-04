from collections import defaultdict
from pathlib import Path
from typing import cast

import pytest

from advent_of_code import utils

PUZZLES_PATH = Path(__file__).resolve().parent / "puzzles"

# user_properties key for performance_timer timings. They travel on the test
# report, so they also reach the main process when running with pytest-xdist
TIMING_PROPERTY = "performance_timer"
# Per test file: (test name, function name, elapsed seconds), in run order
TIMINGS: defaultdict[str, list[tuple[str, str, float]]] = defaultdict(list)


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
    """Record performance_timer timings on the test, rather than printing them

    Only real-input tests keep their timings: example runs are too small to matter.
    """
    with utils.record_timings() as timings:
        try:
            return (yield)
        finally:
            if is_real_input_test(item):
                item.user_properties.extend((TIMING_PROPERTY, t) for t in timings)


def pytest_runtest_logreport(report: pytest.TestReport):
    if report.when != "call":
        return
    path, _, test = report.nodeid.partition("::")
    for key, value in report.user_properties:
        if key == TIMING_PROPERTY:
            func, elapsed = cast(utils.Timing, value)
            TIMINGS[path].append((test, func, elapsed))


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter):
    """Report the performance_timer timings of the real-input tests, per test file"""
    if not TIMINGS:
        return

    rows = [row for file_rows in TIMINGS.values() for row in file_rows]
    test_width = max(len(test) for test, _, _ in rows)
    func_width = max(len(func) for _, func, _ in rows)

    terminalreporter.write_sep("=", "performance timer")
    for path, file_rows in TIMINGS.items():
        terminalreporter.write_line(path, bold=True)
        for test, func, elapsed in file_rows:
            terminalreporter.write_line(
                f"  {test:<{test_width}}  {func:<{func_width}}"
                f"  {utils.format_elapsed(elapsed):>12}"
            )

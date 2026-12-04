from pathlib import Path

import pytest

PUZZLES_PATH = Path(__file__).resolve().parent / "puzzles"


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
        real_input = (
            isinstance(item, pytest.Function)
            and item.originalname.endswith("_input")
            and item.path.is_relative_to(PUZZLES_PATH)
        )
        (deselected if real_input else selected).append(item)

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

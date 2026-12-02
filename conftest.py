from pathlib import Path

import pytest

PUZZLES_PATH = Path(__file__).resolve().parent / "puzzles"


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

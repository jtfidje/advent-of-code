import argparse
import html
import os
import re
import shutil
import subprocess
import time
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from loguru import logger
from requests import RequestException, Session
from rich import print

from aoc_template.config import settings

AOC_TZ = ZoneInfo("Europe/Oslo")
FIRST_YEAR = 2015


class AocError(Exception):
    """A setup step failed in a way the user should be told about"""


def puzzle_count(year: int) -> int:
    """Number of puzzles in a given AoC year (12 from 2025 onwards)"""
    return 12 if year >= 2025 else 25


def block_execution(year: int, day: int):
    """Block until the puzzle is released at 06:00 Europe/Oslo"""

    def puzzle_released(current: datetime, target: datetime) -> bool:
        return current >= target

    target_time = datetime(year, 12, day, 6, 0, 0, tzinfo=AOC_TZ)
    _now = datetime.now(tz=AOC_TZ)

    # NOTE: The early check here is to avoid the "waiting" message and the empty
    #       cleanup-print if the puzzle has already been released.
    if puzzle_released(_now, target_time):
        return

    msg_template = (
        f"  Waiting for puzzle to be released @ "
        f"{target_time.strftime('%d.%b %H:%M:%S')} ... "
    )
    while not puzzle_released(_now, target_time):
        print(
            f"[bold][grey74]{msg_template}[/grey74][grey46]"
            f"{_now.strftime('%d.%b %H:%M:%S')}[/grey46][/bold]",
            end="\r",
        )
        time.sleep(0.5)
        _now = datetime.now(tz=AOC_TZ)

    print()


def parse_arguments(argv: list[str] | None = None) -> tuple[int, int]:
    """Parse puzzle year and day, defaulting to today (day only in December)

    Raises:
        SystemExit: If the arguments are not a valid puzzle
    """
    now = datetime.now(tz=AOC_TZ)
    parser = argparse.ArgumentParser(
        description="Set up and watch an Advent of Code puzzle workspace"
    )
    parser.add_argument(
        "year", type=int, nargs="?", default=now.year, help="AoC year (i.e.: 2024)"
    )
    parser.add_argument(
        "day", type=int, nargs="?", help="AoC day (i.e.: 2). Defaults to today"
    )
    args = parser.parse_args(argv)

    year: int = args.year
    if args.day is not None:
        day: int = args.day
    elif now.month == 12:
        day = now.day
    else:
        parser.error("day is required outside of December")

    if not FIRST_YEAR <= year <= now.year:
        parser.error(f"year must be between {FIRST_YEAR} and {now.year}, got {year}")

    if not 1 <= day <= puzzle_count(year):
        parser.error(
            f"day must be between 1 and {puzzle_count(year)} for {year}, got {day}"
        )

    return year, day


@contextmanager
def get_aoc_session() -> Generator[Session, None, None]:
    """Yield a requests.Session authenticated with the AoC session cookie

    Raises:
        AocError: If no session cookie is configured
    """
    if not settings.aoc_session:
        raise AocError(
            f"AOC_SESSION is not set. Add it to {settings.project_root / '.env'}"
        )

    session = Session()
    session.cookies.set("session", settings.aoc_session)
    session.headers["User-Agent"] = settings.aoc_user_agent

    try:
        yield session
    finally:
        session.close()


def _get(session: Session, url: str, what: str) -> str:
    try:
        response = session.get(url, timeout=10)
    except RequestException as err:
        raise AocError(f"Failed to fetch {what}: {err}") from err

    if response.status_code == 400:
        raise AocError(
            f"Failed to fetch {what}: AoC rejected the session cookie (expired?)"
        )
    if response.status_code == 404:
        raise AocError(f"Failed to fetch {what}: not found (not released yet?)")
    if not response.ok:
        raise AocError(f"Failed to fetch {what}: HTTP {response.status_code}")

    return response.text


def fetch_puzzle_input(puzzle_url: str, session: Session) -> str:
    """Fetch the puzzle input from the AoC website

    Raises:
        AocError: If the request fails
    """
    return _get(session, f"{puzzle_url}/input", "puzzle input")


def fetch_puzzle_title(puzzle_url: str, session: Session) -> str:
    """Fetch the puzzle title, i.e. "--- Day 1: Some Title ---", from the AoC website

    Raises:
        AocError: If the request fails or no title is found on the page
    """
    page = _get(session, puzzle_url, "puzzle title")

    res = re.search(r"(--- Day \d+: .* ---)", page)
    if res is None:
        raise AocError("Failed to parse puzzle title")

    return html.unescape(res[1])


def start_vscode(project_path: Path, src_path: Path):
    """Open the workspace and its relevant files in VSCode, warning on failure"""
    if shutil.which("code") is None:
        logger.warning("VSCode (`code`) not found on PATH, skipping")
        return

    data_path = project_path / "data"
    files = [
        data_path / "example_1_1.txt",
        data_path / "example_2_1.txt",
        src_path / "test_solutions.py",
        src_path / "part_1.py",
        src_path / "part_2.py",
        src_path / "utils.py",
        data_path / "input.txt",
    ]
    try:
        subprocess.run(["code", "--reuse-window", project_path, *files], check=True)
    except subprocess.CalledProcessError as err:
        logger.warning(f"Failed to start VSCode: {err}")


# Positional args: $1 = path to watch, $2 = uv package name, $3 = source package
_WATCH_SCRIPT = """
while inotifywait -q -r -e close_write,moved_to "$1"; do
    clear &&
    uv run --package "$2" pytest "$3/test_solutions.py" -p no:cacheprovider -s -q &&
    uv run --package "$2" python "$3/part_1.py" &&
    uv run --package "$2" python "$3/part_2.py"
done
"""


def start_watcher(project_path: Path, src_path: Path):
    """Re-run tests and solvers whenever a file in the workspace is saved

    Raises:
        AocError: If inotifywait is not installed
    """
    if shutil.which("inotifywait") is None:
        raise AocError("inotifywait not found on PATH (install inotify-tools)")

    subprocess.run(
        [
            "bash",
            "-c",
            _WATCH_SCRIPT,
            "watcher",  # $0
            str(project_path),
            project_path.name,
            str(src_path),
        ],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )

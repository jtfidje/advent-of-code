import argparse
import html
import os
import re
import shutil
import subprocess
import time
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from loguru import logger
from requests import RequestException, Session
from rich import print

from aoc_template.config import settings

AOC_TZ = ZoneInfo("Europe/Oslo")
FIRST_YEAR = 2015
PUZZLES_PATH = settings.project_root / "puzzles"


class AocError(Exception):
    """A setup step failed in a way the user should be told about"""


def puzzle_count(year: int) -> int:
    """Number of puzzles in a given AoC year (12 from 2025 onwards)"""
    return 12 if year >= 2025 else 25


@dataclass(frozen=True, order=True)
class Puzzle:
    """A puzzle and the paths of its workspace in this repo"""

    year: int
    day: int

    @classmethod
    def from_path(cls, path: Path) -> Puzzle | None:
        """The puzzle for a workspace folder named like aoc-2024-05, if it is one"""
        match = re.fullmatch(r"aoc-(\d{4})-(\d{2})", path.name)
        return cls(int(match[1]), int(match[2])) if match else None

    @classmethod
    def all(cls) -> list[Puzzle]:
        """Every puzzle with a workspace in the repo, oldest first"""
        found = (
            cls.from_path(path)
            for path in PUZZLES_PATH.iterdir()
            if (path / "pyproject.toml").exists()
        )
        return sorted(puzzle for puzzle in found if puzzle is not None)

    @property
    def name(self) -> str:
        """The workspace folder and uv package name, i.e. aoc-2024-05"""
        return f"aoc-{self.year}-{self.day:02d}"

    @property
    def url(self) -> str:
        return f"https://adventofcode.com/{self.year}/day/{self.day}"

    @property
    def project_path(self) -> Path:
        return PUZZLES_PATH / self.name

    @property
    def src_path(self) -> Path:
        return self.project_path / "src" / self.name.replace("-", "_")

    @property
    def input_path(self) -> Path:
        return self.project_path / "data" / "input.txt"

    @property
    def readme_path(self) -> Path:
        return self.project_path / "README.rst"


@dataclass(frozen=True)
class Arguments:
    """Parsed command line: either a puzzle to work on, or a repo-wide action"""

    puzzle: Puzzle | None
    fetch_missing: bool = False
    submit: int | None = None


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


def parse_arguments(argv: list[str] | None = None) -> Arguments:
    """Parse puzzle year and day, defaulting to today (day only in December)

    Raises:
        SystemExit: If the arguments are not a valid puzzle
    """
    now = datetime.now(tz=AOC_TZ)
    parser = argparse.ArgumentParser(
        description="Set up and watch an Advent of Code puzzle workspace"
    )
    parser.add_argument(
        "year", type=int, nargs="?", help="AoC year (i.e.: 2024). Defaults to now"
    )
    parser.add_argument(
        "day", type=int, nargs="?", help="AoC day (i.e.: 2). Defaults to today"
    )
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument(
        "--fetch-missing",
        action="store_true",
        help="download the input of every puzzle workspace that lacks one, then exit",
    )
    actions.add_argument(
        "--submit",
        type=int,
        choices=[1, 2],
        metavar="PART",
        help="solve PART (1 or 2) on the real input and submit the answer, then exit",
    )
    args = parser.parse_args(argv)

    if args.fetch_missing:
        if args.year is not None:
            parser.error("--fetch-missing applies to all puzzles, not a year or day")
        return Arguments(puzzle=None, fetch_missing=True)

    year: int = args.year if args.year is not None else now.year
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

    return Arguments(puzzle=Puzzle(year, day), submit=args.submit)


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


def _request(session: Session, method: str, url: str, what: str, **kwargs) -> str:
    try:
        response = session.request(method, url, timeout=10, **kwargs)
    except RequestException as err:
        raise AocError(f"Failed to {what}: {err}") from err

    if response.status_code == 400:
        raise AocError(f"Failed to {what}: AoC rejected the session cookie (expired?)")
    if response.status_code == 404:
        raise AocError(f"Failed to {what}: not found (not released yet?)")
    if not response.ok:
        raise AocError(f"Failed to {what}: HTTP {response.status_code}")

    return response.text


def fetch_puzzle_input(puzzle_url: str, session: Session) -> str:
    """Fetch the puzzle input from the AoC website

    Raises:
        AocError: If the request fails
    """
    return _request(session, "GET", f"{puzzle_url}/input", "fetch puzzle input")


def fetch_puzzle_title(puzzle_url: str, session: Session) -> str:
    """Fetch the puzzle title, i.e. "--- Day 1: Some Title ---", from the AoC website

    Raises:
        AocError: If the request fails or no title is found on the page
    """
    page = _request(session, "GET", puzzle_url, "fetch puzzle title")

    res = re.search(r"(--- Day \d+: .* ---)", page)
    if res is None:
        raise AocError("Failed to parse puzzle title")

    return html.unescape(res[1])


def submit_answer(puzzle_url: str, part: int, answer: str, session: Session) -> str:
    """Post an answer for a part and return AoC's response page

    Raises:
        AocError: If the request fails
    """
    return _request(
        session,
        "POST",
        f"{puzzle_url}/answer",
        "submit answer",
        data={"level": part, "answer": answer},
    )


def start_vscode(project_path: Path, src_path: Path):
    """Open the puzzle's files in VSCode, warning on failure

    The folder opened is the repo root, not the puzzle: that is where the uv
    workspace's single .venv and the .vscode settings are, so VSCode picks the
    right interpreter and the ruff and ty configuration apply.
    """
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
        subprocess.run(
            ["code", "--reuse-window", settings.project_root, *files], check=True
        )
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

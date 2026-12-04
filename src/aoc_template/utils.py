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
    """A puzzle and the paths of its folder in this repo"""

    year: int
    day: int

    @classmethod
    def from_path(cls, path: Path) -> Puzzle | None:
        """The puzzle for a folder like puzzles/year2024/day05, if it is one"""
        year = re.fullmatch(r"year(\d{4})", path.parent.name)
        day = re.fullmatch(r"day(\d{2})", path.name)
        return cls(int(year[1]), int(day[1])) if year and day else None

    @classmethod
    def all(cls) -> list[Puzzle]:
        """Every puzzle with a folder in the repo, oldest first"""
        found = (
            cls.from_path(path.parent)
            for path in PUZZLES_PATH.glob("year*/day*/__init__.py")
        )
        return sorted(puzzle for puzzle in found if puzzle is not None)

    @property
    def label(self) -> str:
        """Human readable name, i.e. 2024 day 5"""
        return f"{self.year} day {self.day}"

    @property
    def package(self) -> str:
        """The puzzle's import path, i.e. puzzles.year2024.day05"""
        return f"puzzles.year{self.year}.day{self.day:02d}"

    @property
    def url(self) -> str:
        return f"https://adventofcode.com/{self.year}/day/{self.day}"

    @property
    def path(self) -> Path:
        """The puzzle's folder, i.e. puzzles/year2024/day05"""
        return PUZZLES_PATH / f"year{self.year}" / f"day{self.day:02d}"

    @property
    def data_path(self) -> Path:
        """Gitignored folder with the input, examples and submission history"""
        return self.path / "data"

    @property
    def input_path(self) -> Path:
        return self.data_path / "input.txt"

    @property
    def readme_path(self) -> Path:
        return self.path / "README.rst"


@dataclass(frozen=True)
class Arguments:
    """Parsed command line: either a puzzle to work on, or a repo-wide action"""

    puzzle: Puzzle | None
    fetch_missing: bool = False
    next: bool = False
    sync_stars: bool = False
    submit: int | None = None
    example: int | None = None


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
        description="Set up and watch an Advent of Code puzzle folder"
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
        help="download the input of every puzzle folder that lacks one, then exit",
    )
    actions.add_argument(
        "--next",
        action="store_true",
        help="set up and watch the oldest puzzle you don't have both stars for",
    )
    actions.add_argument(
        "--sync-stars",
        action="store_true",
        help="refresh puzzles/stars.json from AoC for every year, then exit",
    )
    actions.add_argument(
        "--submit",
        type=int,
        choices=[1, 2],
        metavar="PART",
        help="solve PART (1 or 2) on the real input and submit the answer, then exit",
    )
    actions.add_argument(
        "--example",
        type=int,
        choices=[1, 2],
        metavar="PART",
        help="paste a new example for PART (1 or 2) and give its expected answer. "
        "Without a year and day: the puzzle you last saved a file in",
    )
    args = parser.parse_args(argv)

    for flag in ("fetch_missing", "next", "sync_stars"):
        if getattr(args, flag):
            if args.year is not None:
                option = "--" + flag.replace("_", "-")
                parser.error(f"{option} picks its own puzzles, not a year or day")
            return Arguments(puzzle=None, **{flag: True})

    if args.example is not None and args.year is None:
        return Arguments(puzzle=None, example=args.example)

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

    return Arguments(puzzle=Puzzle(year, day), submit=args.submit, example=args.example)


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
    """Send a request to AoC and return the page

    Raises:
        AocError: If the request fails, with a hint at the likely cause
    """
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


def fetch_page(url: str, session: Session, what: str) -> str:
    """GET a page from the AoC website

    Raises:
        AocError: If the request fails
    """
    return _request(session, "GET", url, what)


def parse_title(page: str) -> str:
    """The puzzle title on its page, i.e. "--- Day 1: Some Title ---"

    Raises:
        AocError: If the page has no title
    """
    res = re.search(r"(--- Day \d+: .* ---)", page)
    if res is None:
        raise AocError("Failed to parse puzzle title")

    return html.unescape(res[1])


def parse_example(page: str) -> str | None:
    """The first code block in part 1's description, which is usually its example

    Part 2's description is left alone: it mostly reuses this example, and its
    code blocks are often annotated drawings of it rather than an input.
    """
    article = re.search(r'<article class="day-desc">(.*?)</article>', page, re.DOTALL)
    if article is None:
        return None
    block = re.search(r"<pre><code>(.*?)</code></pre>", article[1], re.DOTALL)
    if block is None:
        return None
    # Highlights like <em>...</em> are styling only
    return html.unescape(re.sub(r"<[^>]+>", "", block[1]))


def count_answers(page: str) -> int:
    """Stars earned for a puzzle: its page shows the answer of each solved part"""
    return page.count("Your puzzle answer was")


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


def start_vscode(puzzle: Puzzle):
    """Open the puzzle's files in VSCode, warning on failure

    The folder opened is the repo root, not the puzzle: that is where the
    .venv and the .vscode settings are, so VSCode picks the right interpreter
    and the ruff and ty configuration apply.
    """
    if shutil.which("code") is None:
        logger.warning("VSCode (`code`) not found on PATH, skipping")
        return

    files = [
        puzzle.data_path / "example_1_1.txt",
        puzzle.data_path / "example_2_1.txt",
        puzzle.path / "test_solutions.py",
        puzzle.path / "part_1.py",
        puzzle.path / "part_2.py",
        puzzle.path / "utils.py",
        puzzle.input_path,
    ]
    try:
        subprocess.run(
            ["code", "--reuse-window", settings.project_root, *files], check=True
        )
    except subprocess.CalledProcessError as err:
        logger.warning(f"Failed to start VSCode: {err}")


# Positional args: $1 = the puzzle's folder
_WATCH_SCRIPT = """
while inotifywait -q -r -e close_write,moved_to --exclude '/__pycache__/' "$1"; do
    clear &&
    uv run --package puzzles pytest "$1/test_solutions.py" --real-input \\
        -p no:cacheprovider -s -q &&
    uv run --package puzzles python "$1/part_1.py" &&
    uv run --package puzzles python "$1/part_2.py"
done
"""


def start_watcher(puzzle: Puzzle):
    """Re-run tests and solvers whenever a file in the puzzle folder is saved

    Raises:
        AocError: If inotifywait is not installed
    """
    if shutil.which("inotifywait") is None:
        raise AocError("inotifywait not found on PATH (install inotify-tools)")

    subprocess.run(
        ["bash", "-c", _WATCH_SCRIPT, "watcher", str(puzzle.path)],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )

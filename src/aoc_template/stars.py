"""Stars earned per puzzle, as AoC reports them, kept in puzzles/stars.json

The file is committed, so the README overview can be rendered offline. It is
updated from AoC's calendar pages (--next, --sync-stars), from a puzzle's page
when it is set up, and when --submit gets a correct answer.
"""

import json
import re
import time
from datetime import datetime

from loguru import logger
from requests import Session

from aoc_template import utils
from aoc_template.utils import AOC_TZ, FIRST_YEAR, PUZZLES_PATH, Puzzle

STARS_PATH = PUZZLES_PATH / "stars.json"

# year -> day -> stars (0, 1 or 2)
Stars = dict[int, dict[int, int]]


def load() -> Stars:
    if not STARS_PATH.exists():
        return {}
    raw = json.loads(STARS_PATH.read_text())
    return {
        int(year): {int(day): count for day, count in days.items()}
        for year, days in raw.items()
    }


def save(stars: Stars):
    """Write the stars, sorted and without days that have none"""
    raw = {
        str(year): {str(day): stars[year][day] for day in sorted(stars[year])}
        for year in sorted(stars)
    }
    raw = {
        year: {day: count for day, count in days.items() if count}
        for year, days in raw.items()
    }
    STARS_PATH.write_text(json.dumps(raw, indent=2) + "\n")


def record(puzzle: Puzzle, count: int) -> bool:
    """Save that a puzzle has at least `count` stars, and say if that is new"""
    stars = load()
    days = stars.setdefault(puzzle.year, {})
    if days.get(puzzle.day, 0) >= count:
        return False
    days[puzzle.day] = count
    save(stars)
    return True


def parse_calendar(page: str, year: int) -> dict[int, int]:
    """Stars per released day, read from the year's calendar page

    Released days are links to the puzzle, labelled like "Day 3, two stars".
    """
    days = {}
    for match in re.finditer(rf'<a [^>]*href="/{year}/day/(\d+)"[^>]*>', page):
        tag, day = match[0], int(match[1])
        if "two stars" in tag or "calendar-verycomplete" in tag:
            days[day] = 2
        elif "one star" in tag or "calendar-complete" in tag:
            days[day] = 1
        else:
            days[day] = 0
    return days


def fetch_calendar(year: int, session: Session) -> dict[int, int]:
    """Stars per released day of a year, from AoC

    Raises:
        AocError: If the request fails
    """
    page = utils.fetch_page(
        f"https://adventofcode.com/{year}", session, f"fetch the {year} calendar"
    )
    return parse_calendar(page, year)


def released_years() -> range:
    """Every AoC year with at least one released puzzle"""
    now = datetime.now(tz=AOC_TZ)
    first_release = datetime(now.year, 12, 1, 6, tzinfo=AOC_TZ)
    return range(FIRST_YEAR, now.year + (now >= first_release))


def is_complete(stars: Stars, year: int) -> bool:
    days = stars.get(year, {})
    return all(days.get(day) == 2 for day in range(1, utils.puzzle_count(year) + 1))


def find_next(delay: float) -> Puzzle | None:
    """The oldest released puzzle without both stars, or None if all are done

    Years already complete in stars.json are skipped. The others are checked
    against AoC's calendar, oldest first, and stars.json is updated on the way.

    Raises:
        AocError: If fetching a calendar fails
    """
    stars = load()
    with utils.get_aoc_session() as session:
        fetched = False
        for year in released_years():
            if is_complete(stars, year):
                continue
            if fetched:
                time.sleep(delay)  # Be nice to the server
            logger.info(f"Checking your {year} stars")
            stars[year] = fetch_calendar(year, session)
            fetched = True
            save(stars)
            for day, count in sorted(stars[year].items()):
                if count < 2:
                    return Puzzle(year, day)
    return None


def sync(delay: float):
    """Refresh stars.json from the calendar of every released year

    Raises:
        AocError: If fetching a calendar fails. Years fetched before it are kept
    """
    stars = load()
    with utils.get_aoc_session() as session:
        for i, year in enumerate(released_years()):
            if i > 0:
                time.sleep(delay)
            logger.info(f"Fetching your {year} stars")
            stars[year] = fetch_calendar(year, session)
            save(stars)

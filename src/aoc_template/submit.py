import html
import json
import os
import re
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from loguru import logger
from rich import print
from rich.prompt import Confirm

from aoc_template import overview, stars, utils
from aoc_template.utils import AocError, Puzzle

_SOLVE_SCRIPT = """
import sys
from importlib import import_module
from pathlib import Path

package, part, out = sys.argv[1:]
data_path = import_module(package).DATA_PATH
answer = import_module(f"{package}.part_{part}").solve(data_path / "input.txt")
Path(out).write_text("" if answer is None else str(answer))
"""

WRONG = {"too_high", "too_low", "wrong"}


@dataclass
class Attempt:
    answer: str
    verdict: str  # correct, too_high, too_low or wrong
    at: str


@dataclass
class History:
    """Answers submitted for a puzzle, kept in its gitignored data folder"""

    attempts: dict[str, list[Attempt]] = field(default_factory=dict)
    retry_after: str | None = None

    @classmethod
    def load(cls, path: Path) -> History:
        if not path.exists():
            return cls()
        raw = json.loads(path.read_text())
        return cls(
            attempts={
                part: [Attempt(**attempt) for attempt in attempts]
                for part, attempts in raw.get("attempts", {}).items()
            },
            retry_after=raw.get("retry_after"),
        )

    def save(self, path: Path):
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2) + "\n")

    def check_can_submit(self, part: int):
        """Refuse before solving if AoC said to wait, or the part is solved

        Raises:
            AocError: If submitting now is pointless
        """
        if self.retry_after and datetime.now() < datetime.fromisoformat(
            self.retry_after
        ):
            wait_until = datetime.fromisoformat(self.retry_after).strftime("%H:%M:%S")
            raise AocError(f"AoC asked you to wait until {wait_until}")

        for attempt in self.attempts.get(str(part), []):
            if attempt.verdict == "correct":
                raise AocError(f"Part {part} is already solved: {attempt.answer}")

    def check_answer(self, part: int, answer: str):
        """Refuse answers already submitted, or ruled out by too high/too low

        Raises:
            AocError: If the answer is known to be wrong
        """
        attempts = self.attempts.get(str(part), [])
        for attempt in attempts:
            if attempt.answer == answer:
                verdict = attempt.verdict.replace("_", " ")
                raise AocError(
                    f"{answer} was already submitted for part {part}: {verdict}"
                )

        if not re.fullmatch(r"-?\d+", answer):
            return
        value = int(answer)
        for attempt in attempts:
            if attempt.verdict == "too_high" and value >= int(attempt.answer):
                raise AocError(f"{answer} is too high: {attempt.answer} already was")
            if attempt.verdict == "too_low" and value <= int(attempt.answer):
                raise AocError(f"{answer} is too low: {attempt.answer} already was")


def solve(puzzle: Puzzle, part: int) -> str:
    """Run the part's solver on the real input and return its answer

    Raises:
        AocError: If the solver fails or returns None
    """
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "answer"
        result = subprocess.run(
            [
                "uv",
                "run",
                "--package",
                "puzzles",
                "python",
                "-c",
                _SOLVE_SCRIPT,
                puzzle.package,
                str(part),
                str(out),
            ],
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        if result.returncode != 0:
            raise AocError(f"Part {part} solver failed (exit code {result.returncode})")
        answer = out.read_text().strip()

    if not answer:
        raise AocError(f"Part {part} returned no answer")
    return answer


def parse_response(page: str) -> tuple[str, str, timedelta | None]:
    """Read AoC's verdict, message and requested wait from an answer response"""
    article = re.search(r"<article>(.*?)</article>", page, re.DOTALL)
    message = ""
    if article:
        message = html.unescape(re.sub(r"<[^>]+>", "", article[1]))
        message = re.sub(r"\s+", " ", message).strip()

    if "That's the right answer" in message:
        verdict = "correct"
    elif "That's not the right answer" in message:
        verdict = "wrong"
        if "too high" in message:
            verdict = "too_high"
        elif "too low" in message:
            verdict = "too_low"
    elif "You gave an answer too recently" in message:
        verdict = "throttled"
    elif "You don't seem to be solving the right level" in message:
        verdict = "wrong_level"
    else:
        verdict = "unknown"

    wait = None
    if left := re.search(r"You have (?:(\d+)m )?(\d+)s left to wait", message):
        wait = timedelta(minutes=int(left[1] or 0), seconds=int(left[2]))
    elif minutes := re.search(r"wait (one|\d+) minutes?", message):
        wait = timedelta(minutes=1 if minutes[1] == "one" else int(minutes[1]))

    return verdict, message, wait


def submit(puzzle: Puzzle, part: int):
    """Solve a part, confirm with the user, and submit the answer to AoC

    Raises:
        AocError: If the answer can't be submitted, or AoC doesn't accept it
    """
    if not puzzle.path.exists():
        raise AocError(f"No folder for {puzzle.label}. Run without --submit first")

    history_path = puzzle.data_path / "submissions.json"
    history = History.load(history_path)
    history.check_can_submit(part)

    logger.info(f"Solving part {part} on the real input")
    answer = solve(puzzle, part)
    history.check_answer(part, answer)

    question = (
        f"Submit [bold]{answer}[/bold] for {puzzle.year} day {puzzle.day} part {part}?"
    )
    if not Confirm.ask(question, default=False):
        logger.info("Not submitted")
        return

    with utils.get_aoc_session() as session:
        page = utils.submit_answer(puzzle.url, part, answer, session)
    verdict, message, wait = parse_response(page)

    now = datetime.now()
    if wait is not None:
        history.retry_after = (now + wait).isoformat(timespec="seconds")
    if verdict == "correct" or verdict in WRONG:
        history.attempts.setdefault(str(part), []).append(
            Attempt(answer, verdict, now.isoformat(timespec="seconds"))
        )
    history.save(history_path)

    print(message or page)
    if verdict != "correct":
        raise AocError(f"Answer not accepted ({verdict.replace('_', ' ')})")
    logger.success(f"Part {part} solved!")
    if stars.record(puzzle, part):
        overview.update()

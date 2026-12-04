import ast
import re
import subprocess
import sys
from pathlib import Path

from loguru import logger
from rich.prompt import Prompt

from aoc_template.utils import AocError, Puzzle

NO_ANSWER = "..."


def example_path(puzzle: Puzzle, part: int, number: int) -> Path:
    return puzzle.data_path / f"example_{part}_{number}.txt"


def next_number(puzzle: Puzzle, part: int) -> int:
    """The number of the part's next example file"""
    numbers = [
        int(match[1])
        for path in puzzle.data_path.glob(f"example_{part}_*.txt")
        if (match := re.fullmatch(rf"example_{part}_(\d+)\.txt", path.name))
    ]
    return max(numbers, default=0) + 1


def latest_puzzle() -> Puzzle:
    """The puzzle you most recently saved a file in

    Raises:
        AocError: If there are no puzzles
    """

    def last_saved(puzzle: Puzzle) -> float:
        files = (path for path in puzzle.path.rglob("*") if path.is_file())
        return max(
            (path.stat().st_mtime for path in files if "__pycache__" not in path.parts),
            default=0,
        )

    puzzles = Puzzle.all()
    if not puzzles:
        raise AocError("There are no puzzles yet")
    return max(puzzles, key=last_saved)


def answer_literal(answer: str) -> str:
    """Python source for an answer: a number as is, anything else as a string"""
    answer = answer.strip()
    if not answer:
        return NO_ANSWER
    if re.fullmatch(r"-?\d+", answer):
        return str(int(answer))
    return repr(answer)


def with_answer(source: str, part: int, number: int, literal: str) -> str | None:
    """test_solutions.py source with an example's answer in answers_example_<part>

    The list is padded with ... up to the example. A missing answer (...) never
    replaces one that is already there. None if the list isn't found.
    """
    name = f"answers_example_{part}"
    for node in ast.parse(source).body:
        if (
            isinstance(node, ast.Assign)
            and [ast.unparse(target) for target in node.targets] == [name]
            and isinstance(node.value, ast.List)
        ):
            value = node.value
            break
    else:
        return None

    items = [ast.get_source_segment(source, item) or NO_ANSWER for item in value.elts]
    items += [NO_ANSWER] * (number - len(items))
    if literal != NO_ANSWER or items[number - 1] == NO_ANSWER:
        items[number - 1] = literal

    # Parsed nodes always have end positions. ast offsets are in UTF-8 bytes
    assert value.end_lineno is not None and value.end_col_offset is not None
    lines = source.encode().splitlines(keepends=True)
    start = sum(map(len, lines[: value.lineno - 1])) + value.col_offset
    end = sum(map(len, lines[: value.end_lineno - 1])) + value.end_col_offset
    encoded = source.encode()
    new_value = f"[{', '.join(items)}]".encode()
    return (encoded[:start] + new_value + encoded[end:]).decode()


def record_answer(puzzle: Puzzle, part: int, number: int, literal: str) -> bool:
    """Put an example's answer in the puzzle's test_solutions.py, if it can"""
    test_path = puzzle.path / "test_solutions.py"
    if not test_path.exists():
        return False
    source = with_answer(test_path.read_text(), part, number, literal)
    if source is None:
        return False
    test_path.write_text(source)

    subprocess.run(
        ["uv", "run", "ruff", "format", "--quiet", test_path],
        check=False,
    )
    return True


def read_pasted() -> str:
    """Read an example from stdin: pasted, ended with Ctrl-D, or piped in"""
    if sys.stdin.isatty():
        print("Paste the example, then press Ctrl-D on an empty line:")
    text = sys.stdin.read()
    # Keep leading spaces (some examples start with them), but not blank lines
    return text.strip("\n") + "\n" if text.strip() else ""


def ask_answer(part: int, number: int) -> str:
    """The example's expected answer, or "" if none is given"""
    if not sys.stdin.isatty():
        return ""
    try:
        return Prompt.ask(
            f"Expected part {part} answer for example {number} (blank if unknown)",
            default="",
            show_default=False,
        )
    except EOFError:
        return ""


def add(puzzle: Puzzle, part: int):
    """Add a pasted example and its expected answer to a puzzle

    Raises:
        AocError: If the puzzle has no folder, or nothing is pasted
    """
    if not puzzle.path.exists():
        raise AocError(f"No folder for {puzzle.label}. Set it up first")

    number = next_number(puzzle, part)
    path = example_path(puzzle, part, number)
    logger.info(f"Adding {path.name} to {puzzle.label}")

    text = read_pasted()
    if not text:
        raise AocError("Nothing was pasted, so no example was added")
    literal = answer_literal(ask_answer(part, number))

    puzzle.data_path.mkdir(exist_ok=True)
    path.write_text(text)
    logger.info(
        f"Wrote {path.relative_to(puzzle.path)} ({len(text.splitlines())} lines)"
    )

    if record_answer(puzzle, part, number, literal):
        what = "a placeholder (...)" if literal == NO_ANSWER else literal
        logger.info(f"Added {what} to answers_example_{part} in test_solutions.py")
    else:
        logger.warning(
            f"answers_example_{part} not found in test_solutions.py: add the answer"
            f" for {path.name} at index {number - 1} yourself"
        )

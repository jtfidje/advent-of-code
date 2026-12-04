import shutil
import subprocess
import sys
import time
from pathlib import Path

from loguru import logger

from aoc_template import examples, overview, stars, submit, utils

TEMPLATE_PATH = Path(__file__).resolve().parent / "templates"
FETCH_DELAY = 3


def scaffold_puzzle(puzzle: utils.Puzzle):
    """Create the puzzle's folder and fill it with the template files"""
    logger.info(f"Creating puzzle folder at {puzzle.path}")
    puzzle.path.mkdir(parents=True)
    # The year folder is a package too, for imports like puzzles.year2024.day05
    (puzzle.path.parent / "__init__.py").touch()

    # Copy template files, injecting the package name into absolute imports
    logger.info("Copying template files")
    for template in TEMPLATE_PATH.glob("*.py"):
        source = template.read_text().replace("__PKG__", puzzle.package)
        (puzzle.path / template.name).write_text(source)

    # Run linter to fix import ordering
    subprocess.run(
        ["uv", "run", "ruff", "check", "--select", "I", "--fix", "--quiet"]
        + [puzzle.path],
        check=True,
    )


def write_readme(readme_path: Path, title: str, year: int, day: int):
    """Render the README template with the puzzle's title and URL"""
    template = (TEMPLATE_PATH / "README.rst").read_text()
    readme_path.write_text(
        template.format(
            # RST requires the over/underline to be at least as long as the title
            rule="*" * len(title),
            title=title,
            year=year,
            day=day,
        )
    )


def write_examples(puzzle: utils.Puzzle, page: str):
    """Start both parts' example files from part 1's example, if there is one

    Part 2 mostly reuses part 1's example. When it has its own, replace the file.
    Existing example files are never overwritten.
    """
    example = utils.parse_example(page)
    if example is None:
        logger.info("No example found on the puzzle page")
        return

    puzzle.data_path.mkdir(parents=True, exist_ok=True)
    for part in (1, 2):
        path = puzzle.data_path / f"example_{part}_1.txt"
        if not path.exists():
            logger.info(f"Writing {path.name}")
            path.write_text(example)
            examples.record_answer(puzzle, part, 1, examples.NO_ANSWER)


def setup_and_watch(puzzle: utils.Puzzle):
    """Create or complete the puzzle's folder, then watch it

    Raises:
        AocError: If fetching the puzzle or starting the watcher fails
        CalledProcessError: If a uv or ruff command fails
    """
    # Every step checks its own output, so a run that failed halfway is completed
    # by the next one instead of being skipped because the folder exists.
    is_new = not puzzle.path.exists()

    # Fetch everything before touching disk, so a failed request (expired
    # cookie, early start, network) leaves nothing half-created behind.
    puzzle_input = page = puzzle_title = None
    if is_new or not puzzle.input_path.exists() or not puzzle.readme_path.exists():
        logger.info("Fetching puzzle input and page")
        with utils.get_aoc_session() as session:
            if not puzzle.input_path.exists():
                puzzle_input = utils.fetch_puzzle_input(puzzle.url, session)
                time.sleep(0.3)  # Be nice to the server
            if is_new or not puzzle.readme_path.exists():
                page = utils.fetch_page(puzzle.url, session, "fetch puzzle page")
                puzzle_title = utils.parse_title(page)

    if is_new:
        try:
            scaffold_puzzle(puzzle)
        except BaseException:
            # Only ever removes a folder this run created
            logger.error(f"Setup failed, removing {puzzle.path}")
            shutil.rmtree(puzzle.path, ignore_errors=True)
            raise

    if puzzle_input is not None:
        logger.info("Writing puzzle input to file")
        puzzle.input_path.parent.mkdir(exist_ok=True)
        puzzle.input_path.write_text(puzzle_input)

    if page is not None:
        write_examples(puzzle, page)

    if page is not None and puzzle_title is not None:
        logger.info("Writing README")
        write_readme(puzzle.readme_path, puzzle_title, puzzle.year, puzzle.day)
        # Puzzles solved before, i.e. elsewhere, keep their stars
        stars.record(puzzle, utils.count_answers(page))
        overview.update()

    if is_new:
        logger.info("Starting VSCode")
        utils.start_vscode(puzzle)

    logger.info("Starting watcher!")
    utils.start_watcher(puzzle)


def fetch_missing_inputs():
    """Download the input of every puzzle folder that lacks one

    Raises:
        AocError: If a download fails. Inputs fetched before it are kept
    """
    missing = [
        puzzle for puzzle in utils.Puzzle.all() if not puzzle.input_path.exists()
    ]
    if not missing:
        logger.info("Every puzzle folder already has its input")
        return

    logger.info(f"Fetching {len(missing)} missing input(s)")
    with utils.get_aoc_session() as session:
        for i, puzzle in enumerate(missing):
            if i > 0:
                time.sleep(FETCH_DELAY)
            logger.info(f"Fetching input for {puzzle.label}")
            puzzle_input = utils.fetch_puzzle_input(puzzle.url, session)
            puzzle.input_path.parent.mkdir(exist_ok=True)
            puzzle.input_path.write_text(puzzle_input)


def main() -> int:
    args = utils.parse_arguments()

    try:
        if args.fetch_missing:
            fetch_missing_inputs()
            return 0

        if args.example is not None:
            examples.add(args.puzzle or examples.latest_puzzle(), args.example)
            return 0

        if args.sync_stars:
            stars.sync(FETCH_DELAY)
            overview.update()
            return 0

        if args.next:
            puzzle = stars.find_next(FETCH_DELAY)
            overview.update()
            if puzzle is None:
                logger.success("Every released puzzle has both stars. Well done!")
                return 0
            logger.info(f"Next up: {puzzle.label} ({puzzle.url})")
            setup_and_watch(puzzle)
            return 0

        assert args.puzzle is not None
        if args.submit is not None:
            submit.submit(args.puzzle, args.submit)
            return 0

        # Wait until 06:00:00 Europe/Oslo time
        utils.block_execution(args.puzzle.year, args.puzzle.day)
        setup_and_watch(args.puzzle)
    except (utils.AocError, subprocess.CalledProcessError) as err:
        logger.error(err)
        return 1
    except KeyboardInterrupt:
        logger.info("Exiting...")

    return 0


if __name__ == "__main__":
    sys.exit(main())

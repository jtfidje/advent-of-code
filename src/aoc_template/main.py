import shutil
import subprocess
import sys
import time
from pathlib import Path

from loguru import logger

from aoc_template import overview, submit, utils

TEMPLATE_PATH = Path(__file__).resolve().parent / "templates"
FETCH_DELAY = 3


def scaffold_workspace(project_path: Path, src_path: Path):
    """Create the puzzle's uv package and fill it with the template files"""
    logger.info(f"Creating puzzle workspace at {project_path}")
    subprocess.run(
        ["uv", "init", "--no-readme", "--lib", "--vcs", "none", project_path],
        check=True,
    )

    # Remove auto-generated files that we don't need or want
    (src_path / "py.typed").unlink(missing_ok=True)

    # Declare the shared utils package the templates import
    subprocess.run(
        ["uv", "add", "--package", project_path.name, "advent-of-code"], check=True
    )

    # Copy template files, injecting the package name into absolute imports
    logger.info("Copying template files")
    for template in TEMPLATE_PATH.glob("*.py"):
        source = template.read_text().replace("__PKG__", src_path.name)
        (src_path / template.name).write_text(source)

    # Run linter to fix import ordering
    subprocess.run(
        ["uv", "run", "ruff", "check", src_path, "--select", "I", "--fix", "--quiet"],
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


def setup_and_watch(puzzle: utils.Puzzle):
    """Create or complete the puzzle's workspace, then watch it

    Raises:
        AocError: If fetching the puzzle or starting the watcher fails
        CalledProcessError: If a uv or ruff command fails
    """
    # Every step checks its own output, so a run that failed halfway is completed
    # by the next one instead of being skipped because the folder exists.
    is_new = not puzzle.project_path.exists()

    # Fetch everything before touching disk, so a failed request (expired
    # cookie, early start, network) leaves nothing half-created behind.
    puzzle_input = puzzle_title = None
    if not puzzle.input_path.exists() or not puzzle.readme_path.exists():
        logger.info("Fetching puzzle input and title")
        with utils.get_aoc_session() as session:
            if not puzzle.input_path.exists():
                puzzle_input = utils.fetch_puzzle_input(puzzle.url, session)
                time.sleep(0.3)  # Be nice to the server
            if not puzzle.readme_path.exists():
                puzzle_title = utils.fetch_puzzle_title(puzzle.url, session)

    if is_new:
        try:
            scaffold_workspace(puzzle.project_path, puzzle.src_path)
        except BaseException:
            # Only ever removes a folder this run created
            logger.error(f"Setup failed, removing {puzzle.project_path}")
            shutil.rmtree(puzzle.project_path, ignore_errors=True)
            raise

    if puzzle_input is not None:
        logger.info("Writing puzzle input to file")
        puzzle.input_path.parent.mkdir(exist_ok=True)
        puzzle.input_path.write_text(puzzle_input)

    if puzzle_title is not None:
        logger.info("Writing README")
        write_readme(puzzle.readme_path, puzzle_title, puzzle.year, puzzle.day)
        overview.update()

    if is_new:
        logger.info("Starting VSCode")
        utils.start_vscode(puzzle.project_path, puzzle.src_path)

    logger.info("Starting watcher!")
    utils.start_watcher(puzzle.project_path, puzzle.src_path)


def fetch_missing_inputs():
    """Download the input of every puzzle workspace that lacks one

    Raises:
        AocError: If a download fails. Inputs fetched before it are kept
    """
    missing = [
        puzzle for puzzle in utils.Puzzle.all() if not puzzle.input_path.exists()
    ]
    if not missing:
        logger.info("Every puzzle workspace already has its input")
        return

    logger.info(f"Fetching {len(missing)} missing input(s)")
    with utils.get_aoc_session() as session:
        for i, puzzle in enumerate(missing):
            if i > 0:
                time.sleep(FETCH_DELAY)
            logger.info(f"Fetching input for {puzzle.name}")
            puzzle_input = utils.fetch_puzzle_input(puzzle.url, session)
            puzzle.input_path.parent.mkdir(exist_ok=True)
            puzzle.input_path.write_text(puzzle_input)


def main() -> int:
    args = utils.parse_arguments()

    try:
        if args.fetch_missing:
            fetch_missing_inputs()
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

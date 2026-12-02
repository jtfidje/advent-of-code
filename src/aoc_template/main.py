import shutil
import subprocess
import sys
import time
from pathlib import Path

from loguru import logger

from aoc_template import utils
from aoc_template.config import settings

TEMPLATE_PATH = Path(__file__).resolve().parent / "templates"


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


def main() -> int:
    year, day = utils.parse_arguments()

    try:
        # Wait until 06:00:00 Europe/Oslo time
        utils.block_execution(year, day)
    except KeyboardInterrupt:
        logger.info("Exiting...")
        return 0

    # Setup URLs and Paths
    aoc_base_url = f"https://adventofcode.com/{year}/day/{day}"
    project_path = Path(settings.project_root, "puzzles", f"aoc-{year}-{day:02d}")
    src_path = project_path / "src" / f"aoc_{year}_{day:02d}"
    input_path = project_path / "data" / "input.txt"
    readme_path = project_path / "README.rst"

    # Every step checks its own output, so a run that failed halfway is completed
    # by the next one instead of being skipped because the folder exists.
    is_new = not project_path.exists()

    try:
        # Fetch everything before touching disk, so a failed request (expired
        # cookie, early start, network) leaves nothing half-created behind.
        puzzle_input = puzzle_title = None
        if not input_path.exists() or not readme_path.exists():
            logger.info("Fetching puzzle input and title")
            with utils.get_aoc_session() as session:
                if not input_path.exists():
                    puzzle_input = utils.fetch_puzzle_input(aoc_base_url, session)
                    time.sleep(0.3)  # Be nice to the server
                if not readme_path.exists():
                    puzzle_title = utils.fetch_puzzle_title(aoc_base_url, session)

        if is_new:
            try:
                scaffold_workspace(project_path, src_path)
            except BaseException:
                # Only ever removes a folder this run created
                logger.error(f"Setup failed, removing {project_path}")
                shutil.rmtree(project_path, ignore_errors=True)
                raise

        if puzzle_input is not None:
            logger.info("Writing puzzle input to file")
            input_path.parent.mkdir(exist_ok=True)
            input_path.write_text(puzzle_input)

        if puzzle_title is not None:
            logger.info("Writing README")
            write_readme(readme_path, puzzle_title, year, day)

        if is_new:
            logger.info("Starting VSCode")
            utils.start_vscode(project_path, src_path)

        logger.info("Starting watcher!")
        utils.start_watcher(project_path, src_path)
    except (utils.AocError, subprocess.CalledProcessError) as err:
        logger.error(err)
        return 1
    except KeyboardInterrupt:
        logger.info("Exiting...")

    return 0


if __name__ == "__main__":
    sys.exit(main())

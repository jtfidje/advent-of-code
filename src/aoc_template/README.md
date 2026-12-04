# aoc_template

Creates a puzzle folder under `puzzles/yearYYYY/dayDD`, then re-runs its tests and
solvers whenever a file in it is saved.

```sh
uv run src/aoc_template/main.py                  # today (December only)
uv run src/aoc_template/main.py 2024 5           # a specific puzzle
uv run src/aoc_template/main.py --next           # the oldest puzzle you don't have both stars for
uv run src/aoc_template/main.py --submit 1       # submit today's part 1 (also takes year and day)
uv run src/aoc_template/main.py --example 2      # paste a part 2 example (also `make example PART=2`)
uv run src/aoc_template/main.py --sync-stars     # refresh puzzles/stars.json (also `make stars`)
uv run src/aoc_template/main.py --fetch-missing  # inputs for all puzzles, i.e. after a fresh clone
```

## Setting up a puzzle

Before the puzzle is released, it waits until 06:00 Europe/Oslo. A new puzzle folder
gets:

- the puzzle input, in the gitignored `data/` folder
- `data/example_1_1.txt` from the first code block in part 1's description, and
  `data/example_2_1.txt` as a copy of it. Part 2 mostly reuses part 1's example;
  when it has its own, or the first code block is not the example, replace the file
- a `README.rst` with the title
- the files from `templates/`, with `__PKG__` replaced by the import path, i.e.
  `puzzles.year2024.day05`. Files in a puzzle can import each other with it, i.e.
  `from puzzles.year2024.day05 import utils`

Its stars are read from the puzzle page (for puzzles solved before), it is added to
the overview in the root `README.md` (also `make readme`), and its files are opened in
VSCode, in a window on the repo root where the `.venv` and `.vscode` settings are.
Running it for a puzzle that exists only fills in anything missing and starts the
watcher.

The watcher runs the puzzle's tests, real input included, then both parts.

## Stars and progress

`puzzles/stars.json` holds your stars per puzzle as AoC reports them, including
puzzles solved outside this repo. It is committed, so the overview in the root
`README.md` renders offline: stars per year, then each puzzle in the repo. It is
updated when a puzzle is set up, when `--submit` gets a correct answer, by `--next`
for the years it checks, and fully by `--sync-stars`.

`--next` goes through the years oldest first, skipping those `stars.json` already
has as complete, and checks the others against AoC's calendar. It then sets up and
watches the first puzzle without both stars.

## Adding examples

`make example PART=1` (or `--example 1`) adds an example to the puzzle you last saved
a file in, or to the year and day given. Paste the example, press Ctrl-D on an empty
line, then type its expected answer. It is saved as the part's next
`data/example_1_<n>.txt`, and the answer goes in `answers_example_1` in
`test_solutions.py`, so the example is tested right away.

`answers_example_1[i]` belongs to `example_1_<i + 1>.txt`. An example without an
answer yet (left blank, or scraped at setup) holds its place with `...`, which the
tests skip until you fill it in.

## Submitting

`--submit` runs the part's `solve()` on the real input and asks before posting the
answer. Answers are recorded in the puzzle's `data/submissions.json`, so it refuses to
resubmit a wrong answer, one outside the known too high/too low bounds, a solved part,
or anything before AoC's requested wait is over.

## Tests

`make test` (`uv run pytest`) runs the shared utils tests and every puzzle's example
tests. The real-input tests (`test_*_input`) can be slow, so they only run with
`--real-input`: `make test-all` runs everything, in parallel.

## Setup

Put your session cookie in `.env` at the repo root:

```sh
AOC_SESSION=...
# Optional: identify yourself to AoC, as it asks automated tools to
AOC_USER_AGENT="aoc_template (contact: you@example.com)"
```

The watcher requires `inotifywait` (from `inotify-tools`). Third-party packages for
puzzles go in the `puzzles` package: `uv add --package puzzles <name>`.

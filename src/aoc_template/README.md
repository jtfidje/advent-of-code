# aoc_template

Creates a puzzle folder under `puzzles/yearYYYY/dayDD`, then re-runs its tests and
solvers whenever a file in it is saved.

```sh
uv run src/aoc_template/main.py              # today (December only)
uv run src/aoc_template/main.py 2024 5       # a specific puzzle
uv run src/aoc_template/main.py --fetch-missing  # inputs for all puzzles, i.e. after a fresh clone
uv run src/aoc_template/main.py --submit 1       # submit today's part 1 (also takes year and day)
```

Before the puzzle is released, it waits until 06:00 Europe/Oslo. A new puzzle folder gets
the puzzle input, a README with the title, the files from `templates/` (with
`__PKG__` replaced by the import path, i.e. `puzzles.year2024.day05`), is added to the overview in the root
`README.md` (also `make readme`), and its files are opened in VSCode (in a window on
the repo root, where the shared `.venv` and `.vscode` settings are). Running it for a
puzzle that exists only fills in anything missing and starts the watcher.

`--submit` runs the part's `solve()` on the real input and asks before posting the
answer. Answers are recorded in the puzzle's `data/submissions.json`, so it refuses to
resubmit a wrong answer, one outside the known too high/too low bounds, a solved part,
or anything before AoC's requested wait is over.

## Setup

Put your session cookie in `.env` at the repo root:

```sh
AOC_SESSION=...
# Optional: identify yourself to AoC, as it asks automated tools to
AOC_USER_AGENT="aoc_template (contact: you@example.com)"
```

The watcher requires `inotifywait` (from `inotify-tools`).

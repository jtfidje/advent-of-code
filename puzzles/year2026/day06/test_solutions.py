import pytest

from puzzles.year2026.day06 import DATA_PATH, cleaned, part_1, part_2

# ------------------------------

answers_example_1 = [6]
answers_example_2 = [...]

answer_part_1 = 1252
answer_part_2 = ...

# ------------------------------


@pytest.mark.parametrize("i", range(len(answers_example_1)))
def test_solve_1_run_example(i: int):
    if answers_example_1[i] is ...:
        pytest.skip(f"no expected answer for example_1_{i + 1}.txt yet")
    answer = part_1.solve(DATA_PATH / f"example_1_{i + 1}.txt")
    if answer is None:
        pytest.skip("part 1 not solved yet")
    assert answer == answers_example_1[i]


@pytest.mark.parametrize("i", range(len(answers_example_2)))
def test_solve_2_run_example(i: int):
    if answers_example_2[i] is ...:
        pytest.skip(f"no expected answer for example_2_{i + 1}.txt yet")
    answer = part_2.solve(DATA_PATH / f"example_2_{i + 1}.txt")
    if answer is None:
        pytest.skip("part 2 not solved yet")
    assert answer == answers_example_2[i]


def test_solve_1_run_input():
    assert part_1.solve(DATA_PATH / "input.txt") == answer_part_1


@pytest.mark.skip()
def test_solve_2_run_input():
    assert part_2.solve(DATA_PATH / "input.txt") == answer_part_2


@pytest.mark.skip()
@pytest.mark.parametrize("i", range(len(answers_example_1)))
def test_solve_1_cleaned_example(i: int):
    if answers_example_1[i] is ...:
        pytest.skip(f"no expected answer for example_1_{i + 1}.txt yet")
    assert cleaned.solve_1(DATA_PATH / f"example_1_{i + 1}.txt") == answers_example_1[i]


@pytest.mark.skip()
@pytest.mark.parametrize("i", range(len(answers_example_2)))
def test_solve_2_cleaned_example(i: int):
    if answers_example_2[i] is ...:
        pytest.skip(f"no expected answer for example_2_{i + 1}.txt yet")
    assert cleaned.solve_2(DATA_PATH / f"example_2_{i + 1}.txt") == answers_example_2[i]


@pytest.mark.skip()
def test_solve_1_cleaned_input():
    assert cleaned.solve_1(DATA_PATH / "input.txt") == answer_part_1


@pytest.mark.skip()
def test_solve_2_cleaned_input():
    assert cleaned.solve_2(DATA_PATH / "input.txt") == answer_part_2

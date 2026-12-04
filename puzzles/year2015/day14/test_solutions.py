import pytest

from puzzles.year2015.day14 import DATA_PATH, cleaned, part_1, part_2

# ------------------------------

answers_example_1 = [1120]
answers_example_2 = [689]

answer_part_1 = 2696
answer_part_2 = 1084

# ------------------------------


@pytest.mark.parametrize("i", range(len(answers_example_1)))
def test_solve_1_run_example(i: int):
    answer = part_1.solve(DATA_PATH / f"example_1_{i + 1}.txt", travel_time=1000)
    if answer is None:
        assert True
    else:
        assert answer == answers_example_1[i]


@pytest.mark.parametrize("i", range(len(answers_example_2)))
def test_solve_2_run_example(i: int):
    answer = part_2.solve(DATA_PATH / f"example_2_{i + 1}.txt", travel_time=1000)
    if answer is None:
        assert True
    else:
        assert answer == answers_example_2[i]


def test_solve_1_run_input():
    assert part_1.solve(DATA_PATH / "input.txt", travel_time=2503) == answer_part_1


def test_solve_2_run_input():
    assert part_2.solve(DATA_PATH / "input.txt", travel_time=2503) == answer_part_2


@pytest.mark.parametrize("i", range(len(answers_example_1)))
def test_solve_1_cleaned_example(i: int):
    assert (
        cleaned.solve_1(DATA_PATH / f"example_1_{i + 1}.txt", travel_time=1000)
        == answers_example_1[i]
    )


@pytest.mark.parametrize("i", range(len(answers_example_2)))
def test_solve_2_cleaned_example(i: int):
    assert (
        cleaned.solve_2(DATA_PATH / f"example_2_{i + 1}.txt", travel_time=1000)
        == answers_example_2[i]
    )


def test_solve_1_cleaned_input():
    assert cleaned.solve_1(DATA_PATH / "input.txt", travel_time=2503) == answer_part_1


def test_solve_2_cleaned_input():
    assert cleaned.solve_2(DATA_PATH / "input.txt", travel_time=2503) == answer_part_2

import pytest

from aoc_template.examples import answer_literal, with_answer

SOURCE = """import pytest

answers_example_1 = [40]
answers_example_2 = []

answer_part_1 = ...
"""


@pytest.mark.parametrize(
    ["answer", "expected"],
    [("40", "40"), (" -7 \n", "-7"), ("007", "7"), ("abc", "'abc'"), ("", "...")],
)
def test_answer_literal(answer: str, expected: str):
    assert answer_literal(answer) == expected


def test_with_answer__appends():
    source = with_answer(SOURCE, 1, 2, "12")
    assert source == SOURCE.replace("[40]", "[40, 12]")


def test_with_answer__pads_missing_answers():
    source = with_answer(SOURCE, 2, 3, "'x'")
    assert source == SOURCE.replace(
        "answers_example_2 = []", "answers_example_2 = [..., ..., 'x']"
    )


def test_with_answer__fills_placeholder():
    source = SOURCE.replace("[40]", "[40, ...]")
    assert with_answer(source, 1, 2, "5") == SOURCE.replace("[40]", "[40, 5]")


def test_with_answer__placeholder_keeps_answer():
    assert with_answer(SOURCE, 1, 1, "...") == SOURCE


def test_with_answer__multiline_list():
    source = SOURCE.replace("[40]", "[\n    40,\n    41,\n]")
    assert with_answer(source, 1, 3, "42") == SOURCE.replace("[40]", "[40, 41, 42]")


def test_with_answer__keeps_unicode_before_list():
    source = '"æøå ★"\n' + SOURCE
    assert with_answer(source, 1, 2, "1") == '"æøå ★"\n' + SOURCE.replace(
        "[40]", "[40, 1]"
    )


def test_with_answer__missing_list():
    assert with_answer("x = 1\n", 1, 1, "2") is None

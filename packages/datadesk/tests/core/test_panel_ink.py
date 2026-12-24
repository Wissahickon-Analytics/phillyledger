import pytest

from checkedtables.columns import ColumnSpec
from checkedtables.refs import Box, Sha256
from datadesk.core.panel.ink import (
    GlyphVotes,
    KnownDigit,
    Vote,
    count_votes,
    ink_text,
    parse_votes,
    render_votes,
)
from datadesk.core.panel.reads import CellName, PanelCell
from datadesk.core.tables.catalog import entry

NAME = CellName(Sha256("a" * 64), "qcmr_cash_revenue", "grid=revenue|line=sales_tax", "m04")

CASH = {column.name: column for column in entry("qcmr_cash_revenue").eras[0].columns}["m04"]
COUNTS = {column.name: column for column in entry("qcmr_obligations").eras[0].columns}

LINE = [(1 << points) - 1 for points in range(24)]


def known(*digits: tuple[str, int]) -> list[KnownDigit]:
    return [KnownDigit(digit, LINE[points]) for digit, points in digits]


@pytest.mark.parametrize(
    ("grid", "digits", "votes"),
    [
        (0, [*[("6", 1)] * 5, *[("8", 2)] * 4, ("3", 9)], "6:5,8:4"),
        (0, [("0", 3), ("0", 4), ("9", 1)], "0:2,9:1"),
        (0, [*[("5", 1)] * 8, ("8", 7), ("3", 7)], "5:8,3:1"),
        (0, [("3", 2), ("3", 2), ("8", 1), ("8", 5)], "8:2,3:2"),
        (0, [("8", 1), ("8", 1), ("3", 1), ("3", 9)], "3:2,8:2"),
        (LINE[4], [("1", 0), ("7", 7), ("7", 4), ("1", 4), ("1", 5)], "1:3,7:2"),
    ],
    ids=[
        "a_tenth_digit_has_no_vote",
        "fewer_than_nine_all_vote",
        "the_lesser_digit_takes_the_ninth_place",
        "equal_votes_go_to_the_nearest_neighbour",
        "equal_votes_and_neighbours_go_to_the_lesser_digit",
        "points_differ_whichever_grid_is_black",
    ],
)
def test_the_votes_of_each_pinned_bitmap_are_as_written_ties_included(
    grid: int, digits: list[tuple[str, int]], votes: str
) -> None:
    for order in (digits, digits[::-1], sorted(digits)):
        assert render_votes([count_votes(grid, known(*order))]) == votes


def best(digits: str) -> list[GlyphVotes]:
    return [GlyphVotes((Vote(digit, 9),)) for digit in digits]


def read(seen: str, digits: str, column: ColumnSpec = CASH) -> str | None:
    return ink_text(PanelCell(NAME, 71, Box(0, 0, 10, 10), seen), best(digits), column)


def test_the_ink_read_keeps_the_scan_s_marks_or_gives_none() -> None:
    assert read("505.8", "5038") == "503.8"
    assert read("505,8", "5058") is None
    assert read("(12.6)", "128") == "(12.8)"
    assert read("(1,234)", "1284", COUNTS["prior_actual"]) == "(1,284)"
    assert read("12B", "128", COUNTS["prior_actual"]) == "128"
    assert read("505.8", "505") is None
    assert read("505.8", "50588") is None
    assert read("a", "0") is None


@pytest.mark.parametrize("text", ["1:9|6:5,8:4", "0:9", "none"])
def test_the_votes_of_a_read_file_come_back_as_they_were_written(text: str) -> None:
    assert render_votes(parse_votes(text)) == text


@pytest.mark.parametrize("text", ["", "6", "6:0", "6:4,8:5", "6:5,6:4", "6:5,8:5", "x:9", "1:9|"])
def test_votes_that_no_glyph_has_are_refused(text: str) -> None:
    with pytest.raises(ValueError, match=r"votes|counts"):
        parse_votes(text)

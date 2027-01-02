from decimal import Decimal

import pytest
from tests.test_p1_pages import fixture_page

from checkedtables.cells import Amount, Dash
from checkedtables.columns import ColumnSpec, NumberFormat, lanes_from_values
from checkedtables.kinds import PercentSign, SourceKind, ValueKind
from checkedtables.lex import lex_cell
from checkedtables.lines import Line, page_lines

PERCENT = ColumnSpec(
    "percent",
    "Collected",
    ValueKind.PERCENT,
    NumberFormat(decimals=None, percent=PercentSign.OPTIONAL),
)
HYPHEN = "\u2010"


def lines_of(number: int) -> tuple[Line, ...]:
    return page_lines(fixture_page(f"supplemental_2021_06_30_p{number}")).lines


@pytest.mark.parametrize(
    ("number", "starts", "value"),
    [(15, "Prior Years 5,400,000.00", "-2.75"), (18, "Other 160,000.00", "-435.43")],
)
def test_the_minus_of_a_percent_of_fy2021_is_in_its_cell(
    number: int, starts: str, value: str
) -> None:
    # SUPOP-Q77
    (line,) = (each for each in lines_of(number) if each.text.startswith(starts))
    lanes = lanes_from_values((line,))
    assert len(lanes) == 6
    words = [word for word in line.words if lanes[3].x0 <= word.box.x0 < lanes[3].x1]
    assert [word.text for word in words][0] == HYPHEN
    cell = lex_cell(words, PERCENT, SourceKind.TEXT_LAYER)
    assert isinstance(cell, Amount)
    assert cell.printed == Decimal(value)


def test_a_hyphen_alone_is_a_dash_and_stays_in_every_id_and_label_of_fy2021() -> None:
    lines = lines_of(18)
    (sweep,) = (each for each in lines if each.text.startswith("SWEEP"))
    dashes = [word for word in sweep.words if word.text == HYPHEN]
    assert len(dashes) == 5
    cells = [lex_cell([word], PERCENT, SourceKind.TEXT_LAYER) for word in dashes]
    assert all(isinstance(cell, Dash) for cell in cells)
    words = [[word.text for word in line.words] for line in lines]
    assert words[0] == ["City", "of", "Philadelphia", "Schedule", "I", HYPHEN, "D", HYPHEN, "2"]
    assert ["Locally", "Generated", "Non", HYPHEN, "Tax", "Revenue:"] in words

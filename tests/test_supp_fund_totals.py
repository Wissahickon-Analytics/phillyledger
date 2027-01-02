"""The totals of one fund, held to each other where two statements of its report print them."""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from typing import NamedTuple

import pytest
from tests.bib_statements import evidence, lines_of
from tests.supp_tables import (
    ACTIVITY_SUMMARY,
    AGENCY_CLASSES,
    FUND_CLASSES,
    REPORTS,
    REVENUE_SUMMARY,
    REVENUES,
    SOURCES,
    page,
    parsed,
    report,
)
from tests.test_bib_fund_summary import text
from tests.test_supp_prior_year import value

from checkedtables.cells import Cell
from checkedtables.table import Table
from datadesk.core.context import ParsedDocument

# Each table that prints a fund's own statement, and another that prints the same totals.
PAIRS = (
    (FUND_CLASSES, AGENCY_CLASSES),
    (FUND_CLASSES, ACTIVITY_SUMMARY),
    (REVENUES, REVENUE_SUMMARY),
    (REVENUES, SOURCES),
)
# The slots of the line that closes a fund's own statement.
LAST = ({"line": "total"}, {"line": "total_net_revenue"})


class Place(NamedTuple):
    """One total of a fund in two statements of a report, each with its table, page and amount."""

    edition: str
    fund: str
    column: str
    table: str
    page: str
    printed: str
    other_table: str
    other_page: str
    other_printed: str


class Total(NamedTuple):
    page: str
    cells: dict[str, Cell]


def totals(table: Table) -> Iterator[tuple[str, Total]]:
    """Yield each line of a statement that prints the amounts of a whole fund, by the fund's id.

    A fund's own statement has one, its last total. A summary has one for each fund, and that of
    revenues of FY2020 a second for the General Fund, its total with the Budget Stabilization
    Reserve (page 11).
    """
    own = dict(table.id.instance).get("fund")
    for row in lines_of(table):
        slots = dict(part.split("=", 1) for part in str(row.key).split("|"))
        fund = own if slots in LAST else slots.get("fund")
        if fund is not None:
            names = (column.name for column in table.columns)
            yield fund, Total(str(row.page), dict(zip(names, row.cells, strict=True)))


def places(edition: str, documents: Iterable[ParsedDocument]) -> list[tuple[Place, bool]]:
    """Return each amount that two statements print for one fund, and whether the two are equal.

    The percents are left out, since each follows from the amounts of its own line.
    """
    printed: dict[str, dict[str, list[Total]]] = defaultdict(lambda: defaultdict(list))
    for document in documents:
        for table in document.tables:
            for fund, total in totals(table):
                printed[table.id.name][fund].append(total)
    return [
        (
            Place(edition, fund, name, one, left.page, text(cell), two, right.page, text(other)),
            value(cell) == value(other),
        )
        for one, two in PAIRS
        for fund, lines in printed[one].items()
        for left in lines
        for right in printed[two][fund]
        for name, cell in left.cells.items()
        if name != "percent" and (other := right.cells.get(name)) is not None
    ]


def differing(compared: Iterable[tuple[Place, bool]]) -> list[dict[str, str]]:
    return [place._asdict() for place, equal in compared if not equal]


@pytest.mark.enable_socket
def test_two_statements_print_one_total_of_a_fund_but_where_listed() -> None:
    # SUPOP-Q117
    compared = [place for of in REPORTS for place in places(of.id(), report(of).parsed)]
    assert differing(compared) == evidence("step-12/fund_totals.tsv")
    assert len(compared) == 5111


def test_the_list_names_107_places_once_each() -> None:
    listed = evidence("step-12/fund_totals.tsv")
    assert len(listed) == 107
    assert len({tuple(line.values()) for line in listed}) == 107


def test_a_dash_in_the_summary_is_not_the_balance_of_the_fund() -> None:
    # SUPOP-Q94
    documents = [
        parsed(page(77, 2012), of=FUND_CLASSES),
        parsed(page(12, 2012), of=ACTIVITY_SUMMARY),
    ]
    compared = places("", documents)
    assert len(compared) == 6
    (line,) = differing(compared)
    assert (line["column"], line["printed"], line["other_printed"]) == (
        "unencumbered",
        "136,000.00",
        "-",
    )


def test_the_total_with_the_reserve_is_not_the_total_of_the_general_fund() -> None:
    documents = [parsed(page(23, 2020)), parsed(page(11, 2020), of=REVENUE_SUMMARY)]
    compared = places("", documents)
    assert len(compared) == 10
    assert [(line["column"], line["other_printed"]) for line in differing(compared)] == [
        ("original", "4,952,135,000.00"),
        ("final", "4,894,710,000.00"),
        ("actual", "4,867,869,075.21"),
        ("increase", "47,592,534.88"),
    ]

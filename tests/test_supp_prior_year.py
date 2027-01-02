"""The prior actuals of each supplemental report, held to the actuals of the report before."""

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from decimal import Decimal
from functools import reduce
from hashlib import sha256
from itertools import pairwise
from typing import NamedTuple

import pytest
from tests.bib_statements import evidence, lines_of
from tests.supp_tables import (
    REPORTS,
    REVENUE_SUMMARY,
    REVENUES,
    SOURCES,
    parsed,
    report,
    statements,
)
from tests.supp_tables import page as fixture
from tests.test_bib_fund_summary import text, word_changed

from checkedtables.cells import Amount, Blank, Cell
from checkedtables.table import Table
from checkedtables.words import Page


class Pair(NamedTuple):
    """A prior actual of one report and the actual of the report before that it is held to.

    Each side is a row, its page and its printed amount, and is empty where that report prints no
    such row. `kind` says how the two differ. The pairs of a kind in `GROUPED` are one line of
    ``restated.tsv`` for each report, or each fund of it, with their count and a hash of their list.
    """

    edition: str
    fund: str
    kind: str
    row: str = ""
    page: str = ""
    prior: str = ""
    before_row: str = ""
    before_page: str = ""
    before: str = ""


LISTED = (*Pair._fields, "cells", "sha256")
# no_amount: one report lacks the row, or leaves its cell blank, and the other prints no amount.
# year_before: the page prints the prior actual of the report before again.
# by_department: the report before prints one line for each department, and no category (SUPOP-Q92).
GROUPED = {"no_amount": "*", "year_before": None, "by_department": None}


class Line(NamedTuple):
    page: str
    actual: Cell
    prior: Cell


def value(cell: Cell) -> Decimal:
    return cell.printed if isinstance(cell, Amount) else Decimal(0)


def lines(table: Table | None) -> dict[str, Line]:
    """Return the two actuals of each row with values, by its key."""
    if table is None:
        return {}
    at = [
        [column.name for column in table.columns].index(name) for name in ("actual", "prior_actual")
    ]
    return {
        str(row.key): Line(str(row.page), *(row.cells[each] for each in at))
        for row in lines_of(table)
    }


def own(row: str, line: Line, of: Callable[[Line], Cell]) -> tuple[str, str, str]:
    return row, line.page, text(of(line))


def prior(line: Line) -> Cell:
    return line.prior


def actual(line: Line) -> Cell:
    return line.actual


NONE = ("", "", "")


def pairs(
    edition: str, fund: str, before: Mapping[str, Line], after: Mapping[str, Line]
) -> list[Pair]:
    """Return what the prior actuals of a fund and the actuals of the report before do not share.

    A row that only one of them prints with an amount is paired, in print order, with one of the
    same amount that only the other prints.
    """
    found: list[Pair] = []

    def add(kind: str, mine: tuple[str, str, str], theirs: tuple[str, str, str]) -> None:
        found.append(Pair(edition, fund, kind, *mine, *theirs))

    gone: dict[Decimal, list[str]] = defaultdict(list)
    for row, line in before.items():
        if row not in after:
            if value(line.actual):
                gone[value(line.actual)].append(row)
            else:
                add("no_amount", NONE, own(row, line, actual))
    by_department = not any("category=" in row for row in before) and any(
        "category=" in row for row in after
    )
    for row, line in after.items():
        mine, amount = own(row, line, prior), value(line.prior)
        if (last := before.get(row)) is None:
            if not amount:
                add("no_amount", mine, NONE)
            elif gone[amount]:
                other = gone[amount].pop(0)
                add("moved", mine, own(other, before[other], actual))
            else:
                add("alone", mine, NONE)
        elif amount != value(last.actual):
            again = amount and amount == value(last.prior)
            add("year_before" if again else "changed", mine, own(row, last, actual))
        elif isinstance(line.prior, Blank) != isinstance(last.actual, Blank):
            add("no_amount", mine, own(row, last, actual))
    for rows in gone.values():
        for row in rows:
            add("alone", NONE, own(row, before[row], actual))
    if by_department:
        kept = {"no_amount", "changed", "year_before"}
        found = [
            each if each.kind in kept else each._replace(kind="by_department") for each in found
        ]
    return found


def printed_on(page: Page) -> Iterable[tuple[str, Line]]:
    (table,) = parsed(page).tables
    return lines(table).items()


def as_listed(found: list[Pair]) -> list[tuple[str, ...]]:
    """Return the lines of ``restated.tsv`` but their causes."""
    grouped: dict[tuple[str, str, str], list[Pair]] = defaultdict(list)
    single: list[tuple[str, ...]] = []
    for each in found:
        if each.kind in GROUPED:
            grouped[each.edition, GROUPED[each.kind] or each.fund, each.kind].append(each)
        else:
            single.append((*each, "1", ""))
    listed = []
    for at, group in grouped.items():
        held = sha256("\n".join(sorted("\t".join(each) for each in group)).encode()).hexdigest()
        listed.append((*Pair(*at, row="*"), str(len(group)), held))
    return sorted((*listed, *single))


INTEREST = "category=locally_generated_non_tax|department=phl_dept_water|label={} earnings"
WAS = (INTEREST.format("interest"), "82", "1,892,151.68")


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        pytest.param({}, [], id="nothing"),
        pytest.param(
            {"1,892,151.68": "1,892,151.86"},
            [("changed", WAS[0], "82", "1,892,151.86", *WAS)],
            id="another_amount",
        ),
        pytest.param(
            {"Interest": "Interests"},
            [("moved", INTEREST.format("interests"), "82", "1,892,151.68", *WAS)],
            id="another_name",
        ),
        pytest.param(
            {"1,892,151.68": "1,892,151.86", "Interest": "Interests"},
            [
                ("alone", INTEREST.format("interests"), "82", "1,892,151.86", *NONE),
                ("alone", *NONE, *WAS),
            ],
            id="both",
        ),
    ],
)
def test_a_prior_actual_that_the_report_before_does_not_print_is_found(
    words: dict[str, str], expected: list[tuple[str, ...]]
) -> None:
    printed = {row: line._replace(actual=line.prior) for row, line in printed_on(fixture(82))}
    changed = reduce(lambda of, word: word_changed(of, *word), words.items(), fixture(82))
    assert [each[2:] for each in pairs("", "", printed, dict(printed_on(changed)))] == expected


def test_a_prior_actual_of_two_years_before_is_named_as_one() -> None:
    printed = dict(printed_on(fixture(82)))
    assert [(each.kind, each.row) for each in pairs("", "", printed, printed)] == [
        ("year_before", row) for row in printed
    ]


@pytest.mark.enable_socket
def test_last_years_column_is_the_report_before() -> None:
    listed = evidence("step-12/restated.tsv")
    for of in (REVENUES, SOURCES, REVENUE_SUMMARY):
        found = []
        for before, after in pairwise(REPORTS):
            last, this = statements(report(before), of), statements(report(after), of)
            for fund in sorted({*last, *this}):
                found += pairs(after.id(), fund, lines(last.get(fund)), lines(this.get(fund)))
        own = [line for line in listed if line["table"] == of]
        assert as_listed(found) == [tuple(line[field] for field in LISTED) for line in own]
    assert all(line["cause"].strip() for line in listed)

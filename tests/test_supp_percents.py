"""Each printed percent of the supplemental reports that its actual and final budget do not give."""

from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
from itertools import pairwise
from typing import NamedTuple

import pytest
from tests.bib_statements import evidence
from tests.supp_tables import REPORTS, checked, page, report, statements
from tests.test_bib_fund_summary import text, word_changed

from checkedtables.cells import Amount
from checkedtables.checks.engine import Outcome, Result
from checkedtables.table import Row, Table
from datadesk.core.checks.run import CheckedEdition

FINAL, ACTUAL, PERCENT, PRIOR = 1, 2, 3, 4


class Miss(NamedTuple):
    """A printed percent that is not its actual over its final budget.

    `kind` says what the page prints in its place. The percents of 0.00 with no budget are one
    line of ``percents.tsv`` for each report, with their count and a hash of their list.
    """

    edition: str
    fund: str
    kind: str
    row: str = ""
    page: str = ""
    actual: str = ""
    final: str = ""
    percent: str = ""
    ratio: str = ""


LISTED = (*Miss._fields, "cells", "sha256")


def percents(of: Table | None) -> dict[str, Decimal]:
    """Return the amount that each row prints in the percent column."""
    printed = {} if of is None else {str(row.key): row.cells[PERCENT] for row in of.rows}
    return {row: cell.printed for row, cell in printed.items() if isinstance(cell, Amount)}


def ratio_of(result: Result) -> Decimal | None:
    """Return what the actual over the final budget gives, or None with no final budget."""
    percent, residual = result.total.value, result.residual
    return None if percent is None or residual is None else percent - residual


def kind_of(result: Result, row: Row, of: Table, last: Table | None) -> str:
    """Return what a percent is when it is not its ratio.

    Returns
    -------
    str
        ``no_budget`` for 0.00 beside no final budget, ``half`` for a ratio halfway between two
        prints that is rounded away from zero, ``year_before`` where the statement prints every
        percent of the report before again, ``zero`` for 0.00 beside a budget and an actual,
        ``sum`` for the sum of the percents that a total adds, ``amount`` for one of the row's two
        actuals in this report or the one before, and ``other``.
    """
    percent, ratio = result.total.value, ratio_of(result)
    assert percent is not None
    if ratio is None and percent == 0:
        return "no_budget"
    if ratio is not None and abs(percent) - abs(ratio) == result.bound:
        return "half"
    if percents(of) == percents(last):
        return "year_before"
    if percent == 0:
        return "zero"
    shares = []
    for part in of.children(row.key):
        final, actual, printed = (part.cells[at] for at in (FINAL, ACTUAL, PERCENT))
        if isinstance(printed, Amount) and isinstance(final, Amount) and final.printed:
            assert isinstance(actual, Amount)
            shares.append(100 * actual.printed / final.printed)
    if shares and round(sum(shares), 2) == percent:
        return "sum"
    before = None if last is None else last.row(row.key)
    actuals = [cells.cells[at] for cells in (row, before) if cells for at in (ACTUAL, PRIOR)]
    if percent in {cell.printed for cell in actuals if isinstance(cell, Amount)}:
        return "amount"
    return "other"


def misses(edition: CheckedEdition, last: CheckedEdition | None) -> list[Miss]:
    tables = {str(table.id): (fund, table) for fund, table in statements(edition).items()}
    before = {} if last is None else statements(last)
    found = []
    for result in edition.report.results:
        if result.key.check_id != "percent_collected" or result.outcome is Outcome.PASS:
            continue
        if str(result.key.table) not in tables:
            continue
        fund, of = tables[str(result.key.table)]
        assert result.key.row is not None
        row = of.row(result.key.row)
        assert row is not None
        if not isinstance(row.cells[PERCENT], Amount):
            continue
        ratio = ratio_of(result)
        found.append(
            Miss(
                edition.version.edition.id(),
                fund,
                kind_of(result, row, of, before.get(fund)),
                str(row.key),
                str(row.page),
                *(text(row.cells[at]) for at in (ACTUAL, FINAL, PERCENT)),
                "" if ratio is None else f"{ratio:.4f}",
            )
        )
    return found


def as_listed(found: list[Miss]) -> list[tuple[str, ...]]:
    """Return the lines of ``percents.tsv`` but their causes."""
    grouped: dict[str, list[Miss]] = defaultdict(list)
    for each in found:
        if each.kind == "no_budget":
            grouped[each.edition].append(each)
    lines = [(*each, "1", "") for each in found if each.kind != "no_budget"]
    for edition, group in grouped.items():
        held = sha256("\n".join(sorted("\t".join(each) for each in group)).encode()).hexdigest()
        lines.append((*Miss(edition, "*", "no_budget", "*"), str(len(group)), held))
    return sorted(lines)


INTEREST = "category=locally_generated_non_tax|department=phl_dept_water|label=interest earnings"
TOTAL = "line=total_net_revenue"


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        pytest.param({}, [], id="nothing"),
        pytest.param({"13.33": "0.00"}, [("zero", INTEREST, "13.3258")], id="zero"),
        pytest.param(
            {"1,900,000.00": "-", "13.33": "0.00"}, [("no_budget", INTEREST, "")], id="no_budget"
        ),
        pytest.param({"1,900,000.00": "-"}, [("other", INTEREST, "")], id="a_share_of_no_budget"),
        pytest.param(
            {"253,189.56": "253,365.00", "13.33": "13.34"},
            [("half", INTEREST, "13.3350")],
            id="half_up",
        ),
        pytest.param(
            {"253,189.56": "253,365.00"}, [("other", INTEREST, "13.3350")], id="half_down"
        ),
        pytest.param({"101.55": "123.58"}, [("sum", TOTAL, "101.5454")], id="sum"),
        pytest.param({"13.33": "1,892,151.68"}, [("amount", INTEREST, "13.3258")], id="amount"),
        pytest.param({"13.33": "13.34"}, [("other", INTEREST, "13.3258")], id="other"),
    ],
)
def test_a_percent_that_is_not_its_ratio_is_named(
    words: dict[str, str], expected: list[tuple[str, ...]]
) -> None:
    of = page(82)
    for old, new in words.items():
        of = word_changed(of, old, new)
    assert [(each.kind, each.row, each.ratio) for each in misses(checked(of), None)] == expected


def test_the_percents_of_the_report_before_are_named_as_such() -> None:
    of = checked(word_changed(page(82), "13.33", "13.34"))
    assert [(each.kind, each.row) for each in misses(of, of)] == [("year_before", INTEREST)]
    assert [(each.kind, each.row) for each in misses(of, checked(page(82)))] == [
        ("other", INTEREST)
    ]


@pytest.mark.enable_socket
def test_each_percent_that_is_not_its_ratio_is_listed() -> None:
    found = misses(report(REPORTS[0]), None)
    for last, this in pairwise(REPORTS):
        found += misses(report(this), report(last))
    listed = evidence("step-12/percents.tsv")
    assert as_listed(found) == [tuple(line[field] for field in LISTED) for line in listed]
    assert all(line["cause"].strip() for line in listed)

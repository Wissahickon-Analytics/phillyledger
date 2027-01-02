"""Each printed percent of the operating tables but net revenue that its own row does not give."""

from collections import Counter
from decimal import Decimal
from itertools import pairwise
from typing import NamedTuple

import pytest
from tests.bib_statements import evidence
from tests.supp_tables import (
    ACTIVITY_SUMMARY,
    AGENCY_CLASSES,
    FUND_CLASSES,
    REPORTS,
    REVENUES,
    SOURCES,
    checked,
    page,
    report,
)
from tests.test_bib_fund_summary import text, word_changed

from checkedtables.cells import Amount, Dash
from checkedtables.checks.engine import Outcome, Result
from checkedtables.table import Row, Table
from datadesk.core.checks.run import CheckedEdition

NO_BUDGET = "no_budget"


class Miss(NamedTuple):
    """A printed percent that is not its obligations, or its actual, over its final budget.

    `kind` says what the page prints in its place, as `kind_of` gives it.
    """

    table: str
    edition: str
    fund: str
    kind: str
    row: str
    page: str
    part: str
    final: str
    percent: str
    ratio: str


def amount(of: Table, row: Row | None, column: str) -> Decimal | None:
    """Return the amount that a row prints in a column, a dash as zero, or None without one."""
    names = [each.name for each in of.columns]
    if row is None or column not in names:
        return None
    cell = row.cells[names.index(column)]
    if isinstance(cell, Amount):
        return cell.printed
    return Decimal(0) if isinstance(cell, Dash) else None


def spent(of: Table) -> str:
    """Return the column that the percent divides: the obligations, or the actual of a revenue."""
    return next(each.name for each in of.columns if each.name in {"obligations", "actual"})


def share(of: Table, row: Row, part: str, whole: str) -> Decimal | None:
    """Return what the amount of one column is of another's, as a percent."""
    top, bottom = amount(of, row, part), amount(of, row, whole)
    return None if top is None or not bottom else 100 * top / bottom


def kind_of(result: Result, row: Row, of: Table, last: Table | None) -> str:
    """Return what a percent is when it is not its ratio.

    Returns
    -------
    str
        ``no_budget`` for 0.00 with no budget or nothing obligated to divide, ``no_amounts`` for
        another percent there, ``zero`` for 0.00 beside both, ``half`` for a ratio halfway between
        two prints that is rounded away from zero, ``sum`` for the sum of the percents that a total
        adds, ``original`` for the share of the original budget, ``unencumbered`` for the share
        that is left, ``year_before`` for the percent that the report before prints in the row, and
        ``other``.
    """
    percent, residual = result.total.value, result.residual
    assert percent is not None
    if residual is None:
        return NO_BUDGET if percent == 0 else "no_amounts"
    if percent == 0:
        return "zero"
    if abs(percent) - abs(percent - residual) == result.bound:
        return "half"
    parts = [share(of, part, spent(of), "final") for part in of.children(row.key)]
    if parts and round(sum(each or Decimal(0) for each in parts), 2) == percent:
        return "sum"
    before = None if last is None else amount(last, last.row(row.key), "percent")
    for kind, given in (
        ("original", share(of, row, spent(of), "original")),
        ("unencumbered", share(of, row, "unencumbered", "final")),
        ("year_before", before),
    ):
        if given is not None and round(given, 2) == percent:
            return kind
    return "other"


def misses(edition: CheckedEdition, last: CheckedEdition | None) -> list[Miss]:
    tables = {each.id: each for document in edition.parsed for each in document.tables}
    before = {
        each.id: each for document in (last.parsed if last else ()) for each in document.tables
    }
    found = []
    for result in edition.report.results:
        if (
            result.key.check_id not in {"percent_collected", "percent_obligated"}
            or result.outcome is Outcome.PASS
            or result.key.table.name == REVENUES
        ):
            continue
        of = tables[result.key.table]
        assert result.key.row is not None
        row = of.row(result.key.row)
        assert row is not None
        printed = [each.name for each in of.columns]
        part, final, percent = (
            row.cells[printed.index(name)] for name in (spent(of), "final", "percent")
        )
        if not isinstance(percent, Amount):
            continue
        ratio = share(of, row, spent(of), "final")
        found.append(
            Miss(
                of.id.name,
                edition.version.edition.id(),
                str(dict(of.id.instance).get("fund", "")),
                kind_of(result, row, of, before.get(of.id)),
                str(row.key),
                str(row.page),
                text(part),
                text(final),
                text(percent),
                "" if ratio is None else f"{ratio:.4f}",
            )
        )
    return found


WATER = "fund=phl_fund_water|fund_group=enterprise_funds"
SPECIAL = "fund_group=special_revenue_funds|line=total"
ENTERPRISE = "fund_group=enterprise_funds|line=total"


@pytest.mark.parametrize(
    ("words", "row", "expected"),
    [
        pytest.param({}, ENTERPRISE, "sum", id="sum"),
        pytest.param({"92.89": "0.00"}, WATER, "zero", id="zero"),
        pytest.param({"92.89": "92.88"}, WATER, "other", id="other"),
        pytest.param({"613,290,489.89": "613,263,924.00"}, WATER, "half", id="half"),
        pytest.param({"79.30": "78.48"}, SPECIAL, "original", id="original"),
        pytest.param({"79.30": "20.69"}, SPECIAL, "unencumbered", id="unencumbered"),
    ],
)
def test_a_percent_that_its_row_does_not_give_is_named(
    words: dict[str, str], row: str, expected: str
) -> None:
    of = page(12, 2012)
    for old, new in words.items():
        of = word_changed(of, old, new)
    found = {each.row: each.kind for each in misses(checked(of, of=ACTIVITY_SUMMARY), None)}
    assert found == {ENTERPRISE: "sum", row: expected}


def test_the_percent_of_the_report_before_is_named_as_such() -> None:
    of = checked(word_changed(page(12, 2012), "92.89", "92.88"), of=ACTIVITY_SUMMARY)
    last = checked(page(12, 2012), of=ACTIVITY_SUMMARY)
    assert [(each.row, each.kind) for each in misses(of, of)][0] == (WATER, "year_before")
    assert [(each.row, each.kind) for each in misses(of, last)][0] == (WATER, "other")


@pytest.mark.enable_socket
def test_each_percent_that_its_row_does_not_give_is_listed() -> None:
    found = misses(report(REPORTS[0]), None)
    for last, this in pairwise(REPORTS):
        found += misses(report(this), report(last))
    listed = [Miss(**line) for line in evidence("step-12/other_percents.tsv")]
    assert sorted(each for each in found if each.kind != NO_BUDGET) == listed
    assert Counter(each.table for each in found if each.kind == NO_BUDGET) == {
        SOURCES: 2,
        FUND_CLASSES: 5,
        AGENCY_CLASSES: 125,
    }

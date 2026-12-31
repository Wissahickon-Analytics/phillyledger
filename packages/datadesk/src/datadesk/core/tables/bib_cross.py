"""Checks across the Budget in Brief's fund statements (design section 5.4).

A book prints a Summary of Operating Budget for each fund and one for all of them, and a schedule
for each line of revenue that a fund has. So a schedule's last total is a line of its fund's summary
(BIB-Q43), and a line of the summary of all funds adds up that line of each fund. Where a page
breaks one of the two, an acknowledgment says so (BIB-Q56, BIB-Q57).
"""

from collections.abc import Sequence
from itertools import product

from checkedtables.checks.dsl import EXACT, CellSel, CellsEqual, CheckSet, declare
from checkedtables.table import RowKey, RowKind, Table, TableId
from datadesk.core.tables.bib_common import FUND
from datadesk.core.vocab import ALL

MEASURES = ("actual", "original_budget", "current_estimate", "budget", "increase")
_SUMMARY, _SCHEDULE = "bib_fund_summary", "bib_revenue_schedule"
_TOTAL = RowKey.of(line="total")


def cross_checks(tables: Sequence[Table]) -> CheckSet:
    """Declare that each schedule feeds its fund's summary, and that the funds add up to all funds.

    Both are exact, in every column but the percent. ``schedule_feeds_summary`` leaves the
    summary's line less the schedule's total, and ``funds_sum_to_all_funds`` the line of all funds
    less the funds that print it. In FY2024 all funds and the General Fund print two advances lines
    and every other fund prints the second alone, whose key says so, so each of the two lines is
    held to its own funds (BIB-Q41).

    A schedule whose fund has no summary or no such line, a schedule with no total, and a fund's
    line that the summary of all funds lacks each name a cell that no table holds, which stops the
    gate.
    """
    checks = declare("bib_cross", tolerance=EXACT)
    schedules = [table.id for table in tables if table.id.name == _SCHEDULE]
    for schedule, column in product(schedules, MEASURES):
        line = CellSel(
            _summary(schedule.part(FUND)), RowKey.of(line=schedule.part("category")), column
        )
        total = CellSel(schedule, _TOTAL, column)
        checks = checks.add(CellsEqual("schedule_feeds_summary", (line,), (total,)))
    all_funds = _summary(ALL)
    funds = [table for table in tables if table.id.name == _SUMMARY and table.id != all_funds]
    lines = dict.fromkeys(
        row.key for fund in funds for row in fund.rows if row.kind is not RowKind.HEADING
    )
    for key, column in product(lines, MEASURES):
        parts = tuple(CellSel(fund.id, key, column) for fund in funds if fund.row(key) is not None)
        checks = checks.add(
            CellsEqual("funds_sum_to_all_funds", (CellSel(all_funds, key, column),), parts)
        )
    return checks


def _summary(fund: str) -> TableId:
    return TableId(_SUMMARY, ((FUND, fund),))

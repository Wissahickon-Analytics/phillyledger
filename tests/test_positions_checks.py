from collections import Counter

from checkedtables.checks.engine import FailureKey, Operand, Outcome, run_checks
from packages.datadesk.tests.fixtures.p1 import RUNS
from tests.test_qcmr_positions import context, table_of

from checkedtables.table import RowKey, RowKind, Table, TableId
from datadesk.core.tables.qcmr_positions import checks_for

FUND_COLUMNS = tuple(
    f"{group}_{fund}"
    for group in ("prior", "adopted", "actual")
    for fund in ("general", "other", "total")
)
ALL_COLUMNS = (*FUND_COLUMNS, "over_under")
ROW_CHECKS = (
    ("fund_split_prior", "prior_total", ("prior_general", "prior_other")),
    ("fund_split_adopted", "adopted_total", ("adopted_general", "adopted_other")),
    ("fund_split_actual", "actual_total", ("actual_general", "actual_other")),
    ("variance", "over_under", ("adopted_total", "actual_total")),
)
CellAt = tuple[TableId, RowKey, str]
Instance = tuple[CellAt, tuple[CellAt, ...]]


def at(operand: Operand) -> CellAt:
    return (operand.table, operand.row, operand.column)


def expected_instances(table: Table) -> dict[FailureKey, Instance]:
    found: dict[FailureKey, Instance] = {}

    def add(check: str, row: RowKey, column: str, parts: list[tuple[RowKey, str]]) -> None:
        key = FailureKey(table.doc_sha256, check, table.id, row, column)
        assert key not in found, key
        found[key] = ((table.id, row, column), tuple(sorted((table.id, *p) for p in parts)))

    for check, total, parts in ROW_CHECKS:
        for row in table.rows:
            add(check, row.key, total, [(row.key, part) for part in parts])
    parents = [row for row in table.rows if row.kind is RowKind.SUBTOTAL]
    assert len(parents) == 3
    for parent in parents:
        children = [row for row in table.rows if row.parent == parent.key]
        assert [child.kind for child in children] == [RowKind.BREAKDOWN] * 2, parent.key
        for column in ALL_COLUMNS:
            add("civilian_plus_uniform", parent.key, column, [(c.key, column) for c in children])
    (root,) = [row for row in table.rows if row.kind is RowKind.TOTAL]
    under_root = [row for row in table.rows if row.parent == root.key]
    for column in FUND_COLUMNS:
        add("all_funds_total", root.key, column, [(row.key, column) for row in under_root])
    return found


def test_each_positions_check_evaluates_in_every_edition() -> None:
    evaluated = 0
    for run in RUNS:
        table = table_of(run.edition)
        report = run_checks([table], [checks_for("p1_ten_columns", context(run.edition).period)])
        expected = expected_instances(table)
        keys = [result.key for result in report.results]
        assert sorted(set(expected) - set(keys)) == [], run.edition
        assert sorted(set(keys) - set(expected)) == [], run.edition
        assert [key for key, count in Counter(keys).items() if count > 1] == [], run.edition
        for result in report.results:
            got = (at(result.total), tuple(sorted(at(part) for part in result.parts)))
            assert got == expected[result.key], (run.edition, result.key)
            assert result.outcome is Outcome.PASS, (run.edition, result)
        assert report.findings == (), run.edition
        evaluated += len(report.results)
    assert evaluated == 4 * 1_174 + 600 + 180

from collections import Counter
from dataclasses import replace

from packages.datadesk.tests.fixtures.p1 import RUNS
from tests.test_qcmr_positions import context, table_of

from checkedtables.cells import Amount
from checkedtables.checks.engine import FailureKey, Operand, Outcome, run_checks
from checkedtables.table import Row, RowKey, RowKind, Table, TableId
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


def planted(table: Table, cell: CellAt) -> Table:
    _, key, column = cell
    index = [each.name for each in table.columns].index(column)

    def one_more(row: Row) -> Row:
        if row.key != key:
            return row
        amount = row.cells[index]
        assert isinstance(amount, Amount), cell
        cells = list(row.cells)
        cells[index] = replace(amount, printed=amount.printed + 1)
        return replace(row, cells=tuple(cells))

    return replace(table, rows=tuple(one_more(row) for row in table.rows))


def first_totals(expected: dict[FailureKey, Instance]) -> list[CellAt]:
    totals: dict[str, CellAt] = {}
    for key, (total, _) in expected.items():
        totals.setdefault(key.check_id, total)
    return list(totals.values())


def test_each_positions_check_evaluates_in_every_edition() -> None:
    evaluated = 0
    for run in RUNS:
        table = table_of(run.edition)
        checks = [checks_for("p1_ten_columns", context(run.edition).period)]
        report = run_checks([table], checks)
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
        totals = first_totals(expected)
        assert len(totals) == 6, run.edition
        for cell in totals:
            moved = run_checks([planted(table, cell)], checks)
            reads = {key for key, (total, parts) in expected.items() if cell in (total, *parts)}
            assert [result.key for result in moved.results] == keys, (run.edition, cell)
            for result in moved.results:
                if result.key in reads:
                    assert result.outcome is Outcome.FAIL, (run.edition, cell, result)
                    assert result.residual in (1, -1), (run.edition, cell, result)
                else:
                    assert result.outcome is Outcome.PASS, (run.edition, cell, result)
        evaluated += len(report.results)
    assert evaluated == 4 * 1_174 + 600 + 180

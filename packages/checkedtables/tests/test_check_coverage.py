from hypothesis import given
from hypothesis import strategies as st
from packages.checkedtables.tests.built import (
    BLANK,
    DASH,
    ROOT,
    SHA,
    ZERO,
    T,
    key,
    n,
    root,
    row,
    table,
)

from checkedtables.cells import Amount
from checkedtables.checks.coverage import check_coverage
from checkedtables.checks.dsl import (
    EXACT,
    AllRows,
    CellSel,
    CellsEqual,
    CheckSet,
    ColumnSum,
    Plus,
    RowDifference,
    declare,
)
from checkedtables.checks.engine import run_checks
from checkedtables.table import RowKey, RowKind, Severity, Table, TableId

NAMES = ("budget", "actual", "remaining")
SUBJECT = f"{SHA[:8]}:t"


def table_without_column(name: str) -> Table:
    columns = tuple(column for column in NAMES if column != name)
    return table(root(n("5"), n("3")), row("a", n("5"), n("3")), columns=columns)


def checks_naming(column: str) -> CheckSet:
    return declare("t", EXACT).add(RowDifference(column, "budget", "actual", result=column))


def test_unevaluated_check_blocks() -> None:  # MSCH-Q14, change 1
    report = run_checks([table_without_column("remaining")], [checks_naming("remaining")])
    assert [f.code for f in report.findings] == ["check_not_evaluated"]


def test_an_unevaluated_check_names_its_table_and_its_id() -> None:
    report = run_checks([table_without_column("remaining")], [checks_naming("remaining")])
    [finding] = report.findings
    assert (finding.severity, finding.subject, finding.page) == (
        Severity.BLOCK,
        f"{SUBJECT}:remaining",
        None,
    )


def test_a_check_of_another_table_is_not_in_scope() -> None:
    elsewhere = declare("elsewhere", EXACT).add(
        RowDifference("remaining", "budget", "actual", result="remaining")
    )
    assert run_checks([table_without_column("remaining")], [elsewhere]).findings == ()


def test_a_check_whose_every_result_misses_an_operand_blocks() -> None:
    unprinted = table(root(n("5"), n("3")), row("a", n("5"), n("3")), columns=NAMES)
    report = run_checks([unprinted], [checks_naming("remaining")])
    assert [(f.severity, f.code, f.subject) for f in report.findings] == [
        (Severity.BLOCK, "check_all_missing", f"{SUBJECT}:remaining")
    ]


def test_a_check_with_one_result_that_is_not_missing_is_not_all_missing() -> None:
    one = table(root(n("5"), n("3"), n("2")), row("a", n("5"), n("3")), columns=NAMES)
    assert run_checks([one], [checks_naming("remaining")]).findings == ()


def test_a_cells_equal_that_finds_no_cell_blocks_on_each_table_it_names() -> None:
    summary = table(root(n("9")), table_id=TableId("summary"))
    schedule = table(row("a", n("9")), table_id=TableId("schedule"))
    check = CellsEqual(
        "feeds",
        left=(CellSel(summary.id, ROOT, "total"),),
        right=(CellSel(schedule.id, key("lost"), "total"),),
    )
    report = run_checks([summary, schedule], [declare("cross", EXACT).add(check)])
    assert [(f.code, f.subject) for f in report.findings] == [
        ("check_not_evaluated", f"{SHA[:8]}:schedule:feeds"),
        ("check_not_evaluated", f"{SHA[:8]}:summary:feeds"),
    ]


def without_parts(rows: Table, checks: list[CheckSet]) -> list[tuple[Severity, str, int | None]]:
    findings = check_coverage([rows], checks, ())
    return [(f.severity, f.subject, f.page) for f in findings if f.code == "total_without_parts"]


def test_a_subtotal_with_a_number_and_no_children_blocks() -> None:
    lone = table(root(BLANK), row("lone", n("4"), kind=RowKind.SUBTOTAL, page=3))
    assert without_parts(lone, []) == [(Severity.BLOCK, f"{SUBJECT}:line=lone", 3)]


def test_a_total_that_a_column_sum_or_a_cells_equal_names_is_not_without_parts() -> None:
    lone = table(root(n("4")), row("a", BLANK, kind=RowKind.HEADING, parent=None))
    summed = ColumnSum("sum", ROOT, (Plus(AllRows()),), ("total",))
    by_sum = declare("t", EXACT).add(summed)
    by_cells = declare("cross", EXACT).add(
        CellsEqual("feeds", (CellSel(T, ROOT, "total"),), (CellSel(T, key("a"), "total"),))
    )
    flagged = [(Severity.BLOCK, f"{SUBJECT}:line=root", 1)]
    assert without_parts(lone, []) == flagged
    assert without_parts(lone, [declare("elsewhere", EXACT).add(summed)]) == flagged
    assert without_parts(lone, [by_sum]) == []
    assert without_parts(lone, [by_cells]) == []


def test_a_total_that_holds_no_number_is_not_without_parts() -> None:
    assert without_parts(table(root(DASH, ZERO, BLANK)), []) == []


NAMES_OF_ROWS = ("r0", "r1", "r2", "r3", "r4")
row_cells = st.sampled_from((BLANK, DASH, ZERO, n("1")))
named_keys = st.lists(st.sampled_from(NAMES_OF_ROWS).map(key), max_size=3)
table_ids = st.sampled_from((T, TableId("other")))


@st.composite
def tree_tables(draw: st.DrawFn) -> Table:
    rows = tuple(
        row(
            name,
            draw(row_cells),
            kind=draw(st.sampled_from(RowKind)),
            parent=draw(st.none() | st.sampled_from(NAMES_OF_ROWS[:index]).map(key))
            if index
            else None,
        )
        for index, name in enumerate(NAMES_OF_ROWS)
    )
    return table(*rows, columns=("total",))


def column_sums(name: str, totals: list[RowKey]) -> CheckSet:
    checks = declare(name, EXACT)
    for index, total in enumerate(totals):
        checks = checks.add(ColumnSum(f"sum{index}", total, (Plus(AllRows()),), ("total",)))
    return checks


@given(
    rows=tree_tables(),
    summed=named_keys,
    elsewhere=named_keys,
    left=st.lists(st.tuples(table_ids, st.sampled_from(NAMES_OF_ROWS).map(key)), max_size=3),
    right=st.lists(st.tuples(table_ids, st.sampled_from(NAMES_OF_ROWS).map(key)), max_size=3),
)
def test_every_total_has_children_holds_no_number_or_is_named_as_a_total(
    rows: Table,
    summed: list[RowKey],
    elsewhere: list[RowKey],
    left: list[tuple[TableId, RowKey]],
    right: list[tuple[TableId, RowKey]],
) -> None:
    cells = declare("cross", EXACT).add(
        CellsEqual(
            "feeds",
            tuple(CellSel(each, at, "total") for each, at in left),
            tuple(CellSel(each, at, "total") for each, at in right),
        )
    )
    checks = [column_sums("t", summed), column_sums("other", elsewhere), cells]
    flagged = {
        f.subject for f in run_checks([rows], checks).findings if f.code == "total_without_parts"
    }
    named = {*summed, *(at for each, at in left if each == T)}
    for each in rows.rows:
        has_children = any(other.parent == each.key for other in rows.rows)
        has_number = any(isinstance(cell, Amount) for cell in each.cells)
        unchecked = (
            each.kind in (RowKind.TOTAL, RowKind.SUBTOTAL)
            and has_number
            and not has_children
            and each.key not in named
        )
        assert (f"{SUBJECT}:{each.key}" in flagged) is unchecked, each

from dataclasses import replace
from decimal import Context, DecimalException, Subnormal, localcontext

import pytest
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
from checkedtables.checks.acks import match_acknowledgments
from checkedtables.checks.coverage import check_coverage
from checkedtables.checks.dsl import (
    EXACT,
    AllRows,
    CellSel,
    CellsEqual,
    CheckSet,
    ColumnSum,
    Plus,
    Ratio,
    RowDifference,
    declare,
)
from checkedtables.checks.engine import Outcome, evaluate, run_checks
from checkedtables.table import Row, RowKey, RowKind, Severity, Table, TableId

NAMES = ("budget", "actual", "remaining")
PERCENT = Ratio("percent", "actual", "budget", "percent", zero_bases=("original",))
UNBUDGETED = root(n("3"), ZERO, DASH, ZERO)
UNCOLLECTED = root(ZERO, n("5"), DASH, n("5"))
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


def gate_of(
    check: Ratio | RowDifference, other: Row, first: Row = UNBUDGETED
) -> tuple[list[tuple[Severity, str, str]], bool]:
    """Return the findings of a check over a heading and two rows, and whether its gate passes.

    Unless another is given, the first row prints a dash over a zero budget, and its original
    budget is zero too.
    """
    heading = row("heading", BLANK, kind=RowKind.HEADING, parent=None)
    columns = ("actual", "budget", "percent", "original")
    rows = table(heading, first, other, columns=columns)
    report = run_checks([rows], [declare("t", EXACT).add(check)])
    gate = match_acknowledgments(report, [], frozenset({SHA}))
    return [(f.severity, f.code, f.subject) for f in report.findings], gate.passed


def test_a_ratio_whose_every_row_is_a_dash_over_a_zero_budget_warns() -> None:
    assert gate_of(PERCENT, row("a", n("3"), n("0"), DASH, ZERO)) == (
        [(Severity.WARN, "check_all_missing", f"{SUBJECT}:percent")],
        True,
    )


@pytest.mark.parametrize(
    "other",
    [
        pytest.param(row("a", n("3"), n("5"), DASH, ZERO), id="a_budget_that_is_not_zero"),
        pytest.param(row("a", n("3"), BLANK, DASH, ZERO), id="a_blank_budget"),
        pytest.param(row("a", n("3"), DASH, DASH, ZERO), id="a_dash_that_no_rule_reads_as_zero"),
        pytest.param(row("a", n("3"), ZERO, n("3"), ZERO), id="a_number_for_the_percent"),
        pytest.param(row("a", n("3"), ZERO, BLANK, ZERO), id="a_blank_percent"),
        pytest.param(row("a", BLANK, BLANK, DASH, ZERO), id="a_blank_budget_that_gives_no_result"),
        pytest.param(row("a"), id="a_row_of_blanks_that_is_no_heading"),
        pytest.param(row("a", n("3"), ZERO, DASH, n("1")), id="an_original_budget_of_one"),
        pytest.param(row("a", n("3"), ZERO, DASH, BLANK), id="a_blank_original_budget"),
        pytest.param(
            row("a", BLANK, BLANK, BLANK, n("1"), kind=RowKind.HEADING),
            id="a_heading_that_prints_an_original_budget",
        ),
        pytest.param(
            row("a", n("3"), kind=RowKind.HEADING), id="a_heading_that_prints_an_actual_alone"
        ),
    ],
)
def test_a_ratio_with_one_row_that_is_no_dash_over_a_zero_budget_blocks(other: Row) -> None:
    assert gate_of(replace(PERCENT, severity=Severity.WARN), other) == (
        [(Severity.BLOCK, "check_all_missing", f"{SUBJECT}:percent")],
        False,
    )


@pytest.mark.parametrize(
    "named",
    [
        pytest.param((), id="no_column"),
        pytest.param(("original", "estimate"), id="a_column_that_the_table_lacks"),
    ],
)
def test_a_ratio_of_dashes_over_zero_blocks_unless_it_names_columns_of_the_table(
    named: tuple[str, ...],
) -> None:
    dashes = row("a", n("3"), n("0"), DASH, ZERO)
    assert gate_of(replace(PERCENT, zero_bases=named), dashes) == (
        [(Severity.BLOCK, "check_all_missing", f"{SUBJECT}:percent")],
        False,
    )


@pytest.mark.parametrize(
    "other",
    [
        pytest.param(row("a", ZERO, n("5"), DASH, n("5")), id="a_dash_for_the_actual"),
        pytest.param(row("a", n("0"), n("5"), DASH, n("5")), id="an_actual_of_0"),
        pytest.param(row("a", ZERO, ZERO, DASH, n("5")), id="a_final_budget_of_zero"),
        pytest.param(row("a", ZERO, n("5"), DASH, n("0")), id="an_original_budget_of_zero"),
    ],
)
def test_a_ratio_whose_every_row_is_a_dash_with_nothing_collected_warns(other: Row) -> None:
    assert gate_of(PERCENT, other, UNCOLLECTED) == (
        [(Severity.WARN, "check_all_missing", f"{SUBJECT}:percent")],
        True,
    )


@pytest.mark.parametrize(
    "other",
    [
        pytest.param(row("a", n("1"), n("5"), DASH, n("5")), id="an_actual_that_is_not_zero"),
        pytest.param(row("a", BLANK, n("5"), DASH, n("5")), id="a_blank_actual"),
        pytest.param(row("a", DASH, n("5"), DASH, n("5")), id="an_actual_that_no_rule_reads"),
        pytest.param(row("a", ZERO, n("5"), DASH, BLANK), id="a_blank_original_budget"),
        pytest.param(row("a", ZERO, BLANK, DASH, n("5")), id="a_blank_final_budget"),
        pytest.param(row("a", ZERO, DASH, DASH, n("5")), id="a_final_budget_that_no_rule_reads"),
        pytest.param(row("a", ZERO, n("5"), BLANK, n("5")), id="a_blank_percent"),
        pytest.param(row("a", ZERO, ZERO, n("3"), n("5")), id="a_number_for_the_percent"),
        pytest.param(row("a"), id="a_row_of_blanks_that_is_no_heading"),
        pytest.param(
            row("a", ZERO, kind=RowKind.HEADING), id="a_heading_that_prints_an_actual_alone"
        ),
        pytest.param(
            row("a", n("3"), ZERO, DASH, ZERO), id="an_amount_collected_over_a_budget_of_zero"
        ),
    ],
)
def test_a_ratio_with_nothing_collected_in_one_row_alone_blocks(other: Row) -> None:
    assert gate_of(PERCENT, other, UNCOLLECTED) == (
        [(Severity.BLOCK, "check_all_missing", f"{SUBJECT}:percent")],
        False,
    )


@pytest.mark.parametrize(
    "named",
    [
        pytest.param((), id="no_column"),
        pytest.param(("original", "estimate"), id="a_column_that_the_table_lacks"),
    ],
)
def test_a_ratio_with_nothing_collected_blocks_unless_it_names_columns_of_the_table(
    named: tuple[str, ...],
) -> None:
    uncollected = row("a", ZERO, n("5"), DASH, n("5"))
    assert gate_of(replace(PERCENT, zero_bases=named), uncollected, UNCOLLECTED) == (
        [(Severity.BLOCK, "check_all_missing", f"{SUBJECT}:percent")],
        False,
    )


@pytest.mark.parametrize("traps", [[], [Subnormal]])
def test_the_coverage_of_a_ratio_leaves_the_decimal_context_of_its_caller_alone(
    traps: list[type[DecimalException]],
) -> None:
    with localcontext(Context(prec=2, Emin=-1, flags=[], traps=traps)) as context:
        findings, _ = gate_of(PERCENT, row("a", n("3"), ZERO, n("3.00"), ZERO))
        assert [signal.__name__ for signal, raised in context.flags.items() if raised] == []
    assert findings == [(Severity.BLOCK, "check_all_missing", f"{SUBJECT}:percent")]


def test_a_difference_whose_every_result_is_a_dash_blocks() -> None:
    less = RowDifference("less", "actual", "budget", result="percent")
    assert gate_of(less, row("a", n("3"), n("0"), DASH, ZERO)) == (
        [(Severity.BLOCK, "check_all_missing", f"{SUBJECT}:less")],
        False,
    )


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


def test_a_cells_equal_result_never_answers_a_row_check_of_its_id() -> None:
    unprinted = table(root(n("5"), n("3")), row("a", n("5"), n("3")), columns=NAMES)
    cells = CellsEqual(
        "remaining", (CellSel(T, ROOT, "budget"),), (CellSel(T, key("a"), "budget"),)
    )
    checks = [checks_naming("remaining"), declare("cross", EXACT).add(cells)]
    results = [r for s in checks for c in s.checks for r in evaluate(c, [unprinted])]
    assert {(r.key.column, r.outcome) for r in results} == {
        ("remaining", Outcome.MISSING_OPERAND),
        ("budget", Outcome.PASS),
    }
    assert [(f.code, f.subject) for f in check_coverage([unprinted], checks, results)] == [
        ("check_all_missing", f"{SUBJECT}:remaining")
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


def test_a_subtotal_that_is_its_own_parent_has_no_child() -> None:
    looped = table(root(BLANK), row("loop", n("4"), kind=RowKind.SUBTOTAL, parent=key("loop")))
    assert without_parts(looped, []) == [(Severity.BLOCK, f"{SUBJECT}:line=loop", 1)]


NAMES_OF_ROWS = ("r0", "r1", "r2", "r3", "r4")
OTHER = TableId("other")
row_cells = st.sampled_from((BLANK, DASH, ZERO, n("1"), n("2")))
NAMINGS = (
    "none",
    "column_sum",
    "column_sum_of_other_table",
    "first_left_cell",
    "later_left_cell",
    "left_cell_of_other_table",
    "right_cell",
)
NAMED_AS_TOTAL = {"column_sum", "first_left_cell", "later_left_cell"}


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


def naming_checks(namings: dict[RowKey, str]) -> list[CheckSet]:
    own, elsewhere, cross = declare("t", EXACT), declare("other", EXACT), declare("cross", EXACT)
    anchor, far = CellSel(OTHER, ROOT, "total"), CellSel(OTHER, key("far"), "total")
    for index, (at, naming) in enumerate(namings.items()):
        cell = CellSel(T, at, "total")
        summed = ColumnSum(f"sum{index}", at, (Plus(AllRows()),), ("total",))
        feeds = f"feeds{index}"
        match naming:
            case "column_sum":
                own = own.add(summed)
            case "column_sum_of_other_table":
                elsewhere = elsewhere.add(summed)
            case "first_left_cell":
                cross = cross.add(CellsEqual(feeds, (cell,), (anchor,)))
            case "later_left_cell":
                cross = cross.add(CellsEqual(feeds, (anchor, cell), (far,)))
            case "left_cell_of_other_table":
                cross = cross.add(CellsEqual(feeds, (CellSel(OTHER, at, "total"),), (cell,)))
            case "right_cell":
                cross = cross.add(CellsEqual(feeds, (anchor,), (cell,)))
    return [own, elsewhere, cross]


@given(rows=tree_tables(), namings=st.lists(st.sampled_from(NAMINGS), min_size=5, max_size=5))
def test_every_total_has_children_holds_no_number_or_is_named_as_a_total(
    rows: Table, namings: list[str]
) -> None:
    by_row = dict(zip((r.key for r in rows.rows), namings, strict=True))
    findings = run_checks([rows], naming_checks(by_row)).findings
    flagged = {f.subject for f in findings if f.code == "total_without_parts"}
    for each in rows.rows:
        has_children = any(other.parent == each.key for other in rows.rows)
        has_number = any(isinstance(cell, Amount) for cell in each.cells)
        unchecked = (
            each.kind in (RowKind.TOTAL, RowKind.SUBTOTAL)
            and has_number
            and not has_children
            and by_row[each.key] not in NAMED_AS_TOTAL
        )
        assert (f"{SUBJECT}:{each.key}" in flagged) is unchecked, (each, by_row[each.key])

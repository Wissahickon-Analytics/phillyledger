from dataclasses import replace
from decimal import Context, Decimal, DecimalException, Inexact, Rounded, localcontext
from typing import get_args

import pytest
from hypothesis import given
from hypothesis import strategies as st
from packages.checkedtables.tests.built import (
    BLANK,
    COLUMNS,
    DASH,
    NA,
    ROOT,
    SHA,
    WORDS,
    ZERO,
    T,
    key,
    n,
    root,
    row,
    table,
)

from checkedtables.cells import Amount, Cell, Reading, Text, Unreadable
from checkedtables.checks.dsl import (
    EXACT,
    Absolute,
    AdditiveRows,
    AllRows,
    CellSel,
    CellsEqual,
    Check,
    CheckSet,
    ChildrenSum,
    ColumnSum,
    Except,
    FileCellSel,
    FirstPresent,
    Has,
    Keys,
    Kinds,
    Minus,
    PerOperand,
    Plus,
    PlusIfPrinted,
    PlusLines,
    Ratio,
    RowDifference,
    RowSel,
    RowSum,
    Term,
    declare,
)
from checkedtables.checks.engine import (
    CellKind,
    CheckReport,
    Evidence,
    FailureKey,
    Outcome,
    Result,
    evaluate,
    run_checks,
)
from checkedtables.kinds import Density, SourceKind, UnreadableReason, ValueKind
from checkedtables.refs import Sha256
from checkedtables.table import Column, RowKey, RowKind, Table, TableId

SPLIT = RowSum("split", total="total", parts=("general", "other"), tolerance=EXACT)


def only(check: Check, *tables: Table) -> Result:
    (result,) = evaluate(check, tables)
    return result


def rows_of(result: Result) -> list[RowKey]:
    return [part.row for part in result.parts]


def column_sum(*terms: Term, na: tuple[RowKey, ...] = ()) -> ColumnSum:
    return ColumnSum("sum", ROOT, terms, ("total",), na_excluded=na, tolerance=EXACT)


CHILDREN = ChildrenSum("children", Kinds((RowKind.TOTAL,)), ("total",), tolerance=EXACT)


def test_a_row_with_no_value_in_any_operand_gives_no_instance() -> None:
    assert evaluate(SPLIT, [table(row("a", BLANK, DASH, BLANK))]) == ()


def test_an_empty_subtotal_over_empty_children_gives_no_instance() -> None:
    empty = table(root(BLANK, BLANK, BLANK), row("a", BLANK, BLANK, BLANK))
    assert evaluate(CHILDREN, [empty]) == ()


@pytest.mark.parametrize(
    "missing",
    [BLANK, DASH, NA, Unreadable("1o", WORDS, UnreadableReason.NOT_A_NUMBER), Text("x", WORDS)],
    ids=lambda cell: type(cell).__name__,
)
def test_a_part_with_no_value_is_a_missing_operand_and_never_zero(missing: Cell) -> None:
    result = only(SPLIT, table(row("a", n("5"), missing, n("5"))))
    assert (result.outcome, result.residual) == (Outcome.MISSING_OPERAND, None)


@pytest.mark.parametrize(
    "check",
    [
        SPLIT,
        RowDifference("variance", "total", "general", "other", tolerance=EXACT),
        Ratio("share", "general", "other", "total"),
    ],
    ids=lambda check: type(check).__name__,
)
def test_a_row_total_with_no_value_is_a_missing_operand(check: Check) -> None:
    result = only(check, table(row("a", BLANK, n("3"), n("2"))))
    assert (result.outcome, result.residual) == (Outcome.MISSING_OPERAND, None)


COLUMN_SIDE = (
    column_sum(Plus(Keys((key("a"), key("b"))))),
    CHILDREN,
    CellsEqual(
        "cells",
        left=(CellSel(T, ROOT, "total"),),
        right=(CellSel(T, key("a"), "total"), CellSel(T, key("b"), "total")),
        tolerance=EXACT,
    ),
)


def blank_total(first: str, second: str) -> Table:
    return table(
        root(BLANK, BLANK, BLANK),
        row("a", n(first), BLANK, BLANK),
        row("b", n(second), BLANK, BLANK),
    )


@pytest.mark.parametrize("check", COLUMN_SIDE, ids=lambda check: type(check).__name__)
def test_a_column_total_with_no_value_over_valued_parts_is_a_missing_total(check: Check) -> None:
    result = only(check, blank_total("3", "4"))
    assert (result.outcome, result.residual) == (Outcome.MISSING_TOTAL, None)


@pytest.mark.parametrize("check", COLUMN_SIDE, ids=lambda check: type(check).__name__)
@pytest.mark.parametrize("accepted_by", [None, "null"])
def test_an_unreadable_column_total_over_valued_parts_is_a_missing_operand(
    check: Check, accepted_by: str | None
) -> None:
    unreadable = Unreadable("1o", WORDS, UnreadableReason.LOW_CONFIDENCE, accepted_by)
    rows = table(
        root(unreadable, BLANK, BLANK),
        row("a", n("3"), BLANK, BLANK),
        row("b", n("4"), BLANK, BLANK),
    )
    result = only(check, rows)
    assert (result.outcome, result.residual) == (Outcome.MISSING_OPERAND, None)
    assert result.total.cell is CellKind.UNREADABLE


@pytest.mark.parametrize("check", COLUMN_SIDE, ids=lambda check: type(check).__name__)
def test_a_column_total_with_no_value_over_parts_that_sum_to_zero_is_a_missing_operand(
    check: Check,
) -> None:
    result = only(check, blank_total("3", "-3"))
    assert (result.outcome, result.residual) == (Outcome.MISSING_OPERAND, None)


def test_exact_passes_a_zero_residual_and_fails_any_other() -> None:
    held = only(SPLIT, table(row("a", n("5"), n("3"), n("2"))))
    off = only(SPLIT, table(row("a", n("6"), n("3"), n("2"))))
    assert (held.outcome, held.residual, held.bound) == (Outcome.PASS, 0, 0)
    assert (off.outcome, off.residual, off.bound) == (Outcome.FAIL, 1, 0)


ONE_OVER = table(root(n("8")), row("a", n("3")), row("b", n("4")))


@pytest.mark.parametrize(
    ("check", "rows"),
    [
        (
            RowDifference("variance", "total", "general", "other", tolerance=EXACT),
            table(row("a", n("10"), n("4"), n("7"))),
        ),
        (column_sum(Plus(Keys((key("a"), key("b"))))), ONE_OVER),
        (CHILDREN, ONE_OVER),
    ],
    ids=("RowDifference", "ColumnSum", "ChildrenSum"),
)
def test_a_total_one_over_its_parts_fails(check: Check, rows: Table) -> None:
    result = only(check, rows)
    assert (result.outcome, result.residual) == (Outcome.FAIL, 1)


def test_a_residual_must_stay_strictly_under_the_bound() -> None:
    per_unit = RowSum("split", "total", ("general", "other"), tolerance=PerOperand(Decimal(1)))
    near = only(per_unit, table(row("a", n("6"), n("3"), n("2"))))
    far = only(per_unit, table(row("a", n("7"), n("3"), n("2"))))
    assert (near.outcome, near.residual, near.bound) == (Outcome.PASS, 1, Decimal("1.5"))
    assert (far.outcome, far.residual) == (Outcome.FAIL, 2)
    absolute = RowSum("split", "total", ("general", "other"), tolerance=Absolute(Decimal(1)))
    at_bound = only(absolute, table(row("a", n("6"), n("3"), n("2"))))
    assert (at_bound.outcome, at_bound.residual, at_bound.bound) == (Outcome.FAIL, 1, 1)


def test_a_residual_is_exact_in_decimal() -> None:
    result = only(SPLIT, table(row("a", n("0.3"), n("0.1"), n("0.1"))))
    assert (result.outcome, result.residual) == (Outcome.FAIL, Decimal("0.1"))


ARITHMETIC = table(
    row("june", n("29261"), n("22712"), n("6549")),
    row("wide", n("1" + "0" * 29 + "1"), n("1" + "0" * 30), n("1")),
    row("near", n("6"), n("3"), n("2")),
    row("share", n("33.33"), n("1"), n("3")),
)
ARITHMETIC_CHECKS = (
    declare("t", EXACT)
    .add(RowSum("sum", "total", ("general", "other"), rows=Keys((key("june"), key("wide")))))
    .add(
        RowSum(
            "bound",
            "total",
            ("general", "other"),
            rows=Keys((key("near"),)),
            tolerance=PerOperand(Decimal("1.2345")),
        )
    )
    .add(Ratio("share", "general", "other", "total", rows=Keys((key("share"),))))
)


def judged() -> tuple[CheckReport, tuple[tuple[Result, ...], ...]]:
    each = tuple(evaluate(check, [ARITHMETIC]) for check in ARITHMETIC_CHECKS.checks)
    return run_checks([ARITHMETIC], [ARITHMETIC_CHECKS]), each


def enabled(signals: dict[type[DecimalException], bool]) -> set[type[DecimalException]]:
    return {signal for signal, on in signals.items() if on}


@pytest.mark.parametrize(
    "caller",
    [Context(prec=4), Context(prec=4, traps=[Inexact, Rounded])],
    ids=("four_digits", "trapping"),
)
def test_the_callers_decimal_context_changes_no_result_and_gains_no_flag(caller: Context) -> None:
    report, each = judged()
    assert [(r.key.row, r.outcome, r.residual, r.bound) for r in report.results] == [
        (key("near"), Outcome.PASS, 1, Decimal("1.85175")),
        (key("share"), Outcome.PASS, Decimal("-0.00333333333333333333333333"), Decimal("0.005")),
        (key("june"), Outcome.PASS, 0, 0),
        (key("wide"), Outcome.PASS, 0, 0),
    ]
    with localcontext(caller) as inside:
        assert judged() == (report, each)
    assert (inside.prec, enabled(inside.flags)) == (4, set())
    assert enabled(inside.traps) == enabled(caller.traps)


def test_a_zero_dash_is_zero_and_a_plain_dash_has_no_value() -> None:
    zero = only(SPLIT, table(row("a", n("3"), n("3"), ZERO)))
    plain = only(SPLIT, table(row("a", n("3"), n("3"), DASH)))
    assert zero.outcome is Outcome.PASS and zero.parts[1].value == 0
    assert plain.outcome is Outcome.MISSING_OPERAND and plain.parts[1].value is None


def test_a_row_difference_takes_the_subtrahend_from_the_minuend() -> None:
    variance = RowDifference("variance", "total", "general", "other", tolerance=EXACT)
    result = only(variance, table(row("a", n("10"), n("4"), n("6"))))
    assert result.key.column == "other"
    assert (result.outcome, [p.column for p in result.parts]) == (
        Outcome.PASS,
        ["total", "general"],
    )


def test_a_minus_term_takes_its_rows_away() -> None:
    check = column_sum(Plus(Keys((key("a"),))), Minus(Keys((key("b"),))))
    result = only(
        check,
        table(root(n("6")), row("a", n("10")), row("b", n("4"))),
    )
    assert (result.outcome, rows_of(result)) == (Outcome.PASS, [key("a"), key("b")])


def test_an_na_part_is_dropped_only_where_na_excluded_names_its_row() -> None:
    rows = table(root(n("5")), row("a", n("5")), row("b", NA))
    excluded = only(column_sum(Plus(AllRows()), na=(key("b"),)), rows)
    included = only(column_sum(Plus(AllRows())), rows)
    assert (excluded.outcome, rows_of(excluded)) == (Outcome.PASS, [key("a")])
    assert included.outcome is Outcome.MISSING_OPERAND


def test_a_plus_if_printed_part_with_no_value_is_dropped() -> None:
    check = column_sum(Plus(Keys((key("a"),))), PlusIfPrinted(Keys((key("b"),))))
    blank = only(check, table(root(n("5")), row("a", n("5")), row("b", BLANK)))
    printed = only(check, table(root(n("5")), row("a", n("3")), row("b", n("2"))))
    assert (blank.outcome, rows_of(blank)) == (Outcome.PASS, [key("a")])
    assert (printed.outcome, rows_of(printed)) == (Outcome.PASS, [key("a"), key("b")])


@pytest.mark.parametrize("printed", ["5", "7"], ids=["its_other_parts_add", "they_do_not"])
def test_an_unreadable_part_that_adds_if_printed_is_a_missing_operand(printed: str) -> None:
    check = column_sum(Plus(Keys((key("a"),))), PlusIfPrinted(Keys((key("b"),))))
    unread = Unreadable("2.o", WORDS, UnreadableReason.NOT_A_NUMBER)
    result = only(check, table(root(n(printed)), row("a", n("5")), row("b", unread)))
    assert (result.outcome, result.residual) == (Outcome.MISSING_OPERAND, None)
    assert rows_of(result) == [key("a"), key("b")]


TAXES = key("taxes")
LINES = column_sum(PlusLines(Keys((TAXES, key("fees")))))


def with_taxes(printed: str, current: Cell, prior: Cell, subtotal: Cell) -> Table:
    return table(
        root(n(printed)),
        row("current", current, parent=TAXES),
        row("prior", prior, parent=TAXES),
        row("taxes", subtotal, kind=RowKind.SUBTOTAL),
        row("fees", n("5")),
    )


@pytest.mark.parametrize(
    ("prior", "subtotal", "printed"),
    [(n("3"), n("9"), "10"), (BLANK, n("9"), "7"), (DASH, BLANK, "7"), (ZERO, n("9"), "7")],
    ids=["both_lines", "a_blank_line", "a_dash_and_no_subtotal", "a_zero_dash"],
)
def test_a_plus_lines_row_adds_its_children_that_print_a_value(
    prior: Cell, subtotal: Cell, printed: str
) -> None:
    result = only(LINES, with_taxes(printed, n("2"), prior, subtotal))
    lines = [key("current"), key("prior")] if prior in (n("3"), ZERO) else [key("current")]
    assert (result.outcome, rows_of(result)) == (Outcome.PASS, [*lines, key("fees")])


def test_a_plus_lines_row_whose_children_print_no_value_adds_itself() -> None:
    result = only(LINES, with_taxes("14", BLANK, DASH, n("9")))
    assert (result.outcome, rows_of(result)) == (Outcome.PASS, [TAXES, key("fees")])
    empty = only(LINES, with_taxes("5", BLANK, DASH, NA))
    assert (empty.outcome, rows_of(empty)) == (Outcome.PASS, [key("fees")])


def test_an_unreadable_child_of_a_plus_lines_row_is_a_missing_operand() -> None:
    unread = Unreadable("2.o", WORDS, UnreadableReason.NOT_A_NUMBER)
    result = only(LINES, with_taxes("14", unread, BLANK, n("9")))
    assert (result.outcome, rows_of(result)) == (
        Outcome.MISSING_OPERAND,
        [key("current"), key("fees")],
    )


def test_a_plus_lines_row_adds_no_memo_child() -> None:
    memo = table(
        root(n("9")),
        row("of_which", n("4"), kind=RowKind.MEMO, parent=TAXES),
        row("taxes", n("9"), kind=RowKind.SUBTOTAL),
    )
    result = only(LINES, memo)
    assert (result.outcome, rows_of(result)) == (Outcome.PASS, [TAXES])


def sparse(rows: Table, name: str) -> Table:
    columns = tuple(
        replace(column, density=Density.SPARSE) if column.name == name else column
        for column in rows.columns
    )
    return replace(rows, columns=columns)


def test_a_row_sum_leaves_out_a_blank_part_of_a_sparse_column_alone() -> None:
    rows = table(row("a", n("5"), n("5"), BLANK))
    left_out = only(SPLIT, sparse(rows, "other"))
    assert (left_out.outcome, [part.column for part in left_out.parts]) == (
        Outcome.PASS,
        ["general"],
    )
    assert only(SPLIT, rows).outcome is Outcome.MISSING_OPERAND
    difference = RowDifference("variance", "total", "general", "other", tolerance=EXACT)
    assert only(difference, sparse(rows, "other")).outcome is Outcome.MISSING_OPERAND


ROW_SIDE = (SPLIT, RowDifference("variance", "general", "other", "total", tolerance=EXACT))


@pytest.mark.parametrize("check", ROW_SIDE, ids=lambda check: type(check).__name__)
@pytest.mark.parametrize(("general", "other"), [("3", "2"), ("-3", "2"), ("3", "-2")])
def test_a_row_total_blank_in_a_sparse_column_over_valued_parts_is_a_missing_total(
    check: Check, general: str, other: str
) -> None:
    rows = sparse(table(row("a", BLANK, n(general), n(other))), "total")
    result = only(check, rows)
    assert (result.outcome, result.residual) == (Outcome.MISSING_TOTAL, None)
    assert result in run_checks([rows], [declare(T.name, EXACT).add(check)]).failures()
    dense = only(check, table(row("a", BLANK, n(general), n(other))))
    assert dense.outcome is Outcome.MISSING_OPERAND


@pytest.mark.parametrize(
    ("check", "other"), [(SPLIT, "-3"), (ROW_SIDE[1], "3")], ids=["RowSum", "RowDifference"]
)
def test_a_row_total_blank_in_a_sparse_column_over_parts_that_give_zero_is_a_missing_operand(
    check: Check, other: str
) -> None:
    result = only(check, sparse(table(row("a", BLANK, n("3"), n(other))), "total"))
    assert (result.outcome, result.residual) == (Outcome.MISSING_OPERAND, None)


def test_a_column_sum_leaves_out_a_blank_cell_of_a_sparse_column() -> None:
    rows = table(root(n("5")), row("a", n("5")), row("b", BLANK))
    left_out = only(column_sum(Plus(AllRows())), sparse(rows, "total"))
    assert (left_out.outcome, rows_of(left_out)) == (Outcome.PASS, [key("a")])
    assert only(column_sum(Plus(AllRows())), rows).outcome is Outcome.MISSING_OPERAND


def test_a_children_sum_leaves_out_a_blank_child_of_a_sparse_column() -> None:
    rows = table(root(n("5")), row("a", n("5")), row("b", BLANK))
    left_out = only(CHILDREN, sparse(rows, "total"))
    assert (left_out.outcome, rows_of(left_out)) == (Outcome.PASS, [key("a")])
    assert only(CHILDREN, rows).outcome is Outcome.MISSING_OPERAND
    missed = only(CHILDREN, sparse(table(root(n("6")), row("a", n("5")), row("b", BLANK)), "total"))
    assert (missed.outcome, missed.residual) == (Outcome.FAIL, Decimal(1))
    blank_total = only(CHILDREN, sparse(table(root(BLANK), row("a", n("5"))), "total"))
    assert blank_total.outcome is Outcome.MISSING_TOTAL


def test_a_total_over_blank_children_alone_fails_unless_its_column_may_print_it_alone() -> None:
    rows = sparse(table(root(n("5")), row("a", BLANK), row("b", BLANK)), "total")
    assert only(CHILDREN, rows).outcome is Outcome.FAIL
    alone = replace(CHILDREN, total_alone=("total",))
    result = only(alone, rows)
    assert (result.outcome, rows_of(result)) == (Outcome.MISSING_OPERAND, [key("a"), key("b")])
    one = sparse(table(root(n("6")), row("a", n("5")), row("b", BLANK)), "total")
    assert only(alone, one) == only(CHILDREN, one)


def test_a_children_sum_adds_additive_and_component_children_and_no_memo() -> None:
    rows = table(
        root(n("5")),
        row("item", n("2")),
        row("part", n("3"), kind=RowKind.BREAKDOWN),
        row("memo", n("100"), kind=RowKind.MEMO),
        row("heading", BLANK, kind=RowKind.HEADING),
    )
    result = only(CHILDREN, rows)
    assert (result.outcome, rows_of(result)) == (Outcome.PASS, [key("item"), key("part")])


def test_additive_rows_selects_additive_rows_alone() -> None:
    rows = table(
        root(n("5")),
        row("item", n("2")),
        row("subtotal", n("3"), kind=RowKind.SUBTOTAL),
        row("part", n("3"), kind=RowKind.BREAKDOWN, parent=key("subtotal")),
        row("memo", n("100"), kind=RowKind.MEMO),
    )
    result = only(column_sum(Plus(AdditiveRows())), rows)
    assert (result.outcome, rows_of(result)) == (Outcome.PASS, [key("item"), key("subtotal")])


def test_a_children_sum_runs_once_for_each_parent_with_a_child_and_each_column() -> None:
    check = ChildrenSum("children", Kinds((RowKind.SUBTOTAL,)), ("total", "general"))
    rows = table(
        row("lone", n("1"), n("1"), kind=RowKind.SUBTOTAL),
        row("parent", n("2"), n("2"), kind=RowKind.SUBTOTAL),
        row("child", n("2"), n("2"), parent=key("parent")),
        columns=("total", "general"),
    )
    keys = [(r.key.row, r.key.column) for r in evaluate(check, [rows])]
    assert keys == [(key("parent"), "total"), (key("parent"), "general")]


def test_a_row_relation_runs_once_for_each_selected_row() -> None:
    check = RowSum("split", "total", ("general", "other"), rows=Kinds((RowKind.ITEM,)))
    rows = table(
        root(n("5"), n("3"), n("2")),
        row("a", n("5"), n("3"), n("2")),
        row("b", n("1"), n("1"), n("0")),
    )
    assert [r.key.row for r in evaluate(check, [rows])] == [key("a"), key("b")]


@pytest.mark.parametrize(
    "rows",
    [Has("other"), Except(AllRows(), (key("b"),)), Keys((key("a"), key("lost")))],
    ids=lambda selector: type(selector).__name__,
)
def test_a_selector_runs_a_row_relation_on_the_rows_it_names(rows: RowSel) -> None:
    check = RowSum("split", "total", ("general", "other"), rows=rows, tolerance=EXACT)
    printed = table(row("a", n("5"), n("3"), n("2")), row("b", n("5"), n("5"), BLANK))
    assert [r.key.row for r in evaluate(check, [printed])] == [key("a")]


def test_first_present_reads_the_first_column_the_table_prints() -> None:
    printed = (
        Column("revised", ValueKind.COUNT, "", False),
        Column("adopted", ValueKind.COUNT, "Adopted", True),
        Column("general", ValueKind.COUNT, "General", True),
    )
    rows = (row("a", BLANK, n("4"), n("4"), parent=None),)
    check = RowSum("split", FirstPresent(("revised", "adopted")), ("general",), tolerance=EXACT)
    result = only(check, Table(T, SHA, "e1", (1,), printed, rows))
    assert (result.key.column, result.outcome) == ("adopted", Outcome.PASS)


@pytest.mark.parametrize(
    "check",
    [
        RowSum("split", "remaining", ("general", "other"), tolerance=EXACT),
        ColumnSum("sum", ROOT, (Plus(AllRows()),), ("remaining",), tolerance=EXACT),
        ColumnSum("sum", key("lost"), (Plus(AllRows()),), ("total",), tolerance=EXACT),
        CellsEqual("cells", (CellSel(T, ROOT, "total"),), (CellSel(T, key("lost"), "total"),)),
    ],
    ids=("row_column", "sum_column", "total_row", "cell"),
)
def test_a_check_that_names_what_the_table_lacks_gives_no_instance(check: Check) -> None:
    assert evaluate(check, [table(root(n("5"), n("3"), n("2")), row("a", n("5")))]) == ()


def test_a_ratio_passes_within_half_the_increment_its_result_prints() -> None:
    share = Ratio("share", numerator="general", denominator="other", result="total")
    held = only(share, table(row("a", n("33.3"), n("1"), n("3"))))
    off = only(share, table(row("a", n("33.4"), n("1"), n("3"))))
    assert (held.outcome, held.bound) == (Outcome.PASS, Decimal("0.05"))
    assert held.residual is not None and abs(held.residual) < Decimal("0.034")
    assert off.outcome is Outcome.FAIL


def test_a_ratio_over_a_zero_denominator_is_a_missing_operand() -> None:
    share = Ratio("share", numerator="general", denominator="other", result="total")
    result = only(share, table(row("a", n("50.0"), n("1"), n("0"))))
    assert (result.outcome, result.residual) == (Outcome.MISSING_OPERAND, None)


def test_cells_equal_compares_cells_of_two_tables_of_one_file() -> None:
    summary = table(root(n("9")), table_id=TableId("summary"))
    schedule = table(row("a", n("4")), row("b", n("5")), table_id=TableId("schedule"))
    check = CellsEqual(
        "feeds",
        left=(CellSel(summary.id, ROOT, "total"),),
        right=(CellSel(schedule.id, key("a"), "total"), CellSel(schedule.id, key("b"), "total")),
        tolerance=EXACT,
    )
    result = only(check, summary, schedule)
    assert result.key == FailureKey(SHA, "feeds", summary.id, ROOT, "total")
    assert result.outcome is Outcome.PASS
    assert [(p.table, p.row) for p in result.parts] == [
        (schedule.id, key("a")),
        (schedule.id, key("b")),
    ]


def test_cells_equal_runs_once_in_each_file_and_takes_its_later_left_cells_away() -> None:
    first = table(root(n("9")), row("a", n("4")), row("b", n("13")))
    off = table(root(n("9")), row("a", n("4")), row("b", n("14")))
    second = replace(off, doc_sha256=Sha256("b" * 64))
    check = CellsEqual(
        "feeds",
        left=(CellSel(T, ROOT, "total"), CellSel(T, key("a"), "total")),
        right=(CellSel(T, key("b"), "total"),),
        tolerance=EXACT,
    )
    results = evaluate(check, [first, second])
    assert [(r.key.doc_sha256, r.outcome, r.residual) for r in results] == [
        (first.doc_sha256, Outcome.PASS, 0),
        (second.doc_sha256, Outcome.FAIL, -1),
    ]


def test_cells_equal_of_file_cells_compares_one_cell_of_two_files_once() -> None:
    earlier = table(root(n("311")), row("a", n("311")))
    later = replace(table(root(n("324")), row("a", n("324"))), doc_sha256=Sha256("b" * 64))
    other = replace(earlier, doc_sha256=Sha256("c" * 64))
    check = CellsEqual(
        "agrees",
        left=(FileCellSel(later.doc_sha256, T, ROOT, "total"),),
        right=(FileCellSel(earlier.doc_sha256, T, ROOT, "total"),),
        tolerance=EXACT,
    )
    results = evaluate(check, [earlier, later, other])
    assert [(r.key, r.outcome, r.residual) for r in results] == [
        (FailureKey(later.doc_sha256, "agrees", T, ROOT, "total"), Outcome.FAIL, 13)
    ]
    assert [(p.table, p.row, p.value) for p in results[0].parts] == [(T, ROOT, 311)]
    assert evaluate(check, [later, other]) == ()


def other_sources(density: Density, total: Cell, *funds: Cell) -> tuple[Result, ...]:
    whole, *parts = (
        table(row("other_sources", cell), columns=("actual",), table_id=TableId(f"statement_{at}"))
        for at, cell in enumerate((total, *funds))
    )
    check = CellsEqual(
        "funds_add_up",
        left=(CellSel(whole.id, key("other_sources"), "actual"),),
        right=tuple(CellSel(part.id, key("other_sources"), "actual") for part in parts),
        tolerance=EXACT,
    )
    sparse_or_dense = [
        replace(each, columns=tuple(replace(column, density=density) for column in each.columns))
        for each in (whole, *parts)
    ]
    return evaluate(check, sparse_or_dense)


# The Other Sources of FY2018: page 21 leaves the General Fund's blank, page 33 prints a dash for
# the Water Fund, and page 70 prints 119,556 for all funds.
FUNDS_OF_FY2018 = (BLANK, ZERO, n("116669"), n("-4133"), n("8298"), n("-1278"), BLANK)


@pytest.mark.parametrize("density", Density)
def test_cells_equal_leaves_out_a_blank_part_of_a_sparse_or_a_dense_column(
    density: Density,
) -> None:
    (added,) = other_sources(density, n("119556"), *FUNDS_OF_FY2018)
    assert added.outcome is Outcome.PASS
    assert [part.value for part in added.parts] == [0, 116669, -4133, 8298, -1278]
    (off,) = other_sources(density, n("119557"), *FUNDS_OF_FY2018)
    assert (off.outcome, off.residual) == (Outcome.FAIL, 1)
    (alone,) = other_sources(density, n("5"), BLANK, BLANK)
    assert (alone.outcome, alone.residual, alone.parts) == (Outcome.FAIL, 5, ())


@pytest.mark.parametrize(
    "missing",
    [Unreadable("", WORDS, UnreadableReason.NOT_A_NUMBER), DASH, NA, Text("x", WORDS)],
    ids=lambda cell: type(cell).__name__,
)
def test_a_cells_equal_part_with_no_value_that_is_not_blank_is_a_missing_operand(
    missing: Cell,
) -> None:
    (result,) = other_sources(Density.SPARSE, n("119556"), *FUNDS_OF_FY2018, missing)
    assert (result.outcome, result.residual) == (Outcome.MISSING_OPERAND, None)


def test_cells_equal_misses_a_part_in_a_column_that_its_page_does_not_print() -> None:
    whole = table(row("a", n("12"), n("12"), BLANK))
    total, general, other = (CellSel(T, key("a"), name) for name in COLUMNS)
    check = CellsEqual("adds_up", (total,), (general, other))
    printed = only(check, whole)
    assert (printed.outcome, [part.column for part in printed.parts]) == (Outcome.PASS, ["general"])
    columns = (*whole.columns[:2], replace(whole.columns[2], caption="", printed=False))
    unprinted = only(check, replace(whole, columns=columns))
    assert unprinted.outcome is Outcome.MISSING_OPERAND
    assert [part.column for part in unprinted.parts] == ["general", "other"]


@pytest.mark.parametrize("density", Density)
def test_a_blank_total_of_a_cells_equal_is_judged_by_the_parts_that_print(
    density: Density,
) -> None:
    (valued,) = other_sources(density, BLANK, n("3"), BLANK)
    (zero,) = other_sources(density, BLANK, ZERO, BLANK)
    assert (valued.outcome, zero.outcome) == (Outcome.MISSING_TOTAL, Outcome.MISSING_OPERAND)
    assert other_sources(density, BLANK, BLANK, BLANK) == ()


def test_run_checks_holds_a_cells_equal_of_file_cells_to_the_files_it_names_alone() -> None:
    earlier = table(root(n("5")), row("a", n("5")))
    later = replace(earlier, doc_sha256=Sha256("b" * 64))
    other = replace(earlier, doc_sha256=Sha256("c" * 64))
    check = CellsEqual(
        "agrees",
        left=(FileCellSel(later.doc_sha256, T, ROOT, "total"),),
        right=(FileCellSel(earlier.doc_sha256, T, ROOT, "total"),),
        tolerance=EXACT,
    )
    report = run_checks([earlier, later, other], [CheckSet("series", (check,), EXACT)])
    assert report.findings == ()
    assert [(r.key.doc_sha256, r.outcome) for r in report.results] == [
        (later.doc_sha256, Outcome.PASS)
    ]


@pytest.mark.parametrize(
    ("cell", "value", "kind", "evidence"),
    [
        (n("5"), Decimal(5), CellKind.AMOUNT, Evidence.TEXT_LAYER),
        (n("5", SourceKind.OCR), Decimal(5), CellKind.AMOUNT, Evidence.OCR),
        (
            Amount(Decimal(5), "S", WORDS, SourceKind.OCR, Reading.REVIEWED, "review-1"),
            Decimal(5),
            CellKind.AMOUNT,
            Evidence.REVIEWED,
        ),
        (
            Amount(Decimal(53), "63", WORDS, SourceKind.OCR, Reading.CORRECTED, "correction-1"),
            Decimal(53),
            CellKind.AMOUNT,
            Evidence.REVIEWED,
        ),
        (ZERO, Decimal(0), CellKind.DASH, None),
        (DASH, None, CellKind.DASH, None),
        (NA, None, CellKind.NA, None),
        (BLANK, None, CellKind.BLANK, None),
        (Unreadable("1o", WORDS, UnreadableReason.NOT_A_NUMBER), None, CellKind.UNREADABLE, None),
        (Text("x", WORDS), None, CellKind.TEXT, None),
    ],
    ids=lambda value: getattr(value, "value", type(value).__name__),
)
def test_an_operand_reads_its_cell_as_printed(
    cell: Cell, value: Decimal | None, kind: CellKind, evidence: Evidence | None
) -> None:
    result = only(SPLIT, table(row("a", n("5"), cell, n("0"), page=7)))
    operand = result.parts[0]
    assert (operand.table, operand.row, operand.column, operand.page) == (T, key("a"), "general", 7)
    assert (operand.value, operand.cell, operand.evidence) == (value, kind, evidence)


def test_run_checks_runs_each_set_on_its_own_tables_and_sorts_the_results() -> None:
    positions = table(row("b", n("5"), n("3"), n("2")), row("a", n("5"), n("3"), n("9")))
    other = table(row("a", n("1"), n("1"), n("1")), table_id=TableId("other"))
    report = run_checks([positions, other], [declare("t", EXACT).add(SPLIT)])
    assert [(r.key.table, r.key.row) for r in report.results] == [(T, key("a")), (T, key("b"))]
    assert [r.outcome for r in report.failures()] == [Outcome.FAIL]


def test_run_checks_refuses_two_sets_of_one_table() -> None:
    twice = [declare("t", EXACT).add(SPLIT), declare("t", EXACT).add(SPLIT)]
    with pytest.raises(ValueError, match="two check sets name the table t"):
        run_checks([table(row("a", n("5"), n("3"), n("2")))], twice)


def test_each_layout_of_a_table_takes_the_set_of_its_era() -> None:
    first = replace(table(row("a", n("5"), n("3"), n("2"))), era="seven")
    second = replace(
        table(row("b", n("5"), n("3"), n("9")), table_id=TableId("t", (("fund", "b"),))), era="nine"
    )
    whole = RowSum("whole", "total", ("general", "other"))
    sets = [
        declare("t", EXACT, eras=("seven",)).add(SPLIT),
        declare("t", EXACT, eras=("nine",)).add(whole),
    ]
    report = run_checks([first, second], sets)
    ran = [(r.key.check_id, r.key.table) for r in report.results]
    assert ran == [("split", first.id), ("whole", second.id)]
    assert report.findings == ()


def test_a_total_that_only_another_layout_s_set_names_has_no_parts() -> None:
    summed = ColumnSum("sum", key("all"), (Plus(Keys((key("a"),))),), ("total",))
    sets = [declare("t", EXACT, eras=("nine",)).add(summed)]
    alone = replace(table(row("all", n("5"), n("3"), n("2"), kind=RowKind.TOTAL)), era="seven")
    assert [each.code for each in run_checks([alone], sets).findings] == ["total_without_parts"]


@pytest.mark.parametrize("eras", [(), ("seven",), ("nine", "seven")])
def test_run_checks_refuses_two_sets_of_one_layout(eras: tuple[str, ...]) -> None:
    twice = [declare("t", EXACT, eras=("seven",)), declare("t", EXACT, eras=eras)]
    with pytest.raises(ValueError, match="two check sets name the table t"):
        run_checks([table(row("a", n("5"), n("3"), n("2")))], twice)


def test_run_checks_refuses_a_cells_equal_named_as_a_check_of_its_first_cell_s_table() -> None:
    cells = CellsEqual("split", (CellSel(T, key("a"), "total"),), (CellSel(T, key("a"), "other"),))
    sets = [declare("t", EXACT).add(SPLIT), declare("cross", EXACT).add(cells)]
    with pytest.raises(ValueError, match="split is a check of t and a CellsEqual's id"):
        run_checks([table(row("a", n("5"), n("3"), n("2")))], sets)


def test_run_checks_refuses_two_cells_equal_of_one_id_and_one_first_cell_in_two_sets() -> None:
    first = CellSel(T, key("a"), "total")
    one = CellsEqual("feeds", (first,), (CellSel(T, key("a"), "general"),))
    other = CellsEqual("feeds", (first,), (CellSel(T, key("a"), "other"),))
    sets = [declare("one", EXACT).add(one), declare("other", EXACT).add(other)]
    with pytest.raises(ValueError, match="two CellsEqual checks feeds key their results on one"):
        run_checks([table(row("a", n("5"), n("3"), n("2")))], sets)


def test_run_checks_fills_a_missing_tolerance_from_its_set() -> None:
    bare = RowSum("split", "total", ("general", "other"))
    checks = CheckSet("t", (bare,), PerOperand(Decimal(1)))
    report = run_checks([table(row("a", n("6"), n("3"), n("2")))], [checks])
    assert [(r.outcome, r.bound) for r in report.results] == [(Outcome.PASS, Decimal("1.5"))]


def test_failures_are_the_fails_and_the_missing_totals() -> None:
    rows = table(
        root(BLANK, n("3"), n("2")),
        row("a", n("6"), n("3"), n("2")),
        row("b", n("5"), BLANK, n("5")),
        row("c", n("5"), n("3"), n("2")),
    )
    checks = declare("t", EXACT).add(SPLIT).add(CHILDREN)
    report = run_checks([rows], [checks])
    assert {(r.key.check_id, r.key.row, r.outcome) for r in report.failures()} == {
        ("split", key("a"), Outcome.FAIL),
        ("children", ROOT, Outcome.MISSING_TOTAL),
    }


names = st.sampled_from(("root", "a", "b", "c"))
row_keys = st.lists(names.map(key), max_size=4).map(tuple)
SELECTORS: dict[str, st.SearchStrategy[RowSel]] = {
    "AllRows": st.just(AllRows()),
    "Keys": row_keys.map(Keys),
    "Kinds": st.lists(st.sampled_from(RowKind), max_size=3).map(lambda kinds: Kinds(tuple(kinds))),
    "AdditiveRows": st.just(AdditiveRows()),
    "Has": st.sampled_from(("total", "missing")).map(Has),
    "Except": st.builds(Except, st.sampled_from((AllRows(), Kinds((RowKind.TOTAL,)))), row_keys),
}
cells = st.sampled_from((BLANK, ZERO, NA, n("1"), n("2"), n("-3")))


@st.composite
def tables(draw: st.DrawFn) -> Table:
    labels = ("root", "a", "b", "c")
    built = tuple(
        row(
            name,
            draw(cells),
            kind=draw(st.sampled_from(RowKind)),
            parent=draw(st.none() | names.map(key)),
        )
        for name in labels
    )
    return table(*built, columns=("total",))


def test_every_row_selector_case_has_a_strategy() -> None:
    assert sorted(SELECTORS) == sorted(case.__name__ for case in get_args(RowSel))


@pytest.mark.parametrize("case", sorted(SELECTORS))
@given(data=st.data())
def test_a_total_row_is_never_one_of_its_own_parts(case: str, data: st.DataObject) -> None:
    selector = data.draw(SELECTORS[case])
    total = data.draw(names.map(key))
    rows = data.draw(tables())
    checks = (
        ColumnSum("sum", total, (Plus(selector), Minus(selector)), ("total",), tolerance=EXACT),
        ColumnSum("printed", total, (PlusIfPrinted(selector),), ("total",), tolerance=EXACT),
        ColumnSum("lines", total, (PlusLines(selector),), ("total",), tolerance=EXACT),
        ChildrenSum("children", selector, ("total",), tolerance=EXACT),
    )
    for check in checks:
        for result in evaluate(check, [rows]):
            assert (result.total.row, result.total.column) not in {
                (part.row, part.column) for part in result.parts
            }

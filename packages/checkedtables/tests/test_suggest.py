from dataclasses import replace
from decimal import Decimal

import pytest
from packages.checkedtables.tests.built import ROOT, key, n, root, row, table

from checkedtables.checks import dsl
from checkedtables.checks.dsl import (
    EXACT,
    CheckSet,
    ChildrenSum,
    ColumnSum,
    Has,
    Keys,
    Kinds,
    PerOperand,
    Plus,
    RowDifference,
    RowSum,
)
from checkedtables.checks.engine import Outcome, run_checks
from checkedtables.refs import Sha256
from checkedtables.suggest import Suggestion, render_chain, suggest_checks
from checkedtables.table import RowKey, RowKind, Severity, Table, TableId

SPLIT = RowSum(
    "total_adds_general_to_other",
    total="total",
    parts=("general", "other"),
    rows=Has("total"),
    tolerance=EXACT,
)


def editions(*tables: Table) -> tuple[Table, ...]:
    return tuple(
        replace(each, doc_sha256=Sha256(f"{at:x}" * 64)) for at, each in enumerate(tables, 1)
    )


def split(*cells: tuple[str, str, str]) -> Table:
    return table(*(row(f"r{at}", *map(n, values)) for at, values in enumerate(cells)))


def suggested(found: tuple[Suggestion, ...]) -> dict[str, tuple[int, int]]:
    return {each.check.id: (each.holds_in, each.fails_in) for each in found}


def test_suggest_finds_a_column_that_adds_the_adjacent_columns() -> None:
    tables = editions(*(split(("5", "3", "2"), ("7", "7", "0")) for _ in range(3)))
    found = suggest_checks(tables, EXACT)
    assert Suggestion(SPLIT, 3, 0) in found


def test_a_candidate_must_hold_in_two_tables_and_in_more_tables_than_it_fails_in() -> None:
    holds, fails = split(("5", "3", "2")), split(("5", "3", "9"))
    assert suggested(suggest_checks(editions(holds, holds, holds, fails), EXACT))[SPLIT.id] == (
        3,
        1,
    )
    assert SPLIT.id not in suggested(suggest_checks(editions(holds, holds, fails, fails), EXACT))
    assert SPLIT.id not in suggested(suggest_checks(editions(holds), EXACT))


def test_suggest_finds_a_column_that_is_the_difference_of_the_two_on_its_left() -> None:
    columns = ("adopted", "actual", "over_under")
    over = table(
        row("a", n("10"), n("7"), n("3")), row("b", n("4"), n("6"), n("-2")), columns=columns
    )
    difference = RowDifference(
        "over_under_is_adopted_less_actual",
        minuend="adopted",
        subtrahend="actual",
        result="over_under",
        rows=Has("over_under"),
        tolerance=EXACT,
    )
    assert Suggestion(difference, 2, 0) in suggest_checks(editions(over, over), EXACT)


def test_suggest_finds_a_parent_that_adds_its_children_in_the_columns_where_it_holds() -> None:
    parent = table(
        root(n("9"), n("5"), n("1")),
        row("a", n("4"), n("2"), n("3")),
        row("b", n("5"), n("3"), n("4")),
    )
    children = ChildrenSum(
        "children_add_to_line_root",
        parents=Keys((ROOT,)),
        columns=("total", "general"),
        tolerance=EXACT,
    )
    assert Suggestion(children, 2, 0) in suggest_checks(editions(parent, parent), EXACT)


def test_suggest_finds_a_total_row_that_adds_the_rows_of_one_kind() -> None:
    funds = table(
        root(n("10")),
        row("operating", n("6"), kind=RowKind.SUBTOTAL),
        row("general", n("6"), parent=key("operating")),
        row("capital", n("4"), kind=RowKind.SUBTOTAL),
        row("improvement", n("4"), parent=key("capital")),
        columns=("m01",),
    )
    found = suggest_checks(editions(funds, funds), EXACT)
    for kind in (RowKind.ITEM, RowKind.SUBTOTAL):
        column = ColumnSum(
            f"{kind}_rows_add_to_line_root",
            total=ROOT,
            terms=(Plus(Kinds((kind,))),),
            columns=("m01",),
            tolerance=EXACT,
        )
        assert Suggestion(column, 2, 0) in found


def test_the_counts_of_a_suggestion_are_the_tables_where_the_engine_passes_and_fails_it() -> None:
    holds, fails = split(("5", "3", "2")), split(("5", "3", "2"), ("5", "3", "9"))
    tables = editions(holds, holds, fails, holds)
    for each in suggest_checks(tables, EXACT):
        reports = [run_checks([t], [CheckSet(t.id.name, (each.check,), EXACT)]) for t in tables]
        assert each.fails_in == sum(bool(report.failures()) for report in reports)
        assert each.holds_in == sum(
            not report.failures() and any(r.outcome is Outcome.PASS for r in report.results)
            for report in reports
        )


def test_suggest_reads_the_editions_of_one_table() -> None:
    other = replace(split(("5", "3", "2")), id=TableId("other"))
    with pytest.raises(ValueError, match="one table"):
        suggest_checks(editions(split(("5", "3", "2")), other), EXACT)


def test_render_chain_prints_each_suggestion_as_python_that_builds_its_check() -> None:
    children = ChildrenSum(
        "children_add_to_line_root",
        parents=Keys((RowKey.of(grid="revenue", line="total"),)),
        columns=("m01",),
        tolerance=PerOperand(Decimal("0.1")),
        severity=Severity.WARN,
    )
    text = render_chain([Suggestion(SPLIT, 48, 2), Suggestion(children, 50, 0)])
    lines = text.splitlines()
    assert [line.split("  # ")[1] for line in lines] == [
        "holds in 48, fails in 2",
        "holds in 50, fails in 0",
    ]
    names = {**vars(dsl), "Decimal": Decimal, "RowKey": RowKey, "Severity": Severity}
    built = [eval(line.split("  # ")[0].removeprefix(".add"), names) for line in lines]
    assert built == [SPLIT, children]

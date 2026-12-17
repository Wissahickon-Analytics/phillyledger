from dataclasses import replace
from decimal import Decimal

import pytest

from checkedtables.checks.dsl import (
    EXACT,
    Absolute,
    AllRows,
    CellSel,
    CellsEqual,
    Check,
    CheckSet,
    ChildrenSum,
    ColumnSum,
    FileCellSel,
    Kinds,
    PerOperand,
    Plus,
    Ratio,
    RowDifference,
    RowSum,
    bound_of,
    declare,
)
from checkedtables.refs import Sha256
from checkedtables.table import RowKey, RowKind, TableId

ROOT = RowKey.of(line="total")
SUMMARY = TableId("summary")
SCHEDULE = TableId("schedule")
PER_UNIT = PerOperand(Decimal(1))
TWO = Absolute(Decimal(2))
WITH_TOLERANCE = (
    RowSum("split", total="total", parts=("general", "other")),
    RowDifference("variance", minuend="adopted", subtrahend="actual", result="over_under"),
    ColumnSum("column", total=ROOT, terms=(Plus(AllRows()),), columns=("total",)),
    ChildrenSum("children", parents=Kinds((RowKind.TOTAL,)), columns=("total",)),
    CellsEqual(
        "feeds",
        left=(CellSel(SUMMARY, ROOT, "total"),),
        right=(CellSel(SCHEDULE, ROOT, "total"),),
    ),
)
RATIO = Ratio("share", numerator="actual", denominator="adopted", result="percent")
NOT_CELLS_EQUAL = (*WITH_TOLERANCE[:-1], RATIO)
WithTolerance = RowSum | RowDifference | ColumnSum | ChildrenSum | CellsEqual


def kind(check: object) -> str:
    return type(check).__name__


@pytest.mark.parametrize("check", NOT_CELLS_EQUAL, ids=kind)
def test_two_checks_of_one_id_are_refused(check: Check) -> None:
    first = RowSum(check.id, total="total", parts=("general", "other"))
    with pytest.raises(ValueError, match="positions: duplicate check id"):
        declare("positions", EXACT).add(first).add(check)
    with pytest.raises(ValueError, match="positions: duplicate check id"):
        CheckSet("positions", (check, check), EXACT)


def test_two_cells_equal_checks_of_one_id_are_kept() -> None:
    actual = CellsEqual(
        "feeds",
        left=(CellSel(SUMMARY, ROOT, "actual"),),
        right=(CellSel(SCHEDULE, ROOT, "actual"),),
    )
    budget = CellsEqual(
        "feeds",
        left=(CellSel(SUMMARY, ROOT, "budget"),),
        right=(CellSel(SCHEDULE, ROOT, "budget"),),
    )
    checks = declare("cross", EXACT).add(actual).add(budget)
    assert checks.checks == (replace(actual, tolerance=EXACT), replace(budget, tolerance=EXACT))


@pytest.mark.parametrize("check", NOT_CELLS_EQUAL, ids=kind)
def test_a_cells_equal_that_shares_an_id_with_another_relation_is_refused(check: Check) -> None:
    cells = replace(WITH_TOLERANCE[-1], id=check.id)
    with pytest.raises(ValueError, match="positions: duplicate check id"):
        declare("positions", EXACT).add(check).add(cells)
    with pytest.raises(ValueError, match="positions: duplicate check id"):
        CheckSet("positions", (cells, check), EXACT)


def test_two_cells_equal_checks_of_one_id_and_one_first_left_cell_are_refused() -> None:
    first = CellSel(SUMMARY, ROOT, "actual")
    one = CellsEqual("feeds", (first,), (CellSel(SCHEDULE, ROOT, "actual"),))
    other = CellsEqual("feeds", (first,), (CellSel(SCHEDULE, ROOT, "budget"),))
    with pytest.raises(ValueError, match="cross: duplicate check id"):
        declare("cross", EXACT).add(one).add(other)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        pytest.param(
            (CellSel(SUMMARY, ROOT, "total"),), (CellSel(SUMMARY, ROOT, "total"),), id="one_cell"
        ),
        pytest.param(
            (CellSel(SUMMARY, ROOT, "total"), CellSel(SCHEDULE, ROOT, "total")),
            (CellSel(SCHEDULE, ROOT, "total"),),
            id="on_both_sides",
        ),
        pytest.param(
            (CellSel(SUMMARY, ROOT, "total"), CellSel(SUMMARY, ROOT, "total")),
            (CellSel(SCHEDULE, ROOT, "total"),),
            id="twice_on_one_side",
        ),
    ],
)
def test_a_cells_equal_that_names_a_cell_twice_is_refused(
    left: tuple[CellSel, ...], right: tuple[CellSel, ...]
) -> None:
    with pytest.raises(ValueError, match="feeds: a CellsEqual names a cell twice"):
        CellsEqual("feeds", left, right)


def test_a_cells_equal_of_cells_of_files_and_cells_of_none_is_refused() -> None:
    named = FileCellSel(Sha256("a" * 64), SUMMARY, ROOT, "total")
    unnamed = CellSel(SCHEDULE, ROOT, "total")
    for left, right in (((named,), (unnamed,)), ((unnamed,), (named,))):
        with pytest.raises(ValueError, match="feeds: a CellsEqual names a file for every cell"):
            CellsEqual("feeds", left, right)


def test_two_cells_equal_checks_of_one_id_on_one_cell_of_two_files_are_kept() -> None:
    later, earlier = Sha256("b" * 64), Sha256("a" * 64)
    one = CellsEqual(
        "agrees",
        (FileCellSel(later, SUMMARY, ROOT, "total"),),
        (FileCellSel(earlier, SUMMARY, ROOT, "total"),),
    )
    other = CellsEqual(
        "agrees",
        (FileCellSel(earlier, SUMMARY, ROOT, "total"),),
        (FileCellSel(later, SUMMARY, ROOT, "prior"),),
    )
    assert CheckSet("series", (one, other), EXACT).checks == (one, other)


def test_a_cells_equal_with_an_empty_side_is_refused() -> None:
    cell = CellSel(SUMMARY, ROOT, "total")
    for left, right in (((cell,), ()), ((), (cell,))):
        with pytest.raises(ValueError, match="feeds: each side of a CellsEqual names a cell"):
            CellsEqual("feeds", left, right)


@pytest.mark.parametrize("check", WITH_TOLERANCE, ids=kind)
def test_add_fills_a_missing_tolerance_from_the_default(check: WithTolerance) -> None:
    empty = declare("positions", PER_UNIT)
    added = empty.add(check)
    assert added.checks == (replace(check, tolerance=PER_UNIT),)
    assert added.default_tolerance == PER_UNIT
    assert empty.checks == ()


@pytest.mark.parametrize("check", WITH_TOLERANCE, ids=kind)
def test_add_keeps_a_tolerance_the_check_names(check: WithTolerance) -> None:
    named = replace(check, tolerance=TWO)
    assert declare("positions", PER_UNIT).add(named).checks == (named,)


def test_add_leaves_a_ratio_as_declared() -> None:
    assert declare("positions", PER_UNIT).add(RATIO).checks == (RATIO,)


def test_bound_of_gives_the_three_bounds() -> None:
    assert bound_of(EXACT, 12) == 0
    assert bound_of(PerOperand(Decimal("0.1")), 12) == Decimal("0.65")
    assert bound_of(PerOperand(Decimal(1)), 2) == Decimal("1.5")
    assert bound_of(PerOperand(Decimal(1000)), 0) == Decimal(500)
    assert bound_of(TWO, 12) == Decimal(2)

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
    Kinds,
    PerOperand,
    Plus,
    Ratio,
    RowDifference,
    RowSum,
    bound_of,
    declare,
)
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

"""The columns of the supplemental report's two kinds of statement, what they mean and their checks.

A revenue statement prints two budgets, two actuals, a percent and a change. The Statement of Net
Revenue, the revenue by major source and the summary of net revenues by fund each print those six.

An activity statement prints what the City may spend, the original and the final appropriations,
beside what it committed and spent. The summary of activity by fund, the classes of a fund and the
classes of its agencies print that in one of four layouts.
"""

from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from types import MappingProxyType

from checkedtables.checks.dsl import (
    EXACT,
    CheckSet,
    ChildrenSum,
    Kinds,
    Ratio,
    RowDifference,
    RowSum,
    declare,
)
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.kinds import DashMeaning, Density, PercentSign, Pieces, ValueKind
from checkedtables.pipeline import CutPage
from checkedtables.table import Finding, RowKind, Severity
from datadesk.core.measures import (
    Basis,
    Derived,
    Meaning,
    MeasureSet,
    MeasureSpec,
    NotPublished,
    Scope,
    Stated,
)
from datadesk.core.tables.supp_common import Statement, caption_findings
from datadesk.core.vocab import How, Kind, Quantity, Version, Window


def money(name: str, caption: str, pieces: Pieces = Pieces.REFUSE) -> ColumnSpec:
    """Return a column of dollars, whose dash is zero and whose blank cell holds nothing.

    Parameters
    ----------
    pieces : Pieces
        What an amount printed as several words reads as, such as the "6,5 17 ,4 8 7,2 77 . 7 7" of
        FY2025 page 11 (SUPOP-Q80).
    """
    return ColumnSpec(
        name,
        caption,
        ValueKind.MONEY,
        # SUPOP-Q85: FY2019 page 65 prints two amounts in whole dollars, and FY2020 page 67 three.
        NumberFormat(decimals=None, pieces=pieces),
        dash=DashMeaning.ZERO,
        density=Density.SPARSE,
    )


def percent(caption: str, pieces: Pieces = Pieces.REFUSE) -> ColumnSpec:
    """Return the column ``percent``, printed with or without its sign, whose dash is no value."""
    return ColumnSpec(
        "percent",
        caption,
        ValueKind.PERCENT,
        NumberFormat(decimals=None, percent=PercentSign.OPTIONAL, pieces=pieces),
        density=Density.SPARSE,
    )


# SUPOP-Q57: a caption can reach into the lane to its right, as "Estimate" does on FY2010 page 73
# and "Collected" on page 35. SUPOP-Q73: FY2014 page 47 prints "Fiscal" with no year, and "Fiscal
# USD)" over the prior actual. SUPOP-Q86: twelve pages of the Hotel Tax and Car Rental Tax funds
# print "FISCAL" there, and five of the Water fund a year alone.
_BUDGET = r"Fiscal(?: \d{4})? (?:Estimate )?Budget(?: Estimate)?"
_ACTUAL = r"(?:(?i:Fiscal)(?: \d{4}| USD\))?|\d{4}) (?:Estimate |Collected )?Actual"
UNNAMED_BUDGETS = (_BUDGET, _BUDGET)
NAMED_BUDGETS = (rf"Original {_BUDGET}", rf"Final {_BUDGET}")


def revenue_columns(
    budgets: tuple[str, str], collected: str, pieces: Pieces = Pieces.REFUSE
) -> tuple[ColumnSpec, ...]:
    """Return the six columns. The two actuals print one caption, the report's year first.

    Parameters
    ----------
    budgets : tuple[str, str]
        The captions of the original and the final budget, `NAMED_BUDGETS` or `UNNAMED_BUDGETS`.
    collected : str
        The caption of the percent.
    """
    original, final = budgets
    return (
        money("original", original, pieces),
        money("final", final, pieces),
        money("actual", _ACTUAL, pieces),
        percent(collected, pieces),
        money("prior_actual", _ACTUAL, pieces),
        money("increase", r"Increase \(Decrease\)", pieces),
    )


REVENUE_SIGNATURE = (r"Budget", r"Actual", r"Collected", r"\(Decrease\)")
_YEARS_BACK = MappingProxyType({"original": 0, "final": 0, "actual": 0, "prior_actual": 1})
_REVENUE_MONEY = ("original", "final", "actual", "prior_actual", "increase")
_FY = Window.FISCAL_YEAR
_REVENUE: Mapping[str, Meaning] = MappingProxyType(
    {
        "original": Stated(Kind.BUDGET, _FY, version=Version.ADOPTED),
        "final": Stated(Kind.BUDGET, _FY, version=Version.REVISED),
        "actual": Stated(Kind.ACTUAL, _FY),
        "percent": Derived(How.RATIO, of=("actual", "final")),
        "prior_actual": Stated(Kind.ACTUAL, _FY, year=-1),
        "increase": Derived(How.DIFFERENCE, of=("actual", "prior_actual"), dated_by="actual"),
    }
)


def revenue_years(
    statement: Statement, page: CutPage
) -> tuple[tuple[Finding, ...], frozenset[str]]:
    """Hold the year over each budget and actual to its own, as `caption_findings` does."""
    return caption_findings(statement, page.number, page.binding, _YEARS_BACK)


def _described(era: Era, meanings: Mapping[str, Meaning]) -> MeasureSet:
    return MeasureSet(
        tuple(
            MeasureSpec(
                column.name,
                meanings[column.name],
                "percent" if column.kind is ValueKind.PERCENT else "USD",
                Decimal(1),
                Basis.FLOW,
            )
            for column in era.columns
        )
    )


def revenue_measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the six columns of a revenue statement, each a flow of a fiscal year.

    Each is in dollars but the percent. The increase is the change of the actual from the year
    before, dated at the later year (decision 28).
    """
    return _described(era, _REVENUE)


def revenue_checks(table: str) -> CheckSet:
    """Declare the sums of a revenue statement and the two relations across each of its rows.

    The sums and the differences are exact and block. The percent is the actual over the final
    budget, and its failures warn, as the old release never checked it. A statement whose every
    percent is a dash blocks unless one of two cases holds in every row but a heading that prints
    nothing. Both budgets are zero, as on FY2010 page 73 (decision 73), or the actual is zero and
    both budgets have a value, as on FY2012 page 76 (SUPOP-Q94, decision 74).
    """
    collected = Ratio(
        "percent_collected",
        "actual",
        "final",
        "percent",
        severity=Severity.WARN,
        zero_bases=("original", "final"),
    )
    totals = Kinds((RowKind.SUBTOTAL, RowKind.TOTAL))
    return (
        declare(table, tolerance=EXACT)
        .add(ChildrenSum("sections_add_up", totals, _REVENUE_MONEY))
        .add(RowDifference("increase_is_actual_less_prior", "actual", "prior_actual", "increase"))
        .add(collected)
    )


# SUPOP-Q57: words of a caption and of the title over it reach into the next lane, so the words over
# a lane may hold one of them between its own. `cut_statement` leaves it out of the caption.
_APPROPRIATIONS = r"(?:Fiscal \d{4} )?(?:\(1\) )?(?:Appropriation )?(?:Class )?Appropriations"
_OBLIGATED = r"Percent (?:of )?(?:Unencumbered )?Total (?:of )?Obligations (?:to )?Appropriations"


def activity_columns(pieces: Pieces = Pieces.REFUSE) -> tuple[ColumnSpec, ...]:
    """Return the nine columns that FY2021 pages 75 and 76 print, in print order.

    Each other page prints fewer of them. What FAMIS and "Fd BAL/AP Adjs" hold no page says
    (SUPOP-Q15).
    """
    return (
        money("original", rf"Original {_APPROPRIATIONS}", pieces),
        money("final", rf"Final {_APPROPRIATIONS}", pieces),
        money("encumbrances", r"Encumbrances", pieces),
        money("famis", r"FAMIS", pieces),
        money("adjustments", r"Fd BAL/AP Adjs", pieces),
        money("expenditures", r"Expenditures", pieces),
        money("obligations", r"(?:Total (?:\(\d\) )?)?Obligations", pieces),
        money("unencumbered", r"Unencumbered Balance of Appropriations", pieces),
        percent(_OBLIGATED, pieces),
    )


def _without(columns: tuple[ColumnSpec, ...], *names: str) -> tuple[ColumnSpec, ...]:
    return tuple(column for column in columns if column.name not in names)


_FAMIS = ("famis", "adjustments")
_FIVE, _SIX, _SEVEN, _NINE = "five", "six", "seven", "nine"


def activity_eras(pieces: Pieces = Pieces.REFUSE) -> tuple[Era, ...]:
    """Return the four layouts of an activity statement, each told by its captions.

    ``five`` is the summary of activity to FY2007, and ``seven`` nearly every other statement.
    ``six`` has no expenditures, as the Grants Revenue fund's agencies on pages 53 to 56 of FY2018
    (SUPOP-Q75), and ``nine`` is pages 75 and 76 of FY2021.
    """
    columns = activity_columns(pieces)
    dates = (date(2002, 7, 1), None)
    captions = (r"Original", r"Encumbrances", r"Obligations")
    return (
        Era(
            _FIVE,
            (*captions, r"Expenditures"),
            _without(columns, *_FAMIS, "unencumbered", "percent"),
            dates,
            excludes=(r"Unencumbered",),
        ),
        Era(
            _SIX,
            (*captions, r"Unencumbered"),
            _without(columns, *_FAMIS, "expenditures"),
            dates,
            excludes=(r"Expenditures",),
        ),
        Era(
            _SEVEN,
            (*captions, r"Expenditures", r"Unencumbered"),
            _without(columns, *_FAMIS),
            dates,
            excludes=(r"FAMIS",),
        ),
        Era(_NINE, (*captions, r"Expenditures", r"Unencumbered", r"FAMIS"), columns, dates),
    )


_ACTIVITY: Mapping[str, Meaning] = MappingProxyType(
    {
        "original": Stated(Kind.BUDGET, _FY, version=Version.ADOPTED),
        "final": Stated(Kind.BUDGET, _FY, version=Version.REVISED),
        "encumbrances": Stated(Kind.ACTUAL, _FY, quantity=Quantity.ENCUMBRANCES),
        "famis": NotPublished("no page says what FAMIS holds (SUPOP-Q15)"),
        "adjustments": NotPublished("no page says what Fd BAL/AP Adjs holds (SUPOP-Q15)"),
        "expenditures": Stated(Kind.ACTUAL, _FY, quantity=Quantity.EXPENDITURES),
        "obligations": Stated(Kind.ACTUAL, _FY, quantity=Quantity.OBLIGATIONS),
        "unencumbered": Derived(How.DIFFERENCE, of=("final", "obligations")),
        "percent": Derived(How.RATIO, of=("obligations", "final")),
    }
)


def activity_measures(era: Era, scope: Scope) -> MeasureSet:
    """Describe the columns of an activity statement, each a flow of a fiscal year.

    Each is in dollars but the percent. The encumbrances are the year's share of its obligations,
    so they are a flow as the expenditures are. The two columns of ``nine`` that no page explains
    are not published.
    """
    return _described(era, _ACTIVITY)


def activity_checks(table: str, era: str) -> CheckSet:
    """Declare the sums of an activity statement and the relations that its layout prints.

    The sums and the relations of dollars are exact and block. The percent is the obligations over
    the final appropriations, and its failures warn. ``six`` prints no expenditures, so nothing
    adds up to its obligations.
    """
    columns = {each.name: each.columns for each in activity_eras()}[era]
    amounts = tuple(column.name for column in columns if column.kind is ValueKind.MONEY)
    totals = Kinds((RowKind.SUBTOTAL, RowKind.TOTAL))
    checks = declare(table, EXACT, (era,)).add(ChildrenSum("sections_add_up", totals, amounts))
    if era != _SIX:
        checks = checks.add(
            RowSum(
                "obligations_are_encumbrances_and_expenditures",
                "obligations",
                ("encumbrances", "expenditures"),
            )
        )
    if era == _NINE:
        checks = checks.add(
            RowSum("expenditures_are_famis_and_adjustments", "expenditures", _FAMIS)
        )
    if era == _FIVE:
        return checks
    return checks.add(
        RowDifference(
            "unencumbered_is_final_less_obligations", "final", "obligations", "unencumbered"
        )
    ).add(Ratio("percent_obligated", "obligations", "final", "percent", severity=Severity.WARN))

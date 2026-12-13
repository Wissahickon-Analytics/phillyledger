from datetime import date
from decimal import Decimal

from checkedtables.table import RowKey, TableId
from datadesk.core.domain import EditionKey, Period, Stage
from datadesk.core.measures import Basis, Derived, Scope, Stated, dated_as, period_of
from datadesk.core.periods import fiscal_year_of
from datadesk.core.tables.bib_history import ERAS, TABLE, measures
from datadesk.core.vocab import Kind, Version, Window

ROW = RowKey.of(line="total")
FY = Window.FISCAL_YEAR
NONE = Version.NONE
ADOPTED = Version.ADOPTED
USD = ("USD", Decimal(1), Basis.FLOW)
ACTUAL, PROJECTION, BUDGET = Kind.ACTUAL, Kind.PROJECTION, Kind.BUDGET
Pinned = tuple[Kind | str, Version, Window, date, date, str, Decimal, Basis, tuple[str, ...], int]


def fiscal(year: int) -> tuple[date, date]:
    return date(year - 1, 7, 1), date(year, 6, 30)


# Each column of the adopted book of a fiscal year as the page means it: kind, version, window,
# the first and last day of its period, unit, scale, basis, the operands of a change in order,
# and the year it is published under.
PINNED: dict[int, dict[str, Pinned]] = {
    2025: {
        "prior_actual": (ACTUAL, NONE, FY, *fiscal(2023), *USD, (), 2023),
        "estimate_increase": (
            "derived",
            NONE,
            FY,
            *fiscal(2024),
            *USD,
            ("estimate", "prior_actual"),
            2024,
        ),
        "estimate": (PROJECTION, NONE, FY, *fiscal(2024), *USD, (), 2024),
        "budget_increase": ("derived", NONE, FY, *fiscal(2025), *USD, ("budget", "estimate"), 2025),
        "budget": (BUDGET, ADOPTED, FY, *fiscal(2025), *USD, (), 2025),
    },
    2026: {
        "prior_actual": (ACTUAL, NONE, FY, *fiscal(2024), *USD, (), 2024),
        "prior_adopted": (BUDGET, ADOPTED, FY, *fiscal(2025), *USD, (), 2025),
        "estimate_increase": (
            "derived",
            NONE,
            FY,
            *fiscal(2025),
            *USD,
            ("estimate", "prior_adopted"),
            2025,
        ),
        "estimate": (PROJECTION, NONE, FY, *fiscal(2025), *USD, (), 2025),
        "budget_increase": ("derived", NONE, FY, *fiscal(2026), *USD, ("budget", "estimate"), 2026),
        "budget": (BUDGET, ADOPTED, FY, *fiscal(2026), *USD, (), 2026),
    },
    2027: {
        "prior_actual": (ACTUAL, NONE, FY, *fiscal(2025), *USD, (), 2025),
        "prior_increase": (
            "derived",
            NONE,
            FY,
            *fiscal(2026),
            *USD,
            ("prior_adopted", "prior_actual"),
            2026,
        ),
        "prior_adopted": (BUDGET, ADOPTED, FY, *fiscal(2026), *USD, (), 2026),
        "estimate_increase": (
            "derived",
            NONE,
            FY,
            *fiscal(2026),
            *USD,
            ("estimate", "prior_adopted"),
            2026,
        ),
        "estimate": (PROJECTION, NONE, FY, *fiscal(2026), *USD, (), 2026),
        "budget_increase": ("derived", NONE, FY, *fiscal(2027), *USD, ("budget", "estimate"), 2027),
        "budget": (BUDGET, ADOPTED, FY, *fiscal(2027), *USD, (), 2027),
    },
}
LAYOUTS = {2025: "five", 2026: "six", 2027: "seven"}


def scope(year: int) -> Scope:
    (era,) = [era for era in ERAS if era.name == LAYOUTS[year]]
    edition = EditionKey("bib", Period(*fiscal(year)), Stage.ADOPTED)
    printed = frozenset(column.name for column in era.columns)
    return Scope(edition, TableId(TABLE), printed, edition.period.end)


def described(year: int) -> dict[str, Pinned]:
    (era,) = [era for era in ERAS if era.name == LAYOUTS[year]]
    built = measures(era, scope(year))
    found: dict[str, Pinned] = {}
    for spec in built.columns:
        dating = dated_as(built, ROW, spec.column)
        period = period_of(dating, scope(year))
        match spec.meaning:
            case Stated(kind=kind, version=version):
                kind_name, operands = kind, ()
            case Derived(of=of):
                kind_name, version, operands = "derived", NONE, of
            case _:
                raise AssertionError(spec)
        found[spec.column] = (
            kind_name,
            version,
            dating.window,
            period.start,
            period.end,
            spec.unit,
            spec.scale,
            spec.basis,
            operands,
            fiscal_year_of(period.end),
        )
    return found


def test_the_three_layouts_have_the_pinned_measures() -> None:
    for year, columns in PINNED.items():
        (era,) = [era for era in ERAS if era.name == LAYOUTS[year]]
        assert [column.name for column in era.columns] == list(columns), year
        assert described(year) == columns, year


def test_the_prior_change_of_fy2027_ends_june_30_2026() -> None:
    (era,) = [era for era in ERAS if era.name == "seven"]
    built = measures(era, scope(2027))
    period = period_of(dated_as(built, ROW, "prior_increase"), scope(2027))
    assert (period.start, period.end) == (date(2025, 7, 1), date(2026, 6, 30))
    assert described(2027)["prior_increase"][-1] == 2026

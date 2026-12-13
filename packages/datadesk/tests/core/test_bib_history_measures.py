from datetime import date
from decimal import Decimal
from types import MappingProxyType

from checkedtables.cells import Amount
from checkedtables.columns import Binding, Era
from checkedtables.kinds import SourceKind
from checkedtables.labels import Label
from checkedtables.pipeline import CutPage, CutPages
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Column, Row, RowKey, RowKind, Table, TableId
from checkedtables.words import Document, Page, Word, WordSource
from datadesk.core.domain import EditionKey, Period, Stage
from datadesk.core.measures import Basis, Scope
from datadesk.core.release.proof import CellProof, Proof
from datadesk.core.release.rows import ReleaseRow, to_release_rows
from datadesk.core.tables.bib_history import ERAS, TABLE, measures
from datadesk.core.vocab import Kind, Version, Window

ROW = RowKey.of(line="total")
FY = Window.FISCAL_YEAR
NONE = Version.NONE
ADOPTED = Version.ADOPTED
USD = ("USD", Decimal(1), Basis.FLOW)
ACTUAL, PROJECTION, BUDGET = Kind.ACTUAL, Kind.PROJECTION, Kind.BUDGET
Pinned = tuple[Kind | str, Version, Window, date, date, str, Decimal, Basis, tuple[str, ...], int]
SHA = Sha256("b" * 64)
NUMBER = Word(WordRef(SHA, 1, 0), "1", Box(300.0, 100.0, 305.0, 108.0), False, None, None)
SOURCE = WordSource(SourceKind.TEXT_LAYER, "test")
DOCUMENT = Document(SHA, (Page(SHA, 1, 612.0, 792.0, 0, SOURCE, (NUMBER,)),))


def fiscal(year: int) -> tuple[date, date]:
    return date(year - 1, 7, 1), date(year, 6, 30)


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


def era_of(year: int) -> Era:
    (era,) = [era for era in ERAS if era.name == LAYOUTS[year]]
    return era


def scope(year: int) -> Scope:
    edition = EditionKey("bib", Period(*fiscal(year)), Stage.ADOPTED)
    printed = frozenset(column.name for column in era_of(year).columns)
    return Scope(edition, TableId(TABLE), printed, edition.period.end)


def released(year: int) -> dict[str, ReleaseRow]:
    era = era_of(year)
    columns = tuple(Column(spec.name, spec.kind, spec.caption, True) for spec in era.columns)
    one = Amount(Decimal(1), "1", (NUMBER.ref,), SourceKind.TEXT_LAYER)
    label = Label("Total", "Total", "total", "total", (), None)
    total = Row(ROW, RowKind.TOTAL, label, None, 1, (), (one,) * len(columns), None, None)
    table = Table(TableId(TABLE), SHA, era.name, (1,), columns, (total,))
    binding = Binding(era.name, (), 0.0)
    cut = CutPages(era, binding, (CutPage(1, SourceKind.TEXT_LAYER, (), binding, (), ()),), ())
    unchecked = CellProof(Proof.UNCHECKED, (), ())
    proof = MappingProxyType({(table.id, ROW, column.name): unchecked for column in columns})
    built = measures(era, scope(year))
    rows = to_release_rows(
        "bib_obligation_history", scope(year), table, cut, DOCUMENT, built, proof, frozenset()
    )
    return {row.column: row for row in rows}


def described(year: int) -> dict[str, Pinned]:
    return {
        column: (
            row.kind,
            row.version,
            row.window,
            row.period_start,
            row.period_end,
            row.unit,
            row.scale,
            row.basis,
            () if row.derived_from is None else tuple(row.derived_from.split(",")),
            row.value_year,
        )
        for column, row in released(year).items()
    }


def test_the_three_layouts_have_the_pinned_measures() -> None:
    for year, columns in PINNED.items():
        assert [column.name for column in era_of(year).columns] == list(columns), year
        assert described(year) == columns, year


def test_the_prior_change_of_fy2027_ends_june_30_2026() -> None:
    row = released(2027)["prior_increase"]
    assert (row.period_start, row.period_end, row.value_year) == (
        date(2025, 7, 1),
        date(2026, 6, 30),
        2026,
    )

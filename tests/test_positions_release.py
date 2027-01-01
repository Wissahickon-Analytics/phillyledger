import re
from collections.abc import Callable
from csv import DictReader
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Clamped, Context, Decimal, DefaultContext, localcontext
from functools import cache
from io import StringIO
from json import loads
from re import fullmatch
from typing import Any

import pyarrow.parquet as pq
import pytest
from packages.datadesk.tests.core.editions import checked_of
from packages.datadesk.tests.fixtures.p1 import OLDER_RUNS, RUNS, TEXT_RUNS
from pyarrow import BufferReader
from tests.test_p1_pages import fixture_page, stem
from tests.test_positions_checks import (
    checked_with,
    finance_133,
    parsed_document,
    repo,
    table_in,
    with_records,
    with_table,
)
from tests.test_qcmr_positions import BY_EDITION, document, table_of
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Reading, Text, Unreadable
from checkedtables.checks.report import report_rows
from checkedtables.columns import Binding, bind_by_position
from checkedtables.kinds import DashMeaning, SourceKind, UnreadableReason
from checkedtables.lex import split_numeric_runs
from checkedtables.lines import page_lines
from checkedtables.pipeline import CutPages
from checkedtables.records import ReviewedReading
from checkedtables.table import RowKey, RowKind, Table
from datadesk.core.catalog import Withheld
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed, ParsedDocument
from datadesk.core.measures import (
    Basis,
    Derived,
    MeasureSet,
    MeasureSpec,
    NotPublished,
    Scope,
    Stated,
    measure_for,
    scope_for,
    subject_of,
)
from datadesk.core.records import EditionNote, NoteKind
from datadesk.core.release.encode import (
    decode_csv,
    decode_parquet,
    encode_checks,
    encode_csv,
    encode_parquet,
    release_vocabulary,
)
from datadesk.core.release.proof import Proof, proof_of
from datadesk.core.release.rows import BoundBy, ReleaseRow, to_release_rows
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_cash import LIFECYCLE
from datadesk.core.tables.qcmr_positions import ERAS
from datadesk.core.vintage import VintagePolicy, select_canonical, subject_key
from datadesk.core.vocab import How, Version, Window
from phillyledger.manifest import (
    Manifest,
    ReleaseId,
    Vocabulary,
    VocabularyProblem,
    WithheldEntries,
    parse_manifest,
    render_manifest,
    vocabulary_problems,
)

DATASET = "qcmr_positions"
PRIOR = ("prior_general", "prior_other", "prior_total")
FY2024 = tuple(
    f"qcmr:{end}:none" for end in ("2023-09-30", "2023-12-31", "2024-03-31", "2024-06-30")
)
FY2025 = tuple(
    f"qcmr:{end}:none" for end in ("2024-09-30", "2024-12-31", "2025-03-31", "2025-06-30")
)
FY2026 = tuple(
    f"qcmr:{end}:none" for end in ("2025-09-30", "2025-12-31", "2026-03-31", "2026-06-30")
)
FY2020 = tuple(
    f"qcmr:{end}:none" for end in ("2019-09-30", "2019-12-31", "2020-03-31", "2020-06-30")
)
FY2021 = tuple(
    f"qcmr:{end}:none" for end in ("2020-09-30", "2020-12-31", "2021-03-31", "2021-06-30")
)
JUNE_2023, JUNE_2024, LAST = "qcmr:2023-06-30:none", FY2024[-1], FY2026[-1]
JUNE_2019, SEPTEMBER_2021 = "qcmr:2019-06-30:none", "qcmr:2021-09-30:none"
SEPTEMBER_2026 = "qcmr:2026-09-30:none"
SCHOOLS = str(RowKey.of(dept="phl_dept_office_of_community_schools_and_pre_k"))
EDUCATION = str(RowKey.of(dept="phl_dept_office_of_education"))
FAMILIES = str(RowKey.of(dept="phl_dept_office_of_children_and_families"))
QUARTER_END = ("actual_general", "actual_other", "actual_total")
WITHHELD = {
    (edition, f"dept={dept}", column)
    for editions, depts in (
        (FY2024, ("phl_dept_commerce", "phl_dept_aviation")),
        (FY2025, ("phl_dept_office_of_education",)),
    )
    for edition in editions
    for dept in depts
    for column in PRIOR
}
OLDER_WITHHELD = {
    (edition, row, column)
    for editions, row in ((FY2020, EDUCATION), (FY2021, FAMILIES))
    for edition in editions
    for column in PRIOR
}
FINANCE = str(RowKey.of(dept="phl_dept_finance"))
ROOT = str(RowKey.of(line="total_all_funds"))
MONTH_END = ("actual_general", "actual_other", "actual_total", "over_under")
PERIOD_ENDING = re.compile(r"FOR THE PERIOD ENDING (\w+ \d{1,2}, \d{4})")
Described = tuple[object, ...]
VOCABULARY = {
    "kind": {
        "actual": "A recorded result.",
        "budget": "An amount authorized or planned, with the version of the budget it is.",
        "projection": "The publisher's forecast for a window that has not closed.",
        "derived": "A value the publisher computed from other values, as how and derived_from say.",
    },
    "version": {
        "none": "Not a budget amount.",
        "adopted": "The budget as first enacted, printed as Adopted or Original.",
        "revised": (
            "The budget as changed after adoption, at the edition's date, printed as Final or "
            "Revised."
        ),
        "proposed": "The Mayor's proposed budget, before City Council acts on it.",
        "target": "The administration's target, printed as Target Budget or YTD Target Plan.",
    },
    "window": {
        "month": "One calendar month.",
        "quarter": (
            "One quarter of the fiscal year: July to September, October to December, January to "
            "March or April to June."
        ),
        "fiscal_ytd": "From July 1 to the end of the edition's period.",
        "calendar_ytd": "From January 1 to the end of the edition's period.",
        "fiscal_year": "The City's fiscal year, from July 1 to June 30.",
        "calendar_year": "A calendar year, from January 1 to December 31.",
        "tax_year": "The tax year that a return is filed for.",
    },
    "quantity": {
        "obligations": "Expenditures plus encumbrances.",
        "expenditures": "Amounts spent.",
        "encumbrances": "Amounts committed and not yet spent.",
        "not_financed": "Capital authorizations with no financing yet.",
        "encumbered_authorizations": (
            "Encumbered capital authorizations, printed as Beginning or Ending Encumbered "
            "Authorizations."
        ),
        "authorizations_merged": (
            "Capital authorizations merged, printed as Financed Authorizations Merged."
        ),
        "cash": "Cash received, before accruals.",
        "budget_basis": (
            "The amount as the budget counts it: for revenue, cash plus accruals and any amount "
            "printed as Not Accrued, and for obligations, cash plus vouchers payable and "
            "encumbrances, and any amount printed as Mergers."
        ),
        "accruals": "Amounts accrued to the year and not yet received as cash.",
        "not_accrued": "The amount printed as Not Accrued in the QCMR cash report.",
        "vouchers_payable": "The amount printed as Vouchers Payable in the QCMR cash report.",
        "mergers": "The amount printed as Mergers in the QCMR cash report of FY2007 to FY2010.",
        "transactions": "Recorded deed transfers, printed as Records.",
        "accounts": "Taxpayer accounts or filers.",
    },
    "how": {
        "difference": "The first operand minus each later operand.",
        "percent_change": "The first operand less the second, as a percent of the second.",
        "ratio": "The first operand as a percent of the second.",
        "share": "The part, as a percent of the whole that the one operand holds.",
        "annual_growth": (
            "The compound yearly rate of growth from the second operand to the first."
        ),
    },
    "dim": {
        "fund": "The fund: a fund id of the registry, or all for every fund.",
        "residency": "Whether the taxpayer is a resident: resident, nonresident or all.",
        "tax_base": "The base of the tax: net_income, gross_receipts or all.",
    },
}
KEY = ("dataset", "edition_id", "table", "table_instance", "row_key", "column")
ROW_SCHEMA = (
    ("dataset", "string", False),
    ("edition_id", "string", False),
    ("doc_sha256", "string", False),
    ("table", "string", False),
    ("table_instance", "string", False),
    ("row_key", "string", False),
    ("row_kind", "string", False),
    ("label_printed", "string", False),
    ("marks", "string", False),
    ("entity_id", "string", True),
    ("entity_status", "string", False),
    ("column", "string", False),
    ("caption_printed", "string", False),
    ("kind", "string", False),
    ("version", "string", False),
    ("window", "string", False),
    ("quantity", "string", True),
    ("dims", "string", False),
    ("how", "string", True),
    ("derived_from", "string", True),
    ("value", "decimal128(38, 6)", True),
    ("printed", "string", True),
    ("mark_meaning", "string", True),
    ("unit", "string", False),
    ("scale", "decimal128(38, 6)", False),
    ("value_year", "int32", False),
    ("period_start", "date32[day]", False),
    ("period_end", "date32[day]", False),
    ("basis", "string", False),
    ("reading", "string", False),
    ("review_id", "string", True),
    ("page", "int32", False),
    ("box", "string", False),
    ("word_source", "string", False),
    ("proof", "string", False),
    ("bound_by", "string", False),
    ("check_ids", "string", False),
    ("ack_ids", "string", False),
    ("is_canonical", "bool", False),
)
CHECKS_HEADER = (
    "doc_sha256",
    "check_id",
    "table",
    "row",
    "column",
    "outcome",
    "severity",
    "residual",
    "bound",
    "page",
    "n_parts",
    "acknowledgment",
)


@cache
def checked() -> tuple[CheckedEdition, ...]:
    return checked_of([parsed_document(run.edition) for run in RUNS], repo())


def scope_of(edition: CheckedEdition, table: Table) -> Scope:
    printed = frozenset(column.name for column in table.columns if column.printed)
    scope, _ = scope_for(edition.version, table.id, printed, ())
    return scope


def cuts_in(document: ParsedDocument) -> tuple[CutPages, ...]:
    assert isinstance(document.result, Parsed), document.result
    return document.result.cuts


def cut_in(document: ParsedDocument) -> CutPages:
    (cut,) = cuts_in(document)
    return cut


def measures_of(table: Table, scope: Scope) -> MeasureSet:
    table_entry = entry(table.id.name)
    (era,) = [each for each in table_entry.eras if each.name == table.era]
    return table_entry.measures(era, scope)


def rows_of(edition: CheckedEdition) -> tuple[ReleaseRow, ...]:
    tables = tuple(table for document in edition.parsed for table in document.tables)
    docs = [document.doc for document in edition.parsed]
    proof = proof_of(edition.report, edition.gate, tables, docs)
    withheld = repo().catalog.dataset(edition.dataset).withheld_in(edition.version.edition)
    return tuple(
        row
        for document in edition.parsed
        for table, cut in zip(document.tables, cuts_in(document), strict=True)
        for row in to_release_rows(
            edition.dataset,
            scope_of(edition, table),
            table,
            cut,
            document.doc,
            measures_of(table, scope_of(edition, table)),
            proof,
            withheld,
        )
    )


def vintage() -> VintagePolicy:
    return repo().catalog.dataset(DATASET).vintage


@cache
def release_rows() -> tuple[ReleaseRow, ...]:
    return select_canonical(
        vintage(), [row for edition in checked() for row in rows_of(edition)], {}
    )


@cache
def by_cell() -> dict[tuple[str, str, str], ReleaseRow]:
    return {(row.edition_id, row.row_key, row.column): row for row in release_rows()}


def joined(dims: tuple[tuple[str, str], ...]) -> str:
    return "|".join(f"{name}={value}" for name, value in sorted(dims))


def expected(spec: MeasureSpec, measures: MeasureSet, row: RowKey) -> Described:
    match spec.meaning:
        case Stated() as stated:
            return (
                stated.kind,
                stated.version,
                stated.window,
                stated.quantity,
                joined(stated.dims),
                None,
                None,
            )
        case Derived() as derived:
            assert derived.dated_by is not None, spec
            dating = measure_for(measures, row, derived.dated_by).meaning
            assert isinstance(dating, Stated), spec
            return (
                "derived",
                Version.NONE,
                dating.window,
                None,
                joined(derived.dims),
                derived.how,
                ",".join(derived.of),
            )
        case NotPublished():
            raise AssertionError(spec)


def described(row: ReleaseRow) -> Described:
    return (row.kind, row.version, row.window, row.quantity, row.dims, row.how, row.derived_from)


def test_every_release_row_carries_its_columns_description() -> None:
    measured = {
        (edition.version.edition.id(), table.id.name): (scope, measures_of(table, scope))
        for edition in checked()
        for document in edition.parsed
        for table in document.tables
        for scope in (scope_of(edition, table),)
    }
    by_column: dict[str, set[Described]] = {}
    for release in release_rows():
        scope, measures = measured[(release.edition_id, release.table)]
        key = RowKey.parse(release.row_key)
        spec = measure_for(measures, key, release.column)
        assert described(release) == expected(spec, measures, key), release
        assert subject_key(release) == subject_of(spec, scope), release
        by_column.setdefault(release.column, set()).add(described(release))
    assert len(measured) == 21
    assert len(release_rows()) == 12_270
    assert len(by_column) == 10
    assert all(len(descriptions) == 1 for descriptions in by_column.values()), by_column
    assert len({only for (only,) in by_column.values()}) == 10


def test_the_june_2024_count_and_the_fy2025_year_end_actual_are_one_subject() -> None:
    june = by_cell()[(JUNE_2024, FINANCE, "actual_total")]
    priors = [by_cell()[(edition, FINANCE, "prior_total")] for edition in FY2025]
    subjects = {subject_key(row) for row in (june, *priors)}
    assert len(subjects) == 1
    (subject,) = subjects
    assert subject is not None
    assert (subject.start, subject.end) == (None, date(2024, 6, 30))
    assert (june.window, {row.window for row in priors}) == (
        Window.QUARTER,
        {Window.FISCAL_YEAR},
    )
    assert june.is_canonical
    assert [row.is_canonical for row in priors] == [False, False, False, True]

    def in_june(column: str) -> object:
        return subject_key(by_cell()[(JUNE_2024, FINANCE, column)])

    assert in_june("actual_general") != in_june("actual_other")
    assert in_june("adopted_total") != in_june("actual_total")


def apart_from_june_2026() -> set[tuple[str, str, str]]:
    return {
        (SEPTEMBER_2026, str(row.key), prior)
        for row in table_of(SEPTEMBER_2026).rows
        for prior, actual in zip(PRIOR, QUARTER_END, strict=True)
        if printed(SEPTEMBER_2026, str(row.key), (prior,)) != printed(LAST, str(row.key), (actual,))
    }


def test_the_21_tables_release_every_cell_but_the_100_withheld() -> None:
    parsed = {
        (run.edition, str(row.key), column.name)
        for run in RUNS
        for table in (table_of(run.edition),)
        for row in table.rows
        for column in table.columns
    }
    assert len(parsed) == 12_370
    assert len(release_rows()) == len(by_cell()) == 12_270
    assert (len(WITHHELD), len(apart_from_june_2026())) == (36, 64)
    assert parsed - set(by_cell()) == WITHHELD | apart_from_june_2026()
    assert set(by_cell()) <= parsed


@cache
def text_cells() -> dict[tuple[str, str, str], ReleaseRow]:
    checked = checked_of([parsed_document(run.edition) for run in TEXT_RUNS], repo())
    rows = select_canonical(vintage(), [row for edition in checked for row in rows_of(edition)], {})
    return {(row.edition_id, row.row_key, row.column): row for row in rows}


def released(edition: str, row: str, columns: tuple[str, ...]) -> list[Decimal | None]:
    return [text_cells()[(edition, row, column)].value for column in columns]


def printed(edition: str, row: str, columns: tuple[str, ...]) -> list[Decimal]:
    table = table_of(edition)
    cells = [table.cell(RowKey.parse(row), column) for column in columns]
    return [cell.printed for cell in cells if isinstance(cell, Amount)]


def test_the_30_older_tables_release_every_cell_but_the_24_withheld() -> None:
    older = {run.edition for run in OLDER_RUNS}
    parsed = {
        (run.edition, str(row.key), column.name)
        for run in OLDER_RUNS
        for table in (table_of(run.edition),)
        for row in table.rows
        for column in table.columns
    }
    cells = {cell for cell in text_cells() if cell[0] in older}
    assert len(parsed) == 18_460
    assert len(OLDER_WITHHELD) == 24
    assert parsed - cells == OLDER_WITHHELD
    assert cells <= parsed


def test_education_s_prior_year_in_fy2020_publishes_from_june_2019_under_community_schools() -> (
    None
):
    assert released(JUNE_2019, SCHOOLS, QUARTER_END) == [32, 0, 32]
    assert [printed(edition, EDUCATION, PRIOR) for edition in FY2020] == [[32, 0, 32]] * 4
    for edition in FY2020:
        assert [(edition, EDUCATION, column) in text_cells() for column in PRIOR] == [False] * 3
        assert len(released(edition, EDUCATION, (*QUARTER_END, "adopted_total"))) == 4
    assert released(FY2020[-1], EDUCATION, QUARTER_END) == [40, 0, 40]


def test_children_and_families_prior_year_in_fy2021_publishes_from_june_2020_under_education() -> (
    None
):
    assert released(FY2020[-1], EDUCATION, QUARTER_END) == [40, 0, 40]
    assert [printed(edition, FAMILIES, PRIOR) for edition in FY2021] == [[40, 0, 40]] * 4
    for edition in FY2021:
        assert [(edition, FAMILIES, column) in text_cells() for column in PRIOR] == [False] * 3
        assert len(released(edition, FAMILIES, (*QUARTER_END, "adopted_total"))) == 4
    assert released(FY2021[-1], FAMILIES, QUARTER_END) == [3, 0, 3]
    assert released(SEPTEMBER_2021, FAMILIES, PRIOR) == [3, 0, 3]


def test_no_release_row_gives_children_and_families_the_40_of_office_of_education() -> None:
    families = [row for row in text_cells().values() if row.row_key == FAMILIES]
    assert len(families) == 16 * 10 - 12
    assert Decimal(40) not in {row.value for row in families}
    assert released(FY2020[-1], EDUCATION, ("actual_total",)) == [40]


@cache
def scan_cells(editions: tuple[str, ...]) -> dict[tuple[str, str, str], ReleaseRow]:
    checked = checked_of([parsed_document(edition) for edition in editions], repo())
    rows = [row for edition in checked for row in rows_of(edition)]
    return {(row.edition_id, row.row_key, row.column): row for row in rows}


def test_commerce_s_prior_year_in_fy2009_is_withheld_and_the_group_s_june_2008_count_released() -> (
    None
):
    fy2009 = tuple(f"qcmr:{end}:none" for end in ("2008-09-30", "2008-12-31", "2009-03-31"))
    june_2008, june_2009, september_2009 = (
        "qcmr:2008-06-30:none",
        "qcmr:2009-06-30:none",
        "qcmr:2009-09-30:none",
    )
    cells = scan_cells((june_2008, *fy2009, june_2009, september_2009))
    group, commerce = "group=city_representative_with_commerce", "group=commerce_with_aviation"
    assert [cells[(june_2008, group, column)].value for column in QUARTER_END] == [13, 782, 795]
    for edition in (*fy2009, june_2009):
        assert [(edition, commerce, column) in cells for column in PRIOR] == [False] * 3
        assert [(edition, commerce, column) in cells for column in QUARTER_END] == [True] * 3
    june = [cells[(june_2009, commerce, column)].value for column in QUARTER_END]
    assert [cells[(september_2009, commerce, column)].value for column in PRIOR] == june


def test_parks_and_recreation_s_prior_year_in_fy2011_is_withheld_and_recreation_s_released() -> (
    None
):
    fy2011 = tuple(f"qcmr:{end}:none" for end in ("2010-09-30", "2010-12-31", "2011-03-31"))
    june_2010, june_2011, september_2011 = (
        "qcmr:2010-06-30:none",
        "qcmr:2011-06-30:none",
        "qcmr:2011-09-30:none",
    )
    cells = scan_cells((june_2010, *fy2011, june_2011, september_2011))
    recreation, parks = "dept=phl_dept_recreation", "dept=phl_dept_parks_and_recreation"
    june_2010_cells = [cells[(june_2010, recreation, column)].value for column in QUARTER_END]
    assert june_2010_cells == [435, 21, 456]
    for edition in (*fy2011, june_2011):
        assert [(edition, parks, column) in cells for column in PRIOR] == [False] * 3
        assert [(edition, parks, column) in cells for column in QUARTER_END] == [True] * 3
    june = [cells[(june_2011, parks, column)].value for column in QUARTER_END]
    assert [cells[(september_2011, parks, column)].value for column in PRIOR] == june


def test_every_released_cell_is_proven_by_arithmetic_and_bound_by_its_caption() -> None:
    assert {row.proof for row in release_rows()} == {Proof.ARITHMETIC}
    assert {row.bound_by for row in release_rows()} == {BoundBy.CAPTION}
    assert all(row.check_ids and not row.ack_ids for row in release_rows())


def test_a_label_drops_the_margin_digits_and_keeps_its_mark() -> None:
    numbered = {
        (run.edition, str(row.key)): row.label
        for run in RUNS
        for row in table_of(run.edition).rows
        if row.label.line_no is not None
    }
    assert len(numbered) == 14
    for (edition, key), label in numbered.items():
        released = [
            row for row in release_rows() if (row.edition_id, row.row_key) == (edition, key)
        ]
        assert {row.label_printed for row in released} == {label.text}, (edition, key)
        assert len(released) == 10
        assert not re.search(r"\d", label.text), (edition, label)
    human = by_cell()[(LAST, "dept=phl_dept_human_services", "actual_total")]
    assert (human.label_printed, human.marks) == ("Human Services (1)", "(1)")


def test_every_over_under_row_is_derived_and_canonical() -> None:
    variances = [row for row in release_rows() if row.column == "over_under"]
    assert len(variances) == 1_237
    assert {(row.kind, row.version, row.is_canonical) for row in variances} == {
        ("derived", Version.NONE, True)
    }
    totals = {row.edition_id: row for row in variances if row.row_key == ROOT}
    assert {edition: totals[edition].value for edition in FY2026} == {
        FY2026[0]: Decimal(5757),
        FY2026[1]: Decimal(5266),
        FY2026[2]: Decimal(5335),
        FY2026[3]: Decimal(5147),
    }
    assert {(totals[edition].window, totals[edition].value_year) for edition in FY2026} == {
        (Window.QUARTER, 2026)
    }
    assert len({(row.row_key, row.period_end) for row in variances}) == 1_237


def dated(row: ReleaseRow) -> tuple[object, ...]:
    return (row.window, row.value_year, row.period_start, row.period_end)


def test_every_over_under_row_is_dated_as_its_actual_total_row() -> None:
    variances = [row for row in release_rows() if row.column == "over_under"]
    assert len(variances) == 1_237
    actual = {row: by_cell()[(row.edition_id, row.row_key, "actual_total")] for row in variances}
    undated = [row for row in variances if dated(row) != dated(actual[row])]
    assert not undated, f"{len(undated)} of {len(variances)} rows"


def test_a_month_end_row_ends_on_the_day_its_page_prints() -> None:
    printed: dict[tuple[str, int], date] = {}
    for run in RUNS:
        for number in range(run.grid[0], run.grid[1] + 1):
            lines = page_lines(fixture_page(stem(run.edition, number))).lines
            (day,) = [found[1] for line in lines if (found := PERIOD_ENDING.fullmatch(line.text))]
            printed[(run.edition, number)] = datetime.strptime(day, "%B %d, %Y").date()
    assert len(printed) == 42
    month_end = [row for row in release_rows() if row.column in MONTH_END]
    assert len(month_end) == 4_948
    late = [row for row in month_end if row.period_end != printed[(row.edition_id, row.page)]]
    editions = {row.edition_id for row in late}
    assert not late, f"{len(late)} rows in {len(editions)} editions"


@pytest.mark.parametrize(
    ("group", "window", "month"),
    [
        pytest.param("adopted", Window.FISCAL_YEAR, None, id="the_edition_s_fiscal_year"),
        pytest.param("prior", Window.FISCAL_YEAR, None, id="the_fiscal_year_before"),
        pytest.param("actual", Window.MONTH, 1, id="july_in_a_september_edition"),
    ],
)
def test_a_column_dated_through_a_derived_operand_publishes_the_stated_column_s_period(
    group: str, window: Window, month: int | None
) -> None:
    (edition,) = [each for each in checked() if each.version.edition.id() == FY2026[0]]
    (document,) = edition.parsed
    table = table_in(document)
    scope = scope_of(edition, table)
    total, general, other = (f"{group}_{fund}" for fund in ("total", "general", "other"))
    derived = {
        other: Derived(How.DIFFERENCE, of=(total, general)),
        "over_under": Derived(How.DIFFERENCE, of=(other, "actual_total"), dated_by=other),
    }

    def planted(spec: MeasureSpec) -> MeasureSpec:
        match spec.meaning:
            case Stated() as stated if spec.column in (total, general):
                return replace(spec, meaning=replace(stated, window=window, month=month))
            case meaning:
                return replace(spec, meaning=derived.get(spec.column, meaning))

    chained = MeasureSet(tuple(map(planted, measures_of(table, scope).columns)))
    proof = proof_of(edition.report, edition.gate, [table])
    rows = to_release_rows(
        DATASET, scope, table, cut_in(document), document.doc, chained, proof, frozenset()
    )
    ending = {row.row_key: row for row in rows if row.column == total}
    variances = [row for row in rows if row.column == "over_under"]
    assert len(variances) == len(table.rows) == 63
    for row in variances:
        assert row.window is window
        assert dated(row) == dated(ending[row.row_key]), row.row_key


def test_every_release_row_publishes_the_fiscal_year_of_its_period_end() -> None:
    def fiscal_year(end: date) -> int:
        return end.year + 1 if end.month >= 7 else end.year

    assert all(row.value_year == fiscal_year(row.period_end) for row in release_rows())
    moved = [row for row in release_rows() if row.value_year != row.period_end.year]
    assert len(moved) == 2_604
    assert {row.column for row in moved} == set(MONTH_END)
    september = by_cell()[(FY2025[0], FINANCE, "actual_total")]
    assert (september.window, september.period_end, september.value_year) == (
        Window.QUARTER,
        date(2024, 9, 30),
        2025,
    )


def test_select_canonical_marks_the_newest_edition_in_any_order() -> None:
    rows = [by_cell()[(edition, FINANCE, "prior_total")] for edition in FY2025]
    unmarked = [replace(row, is_canonical=False) for row in reversed(rows)]
    assert [row.is_canonical for row in select_canonical(vintage(), unmarked, {})] == [
        True,
        False,
        False,
        False,
    ]


def test_select_canonical_refuses_two_editions_of_one_period_end() -> None:
    row = by_cell()[(FY2025[0], FINANCE, "prior_total")]
    with pytest.raises(ValueError, match=FY2025[0]):
        select_canonical(vintage(), [row, replace(row, column="prior_copy")], {})


OPENING = "grid=lifecycle|line=opening_balance"
CLOSING = "grid=lifecycle|line=closing_balance"
YEAR_REPEATS_JULY = {(LIFECYCLE, OPENING, "total"): "m01"}


def opening(edition: str, column: str) -> ReleaseRow:
    row = by_cell()[(FY2025[0], FINANCE, "prior_total")]
    return replace(
        row, edition_id=edition, table=LIFECYCLE, row_key=OPENING, column=column, is_canonical=False
    )


def marks(
    rows: list[ReleaseRow], repeats: dict[tuple[str, str, str], str]
) -> list[tuple[str, str, bool]]:
    return [
        (row.edition_id, row.column, row.is_canonical)
        for row in select_canonical(vintage(), rows, repeats)
    ]


def test_select_canonical_marks_the_monthly_cell_that_an_annual_cell_repeats() -> None:
    older, newer = FY2025[0], FY2025[1]
    pair = [opening(older, "total"), opening(older, "m01")]
    assert marks(pair, YEAR_REPEATS_JULY) == [(older, "total", False), (older, "m01", True)]
    assert marks([*pair, opening(newer, "m01")], YEAR_REPEATS_JULY) == [
        (older, "total", False),
        (older, "m01", False),
        (newer, "m01", True),
    ]


@pytest.mark.parametrize(
    "repeats",
    [{}, {(LIFECYCLE, OPENING, "total"): "m12"}, {(LIFECYCLE, CLOSING, "total"): "m01"}],
)
def test_select_canonical_refuses_two_cells_of_one_edition_that_repeat_neither(
    repeats: dict[tuple[str, str, str], str],
) -> None:
    with pytest.raises(ValueError, match=FY2025[0]):
        select_canonical(
            vintage(), [opening(FY2025[0], "total"), opening(FY2025[0], "m01")], repeats
        )


def test_select_canonical_refuses_two_editions_of_one_period_end_with_a_repeat() -> None:
    adopted = FY2025[0].replace(":none", ":adopted")
    rows = [
        opening(edition, column) for edition in (FY2025[0], adopted) for column in ("total", "m01")
    ]
    with pytest.raises(ValueError, match=adopted):
        select_canonical(vintage(), rows, YEAR_REPEATS_JULY)


def test_a_flow_keeps_its_first_day_in_its_subject_and_a_derived_row_has_none() -> None:
    row = by_cell()[(JUNE_2024, FINANCE, "actual_total")]
    flow = subject_key(replace(row, basis=Basis.FLOW))
    assert flow is not None
    assert (flow.start, flow.end) == (date(2024, 4, 1), date(2024, 6, 30))
    assert subject_key(by_cell()[(JUNE_2024, FINANCE, "over_under")]) is None


@pytest.mark.parametrize(
    "field", ["entity_id", "derived_from", "printed", "mark_meaning", "review_id"]
)
def test_a_release_row_refuses_an_empty_optional_text(field: str) -> None:
    row = by_cell()[(JUNE_2024, FINANCE, "over_under")]
    with pytest.raises(ValueError, match=field):
        replace(row, **{field: ""})


def test_a_release_row_refuses_a_kind_outside_the_list_and_derived() -> None:
    row = by_cell()[(JUNE_2024, FINANCE, "over_under")]
    with pytest.raises(ValueError, match="estimate"):
        replace(row, kind="estimate")


def test_the_caller_s_decimal_context_changes_no_value() -> None:
    (edition,) = [each for each in checked() if each.version.edition.id() == LAST]
    with localcontext(Context(prec=2)):
        rows = rows_of(edition)
    values = [by_cell()[(row.edition_id, row.row_key, row.column)].value for row in rows]
    assert [row.value for row in rows] == values
    assert by_cell()[(LAST, ROOT, "actual_total")].value == Decimal(29_261)


def test_a_changed_default_decimal_context_changes_no_value() -> None:
    (edition,) = [each for each in checked() if each.version.edition.id() == LAST]
    (document,) = edition.parsed
    table = table_in(document)
    scope = scope_of(edition, table)
    measures = measures_of(table, scope)
    thousands = replace(
        measures, columns=tuple(replace(spec, scale=Decimal("1E3")) for spec in measures.columns)
    )
    proof = proof_of(edition.report, edition.gate, [table])
    saved = DefaultContext.clamp, DefaultContext.traps[Clamped]
    DefaultContext.clamp, DefaultContext.traps[Clamped] = 1, True
    try:
        rows = to_release_rows(
            DATASET, scope, table, cut_in(document), document.doc, thousands, proof, frozenset()
        )
    finally:
        DefaultContext.clamp, DefaultContext.traps[Clamped] = saved
    values = [by_cell()[(row.edition_id, row.row_key, row.column)].value for row in rows]
    assert [row.value for row in rows] == [value * 1000 for value in values if value is not None]
    total = [row for row in rows if (row.row_key, row.column) == (ROOT, "actual_total")]
    assert [row.value for row in total] == [Decimal(29_261_000)]


def test_a_row_is_bound_by_what_bound_its_own_page_in_the_cut() -> None:
    (edition,) = [each for each in checked() if each.version.edition.id() == LAST]
    (document,) = edition.parsed
    table = table_in(document)
    scope = scope_of(edition, table)
    cut = cut_in(document)
    first, second = cut.pages
    (era,) = [each for each in ERAS if each.name == second.binding.era]
    lanes = [lane for _, lane in second.binding.columns if lane is not None]
    by_position = bind_by_position(era, lanes)
    assert isinstance(by_position, Binding)
    illegible = replace(cut, pages=(first, replace(second, binding=by_position)))
    proof = proof_of(edition.report, edition.gate, [table])
    measures = measures_of(table, scope)
    rows = to_release_rows(
        DATASET, scope, table, illegible, document.doc, measures, proof, frozenset()
    )
    bound = {(row.page, row.bound_by) for row in rows}
    assert bound == {(first.number, BoundBy.CAPTION), (second.number, BoundBy.POSITION)}


def test_an_unpublished_column_gives_no_row_and_a_cell_with_no_row_shape_is_refused() -> None:
    (edition,) = [each for each in checked() if each.version.edition.id() == LAST]
    (document,) = edition.parsed
    table = table_in(document)
    scope = scope_of(edition, table)
    measures = measures_of(table, scope)
    proof = proof_of(edition.report, edition.gate, [table])
    hidden = MeasureSet(
        tuple(
            replace(spec, meaning=NotPublished("planted")) if spec.column == "over_under" else spec
            for spec in measures.columns
        )
    )
    rows = to_release_rows(
        DATASET, scope, table, cut_in(document), document.doc, hidden, proof, frozenset()
    )
    assert len(rows) == 9 * len(table.rows)
    assert "over_under" not in {row.column for row in rows}
    for name, unshaped in (
        ("Unreadable", lambda cell: Unreadable(cell.text, cell.words, UnreadableReason.SIGN)),
        ("Text", lambda cell: Text(cell.text, cell.words)),
    ):
        with pytest.raises(ValueError, match=name):
            to_release_rows(
                DATASET,
                scope,
                changed(table, "over_under", unshaped),
                cut_in(document),
                document.doc,
                measures,
                proof,
                frozenset(),
            )


def test_a_dash_and_a_not_applicable_cell_give_a_row_with_no_value() -> None:
    (edition,) = [each for each in checked() if each.version.edition.id() == LAST]
    (document,) = edition.parsed
    table = table_in(document)
    scope = scope_of(edition, table)
    measures = measures_of(table, scope)
    given = {row.row_key: row for row in rows_of(edition) if row.column == "actual_total"}
    unproven = {"value": None, "proof": Proof.UNCHECKED, "check_ids": ""}
    read_from_the_page = {"printed": None, "reading": Reading.REVIEWED, "review_id": "r1"}
    cases: tuple[tuple[Callable[[Amount], Cell], dict[str, Any]], ...] = (
        (
            lambda cell: Dash("-", cell.words, DashMeaning.NO_VALUE),
            {**unproven, "printed": "-", "mark_meaning": "no_value"},
        ),
        (
            lambda cell: NotApplicable("#DIV/0!", cell.words),
            {**unproven, "printed": "#DIV/0!", "mark_meaning": "not_applicable"},
        ),
        (
            lambda cell: Dash("-", cell.words, DashMeaning.ZERO, "rule"),
            {"value": Decimal(0), "printed": "-", "mark_meaning": "zero", "review_id": "rule"},
        ),
        (
            lambda cell: Dash("", cell.words, DashMeaning.ZERO, review_id="r1"),
            {"value": Decimal(0), "mark_meaning": "zero", **read_from_the_page},
        ),
        (
            lambda cell: Dash("", cell.words, DashMeaning.NO_VALUE, review_id="r1"),
            {**unproven, "mark_meaning": "no_value", **read_from_the_page},
        ),
    )
    for cell_of, shown in cases:
        marked = changed(table, "actual_total", cell_of)
        proof = proof_of(edition.report, edition.gate, [marked], [document.doc])
        cut = cut_in(document)
        rows = to_release_rows(
            DATASET, scope, marked, cut, document.doc, measures, proof, frozenset()
        )
        found = {row.row_key: row for row in rows if row.column == "actual_total"}
        assert found == {
            key: replace(row, is_canonical=False, **shown) for key, row in given.items()
        }, shown


def test_the_row_of_a_dash_prints_the_word_that_ocr_read_for_it() -> None:
    (edition,) = [each for each in checked() if each.version.edition.id() == LAST]
    (document,) = edition.parsed
    table = table_in(document)
    scope = scope_of(edition, table)
    marked = changed(table, "actual_total", lambda cell: Dash(":", cell.words, DashMeaning.ZERO))
    proof = proof_of(edition.report, edition.gate, [marked], [document.doc])
    rows = to_release_rows(
        DATASET,
        scope,
        marked,
        cut_in(document),
        document.doc,
        measures_of(table, scope),
        proof,
        frozenset(),
    )
    found = {(row.printed, row.value) for row in rows if row.column == "actual_total"}
    assert found == {(":", Decimal(0))}


def test_the_row_of_a_cell_in_a_cut_word_has_the_box_of_its_part() -> None:
    (edition,) = [each for each in checked() if each.version.edition.id() == LAST]
    (document,) = edition.parsed
    table = table_in(document)
    joined = {
        word.ref: replace(word, text=f"TAX{word.text}")
        for page in document.doc.pages
        for word in page.words
        if fullmatch(r"\d+,\d{3}", word.text)
    }
    pages = tuple(
        replace(page, words=tuple(joined.get(word.ref, word) for word in page.words))
        for page in document.doc.pages
    )

    def part(cell: Amount) -> Amount:
        (ref,) = cell.words
        return replace(cell, words=(replace(ref, child=1),)) if ref in joined else cell

    parts = changed(table, "actual_total", part)
    scope = scope_of(edition, table)
    rows = to_release_rows(
        DATASET,
        scope,
        parts,
        cut_in(document),
        replace(document.doc, pages=pages),
        measures_of(table, scope),
        proof_of(edition.report, edition.gate, [parts]),
        frozenset(),
    )
    index = [column.name for column in table.columns].index("actual_total")
    cells = [cell for row in parts.rows if isinstance(cell := row.cells[index], Amount)]
    of_parts = [
        split_numeric_runs(joined[whole])[1].box
        for cell in cells
        if (whole := replace(cell.words[0], child=None)) in joined
    ]
    boxes = [row.box for row in rows if row.column == "actual_total" and "," in (row.printed or "")]
    assert boxes == [
        f"{box.x0:.2f},{box.top:.2f},{box.x1:.2f},{box.bottom:.2f}" for box in of_parts
    ]
    assert len(boxes) > 1


def test_a_heading_row_gives_no_release_row() -> None:
    (edition,) = [each for each in checked() if each.version.edition.id() == LAST]
    (document,) = edition.parsed
    table = table_in(document)
    scope = scope_of(edition, table)
    measures = measures_of(table, scope)
    proof = proof_of(edition.report, edition.gate, [table])
    first = table.rows[0]
    blank = tuple(Blank() for _ in first.cells)
    heading = replace(first, key=RowKey.of(dept="heading"), kind=RowKind.HEADING, cells=blank)
    headed = replace(table, rows=(heading, *table.rows))

    def rows(of: Table) -> tuple[ReleaseRow, ...]:
        cut = cut_in(document)
        return to_release_rows(DATASET, scope, of, cut, document.doc, measures, proof, frozenset())

    assert rows(headed) == rows(table)


def changed(table: Table, column: str, cell_of: Callable[[Amount], Cell]) -> Table:
    index = [each.name for each in table.columns].index(column)

    def of(at: int, cell: Cell) -> Cell:
        assert isinstance(cell, Amount)
        return cell_of(cell) if at == index else cell

    rows = tuple(
        replace(row, cells=tuple(of(at, cell) for at, cell in enumerate(row.cells)))
        for row in table.rows
    )
    return replace(table, rows=rows)


def finance_row(edition: CheckedEdition, column: str) -> ReleaseRow:
    (row,) = [row for row in rows_of(edition) if (row.row_key, row.column) == (FINANCE, column)]
    return row


def test_a_noted_blank_cell_gives_a_row_with_no_value_or_text_in_the_box_of_its_lane_and_line() -> (
    None
):
    amount, blank = finance_133()
    (ref,) = amount.words
    note = EditionNote(
        "blank",
        NoteKind.BLANK_CELL,
        ref.doc_sha256,
        "qcmr_positions",
        ref.page,
        "Finance",
        "actual_total",
        "test",
    )
    edition = checked_with(blank, with_records((note,)))
    assert edition.gate.passed
    row = finance_row(edition, "actual_total")
    assert (row.value, row.printed, row.reading, row.review_id) == (
        None,
        None,
        Reading.DIRECT,
        None,
    )
    assert (row.proof, row.check_ids, row.ack_ids) == (Proof.UNCHECKED, "", "")
    assert (row.page, row.word_source) == (ref.page, SourceKind.TEXT_LAYER)
    x0, top, x1, bottom = (float(each) for each in row.box.split(","))
    run = BY_EDITION[LAST]
    word = document(run, run.grid).page(ref.page).words[ref.index].box
    assert x0 < word.x1 <= x1
    assert top <= round(word.top, 2) and round(word.bottom, 2) <= bottom
    (cut,) = cuts_in(edition.parsed[0])
    (page,) = [each for each in cut.pages if each.number == ref.page]
    lanes = {spec.name: lane for spec, lane in page.binding.columns}
    lane = lanes["actual_total"]
    assert lane is not None
    assert (x0, x1) == (round(lane.x0, 2), round(lane.x1, 2))


def test_a_null_reading_gives_a_row_with_no_value_the_words_read_and_its_review_id() -> None:
    amount, _ = finance_133()
    (ref,) = amount.words
    run = BY_EDITION[LAST]
    doc = document(run, run.grid)
    box = doc.page(ref.page).words[ref.index].box
    null = ReviewedReading(
        "null",
        ref.doc_sha256,
        "qcmr_positions",
        ref.page,
        box,
        SourceKind.TEXT_LAYER,
        "133",
        None,
        "test",
    )
    edition = checked_with(doc, with_records(readings=(null,)))
    assert edition.gate.passed
    row = finance_row(edition, "actual_total")
    assert (row.value, row.printed, row.reading, row.review_id) == (
        None,
        "133",
        Reading.REVIEWED,
        "null",
    )
    assert (row.proof, row.check_ids, row.ack_ids) == (Proof.UNCHECKED, "", "")
    assert row.box == f"{box.x0:.2f},{box.top:.2f},{box.x1:.2f},{box.bottom:.2f}"


def test_a_withheld_cell_that_an_edition_lacks_stops_that_edition_s_gate_alone() -> None:
    december = parsed_document(FY2024[1])
    table = table_in(december)
    columns = tuple(
        replace(column, printed=False) if column.name == "actual_total" else column
        for column in table.columns
    )
    planted_records = (
        Withheld(
            (RowKey.of(dept="phl_dept_finance"), RowKey.of(dept="phl_dept_aviation")),
            ("adopted_total",),
            (JUNE_2023, FY2024[0]),
            "planted",
        ),
        Withheld(
            (RowKey.of(dept="phl_dept_commerce"),),
            ("actual_total",),
            (FY2024[0], FY2024[1]),
            "planted",
        ),
    )
    spec = repo().catalog.dataset(DATASET)
    catalog = replace(
        repo().catalog, datasets=(replace(spec, withheld=(*spec.withheld, *planted_records)),)
    )
    documents = [
        parsed_document(JUNE_2023),
        parsed_document(FY2024[0]),
        with_table(december, replace(table, columns=columns)),
    ]
    assert all(each.gate.passed for each in checked_of(documents, repo()))
    gates = {
        each.version.edition.id(): each.gate
        for each in checked_of(documents, replace(repo(), catalog=catalog))
    }
    assert gates[FY2024[0]].passed
    for edition, row, column in (
        (JUNE_2023, "dept=phl_dept_aviation", "adopted_total"),
        (FY2024[1], "dept=phl_dept_commerce", "actual_total"),
    ):
        sha8 = versions()[edition].sha256[:8]
        found = [(f.code, f.subject, f.message.split(":")[0]) for f in gates[edition].findings]
        assert found == [("unused_record", f"{sha8}:{DATASET}:{row}", column)], edition
        assert not gates[edition].passed


def manifest_of(vocabulary: Vocabulary) -> Manifest:
    return Manifest(
        format="phillyledger-release",
        format_version=1,
        release_id=ReleaseId("2026.11.30"),
        created_at=datetime(2026, 11, 30, tzinfo=UTC),
        previous=None,
        datasets=(),
        vocabulary=vocabulary,
        withheld=WithheldEntries((), ()),
        verify="shasum -a 256 -c SHA256SUMS",
    )


@cache
def csv_bytes() -> bytes:
    return encode_csv(release_rows())


@cache
def parquet_bytes() -> bytes:
    return encode_parquet(release_rows())


def read_csv(data: bytes) -> list[dict[str, str]]:
    return list(DictReader(StringIO(data.decode(), newline="")))


def in_key_order(rows: tuple[ReleaseRow, ...]) -> tuple[ReleaseRow, ...]:
    return tuple(sorted(rows, key=lambda row: tuple(getattr(row, name) for name in KEY)))


def typed(kind: str, nullable: bool, text: str) -> object:
    if nullable and text == "":
        return None
    match kind:
        case "string":
            return text
        case "decimal128(38, 6)":
            return Decimal(text)
        case "date32[day]":
            return date.fromisoformat(text)
        case "int32":
            return int(text)
        case "bool":
            return {"true": True, "false": False}[text]
    raise AssertionError(kind)


def test_the_manifest_defines_every_member_of_the_vocabulary() -> None:
    text = render_manifest(manifest_of(release_vocabulary()))
    assert loads(text)["vocabulary"] == VOCABULARY
    assert sum(len(terms) for terms in VOCABULARY.values()) == 38
    assert parse_manifest(text).vocabulary == release_vocabulary()


@pytest.mark.parametrize(
    ("described", "problem"),
    [
        pytest.param(b"estimate,none,quarter,,,difference", ("kind", "estimate"), id="kind"),
        pytest.param(b"derived,final,quarter,,,difference", ("version", "final"), id="version"),
        pytest.param(b"derived,none,semester,,,difference", ("window", "semester"), id="window"),
        pytest.param(
            b"derived,none,quarter,headcount,,difference",
            ("quantity", "headcount"),
            id="quantity",
        ),
        pytest.param(b"derived,none,quarter,,,sum", ("how", "sum"), id="how"),
        pytest.param(
            b"derived,none,quarter,,district=north|fund=all,difference",
            ("dim", "district"),
            id="the_first_dimension",
        ),
        pytest.param(
            b"derived,none,quarter,,fund=all|district=north,difference",
            ("dim", "district"),
            id="a_dimension_after_the_first",
        ),
    ],
)
def test_a_release_file_with_a_value_outside_the_vocabulary_fails_validation(
    described: bytes, problem: tuple[str, str]
) -> None:
    manifest = manifest_of(release_vocabulary())
    variance = encode_csv([by_cell()[(JUNE_2024, FINANCE, "over_under")]])
    defined = b",derived,none,quarter,,,difference,"
    assert variance.count(defined) == 1
    assert vocabulary_problems(manifest, read_csv(variance)) == ()
    outside = variance.replace(defined, b"," + described + b",")
    assert vocabulary_problems(manifest, read_csv(outside)) == (VocabularyProblem(*problem),)
    assert vocabulary_problems(manifest, read_csv(csv_bytes())) == ()


def test_the_csv_and_the_parquet_file_read_back_as_the_approved_rows() -> None:
    approved = in_key_order(release_rows())
    assert len(approved) == 12_270
    lines = DictReader(StringIO(csv_bytes().decode(), newline=""))
    assert lines.fieldnames == [name for name, _, _ in ROW_SCHEMA]
    read = list(lines)
    assert len(read) == len(approved)
    for line, row in zip(read, approved, strict=True):
        for name, kind, nullable in ROW_SCHEMA:
            assert typed(kind, nullable, line[name]) == getattr(row, name), (name, line)
    table = pq.read_table(BufferReader(parquet_bytes()))
    assert [(f.name, str(f.type), f.nullable) for f in table.schema] == list(ROW_SCHEMA)
    records = table.to_pylist()
    assert len(records) == len(approved)
    for record, row in zip(records, approved, strict=True):
        for name, _, _ in ROW_SCHEMA:
            assert record[name] == getattr(row, name), (name, record)


def test_the_decoders_read_back_the_approved_rows() -> None:
    approved = in_key_order(release_rows())
    assert decode_csv(csv_bytes()) == approved
    assert decode_parquet(parquet_bytes()) == approved


def test_the_checks_file_reads_back_as_the_report_rows_and_holds_no_value() -> None:
    reports = [report_rows(edition.report, edition.gate) for edition in checked()]
    assert {report[0] for report in reports} == {CHECKS_HEADER}
    results = [result for report in reports for result in report[1:]]
    assert len(results) == 5_767
    table = pq.read_table(BufferReader(encode_checks((CHECKS_HEADER, *results))))
    assert table.column_names == list(CHECKS_HEADER)
    assert [tuple(record.values()) for record in table.to_pylist()] == results

import re
from dataclasses import replace
from datetime import date
from decimal import Clamped, Context, Decimal, DefaultContext, localcontext
from functools import cache

import pytest
from packages.datadesk.tests.fixtures.p1 import RUNS
from tests.test_positions_checks import blanked, parsed_document, repo, table_in, with_table
from tests.test_qcmr_positions import table_of
from tests.test_registry_data import versions

from checkedtables.table import RowKey, Table
from datadesk.core.catalog import Withheld
from datadesk.core.checks.run import CheckedEdition, check_all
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
from datadesk.core.release.proof import Proof, proof_of
from datadesk.core.release.rows import BoundBy, ReleaseRow, to_release_rows
from datadesk.core.tables.catalog import entry
from datadesk.core.vintage import VintagePolicy, select_canonical, subject_key
from datadesk.core.vocab import Version, Window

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
JUNE_2023, JUNE_2024, LAST = "qcmr:2023-06-30:none", FY2024[-1], FY2026[-1]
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
FINANCE = str(RowKey.of(dept="phl_dept_finance"))
ROOT = str(RowKey.of(line="total_all_funds"))
Described = tuple[object, ...]


@cache
def checked() -> tuple[CheckedEdition, ...]:
    return check_all([parsed_document(run.edition) for run in RUNS], repo())


def scope_of(edition: CheckedEdition, table: Table) -> Scope:
    printed = frozenset(column.name for column in table.columns if column.printed)
    scope, _ = scope_for(edition.version, table.id, printed, ())
    return scope


def measures_of(table: Table, scope: Scope) -> MeasureSet:
    table_entry = entry(table.id.name)
    (era,) = [each for each in table_entry.eras if each.name == table.era]
    return table_entry.measures(era, scope)


def rows_of(edition: CheckedEdition) -> tuple[ReleaseRow, ...]:
    tables = tuple(table for document in edition.parsed for table in document.tables)
    proof = proof_of(edition.report, edition.gate, tables)
    withheld = repo().catalog.dataset(edition.dataset).withheld_in(edition.version.edition)
    return tuple(
        row
        for document in edition.parsed
        for table in document.tables
        for row in to_release_rows(
            edition.dataset,
            scope_of(edition, table),
            table,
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
    return select_canonical(vintage(), [row for edition in checked() for row in rows_of(edition)])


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
            first = measure_for(measures, row, derived.of[0]).meaning
            assert isinstance(first, Stated), spec
            return (
                "derived",
                Version.NONE,
                first.window,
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
    assert len(measured) == 20
    assert len(release_rows()) == 11_704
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


def test_the_20_tables_release_every_cell_but_the_36_withheld() -> None:
    parsed = {
        (run.edition, str(row.key), column.name)
        for run in RUNS
        for table in (table_of(run.edition),)
        for row in table.rows
        for column in table.columns
    }
    assert len(parsed) == 11_740
    assert len(release_rows()) == len(by_cell()) == 11_704
    assert parsed - set(by_cell()) == WITHHELD
    assert set(by_cell()) <= parsed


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
    assert len(variances) == 1_174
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
        (Window.FISCAL_YEAR, 2026)
    }


def test_every_release_row_publishes_the_fiscal_year_of_its_period_end() -> None:
    def fiscal_year(end: date) -> int:
        return end.year + 1 if end.month >= 7 else end.year

    assert all(row.value_year == fiscal_year(row.period_end) for row in release_rows())
    moved = [row for row in release_rows() if row.value_year != row.period_end.year]
    assert len(moved) == 1_764
    assert {row.column for row in moved} == {"actual_general", "actual_other", "actual_total"}
    september = by_cell()[(FY2025[0], FINANCE, "actual_total")]
    assert (september.window, september.period_end, september.value_year) == (
        Window.QUARTER,
        date(2024, 9, 30),
        2025,
    )


def test_select_canonical_marks_the_newest_edition_in_any_order() -> None:
    rows = [by_cell()[(edition, FINANCE, "prior_total")] for edition in FY2025]
    unmarked = [replace(row, is_canonical=False) for row in reversed(rows)]
    assert [row.is_canonical for row in select_canonical(vintage(), unmarked)] == [
        True,
        False,
        False,
        False,
    ]


def test_select_canonical_refuses_two_editions_of_one_period_end() -> None:
    row = by_cell()[(FY2025[0], FINANCE, "prior_total")]
    with pytest.raises(ValueError, match=FY2025[0]):
        select_canonical(vintage(), [row, replace(row, column="prior_copy")])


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
        rows = to_release_rows(DATASET, scope, table, document.doc, thousands, proof, frozenset())
    finally:
        DefaultContext.clamp, DefaultContext.traps[Clamped] = saved
    values = [by_cell()[(row.edition_id, row.row_key, row.column)].value for row in rows]
    assert [row.value for row in rows] == [value * 1000 for value in values if value is not None]
    total = [row for row in rows if (row.row_key, row.column) == (ROOT, "actual_total")]
    assert [row.value for row in total] == [Decimal(29_261_000)]


def test_an_unpublished_column_gives_no_row_and_a_cell_that_is_no_amount_is_refused() -> None:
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
    rows = to_release_rows(DATASET, scope, table, document.doc, hidden, proof, frozenset())
    assert len(rows) == 9 * len(table.rows)
    assert "over_under" not in {row.column for row in rows}
    with pytest.raises(ValueError, match="Blank"):
        to_release_rows(
            DATASET, scope, blanked(table, "over_under"), document.doc, measures, proof, frozenset()
        )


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
    assert all(each.gate.passed for each in check_all(documents, repo()))
    gates = {
        each.version.edition.id(): each.gate
        for each in check_all(documents, replace(repo(), catalog=catalog))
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

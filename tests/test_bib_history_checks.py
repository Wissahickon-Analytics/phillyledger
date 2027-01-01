import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache, partial

from packages.datadesk.tests.core.editions import checked_of
from tests.test_bib_history_rows import (
    BLANKS,
    BOOKS,
    GRAND_TOTAL,
    document,
    edition,
    planted,
    repo,
    table,
)
from tests.test_positions_release import rows_of
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Blank, Unreadable
from checkedtables.checks.engine import FailureKey, Operand, Outcome, Result
from checkedtables.refs import WordRef
from checkedtables.table import Row, RowKey, RowKind, Severity, Table
from checkedtables.words import Page, Word
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed, ParsedDocument, RepoSnapshot
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.records import AcksFile, NoteKind, RepoRecords, label_printed, records_for
from datadesk.core.release.proof import Proof
from datadesk.core.tables.bib_history import TABLE

DATASET = "bib_obligation_history"
SUMS = "sections_add_up"
CHANGES = ("prior_increase", "estimate_increase", "budget_increase")
DA = "dept=phl_dept_district_attorney|line=total"
REFUNDS = "phl_dept_finance_refunds"
GENERAL_FUND = str(GRAND_TOTAL)
Printed = tuple[str, ...] | tuple[int, str]
Pinned = tuple[int, str, str, str, int, str, str, Printed]

# The failures of fact 9.
FAILURES: set[Pinned] = {
    (2009, SUMS, DA, "estimate_increase", 75, "222029", "1890834", (
        "1961353", "146015", "-216534", "-222029",
    )),
    (2009, "estimate_increase", DA, "estimate_increase", 75, "222029", "1890834", (
        "31987373", "30318568",
    )),
    (2009, SUMS, GENERAL_FUND, "prior_actual", 80, "-4", "3736657338", (72, "3736657342")),
    (2009, SUMS, GENERAL_FUND, "estimate_increase", 80, "-4", "199193657", (72, "199193661")),
    (2009, SUMS, GENERAL_FUND, "budget_increase", 80, "-4", "96083022", (72, "96083026")),
    (2009, "estimate_increase", GENERAL_FUND, "estimate_increase", 80, "222021", "199193657", (
        "3935628974", "3736657338",
    )),
    (2009, "budget_increase", GENERAL_FUND, "budget_increase", 80, "-4", "96083022", (
        "4031712000", "3935628974",
    )),
    (2010, "budget_increase", f"class=phl_class_contributions_indemnities_taxes|dept={REFUNDS}",
     "budget_increase", 80, "239000", "244500", ("250000", "244500")),
    (2010, "budget_increase", f"dept={REFUNDS}|line=total", "budget_increase", 80, "239000",
     "244500", ("250000", "244500")),
    (2010, SUMS, GENERAL_FUND, "estimate", 81, "-8", "3953251986", (75, "3953251994")),
    (2010, SUMS, GENERAL_FUND, "budget_increase", 81, "-3935121", "-263119113", (
        75, "-259183992",
    )),
    (2010, SUMS, GENERAL_FUND, "budget", 81, "-2", "3693829000", (75, "3693829002")),
    (2010, "estimate_increase", GENERAL_FUND, "estimate_increase", 81, "8", "33409598", (
        "3953251986", "3919842396",
    )),
    (2010, "budget_increase", GENERAL_FUND, "budget_increase", 81, "-3696127", "-263119113", (
        "3693829000", "3953251986",
    )),
}  # fmt: skip

# Decisions 23 and 32 as the owner answered the seams: in each book, the entity that a seam
# filed under a new name, and the columns that print the replaced entity's years or read them.
WITHHELD_COLUMNS = {
    (2010, "phl_dept_commerce"): ("prior_actual", "estimate_increase"),
    (2018, "phl_dept_planning_and_development"): (
        "estimate", "estimate_increase", "budget_increase",
    ),
    (2019, "phl_dept_office_of_education"): (
        "prior_actual", "estimate", "estimate_increase", "budget_increase",
    ),
    (2020, "phl_dept_office_of_education"): ("prior_actual", "estimate_increase"),
    (2021, "phl_dept_office_of_children_and_families"): (
        "prior_actual", "estimate", "estimate_increase", "budget_increase",
    ),
    (2022, "phl_dept_office_of_children_and_families"): ("prior_actual", "estimate_increase"),
    (2026, "phl_dept_office_of_education"): (
        "prior_actual", "prior_adopted", "estimate", "estimate_increase", "budget_increase",
    ),
    (2027, "phl_dept_office_of_education"): ("prior_actual", "prior_increase"),
    (2026, "phl_dept_streets_sanitation"): (
        "prior_actual", "prior_adopted", "estimate", "estimate_increase", "budget_increase",
    ),
    (2027, "phl_dept_streets_sanitation"): ("prior_actual", "prior_increase"),
}  # fmt: skip


def job(year: int) -> ParseJob:
    return ParseJob(versions()[edition(year)].sha256, TABLE, ())


def parse_with(year: int, snapshot: RepoSnapshot) -> ParsedDocument:
    return run_parse_job(job(year), document(year), parse_context(job(year), snapshot))


@cache
def parsed_document(year: int) -> ParsedDocument:
    return parse_with(year, repo())


def books_of(checked: Iterable[CheckedEdition]) -> dict[int, CheckedEdition]:
    return {
        each.version.edition.period.end.year: each for each in checked if each.dataset == DATASET
    }


@cache
def checked() -> dict[int, CheckedEdition]:
    found = books_of(checked_of([parsed_document(year) for year in BOOKS], repo()))
    assert list(found) == list(BOOKS)
    return found


def table_of(each: CheckedEdition) -> Table:
    ((only,),) = [document.tables for document in each.parsed]
    return only


def built(year: int) -> Table:
    return table_of(checked()[year])


def neighbours(columns: list[str], change: str) -> tuple[str, str]:
    at = columns.index(change)
    return columns[at + 1], columns[at - 1]


def expected_keys(of: Table) -> set[FailureKey]:
    columns = [column.name for column in of.columns]

    def key(check: str, row: Row, column: str) -> FailureKey:
        return FailureKey(of.doc_sha256, check, of.id, row.key, column)

    totals = [row for row in of.rows if row.kind in (RowKind.SUBTOTAL, RowKind.TOTAL)]
    valued = [row for row in of.rows if row.kind is not RowKind.HEADING]
    return {
        *(key(SUMS, row, column) for row in totals for column in columns),
        *(key(column, row, column) for row in valued for column in columns if column in CHANGES),
    }


def reads_no_value(
    year: int,
    of: Table,
    blanks: set[tuple[int, int, str, str]],
    nulls: set[tuple[int, int, str, str]],
) -> set[FailureKey]:
    columns = [column.name for column in of.columns]
    found: set[FailureKey] = set()
    for row in of.rows:
        for column, cell in zip(columns, row.cells, strict=True):
            if row.kind is RowKind.HEADING:
                continue
            match cell:
                case Blank():
                    assert (year, row.page, label_printed(row.label), column) in blanks
                case Unreadable(accepted_by=str()):
                    assert (year, row.page, label_printed(row.label), column) in nulls
                case _:
                    continue
            assert row.parent is not None
            found.add(FailureKey(of.doc_sha256, SUMS, of.id, row.parent, column))
            for change in CHANGES:
                if change in columns and column in (change, *neighbours(columns, change)):
                    found.add(FailureKey(of.doc_sha256, change, of.id, row.key, change))
    return found


def printed(operand: Operand) -> str:
    assert operand.value is not None, operand
    return format(operand.value, "f")


def pinned(year: int, result: Result) -> Pinned:
    parts: Printed = tuple(printed(part) for part in result.parts)
    if result.key.check_id == SUMS and result.key.row == GRAND_TOTAL:
        parts = (len(result.parts), format(sum(Decimal(p) for p in parts), "f"))
    key = result.key
    assert key.row is not None and key.column is not None and result.residual is not None
    total = printed(result.total)
    residual = format(result.residual, "f")
    return (year, key.check_id, str(key.row), key.column, result.total.page, residual, total, parts)


def test_every_text_book_has_an_instance_for_each_total_column_and_change() -> None:
    for year in BOOKS:
        keys = [result.key for result in checked()[year].report.results]
        assert len(keys) == len(set(keys)), year
        assert set(keys) == expected_keys(built(year)), year


def test_each_instance_passes_or_is_one_of_the_named_others() -> None:
    failing = {(year, check, row, column) for year, check, row, column, *_ in FAILURES}
    missing: set[tuple[int, FailureKey]] = set()
    for year in BOOKS:
        blank_reads = reads_no_value(year, built(year), BLANKS, set())
        missing |= {(year, key) for key in blank_reads}
        for result in checked()[year].report.results:
            key = result.key
            if (year, key.check_id, str(key.row), key.column) in failing:
                assert result.outcome is Outcome.FAIL, key
            elif key in blank_reads:
                assert result.outcome is Outcome.MISSING_OPERAND, key
            else:
                assert result.outcome is Outcome.PASS, key
    assert Counter(key.check_id == SUMS for _, key in missing) == {False: 9, True: 8}
    assert len(failing) == 14


def test_fy2009_and_fy2010_fail_only_where_the_page_fails() -> None:
    found = {
        pinned(year, result)
        for year in BOOKS
        for result in checked()[year].report.results
        if result.outcome is Outcome.FAIL
    }
    assert found == FAILURES


def year_of(stem: str) -> int:
    return int(stem.split("_")[1])


def acks_files(years: Iterable[int]) -> list[AcksFile]:
    chosen = set(years)
    return [
        file for file in repo().acks if file.dataset == DATASET and year_of(file.stem) in chosen
    ]


def acknowledged(file: AcksFile, each: CheckedEdition) -> set[Pinned]:
    year, gate = year_of(file.stem), each.gate
    assert gate.passed, year
    assert (gate.blocking, gate.unused, gate.mismatched, gate.double_covered) == ((),) * 4
    covered = {result.key: (ack, result) for result, ack in gate.covered}
    found = set()
    for acknowledgment in file.acknowledgments:
        for expected in acknowledgment.expects:
            ack, result = covered[expected.key]
            assert ack == acknowledgment.id
            assert expected.page == result.total.page
            assert f"page {expected.page}" in acknowledgment.reason
            found.add(pinned(year, result))
    return found


def test_each_acknowledgment_of_the_text_books_is_used_and_names_its_page() -> None:
    files = acks_files(BOOKS)
    assert [file.stem for file in files] == ["bib_2009_06_30_adopted", "bib_2010_06_30_adopted"]
    found = set()
    for file in files:
        assert {ack.reviewed_on for ack in file.acknowledgments} == {date(2026, 12, 13)}
        found |= acknowledged(file, checked()[year_of(file.stem)])
    assert found == FAILURES


def test_the_gates_of_the_14_text_books_pass() -> None:
    for year in BOOKS:
        gate = checked()[year].gate
        assert gate.passed, year
        assert (gate.blocking, gate.findings, gate.unused, gate.mismatched) == ((), (), (), ())


def assert_the_withheld_cells_are(
    years: Iterable[int], expected: dict[tuple[int, str], tuple[str, ...]]
) -> None:
    spec = repo().catalog.dataset(DATASET)
    found = set()
    for year in years:
        rows = {row.key: row for row in table(year).rows}
        cells = spec.withheld_in(versions()[edition(year)].edition)
        for key, column in cells:
            assert rows[key].kind is not RowKind.HEADING, (year, key)
            found.add((edition(year), rows[key].entity, column))
        for (book, entity), columns in expected.items():
            if book != year:
                continue
            valued = [row for row in rows.values() if row.entity == entity]
            assert {row.kind for row in valued} == {RowKind.HEADING, RowKind.ITEM, RowKind.SUBTOTAL}
            for row in valued:
                if row.kind is not RowKind.HEADING:
                    assert {(row.key, column) for column in columns} <= cells, (year, row.key)
    assert found == {
        (edition(year), entity, column)
        for (year, entity), columns in expected.items()
        for column in columns
    }
    books = {edition(year) for year in years}
    assert len([record for record in spec.withheld if books & set(record.editions)]) == len(
        expected
    )


def test_the_withheld_cells_are_the_prior_years_of_the_ten_seams() -> None:
    assert_the_withheld_cells_are(BOOKS, WITHHELD_COLUMNS)


def test_no_withheld_reason_prints_a_cell_it_withholds() -> None:
    for record in repo().catalog.dataset(DATASET).withheld:
        for edition_id in record.editions:
            (year,) = [year for year in range(2009, 2028) if edition(year) == edition_id]
            names = [column.name for column in table(year).columns]
            rows = {row.key: row for row in table(year).rows}
            for key in record.rows:
                for column in record.columns:
                    cell = rows[key].cells[names.index(column)]
                    assert isinstance(cell, Amount), (edition_id, key, column)
                    number = re.escape(cell.text.strip("()"))
                    found = re.search(rf"(?<![\d,]){number}(?![\d,])", record.reason)
                    assert found is None, (edition_id, key, column, cell.text)


def blank_notes(year: int) -> list[tuple[int, str, str, RowKey | None]]:
    version = versions()[edition(year)]
    notes = records_for(repo().records, version.sha256, version.edition.period).notes
    return [
        (note.page or 0, note.printed, note.value, note.row)
        for note in notes
        if note.kind is NoteKind.BLANK_CELL
    ]


def test_the_eight_blank_cells_each_have_a_note_and_publish_no_value() -> None:
    noted = set()
    for year in BOOKS:
        result = parsed_document(year).result
        assert isinstance(result, Parsed), year
        assert [finding for finding in result.findings if finding.code == "blank_cell"] == []
        notes = blank_notes(year)
        noted |= {(year, page, label, column) for page, label, column, _ in notes}
        released = {(row.row_key, row.column): row for row in rows_of(checked()[year])}
        columns = [column.name for column in built(year).columns]
        for row in built(year).rows:
            for column, cell in zip(columns, row.cells, strict=True):
                if row.kind is RowKind.HEADING or not isinstance(cell, Blank):
                    continue
                label = label_printed(row.label)
                repeats = sum(
                    label_printed(other.label) == label and other.page == row.page
                    for other in built(year).rows
                )
                named = None if repeats == 1 else row.key
                assert notes.count((row.page, label, column, named)) == 1, (year, row.key)
                shown = released[(str(row.key), column)]
                assert (shown.value, shown.printed, shown.proof) == (None, None, Proof.UNCHECKED)
    assert noted == BLANKS


def without_record(record_id: str) -> RepoSnapshot:
    files = tuple(
        replace(
            file,
            notes=tuple(note for note in file.notes if note.id != record_id),
            readings=tuple(reading for reading in file.readings if reading.id != record_id),
        )
        for file in repo().records.files
    )
    return replace(repo(), records=RepoRecords(files))


def assert_each_blank_note_out_stops_its_book(
    years: Iterable[int], blanks: set[tuple[int, int, str, str]]
) -> None:
    chosen = set(years)
    stopped = []
    files = [
        f for f in repo().records.files if f.stem.startswith("bib_") and year_of(f.stem) in chosen
    ]
    for file in files:
        for note in file.notes:
            if note.kind is not NoteKind.BLANK_CELL or note.table != TABLE:
                continue
            year = year_of(file.stem)
            snapshot = without_record(note.id)
            each = books_of(checked_of([parse_with(year, snapshot)], snapshot))[year]
            assert not each.gate.passed, note.id
            found = [(f.severity, f.code, f.page) for f in each.gate.findings]
            assert found == [(Severity.BLOCK, "blank_cell", note.page)], note.id
            stopped.append((year, note.page, note.printed, note.value))
    assert sorted(stopped) == sorted(blanks)


def test_a_blank_cell_with_no_note_stops_its_book() -> None:
    assert_each_blank_note_out_stops_its_book(BOOKS, BLANKS)


def without(gone: frozenset[WordRef], page: Page) -> Iterable[Word]:
    return (word for word in page.words if word.ref not in gone)


def test_a_note_of_one_row_excuses_no_other_row_of_its_page() -> None:
    lines = [
        row
        for row in table(2009).rows
        if row.page == 73 and row.label.text == "Contrib., Indemnities & Taxes"
    ]
    assert [row.entity for row in lines] == [
        "phl_dept_art_museum",
        "phl_dept_atwater_kent_museum",
        "phl_dept_camp_william_penn",
    ]
    noted = lines[1]
    for other in (lines[0], lines[2]):
        cell = other.cells[0]
        assert isinstance(cell, Amount)
        doc = planted(2009, partial(without, frozenset(cell.words)))
        result = run_parse_job(job(2009), doc, parse_context(job(2009), repo())).result
        assert isinstance(result, Parsed)
        blanks = [f for f in result.findings if f.code == "blank_cell"]
        assert [(f.severity, f.subject.rsplit(":", 1)[1], f.page) for f in blanks] == [
            (Severity.BLOCK, str(other.key), 73)
        ]
        assert str(noted.key) not in {f.subject.rsplit(":", 1)[1] for f in blanks}

from collections import Counter
from decimal import Decimal
from functools import cache

from packages.checkedtables.tests.ink import cell_refs
from packages.datadesk.tests.core.editions import checked_of
from tests.test_bib_history_checks import (
    GENERAL_FUND,
    acknowledged,
    acks_files,
    assert_each_blank_note_out_stops_its_book,
    assert_the_withheld_cells_are,
    books_of,
    expected_keys,
    parse_with,
    parsed_document,
    reads_no_value,
    table_of,
    without_record,
    year_of,
)
from tests.test_bib_history_names import (
    assert_each_difference_is_resolved,
    new_cells,
    old_cells,
    resolved,
)
from tests.test_bib_history_rows import (
    assert_each_column_binds_under_its_captions,
    assert_each_row_s_key_and_its_parent_s_hold_the_department_s_id,
    assert_each_value_column_prints_its_fiscal_year,
    assert_every_block_has_a_department_and_no_two_share_one,
    assert_every_class_line_has_one_of_the_eight_classes,
    blank,
    document,
    edition,
    filed_in,
    headings_found,
    pages,
    repo,
    table,
)
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Reading, Unreadable
from checkedtables.checks.engine import Outcome
from checkedtables.kinds import SourceKind
from checkedtables.records import CellReading, reading_for
from checkedtables.refs import Sha256
from checkedtables.table import Finding, RowKey, Severity
from checkedtables.words import Word
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed
from datadesk.core.ocr import OcrPage, ocr_pages
from datadesk.core.parse_plan import (
    CONFIDENCE_FLOOR,
    ParseJob,
    ParseSnapshot,
    ocr_word_key,
    plan_parse,
)
from datadesk.core.records import Turn, label_printed, records_for
from datadesk.core.tables.bib_history import TABLE

SCANS = (2011, 2012, 2013, 2014, 2015)
# Fact 2: the first and the last page of the table in each scan, each drawn upright.
RUNS = {2011: (87, 94), 2012: (75, 82), 2013: (78, 85), 2014: (72, 79), 2015: (73, 79)}
FIVE = ["prior_actual", "estimate_increase", "estimate", "budget_increase", "budget"]

# Fact 10, BIB-Q65: FY2012's "Total, General Fund", read by eye, misses its two row differences
# by 1 dollar each. Its estimate, which both differences read, is also 1 under the departments'
# Totals. Each failure by book, check, row and column, with the size of its residual.
SCAN_FAILURES = {
    (2012, "estimate_increase", GENERAL_FUND, "estimate_increase"): Decimal(1),
    (2012, "budget_increase", GENERAL_FUND, "budget_increase"): Decimal(1),
    (2012, "sections_add_up", GENERAL_FUND, "estimate"): Decimal(1),
}

SCAN_BLANKS = {
    (2011, 88, "Purchase of Services", "prior_actual"),
    (2011, 88, "Purchase of Services", "estimate"),
    (2011, 90, "Purchase of Services", "prior_actual"),
    (2011, 90, "Purchase of Services", "estimate_increase"),
    (2012, 76, "Purchase of Services", "prior_actual"),
    (2012, 78, "Purchase of Services", "prior_actual"),
    (2013, 79, "Advances & Miscellaneous Payments", "prior_actual"),
    (2013, 80, "Purchase of Services", "prior_actual"),
    (2014, 73, "Advances & Miscellaneous Payments", "prior_actual"),
}

# PR 98's rule, BIB-Q67: Parks and Recreation, new in FY2011, prints FY2009 and FY2010, years of
# the three departments it took in, and FY2012 prints FY2010.
SCAN_WITHHELD_COLUMNS = {
    (2011, "phl_dept_parks_and_recreation"): (
        "prior_actual", "estimate_increase", "estimate", "budget_increase",
    ),
    (2012, "phl_dept_parks_and_recreation"): ("prior_actual", "estimate_increase"),
}  # fmt: skip

# Decision 41, BIB-Q66: each value cell of the scans that the owner's correction reads, with its
# value. Textract read a speck before the digits as a point, which the correction drops.
SCAN_CORRECTED = {(2014, 73, "Personal Services", "estimate"): Decimal(1816142)}
COMMERCE_PERSONAL_SERVICES = "class=phl_class_personal_services|dept=phl_dept_commerce"

CONVENTION_CENTER = "phl_dept_commerce_convention_center_subsidy"
FLEET = "phl_dept_fleet_vehicle_lease_purchase"
PURCHASE = "class=phl_class_purchase_of_services"
ADVANCES = "class=phl_class_advances_miscellaneous_payments"
# Fact 13: each cell of the scans that release 2026.08.02 lacks or holds with no value, with the
# page that prints its row. It has no grand total of FY2014, which page 79 prints.
GAPS = {
    (edition(2011), f"{PURCHASE}|dept={CONVENTION_CENTER}", "prior_actual"): 88,
    (edition(2011), f"{PURCHASE}|dept={CONVENTION_CENTER}", "estimate"): 88,
    (edition(2011), f"{PURCHASE}|dept={FLEET}", "prior_actual"): 90,
    (edition(2011), f"{PURCHASE}|dept={FLEET}", "estimate_increase"): 90,
    (edition(2012), f"{PURCHASE}|dept={CONVENTION_CENTER}", "prior_actual"): 76,
    (edition(2012), f"{PURCHASE}|dept={FLEET}", "prior_actual"): 78,
    (edition(2013), f"{ADVANCES}|dept={CONVENTION_CENTER}", "prior_actual"): 79,
    (edition(2013), f"{PURCHASE}|dept={FLEET}", "prior_actual"): 80,
    (edition(2014), f"{ADVANCES}|dept={CONVENTION_CENTER}", "prior_actual"): 73,
    (edition(2014), "dept=phl_dept_board_of_ethics|line=total", "estimate"): 72,
    **{(edition(2014), "line=total_general_fund", column): 79 for column in FIVE},
}


def history_id(year: int) -> str:
    return f"bib_{year}_06_30_adopted_history"


@cache
def parsed_scan(year: int) -> Parsed:
    first, last = RUNS[year]
    assert pages(year) == tuple(range(first, last + 1)), (edition(year), pages(year))
    assert {page.source.kind for page in document(year).pages} == {SourceKind.OCR}, year
    result = parsed_document(year).result
    assert isinstance(result, Parsed), result
    return result


@cache
def checked_scans() -> dict[int, CheckedEdition]:
    assert all(parsed_scan(year).tables for year in SCANS)
    found = books_of(checked_of([parsed_document(year) for year in SCANS], repo()))
    assert list(found) == list(SCANS)
    return found


def readings_of(year: int) -> tuple[CellReading, ...]:
    version = versions()[edition(year)]
    return records_for(repo().records, version.sha256, version.edition.period).readings


def needed(year: int) -> list[tuple[int, str, tuple[Word, ...]]]:
    (cut,) = parsed_scan(year).cuts
    return [
        (page.number, column, words)
        for page in cut.pages
        for raw in page.raws
        for column, words in raw.cells
        if any(word.confidence is not None and word.confidence < CONFIDENCE_FLOOR for word in words)
    ]


def null_read(year: int) -> set[tuple[int, int, str, str]]:
    built = table(year)
    return {
        (year, row.page, label_printed(row.label), column.name)
        for row in built.rows
        for column, cell in zip(built.columns, row.cells, strict=True)
        if isinstance(cell, Unreadable) and cell.accepted_by is not None
    }


def corrected(year: int) -> dict[tuple[int, int, str, str], Decimal]:
    built = table(year)
    return {
        (year, row.page, label_printed(row.label), column.name): cell.printed
        for row in built.rows
        for column, cell in zip(built.columns, row.cells, strict=True)
        if isinstance(cell, Amount) and cell.reading is Reading.CORRECTED
    }


def reading_of(year: int, number: int, words: tuple[Word, ...]) -> CellReading | Finding | None:
    (page,) = [page for page in document(year).pages if page.number == number]
    return reading_for(words, page.words, SourceKind.OCR, readings_of(year))


def test_every_table_pages_record_of_the_scans_is_used() -> None:
    records = {
        record.id: (record.doc_sha256, record.table, record.first, record.last, record.turn)
        for file in repo().records.files
        if file.stem.startswith("bib_")
        for record in file.table_pages
    }
    assert records == {
        history_id(year): (versions()[edition(year)].sha256, TABLE, first, last, Turn.NONE)
        for year, (first, last) in RUNS.items()
    }
    for year, (first, last) in RUNS.items():
        assert history_id(year) in parsed_scan(year).used, year
        (only,) = parsed_scan(year).tables
        assert only.pages == tuple(range(first, last + 1)), year


def test_every_value_cell_with_a_word_under_the_floor_has_a_reading() -> None:
    unread = [
        (year, number, column, " ".join(word.text for word in words))
        for year in SCANS
        for number, column, words in needed(year)
        if reading_of(year, number, words) not in readings_of(year)
    ]
    assert unread == []


def test_a_scan_with_a_needed_reading_out_stops() -> None:
    stopped = []
    for year in SCANS:
        if not (cells := needed(year)):
            continue
        number, column, words = cells[0]
        found = reading_of(year, number, words)
        (reading,) = [each for each in readings_of(year) if each == found]
        index = [each.name for each in table(year).columns].index(column)
        refs = {word.ref for word in words}
        (row,) = [row for row in table(year).rows if set(cell_refs(row.cells[index])) == refs]
        snapshot = without_record(reading.id)
        each = books_of(checked_of([parse_with(year, snapshot)], snapshot))[year]
        sha8 = versions()[edition(year)].sha256[:8]
        assert not each.gate.passed, reading.id
        assert [(f.severity, f.code, f.subject, f.page) for f in each.gate.findings] == [
            (Severity.BLOCK, "unreadable_cell", f"{sha8}:{TABLE}:{row.key}", number)
        ], reading.id
        stopped.append(year)
    assert stopped


def test_every_reading_of_the_scans_is_used() -> None:
    for year in SCANS:
        ids = {reading.id for reading in readings_of(year)}
        assert ids - parsed_scan(year).used == set(), year


def declared_pages() -> dict[Sha256, tuple[OcrPage, ...]]:
    records = repo().records
    return {
        version.sha256: ocr_pages(records_for(records, version.sha256, version.edition.period))
        for version in repo().index.versions
    }


def test_a_scan_with_every_envelope_archived_is_read_from_them_alone() -> None:
    declared = declared_pages()
    archived = frozenset(page.key for each in declared.values() for page in each)
    plan = plan_parse(ParseSnapshot(repo().index, repo().records, frozenset(), "tool", archived))
    assert (plan.waiting, plan.ocr_missing) == ((), ())
    for year, (first, last) in RUNS.items():
        sha = versions()[edition(year)].sha256
        decoded = [page for page in plan.decode if page.doc_sha256 == sha]
        assert decoded == list(declared[sha]), year
        assert [page.number for page in decoded] == list(range(first, last + 1)), year
        keys = tuple(ocr_word_key(page) for page in decoded)
        assert [job for job in plan.parse if job.doc_sha256 == sha] == [
            ParseJob(sha, TABLE, keys)
        ], year
        assert [job for job in plan.extract if job.doc_sha256 == sha] == [], year


def test_a_scan_with_a_page_s_envelope_gone_waits() -> None:
    index, records = repo().index, repo().records
    declared = declared_pages()
    archived = frozenset(page.key for each in declared.values() for page in each)
    for year, (first, last) in RUNS.items():
        version = versions()[edition(year)]
        own = declared[version.sha256]
        assert [(page.number, page.turn) for page in own] == [
            (number, Turn.NONE) for number in range(first, last + 1)
        ]
        gone = own[-1]
        plan = plan_parse(ParseSnapshot(index, records, frozenset(), "tool", archived - {gone.key}))
        assert plan.ocr_missing == (gone,)
        (waiting,) = plan.waiting
        assert (waiting.version, waiting.table) == (version, TABLE)
        (each,) = checked_of([waiting], repo())
        assert not each.gate.passed
        assert [(f.code, f.subject) for f in each.gate.findings] == [
            ("ocr_missing", f"{version.sha256[:8]}:p{last}")
        ]


def test_each_scan_has_the_five_column_layout_and_its_years() -> None:
    for year in SCANS:
        assert parsed_scan(year).tables[0].era == "five", year
        assert [column.name for column in table(year).columns] == FIVE, year
        assert_each_column_binds_under_its_captions(year)
        assert_each_value_column_prints_its_fiscal_year(year)


def test_every_heading_of_the_scans_is_filed_as_the_labeled_file_says() -> None:
    assert all(parsed_scan(year).tables for year in SCANS)
    found = headings_found(SCANS)
    assert {year for _, year in found} == set(SCANS)
    assert found == filed_in(SCANS)


def test_every_block_of_the_scans_has_a_department_and_every_class_line_a_class() -> None:
    for year in SCANS:
        assert parsed_scan(year).tables, year
        assert_every_block_has_a_department_and_no_two_share_one(year)
        assert_every_class_line_has_one_of_the_eight_classes(year)


def test_a_scan_row_s_key_and_its_parent_s_hold_the_department_s_id() -> None:
    for year in SCANS:
        assert parsed_scan(year).tables, year
        assert_each_row_s_key_and_its_parent_s_hold_the_department_s_id(year)


def test_each_instance_of_the_scans_passes_or_is_one_of_the_named_others() -> None:
    assert {cell for year in SCANS for cell in blank(year)} == SCAN_BLANKS
    assert {cell for year in SCANS for cell in null_read(year)} == set()
    assert {cell: value for year in SCANS for cell, value in corrected(year).items()} == (
        SCAN_CORRECTED
    )
    failed: dict[tuple[int, str, str, str | None], Decimal] = {}
    for year in SCANS:
        each = checked_scans()[year]
        of = table_of(each)
        keys = [result.key for result in each.report.results]
        assert len(keys) == len(set(keys)), year
        assert set(keys) == expected_keys(of), year
        blank_reads = reads_no_value(year, of, SCAN_BLANKS, set())
        for result in each.report.results:
            key = result.key
            named = (year, key.check_id, str(key.row), key.column)
            if named in SCAN_FAILURES:
                assert result.outcome is Outcome.FAIL, key
                assert result.residual is not None, key
                failed[named] = abs(result.residual)
            elif key in blank_reads:
                assert result.outcome is Outcome.MISSING_OPERAND, key
            else:
                assert result.outcome is Outcome.PASS, key
    assert failed == SCAN_FAILURES
    covered = {
        found[:4]
        for file in acks_files(SCANS)
        for found in acknowledged(file, checked_scans()[year_of(file.stem)])
    }
    assert covered == set(SCAN_FAILURES)


def test_a_scan_blank_cell_with_no_note_stops_its_book() -> None:
    assert all(parsed_scan(year).tables for year in SCANS)
    assert_each_blank_note_out_stops_its_book(SCANS, SCAN_BLANKS)


def test_the_withheld_cells_of_the_scans_are_the_years_parks_and_recreation_took_in() -> None:
    assert all(parsed_scan(year).tables for year in SCANS)
    assert_the_withheld_cells_are(SCANS, SCAN_WITHHELD_COLUMNS)


def test_every_cell_of_the_scans_is_the_old_release_s_or_is_resolved() -> None:
    assert all(parsed_scan(year).tables for year in SCANS)
    new = new_cells(SCANS)
    old = old_cells(SCANS)
    lines = resolved("H14")
    assert_each_difference_is_resolved(old, new, lines)
    assert {cell: line["page"] for cell, line in lines.items() if cell in GAPS} == {
        cell: str(page) for cell, page in GAPS.items()
    }
    assert Counter(line["kind"] for line in lines.values()) == {
        "blank": 9,
        "missed": 5,
        "unread": 1,
        "corrected": 1,
    }
    fixed = (edition(2014), COMMERCE_PERSONAL_SERVICES, "estimate")
    assert {cell for cell, line in lines.items() if line["kind"] == "corrected"} == {fixed}
    assert (new[fixed].text, new[fixed].value) == (".1,816,142", old[fixed].value)


def test_the_owner_s_correction_is_read_by_three_passing_checks_alone() -> None:
    each = checked_scans()[2014]
    at = (table_of(each).id, RowKey.parse(COMMERCE_PERSONAL_SERVICES), "estimate")
    reading = {
        (result.key.check_id, str(result.key.row), result.key.column, result.outcome)
        for result in each.report.results
        if at in {(o.table, o.row, o.column) for o in (result.total, *result.parts)}
    }
    assert reading == {
        ("estimate_increase", COMMERCE_PERSONAL_SERVICES, "estimate_increase", Outcome.PASS),
        ("budget_increase", COMMERCE_PERSONAL_SERVICES, "budget_increase", Outcome.PASS),
        ("sections_add_up", "dept=phl_dept_commerce|line=total", "estimate", Outcome.PASS),
    }


def test_the_five_scans_pass_their_gates() -> None:
    for year in SCANS:
        gate = checked_scans()[year].gate
        assert gate.passed, year
        assert (gate.blocking, gate.findings, gate.unused, gate.mismatched) == ((), (), (), ())

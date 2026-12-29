import re
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256

import pytest
from packages.datadesk.tests.core.editions import checked_of
from packages.datadesk.tests.fixtures.p1 import (
    ALL_RUNS,
    ALL_RUNS_TO_FY2026,
    OLDER_RUNS,
    RUNS,
    RUNS_TO_FY2026,
    SCAN_RUNS,
    TEXT_RUNS,
)
from tests.test_archive_inventory import SCAN_PAGES, p1_pages
from tests.test_fy2007_pages import FY2007, JUNE, MARCH, TABLE_PAGES, read_as_the_run_does
from tests.test_fy2007_pages import PAGES as PAGES_OF_2006
from tests.test_qcmr_positions import (
    BY_EDITION,
    context,
    document,
    retitled,
    run_pages,
    table_of,
)
from tests.test_registry_data import REPO, versions

from checkedtables.cells import Amount, Blank, Cell, Reading, Unreadable
from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.checks.coverage import check_coverage
from checkedtables.checks.dsl import EXACT, CellSel, CellsEqual, CheckSet, declare
from checkedtables.checks.engine import (
    FailureKey,
    Operand,
    Outcome,
    Result,
    evaluate,
    run_checks,
)
from checkedtables.checks.report import render_text
from checkedtables.kinds import SourceKind, UnreadableReason
from checkedtables.records import CellReading, CorrectedReading, ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import Row, RowKey, RowKind, Severity, Table, TableId
from checkedtables.words import Document, Word
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import Failed, Parsed, ParsedDocument, RepoSnapshot
from datadesk.core.domain import Period
from datadesk.core.ocr import ocr_pages
from datadesk.core.parse_plan import (
    ParseJob,
    ParseSnapshot,
    parse_context,
    plan_parse,
    run_parse_job,
)
from datadesk.core.records import (
    EditionNote,
    NoteKind,
    RecordsFile,
    RepoRecords,
    Turn,
    WordSourcePlan,
    records_for,
)
from datadesk.core.release.provenance import verify_cell_provenance
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_positions import ERAS, TABLE, checks_for
from datadesk.shell.gather import gather_repo

FUND_COLUMNS = tuple(
    f"{group}_{fund}"
    for group in ("prior", "adopted", "actual")
    for fund in ("general", "other", "total")
)
ALL_COLUMNS = (*FUND_COLUMNS, "over_under")
ROW_CHECKS = (
    ("fund_split_prior", "prior_total", ("prior_general", "prior_other")),
    ("fund_split_adopted", "adopted_total", ("adopted_general", "adopted_other")),
    ("fund_split_actual", "actual_total", ("actual_general", "actual_other")),
    ("variance", "over_under", ("adopted_total", "actual_total")),
)
CellAt = tuple[TableId, RowKey, str]
Instance = tuple[CellAt, tuple[CellAt, ...]]
FIRST, LAST = RUNS_TO_FY2026[0].edition, RUNS_TO_FY2026[-1].edition
SEPTEMBER_2022, DECEMBER_2022 = "qcmr:2022-09-30:none", "qcmr:2022-12-31:none"
FINANCE = RowKey.of(dept="phl_dept_finance")


def at(operand: Operand) -> CellAt:
    return (operand.table, operand.row, operand.column)


def expected_instances(table: Table) -> dict[FailureKey, Instance]:
    found: dict[FailureKey, Instance] = {}

    def add(check: str, row: RowKey, column: str, parts: list[tuple[RowKey, str]]) -> None:
        key = FailureKey(table.doc_sha256, check, table.id, row, column)
        assert key not in found, key
        found[key] = ((table.id, row, column), tuple(sorted((table.id, *p) for p in parts)))

    for check, total, parts in ROW_CHECKS:
        for row in table.rows:
            add(check, row.key, total, [(row.key, part) for part in parts])
    parents = [row for row in table.rows if row.kind is RowKind.SUBTOTAL]
    assert len(parents) == 3
    for parent in parents:
        children = [row for row in table.rows if row.parent == parent.key]
        assert [child.kind for child in children] == [RowKind.BREAKDOWN] * 2, parent.key
        for column in ALL_COLUMNS:
            add("civilian_plus_uniform", parent.key, column, [(c.key, column) for c in children])
    (root,) = [row for row in table.rows if row.kind is RowKind.TOTAL]
    under_root = [row for row in table.rows if row.parent == root.key]
    for column in FUND_COLUMNS:
        add("all_funds_total", root.key, column, [(row.key, column) for row in under_root])
    return found


def planted(
    table: Table, cell: CellAt, printed: Callable[[Decimal], Decimal] = lambda p: p + 1
) -> Table:
    _, key, column = cell
    index = [each.name for each in table.columns].index(column)

    def edited(row: Row) -> Row:
        if row.key != key:
            return row
        amount = row.cells[index]
        assert isinstance(amount, Amount), cell
        cells = list(row.cells)
        cells[index] = replace(amount, printed=printed(amount.printed))
        return replace(row, cells=tuple(cells))

    return replace(table, rows=tuple(edited(row) for row in table.rows))


def first_totals(expected: dict[FailureKey, Instance]) -> list[CellAt]:
    totals: dict[str, CellAt] = {}
    for key, (total, _) in expected.items():
        totals.setdefault(key.check_id, total)
    return list(totals.values())


def test_each_positions_check_evaluates_in_every_edition() -> None:
    evaluated = {"older": 0, "newer": 0}
    for run in TEXT_RUNS:
        table = table_of(run.edition)
        checks = [checks_for("p1_ten_columns", context(run.edition).period)]
        report = run_checks([table], checks)
        expected = expected_instances(table)
        keys = [result.key for result in report.results]
        assert sorted(set(expected) - set(keys)) == [], run.edition
        assert sorted(set(keys) - set(expected)) == [], run.edition
        assert [key for key, count in Counter(keys).items() if count > 1] == [], run.edition
        for result in report.results:
            got = (at(result.total), tuple(sorted(at(part) for part in result.parts)))
            assert got == expected[result.key], (run.edition, result.key)
            assert result.outcome is Outcome.PASS, (run.edition, result)
        assert report.findings == (), run.edition
        totals = first_totals(expected)
        assert len(totals) == 6, run.edition
        for cell in totals:
            moved = run_checks([planted(table, cell)], checks)
            reads = {key for key, (total, parts) in expected.items() if cell in (total, *parts)}
            assert [result.key for result in moved.results] == keys, (run.edition, cell)
            for result in moved.results:
                if result.key in reads:
                    assert result.outcome is Outcome.FAIL, (run.edition, cell, result)
                    assert result.residual in (1, -1), (run.edition, cell, result)
                else:
                    assert result.outcome is Outcome.PASS, (run.edition, cell, result)
        evaluated["newer" if run in RUNS else "older"] += len(report.results)
    assert evaluated == {"newer": 4 * 1_237 + 630 + 189, "older": 4 * 1_846 + 900 + 270}


@cache
def repo() -> RepoSnapshot:
    snapshot = gather_repo(REPO)
    assert isinstance(snapshot, RepoSnapshot), snapshot
    return snapshot


def job(edition: str) -> ParseJob:
    return ParseJob(versions()[edition].sha256, TABLE, ())


@cache
def parsed_document(edition: str) -> ParsedDocument:
    run = BY_EDITION[edition]
    return run_parse_job(
        job(edition), document(run, run_pages(run)), parse_context(job(edition), repo())
    )


def table_in(parsed: ParsedDocument) -> Table:
    assert isinstance(parsed.result, Parsed), parsed.result
    (table,) = parsed.result.tables
    return table


def with_table(parsed: ParsedDocument, table: Table) -> ParsedDocument:
    assert isinstance(parsed.result, Parsed), parsed.result
    return replace(parsed, result=replace(parsed.result, tables=(table,)))


def in_another_file(table: Table, cell: CellAt, sha: Sha256) -> Table:
    _, key, column = cell
    index = [each.name for each in table.columns].index(column)

    def moved(row: Row) -> Row:
        if row.key != key:
            return row
        amount = row.cells[index]
        assert isinstance(amount, Amount), cell
        words = tuple(replace(ref, doc_sha256=sha) for ref in amount.words)
        cells = list(row.cells)
        cells[index] = replace(amount, words=words)
        return replace(row, cells=tuple(cells))

    return replace(table, rows=tuple(moved(row) for row in table.rows))


def blanked(table: Table, column: str) -> Table:
    index = [each.name for each in table.columns].index(column)
    rows = tuple(
        replace(row, cells=tuple(Blank() if at == index else c for at, c in enumerate(row.cells)))
        for row in table.rows
    )
    return replace(table, rows=rows)


def test_the_gate_passes_for_each_of_the_21_editions() -> None:
    checked = checked_of([parsed_document(run.edition) for run in RUNS], repo())
    assert [each.version.edition.id() for each in checked] == [run.edition for run in RUNS]
    for each in checked:
        edition = each.version.edition.id()
        assert each.dataset == "qcmr_positions", edition
        assert each.parsed == (parsed_document(edition),), edition
        table = table_in(parsed_document(edition))
        assert table == table_of(edition), edition
        assert each.gate.passed, render_text(each.report, each.gate)
        assert each.gate.covered == (), edition
        keys = [result.key for result in each.report.results]
        assert len(keys) == len(set(keys)), edition
        assert set(keys) == set(expected_instances(table)), edition
        assert each.report.findings == (), edition


def test_the_gate_passes_for_each_of_the_30_older_text_editions_with_no_acknowledgment() -> None:
    checked = checked_of([parsed_document(run.edition) for run in OLDER_RUNS], repo())
    assert [each.version.edition.id() for each in checked] == [run.edition for run in OLDER_RUNS]
    for each in checked:
        edition = each.version.edition.id()
        table = table_in(parsed_document(edition))
        assert each.gate.passed, render_text(each.report, each.gate)
        assert each.gate.covered == (), edition
        assert {result.key for result in each.report.results} == set(expected_instances(table))
        assert {result.outcome for result in each.report.results} == {Outcome.PASS}, edition
        assert each.report.findings == (), edition


def gate_of(edition: str, doc: Document) -> CheckedEdition:
    parsed = run_parse_job(job(edition), doc, parse_context(job(edition), repo()))
    (checked,) = checked_of([parsed], repo())
    return checked


def test_a_page_of_fy2026_q4_that_prints_another_period_or_year_stops_its_gate() -> None:
    sha8 = versions()[LAST].sha256[:8]
    for line, words, code in (
        ("FOR THE PERIOD ENDING", {"2026": "2025"}, "period_mismatch"),
        ("FISCAL YEAR", {"2026": "2027"}, "heading_mismatch"),
    ):
        checked = gate_of(LAST, retitled(LAST, 34, line, words))
        assert not checked.gate.passed, code
        assert [(f.severity, f.code, f.subject, f.page) for f in checked.gate.findings] == [
            (Severity.BLOCK, code, f"{sha8}:{TABLE}", 34)
        ]
        assert {result.outcome for result in checked.report.results} == {Outcome.PASS}, code
    run = BY_EDITION[LAST]
    assert gate_of(LAST, document(run, run.grid)).gate.passed


def finance_133() -> tuple[Amount, Document]:
    parsed = parsed_document(LAST)
    table = table_in(parsed)
    index = [column.name for column in table.columns].index("actual_total")
    finance = table.row(FINANCE)
    assert finance is not None
    amount = finance.cells[index]
    assert isinstance(amount, Amount)
    assert amount.text == "133"
    (ref,) = amount.words
    run = BY_EDITION[LAST]
    pages = tuple(
        replace(page, words=tuple(word for word in page.words if word.ref != ref))
        for page in document(run, run.grid).pages
    )
    return amount, replace(parsed.doc, pages=pages)


def with_records(
    notes: tuple[EditionNote, ...] = (), readings: tuple[ReviewedReading, ...] = ()
) -> RepoSnapshot:
    stem = versions()[LAST].edition.stem()
    return replace(repo(), records=RepoRecords((RecordsFile(stem, (), (), notes, readings),)))


def checked_with(doc: Document, snapshot: RepoSnapshot) -> CheckedEdition:
    parsed = run_parse_job(job(LAST), doc, parse_context(job(LAST), snapshot))
    (checked,) = checked_of([parsed], snapshot)
    return checked


def test_a_number_made_blank_in_a_copy_of_a_fixture_stops_its_gate() -> None:
    # A number the words miss fails no check, since a check that lacks an operand passes
    amount, blank = finance_133()
    (ref,) = amount.words
    checked = gate_of(LAST, blank)
    assert not checked.gate.passed
    assert [(f.severity, f.code, f.subject, f.page) for f in checked.gate.findings] == [
        (Severity.BLOCK, "blank_cell", f"{ref.doc_sha256[:8]}:{TABLE}:{FINANCE}", ref.page)
    ]
    assert Outcome.FAIL not in {result.outcome for result in checked.report.results}


def test_a_blank_cell_note_in_the_records_passes_the_gate_and_is_used() -> None:
    amount, blank = finance_133()
    (ref,) = amount.words
    sha = ref.doc_sha256
    note = EditionNote(
        "blank", NoteKind.BLANK_CELL, sha, TABLE, ref.page, "Finance", "actual_total", "planted"
    )
    assert checked_with(blank, with_records((note,))).gate.passed
    run = BY_EDITION[LAST]
    printed = checked_with(document(run, run.grid), with_records((note,)))
    assert [(f.code, f.subject) for f in printed.gate.findings] == [
        ("unused_record", f"{sha[:8]}:blank")
    ]


def test_a_null_reading_in_the_records_accepts_its_cell_through_parse_and_provenance() -> None:
    amount, _ = finance_133()
    (ref,) = amount.words
    run = BY_EDITION[LAST]
    doc = document(run, run.grid)
    word = doc.page(ref.page).words[ref.index]
    null = ReviewedReading(
        "null",
        ref.doc_sha256,
        TABLE,
        ref.page,
        word.box,
        SourceKind.TEXT_LAYER,
        "133",
        None,
        "planted",
    )
    checked = checked_with(doc, with_records(readings=(null,)))
    assert checked.gate.passed, render_text(checked.report, checked.gate)
    (parsed,) = checked.parsed
    finance = table_in(parsed).row(FINANCE)
    assert finance is not None
    index = [column.name for column in table_in(parsed).columns].index("actual_total")
    assert finance.cells[index] == Unreadable(
        "133", amount.words, UnreadableReason.REVIEWED_NULL, "null"
    )
    elsewhere = replace(null, box=Box(0.0, 0.0, 1.0, 1.0))
    stale = checked_with(doc, with_records(readings=(elsewhere,)))
    assert [f.code for f in stale.gate.findings] == ["unused_record"]


def test_a_null_reading_on_a_total_leaves_its_sums_unchecked_and_its_gate_passing() -> None:
    table = table_in(parsed_document(LAST))
    index = [column.name for column in table.columns].index("actual_total")
    root = table.row(RowKey.of(line="total_all_funds"))
    assert root is not None
    amount = root.cells[index]
    assert isinstance(amount, Amount)
    (ref,) = amount.words
    run = BY_EDITION[LAST]
    doc = document(run, run.grid)
    word = doc.page(ref.page).words[ref.index]
    null = ReviewedReading(
        "null",
        ref.doc_sha256,
        TABLE,
        ref.page,
        word.box,
        SourceKind.TEXT_LAYER,
        amount.text,
        None,
        "x",
    )
    checked = checked_with(doc, with_records(readings=(null,)))
    assert checked.gate.passed, render_text(checked.report, checked.gate)
    on_total = {
        (result.key.check_id, result.outcome)
        for result in checked.report.results
        if (result.total.row, result.total.column) == (root.key, "actual_total")
    }
    assert on_total == {
        ("all_funds_total", Outcome.MISSING_OPERAND),
        ("fund_split_actual", Outcome.MISSING_OPERAND),
    }


def test_every_record_of_the_scans_is_used_and_the_gates_of_all_26_scans_pass() -> None:
    checked = checked_of([parsed_document(run.edition) for run in SCAN_RUNS], repo())
    assert len(checked) == 26
    records = [
        record
        for file in repo().records.files
        if file.stem.startswith("qcmr_")
        for record in file.readings
        if record.table == TABLE
    ]
    kinds = Counter(type(record).__name__ for record in records)
    assert kinds == {"ReviewedReading": 408, "CorrectedReading": 10}
    findings = [finding for each in checked for finding in each.gate.findings]
    assert [finding.code for finding in findings if finding.code == "unused_record"] == []
    for each in checked:
        assert each.gate.passed, each.version.edition
        assert {finding.code for finding in each.gate.findings} == set(), each.version.edition


@cache
def checked_81() -> dict[str, CheckedEdition]:
    checked = check_all([parsed_document(run.edition) for run in ALL_RUNS], repo())
    return {each.version.edition.id(): each for each in checked if each.dataset == "qcmr_positions"}


EDITIONS_TO_FY2026 = (*FY2007, *(run.edition for run in ALL_RUNS_TO_FY2026))


def checked_80() -> dict[str, CheckedEdition]:
    return {edition: checked_81()[edition] for edition in EDITIONS_TO_FY2026}


def printed(operand: Operand) -> str:
    return operand.cell.value if operand.value is None else format(operand.value, "f")


TAF = RowKey.of(line="total_all_funds")
DA = RowKey.of(dept="phl_dept_district_attorney")
FY2008_Q2 = "qcmr:2007-12-31:none"
# QPOS-Q19 and fact 13: the old records' residuals that the new checks reproduce, each cell by
# its total and the failures it causes, as (check, residual, printed total, printed parts), where
# a sum over the departments gives its count of parts and their sum in place of the parts
TEN = {
    ("qcmr:2007-09-30:none", "adopted_total", 41): [
        ("all_funds_total", "-9", "29346", (52, "29355")),
        ("fund_split_adopted", "-9", "29346", ("23987", "5368")),
    ],
    ("qcmr:2007-09-30:none", "actual_total", 41): [
        ("all_funds_total", "-3", "27655", (52, "27658")),
        ("fund_split_actual", "-3", "27655", ("23076", "4582")),
    ],
    (FY2008_Q2, "adopted_total", 40): [
        ("all_funds_total", "-9", "29346", (53, "29355")),
        ("fund_split_adopted", "-9", "29346", ("23987", "5368")),
    ],
    (FY2008_Q2, "actual_total", 40): [
        ("all_funds_total", "-4", "27592", (53, "27596")),
        ("fund_split_actual", "-4", "27592", ("22982", "4614")),
    ],
    ("qcmr:2008-03-31:none", "adopted_total", 40): [
        ("all_funds_total", "-9", "29346", (53, "29355")),
        ("fund_split_adopted", "-9", "29346", ("23987", "5368")),
    ],
    ("qcmr:2008-03-31:none", "actual_total", 40): [
        ("all_funds_total", "-4", "27635", (53, "27639")),
        ("fund_split_actual", "-4", "27635", ("23013", "4626")),
    ],
    ("qcmr:2008-06-30:none", "adopted_total", 41): [
        ("all_funds_total", "-9", "29346", (53, "29355")),
        ("fund_split_adopted", "-9", "29346", ("23987", "5368")),
    ],
    ("qcmr:2008-06-30:none", "actual_total", 41): [
        ("all_funds_total", "-6", "27747", (53, "27753")),
        ("fund_split_actual", "-6", "27747", ("23111", "4642")),
    ],
    ("qcmr:2010-12-31:none", "actual_total", 35): [
        ("all_funds_total", "-134", "26423", (58, "26557")),
        ("fund_split_actual", "-134", "26423", ("21995", "4562")),
    ],
    ("qcmr:2011-03-31:none", "actual_total", 35): [
        ("all_funds_total", "-138", "26470", (58, "26608")),
        ("fund_split_actual", "-138", "26470", ("22029", "4579")),
    ],
}
# QPOS-Q19: the two old residuals of FY2008 Q2 that came of the old pipeline's misread of the
# scan, each cell with its corrected value and the record that gives it
TWO = {
    (DA, "prior_total"): ("535", "qcmr_2007_12_31_district_attorney_prior_total"),
    (TAF, "prior_total"): ("27652", "qcmr_2007_12_31_total_all_funds_prior_total"),
}


def parts_of(failure: Result) -> tuple[str, ...] | tuple[int, str]:
    if failure.key.check_id != "all_funds_total":
        return tuple(printed(part) for part in failure.parts)
    values = [part.value for part in failure.parts]
    return (len(values), format(sum(value for value in values if value is not None), "f"))


def test_ten_known_residual_cells_reproduce_and_two_of_fy2008_q2_are_named_as_misreads() -> None:
    checked = checked_81()
    for (edition, column, page), expected in TEN.items():
        each = checked[edition]
        covered = dict(each.gate.covered)
        at_cell = [
            failure
            for failure in each.report.failures()
            if (failure.total.row, failure.total.column) == (TAF, column)
        ]
        found = [
            (f.key.check_id, format(f.residual, "f"), printed(f.total), parts_of(f))
            for f in at_cell
        ]
        assert found == expected, (edition, column)
        assert {failure.total.page for failure in at_cell} == {page}, (edition, column)
        assert all(failure in covered for failure in at_cell), (edition, column)
    q2 = checked[FY2008_Q2]
    table = table_in(q2.parsed[0])
    columns = [each.name for each in table.columns]
    for (row, column), (value, reading) in TWO.items():
        assert [
            f for f in q2.report.failures() if (f.total.row, f.total.column) == (row, column)
        ] == []
        found = table.row(row)
        assert found is not None, row
        cell = found.cells[columns.index(column)]
        assert isinstance(cell, Amount), (row, column)
        assert (cell.printed, cell.reading, cell.review_id) == (
            Decimal(value),
            Reading.CORRECTED,
            reading,
        )
        sums = reads_of(q2, row, column)
        assert sums != [] and {r.outcome for r in sums} == {Outcome.PASS}, (row, column)


Q2_STEM = "qcmr_2007_12_31"
CPC = RowKey.of(dept="phl_dept_city_planning_commission")
HS = RowKey.of(dept="phl_dept_human_services")
MAYOR = RowKey.of(dept="phl_dept_mayors_office")
FOUR_SUMS = {
    (str(HS), "fund_split_actual"): ("1797", "1756", "41"),
    (str(MAYOR), "fund_split_actual"): ("57", "54", "3"),
    (str(CPC), "fund_split_adopted"): ("53", "49", "4"),
    (str(MAYOR), "variance"): ("10", "67", "57"),
}
OWNER_THREE = (
    ("city_planning_commission_adopted_total", 39, (499.72, 231.36, 508.07, 237.54), "63", "53"),
    ("human_services_actual_general", 39, (542.25, 402.24, 561.51, 409.85), "1,766", "1,756"),
    ("mayors_office_actual_total", 40, (660.08, 146.71, 668.79, 153.32), "67", "57"),
)
ZONING = RowKey.of(dept="phl_dept_l_and_i_zoning_board_of_adjustment")
PROCUREMENT = RowKey.of(dept="phl_dept_procurement")
# The table of the 40 cells of docs/plans/fy2008-q2-blank-cells.md, by row: each cell's column,
# page and box at ac6edfe, Textract's words, the value and the kind of record that gives it
FORTY = {
    RowKey.of(dept="phl_dept_atwater_kent_museum"): (
        ("adopted_total", 39, (504.05, 127.36, 508.36, 133.68), "5", "5", "reading"),
        ("actual_general", 39, (557.49, 127.18, 561.77, 133.42), "5", "5", "reading"),
    ),
    RowKey.of(dept="phl_dept_board_of_pensions"): (
        ("prior_other", 39, (282.55, 174.07, 291.11, 180.51), "65", "65", "reading"),
        ("prior_total", 39, (336.23, 174.19, 344.69, 180.60), "66", "65", "correction"),
    ),
    RowKey.of(dept="phl_dept_city_council"): (
        ("adopted_total", 39, (495.71, 221.91, 508.46, 228.36), "195", "195", "reading"),
    ),
    CPC: (
        ("prior_total", 39, (336.22, 231.31, 344.65, 237.68), "50", "50", "reading"),
        ("actual_total", 39, (661.61, 231.20, 669.39, 237.55), "51", "51", "reading"),
    ),
    DA: (
        ("prior_total", 39, (331.77, 278.26, 344.75, 284.57), "635", "535", "correction"),
        ("adopted_total", 39, (495.51, 278.27, 508.23, 284.82), "586", "586", "reading"),
    ),
    RowKey.of(dept="phl_dept_fairmount_park"): (
        ("prior_general", 39, (223.50, 306.59, 236.28, 313.13), "155", "155", "reading"),
    ),
    FINANCE: (("actual_general", 39, (548.86, 316.35, 561.65, 322.76), "159", "159", "reading"),),
    RowKey.of(dept="phl_dept_fire"): (
        ("prior_other", 39, (281.96, 325.79, 290.50, 332.09), "58", "58", "reading"),
        ("adopted_total", 39, (488.90, 326.03, 508.27, 333.31), "2,503", "2,503", "reading"),
    ),
    RowKey.of(dept="phl_dept_first_judicial_district"): (
        ("adopted_other", 39, (440.70, 354.69, 453.70, 361.24), "533", "533", "reading"),
    ),
    RowKey.of(dept="phl_dept_historical_commission"): (
        ("prior_total", 39, (339.53, 383.56, 343.98, 390.09), "6", "6", "reading"),
        ("actual_general", 39, (557.10, 383.54, 561.17, 389.99), "6", "6", "reading"),
    ),
    MAYOR: (
        ("prior_general", 40, (225.13, 145.11, 233.79, 151.75), "56", "56", "reading"),
        ("prior_total", 40, (333.72, 145.55, 342.24, 152.12), "59", "59", "reading"),
    ),
    RowKey.of(dept="phl_dept_mayors_office_of_community_empowerment_and_oppo"): (
        ("adopted_other", 40, (442.86, 155.48, 452.07, 162.07), "96", "95", "correction"),
        ("actual_total", 40, (656.20, 156.57, 668.76, 163.08), "157", "157", "reading"),
    ),
    RowKey.of(dept="phl_dept_office_of_behavioral_health_and_intellectual_dis"): (
        ("prior_general", 40, (225.03, 173.33, 233.87, 180.01), "35", "35", "reading"),
        ("prior_other", 40, (275.10, 173.45, 288.37, 180.05), "226", "226", "reading"),
        ("actual_total", 40, (655.76, 175.01, 668.93, 181.68), "255", "255", "reading"),
    ),
    RowKey.of(dept="phl_dept_office_of_homeless_services"): (
        ("prior_other", 40, (279.27, 182.86, 288.50, 189.30), "46", "46", "reading"),
    ),
    RowKey.of(dept="phl_dept_police"): (
        ("adopted_general", 40, (377.20, 211.14, 397.36, 218.56), "7,508", "7,508", "reading"),
    ),
    PROCUREMENT: (
        ("prior_general", 40, (225.15, 248.40, 233.81, 254.98), "54", "54", "reading"),
        ("prior_total", 40, (333.65, 248.72, 342.23, 255.36), "56", "56", "reading"),
        ("adopted_total", 40, (497.04, 249.43, 506.41, 256.08), "65", "65", "reading"),
    ),
    RowKey.of(dept="phl_dept_public_property"): (
        ("actual_general", 40, (547.10, 268.48, 559.85, 275.05), "158", "156", "correction"),
        ("actual_total", 40, (655.21, 269.11, 668.16, 275.76), "156", "156", "reading"),
    ),
    RowKey.of(dept="phl_dept_records"): (
        ("adopted_total", 40, (496.66, 277.52, 505.84, 284.20), "76", "76", "reading"),
    ),
    RowKey.of(dept="phl_dept_recreation"): (
        ("actual_total", 40, (654.68, 287.99, 668.06, 294.63), "486", "486", "reading"),
    ),
    RowKey.of(dept="phl_dept_revenue"): (
        ("actual_general", 40, (546.26, 306.28, 559.45, 312.94), "250", "250", "reading"),
    ),
    RowKey.of(dept="phl_dept_streets"): (
        ("actual_general", 40, (546.41, 325.20, 559.26, 331.95), "686", "586", "correction"),
        ("actual_total", 40, (654.70, 326.04, 667.60, 332.57), "586", "586", "reading"),
    ),
    ZONING: (("adopted_total", 40, (501.00, 353.38, 505.39, 359.95), "6", "5", "correction"),),
    TAF: (
        ("prior_general", 40, (209.35, 381.80, 233.07, 389.35), "23,050", "23,050", "reading"),
        ("prior_other", 40, (267.60, 382.15, 287.73, 389.29), "4,602", "4,602", "reading"),
        ("prior_total", 40, (317.84, 381.99, 341.61, 389.58), "27,662", "27,652", "correction"),
        ("adopted_other", 40, (430.92, 382.52, 450.38, 390.01), "5,368", "5,368", "reading"),
    ),
}


def q2_doc() -> Document:
    run = BY_EDITION[FY2008_Q2]
    return document(run, run_pages(run))


def q2_word(row: RowKey, column: str) -> Word:
    table = table_in(parsed_document(FY2008_Q2))
    found = table.row(row)
    assert found is not None, row
    cell = found.cells[[each.name for each in table.columns].index(column)]
    assert isinstance(cell, Amount), (row, column)
    (ref,) = cell.words
    return q2_doc().page(ref.page).words[ref.index]


def fix_of(word: Word, reading: str, id: str) -> CorrectedReading:
    sha = versions()[FY2008_Q2].sha256
    return CorrectedReading(
        id,
        sha,
        TABLE,
        word.ref.page,
        word.box,
        word.text,
        reading,
        "planted",
        "owner",
        date(2026, 12, 11),
    )


def planted_three() -> tuple[CorrectedReading, ...]:
    sha = versions()[FY2008_Q2].sha256
    return tuple(
        CorrectedReading(
            f"{Q2_STEM}_{name}",
            sha,
            TABLE,
            page,
            Box(*box),
            seen,
            read,
            "planted",
            "owner",
            date(2026, 12, 11),
        )
        for name, page, box, seen, read in OWNER_THREE
    )


def misread(doc: Document, word: Word, text: str) -> Document:
    pages = tuple(
        replace(
            page,
            words=tuple(replace(w, text=text) if w.ref == word.ref else w for w in page.words),
        )
        for page in doc.pages
    )
    return replace(doc, pages=pages)


def q2_checked(
    fixes: tuple[CellReading, ...],
    doc: Document | None = None,
    acks: tuple[Acknowledgment, ...] | None = None,
    edit: Callable[[Table], Table] | None = None,
) -> CheckedEdition:
    ids = {fix.id for fix in fixes}
    files = tuple(
        replace(file, readings=(*(r for r in file.readings if r.id not in ids), *fixes))
        if file.stem == Q2_STEM
        else file
        for file in repo().records.files
    )
    snapshot = replace(repo(), records=RepoRecords(files))
    if acks is not None:
        snapshot = replace(
            snapshot,
            acks=tuple(
                replace(file, acknowledgments=acks)
                if (file.dataset, file.stem) == ("qcmr_positions", Q2_STEM)
                else file
                for file in snapshot.acks
            ),
        )
    context = parse_context(job(FY2008_Q2), snapshot)
    parsed = run_parse_job(job(FY2008_Q2), q2_doc() if doc is None else doc, context)
    if edit is not None:
        parsed = with_table(parsed, edit(table_in(parsed)))
    (checked,) = checked_of([parsed], snapshot)
    return checked


def record_id(row: RowKey, column: str) -> str:
    ((_, name),) = row.parts
    return f"{Q2_STEM}_{name.removeprefix('phl_dept_')}_{column}"


def reading_of(id: str) -> CellReading:
    (file,) = [file for file in repo().records.files if file.stem == Q2_STEM]
    (found,) = [reading for reading in file.readings if reading.id == f"{Q2_STEM}_{id}"]
    return found


def unproven(checked: CheckedEdition) -> list[tuple[str, str, int | None, str]]:
    return [
        (f.code, f.subject, f.page, f.message.split(" the corrected")[0])
        for f in checked.gate.findings
    ]


def test_a_correction_that_no_result_reads_stops_its_edition(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real = entry(TABLE)

    def without_variance(era: str, period: Period) -> CheckSet:
        checks = real.checks_for(era, period)
        return replace(checks, checks=tuple(c for c in checks.checks if c.id != "variance"))

    monkeypatch.setattr(
        "datadesk.core.checks.run.entry",
        lambda name: replace(real, checks_for=without_variance) if name == TABLE else entry(name),
    )
    word = q2_word(RowKey.of(dept="phl_dept_recreation"), "over_under")
    assert word.text == "56"
    checked = q2_checked((*planted_three(), fix_of(word, "58", "recreation_fix")))
    assert not checked.gate.passed
    assert unproven(checked) == [
        ("unproven_correction", "27abb152:correction:recreation_fix", 40, "no passing check reads")
    ]


def test_a_correction_that_no_passing_check_reads_stops_its_edition() -> None:
    word = q2_word(RowKey.of(dept="phl_dept_records"), "over_under")
    assert word.text == "6"
    budget = reading_of("records_adopted_total")
    assert isinstance(budget, ReviewedReading)
    null = replace(budget, reading=None)
    checked = q2_checked((*planted_three(), null, fix_of(word, "5", "records_fix")))
    sums = {
        (result.key.check_id, result.outcome)
        for result in checked.report.results
        if (result.total.row, result.total.column)
        == (RowKey.of(dept="phl_dept_records"), "over_under")
    }
    assert sums == {("variance", Outcome.MISSING_OPERAND)}
    assert not checked.gate.passed
    assert unproven(checked) == [
        ("unproven_correction", "27abb152:correction:records_fix", 40, "no passing check reads")
    ]


def test_a_correction_in_a_pass_and_in_a_covered_fail_stops_its_edition() -> None:
    word = q2_word(TAF, "actual_total")
    assert word.text == "27,592"
    fix = fix_of(replace(word, text="27,692"), "27,592", "taf_fix")
    checked = q2_checked((*planted_three(), fix), misread(q2_doc(), word, "27,692"))
    outcomes = {
        (result.key.check_id, result.outcome)
        for result in checked.report.results
        if (TAF, "actual_total") in {(o.row, o.column) for o in (result.total, *result.parts)}
    }
    assert ("variance", Outcome.PASS) in outcomes
    assert ("fund_split_actual", Outcome.FAIL) in outcomes
    assert [ack for _, ack in checked.gate.covered] == [ACK_ID] * 4
    assert not checked.gate.passed
    assert unproven(checked) == [
        ("unproven_correction", "27abb152:correction:taf_fix", 40, "a failing check reads")
    ]


def test_a_correction_in_a_pass_and_in_a_covered_missing_total_stops_its_edition() -> None:
    fleet = RowKey.of(dept="phl_dept_fleet_management")
    word = q2_word(fleet, "actual_other")
    assert word.text == "68"
    fix = fix_of(replace(word, text="58"), "68", "fleet_fix")
    doc = misread(q2_doc(), word, "58")
    index = [column.name for column in table_in(parsed_document(FY2008_Q2)).columns].index(
        "actual_other"
    )

    def blank_total(table: Table) -> Table:
        rows = tuple(
            replace(row, cells=tuple(Blank() if i == index else c for i, c in enumerate(row.cells)))
            if row.key == TAF
            else row
            for row in table.rows
        )
        return replace(table, rows=rows)

    first = q2_checked((*planted_three(), fix), doc, (), blank_total)
    (missing,) = [r for r in first.report.failures() if r.outcome is Outcome.MISSING_TOTAL]
    assert (missing.key.check_id, missing.key.column) == ("all_funds_total", "actual_other")
    ack = Acknowledgment(
        "planted",
        AckKind.SOURCE_OMISSION,
        (ExpectedFailure.of(missing),),
        "planted",
        "owner",
        date(2026, 12, 11),
    )
    checked = q2_checked((*planted_three(), fix), doc, (ack,), blank_total)
    assert [result for result, _ in checked.gate.covered] == [missing]
    outcomes = {
        (result.key.check_id, result.outcome)
        for result in checked.report.results
        if (fleet, "actual_other") in {(o.row, o.column) for o in (result.total, *result.parts)}
    }
    assert outcomes == {
        ("fund_split_actual", Outcome.PASS),
        ("all_funds_total", Outcome.MISSING_TOTAL),
    }
    assert not checked.gate.passed
    assert unproven(checked) == [
        ("unproven_correction", "27abb152:correction:fleet_fix", 39, "a failing check reads")
    ]


def test_a_reviewed_amount_that_no_passing_check_reads_stops_nothing() -> None:
    commission = RowKey.of(dept="phl_dept_zoning_code_commission")
    nulls = []
    for id in ("zoning_code_commission_actual_general", "city_council_actual_other"):
        reading = reading_of(id)
        assert isinstance(reading, ReviewedReading)
        nulls.append(replace(reading, reading=None))
    checked = q2_checked((*planted_three(), *nulls))
    assert checked.gate.passed, render_text(checked.report, checked.gate)
    table = table_in(checked.parsed[0])
    found = table.row(commission)
    assert found is not None
    cell = found.cells[[column.name for column in table.columns].index("actual_other")]
    assert isinstance(cell, Amount)
    assert cell.reading is Reading.REVIEWED
    outcomes = {
        result.outcome
        for result in checked.report.results
        if (commission, "actual_other")
        in {(o.row, o.column) for o in (result.total, *result.parts)}
    }
    assert outcomes == {Outcome.MISSING_OPERAND}


def test_two_corrected_totals_that_only_one_sum_reads_do_not_prove_each_other() -> None:
    nulls = []
    for id in ("board_of_pensions_prior_other", "total_all_funds_prior_general"):
        reading = reading_of(id)
        assert isinstance(reading, ReviewedReading)
        nulls.append(replace(reading, reading=None))
    checked = q2_checked((*planted_three(), *nulls))
    assert not checked.gate.passed
    assert checked.gate.blocking == ()
    beside = "each check that proves it reads another corrected cell beside"
    assert unproven(checked) == [
        (
            "unproven_correction",
            "27abb152:correction:qcmr_2007_12_31_board_of_pensions_prior_total",
            39,
            beside,
        ),
        (
            "unproven_correction",
            "27abb152:correction:qcmr_2007_12_31_total_all_funds_prior_total",
            40,
            beside,
        ),
    ]


ACK_ID = "qcmr-positions-fy2008-q2-total-all-funds"
# Fact 8 of the plan: the corrected cells among the 53 rows of the two failing column sums
CORRECTED_PARTS = ((CPC, "adopted_total"), (ZONING, "adopted_total"), (MAYOR, "actual_total"))


def reads_of(edition: CheckedEdition, row: RowKey, column: str) -> list[Result]:
    return [
        result
        for result in edition.report.results
        if (row, column) in {(o.row, o.column) for o in (result.total, *result.parts)}
    ]


def test_a_corrected_part_of_a_covered_fail_passes_its_gate() -> None:
    edition = checked_81()[FY2008_Q2]
    assert edition.gate.passed, render_text(edition.report, edition.gate)
    covered = dict(edition.gate.covered)
    table = table_in(edition.parsed[0])
    columns = [column.name for column in table.columns]
    for row, column in CORRECTED_PARTS:
        found = table.row(row)
        assert found is not None, row
        cell = found.cells[columns.index(column)]
        assert isinstance(cell, Amount) and cell.reading is Reading.CORRECTED, (row, column)
        results = reads_of(edition, row, column)
        assert Outcome.PASS in {result.outcome for result in results}, (row, column)
        failing = [result for result in results if result.outcome is not Outcome.PASS]
        assert [
            (r.key.check_id, r.outcome, r.severity, r.total.row, covered.get(r)) for r in failing
        ] == [("all_funds_total", Outcome.FAIL, Severity.BLOCK, TAF, ACK_ID)], (row, column)
    assert [f for f in edition.report.findings if f.code == "unproven_correction"] == []


def test_a_corrected_part_of_an_open_fail_stops_its_edition() -> None:
    edition = q2_checked((), acks=())
    assert not edition.gate.passed
    assert edition.gate.covered == ()
    assert sorted((r.key.check_id, r.key.column) for r in edition.gate.blocking) == [
        ("all_funds_total", "actual_total"),
        ("all_funds_total", "adopted_total"),
        ("fund_split_actual", "actual_total"),
        ("fund_split_adopted", "adopted_total"),
    ]
    for row, column in CORRECTED_PARTS:
        failing = [r for r in reads_of(edition, row, column) if r.outcome is Outcome.FAIL]
        assert [(r.key.check_id, r.total.row, r in edition.gate.blocking) for r in failing] == [
            ("all_funds_total", TAF, True)
        ], (row, column)
    assert edition.gate.findings == ()


def test_a_corrected_part_of_a_covered_fail_that_no_pass_reads_stops_its_edition() -> None:
    word = q2_word(TAF, "actual_general")
    assert word.text == "22,982"
    fix = fix_of(replace(word, text="22,962"), "22,982", "taf_general_fix")
    revenue = reading_of("revenue_actual_general")
    assert isinstance(revenue, ReviewedReading)
    edition = q2_checked((replace(revenue, reading=None), fix), misread(q2_doc(), word, "22,962"))
    covered = dict(edition.gate.covered)
    assert {
        (result.key.check_id, result.outcome, result.severity, covered.get(result))
        for result in reads_of(edition, TAF, "actual_general")
    } == {
        ("all_funds_total", Outcome.MISSING_OPERAND, Severity.BLOCK, None),
        ("fund_split_actual", Outcome.FAIL, Severity.BLOCK, ACK_ID),
    }
    assert not edition.gate.passed
    assert unproven(edition) == [
        ("unproven_correction", "27abb152:correction:taf_general_fix", 40, "no passing check reads")
    ]


def test_a_corrected_part_of_a_warn_fail_passes_when_an_exact_pass_proves_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real = entry(TABLE)

    def warned(era: str, period: Period) -> CheckSet:
        checks = real.checks_for(era, period)
        return replace(
            checks,
            checks=tuple(
                replace(check, severity=Severity.WARN) if check.id == "all_funds_total" else check
                for check in checks.checks
            ),
        )

    monkeypatch.setattr(
        "datadesk.core.checks.run.entry",
        lambda name: replace(real, checks_for=warned) if name == TABLE else entry(name),
    )
    edition = q2_checked(())
    assert sorted(
        (r.key.check_id, r.key.column, r.severity, covered)
        for r, covered in edition.gate.covered
        if r.outcome is Outcome.FAIL
    ) == [
        ("all_funds_total", "actual_total", Severity.WARN, ACK_ID),
        ("all_funds_total", "adopted_total", Severity.WARN, ACK_ID),
        ("fund_split_actual", "actual_total", Severity.BLOCK, ACK_ID),
        ("fund_split_adopted", "adopted_total", Severity.BLOCK, ACK_ID),
    ]
    assert unproven(edition) == []
    assert edition.gate.passed
    for name, column, split in (
        ("city_planning_commission", "adopted_total", "fund_split_adopted"),
        ("l_and_i_zoning_board_of_adjustment", "adopted_total", "fund_split_adopted"),
        ("mayors_office", "actual_total", "fund_split_actual"),
    ):
        dept = RowKey.of(dept=f"phl_dept_{name}")
        reads = sorted(
            (r.key.check_id, r.key.column, r.outcome, r.severity, r.bound)
            for r in edition.report.results
            if (dept, column) in {(o.row, o.column) for o in (r.total, *r.parts)}
        )
        assert reads == [
            ("all_funds_total", column, Outcome.FAIL, Severity.WARN, 0),
            (split, column, Outcome.PASS, Severity.BLOCK, 0),
            ("variance", "over_under", Outcome.PASS, Severity.BLOCK, 0),
        ], name


# The checks with a PASS that reads each of the ten corrected cells
PASSING = {
    (RowKey.of(dept="phl_dept_board_of_pensions"), "prior_total"): [
        "all_funds_total",
        "fund_split_prior",
    ],
    (DA, "prior_total"): ["all_funds_total", "civilian_plus_uniform", "fund_split_prior"],
    (RowKey.of(dept="phl_dept_mayors_office_of_community_empowerment_and_oppo"), "adopted_other"): [
        "all_funds_total",
        "fund_split_adopted",
    ],
    (RowKey.of(dept="phl_dept_public_property"), "actual_general"): [
        "all_funds_total",
        "fund_split_actual",
    ],
    (RowKey.of(dept="phl_dept_streets"), "actual_general"): [
        "all_funds_total",
        "fund_split_actual",
    ],
    (ZONING, "adopted_total"): ["fund_split_adopted", "variance"],
    (TAF, "prior_total"): ["all_funds_total", "fund_split_prior"],
    (CPC, "adopted_total"): ["fund_split_adopted", "variance"],
    (HS, "actual_general"): ["all_funds_total", "fund_split_actual"],
    (MAYOR, "actual_total"): ["fund_split_actual", "variance"],
}


def test_the_ten_corrections_of_fy2008_q2_are_each_read_by_a_passing_check_and_are_the_total_of_no_failure() -> (  # noqa: E501
    None
):
    edition = checked_81()[FY2008_Q2]
    table = table_in(edition.parsed[0])
    columns = [column.name for column in table.columns]
    corrected = {
        (row.key, column): cell.review_id
        for row in table.rows
        for column, cell in zip(columns, row.cells, strict=True)
        if isinstance(cell, Amount) and cell.reading is Reading.CORRECTED
    }
    seven = [
        (row, column)
        for row, cells in FORTY.items()
        for column, *_, kind in cells
        if kind == "correction"
    ]
    three = [(CPC, "adopted_total"), (HS, "actual_general"), (MAYOR, "actual_total")]
    assert corrected == {(row, column): record_id(row, column) for row, column in (*seven, *three)}
    covered = dict(edition.gate.covered)
    passing = {}
    for row, column in corrected:
        reads = reads_of(edition, row, column)
        failing = [
            (r.key.check_id, r.outcome, r.severity, r.total.row, covered.get(r))
            for r in reads
            if r.outcome is not Outcome.PASS
        ]
        assert failing == (
            [("all_funds_total", Outcome.FAIL, Severity.BLOCK, TAF, ACK_ID)]
            if (row, column) in CORRECTED_PARTS
            else []
        ), (row, column)
        passing[(row, column)] = sorted(r.key.check_id for r in reads if r.outcome is Outcome.PASS)
    assert passing == PASSING
    assert [f for f in edition.report.findings if f.code == "unproven_correction"] == []


RECORDS_OF_FY2008_Q2 = REPO / "packages" / "datadesk" / "src" / "datadesk" / "data" / "records"
SUMS = {
    "city_planning_commission_adopted_total": "49 + 4 = 53",
    "human_services_actual_general": "1,797 - 41 = 1,756",
    "mayors_office_actual_total": "54 + 3 = 57",
}


def test_the_corrections_of_fy2008_q2_are_the_owner_s_ten() -> None:
    corrections = [
        record
        for file in repo().records.files
        if file.stem.startswith("qcmr_")
        for record in file.readings
        if record.table == TABLE and isinstance(record, CorrectedReading)
    ]
    sha = versions()[FY2008_Q2].sha256
    seven = [
        (record_id(row, column), sha, page, Box(*box), seen, value, "owner", date(2026, 12, 15))
        for row, cells in FORTY.items()
        for column, page, box, seen, value, kind in cells
        if kind == "correction"
    ]
    three = [
        (f"{Q2_STEM}_{name}", sha, page, Box(*box), seen, read, "owner", date(2026, 12, 11))
        for name, page, box, seen, read in OWNER_THREE
    ]
    assert [
        (r.id, r.doc_sha256, r.page, r.box, r.seen, r.reading, r.read_by, r.read_on)
        for r in corrections
    ] == [*seven, *three]
    (file,) = [file for file in repo().records.files if file.stem == Q2_STEM]
    p1 = [r for r in file.readings if r.table == TABLE]
    assert [r.id for r in p1 if isinstance(r, CorrectedReading)] == [r.id for r in corrections]
    for record in corrections[:7]:
        assert 'the owner answered "Yes, all four" on December 15, 2026' in record.reason
    for (name, *_), record in zip(OWNER_THREE, corrections[7:], strict=True):
        assert "I confirm they should be fives not sixes" in record.reason, name
        assert SUMS[name] in record.reason, name
    readings = [r for r in p1 if isinstance(r, ReviewedReading)]
    assert (len(readings), sum(r.reading is None for r in readings)) == (103, 0)


def test_the_forty_cells_of_fy2008_q2_take_the_values_of_the_plan() -> None:
    sha = versions()[FY2008_Q2].sha256
    (file,) = [file for file in repo().records.files if file.stem == Q2_STEM]
    p1 = [record for record in file.readings if record.table == TABLE]
    records = {record.id: record for record in p1}
    table = table_in(checked_81()[FY2008_Q2].parsed[0])
    columns = [column.name for column in table.columns]
    lines = [(row, *cell) for row, cells in FORTY.items() for cell in cells]
    assert (len(lines), sum(line[-1] == "correction" for line in lines)) == (40, 7)
    for row, column, page, box, seen, value, kind in lines:
        id = record_id(row, column)
        record = records[id]
        assert record == (
            ReviewedReading(
                id, sha, TABLE, page, Box(*box), SourceKind.OCR, seen, value, record.reason
            )
            if kind == "reading"
            else CorrectedReading(
                id,
                sha,
                TABLE,
                page,
                Box(*box),
                seen,
                value,
                record.reason,
                "owner",
                date(2026, 12, 15),
            )
        ), id
        found = table.row(row)
        assert found is not None, id
        cell = found.cells[columns.index(column)]
        assert isinstance(cell, Amount), id
        assert (cell.review_id, cell.text, cell.printed, cell.reading) == (
            id,
            seen,
            Decimal(value.replace(",", "")),
            Reading.REVIEWED if kind == "reading" else Reading.CORRECTED,
        ), id
    assert [r.id for r in p1 if isinstance(r, ReviewedReading) and r.reading is None] == []


NUMBER = r"(?<![\d,])-?\d(?:,?\d)*"
SPELLED = re.compile(
    rf"(?:{NUMBER} [+-] )+{NUMBER} = {NUMBER}|\d+ rows of its column add to {NUMBER}"
)
REPORTS = re.compile(
    r"The reports of September 30, 2007 \(page (\d+)\), March 31, 2008 \(page (\d+)\) and June"
    rf" 30, 2008 \(page (\d+)\) each print ({NUMBER})"
)
FY2008 = ("qcmr:2007-09-30:none", FY2008_Q2, "qcmr:2008-03-31:none", "qcmr:2008-06-30:none")
# Fact 4 of the plan: the six cells that the other three reports of FY2008 settle
SIX = {
    (row, column)
    for row in (MAYOR, PROCUREMENT, TAF)
    for column in ("prior_general", "prior_total")
}


def spelled(result: Result) -> str:
    total, *parts = (operand.value for operand in (result.total, *result.parts))
    assert total is not None and None not in parts, result.key
    if result.key.check_id == "all_funds_total":
        return f"{len(parts)} rows of its column add to {total:,}"
    sign = " - " if result.key.check_id == "variance" else " + "
    return f"{sign.join(f'{part:,}' for part in parts)} = {total:,}"


def cell_of(edition: CheckedEdition, row: RowKey, column: str) -> tuple[int, Cell]:
    table = table_in(edition.parsed[0])
    found = table.row(row)
    assert found is not None, (edition.version.edition, row)
    return found.page, found.cells[[each.name for each in table.columns].index(column)]


def test_each_reason_of_the_forty_spells_a_passing_sum_or_the_three_other_reports() -> None:
    checked = checked_81()
    edition = checked[FY2008_Q2]
    (file,) = [file for file in repo().records.files if file.stem == Q2_STEM]
    reasons = {record.id: record.reason for record in file.readings}
    others = [each for each in FY2008 if each != FY2008_Q2]
    for row, cells in FORTY.items():
        for column, *_ in cells:
            reason = reasons[record_id(row, column)]
            sums = {spelled(r) for r in reads_of(edition, row, column) if r.outcome is Outcome.PASS}
            found = SPELLED.findall(reason)
            assert found != [] and set(found) <= sums, (row, column, found, sums)
            reports = REPORTS.findall(reason)
            assert len(reports) == (1 if (row, column) in SIX else 0), (row, column)
            for *pages, figure in reports:
                elsewhere = [cell_of(checked[other], row, column) for other in others]
                assert [
                    (page, cell.text if isinstance(cell, Amount) else None)
                    for page, cell in elsewhere
                ] == [(int(page), figure) for page in pages], (row, column)


def test_the_four_reports_of_fy2008_agree_in_each_prior_year_and_adopted_cell_they_share() -> None:
    checked = checked_81()
    tables = [table_in(checked[edition].parsed[0]) for edition in FY2008]
    rows = set.intersection(*({row.key for row in table.rows} for table in tables))
    columns = [
        f"{period}_{fund}"
        for period in ("prior", "adopted")
        for fund in ("general", "other", "total")
    ]
    shared = [(row, column) for row in rows for column in columns]
    assert len(shared) == 354
    four = {
        (row, column): [cell_of(checked[edition], row, column)[1] for edition in FY2008]
        for row, column in shared
    }
    amounts = {
        key: {cell.printed for cell in cells if isinstance(cell, Amount)}
        for key, cells in four.items()
        if all(isinstance(cell, Amount) for cell in cells)
    }
    assert len(amounts) == 354
    assert [key for key, values in amounts.items() if len(values) != 1] == []
    forty = [
        (row, column) for row, cells in FORTY.items() for column, *_ in cells if column in columns
    ]
    assert len(forty) == 28
    for row, column in forty:
        for edition in FY2008:
            if edition == FY2008_Q2:
                continue
            _, cell = cell_of(checked[edition], row, column)
            assert isinstance(cell, Amount) and cell.reading is Reading.DIRECT, (
                edition,
                row,
                column,
            )
            outcomes = {r.outcome for r in reads_of(checked[edition], row, column)}
            assert Outcome.PASS in outcomes, (edition, row, column)


def test_the_rest_of_the_records_file_of_fy2008_q2_is_as_it_was() -> None:
    text = (RECORDS_OF_FY2008_Q2 / "qcmr" / f"{Q2_STEM}.toml").read_text(encoding="utf-8")
    forty = {record_id(row, column) for row, cells in FORTY.items() for column, *_ in cells}
    block = re.compile(r'\n\[\[(?:reading|correction)\]\]\nid = "(\w+)"\n(?:\w+ = .*\n)+')
    assert sum(found.group(1) in forty for found in block.finditer(text)) == 40
    rest = block.sub(lambda found: "" if found.group(1) in forty else found.group(0), text)
    p1 = f'\ntable = "{TABLE}"\n'
    others = re.compile(r"\n\[\[(?:note|reading|correction|untested|panel)\]\]\n(?:\w+ = .*\n)+")
    rest = others.sub(lambda found: found.group(0) if p1 in found.group(0) else "", rest)
    named = re.compile(r'(\n\[\[(?:note|reading|correction)\]\]\n(?:\w+ = .*\n)*?)table = ".*"\n')
    rest = named.sub(r"\1", rest)
    pages = re.compile(r"\n\[\[table_pages\]\]\n(?:\w+ = .*\n)+")
    assert sum(p1 not in found.group(0) for found in pages.finditer(rest)) == 6
    rest = pages.sub(lambda found: found.group(0) if p1 in found.group(0) else "", rest)
    assert sha256(rest.encode("utf-8")).hexdigest() == (
        "68a24f86bfb561ecd4e48628edc9bcfc222d991a24e6c92f5b969060dc8da321"
    )


def test_fy2008_q2_passes_its_gate_with_its_four_failures_acknowledged() -> None:
    edition = checked_81()[FY2008_Q2]
    assert edition.gate.passed, render_text(edition.report, edition.gate)
    held = {
        (str(result.key.row), result.key.check_id): (
            result.outcome,
            tuple(printed(o) for o in (result.total, *result.parts)),
        )
        for result in edition.report.results
        if result.key.row in {CPC, HS, MAYOR}
        and result.key.check_id in {"fund_split_adopted", "fund_split_actual", "variance"}
    }
    assert {key: held[key] for key in FOUR_SUMS} == {
        key: (Outcome.PASS, operands) for key, operands in FOUR_SUMS.items()
    }
    assert len(edition.report.results) == 279
    failures = edition.report.failures()
    assert {failure.total.row for failure in failures} == {TAF}
    assert sorted(
        (f.key.check_id, f.key.column, format(f.residual, "f"), printed(f.total), parts_of(f))
        for f in failures
    ) == [
        ("all_funds_total", "actual_total", "-4", "27592", (53, "27596")),
        ("all_funds_total", "adopted_total", "-9", "29346", (53, "29355")),
        ("fund_split_actual", "actual_total", "-4", "27592", ("22982", "4614")),
        ("fund_split_adopted", "adopted_total", "-9", "29346", ("23987", "5368")),
    ]
    covered = dict(edition.gate.covered)
    assert [covered.get(failure) for failure in failures] == [ACK_ID] * 4
    gate = edition.gate
    assert (gate.blocking, gate.findings, gate.unused, gate.mismatched) == ((), (), (), ())
    assert (gate.double_covered, gate.refused) == ((), ())
    table = table_in(edition.parsed[0])
    columns = [column.name for column in table.columns]
    passed = {
        (operand.row, operand.column)
        for result in edition.report.results
        if result.outcome is Outcome.PASS
        for operand in (result.total, *result.parts)
    }
    cells = [
        (row.key, column, cell)
        for row in table.rows
        for column, cell in zip(columns, row.cells, strict=True)
    ]
    assert len(cells) == 600
    assert [
        (row, column)
        for row, column, cell in cells
        if not isinstance(cell, Amount) or (row, column) not in passed
    ] == []


def test_the_gates_of_all_editions_but_the_four_of_fy2007_pass() -> None:
    checked = checked_81()
    assert list(checked) == [*FY2007, *sorted(run.edition for run in ALL_RUNS)]
    assert len(checked) == 81
    assert [e for e, each in checked.items() if not each.gate.passed] == list(FY2007)


def test_an_acknowledgment_whose_residual_no_failure_has_stops_its_edition() -> None:
    december, march = "qcmr:2010-12-31:none", "qcmr:2011-03-31:none"
    files = {file.stem: file for file in repo().acks if file.dataset == "qcmr_positions"}
    (ack,) = files["qcmr_2010_12_31"].acknowledgments
    total, split = ack.expects
    stale = replace(split, residual=Decimal(-135))
    passing = replace(
        split, key=replace(split.key, check_id="fund_split_prior", column="prior_total")
    )
    for changed, listed in ((stale, "mismatched"), (passing, "unused")):
        planted = replace(
            files["qcmr_2010_12_31"], acknowledgments=(replace(ack, expects=(total, changed)),)
        )
        acks = tuple(
            planted if (file.dataset, file.stem) == (planted.dataset, planted.stem) else file
            for file in repo().acks
        )
        checked = checked_of(
            [parsed_document(december), parsed_document(march)], replace(repo(), acks=acks)
        )
        first, second = checked
        assert [e for _, e, *_ in getattr(first.gate, listed)] == [changed], listed
        assert not first.gate.passed, listed
        assert second.gate.passed, listed


def test_a_check_set_that_matches_no_table_stops_its_edition(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real = entry(TABLE)

    def misnamed(era: str, period: Period) -> CheckSet:
        return replace(real.checks_for(era, period), table="qcmr_position")

    monkeypatch.setattr(
        "datadesk.core.checks.run.entry",
        lambda name: replace(real, checks_for=misnamed) if name == TABLE else entry(name),
    )
    parsed = parsed_document(LAST)
    (checked,) = checked_of([parsed], repo())
    sha8 = parsed.version.sha256[:8]
    assert checked.report.results == ()
    assert [(f.severity, f.code, f.subject) for f in checked.gate.findings] == [
        (Severity.BLOCK, "check_set_unmatched", f"{sha8}:qcmr_position")
    ]
    assert not checked.gate.passed


def test_a_hand_edited_cell_value_is_caught() -> None:
    parsed = parsed_document(LAST)
    table = table_in(parsed)
    columns = ERAS[0].columns
    assert verify_cell_provenance(table, parsed.doc, columns, (), 95.0) == ()
    cell = (table.id, FINANCE, "actual_total")
    row = table.row(FINANCE)
    assert row is not None
    other_file = versions()[FIRST].sha256
    for changed in (
        planted(table, cell),
        planted(table, cell, lambda _: Decimal(0)),
        in_another_file(table, cell, other_file),
    ):
        found = verify_cell_provenance(changed, parsed.doc, columns, (), 95.0)
        subject = f"{table.doc_sha256[:8]}:{TABLE}:{FINANCE}"
        assert [(f.severity, f.code, f.subject, f.page) for f in found] == [
            (Severity.BLOCK, "provenance_mismatch", subject, row.page)
        ]
        assert found[0].message.startswith("actual_total: ")
        (checked,) = checked_of([with_table(parsed, changed)], repo())
        assert not checked.gate.passed
        assert found[0] in checked.gate.findings


def test_no_edition_s_report_holds_another_edition_s_results() -> None:
    clean = parsed_document(FIRST)
    broken = parsed_document(LAST)
    changed = planted(table_in(broken), (table_in(broken).id, FINANCE, "actual_total"))
    checked = checked_of([with_table(broken, changed), clean], repo())
    assert [each.version for each in checked] == [clean.version, broken.version]
    for each in checked:
        sha = each.version.sha256
        assert {result.key.doc_sha256 for result in each.report.results} == {sha}
        assert all(finding.subject.startswith(sha[:8]) for finding in each.report.findings)
    first, last = checked
    assert render_text(first.report, first.gate) == (
        f"gate passed: results {len(first.report.results)}, failures 0, covered 0\n"
    )
    assert not last.gate.passed
    assert len(last.report.failures()) == 3


def test_a_coverage_finding_blocks_its_own_edition_and_no_other() -> None:
    clean = parsed_document(FIRST)
    blank = parsed_document(LAST)
    without = with_table(blank, blanked(table_in(blank), "over_under"))
    checked = checked_of([without, clean], repo())
    first, last = checked
    assert first.version == clean.version and first.gate.passed
    sha8 = blank.version.sha256[:8]
    assert [(f.code, f.subject) for f in last.gate.findings] == [
        ("check_all_missing", f"{sha8}:{TABLE}:variance")
    ]
    assert last.gate.blocking == ()
    assert not last.gate.passed


def test_an_unused_record_stops_its_own_edition_alone() -> None:
    first, last = parsed_document(FIRST), parsed_document(LAST)
    sha = first.version.sha256
    plan = WordSourcePlan("planted", sha, (), SourceKind.OCR, None, "planted for the test")
    records = RepoRecords((RecordsFile(first.version.edition.stem(), (plan,)),))
    planted = replace(repo(), records=records)
    assert [each.gate.passed for each in checked_of([first, last], repo())] == [True, True]
    checked = checked_of([first, last], planted)
    assert [each.version.edition.id() for each in checked] == [FIRST, LAST]
    assert [(f.severity, f.code, f.subject) for f in checked[0].gate.findings] == [
        (Severity.BLOCK, "unused_record", f"{sha[:8]}:planted")
    ]
    assert [each.gate.passed for each in checked] == [False, True]
    assert isinstance(first.result, Parsed)
    used = replace(first, result=replace(first.result, used=first.result.used | {"planted"}))
    assert [each.gate.passed for each in checked_of([used, last], planted)] == [True, True]


def test_a_scan_that_waits_for_one_envelope_stops_its_own_gate_alone() -> None:
    (scan,) = [v for v in repo().index.versions if v.edition.id() == "qcmr:2009-06-30:none"]
    records = records_for(repo().records, scan.sha256, scan.edition.period)
    pages = ocr_pages(records.of_tables(frozenset({TABLE})))
    assert [(page.number, page.turn) for page in pages] == [(34, Turn.QUARTER), (35, Turn.QUARTER)]
    archived = frozenset({pages[0].key})
    snapshot = ParseSnapshot(repo().index, repo().records, frozenset(), "tool", archived)
    waits = plan_parse(snapshot).waiting
    (waiting,) = [each for each in waits if each.version == scan and each.table == TABLE]
    checked = checked_of([parsed_document(FIRST), waiting, parsed_document(LAST)], repo())
    gates = {each.version.edition.id(): each.gate for each in checked}
    assert [(f.code, f.subject) for f in gates.pop(scan.edition.id()).findings] == [
        ("ocr_missing", f"{scan.sha256[:8]}:p35")
    ]
    assert [(edition, gate.passed) for edition, gate in gates.items()] == [
        (FIRST, True),
        (LAST, True),
    ]


def test_while_the_cash_and_o2_pages_wait_p1_passes_in_the_26_and_each_wait_names_its_pages() -> (
    None
):
    p1 = p1_pages(repo())
    unread = {versions()[edition].sha256 for edition in (MARCH, JUNE)}
    archived = frozenset(p.key for sha, pages in p1.items() if sha not in unread for p in pages)
    snapshot = ParseSnapshot(repo().index, repo().records, frozenset(), "tool", archived)
    waiting = [each for each in plan_parse(snapshot).waiting if each.version.sha256 in p1]
    parsed = [parsed_document(run.edition) for run in SCAN_RUNS]
    parsed += [read_as_the_run_does(edition, TABLE) for edition in PAGES_OF_2006]
    gates = {
        (each.dataset, each.version.edition.id()): each.gate
        for each in check_all([*parsed, *waiting], repo())
    }
    datasets = ("qcmr_positions", "qcmr_obligations", "qcmr_cash", "qcmr_personal_services")
    for edition, scan in SCAN_PAGES.items():
        sha8 = versions()[edition].sha256[:8]
        stopped = []
        if edition in PAGES_OF_2006:
            stopped = [
                ("no_grid_page", f"{sha8}:{TABLE}"),
                ("parse_failed", f"{sha8}:{TABLE}"),
                ("unused_record", f"{sha8}:{versions()[edition].edition.stem()}_p1"),
            ]
        elif edition in FY2007:
            stopped = [("ocr_missing", f"{sha8}:p{n}") for n in TABLE_PAGES[edition][TABLE]]
        found = {
            dataset: sorted((f.code, f.subject) for f in gates[dataset, edition].findings)
            for dataset in datasets
        }
        assert found == {
            "qcmr_positions": stopped,
            "qcmr_obligations": [
                ("ocr_missing", f"{sha8}:p{scan.o3 - 2}"),
                ("ocr_missing", f"{sha8}:p{scan.o3 - 1}"),
            ],
            "qcmr_cash": [
                *[("ocr_missing", f"{sha8}:p{scan.cash}")] * 4,
                ("ocr_missing", f"{sha8}:p{scan.cash + 1}"),
            ],
            "qcmr_personal_services": [
                ("ocr_missing", f"{sha8}:p{number}") for number in range(scan.o3, scan.o3_last + 1)
            ],
        }, edition
        assert gates["qcmr_positions", edition].passed is (edition not in FY2007), edition


def test_a_parse_that_failed_gives_a_gate_that_does_not_pass() -> None:
    doc = Document(versions()[LAST].sha256, ())
    failed = run_parse_job(job(LAST), doc, parse_context(job(LAST), repo()))
    assert isinstance(failed.result, Failed)
    (checked,) = checked_of([failed], repo())
    blocks = tuple(f for f in failed.result.findings if f.severity is Severity.BLOCK)
    assert blocks != ()
    (parse_failed,) = [f for f in checked.gate.findings if f.code == "parse_failed"]
    assert parse_failed.subject == f"{doc.sha256[:8]}:{TABLE}"
    assert checked.gate.findings == tuple(sorted((*blocks, parse_failed)))
    assert checked.report.results == ()
    assert not checked.gate.passed


def test_an_edition_whose_parse_gives_no_table_does_not_pass() -> None:
    parsed = parsed_document(LAST)
    empty = replace(parsed, result=Parsed((), (), (), frozenset()))
    (checked,) = checked_of([empty], repo())
    assert checked.report.results == ()
    sha8 = parsed.version.sha256[:8]
    assert [(f.severity, f.code, f.subject) for f in checked.gate.findings] == [
        (Severity.BLOCK, "no_table", f"{sha8}:{TABLE}")
    ]
    assert not checked.gate.passed


def test_a_wrong_sha_stops_run_parse_job() -> None:
    run = BY_EDITION[DECEMBER_2022]
    december = document(run, run_pages(run))
    for job_of, context_of in (
        (DECEMBER_2022, SEPTEMBER_2022),
        (SEPTEMBER_2022, SEPTEMBER_2022),
        (SEPTEMBER_2022, DECEMBER_2022),
    ):
        with pytest.raises(ValueError, match=december.sha256[:8]):
            run_parse_job(job(job_of), december, parse_context(job(context_of), repo()))


def test_a_parsed_table_refuses_the_cut_of_another_report() -> None:
    september = parsed_document(SEPTEMBER_2022).result
    december = parsed_document(DECEMBER_2022).result
    assert isinstance(september, Parsed) and isinstance(december, Parsed)
    with pytest.raises(ValueError, match=december.tables[0].doc_sha256[:8]):
        replace(september, cuts=december.cuts)


def test_a_parsed_document_refuses_parts_of_another_file_or_table() -> None:
    september = parsed_document(SEPTEMBER_2022)
    december = parsed_document(DECEMBER_2022)
    with pytest.raises(ValueError, match=december.version.sha256[:8]):
        replace(september, doc=december.doc)
    with pytest.raises(ValueError, match=december.version.sha256[:8]):
        replace(september, result=december.result)
    with pytest.raises(ValueError, match="qcmr_cash"):
        replace(september, table="qcmr_cash")


def test_a_subtotal_one_off_in_over_under_fails_its_children_sum() -> None:
    table = table_of(LAST)
    parent = RowKey.of(dept="phl_dept_district_attorney")
    children = [
        RowKey.of(breakdown=part, dept="phl_dept_district_attorney")
        for part in ("civilian", "uniform")
    ]
    index = [column.name for column in table.columns].index("over_under")
    printed = []
    for key in (parent, *children):
        row = table.row(key)
        assert row is not None, key
        cell = row.cells[index]
        assert isinstance(cell, Amount), key
        printed.append(cell.printed)
    assert printed == [84, 44, 40]
    checks = [checks_for("p1_ten_columns", context(LAST).period)]
    raised = run_checks([planted(table, (table.id, parent, "over_under"))], checks)
    key = FailureKey(table.doc_sha256, "civilian_plus_uniform", table.id, parent, "over_under")
    (result,) = [result for result in raised.results if result.key == key]
    assert (result.outcome, result.residual) == (Outcome.FAIL, 1)


def test_a_cells_equal_that_takes_the_id_of_a_positions_check_is_refused() -> None:
    checks = checks_for("p1_ten_columns", context(LAST).period)
    p1 = TableId(TABLE)
    cells = CellsEqual(
        "fund_split_actual",
        (CellSel(p1, FINANCE, "actual_total"),),
        (CellSel(p1, FINANCE, "actual_general"), CellSel(p1, FINANCE, "actual_other")),
    )
    with pytest.raises(ValueError, match="qcmr_positions: duplicate check id"):
        checks.add(cells)
    with pytest.raises(ValueError, match="fund_split_actual is a check of qcmr_positions"):
        run_checks([table_of(LAST)], [checks, declare("cross", EXACT).add(cells)])


def test_a_passing_cells_equal_never_hides_a_variance_that_misses_every_total() -> None:
    table = blanked(table_of(LAST), "over_under")
    p1 = TableId(TABLE)
    cells = CellsEqual(
        "variance",
        (CellSel(p1, FINANCE, "adopted_total"),),
        (CellSel(p1, FINANCE, "adopted_general"), CellSel(p1, FINANCE, "adopted_other")),
    )
    positions = checks_for("p1_ten_columns", context(LAST).period)
    alone = [r for check in positions.checks for r in evaluate(check, [table])]
    with_cells = [*alone, *evaluate(cells, [table])]
    assert [r.outcome for r in with_cells[len(alone) :]] == [Outcome.PASS]
    missing = [(f.code, f.subject) for f in check_coverage([table], [positions], alone)]
    assert missing == [("check_all_missing", f"{table.doc_sha256[:8]}:{TABLE}:variance")]
    cross = declare("cross", EXACT).add(cells)
    assert [
        (f.code, f.subject) for f in check_coverage([table], [positions, cross], with_cells)
    ] == (missing)


def test_two_copies_of_the_positions_checks_over_two_fund_instances_are_refused() -> None:
    table = table_of(LAST)
    funds = [replace(table, id=TableId(TABLE, (("fund", fund),))) for fund in ("general", "other")]
    checks = checks_for("p1_ten_columns", context(LAST).period)
    with pytest.raises(ValueError, match="two check sets name the table qcmr_positions"):
        run_checks(funds, [checks, checks])
    keys = [result.key for result in run_checks(funds, [checks]).results]
    assert len(keys) == len(set(keys)) == 2 * len(expected_instances(table))

from collections import Counter
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from re import fullmatch

import pytest
from packages.datadesk.tests.fixtures.cash import RUNS, RUNS_TO_FY2026
from packages.datadesk.tests.fixtures.scans import RUNS as SCANS
from tests.test_qcmr_cash import (
    BY_EDITION,
    DATASET,
    FY2010_Q4,
    SCAN_BY_EDITION,
    TABLES,
    UNDER_OVER_WITHHELD,
    checked_51,
    checked_of,
    context,
    job,
    pages_of,
    parsed_document,
    scan_document,
    scan_table,
    table_of,
)
from tests.test_qcmr_obligations import edition_of, repo
from tests.test_registry_data import versions

from checkedtables import suggest
from checkedtables.cells import Amount, Reading, Unreadable
from checkedtables.checks.dsl import (
    CellsEqual,
    Check,
    CheckSet,
    ChildrenSum,
    ColumnSum,
    Has,
    Keys,
    Kinds,
    PerOperand,
    Plus,
    PlusIfPrinted,
    RowSum,
    Term,
    declare,
)
from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.checks.report import render_text
from checkedtables.kinds import UnreadableReason
from checkedtables.lines import group_lines
from checkedtables.records import CorrectedReading, correction_keeps_digits
from checkedtables.suggest import Suggestion, suggest_checks
from checkedtables.table import Additivity, Row, RowKey, RowKind, Severity, Table
from checkedtables.words import Document, Word
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument
from datadesk.core.domain import Period
from datadesk.core.parse_plan import run_parse_job
from datadesk.core.records import RepoRecords
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_cash import (
    BALANCES,
    CLOSING_IS_GENERAL,
    EXPENSE,
    LIFECYCLE,
    MONTH_COLUMNS,
    REVENUE,
)

TOTAL_CURRENT_REVENUE = RowKey.of(grid="revenue", line="total_current_revenue")
REAL_ESTATE_TAX = RowKey.of(grid="revenue", line="real_estate_tax")
SALES_TAX = RowKey.of(grid="revenue", line="sales_tax")
ESTIMATE = "estimate_adds_total_and_accruals"
LINES = "lines_add_up"
BUDGET = "budget_adds_total_and_accruals"
# Fact 8 of docs/plans/step-08.md: the 33 sums that page 1 of ten text editions misses, all on
# Total Current Revenue. FY2025 Q2 prints the gross wage line and not the City's net line.
FAILURES = {
    ("2014-09-30", ESTIMATE, "estimate", Decimal("10.3")),
    ("2014-09-30", LINES, "accrued", Decimal("-9.7")),
    ("2014-09-30", LINES, "estimate", Decimal("0.6")),
    ("2014-12-31", ESTIMATE, "estimate", Decimal("9.7")),
    ("2014-12-31", LINES, "accrued", Decimal("-9.7")),
    ("2015-03-31", ESTIMATE, "estimate", Decimal("19.0")),
    ("2015-03-31", LINES, "accrued", Decimal("-19.1")),
    ("2015-06-30", ESTIMATE, "estimate", Decimal("-3.5")),
    ("2015-06-30", LINES, "accrued", Decimal("3.6")),
    ("2015-12-31", ESTIMATE, "estimate", Decimal("14.1")),
    ("2015-12-31", LINES, "accrued", Decimal("-14.2")),
    ("2016-03-31", ESTIMATE, "estimate", Decimal("-40.4")),
    ("2016-03-31", LINES, "accrued", Decimal("40.4")),
    ("2016-06-30", ESTIMATE, "estimate", Decimal("-45.3")),
    ("2016-06-30", LINES, "accrued", Decimal("45.4")),
    ("2017-12-31", ESTIMATE, "estimate", Decimal("-20.3")),
    ("2017-12-31", LINES, "not_accrued", Decimal("20.3")),
    ("2018-03-31", ESTIMATE, "estimate", Decimal("-28.9")),
    ("2018-03-31", LINES, "not_accrued", Decimal("28.9")),
    ("2024-12-31", LINES, "m01", Decimal("178.9")),
    ("2024-12-31", LINES, "m02", Decimal("132.0")),
    ("2024-12-31", LINES, "m03", Decimal("146.4")),
    ("2024-12-31", LINES, "m04", Decimal("193.3")),
    ("2024-12-31", LINES, "m05", Decimal("143.6")),
    ("2024-12-31", LINES, "m06", Decimal("155.1")),
    ("2024-12-31", LINES, "m07", Decimal("201.6")),
    ("2024-12-31", LINES, "m08", Decimal("152.4")),
    ("2024-12-31", LINES, "m09", Decimal("170.9")),
    ("2024-12-31", LINES, "m10", Decimal("202.4")),
    ("2024-12-31", LINES, "m11", Decimal("156.7")),
    ("2024-12-31", LINES, "m12", Decimal("142.2")),
    ("2024-12-31", LINES, "total", Decimal("1975.4")),
    ("2024-12-31", LINES, "estimate", Decimal("1975.5")),
}
ACKNOWLEDGED = {
    "2014-09-30": 3,
    "2014-12-31": 2,
    "2015-03-31": 2,
    "2015-06-30": 2,
    "2015-12-31": 2,
    "2016-03-31": 2,
    "2016-06-30": 2,
    "2017-12-31": 2,
    "2018-03-31": 2,
    "2024-12-31": 14,
}
TEXT_STEMS = {f"qcmr_{run.edition.split(':')[1].replace('-', '_')}" for run in RUNS}
# S8-G drew each failing sum of the scans' cash pages at 300 dpi on December 18, 2026, and S8-H2
# the ten of FY2010 Q4's revenue grid at 200 dpi a day later. In each the printed figures
# disagree, and each acknowledgment's reason says what the crop prints.
SCAN_ACKNOWLEDGED = {
    "2007-12-31": 4,
    "2008-03-31": 1,
    "2008-12-31": 5,
    "2009-09-30": 2,
    "2009-12-31": 1,
    "2010-03-31": 1,
    "2010-06-30": 22,
    "2011-06-30": 9,
    "2012-06-30": 2,
    "2013-03-31": 1,
}
# On page 70 of FY2010 Q4, Under (Over) prints the sign opposite to its caption on most lines,
# and Business Privilege Tax and Sales Tax fit neither sign. Decision 47 leaves the column out of
# the release, and the cells are still checked (decision 23), so ten sums of the revenue grid
# fail, each covered by the acknowledgment of its line.
UNDER_OVER_SUMS = {
    RowKey.of(grid="revenue", line=line): f"qcmr-cash-fy2010-q4-{line.replace('_', '-')}-budget"
    for line in (
        "real_estate_tax",
        "wage_earnings_net_profits",
        "realty_transfer_tax",
        "sales_tax",
        "business_income_receipts_tax",
        "other_taxes",
        "locally_generated_non_tax",
        "other_governments",
        "pica_other_governments",
        "total_current_revenue",
    )
}


def test_every_text_edition_misses_only_the_33_sums_of_fact_8() -> None:
    outcomes: Counter[Outcome] = Counter()
    failures = set()
    for run in RUNS:
        end = run.edition.split(":")[1]
        for table in TABLES:
            built = table_of(run.edition, table)
            checks = entry(table).checks_for(built.era, context(run.edition, table).period)
            report = run_checks([built], [checks])
            assert report.findings == (), (run.edition, table)
            keys = [result.key for result in report.results]
            assert len(keys) == len(set(keys)), (run.edition, table)
            for result in report.results:
                outcomes[result.outcome] += 1
                key = (end, result.key.check_id, result.key.row, result.key.column)
                match result.outcome:
                    case Outcome.FAIL:
                        assert result.key.row == TOTAL_CURRENT_REVENUE, key
                        failures.add((end, result.key.check_id, result.key.column, result.residual))
                    case _:
                        assert result.outcome is Outcome.PASS, (key, result.outcome)
    assert failures == FAILURES
    assert outcomes == {Outcome.PASS: 8_527, Outcome.FAIL: 33}


def test_the_gates_of_the_51_text_editions_pass_with_the_33_acknowledgments() -> None:
    each = checked_51()
    assert list(each) == [run.edition for run in RUNS]
    for edition, result in each.items():
        assert result.gate.passed, render_text(result.report, result.gate)
        assert result.report.findings == (), edition
        assert {document.table for document in result.parsed} == set(TABLES), edition
    covered = {
        edition.split(":")[1]: len(result.gate.covered)
        for edition, result in each.items()
        if result.gate.covered
    }
    assert covered == ACKNOWLEDGED
    files = {
        file.stem: file
        for file in repo().acks
        if file.dataset == DATASET and file.stem in TEXT_STEMS
    }
    assert {stem[5:].replace("_", "-"): len(f.acknowledgments) for stem, f in files.items()} == (
        ACKNOWLEDGED
    )


def test_taking_away_one_acknowledgment_stops_its_edition_and_no_other() -> None:
    editions = [edition_of(end) for end in ACKNOWLEDGED]
    documents = [parsed_document(edition, table) for edition in editions for table in TABLES]
    files = [file for file in repo().acks if file.dataset == DATASET and file.stem in TEXT_STEMS]
    taken = 0
    for file in files:
        for ack in file.acknowledgments:
            fewer = replace(
                file, acknowledgments=tuple(a for a in file.acknowledgments if a is not ack)
            )
            acks = tuple(fewer if other is file else other for other in repo().acks)
            each = checked_of(documents, replace(repo(), acks=acks))
            stopped = [edition for edition, result in each.items() if not result.gate.passed]
            assert stopped == [f"qcmr:{file.stem[5:].replace('_', '-')}:none"], ack.id
            taken += 1
    assert taken == 33


def test_the_scans_of_the_cash_pages_stop_unparsed_until_their_pages_are_read() -> None:
    spec = repo().catalog.dataset(DATASET)
    assert (spec.tables, spec.withheld) == (TABLES, (UNDER_OVER_WITHHELD,))
    every = [each for each in checked_51_and_scans() if each.dataset == DATASET]
    scans = [each for each in every if not each.parsed]
    assert len(scans) == 30
    assert {each.version.edition.period.end.isoformat() for each in scans} == {
        version.edition.period.end.isoformat()
        for version in repo().index.versions
        if version.edition.series == "qcmr" and version.edition.id() not in BY_EDITION
    }
    for each in scans:
        sha8 = each.version.sha256[:8]
        assert [(f.severity, f.code, f.subject) for f in each.gate.findings] == [
            (Severity.BLOCK, "not_parsed", f"{sha8}:{table}") for table in sorted(TABLES)
        ]


@cache
def checked_scans() -> dict[str, CheckedEdition]:
    return checked_of(
        [
            run_parse_job(job(run.edition, t), scan_document(run), context(run.edition, t))
            for run in SCANS
            for t in TABLES
        ]
    )


def test_the_cash_scans_pass_with_their_acks() -> None:
    each = {edition.split(":")[1]: result for edition, result in checked_scans().items()}
    assert len(each) == 26
    covered = {end: len(result.gate.covered) for end, result in each.items() if result.gate.covered}
    assert covered == SCAN_ACKNOWLEDGED
    for end, result in each.items():
        gate = result.gate
        assert (gate.unused, gate.mismatched, gate.double_covered) == ((),) * 3, end
        assert [f.subject for f in gate.findings if f.code == "unused_record"] == [], end
    blocking = {
        (end, failure.key.check_id, failure.key.row)
        for end, result in each.items()
        for failure in result.gate.blocking
    }
    assert blocking == set()
    assert [end for end, result in each.items() if not result.gate.passed] == []
    revenue = {
        (failure.key.check_id, failure.key.row, failure.key.column, ack)
        for failure, ack in each["2010-06-30"].gate.covered
        if failure.key.table.name == REVENUE
    }
    assert revenue == {(BUDGET, row, "budget", ack) for row, ack in UNDER_OVER_SUMS.items()}
    files = {file.stem for file in repo().acks if file.dataset == DATASET} - TEXT_STEMS
    of_fy2007 = "qcmr_2007_03_31"  # tests/test_panel_sums.py holds it.
    assert files == {f"qcmr_{end.replace('-', '_')}" for end in SCAN_ACKNOWLEDGED} | {of_fy2007}


EDITIONS = (*BY_EDITION, *SCAN_BY_EDITION)
PUBLISHED_74 = tuple(
    edition
    for edition in (*(run.edition for run in RUNS_TO_FY2026), *SCAN_BY_EDITION)
    if edition.split(":")[1] not in {"2007-09-30", "2007-12-31"}
)
OF_CHILDREN = {
    REVENUE: ChildrenSum("receipts_add_up", Kinds((RowKind.TOTAL,)), (*MONTH_COLUMNS, "total")),
    EXPENSE: ChildrenSum(
        "disbursements_add_up", Kinds((RowKind.TOTAL,)), (*MONTH_COLUMNS, "total")
    ),
}


# What `other_results` gives on the code of a8c99ea, the commit this pull request starts from.
OTHER_RESULTS = {
    ("budget_adds_total_and_accruals", Outcome.FAIL): 30,
    ("budget_adds_total_and_accruals", Outcome.PASS): 212,
    ("carried_adds_appropriation_and_prior_year", Outcome.PASS): 20,
    ("classes_add_up", Outcome.FAIL): 1,
    ("classes_add_up", Outcome.PASS): 1_193,
    ("closing_balance_adds_up", Outcome.PASS): 898,
    ("closing_is_general", Outcome.FAIL): 3,
    ("closing_is_general", Outcome.PASS): 885,
    ("estimate_adds_total_and_accruals", Outcome.FAIL): 19,
    ("estimate_adds_total_and_accruals", Outcome.PASS): 1_440,
    ("funds_add_up", Outcome.PASS): 2_664,
    ("lines_add_up", Outcome.FAIL): 26,
    ("lines_add_up", Outcome.PASS): 1_134,
    ("months_add_to_total", Outcome.FAIL): 1,
    ("months_add_to_total", Outcome.MISSING_OPERAND): 34,
    ("months_add_to_total", Outcome.PASS): 2_082,
    ("opens_at_last_close", Outcome.PASS): 814,
    ("year_closes_in_june", Outcome.PASS): 10,
    ("year_opens_in_july", Outcome.PASS): 10,
}
OTHER_RESULTS_SHA256 = "67aa667aea89589577c42d1f84b854bfabc9e02aed2a3ee0a235d56c0acb8fcb"


def cash_table(edition: str, table: str) -> Table:
    return (scan_table if edition in SCAN_BY_EDITION else table_of)(edition, table)


def cash_checks(edition: str, table: str) -> CheckSet:
    era = cash_table(edition, table).era
    return entry(table).checks_for(era, context(edition, table).period)


def total_check(edition: str, table: str) -> ColumnSum:
    (check,) = (c for c in cash_checks(edition, table).checks if c.id == OF_CHILDREN[table].id)
    assert isinstance(check, ColumnSum), check
    return check


def results_of(built: Table, checks: CheckSet) -> list[Result]:
    report = run_checks([built], [checks])
    return [r for r in report.results if r.key.check_id == OF_CHILDREN[built.id.name].id]


def with_unread(built: Table, line: Row) -> Table:
    cell = Unreadable("7.o", line.label_words, UnreadableReason.NOT_A_NUMBER)
    unread = replace(line, cells=(cell,) * len(line.cells))
    return replace(built, rows=tuple(unread if row is line else row for row in built.rows))


def rows_named(term: Term, built: Table) -> list[Row]:
    assert isinstance(term.rows, Keys), term
    return [row for row in built.rows if row.key in term.rows.keys]


def test_the_parts_of_the_two_totals_are_the_table_s_own_children() -> None:
    assert len(EDITIONS) == 77
    for edition in EDITIONS:
        for table in OF_CHILDREN:
            built = cash_table(edition, table)
            check = total_check(edition, table)
            named = [row for term in check.terms for row in rows_named(term, built)]
            summed = {Additivity.ADDITIVE, Additivity.COMPONENT}
            assert [row.key for row in named] == [
                row.key for row in built.children(check.total) if row.additivity in summed
            ], (edition, table)


def test_a_total_waits_for_a_line_no_reader_could_read() -> None:
    hidden: Counter[str] = Counter()
    for edition in EDITIONS:
        for table in OF_CHILDREN:
            built = cash_table(edition, table)
            check = total_check(edition, table)
            checks = replace(cash_checks(edition, table), checks=(check,))
            lines = [row for term in check.terms for row in rows_named(term, built)]
            columns = [column.name for column in built.columns]
            unread = {
                column
                for row in lines
                for column, cell in zip(columns, row.cells, strict=True)
                if isinstance(cell, Unreadable)
            }
            for result in results_of(built, checks):
                if result.key.column in unread:
                    assert result.outcome is Outcome.MISSING_OPERAND, (edition, result.key)
            waits = dict.fromkeys(check.columns, Outcome.MISSING_OPERAND)
            assert len(waits) == 13, (edition, check.id)
            for line in lines:
                results = results_of(with_unread(built, line), checks)
                outcomes = {r.key.column: r.outcome for r in results}
                assert outcomes == waits, (edition, line.key)
                hidden[check.id] += 1
    assert hidden == {"disbursements_add_up": 233, "receipts_add_up": 194}


def test_the_two_totals_run_where_a_line_prints_nothing() -> None:
    outcomes: Counter[tuple[str, Outcome]] = Counter()
    gained = set()
    for edition in PUBLISHED_74:
        for table, of_children in OF_CHILDREN.items():
            built = cash_table(edition, table)
            before = results_of(built, declare(table, PER_NUMBER).add(of_children))
            after = {r.key: r for r in results_of(built, cash_checks(edition, table))}
            assert [result.key for result in before] == list(after), (edition, table)
            for old in before:
                new = after[old.key]
                outcomes[of_children.id, old.outcome] += 1
                if old.outcome is Outcome.PASS:
                    assert new == old, (edition, old.key)
                    continue
                gained.add(edition.split(":")[1])
                assert (old.outcome, new.outcome) == (Outcome.MISSING_OPERAND, Outcome.PASS)
                assert (new.total, new.severity) == (old.total, old.severity), (edition, old.key)
                assert new.parts == tuple(p for p in old.parts if p.value is not None)
    assert len(PUBLISHED_74) == 74
    assert outcomes == {
        ("disbursements_add_up", Outcome.PASS): 948,
        ("disbursements_add_up", Outcome.MISSING_OPERAND): 14,
        ("receipts_add_up", Outcome.PASS): 842,
        ("receipts_add_up", Outcome.MISSING_OPERAND): 120,
    }
    assert sorted(gained) == [
        "2008-03-31",
        "2008-06-30",
        "2008-09-30",
        "2008-12-31",
        "2009-03-31",
        "2009-06-30",
        "2009-09-30",
        "2009-12-31",
        "2010-03-31",
        "2010-06-30",
    ]


def text_of(result: Result) -> str:
    key = result.key
    instance = (key.doc_sha256, key.check_id, key.table, key.row, key.column)
    found = (result.outcome, result.severity, result.residual, result.bound)
    operands = (
        (each.table, each.row, each.column, each.page, each.value, each.cell, each.evidence)
        for each in (result.total, *result.parts)
    )
    fields = (*instance, *found, *(field for operand in operands for field in operand))
    return "\t".join(str(field) for field in fields) + "\n"


def other_results() -> tuple[Counter[tuple[str, Outcome]], str]:
    totals = {check.id for check in OF_CHILDREN.values()}
    checked = {**checked_51(), **checked_scans()}
    others = [
        result
        for edition in PUBLISHED_74
        for result in checked[edition].report.results
        if result.key.check_id not in totals
    ]
    counts = Counter((result.key.check_id, result.outcome) for result in others)
    return counts, sha256("".join(text_of(result) for result in others).encode()).hexdigest()


def test_no_other_result_of_a_published_edition_changes() -> None:
    counts, digest = other_results()
    assert counts == OTHER_RESULTS
    assert digest == OTHER_RESULTS_SHA256


def test_no_part_that_adds_if_printed_is_unreadable_in_a_published_edition() -> None:
    terms = 0
    for edition in PUBLISHED_74:
        for table in TABLES:
            built = cash_table(edition, table)
            for check in cash_checks(edition, table).checks:
                for term in check.terms if isinstance(check, ColumnSum) else ():
                    if not isinstance(term, PlusIfPrinted):
                        continue
                    assert isinstance(check, ColumnSum)
                    terms += 1
                    unread = [
                        (row.key, column.name)
                        for row in rows_named(term, built)
                        for column, cell in zip(built.columns, row.cells, strict=True)
                        if column.name in check.columns and isinstance(cell, Unreadable)
                    ]
                    assert unread == [], (edition, check.id)
    assert terms == 3 * len(PUBLISHED_74)


def fy2010_q4_documents() -> list[ParsedDocument]:
    run = SCAN_BY_EDITION[FY2010_Q4]
    return [
        run_parse_job(job(FY2010_Q4, t), scan_document(run), context(FY2010_Q4, t)) for t in TABLES
    ]


def test_taking_away_one_under_over_acknowledgment_stops_fy2010_q4() -> None:
    documents = fy2010_q4_documents()
    (file,) = (f for f in repo().acks if f.dataset == DATASET and f.stem == "qcmr_2010_06_30")
    ids = {ack.id for ack in file.acknowledgments} - {"qcmr-cash-fy2010-q4-budget-obligations"}
    assert ids == set(UNDER_OVER_SUMS.values())
    for row, ack_id in UNDER_OVER_SUMS.items():
        (ack,) = (a for a in file.acknowledgments if a.id == ack_id)
        fewer = replace(
            file, acknowledgments=tuple(a for a in file.acknowledgments if a is not ack)
        )
        acks = tuple(fewer if other is file else other for other in repo().acks)
        gate = checked_of(documents, replace(repo(), acks=acks))[FY2010_Q4].gate
        assert [
            (f.key.check_id, f.key.table.name, f.key.row, f.key.column) for f in gate.blocking
        ] == [(BUDGET, REVENUE, row, "budget")], ack_id
        assert (gate.findings, gate.unused, gate.mismatched, gate.double_covered) == ((),) * 4, (
            ack_id
        )
        assert len(gate.covered) == 21, ack_id


def test_an_under_over_record_naming_a_cell_page_70_lacks_stops_fy2010_q4() -> None:
    documents = fy2010_q4_documents()
    assert checked_of(documents)[FY2010_Q4].gate.passed
    payroll = RowKey.of(grid="expense", line="payroll")
    assert payroll in {row.key for d in documents for table in d.tables for row in table.rows}
    (record,) = repo().catalog.dataset(DATASET).withheld
    wider = replace(record, rows=(*record.rows, payroll))
    datasets = tuple(
        replace(spec, withheld=(wider,)) if spec.id == DATASET else spec
        for spec in repo().catalog.datasets
    )
    snapshot = replace(repo(), catalog=replace(repo().catalog, datasets=datasets))
    gate = checked_of(documents, snapshot)[FY2010_Q4].gate
    sha8 = versions()[FY2010_Q4].sha256[:8]
    assert [(f.code, f.subject, f.message.split(":")[0]) for f in gate.findings] == [
        ("unused_record", f"{sha8}:{DATASET}:{payroll}", "under_over")
    ]
    assert (gate.blocking, gate.unused, gate.mismatched, gate.double_covered) == ((),) * 4
    assert not gate.passed


def test_a_cash_correction_that_moves_a_point_needs_a_pass(monkeypatch: pytest.MonkeyPatch) -> None:
    doc = scan_document(SCAN_BY_EDITION[FY2010_Q4])
    payroll = RowKey.of(grid="expense", line="payroll")
    (parsed,) = (d for d in fy2010_q4_documents() if d.table == EXPENSE)
    (printed,) = (
        cell
        for table in parsed.tables
        for row in table.rows
        if row.key == payroll
        for column, cell in zip(table.columns, row.cells, strict=True)
        if column.name == "m01"
    )
    assert isinstance(printed, Amount)
    (ref,) = printed.words
    word = doc.page(ref.page).words[ref.index]
    assert word.text == "87.6"
    sha = versions()[FY2010_Q4].sha256
    fix = CorrectedReading(
        "qcmr_2010_06_30_cash_expense_payroll_m01",
        sha,
        EXPENSE,
        word.ref.page,
        word.box,
        word.text,
        "8.76",
        "planted",
        "owner",
        date(2026, 12, 21),
    )
    files = tuple(
        replace(file, readings=(*file.readings, fix)) if file.stem == "qcmr_2010_06_30" else file
        for file in repo().records.files
    )
    snapshot = replace(repo(), records=RepoRecords(files))
    real = entry(EXPENSE)
    read_it = {"classes_add_up", "months_add_to_total"}

    def without(era: str, period: Period) -> CheckSet:
        checks = real.checks_for(era, period)
        return replace(checks, checks=tuple(c for c in checks.checks if c.id not in read_it))

    monkeypatch.setattr(
        "datadesk.core.checks.run.entry",
        lambda name: replace(real, checks_for=without) if name == EXPENSE else entry(name),
    )
    documents = [
        run_parse_job(job(FY2010_Q4, t), doc, context(FY2010_Q4, t, snapshot)) for t in TABLES
    ]
    (fixed,) = (
        cell
        for d in documents
        for table in d.tables
        for row in table.rows
        if row.key == payroll and d.table == EXPENSE
        for column, cell in zip(table.columns, row.cells, strict=True)
        if column.name == "m01"
    )
    assert isinstance(fixed, Amount)
    assert (fixed.printed, fixed.reading, fixed.review_id) == (
        Decimal("8.76"),
        Reading.CORRECTED,
        fix.id,
    )
    assert correction_keeps_digits(fixed)
    gate = checked_of(documents, snapshot)[FY2010_Q4].gate
    assert [(f.code, f.subject, f.message) for f in gate.findings] == [
        (
            "unproven_correction",
            f"{sha[:8]}:correction:{fix.id}",
            f"no passing check reads the corrected cell m01 of {payroll}",
        )
    ]
    assert not gate.passed


def checked_51_and_scans() -> tuple[CheckedEdition, ...]:
    return check_all([parsed_document(run.edition, t) for run in RUNS for t in TABLES], repo())


def test_a_blank_sparse_total_over_printed_parts_stops_its_edition() -> None:
    edition = edition_of("2017-03-31")
    page, page_two = pages_of(BY_EDITION[edition])
    (line,) = (line for line in group_lines(page) if line.text.startswith("Real Estate Tax "))
    estimate = line.words[-1]
    bare = replace(page, words=tuple(word for word in page.words if word != estimate))
    doc = Document(versions()[edition].sha256, (bare, page_two))
    built = run_parse_job(job(edition, REVENUE), doc, context(edition, REVENUE))
    others = [parsed_document(edition, table) for table in TABLES if table != REVENUE]
    result = checked_of([built, *others])[edition]
    assert not result.gate.passed
    outcomes = {
        (r.key.check_id, r.key.row, r.key.column): r.outcome
        for r in result.report.results
        if r.outcome is not Outcome.PASS
    }
    assert outcomes == {
        (ESTIMATE, REAL_ESTATE_TAX, "estimate"): Outcome.MISSING_TOTAL,
        (LINES, TOTAL_CURRENT_REVENUE, "estimate"): Outcome.FAIL,
    }


PER_NUMBER = PerOperand(Decimal("0.1"))
CLOSING = RowKey.of(grid="lifecycle", line="closing_balance")
GENERAL = RowKey.of(grid="balances", line="general")
MONTHS_AND_TOTAL = (*MONTH_COLUMNS, "total")


def adds(check_id: str, total: str, parts: tuple[str, ...]) -> RowSum:
    return RowSum(check_id, total, parts, Has(total), tolerance=PER_NUMBER)


def children(check_id: str, grid: str, line: str, columns: tuple[str, ...]) -> ChildrenSum:
    parent = RowKey.of(grid=grid, line=line)
    return ChildrenSum(check_id, Keys((parent,)), columns, tolerance=PER_NUMBER)


def rows_add(
    check_id: str, kind: RowKind, grid: str, line: str, columns: tuple[str, ...]
) -> ColumnSum:
    total = RowKey.of(grid=grid, line=line)
    return ColumnSum(check_id, total, (Plus(Kinds((kind,))),), columns, tolerance=PER_NUMBER)


# Shape 16 of the step 8 plan: what suggest finds on each cash grid of the 51 text editions. The
# twelve months add to the total, the estimate adds the total and the accruals, the revenue and
# disbursement totals add their lines, the closing balance adds the lifecycle's lines, and page
# 2's totals add their funds.
SUGGESTED = {
    REVENUE: [
        Suggestion(adds("total_adds_m01_to_m12", "total", MONTH_COLUMNS), 51, 0),
        Suggestion(
            adds(
                "estimate_adds_total_to_not_accrued",
                "estimate",
                ("total", "accrued", "not_accrued"),
            ),
            39,
            2,
        ),
        Suggestion(
            children(
                "children_add_to_grid_revenue_line_total_current_revenue",
                "revenue",
                "total_current_revenue",
                (*MONTHS_AND_TOTAL, "accrued", "estimate", "not_accrued"),
            ),
            41,
            10,
        ),
        Suggestion(
            children(
                "children_add_to_grid_revenue_line_total_cash_receipts",
                "revenue",
                "total_cash_receipts",
                MONTHS_AND_TOTAL,
            ),
            51,
            0,
        ),
        Suggestion(
            rows_add(
                "item_rows_add_to_grid_revenue_line_total_cash_receipts",
                RowKind.ITEM,
                "revenue",
                "total_cash_receipts",
                MONTHS_AND_TOTAL,
            ),
            50,
            1,
        ),
    ],
    EXPENSE: [
        Suggestion(adds("total_adds_m01_to_m12", "total", MONTH_COLUMNS), 51, 0),
        Suggestion(
            adds(
                "estimate_adds_total_to_encumbrances",
                "estimate",
                ("total", "vouchers_payable", "encumbrances"),
            ),
            51,
            0,
        ),
        Suggestion(
            children(
                "children_add_to_grid_expense_line_current_year_appropriation",
                "expense",
                "current_year_appropriation",
                (*MONTHS_AND_TOTAL, "vouchers_payable", "encumbrances", "estimate"),
            ),
            51,
            0,
        ),
        Suggestion(
            children(
                "children_add_to_grid_expense_line_total_disbursements",
                "expense",
                "total_disbursements",
                MONTHS_AND_TOTAL,
            ),
            51,
            0,
        ),
        Suggestion(
            rows_add(
                "item_rows_add_to_grid_expense_line_total_disbursements",
                RowKind.ITEM,
                "expense",
                "total_disbursements",
                MONTHS_AND_TOTAL,
            ),
            51,
            0,
        ),
    ],
    LIFECYCLE: [
        Suggestion(
            children(
                "children_add_to_grid_lifecycle_line_closing_balance",
                "lifecycle",
                "closing_balance",
                MONTH_COLUMNS,
            ),
            51,
            0,
        ),
        Suggestion(
            rows_add(
                "item_rows_add_to_grid_lifecycle_line_closing_balance",
                RowKind.ITEM,
                "lifecycle",
                "closing_balance",
                MONTH_COLUMNS,
            ),
            51,
            0,
        ),
    ],
    BALANCES: [
        Suggestion(
            children(
                "children_add_to_grid_balances_line_total_operating_funds",
                "balances",
                "total_operating_funds",
                MONTH_COLUMNS,
            ),
            51,
            0,
        ),
        Suggestion(
            children(
                "children_add_to_grid_balances_line_total_fund_equity",
                "balances",
                "total_fund_equity",
                MONTH_COLUMNS,
            ),
            51,
            0,
        ),
        Suggestion(
            children(
                "children_add_to_grid_balances_line_total_capital_funds",
                "balances",
                "total_capital_funds",
                MONTH_COLUMNS,
            ),
            51,
            0,
        ),
        Suggestion(
            rows_add(
                "item_rows_add_to_grid_balances_line_total_fund_equity",
                RowKind.ITEM,
                "balances",
                "total_fund_equity",
                MONTH_COLUMNS,
            ),
            51,
            0,
        ),
        Suggestion(
            rows_add(
                "subtotal_rows_add_to_grid_balances_line_total_fund_equity",
                RowKind.SUBTOTAL,
                "balances",
                "total_fund_equity",
                MONTH_COLUMNS,
            ),
            51,
            0,
        ),
    ],
}


@cache
def suggested(table: str) -> tuple[Suggestion, ...]:
    return suggest_checks([table_of(run.edition, table) for run in RUNS], PER_NUMBER)


def declared(table: str) -> set[Check]:
    return {
        check
        for run in RUNS
        for check in entry(table)
        .checks_for(table_of(run.edition, table).era, context(run.edition, table).period)
        .checks
    }


def test_suggest_finds_the_listed_cash_identities() -> None:
    assert {table: list(suggested(table)) for table in TABLES} == SUGGESTED
    # Two identities that it cannot find: a month opens at the last month's close, which joins
    # two rows in two columns, and page 1's closing is page 2's General, which joins two tables.
    opens = {check for check in declared(LIFECYCLE) if isinstance(check, CellsEqual)}
    assert {check.id for check in opens} == {"opens_at_last_close"}
    every = {each.check for table in TABLES for each in suggested(table)}
    assert not any(isinstance(check, CellsEqual) for check in every)
    edition = RUNS[0].edition
    with pytest.raises(ValueError, match="one table"):
        suggest_checks([table_of(edition, LIFECYCLE), table_of(edition, BALANCES)], PER_NUMBER)


def test_suggest_fails_only_where_the_declared_checks_find_a_page_fault_as_the_engine_counts() -> (
    None
):
    faulty = {end for end, *_ in FAILURES}
    for table in TABLES:
        for each in suggested(table):
            holds = fails = 0
            for run in RUNS:
                built = table_of(run.edition, table)
                report = run_checks([built], [CheckSet(table, (each.check,), PER_NUMBER)])
                if report.failures():
                    fails += 1
                    assert run.edition.split(":")[1] in faulty, (each.check.id, run.edition)
                elif any(result.outcome is Outcome.PASS for result in report.results):
                    holds += 1
            assert (each.holds_in, each.fails_in) == (holds, fails), each.check.id


def test_suggest_adds_no_check_and_check_all_never_calls_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    edition = edition_of("2019-03-31")
    before = {table: declared(table) for table in TABLES}
    for table in TABLES:
        suggested(table)
    assert {table: declared(table) for table in TABLES} == before

    def refused(*_: object) -> tuple[Suggestion, ...]:
        raise AssertionError("check_all called suggest_checks")

    monkeypatch.setattr(suggest, "suggest_checks", refused)
    result = check_all([parsed_document(edition, table) for table in TABLES], repo())
    (checked,) = (
        each for each in result if (each.dataset, each.version.edition.id()) == (DATASET, edition)
    )
    assert checked.gate.passed
    ids = {result.key.check_id for result in checked.report.results}
    assert ids == {check.id for table in TABLES for check in before[table]} | {CLOSING_IS_GENERAL}


def test_page_one_closing_is_page_two_general_in_every_month_of_the_51_editions() -> None:
    for edition, each in checked_51().items():
        results = [r for r in each.report.results if r.key.check_id == CLOSING_IS_GENERAL]
        assert [(r.key.table.name, r.key.row, r.key.column) for r in results] == [
            (LIFECYCLE, CLOSING, month) for month in MONTH_COLUMNS
        ], edition
        assert {(r.outcome, r.severity) for r in results} == {(Outcome.PASS, Severity.WARN)}
        assert {(p.table.name, p.row) for r in results for p in r.parts} == {(BALANCES, GENERAL)}


def test_page_two_of_fy2013_q4_prints_page_one_s_june_closing_as_its_general_balance() -> None:
    (run,) = (run for run in SCANS if run.edition == edition_of("2013-06-30"))
    documents = [
        run_parse_job(job(run.edition, t), scan_document(run), context(run.edition, t))
        for t in TABLES
    ]
    (each,) = checked_of(documents).values()
    (june,) = (
        r
        for r in each.report.results
        if r.key.check_id == CLOSING_IS_GENERAL and r.key.column == "m12"
    )
    assert (june.total.row, [p.row for p in june.parts]) == (CLOSING, [GENERAL])
    assert (june.outcome, june.total.value, june.parts[0].value) == (
        Outcome.PASS,
        Decimal("434.3"),
        Decimal("434.3"),
    )


def raised(edition: str, month: int) -> ParsedDocument:
    page, page_two = pages_of(BY_EDITION[edition])
    # Page 2 of FY2019 Q3 prints its page number, 8, left of TOTAL FUND EQUITY.
    lines = r"(?:8 )?(?:General|TOTAL OPERATING FUNDS|TOTAL FUND EQUITY) .*"
    bumped: dict[Word, Word] = {}
    for line in group_lines(page_two):
        if fullmatch(lines, line.text):
            values = [word for word in line.words if fullmatch(r"\d+\.\d", word.text)]
            assert len(values) == 12, line.text
            word = values[month - 1]
            bumped[word] = replace(word, text=str(Decimal(word.text) + 1))
    assert len(bumped) == 3
    page_two = replace(page_two, words=tuple(bumped.get(word, word) for word in page_two.words))
    doc = Document(versions()[edition].sha256, (page, page_two))
    return run_parse_job(job(edition, BALANCES), doc, context(edition, BALANCES))


def test_a_changed_general_balance_on_page_two_gives_one_warn_at_its_month() -> None:
    edition = edition_of("2019-03-31")
    others = [parsed_document(edition, table) for table in TABLES if table != BALANCES]
    result = checked_of([raised(edition, 5), *others])[edition]
    assert result.gate.passed, render_text(result.report, result.gate)
    (warned,) = [r for r in result.report.results if r.outcome is not Outcome.PASS]
    assert (warned.key.check_id, warned.key.table.name, warned.key.row, warned.key.column) == (
        CLOSING_IS_GENERAL,
        LIFECYCLE,
        CLOSING,
        "m05",
    )
    assert (warned.outcome, warned.severity, warned.residual) == (
        Outcome.FAIL,
        Severity.WARN,
        Decimal(-1),
    )

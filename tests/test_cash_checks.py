from collections import Counter
from dataclasses import replace
from decimal import Decimal

from packages.datadesk.tests.fixtures.cash import RUNS
from tests.test_qcmr_cash import (
    BY_EDITION,
    DATASET,
    TABLES,
    checked_50,
    checked_of,
    context,
    job,
    pages_of,
    parsed_document,
    table_of,
)
from tests.test_qcmr_obligations import edition_of, repo
from tests.test_registry_data import versions

from checkedtables.checks.engine import Outcome, run_checks
from checkedtables.checks.report import render_text
from checkedtables.lines import group_lines
from checkedtables.table import RowKey, Severity
from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.parse_plan import run_parse_job
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_cash import REVENUE

TOTAL_CURRENT_REVENUE = RowKey.of(grid="revenue", line="total_current_revenue")
REAL_ESTATE_TAX = RowKey.of(grid="revenue", line="real_estate_tax")
SALES_TAX = RowKey.of(grid="revenue", line="sales_tax")
ESTIMATE = "estimate_adds_total_and_accruals"
LINES = "lines_add_up"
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
# FY2025 Q3: the Sales Tax line's Not Accrued cell prints only a backtick, which a reading
# accepts as no value, so the two sums that read it miss an operand.
MISSING = {
    ("2025-03-31", ESTIMATE, SALES_TAX, "estimate"),
    ("2025-03-31", LINES, TOTAL_CURRENT_REVENUE, "not_accrued"),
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


def test_every_text_edition_misses_only_the_33_sums_of_fact_8() -> None:
    outcomes: Counter[Outcome] = Counter()
    failures = set()
    missing = set()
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
                    case Outcome.MISSING_OPERAND:
                        missing.add(key)
                    case _:
                        assert result.outcome is Outcome.PASS, (key, result.outcome)
    assert failures == FAILURES
    assert missing == MISSING
    assert outcomes == {Outcome.PASS: 8_357, Outcome.FAIL: 33, Outcome.MISSING_OPERAND: 2}


def test_the_gates_of_the_50_text_editions_pass_with_the_33_acknowledgments() -> None:
    each = checked_50()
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
    files = {file.stem: file for file in repo().acks if file.dataset == DATASET}
    assert {stem[5:].replace("_", "-"): len(f.acknowledgments) for stem, f in files.items()} == (
        ACKNOWLEDGED
    )


def test_taking_away_one_acknowledgment_stops_its_edition_and_no_other() -> None:
    editions = [edition_of(end) for end in ACKNOWLEDGED]
    documents = [parsed_document(edition, table) for edition in editions for table in TABLES]
    files = [file for file in repo().acks if file.dataset == DATASET]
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
    assert (spec.tables, spec.withheld) == (TABLES, ())
    every = [each for each in checked_50_and_scans() if each.dataset == DATASET]
    scans = [each for each in every if not each.parsed]
    assert len(scans) == 26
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


def checked_50_and_scans() -> tuple[CheckedEdition, ...]:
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

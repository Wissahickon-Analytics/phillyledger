import os
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import pytest
from packages.datadesk.tests.fixtures.p1 import ALL_RUNS, TEXT_RUNS, P1Run
from packages.datadesk.tests.shell.fakes import DictCache
from tests.test_personal_services_checks import (
    CITYWIDE_FAILURES,
    DIFFERENCE_FAILURES,
    DIFFERENCES,
    PARENT_MISSES,
    citywide_sums,
    outcomes,
    section_of,
)
from tests.test_qcmr_positions import BY_EDITION, checked_table, context, repo
from tests.test_registry_data import REPO, versions

from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.checks.report import render_text
from checkedtables.refs import Sha256
from checkedtables.table import Severity
from checkedtables.words import Document
from datadesk.core.checks.run import check_all
from datadesk.core.context import Parsed, RepoSnapshot
from datadesk.core.domain import DocumentVersion
from datadesk.core.ocr import OcrPage, ocr_pages
from datadesk.core.parse_plan import ParseJob, ocr_word_key, parse_context, run_parse_job
from datadesk.core.records import records_for
from datadesk.core.tables import qcmr_personal_services
from datadesk.core.tables.qcmr_positions import TABLE, parse
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.gather import gather_repo
from datadesk.shell.ports import ObjectStore
from datadesk.shell.run_parse import decode_ocr, merged_document
from datadesk.shell.settings import MissingSettings, load_settings

HELD_PDFS = "DATADESK_HELD_PDFS"
EVERY = ("2007-09-30", "2026-06-30")
TEXT = ("2014-03-31", "2026-06-30")


def held_reports(
    span: tuple[str, str], runs: tuple[P1Run, ...]
) -> list[tuple[str, DocumentVersion, Path]]:
    folder = os.environ.get(HELD_PDFS)
    if not folder:
        pytest.skip(f"set {HELD_PDFS} to a folder that holds the archived QCMR reports")
    first, last = span
    indexed = {
        name: version
        for name, version in versions().items()
        if version.edition.series == "qcmr"
        and first <= version.edition.period.end.isoformat() <= last
    }
    assert sorted(indexed) == sorted(run.edition for run in runs)
    held = {
        Sha256(sha256(path.read_bytes()).hexdigest()): path for path in Path(folder).glob("*.pdf")
    }
    missing = sorted(name for name, version in indexed.items() if version.sha256 not in held)
    assert missing == [], f"{HELD_PDFS} holds no file of these editions: {missing}"
    return [(name, version, held[version.sha256]) for name, version in sorted(indexed.items())]


def archived_scan(store: ObjectStore, pages: tuple[OcrPage, ...]) -> Document:
    cache = DictCache()
    decode_ocr(store, cache, pages)
    return merged_document(cache, [ocr_word_key(page) for page in pages])


@pytest.mark.enable_socket
def test_each_held_report_parses_whole() -> None:
    reports = held_reports(EVERY, ALL_RUNS)
    try:
        store = s3_store(load_settings(os.environ))
    except MissingSettings as error:
        pytest.skip(f"the words of the scans are their archived envelopes: {error}")
    reader = PdfPlumberReader()
    for name, version, path in reports:
        run = BY_EDITION[name]
        records = records_for(repo().records, version.sha256, version.edition.period)
        pages = ocr_pages(records.of_tables(frozenset({TABLE})))
        if pages:
            doc = archived_scan(store, pages)
        else:
            doc = reader.words(path.read_bytes(), version.sha256, ())
        result = parse(doc, context(name))
        checked_table(result, run)
        commentary = [
            finding.page for finding in result.findings if finding.code == "commentary_page"
        ]
        assert commentary == ([] if run.commentary is None else [run.commentary]), name


@pytest.mark.enable_socket
def test_each_held_report_passes_its_gate() -> None:
    reports = held_reports(EVERY, ALL_RUNS)
    try:
        store = s3_store(load_settings(os.environ))
    except MissingSettings as error:
        pytest.skip(f"the words of the scans are their archived envelopes: {error}")
    repo = gather_repo(REPO)
    assert isinstance(repo, RepoSnapshot), repo
    reader = PdfPlumberReader()
    parsed = []
    for _, version, path in reports:
        records = records_for(repo.records, version.sha256, version.edition.period)
        pages = ocr_pages(records.of_tables(frozenset({TABLE})))
        job = ParseJob(version.sha256, TABLE, ())
        if pages:
            doc = archived_scan(store, pages)
        else:
            doc = reader.words(path.read_bytes(), version.sha256, ())
        parsed.append(run_parse_job(job, doc, parse_context(job, repo)))
    checked = [each for each in check_all(parsed, repo) if each.dataset == "qcmr_positions"]
    assert len(checked) == 76
    assert [each.version.edition.id() for each in checked] == [name for name, _, _ in reports]
    blocked = {
        each.version.edition.id(): render_text(each.report, each.gate)
        for each in checked
        if not each.gate.passed
    }
    assert blocked == {}, blocked


def test_each_held_report_gives_table_o3() -> None:
    reports = held_reports(TEXT, TEXT_RUNS)
    reader = PdfPlumberReader()
    parsed = []
    results: dict[str, tuple[Result, ...]] = {}
    citywide: Counter[Outcome] = Counter()
    parents: Counter[Outcome] = Counter()
    failed: dict[str, set[tuple[str, str, str, str | None, Decimal | None]]] = {
        "departments_add_up": set(),
        "differences": set(),
        "parent_is_sub_blocks": set(),
    }
    for name, version, path in reports:
        job = ParseJob(version.sha256, qcmr_personal_services.TABLE, ())
        doc = reader.words(path.read_bytes(), version.sha256, ())
        ctx = parse_context(job, repo())
        document = run_parse_job(job, doc, ctx)
        assert isinstance(document.result, Parsed), (name, document.result)
        assert document.result.findings == (), name
        (table,) = document.result.tables
        report = run_checks([table], [qcmr_personal_services.checks_for(table.era, ctx.period)])
        assert report.findings == (), name
        results[name] = report.results
        for result in report.results:
            assert result.outcome in (Outcome.PASS, Outcome.FAIL), (name, result.key)
            assert result.bound == 0, (name, result.key, result.bound)
            assert result.key.row is not None
            metric = dict(result.key.row.parts)["metric"]
            check = result.key.check_id
            severity = Severity.WARN if check == "parent_is_sub_blocks" else Severity.BLOCK
            assert result.severity is severity, (name, result.key, result.severity)
            if check == "departments_add_up":
                citywide[result.outcome] += 1
            if check == "parent_is_sub_blocks":
                parents[result.outcome] += 1
            if result.outcome is Outcome.FAIL:
                group = "differences" if check in DIFFERENCES else check
                key = (name, section_of(result), metric, result.key.column, result.residual)
                failed[group].add(key)
        parsed.append(document)
    # Fact 19 of docs/plans/step-08.md: each Q4 of the 50 prints the year-end form of Table O-3,
    # and each other quarter the in-year form.
    forms = {
        name: "year_end" if version.edition.period.end.month == 6 else "in_year"
        for name, version, _ in reports
    }
    assert citywide == {Outcome.PASS: 1_519, Outcome.FAIL: 14}
    assert outcomes(list(forms), results, "departments_add_up") == citywide_sums(forms)
    assert {(e, m, c, r) for e, _, m, c, r in failed["departments_add_up"]} == CITYWIDE_FAILURES
    assert failed["differences"] == DIFFERENCE_FAILURES
    assert parents == {Outcome.PASS: 3_339, Outcome.FAIL: 30}
    assert failed["parent_is_sub_blocks"] == PARENT_MISSES
    checked = [
        each
        for each in check_all(parsed, repo())
        if each.dataset == qcmr_personal_services.TABLE and each.parsed
    ]
    assert [each.version.edition.id() for each in checked] == [name for name, _, _ in reports]
    blocked = {
        each.version.edition.id(): render_text(each.report, each.gate)
        for each in checked
        if not each.gate.passed
    }
    assert blocked == {}, blocked
    assert sum(len(each.gate.covered) for each in checked) == 44

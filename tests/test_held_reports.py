import os
from collections import Counter
from dataclasses import replace
from decimal import Decimal
from functools import cache
from hashlib import sha256
from pathlib import Path

import pytest
from packages.datadesk.tests.fixtures.p1 import ALL_RUNS, P1Run
from packages.datadesk.tests.shell.fakes import DictCache
from tests.test_personal_services_checks import (
    CITYWIDE_FAILURES,
    DIFFERENCE_FAILURES,
    DIFFERENCES,
    PARENT_MISSES,
    SCAN_CITYWIDE_FAILURES,
    SCAN_DIFFERENCE_FAILURES,
    SCAN_GAPS,
    SCAN_PARENT_FAILURES,
    citywide_sums,
    gaps_of,
    outcomes,
    section_of,
)
from tests.test_qcmr_personal_services import OCR_ALIASES, margin_words, printed_lines, said
from tests.test_qcmr_positions import BY_EDITION, checked_table, context, repo
from tests.test_registry_data import REPO, versions

from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.checks.report import render_text
from checkedtables.refs import Sha256
from checkedtables.table import Severity
from checkedtables.text import normalize_label
from checkedtables.words import Document
from datadesk.core.checks.run import check_all
from datadesk.core.context import Failed, Parsed, RepoSnapshot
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
# S8-H: how Table O-3 of each scan parses from Textract's words, as its rows and the count of
# each finding, or None and the findings that stop it. FY2009 Q4 and FY2010 Q4 print the in-year
# form. Each stop is listed with its page and words in SCAN_STOPS.
SCAN_PARSES: dict[str, tuple[int | None, dict[str, int]]] = {
    "qcmr:2007-09-30:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "period_mismatch": 3,
            "unknown_row": 1,
            "unreadable_cell": 95,
        },
    ),
    "qcmr:2007-12-31:none": (
        None,
        {
            "duplicate_key": 20,
            "duplicate_row": 20,
            "heading_mismatch": 3,
            "missing_row": 58,
            "unknown_row": 19,
            "unreadable_cell": 77,
        },
    ),
    "qcmr:2008-03-31:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 5,
        },
    ),
    "qcmr:2008-06-30:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 4,
        },
    ),
    "qcmr:2008-09-30:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 23,
        },
    ),
    "qcmr:2008-12-31:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 33,
        },
    ),
    "qcmr:2009-03-31:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 12,
        },
    ),
    "qcmr:2009-06-30:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 35,
        },
    ),
    "qcmr:2009-09-30:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 11,
        },
    ),
    "qcmr:2009-12-31:none": (312, {"blank_cell": 1, "unreadable_cell": 8}),
    "qcmr:2010-03-31:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 8,
        },
    ),
    "qcmr:2010-06-30:none": (312, {"blank_cell": 1, "unreadable_cell": 14}),
    "qcmr:2010-09-30:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 9,
        },
    ),
    "qcmr:2010-12-31:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 12,
        },
    ),
    "qcmr:2011-03-31:none": (316, {"blank_cell": 2, "unreadable_cell": 11}),
    "qcmr:2011-06-30:none": (316, {"blank_cell": 1, "unreadable_cell": 11}),
    "qcmr:2011-09-30:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 11,
        },
    ),
    "qcmr:2011-12-31:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 18,
        },
    ),
    "qcmr:2012-03-31:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 5,
        },
    ),
    "qcmr:2012-06-30:none": (320, {"blank_cell": 6}),
    "qcmr:2012-09-30:none": (None, {"duplicate_key": 1, "duplicate_row": 1}),
    "qcmr:2012-12-31:none": (316, {"blank_cell": 1}),
    "qcmr:2013-03-31:none": (316, {"blank_cell": 1}),
    "qcmr:2013-06-30:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 4,
            "unknown_row": 1,
            "unreadable_cell": 5,
        },
    ),
    "qcmr:2013-09-30:none": (280, {"unreadable_cell": 2}),
    "qcmr:2013-12-31:none": (
        None,
        {
            "duplicate_key": 3,
            "duplicate_row": 3,
            "missing_row": 5,
            "unknown_row": 2,
            "unreadable_cell": 1,
        },
    ),
}
# The rows of the 18 scans that stop, as (edition, page, printed label) for each unknown_row. On
# every page but the last of FY2008 Q2, Textract misreads "Hlth." of a heading of Public Health,
# and FY2008 Q2 and FY2014 Q2 a metric's label. FY2013 Q1 stops on a duplicate key instead: it
# prints a Non-Rep/Exempt Compensation Package block with no Full-Time Positions under Zoning.
HITH = "Early Childhood, Youth & Women's Hith."
SCAN_STOPS = {
    *(
        (f"qcmr:{end}:none", page, HITH)
        for end, page in (
            ("2007-09-30", 32),
            ("2008-03-31", 29),
            ("2008-06-30", 30),
            ("2008-09-30", 27),
            ("2008-12-31", 27),
            ("2009-03-31", 26),
            ("2009-06-30", 27),
            ("2009-09-30", 30),
            ("2010-03-31", 28),
            ("2010-09-30", 31),
            ("2010-12-31", 28),
            ("2011-09-30", 28),
            ("2011-12-31", 31),
            ("2012-03-31", 31),
            ("2013-06-30", 36),
            ("2013-12-31", 35),
        )
    ),
    ("qcmr:2013-12-31:none", 35, "Class 100 Overtime Oblig./Aporop."),
    *(
        ("qcmr:2007-12-31:none", page, label)
        for page, label in (
            (22, "Class 100 Overtime Oblig./Approp."),
            (22, "Class 100 Total Oblig./Approp."),
            (22, "Full-Timo Positions"),
            (22, "Fuß-Time Positions"),
            (23, "Full-Timo Positions"),
            (23, "Fuß-Time Positions"),
            (25, "Class 100 Total Obtig./Approp."),
            (26, "Full-Timo Positions"),
            (26, "Fuß-Time Positions"),
            (27, "Class 100 Total Obilg./Approp."),
            (27, "Ful-Time Positions"),
            (27, "Fuß-Time Positions"),
            (28, "Fuß-Time Positions"),
            (29, "Fuß-Time Positions"),
            (30, "Fuß-Time Positions"),
            (32, "Class 100 Overtimo Oblig./Approp."),
            (32, "Fuß-Tlme Positions"),
        )
    ),
}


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


def o3_pages(version: DocumentVersion) -> tuple[OcrPage, ...]:
    records = records_for(repo().records, version.sha256, version.edition.period)
    return ocr_pages(records.of_tables(frozenset({qcmr_personal_services.TABLE})))


@cache
def o3_scans() -> dict[str, Document]:
    store = s3_store(load_settings(os.environ))
    found = {}
    for name, version in sorted(versions().items()):
        pages = o3_pages(version)
        if version.edition.series == "qcmr" and pages:
            found[name] = archived_scan(store, pages)
    assert sorted(found) == sorted(SCAN_PARSES)
    return found


def held_o3_scans() -> dict[str, Document]:
    held_reports(EVERY, ALL_RUNS)
    try:
        return o3_scans()
    except MissingSettings as error:
        pytest.skip(f"the words of the scans are their archived envelopes: {error}")


@pytest.mark.enable_socket
def test_each_held_report_gives_table_o3() -> None:
    reports = held_reports(EVERY, ALL_RUNS)
    scans = held_o3_scans()
    reader = PdfPlumberReader()
    parsed = []
    results: dict[str, tuple[Result, ...]] = {}
    forms: dict[str, str] = {}
    citywide: Counter[Outcome] = Counter()
    parents: Counter[Outcome] = Counter()
    failed: dict[str, set[tuple[str, str, str, str | None, Decimal | None]]] = {
        "departments_add_up": set(),
        "differences": set(),
        "parent_is_sub_blocks": set(),
    }
    gaps: dict[str, tuple[int, int, int]] = {}
    stops = set()
    for name, version, path in reports:
        job = ParseJob(version.sha256, qcmr_personal_services.TABLE, ())
        doc = scans.get(name) or reader.words(path.read_bytes(), version.sha256, ())
        ctx = parse_context(job, repo())
        document = run_parse_job(job, doc, ctx)
        assert isinstance(document.result, Parsed | Failed), (name, document.result)
        codes = Counter(finding.code for finding in document.result.findings)
        rows, expected = SCAN_PARSES.get(name, (None, {}))
        assert codes == expected, name
        if isinstance(document.result, Failed):
            assert rows is None and name in scans, name
            stops |= {
                (name, f.page, f.message.split("prints ", 1)[1].strip("'\""))
                for f in document.result.findings
                if f.code == "unknown_row"
            }
            parsed.append(document)
            continue
        (table,) = document.result.tables
        if name in scans:
            assert rows == len(table.rows), name
        forms[name] = table.era
        report = run_checks([table], [qcmr_personal_services.checks_for(table.era, ctx.period)])
        assert report.findings == (), name
        results[name] = report.results
        if name in scans:
            gaps[name] = gaps_of(table, report.results)
        for result in report.results:
            assert result.outcome in (Outcome.PASS, Outcome.FAIL, Outcome.MISSING_OPERAND), name
            assert result.outcome is not Outcome.MISSING_OPERAND or name in scans, name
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
            group = "differences" if check in DIFFERENCES else check
            key = (name, section_of(result), metric, result.key.column)
            if result.outcome is Outcome.FAIL:
                failed[group].add((*key, result.residual))
        parsed.append(document)
    # Fact 19 of docs/plans/step-08.md: each Q4 of the 50 prints the year-end form of Table O-3,
    # and each other quarter the in-year form. FY2009 Q4 and FY2010 Q4 of the scans print the
    # in-year form, and FY2009 Q4 builds no table.
    quarter_4 = {name for name, version, _ in reports if version.edition.period.end.month == 6}
    year_end = {name for name, form in forms.items() if form == "year_end"}
    assert year_end == quarter_4 - {"qcmr:2009-06-30:none", "qcmr:2010-06-30:none"}
    assert len(forms) == 58
    assert stops == SCAN_STOPS
    assert citywide == {Outcome.PASS: 1_744, Outcome.FAIL: 19, Outcome.MISSING_OPERAND: 16}
    assert outcomes(list(forms), results, "departments_add_up") == citywide_sums(forms)
    assert {(e, m, c, r) for e, _, m, c, r in failed["departments_add_up"]} == (
        CITYWIDE_FAILURES | SCAN_CITYWIDE_FAILURES
    )
    assert failed["differences"] == DIFFERENCE_FAILURES | SCAN_DIFFERENCE_FAILURES
    assert parents == {Outcome.PASS: 4_227, Outcome.FAIL: 56, Outcome.MISSING_OPERAND: 37}
    assert failed["parent_is_sub_blocks"] == PARENT_MISSES | SCAN_PARENT_FAILURES
    assert gaps == SCAN_GAPS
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
    assert sorted(blocked) == sorted(SCAN_PARSES)
    assert sum(len(each.gate.covered) for each in checked) == 44


@pytest.mark.enable_socket
def test_no_margin_digit_of_the_26_scans_reaches_a_number_of_table_o3() -> None:
    margins = 0
    for name, doc in held_o3_scans().items():
        version = versions()[name]
        job = ParseJob(version.sha256, qcmr_personal_services.TABLE, ())
        ctx = parse_context(job, repo())
        found = [margin_words(page) for page in doc.pages]
        margins += sum(map(len, found))
        bare = tuple(
            replace(page, words=tuple(word for word in page.words if word.ref not in margin))
            for page, margin in zip(doc.pages, found, strict=True)
        )
        original = qcmr_personal_services.parse(doc, ctx)
        result = qcmr_personal_services.parse(replace(doc, pages=bare), ctx)
        match original:
            case Parsed():
                assert isinstance(result, Parsed), name
                assert result.findings == original.findings, name
                (before,) = original.tables
                (after,) = result.tables
                assert [(row.key, row.label.text, row.cells) for row in after.rows] == [
                    (row.key, row.label.text, row.cells) for row in before.rows
                ], name
            case Failed():
                assert isinstance(result, Failed), name
                assert said(result) == said(original), name
    assert margins == 289


@pytest.mark.enable_socket
def test_each_ocr_alias_of_table_o3_names_the_one_scan_that_prints_it() -> None:
    scans = held_o3_scans()
    printed = {name: printed_lines(doc.pages) for name, doc in scans.items()}
    for label, ends in OCR_ALIASES.items():
        printing = {
            name.split(":")[1] for name, lines in printed.items() if normalize_label(label) in lines
        }
        assert printing == ends, label

import os
from collections import Counter
from collections.abc import Sequence
from csv import DictReader
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from itertools import chain
from pathlib import Path
from re import compile

import pytest
from packages.datadesk.tests.core.residency import SERIES as RESIDENCY
from packages.datadesk.tests.fixtures.p1 import ALL_RUNS, P1Run
from packages.datadesk.tests.shell.fakes import DictCache, DictStore
from packages.datadesk.tests.shell.test_glyphs_command import ENVIRON
from tests.collections_reports import archived
from tests.tax_reports import BIRT, SALES
from tests.test_collections_common import CITY, SCHOOL
from tests.test_collections_names import differences, old_rows, resolve, resolved
from tests.test_fy2007_pages import FY2007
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
from tests.test_qcmr_personal_services import (
    FORMS,
    OCR_ALIASES,
    OCR_LINE_LABELS,
    YEAR_END,
    margin_words,
    printed_lines,
    said,
    starts_a_line,
)
from tests.test_qcmr_positions import BY_EDITION, checked_table, context, repo
from tests.test_registry_data import REPO, versions

from checkedtables.cells import Amount, Dash
from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.checks.report import render_text
from checkedtables.refs import Sha256
from checkedtables.table import Finding, RowKey, Severity, Table, TableId
from checkedtables.text import normalize_label
from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.checks.series import SeriesReport, compare_editions, fixed_cells
from datadesk.core.context import Failed, Parsed, RepoSnapshot
from datadesk.core.domain import DocumentVersion, EditionKey, Period
from datadesk.core.fetch import confirm_period, pdf_key
from datadesk.core.glyphs import CodedFont, propose_names
from datadesk.core.ocr import OcrPage, ocr_pages
from datadesk.core.parse_plan import ParseJob, ocr_word_key, parse_context, run_parse_job
from datadesk.core.records import GlyphNames, records_for
from datadesk.core.tables import collections_city, qcmr_personal_services
from datadesk.core.tables.qcmr_positions import TABLE, parse
from datadesk.shell import cli
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.gather import RECORDS_PATH, gather_repo
from datadesk.shell.ports import ObjectStore
from datadesk.shell.run_glyphs import glyphs_command
from datadesk.shell.run_parse import decode_ocr, merged_document
from datadesk.shell.settings import MissingSettings, load_settings

HELD_PDFS = "DATADESK_HELD_PDFS"
HELD_CITY_PDFS = "DATADESK_HELD_CITY_PDFS"
LAST_INVENTORIED_CITY = "collections_city:2026-05-31:none"
OLD_CITY_CELLS = REPO / "docs/evidence/step-09/city-old-cells.tsv"
EVERY = ("2007-09-30", "2026-09-30")
# S8-H: how Table O-3 of each scan parses from Textract's words and the records, as its rows and
# the count of each finding. Every scan builds its table. A reading or a blank note clears the
# finding of each cell it names. FY2009 Q4 and FY2010 Q4 print the in-year form.
SCAN_PARSES: dict[str, tuple[int | None, dict[str, int]]] = {
    "qcmr:2007-09-30:none": (292, {}),
    "qcmr:2007-12-31:none": (296, {}),
    "qcmr:2008-03-31:none": (296, {}),
    "qcmr:2008-06-30:none": (296, {}),
    "qcmr:2008-09-30:none": (308, {}),
    "qcmr:2008-12-31:none": (308, {}),
    "qcmr:2009-03-31:none": (308, {}),
    "qcmr:2009-06-30:none": (308, {}),
    "qcmr:2009-09-30:none": (312, {}),
    "qcmr:2009-12-31:none": (312, {}),
    "qcmr:2010-03-31:none": (312, {}),
    "qcmr:2010-06-30:none": (312, {}),
    "qcmr:2010-09-30:none": (312, {}),
    "qcmr:2010-12-31:none": (316, {}),
    "qcmr:2011-03-31:none": (316, {}),
    "qcmr:2011-06-30:none": (316, {}),
    "qcmr:2011-09-30:none": (316, {}),
    "qcmr:2011-12-31:none": (316, {}),
    "qcmr:2012-03-31:none": (320, {}),
    "qcmr:2012-06-30:none": (320, {}),
    "qcmr:2012-09-30:none": (318, {}),
    "qcmr:2012-12-31:none": (316, {}),
    "qcmr:2013-03-31:none": (316, {}),
    "qcmr:2013-06-30:none": (316, {}),
    "qcmr:2013-09-30:none": (280, {}),
    "qcmr:2013-12-31:none": (280, {}),
}

# The one edition of Table O-3 that the panel read, and the sha256 of what `render_text` gives of
# its gate with the records of docs/plans/panel-fy2008.md.
O3_OF_THE_PANEL = "qcmr:2007-12-31:none"
O3_GATE = "7e4b938f988acb304756a3ec89160c99f629f1444c69cb117fb06b071a9d0600"

# QPOS-Q38: the report whose fonts do not say which characters they draw, and the two like files.
SEPTEMBER = EditionKey("qcmr", Period(date(2026, 7, 1), date(2026, 9, 30)))
SEPTEMBER_SHA = Sha256("640068cb7a8a5d6c621f0ac6a0b2e16df6c290fc1036ea95f2260057be58f365")
LIKE = ("2026-03-31", "2026-06-30")
NAMED = {
    "BBBNCF+TimesNewRomanPS-BoldMT": 59,
    "BBBNDG+TimesNewRomanPSMT": 72,
    "BBBPJE+Arial-BoldMT": 77,
    "BBBPJF+ArialMT": 76,
    "BBCEOA+OpenSans": 65,
    "BBCGNN+OpenSans-Bold": 32,
    "BBDHJC+Calibri": 67,
}
UNNAMED = {
    ("BBBNCF+TimesNewRomanPS-BoldMT", 26, (2, 3), "no_like_glyph"),
    ("BBBOHP+SymbolMT", 120, (6, 89, 90), "named_apart"),
    ("BBBPJF+ArialMT", 14, (12,), "no_like_glyph"),
    ("BBCGNN+OpenSans-Bold", 9, (41,), "no_like_glyph"),
    ("BBCGNN+OpenSans-Bold", 605, (41,), "no_like_glyph"),
}
COVER_AND_TABLES = {1, *range(20, 32), 34, 35, 36, 86, 87}
OF_A_NUMBER = set("0123456789,.()-$%")
PRINTED = {
    "BBBNCF+TimesNewRomanPS-BoldMT": set("0236,"),
    "BBBNDG+TimesNewRomanPSMT": {"."},
    "BBBPJE+Arial-BoldMT": OF_A_NUMBER - {"$", "%"},
    "BBBPJF+ArialMT": set("01.-"),
    "BBCEOA+OpenSans": OF_A_NUMBER,
    "BBDHJC+Calibri": OF_A_NUMBER - {"$", "%"},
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


def text_words(reader: PdfPlumberReader, version: DocumentVersion, path: Path) -> Document:
    names = records_for(repo().records, version.sha256, version.edition.period).glyph_names
    return reader.words(path.read_bytes(), version.sha256, (), names)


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
        doc = archived_scan(store, pages) if pages else text_words(reader, version, path)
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
        doc = archived_scan(store, pages) if pages else text_words(reader, version, path)
        parsed.append(run_parse_job(job, doc, parse_context(job, repo)))
    checked = [each for each in check_all(parsed, repo) if each.dataset == "qcmr_positions"]
    assert len(checked) == 81
    assert [each.version.edition.id() for each in checked] == [
        *FY2007,
        *(name for name, _, _ in reports),
    ]
    blocked = {
        each.version.edition.id(): render_text(each.report, each.gate)
        for each in checked
        if not each.gate.passed
    }
    assert list(blocked) == list(FY2007), blocked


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
    assert sorted(found) == sorted((*FY2007, *SCAN_PARSES))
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
        doc = scans.get(name) or text_words(reader, version, path)
        ctx = parse_context(job, repo())
        document = run_parse_job(job, doc, ctx)
        assert isinstance(document.result, Parsed | Failed), (name, document.result)
        codes = Counter(finding.code for finding in document.result.findings)
        rows, expected = SCAN_PARSES.get(name, (None, {}))
        assert codes == expected, name
        stops |= {
            (name, f.page, f.message)
            for f in document.result.findings
            if f.severity is Severity.BLOCK and f.code not in {"unreadable_cell", "blank_cell"}
        }
        if isinstance(document.result, Failed):
            assert rows is None and name in scans, name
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
    # and each other quarter the in-year form. FY2008 Q4, FY2009 Q4 and FY2010 Q4 of the scans
    # print the in-year form, since Q4 has 11 columns before FY2011.
    quarter_4 = {name for name, version, _ in reports if version.edition.period.end.month == 6}
    year_end = {name for name, form in forms.items() if FORMS[form] == YEAR_END}
    in_year_q4 = {"qcmr:2008-06-30:none", "qcmr:2009-06-30:none", "qcmr:2010-06-30:none"}
    assert year_end == quarter_4 - in_year_q4
    assert len(forms) == 77
    assert stops == set()
    assert citywide == {Outcome.PASS: 2_330, Outcome.FAIL: 54, Outcome.MISSING_OPERAND: 13}
    assert outcomes(list(forms), results, "departments_add_up") == citywide_sums(forms)
    assert {(e, m, c, r) for e, _, m, c, r in failed["departments_add_up"]} == (
        CITYWIDE_FAILURES | SCAN_CITYWIDE_FAILURES
    )
    assert failed["differences"] == DIFFERENCE_FAILURES | SCAN_DIFFERENCE_FAILURES
    assert parents == {Outcome.PASS: 6_603, Outcome.FAIL: 108, Outcome.MISSING_OPERAND: 15}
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
    assert blocked == {}, blocked
    assert sum(len(each.gate.covered) for each in checked) == 121


@pytest.mark.enable_socket
def test_the_gate_of_table_o3_of_fy2008_q2_prints_what_it_printed() -> None:
    version = versions()[O3_OF_THE_PANEL]
    job = ParseJob(version.sha256, qcmr_personal_services.TABLE, ())
    document = run_parse_job(job, held_o3_scans()[O3_OF_THE_PANEL], parse_context(job, repo()))
    (gated,) = (
        each
        for each in check_all([document], repo())
        if each.dataset == qcmr_personal_services.TABLE and each.version == version
    )
    printed = render_text(gated.report, gated.gate)
    assert sha256(printed.encode()).hexdigest() == O3_GATE, printed


@pytest.mark.enable_socket
def test_no_margin_digit_of_the_30_scans_reaches_a_number_of_table_o3() -> None:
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
    assert margins == 318


@pytest.mark.enable_socket
def test_each_ocr_alias_of_table_o3_names_the_one_scan_that_prints_it() -> None:
    scans = held_o3_scans()
    printed = {name: printed_lines(doc.pages) for name, doc in scans.items()}
    for label, ends in OCR_ALIASES.items():
        printing = {
            name.split(":")[1] for name, lines in printed.items() if normalize_label(label) in lines
        }
        assert printing == ends, label


@pytest.mark.enable_socket
def test_each_ocr_spelling_of_a_line_of_table_o3_names_the_scan_pages_that_print_it() -> None:
    reports = held_reports(EVERY, ALL_RUNS)
    scans = held_o3_scans()
    reader = PdfPlumberReader()
    found: dict[str, dict[str, list[int]]] = {label: {} for label in OCR_LINE_LABELS}
    held = (
        (name, scans.get(name) or text_words(reader, version, path))
        for name, version, path in reports
    )
    for name, doc in chain(((name, scans[name]) for name in FY2007), held):
        for page in doc.pages:
            lines = printed_lines((page,))
            for label, pages in found.items():
                if starts_a_line(lines, label):
                    pages.setdefault(name.split(":")[1], []).append(page.number)
    assert found == OCR_LINE_LABELS


def september_names() -> tuple[GlyphNames, ...]:
    return records_for(repo().records, SEPTEMBER_SHA, SEPTEMBER.period).glyph_names


def like_shas() -> list[Sha256]:
    return [versions()[f"qcmr:{end}:none"].sha256 for end in LIKE]


def held_file(end: str, sha: Sha256) -> Path:
    folder = os.environ.get(HELD_PDFS)
    if not folder:
        pytest.skip(f"set {HELD_PDFS} to a folder that holds the archived QCMR reports")
    path = Path(folder) / f"qcmr-{end}.pdf"
    assert sha256(path.read_bytes()).hexdigest() == sha
    return path


def test_the_records_of_september_2026_hold_448_names_of_seven_fonts() -> None:
    records = september_names()
    assert {record.font: len(record.names) for record in records} == NAMED
    assert sum(len(record.names) for record in records) == 448
    assert {record.like for record in records} == {tuple(like_shas())}


def test_the_glyph_names_of_september_2026_are_what_the_rule_gives(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    saved = held_file("2026-09-30", SEPTEMBER_SHA)
    like = like_shas()
    files = zip(like, LIKE, strict=True)
    store = DictStore({pdf_key(sha): held_file(end, sha).read_bytes() for sha, end in files})
    records, unnamed = glyphs_command(store, PdfPlumberReader(), saved, like)
    assert records == september_names()
    assert {(each.font, each.code, each.pages, each.why.value) for each in unnamed} == UNNAMED
    committed = REPO / RECORDS_PATH / "qcmr" / f"{SEPTEMBER.stem()}.toml"
    monkeypatch.setattr(cli, "s3_store", lambda settings: store)
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    march, june = like
    assert cli.main(["glyphs", str(saved), "--like", march, "--like", june]) == 0
    assert capsys.readouterr() == (committed.read_text(encoding="utf-8"), "")


def test_each_digit_of_september_2026_is_named_by_both_like_files() -> None:
    reader = PdfPlumberReader()

    def fonts(end: str, sha: Sha256) -> tuple[CodedFont, ...]:
        return reader.fonts(held_file(end, sha).read_bytes())

    own = fonts("2026-09-30", SEPTEMBER_SHA)
    names = {(each.font, code): text for each in september_names() for code, text in each.names}
    printed = {
        (font.name, code): names[font.name, code]
        for font in own
        for code, pages in font.printed
        if COVER_AND_TABLES & set(pages)
    }
    numbers = {at: text for at, text in printed.items() if text in OF_A_NUMBER}
    shown = {font: {text for (of, _), text in numbers.items() if of == font} for font, _ in numbers}
    assert shown == PRINTED
    for sha, end in zip(like_shas(), LIKE, strict=True):
        records, _ = propose_names(SEPTEMBER_SHA, own, {sha: fonts(end, sha)})
        alone = {(each.font, code): text for each in records for code, text in each.names}
        assert {at: alone.get(at) for at in numbers} == numbers, end


def test_the_cover_of_september_2026_prints_its_period() -> None:
    pdf = held_file("2026-09-30", SEPTEMBER_SHA).read_bytes()
    reader = PdfPlumberReader()
    read = confirm_period("qcmr", reader.page1_text(pdf, september_names()), SEPTEMBER, ())
    assert read == Period(date(2026, 7, 1), date(2026, 9, 30))
    unread = confirm_period("qcmr", reader.page1_text(pdf), SEPTEMBER, ())
    assert isinstance(unread, Finding)
    assert unread.code == "period_unreadable"


@cache
def held_city_reports() -> dict[str, CheckedEdition]:
    folder = os.environ.get(HELD_CITY_PDFS)
    if not folder:
        pytest.skip(f"set {HELD_CITY_PDFS} to the folder of the City's archived collections")
    pdfs = {
        Sha256(sha256(data).hexdigest()): data
        for data in (path.read_bytes() for path in Path(folder).glob("*.pdf"))
    }
    reader = PdfPlumberReader()
    parsed = []
    for version in versions().values():
        if version.edition.series == collections_city.TABLE:
            job = ParseJob(version.sha256, collections_city.TABLE, ())
            words = reader.words(pdfs[version.sha256], version.sha256, ())
            parsed.append(run_parse_job(job, words, parse_context(job, repo())))
    checked = check_all(parsed, repo())
    return {
        each.version.edition.id(): each
        for each in checked
        if each.dataset == collections_city.TABLE
    }


def city_table(edition: CheckedEdition) -> Table:
    (document,) = edition.parsed
    (table,) = document.tables
    return table


def test_each_inventoried_city_edition_parses() -> None:
    reports = held_city_reports()
    inventoried = [name for name in reports if name <= LAST_INVENTORIED_CITY]
    assert (len(inventoried), len(reports)) == (143, 147)
    for name, edition in reports.items():
        (document,) = edition.parsed
        assert isinstance(document.result, Parsed), (name, document.result)
        assert [f for f in document.result.findings if f.severity is Severity.BLOCK] == [], name


def test_each_of_the_96_old_cells_fails_its_sum_and_its_record_is_used() -> None:
    header, *lines = (
        line.split("\t") for line in OLD_CITY_CELLS.read_text(encoding="utf-8").splitlines()
    )
    cells = [dict(zip(header, line, strict=True)) for line in lines]
    assert len(cells) == 96
    reports = {
        each.version.edition.period.end.isoformat()[:7]: each
        for each in held_city_reports().values()
    }
    records = set()
    for cell in cells:
        edition = reports[cell["month"]]
        labels = {row.key: row.label.norm for row in city_table(edition).rows}
        ((_, record),) = [
            (failure, record)
            for failure, record in edition.gate.covered
            if failure.key.check_id == cell["sum"]
            and failure.key.column == cell["column"]
            and failure.total.page == int(cell["page"])
            and failure.residual == Decimal(cell["residual"])
            and labels[failure.total.row].startswith(normalize_label(cell["row"]))
        ]
        records.add(record)
    assert len(records) == 74
    assert [*Counter(ack for _, ack in reports["2021-06"].gate.covered).values()] == [8]
    for name, edition in held_city_reports().items():
        assert (edition.gate.unused, edition.gate.double_covered) == ((), ()), name


def test_every_cell_of_the_held_city_reports_matches_the_old_release() -> None:
    used: Counter[str] = Counter()
    compared = {
        name: city_table(edition)
        for name, edition in held_city_reports().items()
        if name in old_rows(CITY)
    }
    assert len(compared) == 143
    for name, table in compared.items():
        for difference in differences(name, table, used):
            resolve(difference, used)
    assert used == {line["id"]: int(line["cells"]) for line in resolved(CITY)}


def test_each_held_city_report_publishes_the_headings_that_are_printed_over_its_years() -> None:
    year = r"(20\d\d|2,0\d\d)"
    month = compile(
        rf"(FOR THE |For the )?M(ONTH|onth) (OF|of) \w+( PRELIMINARY| FINAL| \*\*2)? {year}"
    )
    to_date = compile(rf"FISCAL YEAR TO DATE( \(WITH ACCRUALS\))? {year}")
    unlike = {
        (name, column.name): column.caption
        for name, edition in held_city_reports().items()
        for column in city_table(edition).columns
        if column.name.startswith(("month", "fytd"))
        and column.printed
        and not (month if column.name.startswith("month") else to_date).fullmatch(column.caption)
    }
    october = "collections_city:2018-10-31:none"
    assert unlike == {
        (october, "month"): "October 31,2018 FY 2019 2018",
        (october, "month_prior"): "October 31,2018 FY 2019 2017",
    }


def test_each_held_city_report_passes_its_gate() -> None:
    blocked = {
        name: render_text(edition.report, edition.gate)
        for name, edition in held_city_reports().items()
        if not edition.gate.passed
    }
    assert blocked == {}, blocked


# The 142 are the months to May 2026 (docs/plans/step-09.md, call 2). A later month must parse too.
@pytest.mark.enable_socket
def test_each_inventoried_school_edition_parses() -> None:
    parsed = [each for edition in archived(SCHOOL).values() for each in edition.parsed]
    ends = [each.version.edition.period.end for each in parsed]
    school = [each for each in versions().values() if each.edition.series == SCHOOL]
    assert len(set(ends)) == len(ends) == len(school)
    assert len([end for end in ends if end <= date(2026, 5, 31)]) == 142
    unread = {
        each.version.edition.id(): each.result
        for each in parsed
        if not isinstance(each.result, Parsed)
        or any(finding.severity is Severity.BLOCK for finding in each.result.findings)
    }
    assert unread == {}


@pytest.mark.enable_socket
def test_each_school_report_publishes_the_whole_caption_of_each_column() -> None:
    month = r"MONTH OF [A-Z]+(, 20\d\d| 2020| PRELIMINARY| FINAL| \*\*2)? 20\d\d"
    to_date = r"FISCAL YEAR TO DATE( \(WITH ACCRUALS\))? 20\d\d"
    budget = r"(FY20\d\d|Mar-20|May-20) (ORIGINAL |REVISED |ADOPTED |ADAPTED )?BUDGET( ESTIMATES?)?"
    increase = r"INCREASE \(DECREASE\)"
    ended = r"(?i: FINAL|( -)? PRELIM(INARY)?( -as of- [\d/]+)?)?"
    printed = {
        "prior_year_final": rf"JULY, ?20\d\d TO JUNE, ?20\d\d{ended}",
        "budget": budget,
        "revised_budget": budget,
        "current_estimate": r"May 20\d\d CURRENT ESTIMATES",
        "month": month,
        "month_prior": month,
        "month_increase": increase,
        "fytd_pre_accrual": to_date,
        "fytd_prior_pre_accrual": to_date,
        "net_accrual": r"NET ACCRUALS 20\d\d",
        "net_accrual_prior": r"NET ACCRUALS 20\d\d",
        "fytd": to_date,
        "fytd_prior": to_date,
        "increase": increase,
        "remaining": r"NECESSARY TO MEET CURRENT ESTIMATES?",
        "pct": r"PCT CURR ESTIM COLL\.",
    }
    unlike = {
        (name, column.name): column.caption
        for name, edition in archived(SCHOOL).items()
        for document in edition.parsed
        for table in document.tables
        for column in table.columns
        if column.printed and not compile(printed[column.name]).fullmatch(column.caption)
    }
    assert unlike == {
        (f"{SCHOOL}:2016-10-31:none", "budget"): "FY2017 BUDGET ESTIMAT",
        (f"{SCHOOL}:2022-12-31:none", "pct"): "PCT TO MEET CURRENT ESTIMATE",
    }


@pytest.mark.enable_socket
def test_every_cell_of_the_school_reports_matches_the_old_release() -> None:
    reports = archived(SCHOOL)
    used: Counter[str] = Counter()
    for name, old in old_rows(SCHOOL).items():
        ((table,),) = [document.tables for document in reports[name].parsed]
        assert {int(row["page"]) for row in old} <= {row.page for row in table.rows}, name
        for difference in differences(name, table, used):
            resolve(difference, used)
    assert len(old_rows(SCHOOL)) == 142
    assert used == {line["id"]: int(line["cells"]) for line in resolved(SCHOOL)}


@pytest.mark.enable_socket
def test_the_use_and_occupancy_sums_of_april_and_november_2016_need_no_acknowledgment() -> None:
    for end in ("2016-04-30", "2016-11-30"):
        report = archived(SCHOOL)[f"{SCHOOL}:{end}:none"]
        sums = [
            result
            for result in report.report.results
            if result.key.check_id == "years_add_to_tax_total"
            and result.key.row == RowKey.of(line="total", tax="use_and_occupancy")
        ]
        assert {result.outcome for result in sums} == {Outcome.PASS}
        assert len(sums) == 9
        assert report.gate.covered == ()


NEW_LINES = REPO / "docs/evidence/step-10/new-lines.tsv"


def new_lines(report: SeriesReport, editions: Sequence[CheckedEdition]) -> set[tuple[str, ...]]:
    """Name each cell that meets no earlier one, though an earlier report prints its period.

    A zone of the transfer tax is a table of its own, and one report prints months, quarters and
    years that end on one day.
    """
    met = {
        (key.doc_sha256, key.table, key.row, key.column)
        for key in (each.result.key for each in report.comparisons)
    }
    first: dict[tuple[str | None, date | None, date], str] = {}
    lines: set[tuple[str, ...]] = set()
    for edition in sorted(editions, key=lambda each: each.version.edition.period.end):
        name = edition.version.edition.id()
        for table in (table for document in edition.parsed for table in document.tables):
            zone = dict(table.id.instance).get("zone")
            for row, column, cell, subject in fixed_cells(edition.version, table, ()):
                known = first.setdefault((zone, subject.start, subject.end), name)
                at = edition.version.sha256, table.id, row.key, column
                if known != name and isinstance(cell, Amount) and at not in met:
                    lines.add((name, str(row.page), str(row.key), column, str(subject.end.year)))
    return lines


@pytest.mark.enable_socket
@pytest.mark.parametrize(
    ("series", "equal", "differ"),
    [(BIRT, 60, 4_280), (SALES, 213, 19), (RESIDENCY, 1_163, 3), ("rtt", 3_308, 263)],
)
def test_last_years_cells_meet_this_years_prior_columns(
    series: str, equal: int, differ: int
) -> None:
    editions = tuple(archived(series).values())
    (report,) = compare_editions(editions, ())
    outcomes = Counter(each.result.outcome for each in report.comparisons)
    assert outcomes == {Outcome.PASS: equal, Outcome.FAIL: differ}
    assert {each.result.severity for each in report.comparisons} == {Severity.WARN}
    if series == SALES:
        own, restated = f"{SALES}:2018-06-30:none", f"{SALES}:2020-06-30:none"
        (wholesale,) = [
            each.result
            for each in report.comparisons
            if (each.earlier.edition.id(), each.later.edition.id()) == (own, restated)
            and each.result.key.row == RowKey.of(sector="wholesale")
        ]
        assert (wholesale.outcome, wholesale.total.value, wholesale.residual) == (
            Outcome.FAIL,
            Decimal(25_816_577),
            Decimal(25_816_577 - 25_816_922),
        )
    with NEW_LINES.open(encoding="utf-8", newline="") as file:
        listed = {
            (line["edition"], line["page"], line["row"], line["column"], line["year"])
            for line in DictReader(file, delimiter="\t")
            if line["edition"].startswith(f"{series}:")
        }
    assert new_lines(report, editions) == listed


@pytest.mark.enable_socket
def test_each_report_of_the_transfer_tax_passes_with_its_acknowledged_sums() -> None:
    gates = {
        str(edition.version.edition.period.end): edition.gate
        for edition in archived("rtt").values()
    }
    assert [end for end, gate in gates.items() if not gate.passed] == []
    assert {end: len(gate.covered) for end, gate in gates.items() if gate.covered} == {
        "2016-06-30": 1,
        "2021-12-31": 4,
        "2022-03-31": 6,
        "2022-09-30": 4,
        "2022-12-31": 4,
        "2023-03-31": 4,
        "2025-03-31": 2,
    }
    assert len(gates) == 60


@pytest.mark.enable_socket
def test_the_two_zone_totals_print_the_same_in_every_column() -> None:
    with (REPO / "docs/evidence/step-10/rtt-pages.tsv").open(encoding="utf-8", newline="") as file:
        listed = Counter(
            {
                (line["edition"], int(line["page"]), f"rtt_{line['form']}"): int(line["columns"])
                for line in DictReader(file, delimiter="\t")
            }
        )
    ties: Counter[tuple[str, int, str]] = Counter()
    for name, edition in archived("rtt").items():
        tables = [table for document in edition.parsed for table in document.tables]
        pages = {table.id: {row.page for row in table.rows} for table in tables}
        covered = {result.key for result, _ in edition.gate.covered}
        for tie in edition.report.results:
            if tie.key.check_id == "zone_totals_agree":
                assert (tie.outcome, tie.residual, tie.key in covered) == (Outcome.PASS, 0, False)
                ((page,),) = {tuple(pages[part.table]) for part in (tie.total, *tie.parts)}
                ties[name, page, tie.total.table.name] += 1
    assert ties == listed
    assert (len(ties), ties.total()) == (126, 1_086)


@pytest.mark.enable_socket
def test_each_dash_read_as_zero_in_the_transfer_tax_is_in_a_passing_sum() -> None:
    ruled = proven = 0
    for edition in archived("rtt").values():
        zeros = {
            (table.id, row.key, column.name)
            for document in edition.parsed
            for table in document.tables
            for row in table.rows
            for column, cell in zip(table.columns, row.cells, strict=True)
            if isinstance(cell, Dash) and cell.rule_id
        }
        alone: set[tuple[TableId, RowKey, str]] = set()
        for result in edition.report.results:
            operands = (result.total, *result.parts)
            read = {(each.table, each.row, each.column) for each in operands} & zeros
            if result.outcome is Outcome.PASS and any(each.value for each in operands):
                alone |= read if len(read) == 1 else set()
        ruled += len(zeros)
        proven += len(alone)
    assert (ruled, proven) == (157, 157)

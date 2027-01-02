import os
import shutil
from collections import defaultdict
from datetime import date
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from types import ModuleType

import pytest
from packages.datadesk.tests.fixtures.cash import RUNS as CASH_RUNS
from packages.datadesk.tests.fixtures.o2 import RUNS as O2_RUNS
from packages.datadesk.tests.fixtures.o3 import CANARY_RUN as O3_CANARY_RUN
from packages.datadesk.tests.fixtures.o3 import HELD_SCAN_RUN as O3_HELD_SCAN_RUN
from packages.datadesk.tests.fixtures.o3 import RUNS as O3_RUNS
from packages.datadesk.tests.fixtures.o3 import SCAN_RUNS as O3_SCAN_RUNS
from packages.datadesk.tests.fixtures.p1 import OLDER_RUNS, RUNS, SCAN_RUNS, TEXT_RUNS
from packages.datadesk.tests.fixtures.scans import RUNS as SCAN_TABLE_RUNS
from packages.datadesk.tests.shell.fakes import DictCache, DictStore
from tests.bib_statements import SCAN_PAGES, STATEMENT_PAGES
from tests.test_bib_history_rows import edition as bib_edition
from tests.test_bib_history_scans import RUNS as BIB_SCAN_RUNS
from tests.test_fy2007_pages import FY2007, TABLE_PAGES, WORD_FIXTURES, upright
from tests.wage_reports import SCAN as WAGE_SCAN
from tests.wage_reports import WAGE

from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from datadesk.core.codec import render_fixture
from datadesk.core.fetch import INDEX_PATH, pdf_key
from datadesk.core.index import parse_index
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.cli import FIXTURE_FOLDER, fixture_command
from datadesk.shell.gather import ACKS_PATH, CATALOG_PATH, RECORDS_PATH, REGISTRY_PATH, ROWS_PATH

REPO = Path(__file__).parents[1]
FIXTURES = REPO / FIXTURE_FOLDER
HELD_PDFS = {
    "qcmr": "DATADESK_HELD_PDFS",
    "bib": "DATADESK_HELD_BIB_PDFS",
    "collections_city": "DATADESK_HELD_CITY_PDFS",
    "collections_school": "DATADESK_HELD_SCHOOL_PDFS",
    "birt_sector": "DATADESK_HELD_BIRT_PDFS",
    "sales_sector": "DATADESK_HELD_SALES_PDFS",
    "wage_residency": "DATADESK_HELD_RESIDENCY_PDFS",
    "rtt": "DATADESK_HELD_RTT_PDFS",
    "wage_industry": "DATADESK_HELD_WAGE_PDFS",
    "supplemental": "DATADESK_HELD_SUPPLEMENTAL_PDFS",
}
# Fact 7 of docs/plans/step-07.md: the P-1 pages of these 20 editions draw their glyphs a quarter
# turn round, and the reader reads them upright.
SIDEWAYS = ("2014-03-31", "2015-06-30"), ("2015-12-31", "2019-03-31")
READ_AT_ROTATION_0 = ("2014-03-31", "2015-09-30"), ("2020-03-31", "2020-06-30")
# The records of S7-D turn FY2008 Q1 and Q2 by 0, and the frame of FY2011 Q2 is its /Rotate 270
# plus a quarter turn (docs/deviations/step-07.md, "A record's turn"). So these three draw in 0.
SCANS_AT_ROTATION_0 = (("2007-09-30", "2007-12-31"), ("2010-12-31", "2010-12-31"))
SEPTEMBER_2026 = "qcmr:2026-09-30:none"
TITLE = ["TABLE", "P-1", "QUARTERLY", "CITY", "MANAGERS", "REPORT"]


def fixture(stem: str) -> ModuleType:
    return import_module(f"{FIXTURE_FOLDER.replace('/', '.')}.{stem}")


def held_fixtures(series: str) -> dict[str, bytes]:
    return {path.name: path.read_bytes() for path in sorted(FIXTURES.glob(f"{series}_*.py"))}


def held_text_fixtures() -> dict[str, bytes]:
    scans = {f"{stem(edition, page)}.py" for edition, page, _ in scan_pages()}
    scans |= scan_table_fixtures() | o3_scan_fixtures() | fixtures_of_fy2007()
    return {name: data for name, data in held_fixtures("qcmr").items() if name not in scans}


def bib_scan_pages() -> set[tuple[int, int]]:
    return SCAN_PAGES | {
        (year, page)
        for year, (first, last) in BIB_SCAN_RUNS.items()
        for page in range(first, last + 1)
    }


def bib_scan_fixtures() -> set[str]:
    return {f"bib_{year}_06_30_adopted_p{page}.py" for year, page in bib_scan_pages()}


def held_bib_text_fixtures() -> dict[str, bytes]:
    return {
        name: data for name, data in held_fixtures("bib").items() if name not in bib_scan_fixtures()
    }


def held_wage_text_fixtures() -> dict[str, bytes]:
    scans = {f"{report.stem()}.py" for report in WAGE_SCAN}
    return {name: data for name, data in held_fixtures(WAGE).items() if name not in scans}


def stem(edition: str, page: int) -> str:
    series, end, stage = edition.split(":")
    edition_part = "_".join([series, end.replace("-", "_"), *([] if stage == "none" else [stage])])
    return f"{edition_part}_p{page}"


def quarter_start(edition: str) -> date:
    end = date.fromisoformat(edition.split(":")[1])
    return date(end.year, end.month - 2, 1)


def within(edition: str, spans: tuple[tuple[str, str], ...]) -> bool:
    return any(first <= edition.split(":")[1] <= last for first, last in spans)


def p1_pages() -> list[tuple[str, int, int]]:
    commentary = [
        (run.edition, run.commentary, 90 if run.edition == SEPTEMBER_2026 else 0)
        for run in RUNS
        if run.commentary is not None
    ]
    grid = [(run.edition, page, 90) for run in RUNS for page in run.grid]
    return commentary + grid


def older_grid_pages() -> list[tuple[str, int, int]]:
    return [
        (run.edition, page, 0 if within(run.edition, READ_AT_ROTATION_0) else 90)
        for run in OLDER_RUNS
        for page in run.grid
    ]


def scan_pages() -> list[tuple[str, int, int]]:
    return [
        (run.edition, page, 0 if within(run.edition, SCANS_AT_ROTATION_0) else 90)
        for run in SCAN_RUNS
        for page in run.grid
    ]


def sideways_pages() -> list[tuple[str, int, int]]:
    return [page for page in older_grid_pages() if within(page[0], SIDEWAYS)]


@pytest.mark.parametrize(("series", "variable"), HELD_PDFS.items(), ids=HELD_PDFS)
def test_each_word_fixture_regenerates_byte_identical(
    tmp_path: Path, series: str, variable: str
) -> None:
    saved = os.environ.get(variable)
    if not saved:
        pytest.skip(f"set {variable} to a folder of the archived PDFs of {series}")
    held_bytes = [path.read_bytes() for path in sorted(Path(saved).glob("*.pdf"))]
    pdfs = {Sha256(sha256(data).hexdigest()): data for data in held_bytes}
    root = tmp_path / "checkout"
    for path in (CATALOG_PATH, INDEX_PATH):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / path, root / path)
    for folder in (REGISTRY_PATH, ROWS_PATH, RECORDS_PATH, ACKS_PATH):
        shutil.copytree(REPO / folder, root / folder)
    held = {
        "qcmr": held_text_fixtures(),
        "bib": held_bib_text_fixtures(),
        WAGE: held_wage_text_fixtures(),
    }.get(series, held_fixtures(series))
    pages: dict[Sha256, list[int]] = defaultdict(list)
    for name in held:
        module = fixture(name.removesuffix(".py"))
        pages[module.SHA].append(module.PAGE.number)
    unheld = sorted(sha for sha in pages if sha not in pdfs)
    assert unheld == [], f"no held folder holds a PDF with these shas: {unheld}"
    store = DictStore({pdf_key(sha): data for sha, data in pdfs.items()})
    for sha, numbers in sorted(pages.items()):
        pages_text = ",".join(str(number) for number in numbers)
        fixture_command(store, PdfPlumberReader(), DictCache(), root, sha=sha, pages=pages_text)
    written = {path.name: path.read_bytes() for path in sorted((root / FIXTURE_FOLDER).iterdir())}
    assert sorted(written) == sorted(held)
    assert [name for name in held if written[name] != held[name]] == []


def test_each_word_fixture_is_the_text_render_fixture_writes_of_its_page() -> None:
    held = {series: held_fixtures(series) for series in HELD_PDFS}
    assert {series: len(names) for series, names in held.items()} == {
        "qcmr": 171 + 106 + 101 + 7 + 102 + 104 + 65 + 72,
        "bib": 146 + len(STATEMENT_PAGES) + len(SCAN_PAGES),
        "collections_city": 39,
        "collections_school": 17,
        "birt_sector": 2,
        "sales_sector": 3,
        "wage_residency": 5,
        "rtt": 8,
        "wage_industry": 5 + 2,
        "supplemental": 11 + 31 + 33 + 2,
    }
    assert sum(map(len, held.values())) == len(list(FIXTURES.glob("*.py")))
    for names in held.values():
        for name, data in names.items():
            module = fixture(name.removesuffix(".py"))
            assert render_fixture(module.PAGE).encode("utf-8") == data, name


def assert_each_page_has_a_fixture_of_its_indexed_sha(pages: list[tuple[str, int, int]]) -> None:
    index = parse_index((REPO / INDEX_PATH).read_text(encoding="utf-8"))
    for edition, page, rotation in pages:
        module = fixture(stem(edition, page))
        version = index.by_sha(module.SHA)
        assert version is not None, stem(edition, page)
        filed = (version.edition.id(), version.edition.period.start)
        assert filed == (edition, quarter_start(edition)), stem(edition, page)
        assert module.PAGE.number == page
        assert module.PAGE.rotation == rotation, stem(edition, page)
        assert [word.text for word in module.PAGE.words[:2]] == ["TABLE", "P-1"]


def o2_fixtures() -> set[str]:
    return {f"{stem(run.edition, page)}.py" for run in O2_RUNS for page in run.pages}


def o3_fixtures() -> set[str]:
    runs = (*O3_RUNS, O3_CANARY_RUN)
    return {f"{stem(run.edition, page)}.py" for run in runs for page in run.pages}


def cash_fixtures() -> set[str]:
    return {f"{stem(run.edition, page)}.py" for run in CASH_RUNS for page in run.pages}


def scan_table_fixtures() -> set[str]:
    return {
        f"{stem(run.edition, page)}.py"
        for run in SCAN_TABLE_RUNS
        for page in (*run.o2_pages, *run.cash_pages)
    }


def o3_scan_fixtures() -> set[str]:
    runs = (*O3_SCAN_RUNS, O3_HELD_SCAN_RUN)
    return {f"{stem(run.edition, page)}.py" for run in runs for page in run.pages}


def fixtures_of_fy2007() -> set[str]:
    return {f"{name}.py" for name in WORD_FIXTURES}


def table_fixtures() -> set[str]:
    scans = scan_table_fixtures() | o3_scan_fixtures() | fixtures_of_fy2007()
    return o2_fixtures() | o3_fixtures() | cash_fixtures() | scans


def test_the_word_fixtures_are_the_p1_pages_of_the_51_text_runs_and_the_26_scans() -> None:
    pages = [*older_grid_pages(), *p1_pages(), *scan_pages()]
    assert (len(TEXT_RUNS), len(SCAN_RUNS)) == (51, 26)
    p1 = sorted(f"{stem(edition, page)}.py" for edition, page, _ in pages)
    assert p1 == sorted(set(held_fixtures("qcmr")) - table_fixtures())
    assert len(set(held_text_fixtures()) - table_fixtures()) == 119


def test_the_other_qcmr_word_fixtures_are_the_106_pages_of_table_o2() -> None:
    assert len(o2_fixtures()) == 106
    assert o2_fixtures() <= set(held_text_fixtures())
    for name in o2_fixtures():
        module = fixture(name.removesuffix(".py"))
        assert module.PAGE.source.kind is SourceKind.TEXT_LAYER, name


def test_the_qcmr_word_fixtures_of_table_o3_are_its_108_text_pages() -> None:
    assert len(o3_fixtures()) == 101 + 7
    assert o3_fixtures() <= set(held_text_fixtures())
    assert not o3_fixtures() & o2_fixtures()
    for name in o3_fixtures():
        module = fixture(name.removesuffix(".py"))
        assert module.PAGE.source.kind is SourceKind.TEXT_LAYER, name


def test_the_qcmr_word_fixtures_of_the_cash_pages_are_the_102_pages_of_its_51_text_runs() -> None:
    assert (len(CASH_RUNS), len(cash_fixtures())) == (51, 102)
    assert cash_fixtures() <= set(held_text_fixtures())
    assert not cash_fixtures() & (o2_fixtures() | o3_fixtures())
    index = parse_index((REPO / INDEX_PATH).read_text(encoding="utf-8"))
    for run in CASH_RUNS:
        for page in run.pages:
            module = fixture(stem(run.edition, page))
            version = index.by_sha(module.SHA)
            assert version is not None and version.edition.id() == run.edition, run.edition
            assert module.PAGE.source.kind is SourceKind.TEXT_LAYER, run.edition
            assert {"CASH", "FLOW", "PROJECTIONS"} <= {word.text for word in module.PAGE.words}


def test_each_p1_page_of_the_21_runs_has_a_fixture_of_its_indexed_sha() -> None:
    pages = p1_pages()
    assert (len(pages), sum(rotation == 90 for _, _, rotation in pages)) == (59, 43)
    assert_each_page_has_a_fixture_of_its_indexed_sha(pages)


def test_each_grid_page_of_the_30_older_runs_has_a_fixture_of_its_indexed_sha() -> None:
    pages = older_grid_pages()
    assert (len(pages), sum(rotation == 90 for _, _, rotation in pages)) == (60, 42)
    assert_each_page_has_a_fixture_of_its_indexed_sha(pages)


def test_each_p1_page_of_the_26_scans_has_an_ocr_fixture_of_its_indexed_sha() -> None:
    pages = scan_pages()
    assert (len(pages), sum(rotation == 90 for _, _, rotation in pages)) == (52, 46)
    assert_each_page_has_a_fixture_of_its_indexed_sha(pages)
    for edition, page, _ in pages:
        assert fixture(stem(edition, page)).PAGE.source.kind is SourceKind.OCR


def test_each_table_page_of_the_four_fy2007_reports_has_an_ocr_fixture_of_its_indexed_sha() -> None:
    assert len(fixtures_of_fy2007()) == 72
    index = parse_index((REPO / INDEX_PATH).read_text(encoding="utf-8"))
    for edition in FY2007:
        numbers = {page for pages in TABLE_PAGES[edition].values() for page in pages}
        for page, turn in upright(edition, numbers):
            module = fixture(stem(edition, page))
            version = index.by_sha(module.SHA)
            assert version is not None and version.edition.id() == edition, edition
            assert (module.PAGE.number, module.PAGE.rotation) == (page, turn), edition
            assert module.PAGE.source.kind is SourceKind.OCR, (edition, page)


def test_each_table_page_of_the_five_bib_scans_has_an_ocr_fixture_of_its_indexed_sha() -> None:
    index = parse_index((REPO / INDEX_PATH).read_text(encoding="utf-8"))
    names = bib_scan_fixtures()
    held = len(names), len(held_bib_text_fixtures())
    assert held == (39 + len(SCAN_PAGES), 107 + len(STATEMENT_PAGES))
    assert names <= set(held_fixtures("bib"))
    for year, page in sorted(bib_scan_pages()):
        name = f"bib_{year}_06_30_adopted_p{page}"
        module = fixture(name)
        version = index.by_sha(module.SHA)
        assert version is not None, name
        assert version.edition.id() == bib_edition(year), name
        assert (module.PAGE.number, module.PAGE.rotation) == (page, 0), name
        assert module.PAGE.source.kind is SourceKind.OCR, name


def test_each_statement_fixture_is_a_text_page_of_its_indexed_book() -> None:
    index = parse_index((REPO / INDEX_PATH).read_text(encoding="utf-8"))
    for year, page in STATEMENT_PAGES:
        module = fixture(f"bib_{year}_06_30_adopted_p{page}")
        version = index.by_sha(module.SHA)
        assert version is not None and version.edition.id() == bib_edition(year), (year, page)
        assert (module.PAGE.number, module.PAGE.rotation) == (page, 0), year
        assert module.PAGE.source.kind is SourceKind.TEXT_LAYER, (year, page)


def test_each_sideways_p1_page_has_a_fixture_of_whole_words_read_upright() -> None:
    pages = sideways_pages()
    assert len(pages) == 40
    for edition, page, _ in pages:
        words = fixture(stem(edition, page)).PAGE.words
        assert [word.text for word in words[: len(TITLE)]] == TITLE, stem(edition, page)
    counts = {
        name: len(fixture(name).PAGE.words)
        for name in ("qcmr_2014_03_31_p43", "qcmr_2015_12_31_p35")
    }
    assert counts == {"qcmr_2014_03_31_p43": 593, "qcmr_2015_12_31_p35": 593}


def test_no_word_of_the_p1_pages_holds_a_font_code() -> None:
    for edition, page, _ in [*older_grid_pages(), *p1_pages()]:
        words = fixture(stem(edition, page)).PAGE.words
        assert [word.text for word in words if "(cid:" in word.text] == [], stem(edition, page)


def test_no_word_of_the_fixtures_of_september_2026_holds_a_font_code() -> None:
    pages = {
        page
        for run in (*O2_RUNS, *O3_RUNS, *CASH_RUNS)
        if run.edition == SEPTEMBER_2026
        for page in run.pages
    } | {page for edition, page, _ in p1_pages() if edition == SEPTEMBER_2026}
    assert pages == {*range(20, 32), 34, 35, 36, 86, 87}
    held = {name for name in held_text_fixtures() if name.startswith("qcmr_2026_09_30_")}
    assert held == {f"{stem(SEPTEMBER_2026, page)}.py" for page in pages}
    coded = {
        page: [
            word.text
            for word in fixture(stem(SEPTEMBER_2026, page)).PAGE.words
            if "(cid:" in word.text
        ]
        for page in pages
    }
    assert coded == {page: [] for page in pages}


def test_the_qcmr_word_fixtures_of_the_26_scans_are_their_104_cash_and_o2_pages() -> None:
    assert (len(SCAN_TABLE_RUNS), len(scan_table_fixtures())) == (26, 104)
    assert not scan_table_fixtures() & (o2_fixtures() | o3_fixtures() | cash_fixtures())
    assert not scan_table_fixtures() & o3_scan_fixtures()
    index = parse_index((REPO / INDEX_PATH).read_text(encoding="utf-8"))
    for run in SCAN_TABLE_RUNS:
        for page in (*run.o2_pages, *run.cash_pages):
            module = fixture(stem(run.edition, page))
            version = index.by_sha(module.SHA)
            assert version is not None and version.edition.id() == run.edition, run.edition
            assert module.PAGE.number == page, run.edition
            assert module.PAGE.source.kind is SourceKind.OCR, (run.edition, page)

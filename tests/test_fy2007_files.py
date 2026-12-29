import csv
import os
from datetime import date
from hashlib import sha256
from pathlib import Path

import pytest
from tests.test_fy2007_pages import (
    BALANCES,
    CASH,
    DECEMBER,
    FY2007,
    O2,
    O3,
    P1,
    PAGES,
    SEPTEMBER,
    checked_fy2007,
)
from tests.test_held_reports import HELD_PDFS, archived_scan
from tests.test_panel_reads import PANEL, batch_cells, held_deps
from tests.test_qcmr_names import repo
from tests.test_registry_data import REPO, versions

from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.domain import Period, Via
from datadesk.core.ocr import OCR_PREFIX, ocr_pages
from datadesk.core.panel.cells import before_the_panel
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.records import records_for
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.gather import RECORDS_PATH
from datadesk.shell.run_panel import score_command

MARCH, JUNE = FY2007[2:]
MEDIA = "https://www.phila.gov/media"
FILES = {
    SEPTEMBER: (
        "0982cbda9888f79abd22049590eef307fa39cba8606cfe710a9cfeee55e559ab",
        date(2006, 7, 1),
        "https://web.archive.org/web/20101001204541id_/"
        "http://www.phila.gov/finance/pdfs/Quarterly_City_Manag2.pdf",
        Via.WAYBACK,
    ),
    DECEMBER: (
        "da8242369d9c68f3854958837354b807911ba735b633e0431f80b07e044a7ba5",
        date(2006, 10, 1),
        f"{MEDIA}/20201019150548/quarterly-cm-report-200612.pdf",
        Via.PUBLISHER,
    ),
    MARCH: (
        "b46ca89db76f9d2f75bd084556cc228dcc165fa666b1e4d0a9ee3450869534cb",
        date(2007, 1, 1),
        f"{MEDIA}/20201019150555/quarterly-cm-report-200703.pdf",
        Via.PUBLISHER,
    ),
    JUNE: (
        "05696ad2acd46fb37021a054f4005c7de2fbeb3f8f9901b5f3002f8ed1ca3d20",
        date(2007, 4, 1),
        f"{MEDIA}/20201019152612/quarterly-cm-report-200706.pdf",
        Via.PUBLISHER,
    ),
}
TEXT_LAYER = REPO / "docs" / "evidence" / "fy2007" / "text_layer.tsv"
NAMES = {O2: "O-2", O3: "O-3", P1: "P-1", BALANCES: "cash"}
TABLE_PAGES = PAGES | {
    MARCH: {O2: (22, 23), O3: tuple(range(24, 36)), P1: (42, 43), BALANCES: (71, 72)},
    JUNE: {O2: (23, 24), O3: tuple(range(25, 37)), P1: (43, 44), BALANCES: (71, 72)},
}
# The sha256 of the names and the digests of the 37 records files at 5979db7, the commit that
# docs/plans/fy2007.md is built on.
OTHER_RECORDS = "6f53c49ee76d4ab439a464afb88be43fbcd8fb07231161158f6c5b78a9ae0cd1"
UNBOUND = {"missing_row", "unknown_row", "blank_cell"}


def held_file(edition: str) -> Path:
    folder = os.environ.get(HELD_PDFS)
    if not folder:
        pytest.skip(f"set {HELD_PDFS} to a folder that holds the archived QCMR reports")
    return Path(folder) / f"qcmr-{edition.split(':')[1]}.pdf"


def test_index_holds_the_four_fy2007_reports() -> None:
    held = {
        edition: (version.sha256, version.edition.period, version.urls, version.via)
        for edition, version in versions().items()
        if version.edition.series == "qcmr" and version.edition.period.end < date(2007, 9, 30)
    }
    assert held == {
        edition: (sha, Period(start, date.fromisoformat(edition.split(":")[1])), (url,), via)
        for edition, (sha, start, url, via) in FILES.items()
    }


def test_held_fy2007_files_match_the_index() -> None:
    for edition, (sha, _, url, _) in FILES.items():
        path = held_file(edition)
        assert sha256(path.read_bytes()).hexdigest() == sha == versions()[edition].sha256, edition
        saved = (path.parent / "responses.tsv").read_text(encoding="utf-8").splitlines()
        assert f"{url}\t{path.name}" in saved, edition


def test_text_layer_counts_are_the_files_own() -> None:
    with TEXT_LAYER.open(encoding="utf-8") as file:
        lines = list(csv.DictReader(file, delimiter="\t"))
    told = {(each["edition"], each["table"], int(each["page"])): each for each in lines}
    assert len(told) == len(lines) == 72
    assert told.keys() == {
        (edition, NAMES[table], page)
        for edition, tables in TABLE_PAGES.items()
        for table, pages in tables.items()
        for page in pages
    }
    reader = PdfPlumberReader()
    for edition, tables in TABLE_PAGES.items():
        sha = versions()[edition].sha256
        numbers = tuple(sorted(page for pages in tables.values() for page in pages))
        doc = reader.words(held_file(edition).read_bytes(), sha, numbers)
        words = {page.number: len(page.words) for page in doc.pages}
        assert tuple(words) == numbers, edition
        for (of, _, page), line in told.items():
            if of == edition:
                assert (line["doc_sha256"], int(line["words"])) == (sha, words[page]), line


@pytest.mark.enable_socket
def test_no_declared_fy2007_page_lacks_an_envelope() -> None:
    store = held_deps().store
    declared = [
        (edition, page)
        for edition in FY2007
        for version in (versions()[edition],)
        for page in ocr_pages(records_for(repo().records, version.sha256, version.edition.period))
    ]
    assert len(declared) == 36
    for edition, page in declared:
        held = store.list(f"{OCR_PREFIX}{page.doc_sha256}/{page.number}/")
        assert held == (page.key,), (edition, page.number)


def unbound(checked: tuple[CheckedEdition, ...]) -> dict[tuple[str, str], set[str]]:
    six = {
        (each.version.edition.id(), each.dataset): {f.code for f in each.gate.findings} & UNBOUND
        for each in checked
        if each.version.edition.id() in PAGES and each.dataset != P1
    }
    assert len(six) == 6
    return {edition: codes for edition, codes in six.items() if codes}


def test_the_words_of_the_fixtures_of_2006_bind_every_row() -> None:
    assert unbound(checked_fy2007()) == {}


@pytest.mark.enable_socket
def test_editions_of_2006_bind_every_row_or_are_held() -> None:
    store = held_deps().store
    unread = before_the_panel(repo(), batch_cells(), 4)
    documents = []
    for edition in PAGES:
        version = versions()[edition]
        records = records_for(unread.records, version.sha256, version.edition.period)
        for table in (O2, O3, *CASH):
            doc = archived_scan(store, ocr_pages(records.of_tables(frozenset({table}))))
            job = ParseJob(version.sha256, table, ())
            documents.append(run_parse_job(job, doc, parse_context(job, unread)))
    assert unbound(check_all(documents, unread)) == {}


@pytest.mark.enable_socket
def test_score_page_keeps_its_bytes() -> None:
    page = score_command(held_deps(), repo(), REPO)
    assert page.encode() == (PANEL / "scores.md").read_bytes()


def test_fy2007_changes_no_other_records_file() -> None:
    folder = REPO / RECORDS_PATH
    own = {f"qcmr/{versions()[edition].edition.stem()}.toml" for edition in FY2007}
    later = "qcmr/qcmr_2026_09_30.toml"
    held = {
        path.relative_to(folder).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in sorted(folder.rglob("*.toml"))
    }
    assert own <= held.keys()
    assert len(kept := held.keys() - own - {later}) == 37
    others = "".join(f"{name} {digest}\n" for name, digest in held.items() if name in kept)
    assert sha256(others.encode()).hexdigest() == OTHER_RECORDS

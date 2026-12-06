import os
from collections import Counter
from collections.abc import Iterator
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pdfplumber
import pytest
from pdfminer.pdfpage import PDFPage
from pdfplumber.page import Page as PlumberPage
from PIL import Image
from tests.test_registry_data import versions

from checkedtables.refs import Sha256
from datadesk.core.records import Turn
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader

HELD_PDFS = "DATADESK_HELD_PDFS"
READER = PdfPlumberReader()
TITLE = ["TABLE", "P-1", "QUARTERLY", "CITY", "MANAGERS", "REPORT"]
SIDEWAYS_P1 = {"qcmr:2014-03-31:none": (43, 44), "qcmr:2015-12-31:none": (35, 36)}
TWO_TURNED_GLYPHS = {
    ("qcmr:2015-09-30:none", 36): (0, 593),
    ("qcmr:2015-09-30:none", 37): (0, 379),
    ("qcmr:2019-06-30:none", 39): (90, 537),
    ("qcmr:2019-06-30:none", 40): (90, 411),
}


def held_qcmr_reports() -> dict[str, tuple[Sha256, bytes]]:
    folder = os.environ.get(HELD_PDFS)
    if not folder:
        pytest.skip(f"set {HELD_PDFS} to a folder that holds the archived QCMR reports")
    held = {}
    for path in Path(folder).glob("*.pdf"):
        data = path.read_bytes()
        held[Sha256(sha256(data).hexdigest())] = data
    indexed = {name: v.sha256 for name, v in versions().items() if v.edition.series == "qcmr"}
    missing = sorted(name for name, sha in indexed.items() if sha not in held)
    assert missing == [], f"{HELD_PDFS} holds no file of these editions: {missing}"
    return {name: (sha, held[sha]) for name, sha in sorted(indexed.items())}


def run(matrix: tuple[float, ...]) -> str:
    a, b, c, d = matrix[:4]
    if abs(b) > abs(a) and abs(c) > abs(d) and b * c < 0:
        return "up" if b > 0 else "down"
    return "not_sideways"


def each_page(data: bytes) -> Iterator[PlumberPage]:
    document = pdfplumber.open(BytesIO(data))
    for number, built in enumerate(PDFPage.create_pages(document.doc), 1):
        yield PlumberPage(document, built, page_number=number)


def sideways(page: PlumberPage) -> int:
    runs = Counter(run(char["matrix"]) for char in page.chars)
    return max(runs["up"], runs["down"])


def test_no_page_of_an_indexed_qcmr_report_has_near_half_its_glyphs_run_one_way_sideways() -> None:
    reports = held_qcmr_reports()
    assert len(reports) == 76
    near = [
        (name, page.page_number, sideways(page), len(page.chars))
        for name, (_, data) in reports.items()
        for page in each_page(data)
        if page.chars and len(page.chars) <= 4 * sideways(page) <= 3 * len(page.chars)
    ]
    assert near == []


def test_each_p1_page_with_two_turned_glyphs_reads_in_its_own_rotate() -> None:
    reports = held_qcmr_reports()
    for (name, number), (rotation, count) in TWO_TURNED_GLYPHS.items():
        sha, data = reports[name]
        shown = next(page for page in each_page(data) if page.page_number == number)
        assert (shown.rotation, sideways(shown)) == (rotation, 2), (name, number)
        page = READER.words(data, sha, (number,)).page(number)
        assert (page.rotation, len(page.words)) == (rotation, count), (name, number)
        assert [word.text for word in page.words[: len(TITLE)]] == TITLE, (name, number)


def test_each_sideways_p1_page_renders_upright_with_ink_in_its_title_words() -> None:
    reports = held_qcmr_reports()
    for name, numbers in SIDEWAYS_P1.items():
        sha, data = reports[name]
        for page in READER.words(data, sha, numbers).pages:
            image = Image.open(
                BytesIO(READER.render(data, page.number, 72, Turn.NONE).png)
            ).convert("L")
            assert image.size == (round(page.width), round(page.height)), (name, page.number)
            for word in page.words[: len(TITLE)]:
                box = (int(word.box.x0), int(word.box.top), int(word.box.x1), int(word.box.bottom))
                assert image.crop(box).getextrema() == (0, 255), (name, page.number, word.text)

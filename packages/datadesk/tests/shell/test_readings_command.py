from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pytest
from packages.datadesk.tests.shell.fakes import DictStore
from packages.datadesk.tests.shell.test_crops_command import ENVIRON, PDF, SHA, checkout
from PIL import Image, ImageDraw

from checkedtables.kinds import Grade, SourceKind
from checkedtables.records import (
    CorrectedReading,
    PanelReading,
    ReviewedReading,
    UntestedReading,
)
from checkedtables.refs import Box, Sha256
from checkedtables.words import Document
from datadesk.core.context import RepoSnapshot
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period
from datadesk.core.fetch import INDEX_PATH, pdf_key
from datadesk.core.glyphs import CodedFont
from datadesk.core.index import parse_index, render_index
from datadesk.core.records import GlyphNames, Turn
from datadesk.shell import cli
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.cli import ReadingSheet, ReadingsStopped, main, readings_command
from datadesk.shell.gather import ACKS_PATH, RECORDS_PATH, gather_repo
from datadesk.shell.ports import Rendered
from datadesk.shell.report import READING_PAD, reading_caption, reading_crop

SCAN_PDF = b"%PDF-1.4 a scan with no glyph"
SCAN = Sha256(sha256(SCAN_PDF).hexdigest())
DECEMBER = EditionKey("qcmr", Period(date(2007, 10, 1), date(2007, 12, 31)))
SCALE = 200 / 72


class DrawingReader:
    def __init__(self) -> None:
        self.inner = PdfPlumberReader()
        self.calls: list[tuple[int, int, Turn]] = []

    def page1_text(self, pdf: bytes, names: Sequence[GlyphNames] = ()) -> str:
        return self.inner.page1_text(pdf, names)

    def words(
        self, pdf: bytes, sha256: Sha256, pages: Sequence[int], names: Sequence[GlyphNames] = ()
    ) -> Document:
        return self.inner.words(pdf, sha256, pages, names)

    def fonts(self, pdf: bytes) -> tuple[CodedFont, ...]:
        return self.inner.fonts(pdf)

    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered:
        self.calls.append((page, dpi, turn))
        if pdf == SCAN_PDF:
            image = BytesIO()
            Image.new("RGB", (round(792 * SCALE), round(612 * SCALE)), "white").save(image, "PNG")
            return Rendered(image.getvalue(), 792.0, 612.0, 0)
        return self.inner.render(pdf, page, dpi, turn)

    def tool(self) -> str:
        return self.inner.tool()


def reading(id: str, sha: Sha256, page: int, box: str, seen: str, read: str | None) -> str:
    value = "" if read is None else f'reading = "{read}"\n'
    return (
        f'[[reading]]\nid = "{id}"\ndoc_sha256 = "{sha}"\ntable = "qcmr_positions"\n'
        f"page = {page}\nbox = [{box}]\n"
        f'source = "ocr"\nseen = "{seen}"\n{value}reason = "read from the crop"\n\n'
    )


def scan_checkout(root: Path) -> Path:
    checkout(root)
    index = root / INDEX_PATH
    held = parse_index(index.read_text(encoding="utf-8"))
    scan = DocumentVersion(SCAN, DECEMBER, "20080201000000", (), "scan", None, None)
    index.write_text(render_index(ArchiveIndex((scan, *held.versions))), encoding="utf-8")
    records = root / RECORDS_PATH / "qcmr"
    for path in (*(root / RECORDS_PATH).glob("*/*.toml"), *(root / ACKS_PATH).glob("*/*.toml")):
        path.unlink()
    (records / "qcmr_2022_09_30.toml").write_text(
        reading("q3_auditing_1", SHA, 1, "100, 95, 110, 105", "1", "1")
        + reading("q3_mural_8", SHA, 2, "70, 120, 90, 130", "8", None),
        encoding="utf-8",
    )
    (records / "qcmr_2007_12_31.toml").write_text(
        f'[[table_pages]]\nid = "scan_p1"\ndoc_sha256 = "{SCAN}"\ntable = "qcmr_positions"\n'
        'first = 39\nlast = 40\nturn = 90\nreason = "scan"\n\n'
        + reading("fy08_q2_police", SCAN, 40, "300, 200, 330, 210", "6,5B9", "6,589")
        + reading("fy08_q2_fire", SCAN, 39, "300, 220, 330, 230", "1o4", "104")
        + reading("fy08_q2_streets", SCAN, 40, "400, 200, 430, 210", "77", None),
        encoding="utf-8",
    )
    return root


def store() -> DictStore:
    return DictStore({pdf_key(SHA): PDF, pdf_key(SCAN): SCAN_PDF})


def test_the_sheets_hold_each_reading_of_the_records_once_by_edition(tmp_path: Path) -> None:
    root = scan_checkout(tmp_path / "checkout")
    reader = DrawingReader()
    sheets = readings_command(store(), reader, root, folder=tmp_path / "sheets")
    assert sheets == (
        ReadingSheet(
            tmp_path / "sheets" / "qcmr_2007_12_31.png",
            ("fy08_q2_police", "fy08_q2_fire", "fy08_q2_streets"),
        ),
        ReadingSheet(tmp_path / "sheets" / "qcmr_2022_09_30.png", ("q3_auditing_1", "q3_mural_8")),
    )
    repo = gather_repo(root)
    assert isinstance(repo, RepoSnapshot), repo
    ids = [reading.id for file in repo.records.files for reading in file.readings]
    shown = [id for sheet in sheets for id in sheet.readings]
    assert sorted(shown) == sorted(ids)
    assert len(shown) == len(set(shown))
    for sheet in sheets:
        assert Image.open(sheet.path).format == "PNG"
    assert sorted(reader.calls) == [
        (1, 200, Turn.NONE),
        (2, 200, Turn.NONE),
        (39, 200, Turn.QUARTER),
        (40, 200, Turn.QUARTER),
    ]


def test_the_sheets_draw_a_page_in_the_turn_of_its_own(tmp_path: Path) -> None:
    root = scan_checkout(tmp_path / "checkout")
    path = root / RECORDS_PATH / "qcmr" / "qcmr_2007_12_31.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("turn = 90\n", "turn = 90\nother_turns = { 39 = 180 }\n"))
    reader = DrawingReader()
    readings_command(store(), reader, root, folder=tmp_path / "sheets")
    assert {(page, turn) for page, _, turn in reader.calls} >= {
        (39, Turn.HALF),
        (40, Turn.QUARTER),
    }


def test_a_page_between_the_runs_of_a_table_is_drawn_in_the_turn_of_its_own_record(
    tmp_path: Path,
) -> None:
    root = scan_checkout(tmp_path / "checkout")
    path = root / RECORDS_PATH / "qcmr" / "qcmr_2007_12_31.toml"
    around = (
        f'[[table_pages]]\nid = "around"\ndoc_sha256 = "{SCAN}"\ntable = "qcmr_obligations"\n'
        'first = 38\nlast = 41\npages = [38, 41]\nturn = 0\nreason = "scan"\n\n'
    )
    path.write_text(around + path.read_text(encoding="utf-8"), encoding="utf-8")
    reader = DrawingReader()
    readings_command(store(), reader, root, folder=tmp_path / "sheets")
    drawn = {(page, turn) for page, _, turn in reader.calls if page in (39, 40)}
    assert drawn == {(39, Turn.QUARTER), (40, Turn.QUARTER)}


def test_a_reading_crop_is_its_box_and_the_pad_at_200_dpi() -> None:
    page = BytesIO()
    Image.new("RGB", (1700, 2200), "white").save(page, "PNG")
    crop = Image.open(BytesIO(reading_crop(page.getvalue(), Box(100.0, 95.0, 110.0, 105.0), 200)))
    side = (10 + 2 * READING_PAD) * SCALE
    assert abs(crop.width - side) <= 2
    assert abs(crop.height - side) <= 2


def test_a_caption_names_the_reading_what_was_seen_and_a_null_reading() -> None:
    made = ReviewedReading(
        "r1",
        SHA,
        "qcmr_positions",
        3,
        Box(1.0, 2.0, 3.0, 4.0),
        SourceKind.OCR,
        "6,5B9",
        None,
        "the crop",
    )
    assert reading_caption(made) == "r1 page 3: seen '6,5B9' | reading null"
    assert reading_caption(replace(made, reading="6,589")).endswith("| reading 6,589")


PLANNING = Box(499.72, 231.36, 508.07, 237.54)
MARK = (255, 0, 0)


class MarkingReader(DrawingReader):
    def fonts(self, pdf: bytes) -> tuple[CodedFont, ...]:
        return self.inner.fonts(pdf)

    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered:
        drawn = super().render(pdf, page, dpi, turn)
        if (pdf, page) != (SCAN_PDF, 39):
            return drawn
        image = Image.open(BytesIO(drawn.png))
        corners = (PLANNING.x0, PLANNING.top, PLANNING.x1, PLANNING.bottom)
        ImageDraw.Draw(image).rectangle([v * SCALE for v in corners], fill=MARK)
        png = BytesIO()
        image.save(png, "PNG")
        return replace(drawn, png=png.getvalue())


def planning_sheet(folder: Path, kind: str = "correction", **changed: str) -> ReadingSheet:
    root = scan_checkout(folder / "checkout")
    fields = {"seen": '"63"', "reading": '"53"', "read_by": '"owner"', "read_on": "2026-12-11"}
    fields |= changed
    with (root / RECORDS_PATH / "qcmr" / "qcmr_2007_12_31.toml").open(
        "a", encoding="utf-8"
    ) as file:
        file.write(
            f'[[{kind}]]\nid = "fy08_q2_planning"\ndoc_sha256 = "{SCAN}"\n'
            'table = "qcmr_positions"\npage = 39\n'
            f"box = [{PLANNING.x0}, {PLANNING.top}, {PLANNING.x1}, {PLANNING.bottom}]\n"
            f"seen = {fields['seen']}\nreading = {fields['reading']}\n"
            'reason = "ink fills the glyph"\n'
            f"read_by = {fields['read_by']}\nread_on = {fields['read_on']}\n"
        )
    return readings_command(store(), MarkingReader(), root, folder=folder / "sheets")[0]


def test_the_sheet_draws_a_correction_with_its_reader(tmp_path: Path) -> None:
    sheet = planning_sheet(tmp_path / "owner")
    assert sheet == ReadingSheet(
        tmp_path / "owner" / "sheets" / "qcmr_2007_12_31.png",
        ("fy08_q2_police", "fy08_q2_fire", "fy08_q2_streets", "fy08_q2_planning"),
    )
    image = Image.open(sheet.path).convert("RGB")
    marked = Image.new("L", image.size)
    marked.putdata([255 if pixel == MARK else 0 for pixel in image.get_flattened_data()])
    crop = marked.getbbox()
    assert crop is not None, "the sheet holds no crop of the correction's box"
    left, top, right, bottom = crop
    assert abs(right - left - (PLANNING.x1 - PLANNING.x0) * SCALE) <= 2
    assert abs(bottom - top - (PLANNING.bottom - PLANNING.top) * SCALE) <= 2
    for field, value in (
        ("seen", '"83"'),
        ("reading", '"83"'),
        ("read_by", '"a reviewer"'),
        ("read_on", "2026-12-12"),
    ):
        other = planning_sheet(tmp_path / field, **{field: value})
        assert other.path.read_bytes() != sheet.path.read_bytes(), field
    made = CorrectedReading(
        "c1",
        SCAN,
        "qcmr_positions",
        39,
        Box(1.0, 2.0, 3.0, 4.0),
        "63",
        "53",
        "ink",
        "owner",
        date(2026, 12, 11),
    )
    assert reading_caption(made) == (
        "c1 page 39: seen '63' | corrected 53 | read by owner on 2026-12-11"
    )


def test_the_caption_of_an_untested_reading_says_so(tmp_path: Path) -> None:
    box = Box(1.0, 2.0, 3.0, 4.0)
    day = date(2026, 12, 21)
    made = UntestedReading(
        "u1", SCAN, "qcmr_cash_expense", 71, box, "5.6", "5.8", "ink", "owner", day
    )
    assert reading_caption(made) == (
        "u1 page 71: seen '5.6' | untested 5.8 | read by owner on 2026-12-21"
    )
    untested = planning_sheet(tmp_path / "untested", "untested")
    corrected = planning_sheet(tmp_path / "correction")
    assert untested.readings == corrected.readings
    assert untested.path.read_bytes() != corrected.path.read_bytes()


def test_the_caption_of_a_panel_reading_gives_its_grade_and_names_no_reader() -> None:
    box = Box(1.0, 2.0, 3.0, 4.0)
    made = PanelReading(
        "p1", SCAN, "qcmr_cash_expense", 71, box, "5.6", "5.8", Grade.AGREED, (), "code wrote it"
    )
    assert reading_caption(made) == "p1 page 71: seen '5.6' | the panel reads 5.8 | agreed"


def test_a_reading_of_a_file_the_index_lacks_stops_before_any_read(tmp_path: Path) -> None:
    root = scan_checkout(tmp_path / "checkout")
    other = Sha256(sha256(b"unindexed").hexdigest())
    (root / RECORDS_PATH / "qcmr" / "qcmr_2007_09_30.toml").write_text(
        reading("lost", other, 3, "1, 2, 3, 4", "1", "1"), encoding="utf-8"
    )
    empty = DictStore({})
    with pytest.raises(ReadingsStopped, match="lost"):
        readings_command(empty, DrawingReader(), root, folder=tmp_path / "sheets")
    assert not (tmp_path / "sheets").exists()


def test_main_prints_each_sheet_through_hide_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = scan_checkout(tmp_path / "checkout")
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)
    monkeypatch.setattr(cli, "s3_store", lambda settings: store())
    monkeypatch.setattr(cli, "PdfPlumberReader", DrawingReader)
    key = ENVIRON["DATADESK_R2_ACCESS_KEY_ID"]
    assert main(["readings", key]) == 0
    out, err = capsys.readouterr()
    assert out == (
        "wrote $DATADESK_R2_ACCESS_KEY_ID/qcmr_2007_12_31.png: 3 readings\n"
        "wrote $DATADESK_R2_ACCESS_KEY_ID/qcmr_2022_09_30.png: 2 readings\n"
    )
    assert err == ""

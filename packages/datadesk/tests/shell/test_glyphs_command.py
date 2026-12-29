from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import pytest
from packages.datadesk.tests.fixtures.truetype import truetype
from packages.datadesk.tests.shell.fakes import DictStore
from packages.datadesk.tests.shell.pdfs import (
    CODED,
    GLYPHS,
    MAPPED,
    NAMES,
    Embedded,
    codes,
    drawn_pdf,
)

from checkedtables.refs import Sha256
from datadesk.core.domain import ArchiveIndex
from datadesk.core.fetch import pdf_key
from datadesk.core.glyphs import CodedFont, Unnamed, WhyUnnamed, propose_names
from datadesk.core.records import GlyphNames, RecordsFile, RepoRecords
from datadesk.shell import cli
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.cli import main
from datadesk.shell.loaders.records import load_records
from datadesk.shell.ports import EffectError, IntegrityError
from datadesk.shell.run_glyphs import GlyphsStopped, glyphs_command, render_glyph_names

ENVIRON = {
    "DATADESK_R2_ENDPOINT_URL": "http://store.invalid:9000",
    "DATADESK_R2_ACCESS_KEY_ID": "access-key-PLANTED",
    "DATADESK_R2_SECRET_ACCESS_KEY": "secret-key-PLANTED",
    "DATADESK_R2_ARCHIVE_BUCKET": "archive",
}

STEM = "qcmr_2026_09_30"
RECORDS = f"packages/datadesk/src/datadesk/data/records/qcmr/{STEM}.toml"


def printing(font: Embedded, *glyphs: int) -> tuple[Sha256, bytes]:
    text = f"BT /F3 12 Tf 72 720 Td {codes(*glyphs)} Tj ET"
    pdf = drawn_pdf(text, embedded={"/F3": font})
    return Sha256(sha256(pdf).hexdigest()), pdf


SHA, PDF = printing(CODED, 1, 2, 9)
LIKE, LIKE_PDF = printing(MAPPED, 0, 1)
OTHER, OTHER_PDF = printing(
    Embedded(MAPPED.name, truetype(GLYPHS[:3]), {1: "1", 2: '\u00a0\U0001f600\x7f"\\'}), 1
)


def store() -> DictStore:
    return DictStore({pdf_key(LIKE): LIKE_PDF, pdf_key(OTHER): OTHER_PDF})


def saved(folder: Path, body: bytes = PDF) -> Path:
    path = folder / "report.pdf"
    path.write_bytes(body)
    return path


def test_glyphs_gives_the_names_of_each_like_file_and_writes_nothing(tmp_path: Path) -> None:
    bucket = store()
    records, unnamed = glyphs_command(bucket, PdfPlumberReader(), saved(tmp_path), [LIKE])
    assert [(r.doc_sha256, r.font, r.like, dict(r.names)) for r in records] == [
        (SHA, CODED.name, (LIKE,), NAMES)
    ]
    assert unnamed == (Unnamed(CODED.name, 9, (1,), WhyUnnamed.NO_LIKE_GLYPH),)
    ((both,), apart) = glyphs_command(
        bucket, PdfPlumberReader(), saved(tmp_path), [LIKE, OTHER, LIKE]
    )
    assert (both.like, sorted(dict(both.names))) == ((LIKE, OTHER), [0, 1, 3, 4])
    assert [(each.code, each.why) for each in apart] == [
        (2, WhyUnnamed.NAMED_APART),
        (9, WhyUnnamed.NO_LIKE_GLYPH),
    ]
    assert bucket.puts == []


def test_what_glyphs_prints_is_a_records_file_that_loads_as_its_records() -> None:
    texts = ("1", "ffi", "\u00a0", "\U0001f600", '"', "\\", "\x7f", "\n", "\u2019")
    names = tuple(
        GlyphNames(id, SHA, font, (LIKE, OTHER), tuple(enumerate(texts)), "why")
        for id, font in (("g1", CODED.name), ("g2", "AAAAAA+A\nB"))
    )
    left = (Unnamed("AAAAAA+A\nB", 26, (2, 3), WhyUnnamed.NAMED_APART),)
    text = render_glyph_names(names, left)
    assert text.isascii()
    assert text.splitlines()[-1] == '# "AAAAAA+A\\nB" code 26 on p2, p3: named_apart'
    assert '\n2 = "\\u00a0"\n' in text
    loaded = load_records([(RECORDS, text)], ArchiveIndex(()), frozenset())
    assert loaded == RepoRecords((RecordsFile(STEM, (), glyph_names=names),))


def test_fonts_whose_names_differ_in_punctuation_alone_give_records_that_load() -> None:
    like = CodedFont("AAAAAB+A-B", truetype(GLYPHS), tuple(NAMES.items()), ())
    fonts = [
        CodedFont(name, like.program, None, ())
        for name in ("CCCCCC+A-B", "CCCCCC+A-B-2", "CCCCCC+A_B")
    ]
    lent = [like, replace(like, name="A-B-2"), replace(like, name="A_B")]
    records, unnamed = propose_names(SHA, fonts, {LIKE: lent})
    assert [record.font for record in records] == [font.name for font in fonts]
    text = render_glyph_names(records, unnamed)
    loaded = load_records([(RECORDS, text)], ArchiveIndex(()), frozenset())
    assert loaded == RepoRecords((RecordsFile(STEM, (), glyph_names=records),))


def test_glyphs_stops_for_a_file_that_it_does_not_have_or_cannot_read(tmp_path: Path) -> None:
    reader = PdfPlumberReader()
    absent = Sha256("0" * 64)
    for like, said in (
        ([], "no like file"),
        ([LIKE.upper()], "not a sha256"),
        ([absent], f"archive holds no file with sha256 {absent}"),
    ):
        with pytest.raises(GlyphsStopped, match=said):
            glyphs_command(store(), reader, saved(tmp_path), like)
    with pytest.raises(GlyphsStopped, match="cannot be read"):
        glyphs_command(store(), reader, tmp_path / "none.pdf", [LIKE])
    with pytest.raises(IntegrityError, match=f"{pdf_key(LIKE)} holds bytes of sha256 {OTHER}"):
        glyphs_command(DictStore({pdf_key(LIKE): OTHER_PDF}), reader, saved(tmp_path), [LIKE])
    with pytest.raises(EffectError):
        glyphs_command(store(), reader, saved(tmp_path, b"<html></html>"), [LIKE])


def test_main_prints_the_records_file_or_why_there_is_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(cli, "s3_store", lambda settings: store())
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    path = saved(tmp_path)
    assert main(["glyphs", str(path), "--like", LIKE, "--like", OTHER]) == 0
    printed = glyphs_command(store(), PdfPlumberReader(), path, [LIKE, OTHER])
    out, err = capsys.readouterr()
    assert (out, err) == (render_glyph_names(*printed), "")
    assert f'\nlike = ["{LIKE}", "{OTHER}"]\n' in out
    assert main(["glyphs", str(path), "--like", "x"]) == 1
    assert capsys.readouterr() == (
        "",
        "datadesk: 'x' is not a sha256 of 64 lowercase hex characters\n",
    )

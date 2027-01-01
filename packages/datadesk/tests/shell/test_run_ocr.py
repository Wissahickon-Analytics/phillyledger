from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pytest
from packages.datadesk.tests.core.fixtures.textract import TITLE, response
from packages.datadesk.tests.shell.canary import (
    canary_catalog,
    fetched,
    fixture_reader,
    listed,
)
from packages.datadesk.tests.shell.fakes import ArchivedOcr, DictCache, DictStore, FixtureReader
from packages.datadesk.tests.shell.test_fetch_command import INDEX_FILE
from PIL import Image

from checkedtables.refs import Sha256
from checkedtables.words import Document
from datadesk.core.domain import DocumentVersion, EditionKey, Period
from datadesk.core.fetch import pdf_key
from datadesk.core.glyphs import CodedFont
from datadesk.core.index import parse_index, render_index
from datadesk.core.ocr import OCR_CONFIG, OCR_DPI, OcrPage, ocr_envelope, textract_to_document
from datadesk.core.records import GlyphNames, Turn
from datadesk.shell import cli
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.cli import check_command, main
from datadesk.shell.gather import ACKS_PATH, RECORDS_PATH
from datadesk.shell.ports import Deps, EffectError, IntegrityError, PreconditionFailed, Rendered
from datadesk.shell.run_ocr import import_saved, run_ocr

SHADES = (255, 230, 200)
EDITION = EditionKey("qcmr", Period(date(2007, 4, 1), date(2007, 6, 30)))
ARCHIVE = {
    "DATADESK_R2_ENDPOINT_URL": "http://store.invalid:9000",
    "DATADESK_R2_ACCESS_KEY_ID": "access-key-PLANTED",
    "DATADESK_R2_SECRET_ACCESS_KEY": "secret-key-PLANTED",
    "DATADESK_R2_ARCHIVE_BUCKET": "archive",
}
TEXTRACT = {
    "DATADESK_TEXTRACT_ACCESS_KEY_ID": "textract-key-PLANTED",
    "DATADESK_TEXTRACT_SECRET_ACCESS_KEY": "textract-secret-PLANTED",
    "DATADESK_TEXTRACT_REGION": "us-east-1",
}


def scan_pdf(shades: Sequence[int]) -> bytes:
    pages = [Image.new("L", (612, 792), shade) for shade in shades]
    data = BytesIO()
    pages[0].save(data, "PDF", save_all=True, append_images=pages[1:])
    return data.getvalue()


SCAN = scan_pdf(SHADES)
SHA = Sha256(sha256(SCAN).hexdigest())


def scan_pages(turn: Turn) -> tuple[OcrPage, OcrPage]:
    return OcrPage(SHA, 2, turn, OCR_CONFIG), OcrPage(SHA, 3, turn, OCR_CONFIG)


FIRST, SECOND = scan_pages(Turn.QUARTER)


def scan_records(turn: Turn) -> str:
    return f"""
[[word_source]]
id = "scan_ocr"
doc_sha256 = "{SHA}"
pages = []
source = "ocr"
reason = "A scan: no page has a text layer."

[[table_pages]]
id = "scan_p1"
doc_sha256 = "{SHA}"
table = "qcmr_positions"
first = 2
last = 3
turn = {int(turn)}
reason = "A scan: no text to find the TABLE P-1 band."
"""


class ScanReader:
    def __init__(self, inner: FixtureReader) -> None:
        self.inner = inner
        self.drawn: list[tuple[int, int, Turn]] = []

    def page1_text(self, pdf: bytes, names: Sequence[GlyphNames] = ()) -> str:
        return self.inner.page1_text(pdf, names)

    def words(
        self, pdf: bytes, sha256: Sha256, pages: Sequence[int], names: Sequence[GlyphNames] = ()
    ) -> Document:
        assert sha256 != SHA, "a scan's text layer is never read"
        return self.inner.words(pdf, sha256, pages, names)

    def fonts(self, pdf: bytes) -> tuple[CodedFont, ...]:
        return self.inner.fonts(pdf)

    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered:
        self.drawn.append((page, dpi, turn))
        return PdfPlumberReader().render(pdf, page, dpi, turn)

    def tool(self) -> str:
        return self.inner.tool()


def drawn(page: OcrPage) -> Rendered:
    return PdfPlumberReader().render(SCAN, page.number, OCR_DPI, page.turn)


SAVED_CONFIG = "a3b7235bd9eb1755dee8d098dd4e98b7f22810abf199d5db66e9ece5495b442f"
SAVED_FIRST = OcrPage(SHA, 1, Turn.NONE, f"{OCR_CONFIG};render=pymupdf")
SAVED_LAST = replace(SAVED_FIRST, number=3)
ASKED = OcrPage(SHA, 2, Turn.NONE, OCR_CONFIG)


def saved_response(number: int) -> bytes:
    return response(((f"page-{number}", 99.0, (0.1, 0.2, 0.3, 0.1)),))


def save(
    folder: Path, number: int, report: str = "fy07", sha: str = SHA, config: str = SAVED_CONFIG
) -> Path:
    path = folder / report / sha / config / f"page_{number:03d}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(saved_response(number))
    return path


def with_saved_pages(root: Path) -> tuple[Deps, DictStore]:
    deps = with_scan(root, Turn.NONE)
    records = root / RECORDS_PATH / "qcmr" / f"{EDITION.stem()}.toml"
    text = scan_records(Turn.NONE)
    source, run = text.split("[[table_pages]]")
    on_two_runs = run.replace("first = 2", 'first = 1\npages = [1, 3]\nrender = "pymupdf"')
    between = run.replace("last = 3", "last = 2").replace("scan_p1", "scan_o2")
    between = between.replace("qcmr_positions", "qcmr_obligations")
    records.write_text(f"{source}[[table_pages]]{on_two_runs}[[table_pages]]{between}")
    assert isinstance(deps.store, DictStore)
    deps.store.puts.clear()
    return deps, deps.store


def saved_envelope(page: OcrPage) -> bytes:
    return ocr_envelope(page, 612.0, 792.0, 0, saved_response(page.number))


def archived_ocr(pages: Sequence[OcrPage] = (FIRST, SECOND)) -> ArchivedOcr:
    return ArchivedOcr({drawn(page).png: response(TITLE) for page in pages})


def envelope(page: OcrPage) -> bytes:
    image = drawn(page)
    return ocr_envelope(page, image.width, image.height, image.rotation, response(TITLE))


def write_scan_records(root: Path, turn: Turn) -> None:
    for acks in (root / ACKS_PATH).glob(f"*/{EDITION.stem()}.toml"):
        acks.unlink()
    records = root / RECORDS_PATH / "qcmr" / f"{EDITION.stem()}.toml"
    records.write_text(scan_records(turn), encoding="utf-8")


def with_scan(root: Path, turn: Turn = Turn.QUARTER) -> Deps:
    served = listed()
    deps = fetched(root, served, fixture_reader(served), canary_catalog())
    scan = DocumentVersion(SHA, EDITION, "20101001204248", (), "a scan", None, None)
    index = parse_index((root / INDEX_FILE).read_text(encoding="utf-8"))
    (root / INDEX_FILE).write_text(
        render_index(replace(index, versions=(scan, *index.versions))), encoding="utf-8"
    )
    write_scan_records(root, turn)
    assert isinstance(deps.store, DictStore)
    deps.store.objects[pdf_key(SHA)] = SCAN
    assert isinstance(deps.pdf, FixtureReader)
    return replace(deps, pdf=ScanReader(deps.pdf), public=None)


def commanded(
    monkeypatch: pytest.MonkeyPatch,
    root: Path,
    deps: Deps,
    service: ArchivedOcr | None,
    environ: dict[str, str],
) -> list[object]:
    built: list[object] = []

    def textract_ocr(settings: object) -> ArchivedOcr:
        built.append(settings)
        assert service is not None, "no Textract client is built without --spend"
        return service

    monkeypatch.setattr(cli, "s3_store", lambda settings: deps.store)
    monkeypatch.setattr(cli, "PdfPlumberReader", lambda: deps.pdf)
    monkeypatch.setattr(cli, "textract_ocr", textract_ocr)
    for name in (*ARCHIVE, *TEXTRACT):
        monkeypatch.delenv(name, raising=False)
    for name, value in environ.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)
    return built


def plan_line(page: OcrPage, degrees: int) -> str:
    return f"ocr qcmr:2007-06-30:none {SHA[:8]} page {page.number} turn {degrees}: {page.key}"


@pytest.mark.parametrize(
    ("turn", "degrees"),
    [
        pytest.param(Turn.NONE, 0, id="upright_as_fy2008_q1"),
        pytest.param(Turn.QUARTER, 90, id="a_quarter_turn"),
    ],
)
def test_ocr_without_spend_calls_no_service(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    turn: Turn,
    degrees: int,
) -> None:
    deps = with_scan(tmp_path, turn)
    assert isinstance(deps.store, DictStore)
    puts = list(deps.store.puts)
    service = archived_ocr()
    first, second = scan_pages(turn)
    built = commanded(monkeypatch, tmp_path, deps, None, {**ARCHIVE, **TEXTRACT})
    assert main(["ocr"]) == 0
    out, err = capsys.readouterr()
    assert out.splitlines() == [
        plan_line(first, degrees),
        plan_line(second, degrees),
        "2 pages of 1 files lack an envelope, at one call a page",
        "not asked: run again with --spend, which costs money",
    ]
    assert err == ""
    assert (built, service.calls, deps.store.puts) == ([], [], puts)
    assert isinstance(deps.pdf, ScanReader)
    assert deps.pdf.drawn == []


@pytest.mark.parametrize(
    ("turn", "degrees", "size"),
    [
        pytest.param(Turn.NONE, 0, (612, 792), id="upright_as_fy2008_q1"),
        pytest.param(Turn.QUARTER, 90, (792, 612), id="a_quarter_turn"),
    ],
)
def test_ocr_plans_only_declared_pages_that_lack_a_response(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    turn: Turn,
    degrees: int,
    size: tuple[int, int],
) -> None:
    deps = with_scan(tmp_path, turn)
    assert isinstance(deps.store, DictStore)
    first, second = scan_pages(turn)
    deps.store.objects[first.key] = envelope(first)
    puts = list(deps.store.puts)
    service = archived_ocr((first, second))
    commanded(monkeypatch, tmp_path, deps, service, {**ARCHIVE, **TEXTRACT})
    assert main(["ocr", "--spend"]) == 0
    out, err = capsys.readouterr()
    assert out.splitlines() == [
        plan_line(second, degrees),
        "1 pages of 1 files lack an envelope, at one call a page",
        f"wrote {second.key}",
    ]
    assert err == ""
    assert service.calls == [drawn(second).png]
    width, height = Image.open(BytesIO(service.calls[0])).size
    assert (round(width * 72 / OCR_DPI), round(height * 72 / OCR_DPI)) == size
    assert deps.store.puts == [*puts, second.key]
    assert deps.store.objects[second.key] == envelope(second)
    assert main(["ocr", "--spend"]) == 0
    out, _ = capsys.readouterr()
    assert out.splitlines() == ["0 pages of 0 files lack an envelope, at one call a page"]
    assert (len(service.calls), deps.store.puts) == (1, [*puts, second.key])


MIXED_PLAN = [
    plan_line(ASKED, 0),
    "1 pages of 1 files lack an envelope, at one call a page",
    f"saved qcmr:2007-06-30:none {SHA[:8]} page 1 turn 0: {SAVED_FIRST.key}",
    f"saved qcmr:2007-06-30:none {SHA[:8]} page 3 turn 0: {SAVED_LAST.key}",
    "2 pages of 1 files wait for --saved, which calls no service",
]


def test_ocr_lists_the_pages_with_a_saved_response_apart_and_archives_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps, store = with_saved_pages(tmp_path)
    commanded(monkeypatch, tmp_path, deps, None, ARCHIVE)
    assert main(["ocr"]) == 0
    out, err = capsys.readouterr()
    assert out.splitlines() == [
        *MIXED_PLAN,
        "not asked: run again with --spend, which costs money",
    ]
    assert (err, store.puts) == ("", [])


def test_each_saved_response_is_archived_once_in_the_envelope_of_its_page_and_none_is_asked_for(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps, store = with_saved_pages(tmp_path / "checkout")
    saved = tmp_path / "saved"
    for number in (1, 2, 3):
        save(saved, number)
    held = dict(store.objects)
    built = commanded(monkeypatch, tmp_path / "checkout", deps, None, {**ARCHIVE, **TEXTRACT})
    assert main(["ocr", "--saved", str(saved)]) == 0
    out, err = capsys.readouterr()
    assert out.splitlines() == [
        *MIXED_PLAN,
        f"wrote {SAVED_FIRST.key}",
        f"wrote {SAVED_LAST.key}",
    ]
    assert (err, built) == ("", [])
    assert store.puts == [SAVED_FIRST.key, SAVED_LAST.key]
    written = {page.key: saved_envelope(page) for page in (SAVED_FIRST, SAVED_LAST)}
    assert store.objects == {**held, **written}
    pages = [(page, store.objects[page.key]) for page in (SAVED_FIRST, SAVED_LAST)]
    read = textract_to_document(SHA, pages).pages
    assert [(page.number, [word.text for word in page.words]) for page in read] == [
        (1, ["page-1"]),
        (3, ["page-3"]),
    ]
    assert main(["ocr", "--saved", str(saved)]) == 0
    assert "wrote" not in capsys.readouterr().out
    assert store.puts == [SAVED_FIRST.key, SAVED_LAST.key]


def test_spend_asks_for_no_page_whose_response_is_saved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps, store = with_saved_pages(tmp_path)
    service = archived_ocr((ASKED,))
    commanded(monkeypatch, tmp_path, deps, service, {**ARCHIVE, **TEXTRACT})
    assert main(["ocr", "--spend"]) == 0
    assert capsys.readouterr().out.splitlines() == [*MIXED_PLAN, f"wrote {ASKED.key}"]
    assert (service.calls, store.puts) == ([drawn(ASKED).png], [ASKED.key])
    assert main(["ocr", "--spend"]) == 0
    assert (len(service.calls), store.puts) == (1, [ASKED.key])


def test_an_import_with_spend_is_refused_and_builds_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    deps, store = with_saved_pages(tmp_path / "checkout")
    saved = tmp_path / "saved"
    for number in (1, 3):
        save(saved, number)
    built = commanded(monkeypatch, tmp_path / "checkout", deps, None, {**ARCHIVE, **TEXTRACT})
    assert main(["ocr", "--spend", "--saved", str(saved)]) == 2
    assert (built, store.puts) == ([], [])


@pytest.mark.parametrize(
    ("where", "said"),
    [
        pytest.param([], "0 saved responses", id="no_file"),
        pytest.param([{"sha": "b" * 64}], "0 saved responses", id="under_another_sha"),
        pytest.param([{"config": "c" * 64}], "0 saved responses", id="of_another_config"),
        pytest.param([{}, {"report": "again"}], "2 saved responses", id="in_two_reports"),
    ],
)
def test_a_page_with_no_one_saved_response_stops_the_import_before_any_write(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    where: list[dict[str, str]],
    said: str,
) -> None:
    deps, store = with_saved_pages(tmp_path / "checkout")
    saved = tmp_path / "saved"
    save(saved, 1)
    for each in where:
        save(saved, 3, **each)
    (saved / "fy07" / "page_003.json").write_bytes(saved_response(3))
    commanded(monkeypatch, tmp_path / "checkout", deps, None, ARCHIVE)
    assert main(["ocr", "--saved", str(saved)]) == 1
    err = capsys.readouterr().err
    assert err.startswith(f"datadesk: page 3 of {SHA} has {said}")
    assert store.puts == []


def test_a_saved_file_that_is_no_textract_response_stops_the_import_before_any_write(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps, store = with_saved_pages(tmp_path / "checkout")
    saved = tmp_path / "saved"
    save(saved, 1)
    cut = save(saved, 3)
    cut.write_bytes(saved_response(3)[:-9])
    commanded(monkeypatch, tmp_path / "checkout", deps, None, ARCHIVE)
    assert main(["ocr", "--saved", str(saved)]) == 1
    assert str(cut) in capsys.readouterr().err
    assert store.puts == []


def test_an_import_never_writes_over_another_envelope(tmp_path: Path) -> None:
    deps, store = with_saved_pages(tmp_path / "checkout")
    save(tmp_path / "saved", 1)
    other = ocr_envelope(SAVED_FIRST, 612.0, 792.0, 0, response(TITLE))
    store.objects[SAVED_FIRST.key] = other
    with pytest.raises(PreconditionFailed, match=SAVED_FIRST.key):
        import_saved(deps, (SAVED_FIRST,), tmp_path / "saved")
    assert store.objects[SAVED_FIRST.key] == other


def test_one_missing_envelope_closes_its_own_edition_s_gate_alone(tmp_path: Path) -> None:
    deps = with_scan(tmp_path)
    assert isinstance(deps.store, DictStore)
    deps.store.objects[FIRST.key] = envelope(FIRST)
    checked = {each.version.edition.id(): each for each in check_command(deps, tmp_path).checked}
    assert sorted(checked) == [
        "qcmr:2007-06-30:none",
        "qcmr:2026-03-31:none",
        "qcmr:2026-06-30:none",
    ]
    scan = checked.pop("qcmr:2007-06-30:none")
    assert [(f.code, f.subject) for f in scan.gate.findings] == [("ocr_missing", f"{SHA[:8]}:p3")]
    assert not scan.gate.passed
    assert all(each.gate.passed for each in checked.values())
    assert all(each.report.results for each in checked.values())


def test_once_every_envelope_is_archived_the_scan_is_parsed_from_their_words(
    tmp_path: Path,
) -> None:
    deps = with_scan(tmp_path)
    assert isinstance(deps.store, DictStore)
    for page in (FIRST, SECOND):
        deps.store.objects[page.key] = envelope(page)
    checked = {each.version.edition.id(): each for each in check_command(deps, tmp_path).checked}
    (document,) = checked["qcmr:2007-06-30:none"].parsed
    assert document.doc == textract_to_document(
        SHA, [(FIRST, envelope(FIRST)), (SECOND, envelope(SECOND))]
    )
    codes = {f.code for f in checked["qcmr:2007-06-30:none"].gate.findings}
    assert "ocr_missing" not in codes
    assert "parse_failed" in codes


def test_spend_without_the_textract_variables_names_them_and_calls_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    deps = with_scan(tmp_path)
    service = archived_ocr()
    built = commanded(monkeypatch, tmp_path, deps, service, ARCHIVE)
    assert main(["ocr", "--spend"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert err == f"datadesk: set {', '.join(TEXTRACT)} in the environment\n"
    assert (built, service.calls) == ([], [])


def test_a_textract_message_prints_with_every_key_hidden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    class Refusing:
        def analyze(self, page_png: bytes, config: str) -> bytes:
            keys = (*TEXTRACT.values(), ARCHIVE["DATADESK_R2_SECRET_ACCESS_KEY"])
            raise EffectError(f"refused for {' '.join(keys)}")

    deps = with_scan(tmp_path)
    commanded(monkeypatch, tmp_path, deps, None, {**ARCHIVE, **TEXTRACT})
    monkeypatch.setattr(cli, "textract_ocr", lambda settings: Refusing())
    assert main(["ocr", "--spend"]) == 1
    _, err = capsys.readouterr()
    assert err == (
        "datadesk: refused for $DATADESK_TEXTRACT_ACCESS_KEY_ID "
        "$DATADESK_TEXTRACT_SECRET_ACCESS_KEY us-east-1 $DATADESK_R2_SECRET_ACCESS_KEY\n"
    )


def test_run_ocr_reads_each_file_once_and_draws_each_page_in_its_turn(tmp_path: Path) -> None:
    deps = with_scan(tmp_path)
    assert isinstance(deps.store, DictStore)
    service = archived_ocr()
    reads: list[str] = []

    class Counting(DictStore):
        def get(self, key: str) -> bytes:
            reads.append(key)
            return super().get(key)

    counted = replace(deps, store=Counting(deps.store.objects), ocr=service)
    assert run_ocr(counted, (FIRST, SECOND)) == (FIRST.key, SECOND.key)
    assert reads == [pdf_key(SHA)]
    reads.clear()
    assert isinstance(deps.pdf, ScanReader)
    assert deps.pdf.drawn == [(2, 300, Turn.QUARTER), (3, 300, Turn.QUARTER)]
    for page in (FIRST, SECOND):
        assert counted.store.get(page.key) == envelope(page)


def test_each_envelope_holds_the_response_to_its_own_page_s_image_across_two_files() -> None:
    other = scan_pdf((90, 60, 30))
    other_sha = Sha256(sha256(other).hexdigest())
    pdfs = {SHA: SCAN, other_sha: other}
    pages = (FIRST, replace(FIRST, doc_sha256=other_sha))
    reader = PdfPlumberReader()
    images = {
        page: reader.render(pdfs[page.doc_sha256], page.number, OCR_DPI, page.turn)
        for page in pages
    }
    assert len({image.png for image in images.values()}) == 2
    answers = {
        page: response(((page.doc_sha256[:8], 99.0, (0.1, 0.1, 0.1, 0.1)),)) for page in pages
    }
    service = ArchivedOcr({images[page].png: answers[page] for page in pages})
    store = DictStore({pdf_key(sha): pdf for sha, pdf in pdfs.items()})
    deps = Deps(None, store, reader, DictCache(), None, service)
    assert run_ocr(deps, pages) == tuple(page.key for page in pages)
    read = [textract_to_document(page.doc_sha256, [(page, store.get(page.key))]) for page in pages]
    assert [[word.text for word in doc.pages[0].words] for doc in read] == [
        [SHA[:8]],
        [other_sha[:8]],
    ]
    assert service.calls == [images[page].png for page in pages]


def test_run_ocr_refuses_other_bytes_under_a_file_s_key_before_any_call(tmp_path: Path) -> None:
    deps = with_scan(tmp_path)
    assert isinstance(deps.store, DictStore)
    deps.store.objects[pdf_key(SHA)] = SCAN + b"\n"
    service = archived_ocr()
    with pytest.raises(IntegrityError, match=pdf_key(SHA)):
        run_ocr(replace(deps, ocr=service), (FIRST,))
    assert service.calls == []


def test_run_ocr_needs_an_ocr_service(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="the OCR service"):
        run_ocr(with_scan(tmp_path), (FIRST,))

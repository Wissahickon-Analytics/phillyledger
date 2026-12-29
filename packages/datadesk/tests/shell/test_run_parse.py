from collections.abc import Callable, Sequence
from datetime import date
from hashlib import sha256
from pathlib import Path

import pytest
from packages.datadesk.tests.core.fixtures.textract import TITLE, response
from packages.datadesk.tests.shell.fakes import DictCache, DictStore
from packages.datadesk.tests.shell.pdfs import RULES, STYLED, drawn_pdf, text_pdf

from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from checkedtables.table import RowKey, RowKind
from checkedtables.words import Document
from datadesk.core.catalog import SourceCatalog
from datadesk.core.codec import decode_document
from datadesk.core.context import Failed, RepoSnapshot
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period
from datadesk.core.fetch import pdf_key
from datadesk.core.glyphs import CodedFont
from datadesk.core.ocr import OCR_CONFIG, OcrPage, ocr_envelope, textract_to_document
from datadesk.core.parse_plan import WordJob, WordKey, ocr_word_key, word_key
from datadesk.core.records import GlyphNames, RepoRecords, Turn
from datadesk.core.registry.model import Registry
from datadesk.core.rowschemas import RowSchemaSource, RowSource, SchemaLabels
from datadesk.shell.adapters.cache_dir import DirCache
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.ports import (
    Deps,
    EffectError,
    IntegrityError,
    LocalCache,
    PdfReader,
    Rendered,
)
from datadesk.shell.run_parse import decode_ocr, extract_words, merged_document, run_parse

STYLED_PDF = drawn_pdf(
    f"{STYLED} {RULES}",
    "BT /F1 12 Tf 72 680 Td (Revenue) Tj ET BT /F2 9 Tf 300 680 Td (5,678) Tj ET "
    "72 650 300 0.72 re f",
)
STYLED_SHA = Sha256(sha256(STYLED_PDF).hexdigest())
TWO_PAGES = text_pdf("ONE", "TWO")
TWO_PAGES_SHA = Sha256(sha256(TWO_PAGES).hexdigest())
TOOL = PdfPlumberReader().tool()

type Caches = Callable[[Path], tuple[LocalCache, LocalCache]]


class KeepingReader:
    def __init__(self, inner: PdfReader) -> None:
        self.inner = inner
        self.kept: list[Document] = []

    def page1_text(self, pdf: bytes, names: Sequence[GlyphNames] = ()) -> str:
        return self.inner.page1_text(pdf, names)

    def words(
        self, pdf: bytes, sha256: Sha256, pages: Sequence[int], names: Sequence[GlyphNames] = ()
    ) -> Document:
        document = self.inner.words(pdf, sha256, pages, names)
        self.kept.append(document)
        return document

    def fonts(self, pdf: bytes) -> tuple[CodedFont, ...]:
        return self.inner.fonts(pdf)

    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered:
        return self.inner.render(pdf, page, dpi, turn)

    def tool(self) -> str:
        return self.inner.tool()


def job(sha: Sha256, pages: tuple[int, ...], source: SourceKind = SourceKind.TEXT_LAYER) -> WordJob:
    return WordJob(sha, pages, source, None, word_key(sha, pages, TOOL))


def store() -> DictStore:
    return DictStore({pdf_key(STYLED_SHA): STYLED_PDF, pdf_key(TWO_PAGES_SHA): TWO_PAGES})


def one_dict_cache(_folder: Path) -> tuple[LocalCache, LocalCache]:
    cache = DictCache()
    return cache, cache


def two_dir_caches(folder: Path) -> tuple[LocalCache, LocalCache]:
    return DirCache(folder), DirCache(folder)


@pytest.mark.parametrize(
    "caches",
    [pytest.param(one_dict_cache, id="dict"), pytest.param(two_dir_caches, id="folder")],
)
def test_a_cache_hit_returns_an_equal_document(caches: Caches, tmp_path: Path) -> None:
    reader = KeepingReader(PdfPlumberReader())
    pages = (1, 2)
    wanted = WordJob(
        STYLED_SHA, pages, SourceKind.TEXT_LAYER, None, word_key(STYLED_SHA, pages, reader.tool())
    )

    def run(cache: LocalCache) -> Document:
        held = cache.keys()
        missing = [] if wanted.cache_key in held else [wanted]
        extract_words(store(), reader, cache, missing)
        return merged_document(cache, (wanted.cache_key,))

    first_cache, second_cache = caches(tmp_path / "words")
    first = run(first_cache)
    assert len(reader.kept) == 1
    second = run(second_cache)
    assert len(reader.kept) == 1
    (kept,) = reader.kept
    assert [page.number for page in kept.pages] == [1, 2]
    words = [word for page in kept.pages for word in page.words]
    assert {word.bold for word in words} == {True, False}
    assert {word.size for word in words} == {12.0, 9.0}
    assert all(page.rules for page in kept.pages)
    assert kept.pages[0].rules != kept.pages[1].rules
    assert first == kept
    assert second == kept


def test_extract_words_caches_each_jobs_pages_under_its_own_key() -> None:
    cache = DictCache()
    first, second = job(TWO_PAGES_SHA, (1,)), job(TWO_PAGES_SHA, (2,))
    extract_words(store(), PdfPlumberReader(), cache, [first, second])
    assert cache.keys() == {first.cache_key, second.cache_key}
    for each, number in ((first, 1), (second, 2)):
        document = decode_document(cache.entries[each.cache_key])
        assert [page.number for page in document.pages] == [number]


def test_extract_words_reads_a_job_whose_key_the_cache_holds() -> None:
    reader = KeepingReader(PdfPlumberReader())
    wanted = job(TWO_PAGES_SHA, ())
    cache = DictCache({wanted.cache_key: b"stale"})
    extract_words(store(), reader, cache, [wanted])
    assert len(reader.kept) == 1
    assert decode_document(cache.entries[wanted.cache_key]) == reader.kept[0]


def test_extract_words_refuses_a_job_of_another_source_before_reading_any() -> None:
    reader = KeepingReader(PdfPlumberReader())
    cache = DictCache()
    jobs = [job(TWO_PAGES_SHA, (1,)), job(TWO_PAGES_SHA, (2,), SourceKind.OCR)]
    with pytest.raises(ValueError, match="text layer"):
        extract_words(store(), reader, cache, jobs)
    assert reader.kept == []
    assert cache.keys() == frozenset()


def test_extract_words_stops_when_the_bytes_it_read_have_another_sha() -> None:
    reader = KeepingReader(PdfPlumberReader())
    cache = DictCache()
    swapped = DictStore({pdf_key(TWO_PAGES_SHA): STYLED_PDF})
    with pytest.raises(IntegrityError, match=STYLED_SHA):
        extract_words(swapped, reader, cache, [job(TWO_PAGES_SHA, ())])
    assert reader.kept == []
    assert cache.keys() == frozenset()


class FailingReads(DictStore):
    def __init__(self, failures: int) -> None:
        super().__init__({pdf_key(TWO_PAGES_SHA): TWO_PAGES})
        self.failures = failures
        self.gets: list[str] = []

    def get(self, key: str) -> bytes:
        self.gets.append(key)
        if self.failures:
            self.failures -= 1
            raise EffectError(f"planted failure for {key}")
        return super().get(key)


def test_extract_words_reads_the_file_when_the_store_fails_once_and_then_answers() -> None:
    reader = KeepingReader(PdfPlumberReader())
    cache = DictCache()
    flaky = FailingReads(1)
    wanted = job(TWO_PAGES_SHA, ())
    extract_words(flaky, reader, cache, [wanted])
    assert flaky.gets == [pdf_key(TWO_PAGES_SHA)] * 2
    assert decode_document(cache.entries[wanted.cache_key]) == reader.kept[0]


def test_extract_words_stops_after_three_reads_when_the_store_always_fails() -> None:
    reader = KeepingReader(PdfPlumberReader())
    cache = DictCache()
    failing = FailingReads(4)
    with pytest.raises(EffectError, match="planted failure"):
        extract_words(failing, reader, cache, [job(TWO_PAGES_SHA, ())])
    assert failing.gets == [pdf_key(TWO_PAGES_SHA)] * 3
    assert (reader.kept, cache.keys()) == ([], frozenset())


def test_run_parse_reads_each_file_the_cache_lacks_once_and_parses_it() -> None:
    quarter = Period(date(2025, 7, 1), date(2025, 9, 30))
    version = DocumentVersion(
        TWO_PAGES_SHA, EditionKey("qcmr", quarter), "1" * 14, (), "", quarter, None
    )
    root = RowKey.of(line="total_all_funds")
    total = RowSource(root, RowKind.TOTAL, SchemaLabels(("TOTAL ALL FUNDS",)))
    fund = RowKey.of(line="total_general_fund")
    general = RowSource(fund, RowKind.TOTAL, SchemaLabels(("TOTAL GENERAL FUND",)))
    rows = (
        RowSchemaSource("qcmr_positions", (total,), root=root),
        RowSchemaSource("qcmr_obligations", (general,), root=fund),
        RowSchemaSource("qcmr_personal_services", (general,), root=fund),
    )
    repo = RepoSnapshot(
        SourceCatalog(()), ArchiveIndex((version,)), Registry((), (), ()), rows, RepoRecords(())
    )
    reader = KeepingReader(PdfPlumberReader())
    deps = Deps(None, store(), reader, DictCache(), None, None)
    first = run_parse(deps, repo)
    second = run_parse(deps, repo)
    assert len(reader.kept) == 1
    assert first == second
    assert [(parsed.version, parsed.table) for parsed in first] == [
        (version, "qcmr_positions"),
        (version, "qcmr_obligations"),
        (version, "qcmr_personal_services"),
        (version, "qcmr_cash_revenue"),
        (version, "qcmr_cash_expense"),
        (version, "qcmr_cash_lifecycle"),
        (version, "qcmr_cash_balances"),
    ]
    for parsed in first:
        assert [page.number for page in parsed.doc.pages] == [1, 2]
        assert isinstance(parsed.result, Failed)


def cached(*jobs: WordJob) -> DictCache:
    cache = DictCache()
    extract_words(store(), PdfPlumberReader(), cache, jobs)
    return cache


def test_merged_document_joins_the_pages_of_its_keys_ascending() -> None:
    first, second = job(TWO_PAGES_SHA, (1,)), job(TWO_PAGES_SHA, (2,))
    merged = merged_document(cached(first, second), (second.cache_key, first.cache_key))
    assert merged == PdfPlumberReader().words(TWO_PAGES, TWO_PAGES_SHA, ())


def test_merged_document_of_a_key_the_cache_lacks_is_a_key_error() -> None:
    held, absent = job(TWO_PAGES_SHA, (1,)), job(TWO_PAGES_SHA, (2,))
    with pytest.raises(KeyError, match=absent.cache_key):
        merged_document(cached(held), (held.cache_key, absent.cache_key))


@pytest.mark.parametrize(
    "jobs",
    [
        pytest.param((), id="no_key"),
        pytest.param(
            (job(TWO_PAGES_SHA, (1,)), job(TWO_PAGES_SHA, (1, 2))), id="a_page_in_two_entries"
        ),
        pytest.param((job(TWO_PAGES_SHA, (2,)), job(STYLED_SHA, (1,))), id="two_files"),
    ],
)
def test_merged_document_refuses_keys_that_make_no_one_document(jobs: tuple[WordJob, ...]) -> None:
    keys: tuple[WordKey, ...] = tuple(each.cache_key for each in jobs)
    with pytest.raises(ValueError):
        merged_document(cached(*jobs), keys)


SCAN_SHA = Sha256("dd05f1236aeb94dd0abd5eec080efee193daf95b175103213da8c1b73ca51d7b")
OCR_FIRST = OcrPage(SCAN_SHA, 34, Turn.QUARTER, OCR_CONFIG)
OCR_SECOND = OcrPage(SCAN_SHA, 35, Turn.QUARTER, OCR_CONFIG)


def envelope(page: OcrPage) -> bytes:
    return ocr_envelope(page, 792.0, 612.0, 90, response(TITLE))


def test_decode_ocr_caches_each_page_s_words_from_its_envelope_under_its_own_key() -> None:
    held = {page.key: envelope(page) for page in (OCR_FIRST, OCR_SECOND)}
    cache = DictCache()
    decode_ocr(DictStore(held), cache, [OCR_FIRST, OCR_SECOND])
    assert cache.keys() == {ocr_word_key(OCR_FIRST), ocr_word_key(OCR_SECOND)}
    merged = merged_document(cache, [ocr_word_key(OCR_SECOND), ocr_word_key(OCR_FIRST)])
    expected = [(page, held[page.key]) for page in (OCR_FIRST, OCR_SECOND)]
    assert merged == textract_to_document(SCAN_SHA, expected)


def test_an_envelope_under_another_page_s_key_is_an_integrity_error_and_caches_nothing() -> None:
    cache = DictCache()
    swapped = DictStore({OCR_FIRST.key: envelope(OCR_SECOND)})
    with pytest.raises(IntegrityError, match="page is 35, not 34"):
        decode_ocr(swapped, cache, [OCR_FIRST])
    assert cache.keys() == frozenset()


def test_a_page_with_no_envelope_is_a_key_error() -> None:
    with pytest.raises(KeyError):
        decode_ocr(DictStore(), DictCache(), [OCR_FIRST])

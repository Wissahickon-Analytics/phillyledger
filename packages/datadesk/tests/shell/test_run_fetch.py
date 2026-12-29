from dataclasses import replace
from datetime import date
from hashlib import sha256

import pytest
from packages.datadesk.tests.fixtures.truetype import outline, truetype
from packages.datadesk.tests.shell.fakes import DictCache, DictStore, FakeHttp
from packages.datadesk.tests.shell.pdfs import CODED, codes, drawn_pdf

from checkedtables.refs import Sha256
from datadesk.core.catalog import SourceCatalog
from datadesk.core.context import RepoSnapshot
from datadesk.core.domain import ArchiveIndex, EditionKey, Period
from datadesk.core.fetch import PeriodRefusal, Rejection, pdf_key
from datadesk.core.records import GlyphNames, RecordsFile, RepoRecords
from datadesk.core.registry.model import Registry
from datadesk.core.watch import FetchRequest, WatchPlan
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.ports import Deps, PreconditionFailed
from datadesk.shell.run_fetch import put_immutable, run_fetch

REPORT = b"%PDF-1.4 the report\n"
SHA = Sha256(sha256(REPORT).hexdigest())
KEY = f"pdf/{SHA[:2]}/{SHA}.pdf"


def test_put_immutable_stores_the_bytes_under_an_absent_key() -> None:
    store = DictStore()
    put_immutable(store, KEY, REPORT, SHA)
    assert store.objects == {KEY: REPORT}


def test_put_immutable_completes_when_the_store_holds_the_same_bytes() -> None:
    store = DictStore({KEY: REPORT})
    put_immutable(store, KEY, REPORT, SHA)
    assert store.objects == {KEY: REPORT}
    assert store.puts == [KEY]


def test_put_immutable_raises_when_the_store_holds_other_bytes() -> None:
    store = DictStore({KEY: b"other bytes"})
    with pytest.raises(PreconditionFailed):
        put_immutable(store, KEY, REPORT, SHA)
    assert store.objects == {KEY: b"other bytes"}


ENDS = (date(2026, 9, 30), date(2026, 12, 31))


def coded_cover(end: date, first: int) -> tuple[bytes, tuple[tuple[int, str], ...]]:
    text = f"FOR THE PERIOD ENDING {end:%B} {end.day}, {end.year}".upper()
    letters = {letter: code for code, letter in enumerate(sorted(set(text)), first)}
    glyphs = [(outline(b"none"), 500)] * first
    glyphs += [(outline(letter.encode()), 500) for letter in letters]
    font = replace(CODED, program=truetype(glyphs))
    shown = codes(*(letters[letter] for letter in text))
    pdf = drawn_pdf(f"BT /F3 12 Tf 72 720 Td {shown} Tj ET", embedded={"/F3": font})
    return pdf, tuple((code, letter) for letter, code in letters.items())


COVERS = tuple(coded_cover(end, first) for end, first in zip(ENDS, (1, 4), strict=True))
SHAS = tuple(Sha256(sha256(pdf).hexdigest()) for pdf, _ in COVERS)
EDITIONS = tuple(EditionKey("qcmr", Period(date(end.year, end.month - 2, 1), end)) for end in ENDS)
REQUESTS = tuple(
    FetchRequest(edition, f"https://city.invalid/{edition.stem()}.pdf", "t", "2" * 14, "new")
    for edition in EDITIONS
)
RECORDS = tuple(
    RecordsFile(
        edition.stem(),
        (),
        glyph_names=(GlyphNames(edition.stem(), sha, CODED.name, (SHA,), names, "no map"),),
    )
    for edition, sha, (_, names) in zip(EDITIONS, SHAS, COVERS, strict=True)
)
PLAN = WatchPlan(REQUESTS, (), (), ())


def fetching(*records: RecordsFile) -> tuple[Deps, RepoSnapshot]:
    http = FakeHttp({r.url: pdf for r, (pdf, _) in zip(REQUESTS, COVERS, strict=True)})
    deps = Deps(http, DictStore(), PdfPlumberReader(), DictCache(), None, None)
    index = ArchiveIndex(())
    return deps, RepoSnapshot(
        SourceCatalog(()), index, Registry((), (), ()), (), RepoRecords(records)
    )


def test_run_fetch_reads_each_cover_through_the_names_of_its_own_sha() -> None:
    deps, repo = fetching(*RECORDS)
    fetched = run_fetch(deps, PLAN, repo)
    assert [(v.sha256, v.edition, v.printed_period) for v in fetched.index_add] == [
        (sha, edition, edition.period) for sha, edition in zip(SHAS, EDITIONS, strict=True)
    ]
    swapped = tuple(
        replace(file, glyph_names=(replace(file.glyph_names[0], names=names),))
        for file, (_, names) in zip(RECORDS, reversed(COVERS), strict=True)
    )
    deps, repo = fetching(*swapped)
    assert run_fetch(deps, PLAN, repo).index_add == ()


def test_a_cover_with_names_confirms_its_period_and_one_without_is_unreadable() -> None:
    deps, repo = fetching(RECORDS[0])
    fetched = run_fetch(deps, PLAN, repo)
    (line,) = fetched.index_add
    assert (line.sha256, line.printed_period) == (SHAS[0], EDITIONS[0].period)
    assert fetched.rejections == (Rejection(REQUESTS[1], PeriodRefusal.UNREADABLE),)
    assert isinstance(deps.store, DictStore)
    assert deps.store.objects == {pdf_key(SHAS[0]): COVERS[0][0]}
    assert deps.store.puts == [pdf_key(SHAS[0])]
    again = run_fetch(deps, PLAN, replace(repo, index=ArchiveIndex(fetched.index_add)))
    assert (again.index_add, again.store) == ((), ())
    assert deps.store.puts == [pdf_key(SHAS[0])]

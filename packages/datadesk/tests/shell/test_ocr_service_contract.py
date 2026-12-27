import os
from collections.abc import Callable
from pathlib import Path

import pytest
from packages.datadesk.tests.shell.fakes import ArchivedOcr, DictCache, DictStore
from packages.datadesk.tests.shell.test_run_ocr import FIRST, SCAN, SHA, archived_ocr

from datadesk.core.context import RepoSnapshot
from datadesk.core.fetch import pdf_key
from datadesk.core.ocr import OCR_DPI, OcrPage, ocr_pages, textract_to_document
from datadesk.core.records import Turn, records_for
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.adapters.textract import textract_ocr
from datadesk.shell.gather import gather_repo
from datadesk.shell.ports import Deps
from datadesk.shell.run_ocr import run_ocr
from datadesk.shell.settings import (
    TEXTRACT_VARIABLES,
    VARIABLES,
    MissingSettings,
    load_settings,
    load_textract_settings,
)

ROOT = Path(__file__).parents[4]
SPEND = "DATADESK_CONTRACT_TEXTRACT_SPEND"

type Setup = tuple[Deps, OcrPage]


def archived() -> Setup:
    store = DictStore({pdf_key(SHA): SCAN})
    return Deps(None, store, PdfPlumberReader(), DictCache(), None, archived_ocr()), FIRST


def first_declared_page(repo: RepoSnapshot) -> OcrPage:
    return next(
        page
        for version in repo.index.versions
        if version.edition.series == "qcmr"
        for page in ocr_pages(
            records_for(repo.records, version.sha256, version.edition.period).of_tables(
                frozenset({"qcmr_positions"})
            )
        )
    )


def textract() -> Setup:
    try:
        settings, service = load_settings(os.environ), load_textract_settings(os.environ)
    except MissingSettings:
        names = ", ".join((*VARIABLES, *TEXTRACT_VARIABLES))
        pytest.skip(f"set {names} to run the Textract half, which may make one paid call")
    if os.environ.get(SPEND) != "1":
        pytest.skip(
            f"set {SPEND}=1 on the command line of the approved run, which may make one paid call"
        )
    repo = gather_repo(ROOT)
    assert isinstance(repo, RepoSnapshot), repo
    deps = Deps(
        None, s3_store(settings), PdfPlumberReader(), DictCache(), None, textract_ocr(service)
    )
    return deps, first_declared_page(repo)


@pytest.fixture(
    params=[
        pytest.param(archived, id="archived"),
        pytest.param(textract, id="textract", marks=pytest.mark.enable_socket),
    ]
)
def setup(request: pytest.FixtureRequest) -> Setup:
    make: Callable[[], Setup] = request.param
    return make()


def test_the_approved_run_reads_the_first_page_of_table_p1_whose_response_is_paid_for() -> None:
    repo = gather_repo(ROOT)
    assert isinstance(repo, RepoSnapshot), repo
    page = first_declared_page(repo)
    version = repo.index.by_sha(page.doc_sha256)
    assert version is not None
    assert version.edition.id() == "qcmr:2006-09-30:none"
    assert (page.number, page.turn) == (39, Turn.QUARTER)


def test_a_declared_page_is_asked_for_once_and_its_envelope_reads_back_upright(
    setup: Setup,
) -> None:
    deps, page = setup
    if deps.store.list(page.key) == ():
        assert run_ocr(deps, (page,)) == (page.key,)
    assert deps.store.list(page.key) == (page.key,)
    (read,) = textract_to_document(page.doc_sha256, [(page, deps.store.get(page.key))]).pages
    drawn = deps.pdf.render(
        deps.store.get(pdf_key(page.doc_sha256)), page.number, OCR_DPI, page.turn
    )
    assert (read.width, read.height, read.rotation) == (drawn.width, drawn.height, drawn.rotation)
    assert read.width > read.height
    assert read.words
    for word in read.words:
        assert word.confidence is not None
        assert 0 <= word.confidence <= 100
        assert -1 <= word.box.x0 <= word.box.x1 <= read.width + 1
        assert -1 <= word.box.top <= word.box.bottom <= read.height + 1
    title = next(word for word in read.words if word.text == "TABLE")
    assert title.box.bottom < read.height / 4


def test_the_textract_half_builds_no_service_unless_the_spend_variable_is_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    built: list[object] = []
    service = archived_ocr()

    def store(settings: object) -> DictStore:
        built.append(settings)
        return DictStore()

    def client(settings: object) -> ArchivedOcr:
        built.append(settings)
        return service

    monkeypatch.setitem(globals(), "s3_store", store)
    monkeypatch.setitem(globals(), "textract_ocr", client)
    for name in (*VARIABLES, *TEXTRACT_VARIABLES):
        monkeypatch.setenv(name, "planted")
    monkeypatch.delenv(SPEND, raising=False)
    with pytest.raises(pytest.skip.Exception, match=SPEND):
        textract()
    assert (built, service.calls) == ([], [])
    monkeypatch.setenv(SPEND, "1")
    deps, _ = textract()
    assert (len(built), deps.ocr, service.calls) == (2, service, [])

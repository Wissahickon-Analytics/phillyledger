"""The `datadesk` command line, the one module that imports typer."""

import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from functools import partial
from os import environ
from pathlib import Path
from re import MULTILINE, compile
from traceback import format_exc
from typing import Annotated, assert_never

import typer

from checkedtables.lines import Line
from checkedtables.records import CellReading
from checkedtables.refs import Sha256
from checkedtables.table import Finding
from checkedtables.words import Page
from datadesk.core.acks_migrate import (
    Rekeyed,
    Unchecked,
    Unmatched,
    propose_rekey,
    render_migration,
)
from datadesk.core.catalog import SourceEntry
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.checks.series import SeriesReport, compare_editions
from datadesk.core.codec import render_fixture
from datadesk.core.context import Refused, RepoSnapshot
from datadesk.core.domain import DocumentVersion
from datadesk.core.fetch import FetchPlan, pdf_key
from datadesk.core.listings import Listing, parse_listing
from datadesk.core.ocr import ocr_pages
from datadesk.core.parse_plan import ParsePlan, ocr_word_key, plan_parse, text_layer_job
from datadesk.core.records import GlyphNames, Turn, records_for
from datadesk.core.release.plan import (
    ReleaseBlocked,
    ReleaseInputs,
    ReleasePlanned,
    plan_release,
)
from datadesk.core.watch import plan_watch
from datadesk.shell.adapters.cache_dir import DirCache
from datadesk.shell.adapters.http_saved import SavedFolderError, SavedHttp
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import release_store, s3_store
from datadesk.shell.adapters.textract import textract_ocr
from datadesk.shell.gather import gather_repo
from datadesk.shell.loaders.acks import load_legacy_acks
from datadesk.shell.ports import (
    Deps,
    EffectError,
    Http,
    IntegrityError,
    LocalCache,
    ObjectStore,
    PdfReader,
    PreconditionFailed,
    given,
)
from datadesk.shell.report import (
    CropRow,
    NoLine,
    TwoLines,
    contact_sheet,
    finding_line,
    read_crop_rows,
    reading_crop,
    reading_sheet,
    render_gates,
    render_ocr_plan,
    render_plan,
    render_series,
    row_band,
    row_line,
)
from datadesk.shell.run_batch import page_command, sums_command
from datadesk.shell.run_fetch import retried, run_fetch
from datadesk.shell.run_glyphs import GlyphsStopped, glyphs_command, render_glyph_names
from datadesk.shell.run_ocr import OcrStopped, import_saved, run_ocr
from datadesk.shell.run_panel import (
    PANEL_PATH,
    PanelStopped,
    batches_command,
    collect_command,
    decide_command,
    ink_command,
    panel_approval,
    panel_notes,
    refuse_unread_dashes,
    score_command,
)
from datadesk.shell.run_parse import (
    decode_ocr,
    extract_words,
    merged_document,
    parse_snapshot,
    run_parse,
)
from datadesk.shell.run_release import StagingCorrupted, load_previous_release, run_release
from datadesk.shell.settings import (
    MissingSettings,
    Settings,
    hide_keys,
    load_release_settings,
    load_settings,
    load_textract_settings,
)
from phillyledger.manifest import ReleaseId
from phillyledger.manifest import Sha256 as ManifestSha256

FIXTURE_FOLDER = "packages/datadesk/tests/fixtures/words"
CROP_DPI = 200
_CODEX_SESSIONS = ".codex/sessions"
_WORD_CACHE = ".cache/words"

_PAGES = compile(r"[1-9][0-9]*(,[1-9][0-9]*)*")
_FIXTURE_SHA = compile(r"^SHA = Sha256\('([0-9a-f]{64})'\)$", MULTILINE)

app = typer.Typer(add_completion=False, pretty_exceptions_enable=False, rich_markup_mode=None)
acks = typer.Typer(add_completion=False, pretty_exceptions_enable=False, rich_markup_mode=None)
app.add_typer(acks, name="acks")
panel = typer.Typer(add_completion=False, pretty_exceptions_enable=False, rich_markup_mode=None)
app.add_typer(panel, name="panel")


@dataclass(frozen=True, slots=True)
class FetchRun:
    """What one fetch did: the listing pages' digests, the watch findings and the fetch plan.

    `listing_sha256s` holds the `Sha256` of each listing page's text, in the order of
    `SourceEntry.listing_urls`, and `findings` are the findings that `plan_watch` returned.
    """

    listing_sha256s: tuple[Sha256, ...]
    findings: tuple[Finding, ...]
    plan: FetchPlan


class FetchStopped(Exception):
    """A fetch stopped before it fetched any report. The message says why."""


class FixtureStopped(Exception):
    """A fixture run stopped before it read the PDF or wrote any file. The message says why."""


class CropsStopped(Exception):
    """A crops run stopped before it wrote any row crop or the sheet. The message says why."""


class CheckStopped(Exception):
    """A check stopped before it read the archive. The message says why."""


class ReleaseStopped(Exception):
    """A release stopped before it read the archive or the release bucket. The message says why."""


class ReadingsStopped(Exception):
    """A readings run stopped before it read the archive. The message says why."""


class AcksStopped(Exception):
    """An acks run stopped before it read the archive. The message says why."""


@dataclass(frozen=True, slots=True)
class CheckRun:
    """What one check found: each edition, checked, and each dataset's comparisons across them.

    `series` is what `compare_editions` gives for `checked`, every comparison at WARN, so it
    decides no gate.
    """

    checked: tuple[CheckedEdition, ...]
    series: tuple[SeriesReport, ...]


@dataclass(frozen=True, slots=True)
class ReadingSheet:
    """One sheet that `readings_command` wrote, with the ids of the readings it shows in order."""

    path: Path
    readings: tuple[str, ...]


def fetch_command(deps: Deps, root: Path, source: str, today: date) -> FetchRun:
    """Fetch the reports that a source's listing pages name, store them, and index them.

    `root` is the checkout. The files of the plan are written last, after every put, each to a
    temporary file with a fixed name in the same folder and then renamed, so a run that stops
    leaves the index file as it was.

    Raises
    ------
    FetchStopped
        Before any report is fetched, for a checkout that cannot be read, a source the catalog
        lacks, a listing page that answers with a status other than 200 or is not UTF-8, and one
        that `parse_listing` cannot read.
    EffectError
        When a GET or a put fails on its third try, or when the PDF reader cannot read a
        report's page 1, which it tries once.
    PreconditionFailed
        When the store holds other bytes under a report's key.
    """
    repo = gather_repo(root)
    match repo:
        case RepoSnapshot():
            pass
        case Refused():
            raise FetchStopped(_findings("the checkout cannot be read", repo.findings))
        case _:
            assert_never(repo)
    if source not in (listed.id for listed in repo.catalog.entries):
        raise FetchStopped(f"the catalog has no source {source!r}")
    entry = repo.catalog.entry(source)
    http = given(deps.http, "http")
    listings = [_read_listing(http, entry, url) for url in entry.listing_urls(today)]
    watch = plan_watch(repo.catalog, listings, repo.index, today)
    plan = run_fetch(deps, watch, repo)
    for path, text in plan.pull_request.files:
        target = root / path
        written = target.with_name(f".{target.name}.tmp")
        written.write_text(text, encoding="utf-8", newline="")
        written.replace(target)
    return FetchRun(tuple(listing.html_sha256 for listing in listings), watch.findings, plan)


def _read_listing(http: Http, entry: SourceEntry, url: str) -> Listing:
    response = retried(partial(http.get, url))
    if response.status != 200:
        raise FetchStopped(f"the listing {url} answered {response.status}")
    try:
        text = response.text
    except UnicodeDecodeError as error:
        raise FetchStopped(f"the listing {url} is not UTF-8: {error}") from None
    listing = parse_listing(entry, url, text)
    match listing:
        case Listing():
            return listing
        case Finding():
            raise FetchStopped(_findings("the listing cannot be read", (listing,)))
        case _:
            assert_never(listing)


def fixture_command(
    store: ObjectStore, pdf: PdfReader, cache: LocalCache, root: Path, *, sha: str, pages: str
) -> tuple[Path, ...]:
    """Write a word fixture of each page asked for, from an archived PDF, into the checkout.

    `root` is the checkout. `sha` and `pages` are the words the user typed: a sha that the
    index holds, and page numbers joined by commas, such as ``35,36``, which are sorted and
    read once each. Each page's fixture is ``<series>_<YYYY_MM_DD>_p<n>.py`` in
    `FIXTURE_FOLDER`, named by the indexed edition of the sha, with ``_<stage>`` before ``_p``
    when the stage is not none. The words come from the cache when it holds the key of these
    pages, and otherwise from one read of the PDF, cached under that key. The words of a scan's
    declared page come from its archived OCR envelope, cached under the page's word key, as a
    parse reads them. Each file is written to a temporary file with a fixed name in the same
    folder and then renamed.

    Returns
    -------
    tuple[Path, ...]
        The files written, in page order.

    Raises
    ------
    FixtureStopped
        Before the PDF is read and before any file is written, for a sha that is not 64
        lowercase hex characters, pages that are not such a list, a checkout that cannot be
        read, a sha the index lacks, a page of a scan that no `TablePages` record declares,
        and a fixture of that name that holds no sha or another sha, as a fixture of another
        version of the same edition does. That file is left as it was.
    KeyError
        When the store holds no PDF of the sha, or no envelope of a scan's page.
    IntegrityError
        When an envelope is not one its page takes, or the bytes under the sha's PDF key have
        another sha.
    EffectError
        When the store, the reader or the cache fails, or the PDF lacks a page asked for.
    """
    try:
        doc_sha256 = Sha256(sha)
    except ValueError:
        raise FixtureStopped(f"{sha!r} is not a sha256 of 64 lowercase hex characters") from None
    if _PAGES.fullmatch(pages) is None:
        raise FixtureStopped(f"{pages!r} are not page numbers joined by commas, such as 35,36")
    numbers = tuple(sorted({int(number) for number in pages.split(",")}))
    repo = gather_repo(root)
    match repo:
        case RepoSnapshot():
            pass
        case Refused():
            raise FixtureStopped(_findings("the checkout cannot be read", repo.findings))
        case _:
            assert_never(repo)
    version = repo.index.by_sha(doc_sha256)
    if version is None:
        raise FixtureStopped(f"the index holds no file with sha256 {doc_sha256}")
    folder = root / FIXTURE_FOLDER
    targets = [folder / f"{version.edition.stem()}_p{number}.py" for number in numbers]
    for target in targets:
        if target.exists() and (held := _fixture_sha(target)) != doc_sha256:
            named = "no sha" if held is None else f"the sha {held}"
            raise FixtureStopped(f"{target} names {named}, not {doc_sha256}, and stays as it was")
    records = records_for(repo.records, doc_sha256, version.edition.period)
    scan = {page.number: page for page in ocr_pages(records)}
    if scan and (undeclared := [number for number in numbers if number not in scan]):
        raise FixtureStopped(
            f"no table pages record of the scan {doc_sha256} declares {undeclared}"
        )
    cached = cache.keys()
    if scan:
        keys = [ocr_word_key(scan[number]) for number in numbers]
        decode_ocr(store, cache, [scan[n] for n in numbers if ocr_word_key(scan[n]) not in cached])
    else:
        job = text_layer_job(doc_sha256, numbers, records.glyph_names, pdf.tool())
        keys = [job.cache_key]
        if job.cache_key not in cached:
            extract_words(store, pdf, cache, [job])
    document = merged_document(cache, keys)
    folder.mkdir(parents=True, exist_ok=True)
    for target, page in zip(targets, document.pages, strict=True):
        written = target.with_name(f".{target.name}.tmp")
        written.write_text(render_fixture(page), encoding="utf-8", newline="")
        written.replace(target)
    return tuple(targets)


def crops_command(
    store: ObjectStore, pdf: PdfReader, cache: LocalCache, root: Path, *, tsv: Path, folder: Path
) -> tuple[Path, ...]:
    """Draw the pages and the row crops that a crop file names, from the archived PDFs.

    `root` is the checkout, `tsv` a crop file that `read_crop_rows` reads, and `folder` where
    the images go. For each sha the words of the pages its rows name come from the word cache
    when it holds the key of those pages, and otherwise from one read of the PDF, cached under
    that key. Each page is drawn at `CROP_DPI` by `PdfReader.render` and written as
    ``pages/<stem>_p<n>.png``, where ``<stem>`` names the edition as a word fixture does. Each
    row with a ``page_label`` gets ``rows/<stem>_p<n>_<first|last>.png``, the band of the one
    line that `row_line` finds for that label. When every row has a crop, a ``crop_label`` and
    ``values``, ``sheet.png`` stacks the crops in the file's order with each one's reading.
    Each file is written to a temporary file with a fixed name in its folder and then renamed.

    Returns
    -------
    tuple[Path, ...]
        The files written: the pages by edition and page, then the rows and the sheet in the
        file's order.

    Raises
    ------
    CropsStopped
        Before any PDF is read, for a crop file that cannot be read or that `read_crop_rows`
        refuses, a checkout that cannot be read, a sha the index lacks, and an ``edition`` that
        is not the indexed edition of its sha. After the pages are written and before any row
        crop or the sheet is, for every label that begins no line or more than one, each named.
    KeyError
        When the store holds no PDF of a sha.
    IntegrityError
        When the bytes under a sha's PDF key have another sha, before the reader reads them.
    EffectError
        When the store, the reader or the cache fails, or a PDF lacks a page the file names.
    """
    try:
        rows = read_crop_rows(tsv.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise CropsStopped(f"{tsv} cannot be read: {error}") from None
    repo = gather_repo(root)
    match repo:
        case RepoSnapshot():
            pass
        case Refused():
            raise CropsStopped(_findings("the checkout cannot be read", repo.findings))
        case _:
            assert_never(repo)
    stems: dict[Sha256, str] = {}
    names: dict[Sha256, tuple[GlyphNames, ...]] = {}
    for row in rows:
        version = repo.index.by_sha(row.sha256)
        if version is None:
            raise CropsStopped(f"the index holds no file with sha256 {row.sha256}")
        if (indexed := version.edition.id()) != row.edition:
            raise CropsStopped(f"the index names sha256 {row.sha256} {indexed}, not {row.edition}")
        stems[row.sha256] = version.edition.stem()
        records = records_for(repo.records, row.sha256, version.edition.period)
        names[row.sha256] = records.glyph_names
    pages: dict[tuple[Sha256, int], Page] = {}
    images: dict[tuple[Sha256, int], bytes] = {}
    cached = cache.keys()
    for sha in stems:
        numbers = tuple(sorted({row.page for row in rows if row.sha256 == sha}))
        job = text_layer_job(sha, numbers, names[sha], pdf.tool())
        if job.cache_key not in cached:
            extract_words(store, pdf, cache, [job])
        data = store.get(pdf_key(sha))
        for page in merged_document(cache, [job.cache_key]).pages:
            pages[sha, page.number] = page
            images[sha, page.number] = pdf.render(data, page.number, CROP_DPI, Turn.NONE).png
    written = [
        _write(folder / "pages" / f"{stems[sha]}_p{number}.png", image)
        for (sha, number), image in images.items()
    ]
    lines: dict[CropRow, Line] = {}
    refused: list[str] = []
    for row in (row for row in rows if row.page_label):
        found = row_line(pages[row.sha256, row.page], row.page_label)
        named = f"{row.edition} page {row.page} {row.row} {row.page_label!r}"
        match found:
            case Line():
                lines[row] = found
            case NoLine():
                refused.append(f"{named}: no line")
            case TwoLines():
                refused.append(f"{named}: {len(found.lines)} lines")
            case _:
                assert_never(found)
    if refused:
        raise CropsStopped(
            f"each label must begin one line, and these do not: {'; '.join(refused)}. "
            f"The page images are in {folder / 'pages'}"
        )
    crops = {
        row: row_band(images[row.sha256, row.page], line, CROP_DPI) for row, line in lines.items()
    }
    written += [
        _write(folder / "rows" / f"{stems[row.sha256]}_p{row.page}_{row.row}.png", crop)
        for row, crop in crops.items()
    ]
    if rows and all(row in crops and row.crop_label and row.values for row in rows):
        sheet = contact_sheet([(row, crops[row]) for row in rows])
        written.append(_write(folder / "sheet.png", sheet))
    return tuple(written)


def readings_command(
    store: ObjectStore, pdf: PdfReader, root: Path, *, folder: Path
) -> tuple[ReadingSheet, ...]:
    """Write one sheet for each edition whose records hold a reading or a correction, to check.

    `root` is the checkout and `folder` where the sheets go. For each file that a reading names,
    each page that its readings name is drawn once at `CROP_DPI` by `PdfReader.render`, turned
    by the `TablePages` record that declares the page, or not at all when none does. Each
    reading's box is cut from its page with `reading_crop`, and the sheet ``<stem>.png``, where
    ``<stem>`` names the edition as a word fixture does, stacks the crops of the edition's
    readings in the order of its records files with `reading_sheet` (shape 11 of
    docs/plans/step-07.md). A correction is drawn as a reading is (decision 36). Each sheet is
    written to a temporary file with a fixed name in its folder and then renamed.

    Returns
    -------
    tuple[ReadingSheet, ...]
        One for each edition with a reading, in the order of the stems, with the ids of the
        readings it shows, so the sheets hold each reading of the checkout once.

    Raises
    ------
    ReadingsStopped
        Before any PDF is read, for a checkout that cannot be read and a reading whose sha the
        index lacks.
    KeyError
        When the store holds no PDF of a sha.
    EffectError
        When the store or the reader fails, or a PDF lacks a page a reading names.
    """
    repo = gather_repo(root)
    match repo:
        case RepoSnapshot():
            pass
        case Refused():
            raise ReadingsStopped(_findings("the checkout cannot be read", repo.findings))
        case _:
            assert_never(repo)
    editions: dict[str, list[CellReading]] = {}
    versions: dict[Sha256, DocumentVersion] = {}
    for reading in (reading for file in repo.records.files for reading in file.readings):
        version = repo.index.by_sha(reading.doc_sha256)
        if version is None:
            raise ReadingsStopped(
                f"the index holds no file with sha256 {reading.doc_sha256}, which the reading "
                f"{reading.id} names"
            )
        versions[reading.doc_sha256] = version
        editions.setdefault(version.edition.stem(), []).append(reading)
    images: dict[tuple[Sha256, int], bytes] = {}
    sheets: list[ReadingSheet] = []
    for stem in sorted(editions):
        readings = editions[stem]
        for reading in readings:
            at = (reading.doc_sha256, reading.page)
            if at not in images:
                turn = _turn_of(repo, versions[reading.doc_sha256], reading.page)
                data = store.get(pdf_key(reading.doc_sha256))
                images[at] = pdf.render(data, reading.page, CROP_DPI, turn).png
        crops = [
            (reading, reading_crop(images[reading.doc_sha256, reading.page], reading.box, CROP_DPI))
            for reading in readings
        ]
        path = _write(folder / f"{stem}.png", reading_sheet(crops))
        sheets.append(ReadingSheet(path, tuple(reading.id for reading in readings)))
    return tuple(sheets)


def _turn_of(repo: RepoSnapshot, version: DocumentVersion, page: int) -> Turn:
    """Return the turn that the `TablePages` record declaring a page of a file gives it, or NONE."""
    declared = records_for(repo.records, version.sha256, version.edition.period).table_pages
    turns = [record.turn_of(page) for record in declared if page in record.numbers]
    return turns[0] if turns else Turn.NONE


def check_command(deps: Deps, root: Path) -> CheckRun:
    """Parse and check every current version that the index holds, and compare across editions.

    `root` is the checkout. `compare_editions` compares one subject across the editions of each
    dataset. The words of a file the word cache lacks are read from the archive first and
    cached, so a check may fill the cache. It puts no object in a store.

    Raises
    ------
    CheckStopped
        Before the archive is read, for a checkout that cannot be read.
    IntegrityError
        When the archive holds other bytes under a file's key.
    KeyError
        When the archive holds no PDF of a file the cache lacks.
    EffectError
        When the store, the reader or the cache fails.
    """
    repo = _snapshot(root, CheckStopped)
    checked = check_all(run_parse(deps, repo), repo)
    notes = tuple(note for file in repo.records.files for note in file.notes)
    return CheckRun(checked, compare_editions(checked, notes))


def acks_migrate_command(
    deps: Deps, root: Path, old: Path, reviewed_by: str, today: date
) -> tuple[Rekeyed | Unmatched | Unchecked, ...]:
    """Propose an acknowledgment for each old record of a layout file of gov-budget-data.

    `root` is the checkout and `old` the old file. Every current version is parsed and checked
    as `check_command` does, and `propose_rekey` reads each old record against the checks,
    with `reviewed_by` and `today` as who reviews the proposals and when. It writes no file,
    and like a check it may fill the word cache.

    Raises
    ------
    AcksStopped
        Before the archive is read, for an old file that cannot be read or that
        `load_legacy_acks` refuses, and for a checkout that cannot be read.
    IntegrityError
        When the archive holds other bytes under a file's key.
    KeyError
        When the archive holds no PDF of a file the cache lacks.
    EffectError
        When the store, the reader or the cache fails.
    """
    try:
        text = old.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise AcksStopped(f"{old} cannot be read: {error}") from None
    match load_legacy_acks(text):
        case tuple() as records:
            pass
        case Refused() as refused:
            raise AcksStopped(_findings(f"{old} cannot be read", refused.findings))
        case unhandled:
            assert_never(unhandled)
    repo = _snapshot(root, AcksStopped)
    checked = check_all(run_parse(deps, repo), repo)
    return tuple(propose_rekey(record, checked, reviewed_by, today) for record in records)


def ocr_command(deps: Deps, root: Path) -> ParsePlan:
    """Plan the parse of every current version, whose `ocr_missing` the ``ocr`` command archives.

    `root` is the checkout. It lists the archived envelopes and reads the word cache's keys,
    and reads no PDF, draws no page and calls no service.

    Raises
    ------
    OcrStopped
        Before the archive is read, for a checkout that cannot be read.
    EffectError
        When the store or the cache fails.
    """
    repo = _snapshot(root, OcrStopped)
    return plan_parse(parse_snapshot(deps, repo))


def release_command(
    deps: Deps,
    root: Path,
    release_id: ReleaseId,
    created_at: datetime,
    accepted_diff: ManifestSha256 | None,
) -> ReleasePlanned | ReleaseBlocked:
    """Plan a release of every checked edition on top of the release the pointer names.

    `root` is the checkout. The previous release is read first, then every current version is
    parsed and checked as `check_command` does, and `plan_release` decides. It puts no object in
    a store, and like a check it may fill the word cache. `run_release` publishes the plan.

    Raises
    ------
    ReleaseStopped
        Before the archive or the release bucket is read, for a checkout that cannot be read.
    PanelStopped
        When a record reads a dash that the panel's reads do not (`refuse_unread_dashes`), or one is
        graded uncertain and `panel_notes` cannot give the note on its row.
    IntegrityError
        When a part of the previous release does not match what names it, or the archive holds
        other bytes under a file's key.
    ValueError
        When `deps` holds no release bucket.
    KeyError
        When the archive holds no PDF of a file the cache lacks.
    EffectError
        When a store, the reader or the cache fails.
    """
    repo = _snapshot(root, ReleaseStopped)
    refuse_unread_dashes(root / PANEL_PATH, repo.records)
    previous = load_previous_release(given(deps.public, "the release bucket"))
    checked = check_all(run_parse(deps, repo), repo)
    notes = tuple(note for file in repo.records.files for note in file.notes)
    return plan_release(
        ReleaseInputs(
            checked,
            notes,
            repo.catalog.datasets,
            previous,
            release_id,
            created_at,
            accepted_diff,
            panel_notes(root / PANEL_PATH, repo.records),
        )
    )


@app.callback()
def datadesk() -> None:
    """Archive Philadelphia's budget and finance reports."""


@app.command()
def fetch(
    source: Annotated[str, typer.Argument(help="a source id from catalog.toml, such as qcmr")],
    saved: Annotated[Path, typer.Option(help="a folder of saved responses with responses.tsv")],
) -> None:
    """Archive the reports a listing names."""
    today = date.today()
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        root = Path.cwd()
        cache = DirCache(root / _WORD_CACHE)
        deps = Deps(SavedHttp(saved), s3_store(settings), PdfPlumberReader(), cache, None, None)
        run = fetch_command(deps, root, source, today)
        lines = [
            *(f"listing sha256 {sha}" for sha in run.listing_sha256s),
            *map(finding_line, run.findings),
            "",
            run.plan.pull_request.title,
            "",
            run.plan.pull_request.body,
            *(f"wrote {path}" for path, _ in run.plan.pull_request.files),
        ]
        print(hide_keys("\n".join(lines), settings))
    except (SavedFolderError, FetchStopped, EffectError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except PreconditionFailed as error:
        print(
            hide_keys(f"datadesk: the store holds other bytes under {error}", settings),
            file=sys.stderr,
        )
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@app.command()
def fixture(
    sha: Annotated[str, typer.Argument(help="the sha256 of a file the index holds")],
    pages: Annotated[str, typer.Argument(help="page numbers joined by commas, such as 35,36")],
) -> None:
    """Write word fixtures of pages of an archived PDF."""
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    root = Path.cwd()
    try:
        store, cache = s3_store(settings), DirCache(root / _WORD_CACHE)
        written = fixture_command(store, PdfPlumberReader(), cache, root, sha=sha, pages=pages)
        print(hide_keys("\n".join(f"wrote {path.relative_to(root)}" for path in written), settings))
    except (FixtureStopped, IntegrityError, EffectError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@app.command()
def glyphs(
    pdf: Annotated[Path, typer.Argument(help="a saved PDF, which the archive need not hold")],
    like: Annotated[
        list[str],
        typer.Option(help="the sha256 of an archived file whose own maps name the same glyphs"),
    ],
) -> None:
    """Print the records that name the glyphs of a saved PDF's coded fonts, from like files."""
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        records, unnamed = glyphs_command(s3_store(settings), PdfPlumberReader(), pdf, like)
        print(hide_keys(render_glyph_names(records, unnamed), settings), end="")
    except (GlyphsStopped, IntegrityError, EffectError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@app.command()
def crops(
    tsv: Annotated[Path, typer.Argument(help="a crop file, such as one in docs/evidence/crops")],
    folder: Annotated[Path, typer.Argument(help="the folder for pages/, rows/ and sheet.png")],
) -> None:
    """Draw archived pages, and the rows that a crop file names."""
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        root = Path.cwd()
        store, cache = s3_store(settings), DirCache(root / _WORD_CACHE)
        written = crops_command(store, PdfPlumberReader(), cache, root, tsv=tsv, folder=folder)
        for path in written:
            print(hide_keys(f"wrote {path}", settings))
    except (CropsStopped, IntegrityError, EffectError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@app.command()
def readings(
    folder: Annotated[Path, typer.Argument(help="the folder for one sheet of each edition")],
) -> None:
    """Draw a sheet of each edition's readings and corrections, each crop over what was read."""
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        sheets = readings_command(s3_store(settings), PdfPlumberReader(), Path.cwd(), folder=folder)
        for sheet in sheets:
            print(hide_keys(f"wrote {sheet.path}: {len(sheet.readings)} readings", settings))
    except (ReadingsStopped, EffectError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@app.command()
def check() -> None:
    """Parse and check every archived edition, print each gate, and compare across editions."""
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        root = Path.cwd()
        cache = DirCache(root / _WORD_CACHE)
        deps = Deps(None, s3_store(settings), PdfPlumberReader(), cache, None, None)
        run = check_command(deps, root)
        print(hide_keys(render_gates(run.checked) + render_series(run.series), settings), end="")
    except (CheckStopped, IntegrityError, EffectError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None
    if not all(each.gate.passed for each in run.checked):
        raise typer.Exit(1)


@acks.callback()
def acks_group() -> None:
    """Move and check the acknowledgments of source faults."""


@acks.command()
def migrate(
    old: Annotated[Path, typer.Argument(help="an old layout file of gov-budget-data, in YAML")],
    reviewed_by: Annotated[str, typer.Option(help="who reviews the proposals against the page")],
) -> None:
    """Print proposed acknowledgments for the old repo's records, to review before writing."""
    today = date.today()
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        root = Path.cwd()
        cache = DirCache(root / _WORD_CACHE)
        deps = Deps(None, s3_store(settings), PdfPlumberReader(), cache, None, None)
        proposals = acks_migrate_command(deps, root, old, reviewed_by, today)
        print(hide_keys(render_migration(proposals), settings), end="")
    except (AcksStopped, IntegrityError, EffectError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@panel.callback()
def panel_group() -> None:
    """Take the panel's reads, score its rule and decide its cells. No command calls a model."""


@panel.command()
def batches(
    folder: Annotated[
        Path, typer.Argument(help="an empty folder outside the checkout, for the images and logs")
    ],
) -> None:
    """Draw each call of the last batch that runs.tsv lacks, and print the line of each call."""
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        root = Path.cwd()
        repo = _snapshot(root, PanelStopped)
        for line in batches_command(_panel_deps(settings, root), repo, root, folder):
            print(hide_keys(line, settings))
    except (PanelStopped, EffectError, IntegrityError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@panel.command()
def collect(
    folder: Annotated[Path, typer.Argument(help="the folder that panel batches wrote")],
) -> None:
    """Take each new answer whose log keeps the rules of form, and exit 1 when one is refused.

    It reads no bucket and no setting, so it hides no key.
    """
    try:
        found = collect_command(Path.cwd(), folder, Path.home() / _CODEX_SESSIONS)
    except PanelStopped as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    print(f"took {len(found.taken)} calls")
    for log, why in found.refused:
        print(f"refused {log}: {why}")
    if found.refused:
        raise typer.Exit(1)


@panel.command()
def ink() -> None:
    """Write the digit classifier's read of each cell of the panel to reads/ink.tsv."""
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        root = Path.cwd()
        repo = _snapshot(root, PanelStopped)
        written = ink_command(_panel_deps(settings, root), repo, root)
        print(hide_keys(f"wrote {written}", settings))
    except (PanelStopped, EffectError, IntegrityError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@panel.command()
def score() -> None:
    """Print the score page of the panel rule, once every model's reads are in."""
    _print_of_the_panel(score_command)


@panel.command()
def decide() -> None:
    """Print the record of each cell of the last batch as the rule decides it. Write no file."""
    _print_of_the_panel(decide_command)


@panel.command()
def sums(
    folder: Annotated[
        Path, typer.Argument(help="a folder outside the checkout, for the images and then the logs")
    ],
) -> None:
    """Draw what the sums that still fail put in doubt, or say what becomes of each sum."""

    def command(deps: Deps, repo: RepoSnapshot, root: Path) -> str:
        lines = sums_command(deps, repo, root, folder, Path.home() / _CODEX_SESSIONS)
        return "".join(f"{line}\n" for line in lines)

    _print_of_the_panel(command)


@panel.command()
def page() -> None:
    """Write other_figures.tsv, and print the page of what the rule gave the last batches."""
    _print_of_the_panel(page_command)


def _print_of_the_panel(command: Callable[[Deps, RepoSnapshot, Path], str]) -> None:
    try:
        settings = load_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        root = Path.cwd()
        repo = _snapshot(root, PanelStopped)
        print(hide_keys(command(_panel_deps(settings, root), repo, root), settings), end="")
    except (PanelStopped, EffectError, IntegrityError) as error:
        print(hide_keys(f"datadesk: {error}", settings), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@app.command()
def ocr(
    spend: Annotated[
        bool,
        typer.Option("--spend", help="ask Textract for each page the plan lists, at a cost"),
    ] = False,
    saved: Annotated[
        Path | None,
        typer.Option(help="the old repo's textract_cache, whose saved responses it archives"),
    ] = None,
) -> None:
    """List scans' declared pages with no envelope, and archive them with --spend or --saved."""
    if spend and saved is not None:
        raise typer.BadParameter("--saved calls no service, so give it without --spend")
    try:
        settings = load_settings(environ)
        textract = load_textract_settings(environ) if spend else None
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    loaded = (settings,) if textract is None else (settings, textract)
    try:
        root = Path.cwd()
        cache = DirCache(root / _WORD_CACHE)
        service = None if textract is None else textract_ocr(textract)
        deps = Deps(None, s3_store(settings), PdfPlumberReader(), cache, None, service)
        plan = ocr_command(deps, root)
        print(hide_keys(render_ocr_plan(plan), *loaded), end="")
        if saved is not None:
            written = import_saved(deps, plan.to_import, saved)
        elif spend:
            written = run_ocr(deps, plan.to_ask)
        else:
            print(hide_keys("not asked: run again with --spend, which costs money", *loaded))
            return
        for key in written:
            print(hide_keys(f"wrote {key}", *loaded))
    except (OcrStopped, IntegrityError, EffectError) as error:
        print(hide_keys(f"datadesk: {error}", *loaded), file=sys.stderr)
        raise typer.Exit(1) from None
    except PreconditionFailed as error:
        message = f"datadesk: the store holds another envelope under {error}"
        print(hide_keys(message, *loaded), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), *loaded), end="", file=sys.stderr)
        raise typer.Exit(1) from None


@app.command()
def release(
    release_id: Annotated[str, typer.Argument(help="the new release's id, such as 2026.12.01")],
    publish: Annotated[
        bool, typer.Option("--publish", help="stage the plan, publish it and move the pointer")
    ] = False,
    accept_diff: Annotated[
        str | None, typer.Option("--accept-diff", help="the sha of the diff the owner accepts")
    ] = None,
) -> None:
    """Plan a release of every checked edition, and publish it with --publish.

    A release with a row that the panel rule read is published only after the owner has approved the
    score page as it is. A dry run says when he has not, and goes on.
    """
    created_at = datetime.now(UTC).replace(microsecond=0)
    try:
        settings = load_release_settings(environ)
    except MissingSettings as error:
        print(f"datadesk: {error}", file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        planned_id = ReleaseId(release_id)
        accepted = None if accept_diff is None else ManifestSha256(accept_diff)
    except ValueError as error:
        print(hide_keys(f"datadesk: {error}", settings.archive), file=sys.stderr)
        raise typer.Exit(1) from None
    try:
        root = Path.cwd()
        cache = DirCache(root / _WORD_CACHE)
        archive, public = s3_store(settings.archive), release_store(settings)
        deps = Deps(None, archive, PdfPlumberReader(), cache, public, None)
        outcome = release_command(deps, root, planned_id, created_at, accepted)
        print(hide_keys(render_plan(outcome), settings.archive), end="")
        code = 0
        problem = panel_approval(root, outcome) if isinstance(outcome, ReleasePlanned) else None
        if problem is not None:
            print(hide_keys(finding_line(problem), settings.archive))
        match outcome:
            case ReleasePlanned() if publish and problem is not None:
                code = 1
            case ReleasePlanned() if publish:
                released = run_release(deps, outcome).manifest.release_id
                print(hide_keys(f"released {released}: the pointer names it", settings.archive))
            case ReleasePlanned():
                print(hide_keys("not published: run again with --publish", settings.archive))
            case ReleaseBlocked():
                code = 1
            case _:
                assert_never(outcome)
    except (
        ReleaseStopped,
        PanelStopped,
        IntegrityError,
        StagingCorrupted,
        EffectError,
    ) as error:
        print(hide_keys(f"datadesk: {error}", settings.archive), file=sys.stderr)
        raise typer.Exit(1) from None
    except PreconditionFailed as error:
        message = (
            f"datadesk: {error} holds other bytes. Plan again, with a new release id when it is "
            "a staged file"
        )
        print(hide_keys(message, settings.archive), file=sys.stderr)
        raise typer.Exit(1) from None
    except BaseException:  # noqa: BLE001
        print(hide_keys(format_exc(), settings.archive), end="", file=sys.stderr)
        raise typer.Exit(1) from None
    if code:
        raise typer.Exit(code)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the `datadesk` command line on `argv`, or on `sys.argv[1:]`, and return its exit code.

    The code is the integer code of a SystemExit that reaches `main`. Any other exception
    propagates.
    """
    try:
        app(args=argv, prog_name="datadesk")
    except SystemExit as stop:
        if isinstance(stop.code, int):
            return stop.code
        raise
    return 0


def _panel_deps(settings: Settings, root: Path) -> Deps:
    """Return the ports of a panel command, which reads the archive bucket and nothing else."""
    cache = DirCache(root / _WORD_CACHE)
    return Deps(None, s3_store(settings), PdfPlumberReader(), cache, None, None)


def _snapshot(root: Path, stopped: type[Exception]) -> RepoSnapshot:
    """Read the checkout, or raise `stopped` with every finding of a checkout it cannot read."""
    repo = gather_repo(root)
    match repo:
        case RepoSnapshot():
            return repo
        case Refused():
            raise stopped(_findings("the checkout cannot be read", repo.findings))
        case _:
            assert_never(repo)


def _findings(heading: str, findings: Sequence[Finding]) -> str:
    return "; ".join([heading, *(f"{f.code} {f.subject}: {f.message}" for f in findings)])


def _write(target: Path, data: bytes) -> Path:
    """Write `data` to `target` through a temporary file with a fixed name in its folder."""
    target.parent.mkdir(parents=True, exist_ok=True)
    written = target.with_name(f".{target.name}.tmp")
    written.write_bytes(data)
    written.replace(target)
    return target


def _fixture_sha(path: Path) -> Sha256 | None:
    """Return the sha that the ``SHA`` line of a fixture `render_fixture` wrote names, or None."""
    found = _FIXTURE_SHA.search(path.read_text(encoding="utf-8"))
    return None if found is None else Sha256(found.group(1))

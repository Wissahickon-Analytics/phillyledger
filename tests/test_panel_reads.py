import os
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import astuple, dataclass, replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from itertools import product
from pathlib import Path
from tomllib import loads

import pytest
from packages.datadesk.tests.fixtures.scans import RUNS as SCANS
from packages.datadesk.tests.shell.test_panel_commands import ASKED, NO_BUCKET
from tests import bib_statements
from tests.bib_statements import every_book, evidence, statement_page
from tests.collections_reports import archived
from tests.test_bib_cross import FEEDS, FUNDS
from tests.test_fy2007_pages import (
    DECEMBER,
    FY2007,
    JUNE,
    MARCH,
    P1,
    PAGES,
    SEPTEMBER,
    TABLES,
    read_as_the_run_does,
)
from tests.test_fy2007_pages import document as document_of_2006
from tests.test_qcmr_names import (
    CASH,
    DATASET_OF,
    DATASETS,
    EXPENSE,
    O3_FIXTURES,
    OBLIGATIONS,
    PERSONAL_SERVICES,
    fixture_checked,
    fixture_documents,
    notes,
    repo,
)
from tests.test_registry_data import REPO
from tests.wage_reports import SCAN, WAGE
from tests.wage_reports import document as wage_document

from checkedtables.cells import Amount, Cell, Reading, Unreadable
from checkedtables.checks.engine import CheckReport, Outcome
from checkedtables.kinds import Grade, SourceKind
from checkedtables.records import CellReading, CorrectedReading, PanelReading, ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import RowKey, Severity
from checkedtables.words import Document, Word
from datadesk.core.catalog import DatasetSpec, Withheld
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.checks.series import _fixed
from datadesk.core.context import Parsed, ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex
from datadesk.core.measures import measure_for, scope_for, subject_of
from datadesk.core.panel.cells import (
    _ARCHIVED_FROM,
    CHECKED_BY,
    BatchCell,
    BatchKind,
    PanelScans,
    ScoreCell,
    before_the_panel,
    calls_of,
    cells_read,
    clear_words,
    examples,
    panel_scans,
    record_reads,
    rule_cells,
    scanned_cells,
    scanned_pages,
    without_later_additions,
)
from datadesk.core.panel.reads import (
    MODELS,
    RUNS,
    Batch,
    CellName,
    PanelCell,
    Reader,
    plan_batches,
)
from datadesk.core.panel.rule import (
    CellReads,
    ModelRun,
    NoCandidate,
    other_reports,
    render_panel,
)
from datadesk.core.parse_plan import CONFIDENCE_FLOOR, ParseJob, parse_context, run_parse_job
from datadesk.core.records import AcksFile, EditionNote, NoteKind, RepoRecords, lane_box
from datadesk.core.tables.catalog import entry
from datadesk.shell.adapters.cache_dir import DirCache
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.loaders.panel import (
    BATCH_CELLS,
    CALLS,
    INK_READS,
    OTHER_FIGURES,
    READS,
    SCORE_CELLS,
    load_batch_cells,
    load_calls,
    load_ink_reads,
    load_reads,
    load_score_cells,
)
from datadesk.shell.ports import Deps
from datadesk.shell.run_panel import (
    PANEL_PATH,
    PanelStopped,
    call_line,
    ink_command,
    panel_reads,
)
from datadesk.shell.run_parse import run_parse
from datadesk.shell.settings import MissingSettings, load_settings

PANEL = REPO / PANEL_PATH
FY2008 = ("qcmr:2007-09-30:none", "qcmr:2007-12-31:none")
WAGE_SCAN = "wage_industry:2023-12-31:none"
STATEMENTS = bib_statements.TABLES
STATEMENT_SCANS = {year: bib_statements.edition(year) for year in range(2011, 2016)}
EARLIER_LINES = {
    "approval.tsv": "d6bace01c4f6424be4f09a073974c0809d442825d5fbe750eb0d1cd321742cc2",
    "batch_2.md": "17a1e69a03df95136155fdf45d581e5bea316f3ee6186fb44c3591652efbd741",
    "batch_cells.tsv": "7c29425bff59de2ea4e11fe7f36dd2e212d78e2806495c588ddf83b8dcaa8bd0",
    "clauses_before.md": "c5aacab2314f1b0b5a3808e64b2cd15dff50d9153a0a858f450584d654058b09",
    "first_batch.tsv": "09056fe1aaad510ccd548888f8a84e6a01223228531aa63a8d6c1f83522b9129",
    "other_figures.tsv": "74dbf6e602fddd5402c02fb38f15b24053858b9d08e4d7ff39837ab2b0fd2879",
    "prompt.md": "46f3b9a1208f214d168e2c5b3046f34b54a99057d0feba6a1ac76e16805a995d",
    "reads/astra.tsv": "95aa10ad524abe5bfde0c225f117598b4bbec326324c67292bef866243e3dfe4",
    "reads/ink.tsv": "5693020c9ebb3c9dcd78b80bc63e0b724303d55476925242eab4c4a26fca76a3",
    "reads/opus.tsv": "869a3062c37816a1cab870259f5635b8cf1694e8248882c3b81c8933ed076c51",
    "reads/sol.tsv": "5c39f10d1f8a12fd403165f461de5ee13a76814ecd33aaa341c680351a5e785f",
    "runs.tsv": "2a70a11fd29252eee53a28e0f401e504204151a2e1aeaf0cebe382bf2e2318a0",
    "scores.md": "23608fbc7d60ae639a715a1b1fe92615c4b685a2cbaf40cda22face1daa519cb",
    "score_cells.tsv": "8f014d7849a99053548fb8cb4417a46511e1bd1e74189246b9e0a5ab2930d46e",
    "sum_check_prompt.md": "04d98cac1efd6768e6b10f2026bfacbade2fde955a9e00ddb89519f1fd096b32",
    "sum_checks.tsv": "0f91f828c99930538be482885821ba6148f821164ff749c0859642894c31528d",
}
AT_THE_FIFTH_BATCH = {
    **EARLIER_LINES,
    "batch_4.md": "9009cf62fba62a238dd5068d7942909a4c74dbc7e1260590a54807da4461bb81",
    "batch_cells.tsv": "6d3f21f7ac3479974de0bb33d8627b7f59d0ef8bde9d6d470d7e0ef8d2b6fadc",
    "other_figures.tsv": "97feb9dba9068b8b258b4bf0dba0328519ca5a7e8c45dbe258e6e5c45e1b5fe4",
    "reads/astra.tsv": "3407a93115dee63416ad05157996fecb4e3875777e4582ae205da52858b3e9f4",
    "reads/ink.tsv": "ad507b13956f59ccfcd902e29ecb7a0861a6276e5677f376dd224a5ba08dc70c",
    "reads/opus.tsv": "adb55e3b6ee95b2617223d49473648c896c4d185cad576dc9356d57e9b786abf",
    "reads/sol.tsv": "58e433de17f368bc1ea709f242a8342df91f28e2781aaf7fc456d6b37f296792",
    "runs.tsv": "d5a9e1db50e710f7867830ef163e510f90321497023e630526839504e51002d4",
}
AT_THE_SEVENTH_BATCH = {
    **AT_THE_FIFTH_BATCH,
    "batch_6.md": "5621ba663a08b79b4568c7ab2235f3ccd6c8cac5e6cf6289eadb2dcf7c4ab1b6",
    "batch_cells.tsv": "873287c267c7aca8c970a02e971d8a4a239fb122f05b37cdecb3e421494c38bd",
    "other_figures.tsv": "854e41fb19cdd09b5976333f63dc49f652a8876e29cc829788d737a93589db38",
    "reads/astra.tsv": "c08ca66ce83785f721c0ba5d582b977867f1705cbcd482f7dcf23a9eb4ea21ad",
    "reads/ink.tsv": "8a90d7064027bc2ded0950aafe3ef39cb60226ecc694c3345a3537dc34dd468c",
    "reads/opus.tsv": "7df430d23f3561c838ebb4a1b03c24130b6cd11e2d0f1ff9edefbcd93242c385",
    "reads/sol.tsv": "adab43725cac63c8c946345994b7207db574e817283e1b00673504518636346a",
    "runs.tsv": "49bf3555ff6269e13e1cf33a1292eb0367dc4d3106b9f0ef1ba38e637a43a1d9",
}
AT_THE_EIGHTH_BATCH = {
    **AT_THE_SEVENTH_BATCH,
    "batch_cells.tsv": "6b637dd83b1168abfbe2d5e339592abdf5ec09e5899b6fd261ccc8ad91100e82",
    "reads/astra.tsv": "c166090335b06c56150ab3faaaa3793929ccecf193c37768878612629cbe95f9",
    "reads/ink.tsv": "0305d5b6bb149dc270b3206133d9e8114a8ed0d1b95642b266ed5674efed313d",
    "reads/opus.tsv": "2c56dc349de194bb072130fb9242941d93687a31b28e14196534e3406a7ae176",
    "reads/sol.tsv": "1bbeec68a6c7a93b02d7866d442ef99b98a0e203a2aa640eb4d67cb87dc12286",
    "runs.tsv": "677a5ac6f93b9acca49bb822e695f9c02e702e80d1b7f67d83d926a93517c668",
}
PINNED = {
    **AT_THE_EIGHTH_BATCH,
    "batch_cells.tsv": "895d4ad6b4568ad3b53abe9f502d7d759f4f73b311c8b52b32f3d596b26a1cee",
    "reads/astra.tsv": "8a42b322ffd4dbde153f44ecdb3a45c9e3dfb6608ba9d7bc81ec774dfb9f7cc1",
    "reads/ink.tsv": "1623465c97ed39ec5076b84662877c7a9ed53af5898d28d90579a61b9538771c",
    "reads/opus.tsv": "874fbdc6b9d85abeeddc1e4a55a06a71f4b2b06f1304bbbe9e875f208687a2f3",
    "reads/sol.tsv": "44e197fd13e6f9a4a3f0a42edc08615ead45cffdd11bc0a001b3a1bfbd4b570f",
    "runs.tsv": "fa71112abd8298388edc2c7b2509d27894fff41df20152175bbef0b8bceac054",
}
FIRST_READS = {
    "reads/astra.tsv": "66b54aebeb1e2601d1267447f3991893178f4b570c65254e87f9190c13921023",
    "reads/ink.tsv": "5ac9ff17aa4f77828eb4f41f3eab039615f3b74e8702667bf024cb35a9df0955",
    "reads/opus.tsv": "ca48fe1559487738ef76af7cb72df7c777fba3e5c6528e7c41a9ce835f614f54",
    "reads/sol.tsv": "02381650c4b5e6c1111ff6c6e41af5774d1222b3cb2f26e9945b59c06c83ba5d",
    "runs.tsv": "b6854ca44a292d079bc8a374475d9ea7dd7d7c94048a2d3ccb52d5fd6491e711",
}
FIRST_BATCH = {
    ("qcmr_cash_revenue", "grid=revenue|line=sales_tax", "m04"): "11.8",
    ("qcmr_cash_revenue", "grid=revenue|line=business_income_receipts_tax", "m09"): "23.6",
    ("qcmr_cash_expense", "grid=expense|line=debt_service_long_term", "m10"): "3.6",
}
BEFORE = {
    "m04": "qcmr_2007_09_30_cash_revenue_sales_tax_m04",
    "m09": "qcmr_2007_09_30_cash_revenue_business_income_receipts_tax_m09",
    "m10": "qcmr_2007_09_30_cash_expense_debt_service_long_term_m10",
}
BATCHES = {
    1: {("qcmr_cash", FY2008[0])},
    2: {("qcmr_obligations", FY2008[1]), ("qcmr_personal_services", FY2008[1])},
    4: set(product(DATASETS, PAGES)),
    6: set(product((*DATASETS, P1), (MARCH, JUNE))),
    8: {(WAGE, WAGE_SCAN)},
    9: set(product((bib_statements.DATASET,), STATEMENT_SCANS.values())),
}
# docs/deviations/step-11.md says why batch 9 holds no doubted number.
RULE_CELLS_ALONE = {1, 9}
SECOND_BATCH = {
    ("qcmr_obligations", BatchKind.RULE): 239,
    ("qcmr_personal_services", BatchKind.RULE): 555,
    ("qcmr_obligations", BatchKind.DOUBTED): 9,
    ("qcmr_personal_services", BatchKind.DOUBTED): 7,
    ("qcmr_obligations", BatchKind.FREED): 3,
}
FOURTH_BATCH = {
    (SEPTEMBER, "qcmr_cash", BatchKind.RULE): 193,
    (DECEMBER, "qcmr_cash", BatchKind.RULE): 153,
    (SEPTEMBER, OBLIGATIONS, BatchKind.RULE): 10,
    (SEPTEMBER, OBLIGATIONS, BatchKind.DOUBTED): 74,
    (SEPTEMBER, PERSONAL_SERVICES, BatchKind.RULE): 151,
    (SEPTEMBER, PERSONAL_SERVICES, BatchKind.DOUBTED): 65,
    (DECEMBER, PERSONAL_SERVICES, BatchKind.RULE): 104,
    (DECEMBER, PERSONAL_SERVICES, BatchKind.DOUBTED): 112,
}
SIXTH_BATCH = {
    (MARCH, "qcmr_cash", BatchKind.RULE): 243,
    (MARCH, "qcmr_cash", BatchKind.DOUBTED): 13,
    (MARCH, OBLIGATIONS, BatchKind.RULE): 149,
    (MARCH, OBLIGATIONS, BatchKind.DOUBTED): 3,
    (MARCH, PERSONAL_SERVICES, BatchKind.RULE): 429,
    (MARCH, PERSONAL_SERVICES, BatchKind.DOUBTED): 6,
    (MARCH, P1, BatchKind.RULE): 56,
    (MARCH, P1, BatchKind.DOUBTED): 1,
    (JUNE, "qcmr_cash", BatchKind.RULE): 120,
    (JUNE, "qcmr_cash", BatchKind.DOUBTED): 3,
    (JUNE, OBLIGATIONS, BatchKind.RULE): 587,
    (JUNE, OBLIGATIONS, BatchKind.DOUBTED): 46,
    (JUNE, PERSONAL_SERVICES, BatchKind.RULE): 675,
    (JUNE, PERSONAL_SERVICES, BatchKind.DOUBTED): 82,
    (JUNE, P1, BatchKind.RULE): 81,
    (JUNE, P1, BatchKind.DOUBTED): 13,
}
SEVENTH_BATCH = {
    (MARCH, "qcmr_cash", BatchKind.DOUBTED): 5,
    (MARCH, OBLIGATIONS, BatchKind.DOUBTED): 119,
    (MARCH, OBLIGATIONS, BatchKind.FREED): 7,
    (MARCH, PERSONAL_SERVICES, BatchKind.DOUBTED): 49,
    (MARCH, PERSONAL_SERVICES, BatchKind.FREED): 11,
    (JUNE, OBLIGATIONS, BatchKind.DOUBTED): 165,
    (JUNE, OBLIGATIONS, BatchKind.FREED): 22,
    (JUNE, PERSONAL_SERVICES, BatchKind.FREED): 1,
}
EIGHTH_BATCH = {(WAGE_SCAN, WAGE, BatchKind.RULE): 109}
NINTH_BATCH = {
    (STATEMENT_SCANS[year], bib_statements.DATASET, BatchKind.RULE): count
    for year, count in {2011: 10, 2012: 5, 2013: 11, 2014: 2, 2015: 2}.items()
}
WITH_NO_POINT = {
    ("grid=expense|line=contributions_indemnities", "m04"): "13",
    ("grid=expense|line=contributions_indemnities", "m08"): "27",
    ("grid=expense|line=employee_benefits", "m08"): "323",
    ("grid=expense|line=purchase_of_services", "m08"): "948",
}
TOLD = re.compile(
    r"\b(?:add|budget|cash|check|city|column|department|dept|fiscal|fund|obligation|philadelphia|"
    r"proven|qcmr|quarter|report|revenue|row|score|sum|table|total|year)s?\b"
)
IN_FIXTURES = {
    (FY2008[0], "qcmr_cash_revenue"): 2,
    (FY2008[0], "qcmr_cash_expense"): 1,
    (FY2008[0], "qcmr_obligations"): 261,
    (FY2008[1], "qcmr_obligations"): 239,
    (FY2008[1], "qcmr_personal_services"): 555,
}
STRATA = {
    "misread": 64,
    "number_fy2008": 268,
    "number_later": 193,
    "digit_fy2008": 40,
    "digit_later": 35,
}


type Place = tuple[Sha256, int, Box]


@cache
def score_cells() -> tuple[ScoreCell, ...]:
    found = load_score_cells((PANEL / SCORE_CELLS).read_text(encoding="utf-8"))
    assert isinstance(found, tuple), found
    return found


@cache
def batch_cells() -> tuple[BatchCell, ...]:
    found = load_batch_cells((PANEL / BATCH_CELLS).read_text(encoding="utf-8"))
    assert isinstance(found, tuple), found
    return found


def cells_of_the_first_batch() -> str:
    header, *lines = (PANEL / BATCH_CELLS).read_text(encoding="utf-8").splitlines(keepends=True)
    return "".join((header, *(line for line in lines if line.startswith("1\t"))))


def batch(number: int) -> tuple[BatchCell, ...]:
    return tuple(each for each in batch_cells() if each.batch == number)


def first_batch() -> tuple[PanelCell, ...]:
    return tuple(each.cell for each in batch(1))


@cache
def unread_repo(number: int = 1) -> RepoSnapshot:
    return before_the_panel(repo(), batch_cells(), number)


def readings_of(snapshot: RepoSnapshot) -> frozenset[CellReading]:
    return frozenset(reading for file in snapshot.records.files for reading in file.readings)


def notes_of(snapshot: RepoSnapshot) -> frozenset[EditionNote]:
    return frozenset(note for file in snapshot.records.files for note in file.notes)


def with_only(
    snapshot: RepoSnapshot, keep: Callable[[EditionNote | CellReading], bool]
) -> RepoSnapshot:
    files = tuple(
        replace(
            file,
            notes=tuple(filter(keep, file.notes)),
            readings=tuple(filter(keep, file.readings)),
        )
        for file in snapshot.records.files
    )
    return replace(snapshot, records=RepoRecords(files))


def with_no_statement_of_a_scan(snapshot: RepoSnapshot) -> RepoSnapshot:
    files = tuple(
        replace(
            file,
            table_pages=tuple(each for each in file.table_pages if each.table not in STATEMENTS),
            readings=tuple(each for each in file.readings if each.table not in STATEMENTS),
        )
        for file in snapshot.records.files
    )
    return replace(snapshot, records=RepoRecords(files))


def read_by_ocr(doc: Document) -> Document:
    pages = (
        replace(page, words=tuple(word for word in page.words if word.confidence != 0))
        for page in doc.pages
    )
    return replace(doc, pages=tuple(pages))


def reparsed(
    documents: Iterable[ParsedDocument], before: RepoSnapshot, after: RepoSnapshot
) -> tuple[ParsedDocument, ...]:
    changed = {
        each.doc_sha256
        for each in (
            *(readings_of(before) ^ readings_of(after)),
            *(notes_of(before) ^ notes_of(after)),
        )
    }
    found = []
    for document in documents:
        if document.version.sha256 in changed:
            job = ParseJob(document.version.sha256, document.table, ())
            document = run_parse_job(job, read_by_ocr(document.doc), parse_context(job, after))
        found.append(document)
    return tuple(found)


@cache
def unread_documents(number: int = 1) -> tuple[ParsedDocument, ...]:
    return reparsed(fixture_documents(), repo(), unread_repo(number))


@cache
def unread_checked(number: int = 1) -> tuple[CheckedEdition, ...]:
    if unread_repo(number) == repo():
        return fixture_checked()
    return checked_in(unread_documents(number), unread_repo(number))


def checked_in(
    documents: Sequence[ParsedDocument], snapshot: RepoSnapshot
) -> tuple[CheckedEdition, ...]:
    datasets = {edition.dataset for edition in fixture_checked()}
    return tuple(
        each for each in check_all(documents, snapshot) if each.dataset in datasets and each.parsed
    )


def panel_cells() -> tuple[PanelCell, ...]:
    return cells_read([each.cell for each in score_cells()], batch_cells(), 1)


def names_read() -> set[CellName]:
    score = [each.cell for each in score_cells()]
    numbers = {each.batch for each in batch_cells()}
    return {cell.name for number in numbers for cell in cells_read(score, batch_cells(), number)}


@cache
def fixture_scans() -> PanelScans:
    names = frozenset(cell.name for cell in panel_cells())
    return panel_scans(unread_documents(), unread_repo(), names)


def in_boxes(places: Iterable[Place]) -> Callable[[Sha256, int, Box], bool]:
    boxes: dict[tuple[Sha256, int], list[Box]] = defaultdict(list)
    for sha, page, box in places:
        boxes[sha, page].append(box)

    def holds(sha: Sha256, page: int, box: Box) -> bool:
        x, y = (box.x0 + box.x1) / 2, (box.top + box.bottom) / 2
        return any(
            each.x0 <= x <= each.x1 and each.top <= y <= each.bottom for each in boxes[sha, page]
        )

    return holds


def of_the_panel(words: Iterable[Word]) -> list[Word]:
    cells = (*(each.cell for each in score_cells()), *fixture_scans().rule)
    taken = in_boxes((cell.name.doc_sha256, cell.page, cell.box) for cell in cells)
    return [word for word in words if taken(word.ref.doc_sha256, word.ref.page, word.box)]


def edition_of(cell: PanelCell) -> str:
    version = repo().index.by_sha(cell.name.doc_sha256)
    assert version is not None
    return version.edition.id()


def test_the_rule_s_cells_need_a_record_and_have_none_of_the_owner_s() -> None:
    rule = fixture_scans().rule
    assert Counter((edition_of(cell), cell.name.table) for cell in rule) == IN_FIXTURES
    signed = in_boxes(
        (reading.doc_sha256, reading.page, reading.box)
        for file in unread_repo().records.files
        for reading in file.readings
        if reading.reading is not None
    )
    assert [cell for cell in rule if signed(cell.name.doc_sha256, cell.page, cell.box)] == []
    assert [cell.seen for cell in rule if not re.search(r"\d|^.$", cell.seen)] == []


def test_the_first_batch_is_the_three_cash_cells() -> None:
    first = first_batch()
    assert {
        (cell.name.table, cell.name.row_key, cell.name.column): cell.seen for cell in first
    } == FIRST_BATCH
    assert {(edition_of(cell), cell.page) for cell in first} == {(FY2008[0], 71)}
    assert {each.cell.name.column: each.before for each in batch(1)} == BEFORE
    assert {each.kind for each in batch(1)} == {BatchKind.RULE}
    passing = {
        cell.name
        for edition in unread_checked()
        if edition.gate.passed
        for cell in rule_cells(edition, repo().catalog.dataset(edition.dataset))
    }
    assert {cell.name for cell in first} == passing


def test_undoing_a_batch_drawn_before_the_unread_places_drops_them() -> None:
    (document,) = [
        each
        for each in fixture_documents()
        if (each.table, each.version.edition.id()) == ("qcmr_obligations", FY2008[0])
    ]
    sha = document.version.sha256
    before_batch_4 = with_only(
        repo(),
        lambda each: (
            each.kind is not NoteKind.BLANK_CELL or each.table not in STATEMENTS
            if isinstance(each, EditionNote)
            else each.doc_sha256 not in _ARCHIVED_FROM
        ),
    )
    before_batch_4 = with_no_statement_of_a_scan(before_batch_4)
    stems = {each.edition.stem() for each in repo().index.versions if each.edition.id() in FY2007}
    acks = tuple(file for file in repo().acks if file.stem not in stems)
    later = {MARCH, JUNE, WAGE_SCAN}
    archived = tuple(v for v in repo().index.versions if v.edition.id() not in later)
    before_batch_4 = replace(before_batch_4, acks=acks, index=ArchiveIndex(archived))
    cut_by_hand = with_only(
        before_batch_4,
        lambda each: (
            each.kind is not NoteKind.LABEL_UNREAD
            if isinstance(each, EditionNote)
            else each.seen != ""
        ),
    )
    late = {*FY2007, WAGE_SCAN}
    before = tuple(each for each in repo().index.versions if each.edition.id() not in late)
    cut_by_hand = replace(cut_by_hand, index=ArchiveIndex(before))
    gone = (len(notes_of(repo()) - notes_of(cut_by_hand)), len(readings_of(before_batch_4)))
    assert gone == (6 + 11, len(readings_of(cut_by_hand)) + 50)
    (by_hand,) = reparsed([document], repo(), cut_by_hand)
    for number in (1, 2, 3):
        snapshot = unread_repo(number)
        assert snapshot == before_the_panel(cut_by_hand, batch_cells(), number)
        (undone,) = reparsed([document], repo(), snapshot)
        assert undone == by_hand, number
    assert (len(by_hand.tables[0].rows), by_hand.doc) == (90, read_by_ocr(document.doc))
    last = before_the_panel(repo(), batch_cells(), 4)
    assert last == before_batch_4
    (kept,) = reparsed([document], cut_by_hand, last)
    assert kept == document
    assert len(kept.tables[0].rows) == 101
    assert without_later_additions(last, 4) == cut_by_hand
    assert without_later_additions(last, 5) == last
    assert {each.doc_sha256 for each in readings_of(last) if not each.seen} == {sha}


def test_each_late_report_was_archived_after_the_batches_that_leave_it_out() -> None:
    held = {version.edition.id(): version.sha256 for version in repo().index.versions}
    first_drawn = {**dict.fromkeys(PAGES, 4), MARCH: 6, JUNE: 6, WAGE_SCAN: 8}
    assert {held[edition]: number for edition, number in first_drawn.items()} == _ARCHIVED_FROM
    assert _ARCHIVED_FROM.keys().isdisjoint(held[run.edition] for run in SCANS)
    assert len(SCANS) == 26
    for number in (1, 2, 3):
        left = {version.edition.id() for version in unread_repo(number).index.versions}
        assert held.keys() - left == {*FY2007, WAGE_SCAN}, number
    fourth = {version.edition.id() for version in unread_repo(4).index.versions}
    assert held.keys() - fourth == {MARCH, JUNE, WAGE_SCAN}
    assert without_later_additions(repo(), 10) == repo()


def pages_and_readings(snapshot: RepoSnapshot) -> Counter[str]:
    return Counter(
        each.table
        for file in snapshot.records.files
        for each in (*file.table_pages, *file.readings)
    )


def test_the_statements_of_the_scans_are_in_no_batch_before_the_ninth() -> None:
    held = pages_and_readings(repo())
    assert {held[table] > 0 for table in STATEMENTS} == {True}
    for number in range(1, 9):
        assert pages_and_readings(unread_repo(number)).keys().isdisjoint(STATEMENTS), number
    assert without_later_additions(repo(), 9) == with_no_statement_of_a_scan(repo())


def other_reports_of_the_second_batch(snapshot: RepoSnapshot) -> list[str]:
    documents = reparsed(fixture_documents(), repo(), snapshot)
    documents += tuple(
        run_parse_job(job, doc, parse_context(job, snapshot))
        for edition in PAGES
        for table in (OBLIGATIONS, PERSONAL_SERVICES)
        if snapshot.index.by_sha((doc := document_of_2006(edition, table)).sha256)
        for job in (ParseJob(doc.sha256, table, ()),)
    )
    names = frozenset(each.cell.name for each in batch(2))
    printed = other_reports(check_all(documents, snapshot), notes(), names)
    return [reported(printed, each.cell.name) for each in batch(2)]


def test_a_draw_that_keeps_the_two_reports_names_them(monkeypatch: pytest.MonkeyPatch) -> None:
    committed = [
        "|".join(
            f"{edition}={value}"
            for edition, value in each.other_reports
            if each.cell.name.table == OBLIGATIONS or edition in O3_FIXTURES
        )
        for each in batch(2)
    ]
    assert other_reports_of_the_second_batch(unread_repo(2)) == committed
    monkeypatch.setattr("datadesk.core.panel.cells._ARCHIVED_FROM", {})
    kept = before_the_panel(repo(), batch_cells(), 2)
    drawn = other_reports_of_the_second_batch(kept)
    changed = [line for line, held in zip(drawn, committed, strict=True) if line != held]
    assert len(changed) > 0
    assert all("qcmr:2006-" in line for line in changed)


def o2_of_fy2008_q1(snapshot: RepoSnapshot) -> CheckedEdition:
    documents = [each for each in fixture_documents() if each.table == "qcmr_obligations"]
    own = [each for each in documents if each.version.edition.id() == FY2008[0]]
    (edition,) = checked_in(reparsed(own, repo(), snapshot), snapshot)
    return edition


def rule_of(edition: CheckedEdition) -> tuple[PanelCell, ...]:
    return rule_cells(edition, repo().catalog.dataset(edition.dataset))


SHADED = (
    "dept=phl_dept_historical_commission",
    "dept=phl_dept_human_services",
    "dept=phl_dept_managing_directors_office",
    "dept=phl_dept_office_of_homeless_services",
    "dept=phl_dept_office_of_innovation_and_technology",
    "dept=phl_dept_police",
    "dept=phl_dept_public_property",
)


def test_a_cell_that_ocr_read_no_word_in_is_a_rule_cell() -> None:
    rule = rule_of(o2_of_fy2008_q1(repo()))
    assert Counter(cell.page for cell in rule) == {23: 184, 24: 167}
    unread = [cell for cell in rule if not cell.seen]
    assert len(unread) == 50
    assert {cell.name.row_key for cell in unread} == set(SHADED)
    gone = unread[0]
    note = EditionNote(
        "made_up",
        NoteKind.BLANK_CELL,
        gone.name.doc_sha256,
        "qcmr_obligations",
        gone.page,
        "Historical Commission",
        gone.name.column,
        "a cell that the page prints blank",
    )
    kept = with_only(
        repo(), lambda each: isinstance(each, EditionNote) or not record_reads(each, gone)
    )
    noted = tuple(
        replace(file, notes=(*file.notes, note)) if file.stem == "qcmr_2007_09_30" else file
        for file in kept.records.files
    )
    blank = o2_of_fy2008_q1(replace(kept, records=RepoRecords(noted)))
    assert set(rule) - set(rule_of(blank)) == {gone}
    assert len(rule_of(blank)) == 350
    assert Counter(each.code for each in blank.gate.findings)["blank_cell"] == 0


def test_a_cell_of_a_row_in_part_unread_is_shown_at_its_lane() -> None:
    edition = o2_of_fy2008_q1(repo())
    (document,) = edition.parsed
    assert isinstance(document.result, Parsed)
    ((table,), (cut,)) = document.result.tables, document.result.cuts
    pages = {page.number: page for page in cut.pages}
    rows = {str(row.key): row for row in table.rows}
    words = {word.ref: word for page in document.doc.pages for word in page.words}
    wider = {}
    for cell, shown in scanned_cells(edition).values():
        assert isinstance(cell, Amount | Unreadable)
        row = rows[shown.name.row_key]
        own = Box.around(words[ref].box for ref in cell.words)
        if shown.name.row_key not in SHADED:
            assert shown.box == own, shown.name
            continue
        lane = lane_box(pages[row.page], row, shown.name.column)
        assert lane is not None
        drawn_in = Box(lane.x0 + 1, lane.top, lane.x1, lane.bottom)
        assert shown.box == Box.around([own, drawn_in])
        assert shown.box.x1 >= lane.x1, shown.name
        if shown.seen and shown.box != drawn_in:
            wider[shown.name.row_key, shown.name.column] = shown.seen
    assert len(wider) == 6
    assert wider["dept=phl_dept_police", "prior_actual"] == "¥1,403,612,984"
    shaded = [each for _, each in scanned_cells(edition).values() if each.name.row_key in SHADED]
    assert len(shaded) == 63
    assert Counter(bool(each.seen) for each in shaded) == {False: 50, True: 13}
    kept = with_only(
        repo(),
        lambda each: (
            isinstance(each, EditionNote) or not any(record_reads(each, cell) for cell in shaded)
        ),
    )
    of_the_panel = {
        f"made_up_{at}": panel_record(BatchCell(4, BatchKind.RULE, each, None, ()), f"made_up_{at}")
        for at, each in enumerate(shaded)
    }
    every = [(cell, shown) for cell, shown in scanned_cells(edition).values()]
    for record, own in zip(of_the_panel.values(), shaded, strict=True):
        assert [each.name for _, each in every if record_reads(record, each)] == [own.name]
        others = [cell for cell, each in every if each != own and each.page == own.page]
        beside = [words[ref] for cell in others for ref in getattr(cell, "words", ())]
        assert not [word for word in beside if record.box.contains(word.box, 1)], own.name
    after = o2_of_fy2008_q1(with_records(kept, of_the_panel))
    read = {
        shown.name: cell.reading
        for cell, shown in scanned_cells(after).values()
        if isinstance(cell, Amount) and shown.name.row_key in SHADED
    }
    assert read == {each.name: Reading.PANEL_UNCERTAIN for each in shaded}
    assert {each.code for each in after.gate.findings}.isdisjoint(
        {"unused_record", "stale_reading", "reading_refused"}
    )


def with_records(snapshot: RepoSnapshot, records: Mapping[str, CellReading]) -> RepoSnapshot:
    files = []
    for file in snapshot.records.files:
        shas = {reading.doc_sha256 for reading in file.readings}
        own = {name: each for name, each in records.items() if each.doc_sha256 in shas}
        kept = tuple(own.pop(reading.id, reading) for reading in file.readings)
        files.append(replace(file, readings=(*kept, *own.values())))
    return replace(snapshot, records=RepoRecords(tuple(files)))


def panel_record(each: BatchCell, record: str) -> PanelReading:
    null = next((one for one in readings_of(repo()) if one.id == each.before), None)
    name, cell = each.cell.name, each.cell
    return PanelReading(
        record,
        name.doc_sha256,
        name.table,
        cell.page,
        null.box if null else cell.box,
        null.seen if null else cell.seen,
        "1",
        Grade.UNCERTAIN,
        (),
        null.reason if null else "made up",
    )


@cache
def made_up_fourth_batch() -> tuple[tuple[BatchCell, ...], RepoSnapshot]:
    records = readings_of(repo())
    cells = tuple(
        BatchCell(
            4,
            BatchKind.RULE,
            cell,
            next((each.id for each in records if record_reads(each, cell)), None),
            (),
        )
        for cell in rule_of(o2_of_fy2008_q1(repo()))
    )
    names = {each.before or f"made_up_{at}": each for at, each in enumerate(cells)}
    *_, left = (name for name, each in names.items() if not each.cell.seen)
    decided = {name: panel_record(each, name) for name, each in names.items() if name != left}
    return cells, with_records(repo(), decided)


def with_the_second_batch_decided() -> RepoSnapshot:
    names = {each: each.before or f"made_up_{at}" for at, each in enumerate(batch(2))}
    return with_records(repo(), {name: panel_record(each, name) for each, name in names.items()})


def test_undoing_a_batch_gives_the_records_before_it() -> None:
    nulls = {reading.id: reading for reading in readings_of(unread_repo())}
    for each in batch(1):
        assert each.before is not None
        assert nulls[each.before].reading is None
        assert record_reads(nulls[each.before], each.cell)
    assert not any(isinstance(reading, PanelReading) for reading in readings_of(unread_repo()))
    assert {
        reading.id for reading in readings_of(unread_repo(2)) if isinstance(reading, PanelReading)
    } == set(BEFORE.values())
    decided = with_the_second_batch_decided()
    assert len(readings_of(decided) - readings_of(repo())) == len(batch(2))
    assert before_the_panel(decided, batch_cells(), 2) == unread_repo(2)
    assert before_the_panel(decided, batch_cells(), 1) == unread_repo()


STEM = "qcmr_2007_12_31"


def test_undoing_a_batch_drops_the_acknowledgments_that_its_command_wrote() -> None:
    file = next(each for each in repo().acks if (each.dataset, each.stem) == ("qcmr_cash", STEM))
    (person, *_) = file.acknowledgments
    assert person.expects[0].key.doc_sha256 in {each.cell.name.doc_sha256 for each in batch(2)}
    written = replace(person, id="written", reviewed_by=CHECKED_BY)
    both = replace(file, acknowledgments=(*file.acknowledgments, written))
    alone = AcksFile("qcmr_made_up", STEM, (written,))
    held = tuple(both if each == file else each for each in repo().acks)
    planted = replace(repo(), acks=(*held, alone))
    assert before_the_panel(planted, batch_cells(), 2).acks == unread_repo(2).acks
    assert file in unread_repo(2).acks
    of_the_first = [each for each in batch_cells() if each.batch == 1]
    assert before_the_panel(planted, of_the_first, 1).acks == planted.acks


def test_undoing_a_batch_puts_back_the_null_reading_of_each_cell_that_a_note_calls_blank() -> None:
    blank = [each for each in batch(9) if not each.cell.seen]
    of_the_cell = {
        each.before: EditionNote(
            f"{each.before}_blank",
            NoteKind.BLANK_CELL,
            each.cell.name.doc_sha256,
            each.cell.name.table.partition("|")[0],
            each.cell.page,
            "The label.",
            each.cell.name.column,
            "The page prints nothing in this cell.",
            RowKey.parse(each.cell.name.row_key),
        )
        for each in blank
    }
    noted = next(iter(of_the_cell.values()))
    others = (
        replace(noted, id="of_another_row", row=RowKey.of(line="made_up")),
        replace(noted, id="of_another_column", value="made_up"),
        replace(noted, id="of_another_table", table="made_up"),
        replace(noted, id="of_another_kind", kind=NoteKind.DROP_LINE, row=None),
    )
    files = tuple(
        replace(
            file,
            readings=tuple(each for each in file.readings if each.id not in of_the_cell),
            notes=(
                *file.notes,
                *(
                    note
                    for note in (*of_the_cell.values(), *others)
                    if any(note.doc_sha256 == own.doc_sha256 for own in file.table_pages)
                ),
            ),
        )
        for file in unread_repo(9).records.files
    )
    planted = replace(repo(), records=RepoRecords(files))
    undone = before_the_panel(planted, batch_cells(), 9)
    assert notes_of(undone) - notes_of(unread_repo(9)) == set(others)

    def told(snapshot: RepoSnapshot) -> set[CellReading]:
        return {replace(each, reason="made up") for each in readings_of(snapshot)}

    assert told(undone) == told(unread_repo(9))
    assert notes_of(before_the_panel(planted, batch_cells(), 10)) == notes_of(planted)


def test_undoing_a_batch_removes_a_null_reading_that_the_batch_brought() -> None:
    brought = {
        f"brought_{at}": ReviewedReading(
            f"brought_{at}",
            each.cell.name.doc_sha256,
            each.cell.name.table,
            each.cell.page,
            each.cell.box,
            SourceKind.OCR,
            each.cell.seen,
            None,
            "made up",
        )
        for at, each in enumerate(batch(2))
        if each.kind is BatchKind.DOUBTED
    }
    assert brought
    later = with_records(repo(), brought)
    assert len(readings_of(later)) == len(readings_of(repo())) + len(brought)
    assert before_the_panel(later, batch_cells(), 2) == unread_repo(2)
    assert before_the_panel(later, batch_cells(), batch_cells()[-1].batch + 1) == later


def test_each_failure_that_no_rule_cell_reads_has_its_operands_in_the_batch() -> None:
    kinds = {each.cell.name: each.kind for each in batch(2)}
    rule = {name for name, kind in kinds.items() if kind is BatchKind.RULE}
    failures = 0
    read = set()
    for edition in unread_checked(2):
        if (edition.dataset, edition.version.edition.id()) in BATCHES[2]:
            cells = printed_cells(edition)
            for operands in failures_with_no_rule_cell(edition, rule):
                failures += 1
                read |= operands
                assert {name for name in operands if cells[name].sure} <= kinds.keys()
    assert (failures, len(read)) == (5, 15)
    (given,) = read - kinds.keys()
    assert (given.row_key, given.column) == ("dept=phl_finance_indemnities", "projection_vs_target")
    assert {kinds[name] for name in read - {given}} == {BatchKind.DOUBTED}


def test_the_second_batch_is_the_rule_s_cells_the_doubted_and_the_freed() -> None:
    assert Counter((each.cell.name.table, each.kind) for each in batch(2)) == SECOND_BATCH
    assert len(batch(2)) == 813
    pinned = {each.cell.name: each.other_reports for each in batch_cells()}
    drawn = drawn_batch_cells(fixture_documents(), lambda _: pinned, (1, 2))
    assert drawn.splitlines() == lines_of_the_batches((1, 2))
    contradicted = {
        (each.cell.name.row_key, each.cell.name.column)
        for each in batch(2)
        if each.kind is BatchKind.DOUBTED
        and each.other_reports
        and Decimal(each.cell.seen.replace(",", "")) not in {n for _, n in each.other_reports}
    }
    assert contradicted == {
        ("dept=phl_group_city_representative_commerce", "adopted"),
        ("line=total_general_fund|metric=positions", "adopted"),
    }


@cache
def documents_of_2006() -> tuple[ParsedDocument, ...]:
    return tuple(
        read_as_the_run_does(edition, table)
        for edition in PAGES
        for table in (OBLIGATIONS, PERSONAL_SERVICES, *CASH)
    )


def counts_of(number: int) -> Counter[tuple[str, str, BatchKind]]:
    dataset = {
        **DATASET_OF,
        P1: P1,
        WAGE: WAGE,
        **dict.fromkeys(STATEMENTS, bib_statements.DATASET),
    }
    return Counter(
        (edition_of(each.cell), dataset[each.cell.name.table.partition("|")[0]], each.kind)
        for each in batch(number)
    )


def test_the_fourth_batch_is_the_rule_s_cells_and_the_doubted_of_2006() -> None:
    assert counts_of(4) == FOURTH_BATCH
    pinned = {each.cell.name: each.other_reports for each in batch_cells()}
    drawn = drawn_batch_cells(documents_of_2006(), lambda _: pinned, (4,))
    assert drawn.splitlines() == lines_of_the_batches((4,))


@cache
def documents_of_2007() -> tuple[ParsedDocument, ...]:
    return tuple(
        read_as_the_run_does(edition, table) for edition in (MARCH, JUNE) for table in TABLES
    )


def test_the_sixth_batch_is_the_rule_s_cells_and_the_doubted_of_2007() -> None:
    assert counts_of(6) == SIXTH_BATCH
    pinned = {each.cell.name: each.other_reports for each in batch_cells()}
    drawn = drawn_batch_cells(documents_of_2007(), lambda _: pinned, (6,))
    assert drawn.splitlines() == lines_of_the_batches((6,))


def test_the_seventh_batch_asks_for_no_cell_that_the_panel_has_read() -> None:
    assert counts_of(7) == SEVENTH_BATCH
    read = {each.cell.name for each in batch_cells() if each.batch < 7}
    read |= {each.cell.name for each in score_cells()}
    assert read.isdisjoint(each.cell.name for each in batch(7))


@cache
def documents_of_2023() -> tuple[ParsedDocument, ...]:
    pages = tuple(page for report in SCAN for page in wage_document(report).pages)
    job = ParseJob(pages[0].doc_sha256, WAGE, ())
    return (run_parse_job(job, Document(job.doc_sha256, pages), parse_context(job, repo())),)


def test_the_eighth_batch_is_each_growth_that_ocr_left_unread() -> None:
    assert counts_of(8) == EIGHTH_BATCH
    before = unread_repo(8)
    (scan,) = reparsed(documents_of_2023(), repo(), before)
    (edition,) = (each for each in check_all([scan], before) if each.parsed)
    assert edition.gate.blocking == ()
    assert Counter(each.code for each in edition.gate.findings) == {"unreadable_cell": 109}
    drawn = drawn_batch_cells([scan], lambda _: {}, (8,))
    assert drawn.splitlines() == lines_of_the_batches((8,))


@cache
def documents_of_the_scans() -> tuple[ParsedDocument, ...]:
    return tuple(
        bib_statements.parsed(table, year, *(statement_page(year, page) for page in pages))
        for (table, year), pages in bib_statements.PANEL_PAGES.items()
    )


def test_the_ninth_batch_is_the_open_cells_of_the_statements_and_no_other() -> None:
    assert counts_of(9) == NINTH_BATCH
    listed = {
        (line["edition"], line["page"], line["table"], line["row"], line["column"], line["ocr"])
        for line in evidence("step-11/open-cells.tsv")
    }
    assert len(listed) == len(batch(9)) == 30
    assert {
        (
            edition_of(cell),
            str(cell.page),
            cell.name.table,
            cell.name.row_key,
            cell.name.column,
            cell.seen,
        )
        for cell in (each.cell for each in batch(9))
    } == listed


def test_each_cell_of_the_ninth_batch_on_a_summary_s_fixture_is_the_rule_s() -> None:
    pinned = {each.cell.name: each.other_reports for each in batch_cells()}
    summaries = [each for each in documents_of_the_scans() if each.table == bib_statements.SUMMARY]
    drawn = drawn_batch_cells(summaries, lambda _: pinned, (9,)).splitlines()
    shas = {document.version.sha256: document.doc.pages for document in summaries}
    pages = {(sha, str(page.number)) for sha, held in shas.items() for page in held}
    header, *lines = lines_of_the_batches((9,))
    held = [line for line in lines if (line.split("\t")[2], line.split("\t")[6]) in pages]
    found = Counter(int(line.split("\t")[6]) for line in held)
    assert found == {50: 1, 58: 3, 62: 1, 69: 1, 70: 4, 73: 4}
    assert drawn == [header, *held]


def test_each_cell_of_the_ninth_batch_with_no_word_has_a_null_reading_of_its_own() -> None:
    nulls = {each.id: each for each in readings_of(unread_repo(9)) if each.reading is None}
    own = {each.before: each.cell for each in batch(9) if not each.cell.seen}
    assert len(own) == 18
    assert {each.before for each in batch(9) if each.cell.seen} == {None}
    assert all(name and record_reads(nulls[name], cell) for name, cell in own.items())
    of_the_scans = {id for id, each in nulls.items() if each.table in STATEMENTS}
    assert of_the_scans == own.keys()

    blank = CellReads({ModelRun(reader, run): "blank" for reader in Reader for run in RUNS}, None)
    stems = {version.sha256: version.edition.stem() for version in repo().index.versions}
    written = render_panel([NoCandidate(each.cell, blank) for each in batch(9)], [], stems, {})
    ids = [str(record["id"]) for record in loads(written)["reading"]]
    assert len(set(ids)) == 30
    assert own.keys() <= set(ids)
    assert [id for id in ids if not re.fullmatch(r"[a-z0-9_]+", id)] == []


def test_the_six_reads_of_each_cell_of_the_ninth_batch_are_what_its_page_prints() -> None:
    listed = {
        (line["page"], line["table"], line["row"], line["column"]): (line["prints"], line["reads"])
        for line in evidence("step-11/open-cells.tsv")
    }
    assert [reads for prints, reads in listed.values() if reads != (prints or "blank")] == []
    assert Counter(reads for _, reads in listed.values() if reads in ("blank", "--")) == {
        "blank": 11,
        "--": 7,
    }
    given = {
        (str(cell.page), cell.name.table, cell.name.row_key, cell.name.column): reads.models
        for cell, reads in panel_reads(PANEL, [each.cell for each in batch(9)]).items()
    }
    assert {len(models) for models in given.values()} == {6}
    assert {at: set(models.values()) for at, models in given.items()} == {
        at: {reads} for at, (_, reads) in listed.items()
    }


def test_a_record_reads_a_dash_in_the_seven_cells_that_six_reads_give_one_and_in_no_other() -> None:
    dashes = [each for each in readings_of(repo()) if each.reading == "--"]
    given = panel_reads(PANEL, [each.cell for each in batch(9)])
    read = [cell for cell, own in given.items() if set(own.models.values()) == {"--"}]
    assert len(dashes) == len(read) == 7
    assert {(each.seen, each.table) for each in dashes} == {("", table) for table in STATEMENTS}
    assert all(any(record_reads(each, cell) for each in dashes) for cell in read)


def test_the_fourth_batch_moves_no_record_of_fy2008_q1() -> None:
    assert {edition_of(each.cell) for each in batch(4)} == set(PAGES)
    held, undone = (
        next(file for file in snapshot.records.files if file.stem == "qcmr_2007_09_30")
        for snapshot in (repo(), unread_repo(4))
    )
    assert undone == held


@pytest.mark.parametrize(
    ("number", "documents_of", "counts", "doubted"),
    [
        (4, documents_of_2006, {PanelReading: 611}, 0),
        (
            6,
            documents_of_2007,
            {PanelReading: 2_404, ReviewedReading: 1, CorrectedReading: 1},
            66,
        ),
    ],
)
def test_a_cell_with_no_record_keeps_the_scans_value(
    number: int,
    documents_of: Callable[[], tuple[ParsedDocument, ...]],
    counts: dict[type[CellReading], int],
    doubted: int,
) -> None:
    shas = {sha for sha, first in _ARCHIVED_FROM.items() if first == number}
    records = [each for each in readings_of(repo()) if each.doc_sha256 in shas]
    assert Counter(type(each) for each in records) == counts
    own = [each for each in batch_cells() if each.cell.name.doc_sha256 in shas]
    ruled = {each.cell.name: one for each in own for one in records if record_reads(one, each.cell)}
    kinds = {each.cell.name: each.kind for each in own}
    of_the_rule = {name for name, kind in kinds.items() if kind is BatchKind.RULE}
    assert of_the_rule <= ruled.keys() <= kinds.keys()
    assert len(ruled.keys() - of_the_rule) == doubted
    unread = unread_repo(number)
    scanned, held = (
        {
            name: printed.cell
            for edition in check_all(documents, snapshot)
            if edition.parsed
            for name, printed in printed_cells(edition).items()
        }
        for documents, snapshot in (
            (reparsed(documents_of(), repo(), unread), unread),
            (documents_of(), repo()),
        )
    )
    assert scanned.keys() == held.keys()
    assert {name for name in held if held[name] != scanned[name]} == ruled.keys()
    assert {name for name in ruled if not isinstance(held[name], Amount)} == {
        name for name, one in ruled.items() if one.reading is None
    }


def kinds_drawn_from(document: ParsedDocument) -> dict[tuple[str, str], BatchKind]:
    _, *lines = drawn_batch_cells([document], lambda _: {}, (4,)).splitlines()
    fields = (line.split("\t") for line in lines)
    return {(each[4], each[5]): BatchKind(each[1]) for each in fields}


def test_a_cash_number_with_no_point_is_drawn() -> None:
    before = unread_repo(4)
    (december,) = reparsed([read_as_the_run_does(DECEMBER, EXPENSE)], repo(), before)
    (edition,) = (each for each in check_all([december], before) if each.parsed)
    numbers = {
        (name.row_key, name.column): each
        for name, each in printed_cells(edition).items()
        if isinstance(each.cell, Amount)
    }
    with_no_point = {at: each for at, each in numbers.items() if "." not in each.words[0].text}
    assert {at: each.words[0].text for at, each in with_no_point.items()} == WITH_NO_POINT
    drawn = kinds_drawn_from(december)
    assert {drawn[at] for at in WITH_NO_POINT} == {BatchKind.RULE}

    sure = {each.words[0].ref for each in with_no_point.values()}
    pages = tuple(
        replace(
            page,
            words=tuple(
                replace(word, confidence=99.0) if word.ref in sure else word for word in page.words
            ),
        )
        for page in december.doc.pages
    )
    job = ParseJob(december.version.sha256, december.table, ())
    doc = replace(december.doc, pages=pages)
    drawn = kinds_drawn_from(run_parse_job(job, doc, parse_context(job, before)))
    assert {at for at, kind in drawn.items() if kind is BatchKind.DOUBTED} == WITH_NO_POINT.keys()


def cash_of_2007() -> tuple[CheckedEdition, ...]:
    before = unread_repo(6)
    documents = [each for each in documents_of_2007() if each.table in CASH]
    return check_all(reparsed(documents, repo(), before), before)


def test_each_cash_number_of_2007_with_no_point_is_drawn() -> None:
    kinds = {each.cell.name: each.kind for each in batch(6)}
    drawn = Counter(
        (edition.version.edition.id(), kinds.get(name))
        for edition in cash_of_2007()
        for name, each in printed_cells(edition).items()
        if isinstance(each.cell, Amount) and "." not in each.cell.text
    )
    assert drawn == {
        (MARCH, BatchKind.RULE): 43,
        (MARCH, BatchKind.DOUBTED): 3,
        (JUNE, BatchKind.RULE): 16,
    }


def test_batch_6_holds_the_annual_wage_tax() -> None:
    # QCASH-Q22: OCR gives each of the three less confidence than the floor.
    printed = {"m06": "85.8", "m11": "109.7", "total": "1,165.9"}
    row = "grid=revenue|line=wage_earnings_net_profits"
    cash = repo().catalog.dataset("qcmr_cash")
    of_the_rule = {
        cell.name.column: (cell.page, cell.seen)
        for edition in cash_of_2007()
        for cell in rule_cells(edition, cash)
        if (edition_of(cell), cell.name.row_key) == (JUNE, row)
    }
    of_the_batch = {
        each.cell.name.column: (each.cell.page, each.cell.seen)
        for each in batch(6)
        if each.kind is BatchKind.RULE
        and (edition_of(each.cell), each.cell.name.row_key) == (JUNE, row)
    }
    for column, text in printed.items():
        assert of_the_rule.get(column) == (71, text)
        assert of_the_batch.get(column) == (71, text)


def test_a_freed_cell_with_reads_is_in_no_call() -> None:
    score = [each.cell for each in score_cells()]
    (again,) = {each.name for each in score} & {each.cell.name for each in batch(2)}
    assert (again.row_key, again.column) == (
        "dept=phl_finance_indemnities",
        "projection_vs_adopted",
    )
    first, second = (
        [call for run in RUNS for call in calls_of(score, batch_cells(), n, run)] for n in (1, 2)
    )
    assert [call.number for call in first] == [*range(1, 33)] * 2
    assert [call.number for call in second] == [*range(33, 76)] * 2
    asked = Counter(cell.name for call in second for cell in call.cells)
    assert set(asked) == {each.cell.name for each in batch(2)} - {again}
    assert len(asked) == 812
    assert set(asked.values()) == {len(RUNS)}
    assert asked.keys().isdisjoint(cell.name for call in first for cell in call.cells)


def test_the_third_batch_asks_for_no_score_cell_that_it_frees() -> None:
    score = [each.cell for each in score_cells()]
    again = {each.name for each in score} & {each.cell.name for each in batch(3)}
    assert {each.kind for each in batch(3) if each.cell.name in again} == {BatchKind.FREED}
    assert Counter(name.table for name in again) == {
        "qcmr_obligations": 3,
        "qcmr_personal_services": 4,
    }
    without = [each for each in batch_cells() if each.cell.name not in again or each.batch < 3]
    assert len(without) == len(batch_cells()) - len(again)
    for run in RUNS:
        calls = calls_of(score, batch_cells(), 3, run)
        assert calls == calls_of(score, without, 3, run)
        assert [call.number for call in calls] == [76, 77, 78]
        asked = [cell.name for call in calls for cell in call.cells]
        assert len(asked) == len(set(asked)) == 43
        assert set(asked) == {each.cell.name for each in batch(3)} - again


def test_each_cell_of_the_second_batch_has_a_record_s_id_of_its_own() -> None:
    held = {reading.id for reading in readings_of(unread_repo(2))}
    blank = CellReads({ModelRun(reader, run): "blank" for reader in Reader for run in RUNS}, None)
    stems = {version.sha256: version.edition.stem() for version in repo().index.versions}
    cells = [each.cell for each in batch(2)]
    nulls = [each for each in readings_of(unread_repo(2)) if each.reading is None]
    written = loads(render_panel([NoCandidate(cell, blank) for cell in cells], nulls, stems, {}))
    records = [str(record["id"]) for record in written["reading"]]
    assert len(set(records)) == len(records) == len([each for each in batch(2) if not each.before])
    assert held.isdisjoint(records)
    named = loads(render_panel([NoCandidate(cell, blank) for cell in cells], [], stems, {}))[
        "reading"
    ]
    given = {str(record["id"]) for record in named}
    assert {each.before for each in batch(2) if each.before} <= given


def test_a_withheld_cell_is_not_the_rule_s_and_an_unpinned_number_is() -> None:
    cells = {(cell.name.table, cell.name.row_key, cell.name.column) for cell in fixture_cash()}
    assert cells == FIRST_BATCH.keys()
    spec = repo().catalog.dataset("qcmr_cash")
    column = Withheld(
        (RowKey.parse("grid=revenue|line=sales_tax"),), ("m04",), (FY2008[0],), "a test"
    )
    left = {cell.name.column for cell in fixture_cash(spec=replace(spec, withheld=(column,)))}
    assert left == {"m09", "m10"}
    unpinned = set(fixture_cash(report=CheckReport((), ()))) - set(fixture_cash())
    assert len(unpinned) > 0
    printed = {
        each.name: each for each in printed_cells(cash_of_fy2008_q1()).values() if each.faint
    }
    assert {cell.name for cell in unpinned} <= printed.keys()


def cash_of_fy2008_q1() -> CheckedEdition:
    return next(
        each
        for each in unread_checked()
        if (each.dataset, each.version.edition.id()) == ("qcmr_cash", FY2008[0])
    )


def fixture_cash(
    spec: DatasetSpec | None = None, report: CheckReport | None = None
) -> tuple[PanelCell, ...]:
    edition = cash_of_fy2008_q1()
    return rule_cells(
        replace(edition, report=report or edition.report),
        spec or repo().catalog.dataset(edition.dataset),
    )


def test_the_score_cells_are_split_as_shape_1_says() -> None:
    cells = score_cells()
    assert Counter(cell.stratum.value for cell in cells) == STRATA
    for stratum in STRATA:
        drawn = sorted(
            (cell for cell in cells if cell.stratum == stratum),
            key=lambda each: sha256(
                f"{each.cell.name.doc_sha256}|{each.cell.name.table}|{each.cell.name.row_key}|"
                f"{each.cell.name.column}".encode()
            ).hexdigest(),
        )
        halves = [cell.half.value for cell in drawn]
        assert halves == [("set", "score")[rank % 2] for rank in range(len(drawn))]
    assert {(cell.edition in FY2008, cell.stratum.value) for cell in cells} >= {
        (True, "number_fy2008"),
        (False, "number_later"),
        (True, "digit_fy2008"),
        (False, "digit_later"),
    }
    assert not {
        cell.cell.name
        for cell in cells
        if (cell.edition in FY2008) != cell.stratum.value.endswith("fy2008")
        and cell.stratum != "misread"
    }
    assert {cell.edition for cell in cells if edition_of(cell.cell) != cell.edition} == set()


def test_the_batches_of_a_run_follow_the_order_of_shape_3() -> None:
    cells = panel_cells()
    assert len({cell.name for cell in cells}) == 603
    assert calls_of([each.cell for each in score_cells()], batch_cells(), 1, 1) == (
        plan_batches(cells, 1)
    )
    places = []
    for run in RUNS:
        batches = plan_batches(cells, run)
        assert [len(batch.cells) for batch in batches] == [*[19] * 31, 14]
        drawn = [
            sha256(f"{run}|{cell.name.order}".encode()).hexdigest()
            for batch in batches
            for cell in batch.cells
        ]
        assert drawn == sorted(drawn)
        places.append({cell.name: batch.number for batch in batches for cell in batch.cells})
    assert places[0] != places[1]


def names_in(text: str) -> set[str]:
    cells = (*(each.cell for each in score_cells()), *(each.cell for each in batch_cells()))
    names = {
        part
        for name in (cell.name for cell in cells)
        for own in (name.table, name.row_key, name.column)
        for part in re.split(r"[|=]", own)
        if not part.isdigit()
    }
    return (names & set(re.findall(r"[a-z_]+", text.lower()))) | set(TOLD.findall(text.lower()))


def test_the_prompt_names_no_cell_no_sum_and_no_report() -> None:
    prompt = (PANEL / "prompt.md").read_text(encoding="utf-8")
    assert names_in(prompt) == set()
    printed = {each.cell.seen for each in score_cells() if len(each.cell.seen) > 1}
    assert {each for each in printed if each in prompt} == set()


type LineOf = Callable[[Reader, Batch, bytes, Path], str]

DRAW = Path("/draw")


def shapes_of_the_calls(line_of: LineOf) -> Counter[tuple[Reader, int, str]]:
    prompt, score = (PANEL / "prompt.md").read_bytes(), [each.cell for each in score_cells()]
    found: Counter[tuple[Reader, int, str]] = Counter()
    for number in {each.batch for each in batch_cells()}:
        for run in RUNS:
            for call in calls_of(score, batch_cells(), number, run):
                images = " ".join(f"{image:03d}.png" for image in range(1, len(call.cells) + 1))
                name = f"r{run}_b{call.number:02d}"
                for reader in Reader:
                    line = line_of(reader, call, prompt, DRAW)
                    folder, log = f"{DRAW}/{name}_46f3b9a1", f"{DRAW}/{reader}_{name}.jsonl"
                    assert (line.count(folder), line.count(log)) == (1, 1)
                    shape = line.replace(folder, "{folder}").replace(log, "{log}")
                    found[reader, number, shape.replace(images, "{images}")] += 1
    return found


def test_each_call_of_the_batches_tells_its_reader_its_prompt_and_its_images_alone() -> None:
    shapes = shapes_of_the_calls(call_line)
    told = {
        reader: f"(cd {{folder}} && {ASKED[reader]} < prompt.md > {{log}})" for reader in Reader
    }
    assert {(reader, shape) for reader, _, shape in shapes} == set(told.items())
    assert {number: shapes[Reader.OPUS, number, told[Reader.OPUS]] for number in (1, 2)} == {
        1: 64,
        2: 86,
    }
    assert sum(count for (_, number, _), count in shapes.items() if number == 2) == 258
    said = " ".join(told.values()).replace("--skip-git-repo-check", "")
    assert names_in(said) == set()


@pytest.mark.parametrize(
    "leak",
    [
        pytest.param(lambda call: call.cells[0].seen, id="a_read"),
        pytest.param(lambda call: call.cells[0].name.row_key, id="a_cell"),
        pytest.param(lambda _: "departments_add_up is 200 off", id="a_sum"),
    ],
)
@pytest.mark.parametrize("reader", Reader)
def test_a_leak_in_the_calls_of_the_second_batch_alone_changes_their_shape(
    reader: Reader, leak: Callable[[Batch], str]
) -> None:
    def leaking(asked: Reader, call: Batch, prompt: bytes, folder: Path) -> str:
        line = call_line(asked, call, prompt, folder)
        if asked is not reader or call.number < 33:
            return line
        return line.replace(" < prompt.md", f" '{leak(call)}' < prompt.md")

    honest = {(own, number, shape) for own, number, shape in shapes_of_the_calls(call_line)}
    moved = {each for each in shapes_of_the_calls(leaking) if each not in honest}
    assert {own for own, _, _ in moved} == {reader}
    assert {number for _, number, _ in moved} == {each.batch for each in batch_cells()} - {1}


def test_no_example_word_is_of_a_score_cell_or_a_rule_cell() -> None:
    scans = fixture_scans()
    pages = {(cell.name.doc_sha256, cell.page) for cell in panel_cells()} & scans.clear.keys()
    shown = [word for at in pages for word in examples(scans.clear[at])]
    assert len(shown) == 6 * len(pages) > 0
    assert of_the_panel(shown) == []


def test_no_known_digit_is_of_a_score_cell_or_a_rule_cell() -> None:
    scans = fixture_scans()
    known = [word for words in scans.clear.values() for word in words]
    assert len(known) > 10_000
    assert of_the_panel(known) == []
    document = next(each for each in fixture_documents() if clear_words([each], frozenset()))
    free = clear_words([document], frozenset())
    names = frozenset(
        CellName(table.doc_sha256, str(table.id), str(row.key), column.name)
        for table in document.tables
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if free[0].ref in getattr(cell, "words", ())
    )
    assert clear_words([document], names) == free[1:]


def test_each_panel_file_has_its_pinned_sha256() -> None:
    held = {
        str(path.relative_to(PANEL)): sha256(path.read_bytes()).hexdigest()
        for path in PANEL.rglob("*")
        if path.is_file()
    }
    assert held == PINNED


def earlier_lines(path: str, last: int = 3) -> str:
    header, *lines = (PANEL / path).read_text(encoding="utf-8").splitlines(keepends=True)
    score, numbers = [each.cell for each in score_cells()], range(1, last + 1)
    calls = {str(call.number) for n in numbers for call in calls_of(score, batch_cells(), n, 1)}
    read = {
        "\t".join(astuple(cell.name))
        for number in numbers
        for cell in cells_read(score, batch_cells(), number)
    }
    later = {sha for sha, first in _ARCHIVED_FROM.items() if first > last}

    def is_earlier(line: str) -> bool:
        fields = line.split("\t")
        if path == BATCH_CELLS:
            return int(fields[0]) in numbers
        if path == CALLS:
            return fields[3] in calls
        if path == OTHER_FIGURES:
            return fields[0] not in later
        return path not in {*READS.values(), INK_READS} or "\t".join(fields[:4]) in read

    return "".join((header, *filter(is_earlier, lines)))


def put_the_earlier_lines_in(root: Path, last: int = 3) -> None:
    for path in (BATCH_CELLS, CALLS, INK_READS, OTHER_FIGURES, *READS.values()):
        (root / PANEL_PATH / path).write_text(earlier_lines(path, last), encoding="utf-8")


@pytest.mark.parametrize(
    ("last", "lines"),
    [
        (3, EARLIER_LINES),
        (5, AT_THE_FIFTH_BATCH),
        (7, AT_THE_SEVENTH_BATCH),
        (8, AT_THE_EIGHTH_BATCH),
    ],
)
def test_the_lines_of_the_earlier_batches_are_unchanged(last: int, lines: dict[str, str]) -> None:
    held = {path: sha256(earlier_lines(path, last).encode()).hexdigest() for path in lines}
    assert held == lines


def test_each_cell_has_two_reads_of_each_of_the_three_models() -> None:
    names = names_read()
    assert len(names) == 603 + 812 + 43 + 862 + 3 + 2507 + 379 + 109 + 30
    for reader, path in READS.items():
        reads = load_reads(reader, (PANEL / path).read_text(encoding="utf-8"), names)
        assert isinstance(reads, tuple), reads
        assert {(each.cell, each.run) for each in reads} == {
            (name, run) for name in names for run in RUNS
        }


def test_the_rows_of_the_first_603_cells_are_unchanged() -> None:
    first = {"\t".join(astuple(cell.name)) for cell in panel_cells()}
    calls = {str(call.number) for run in RUNS for call in plan_batches(panel_cells(), run)}
    for path, digest in FIRST_READS.items():
        header, *lines = (PANEL / path).read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [
            line
            for line in lines
            if (
                line.split("\t")[3] in calls
                if path == CALLS
                else "\t".join(line.split("\t")[:4]) in first
            )
        ]
        assert sha256("".join((header, *kept)).encode()).hexdigest() == digest, path


def test_the_classifier_has_a_line_for_each_cell() -> None:
    names = names_read()
    reads = load_ink_reads((PANEL / INK_READS).read_text(encoding="utf-8"), names)
    assert isinstance(reads, tuple), reads
    assert {each.cell for each in reads} == names


def test_runs_names_the_model_and_the_prompt_of_each_read() -> None:
    calls = load_calls((PANEL / CALLS).read_text(encoding="utf-8"))
    assert isinstance(calls, tuple), calls
    made = {(call.reader, call.run, call.batch): call for call in calls}
    score = [each.cell for each in score_cells()]
    batches = {
        (reader, run, call.number)
        for reader in Reader
        for run in RUNS
        for number in {each.batch for each in batch_cells()}
        for call in calls_of(score, batch_cells(), number, run)
    }
    assert made.keys() == batches
    prompt = sha256((PANEL / "prompt.md").read_bytes()).hexdigest()
    own = {at for at, call in made.items() if call.model == MODELS[call.reader]}
    assert {at: call.model for at, call in made.items() if at not in own} == {
        (Reader.OPUS, 1, 52): "claude-opus-5-5"
    }
    assert {call.prompt_sha256 for call in calls} == {prompt}
    assert all(date(2026, 12, 23) <= call.read_on for call in calls)


def held_deps() -> Deps:
    try:
        settings = load_settings(os.environ)
    except MissingSettings as error:
        pytest.skip(str(error))
    cache_dir = DirCache(REPO / ".cache/words")
    return Deps(None, s3_store(settings), PdfPlumberReader(), cache_dir, None, None)


@dataclass(frozen=True)
class Printed:
    edition: str
    name: CellName
    page: int
    cell: Cell
    words: tuple[Word, ...]

    @property
    def faint(self) -> bool:
        return any((word.confidence or 100) < CONFIDENCE_FLOOR for word in self.words)

    @property
    def sure(self) -> bool:
        if isinstance(self.cell, Amount):
            return self.cell.reading is Reading.DIRECT and not self.faint
        return not isinstance(self.cell, Unreadable) and not self.faint


def printed_cells(edition: CheckedEdition) -> dict[CellName, Printed]:
    found = {}
    for document in edition.parsed:
        words = {word.ref: word for page in document.doc.pages for word in page.words}
        for table in document.tables:
            for row in table.rows:
                for column, cell in zip(table.columns, row.cells, strict=True):
                    name = CellName(table.doc_sha256, str(table.id), str(row.key), column.name)
                    own = tuple(words[ref] for ref in getattr(cell, "words", ()) if ref in words)
                    found[name] = Printed(edition.version.edition.id(), name, row.page, cell, own)
    return found


def figures(edition: CheckedEdition) -> dict[CellName, tuple[str, ...]]:
    notes = tuple(note for file in repo().records.files for note in file.notes)
    found = {}
    for table in (table for document in edition.parsed for table in document.tables):
        table_entry = entry(table.id.name)
        named = frozenset(column.name for column in table.columns if column.printed)
        scope, _ = scope_for(edition.version, table.id, named, notes)
        eras = {era.name: era for era in table_entry.eras}
        measures = table_entry.measures(eras[table.era], scope)
        for row in table.rows:
            for column in named:
                subject = subject_of(measure_for(measures, row.key, column), scope)
                if subject is not None and _fixed(subject):
                    name = CellName(table.doc_sha256, str(table.id), str(row.key), column)
                    found[name] = (edition.dataset, name.table, name.row_key, str(subject))
    return found


type Reports = Mapping[CellName, tuple[tuple[str, Decimal], ...]]


def printed_elsewhere(checked: Sequence[CheckedEdition]) -> Reports:
    printed: dict[tuple[str, ...], set[tuple[str, Decimal]]] = defaultdict(set)
    figure: dict[CellName, tuple[str, tuple[str, ...]]] = {}
    for edition in checked:
        cells, own = printed_cells(edition), edition.version.edition.id()
        for name, key in figures(edition).items():
            figure[name] = (own, key)
            cell = cells[name].cell
            if isinstance(cell, Amount) and cells[name].sure:
                printed[key].add((own, cell.printed))
    return {
        name: tuple(sorted(each for each in printed[key] if each[0] != own))
        for name, (own, key) in figure.items()
    }


def told(cell: PanelCell) -> tuple[str, str, str]:
    sides = (cell.box.x0, cell.box.top, cell.box.x1, cell.box.bottom)
    return str(cell.page), ",".join(f"{side:.2f}" for side in sides), cell.seen


def reported(reports: Reports, name: CellName) -> str:
    return "|".join(f"{edition}={value}" for edition, value in reports.get(name, ()))


def panel_cell(each: Printed) -> PanelCell:
    box = Box.around(word.box for word in each.words)
    return PanelCell(each.name, each.page, box, " ".join(word.text for word in each.words))


def drawn_score_cells(checked: Sequence[CheckedEdition]) -> str:
    proven: dict[CellName, Printed] = {}
    alone: set[CellName] = set()
    reports = printed_elsewhere(checked)
    for edition in checked:
        if not scanned_pages(repo(), edition.version):
            continue
        cells = printed_cells(edition)
        at = {(name.table, name.row_key, name.column): name for name in cells}
        for result in edition.report.results:
            if (result.outcome, result.severity, result.bound) != (
                Outcome.PASS,
                Severity.BLOCK,
                Decimal(0),
            ):
                continue
            read = [
                cells[at[str(each.table), str(each.row), each.column]]
                for each in (result.total, *result.parts)
            ]
            unsure = {each.name for each in read if not each.sure}
            proven |= {name: cells[name] for name in unsure}
            alone |= unsure if len(unsure) == 1 else set()
    pools: dict[str, list[Printed]] = defaultdict(list)
    for name, each in proven.items():
        if not isinstance(each.cell, Amount):
            continue
        if each.cell.reading is Reading.CORRECTED:
            pools["misread"].append(each)
        elif name in alone and each.cell.reading is not Reading.UNTESTED:
            size = "digit" if len(re.sub(r"\D", "", str(each.cell.printed))) == 1 else "number"
            pools[f"{size}_{'fy2008' if each.edition in FY2008 else 'later'}"].append(each)
    lines = []
    for stratum, count in STRATA.items():
        drawn = sorted(pools[stratum], key=lambda each: each.name.order)
        for rank, each in enumerate(drawn[:count]):
            assert isinstance(each.cell, Amount)
            page, box, _ = told(panel_cell(each))
            lines.append(
                (
                    stratum,
                    ("set", "score")[rank % 2],
                    each.edition,
                    *astuple(each.name),
                    page,
                    box,
                    each.cell.text,
                    str(each.cell.printed),
                    reported(reports, each.name),
                    each.name.order[:12],
                )
            )
    lines.sort(key=lambda line: (line[2], line[4], line[7], line[5], line[6]))
    header = (PANEL / SCORE_CELLS).read_text(encoding="utf-8").partition("\n")[0]
    return "".join(f"{line}\n" for line in (header, *map("\t".join, lines)))


def failures_with_no_rule_cell(
    edition: CheckedEdition, rule: Collection[CellName]
) -> list[frozenset[CellName]]:
    at = {(name.table, name.row_key, name.column): name for name in printed_cells(edition)}
    failing = [
        frozenset(
            at[str(each.table), str(each.row), each.column]
            for each in (result.total, *result.parts)
        )
        for result in edition.report.results
        if (result.outcome, result.severity) == (Outcome.FAIL, Severity.BLOCK)
    ]
    return [read for read in failing if read.isdisjoint(rule)]


def doubted_in(
    edition: CheckedEdition, rule: Collection[CellName], reports: Reports
) -> dict[CellName, Printed]:
    sure = {
        name: each
        for name, each in printed_cells(edition).items()
        if isinstance(each.cell, Amount) and each.sure and each.words
    }
    failing = {name for read in failures_with_no_rule_cell(edition, rule) for name in read}
    # WAGE-Q47: later reports restate the taxes, so one that prints another number is no doubt.
    reports = {} if edition.dataset == WAGE else reports
    return {
        name: each
        for name, each in sure.items()
        if name in failing
        or (isinstance(each.cell, Amount) and name.table in CASH and "." not in each.cell.text)
        or (
            (elsewhere := {value for _, value in reports.get(name, ())})
            and isinstance(each.cell, Amount)
            and each.cell.printed not in elsewhere
        )
    }


def freed_by(
    doubted: Mapping[CellName, Printed],
    documents: Sequence[ParsedDocument],
    snapshot: RepoSnapshot,
) -> tuple[PanelCell, ...]:
    blank = {
        f"blank_{at}": ReviewedReading(
            f"blank_{at}",
            name.doc_sha256,
            name.table,
            each.page,
            panel_cell(each).box,
            SourceKind.OCR,
            panel_cell(each).seen,
            None,
            "a sure number taken away",
        )
        for at, (name, each) in enumerate(doubted.items())
    }
    after = with_records(snapshot, blank)
    shas = {name.doc_sha256 for name in doubted}
    own = [each for each in documents if each.version.sha256 in shas]
    return tuple(
        cell
        for edition in check_all(reparsed(own, snapshot, after), after)
        if edition.parsed
        for cell in rule_cells(edition, after.catalog.dataset(edition.dataset))
        if cell.name not in doubted
    )


def reports_of_the_archive(checked: Sequence[CheckedEdition]) -> Reports:
    notes = [note for file in repo().records.files for note in file.notes]
    reports = printed_elsewhere(checked)
    assert other_reports(checked, notes, frozenset(reports)) == reports
    return reports


def lines_of_the_batches(numbers: Collection[int]) -> list[str]:
    header, *lines = (PANEL / BATCH_CELLS).read_text(encoding="utf-8").splitlines()
    return [header, *(line for line in lines if int(line.partition("\t")[0]) in numbers)]


# The checks between the statements of a Budget in Brief came after batch 9, and one of them pins a
# cell of it, a zero of FY2012 page 58 (docs/deviations/step-11.md).
def as_the_batch_was_drawn(edition: CheckedEdition) -> CheckedEdition:
    before = tuple(
        each for each in edition.report.results if each.key.check_id not in (FEEDS, FUNDS)
    )
    return replace(edition, report=replace(edition.report, results=before))


def drawn_batch_cells(
    documents: Sequence[ParsedDocument],
    reports_of: Callable[[Sequence[CheckedEdition]], Reports],
    numbers: Iterable[int],
) -> str:
    lines = []
    for number in numbers:
        gates = BATCHES[number]
        snapshot = unread_repo(number)
        parsed = reparsed(documents, repo(), snapshot)
        checked = check_all(parsed, snapshot)
        reports = reports_of(checked)
        found: dict[PanelCell, BatchKind] = {}
        doubted: dict[CellName, Printed] = {}
        for edition in checked:
            if (edition.dataset, edition.version.edition.id()) not in gates:
                continue
            rule = rule_cells(
                as_the_batch_was_drawn(edition), snapshot.catalog.dataset(edition.dataset)
            )
            found |= dict.fromkeys(rule, BatchKind.RULE)
            if number not in RULE_CELLS_ALONE:
                doubted |= doubted_in(edition, {cell.name for cell in rule}, reports)
        found |= {panel_cell(each): BatchKind.DOUBTED for each in doubted.values()}
        if doubted:
            ruled = {cell.name for cell in found}
            tables = {name.table for name in ruled}
            found |= {
                cell: BatchKind.FREED
                for cell in freed_by(doubted, parsed, snapshot)
                if cell.name not in ruled and cell.name.table in tables
            }
        nulls = [each for each in readings_of(snapshot) if each.reading is None]
        for cell in found:
            before = [each.id for each in nulls if record_reads(each, cell)]
            assert len(before) <= 1
            lines.append(
                (
                    str(number),
                    found[cell],
                    *astuple(cell.name),
                    *told(cell),
                    *(before or [""]),
                    reported(reports, cell.name),
                )
            )
    header = "batch\tkind\tdoc_sha256\ttable\trow_key\tcolumn\tpage\tbox\tseen\tbefore\t"
    return "".join(f"{line}\n" for line in (f"{header}other_reports", *map("\t".join, lines)))


@pytest.mark.enable_socket
def test_the_score_cells_are_the_proven_cells_of_the_archive() -> None:
    parsed = run_parse(held_deps(), unread_repo())
    checked = check_all(parsed, unread_repo())
    held = (PANEL / SCORE_CELLS).read_text(encoding="utf-8")
    assert drawn_score_cells(checked).splitlines() == held.splitlines()
    scans = panel_scans(parsed, unread_repo(), frozenset(each.cell.name for each in score_cells()))
    assert Counter((edition_of(cell), cell.name.table) for cell in scans.rule) == IN_FIXTURES


@pytest.mark.enable_socket
def test_the_batch_cells_are_the_archive_s() -> None:
    snapshot = without_later_additions(repo(), 3)
    parsed = run_parse(held_deps(), snapshot)
    drawn = drawn_batch_cells(parsed, reports_of_the_archive, (1, 2))
    assert drawn.splitlines() == lines_of_the_batches((1, 2))
    printed = reports_of_the_archive(check_all(reparsed(parsed, repo(), snapshot), snapshot))
    third = {each.cell.name: each.other_reports for each in batch(3)}
    assert third == {name: printed.get(name, ()) for name in third}


@pytest.mark.enable_socket
def test_batch_4_is_the_draw_of_2006() -> None:
    parsed = run_parse(held_deps(), unread_repo(4))
    drawn = drawn_batch_cells(parsed, reports_of_the_archive, (4,))
    assert drawn.splitlines() == lines_of_the_batches((4,))
    printed = reports_of_the_archive(check_all(reparsed(parsed, unread_repo(4), repo()), repo()))
    fifth = {each.cell.name: each.other_reports for each in batch(5)}
    assert fifth == {name: printed.get(name, ()) for name in fifth}


@pytest.mark.enable_socket
def test_batch_6_is_the_draw_of_2007() -> None:
    parsed = run_parse(held_deps(), unread_repo(6))
    drawn = drawn_batch_cells(parsed, reports_of_the_archive, (6,))
    assert drawn.splitlines() == lines_of_the_batches((6,))


@pytest.mark.enable_socket
def test_batch_8_is_the_draw_of_december_2023() -> None:
    parsed = [document for each in archived(WAGE).values() for document in each.parsed]
    drawn = drawn_batch_cells(parsed, reports_of_the_archive, (8,))
    assert drawn.splitlines() == lines_of_the_batches((8,))


@pytest.mark.enable_socket
def test_batch_9_is_the_draw_of_the_fund_statements() -> None:
    parsed = [document for each in every_book().values() for document in each.parsed]
    drawn = drawn_batch_cells(parsed, reports_of_the_archive, (9,))
    assert drawn.splitlines() == lines_of_the_batches((9,))


@pytest.mark.enable_socket
def test_the_ink_file_is_the_command_s(tmp_path: Path) -> None:
    deps = held_deps()
    (tmp_path / PANEL_PATH).mkdir(parents=True)
    for name in (SCORE_CELLS, BATCH_CELLS):
        (tmp_path / PANEL_PATH / name).write_bytes((PANEL / name).read_bytes())
    written = ink_command(deps, with_the_second_batch_decided(), tmp_path).read_bytes()
    assert written == (PANEL / INK_READS).read_bytes()


def test_ink_stops_when_an_envelope_is_missing(tmp_path: Path) -> None:
    (tmp_path / PANEL_PATH).mkdir(parents=True)
    for name in (SCORE_CELLS, BATCH_CELLS):
        (tmp_path / PANEL_PATH / name).write_bytes((PANEL / name).read_bytes())
    held = sorted(tmp_path.rglob("*"))
    with pytest.raises(PanelStopped) as stopped:
        ink_command(NO_BUCKET, repo(), tmp_path)
    named = str(stopped.value).removeprefix("the archive has no OCR envelope of ").split(", ")
    assert f"{FY2008[0]} page 23" in named
    assert len(set(named)) == len(named) == 518
    assert sorted(tmp_path.rglob("*")) == held

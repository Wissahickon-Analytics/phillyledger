"""Which pages of a file to read and where their words are cached, and one table's parse of it.

A `WordJob` names the pages of a text layer and the cache key of their words, and an `OcrPage`
names one page of a scan whose words come from its archived Textract envelope. A `ParseJob`
names one table of one file, `parse_context` gives the parser what it reads beside the words,
and `run_parse_job` runs the table's parser. `plan_parse` decides every job for the whole
archive from a `ParseSnapshot`, and the declared pages of a scan that still lack an envelope.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from hashlib import sha256
from json import dumps
from re import compile
from typing import assert_never

from checkedtables.kinds import SourceKind
from checkedtables.records import CellRecords
from checkedtables.refs import Sha256
from checkedtables.words import Document
from datadesk.core.codec import FORMAT
from datadesk.core.context import (
    Failed,
    ParseContext,
    Parsed,
    ParsedDocument,
    RepoSnapshot,
    Waiting,
)
from datadesk.core.domain import ArchiveIndex
from datadesk.core.glyphs import named_tool
from datadesk.core.ocr import OCR_CONFIG, OcrPage, ocr_pages
from datadesk.core.records import (
    GlyphNames,
    RepoRecords,
    misplaced_labels,
    records_for,
    unread_places,
)
from datadesk.core.rowschemas import schema_for
from datadesk.core.tables.catalog import TABLES, entry

CONFIDENCE_FLOOR = 95.0

_WORD_KEY = compile(r"[0-9a-f]{64}")


class WordKey(str):
    """The key of one entry in the word cache, as the 64 lowercase hex characters of a sha256.

    It is not a `Sha256`: it hashes the inputs that decide a page's words, not one file's
    bytes. It equals its text, so a file name or a dictionary key takes it as text. The
    constructor is the one builder, and it checks the rule.

    Raises
    ------
    ValueError
        When the value is not a `str` of 64 lowercase hex characters.
    """

    __slots__ = ()

    def __new__(cls, text: str) -> "WordKey":  # noqa: PYI034
        """Build the key from the 64 characters the check matched, never from `str(text)`."""
        checked = _WORD_KEY.fullmatch(text) if isinstance(text, str) else None
        if checked is None:
            raise ValueError(f"word key {text!r} is not 64 lowercase hex characters")
        return super().__new__(cls, checked.group())

    def __repr__(self) -> str:
        """Return the expression that rebuilds this key, such as ``WordKey('7c4a...')``."""
        return f"WordKey({super().__repr__()})"


def word_key(doc_sha256: Sha256, pages: tuple[int, ...], tool: str) -> WordKey:
    """Return the key under which the word cache keeps these pages of a file, as read by `tool`.

    The key is the sha256 of the JSON list of the codec's `FORMAT`, the file's sha, the pages
    and the tool string, written with no spaces. A change to any of the four gives another key,
    so the cache never serves words of another file, page set, extractor or byte layout.

    Parameters
    ----------
    pages : tuple[int, ...]
        The 1-based pages asked for, as the word job holds them. Empty means every page.
    tool : str
        The extractor and its settings, as `WordSource.tool` gives them.
    """
    text = dumps([FORMAT, doc_sha256, list(pages), tool], separators=(",", ":"))
    return WordKey(sha256(text.encode("utf-8")).hexdigest())


@dataclass(frozen=True, slots=True)
class WordJob:
    """The pages of one file to read with one source, and the cache entry that holds them.

    Attributes
    ----------
    doc_sha256 : Sha256
        The sha256 of the publisher file.
    pages : tuple[int, ...]
        The 1-based pages, strictly ascending. Empty means every page.
    source : SourceKind
        The source that reads the pages.
    cache_key : WordKey
        The key of the cache entry that holds the words.
    names : tuple[GlyphNames, ...]
        The file's glyph names, which the PDF reader reads the pages through. The key holds them
        (`text_layer_job`).

    Raises
    ------
    ValueError
        When a page is below 1, or the pages are not strictly ascending, as when one is asked
        for twice.
    """

    doc_sha256: Sha256
    pages: tuple[int, ...]
    source: SourceKind
    cache_key: WordKey
    names: tuple[GlyphNames, ...] = ()

    def __post_init__(self) -> None:
        """Refuse a page below 1 and pages that are not strictly ascending."""
        if any(page < 1 for page in self.pages):
            raise ValueError(f"a word job asks for a page below 1: {self.pages}")
        if list(self.pages) != sorted(set(self.pages)):
            raise ValueError(f"a word job's pages are not strictly ascending: {self.pages}")


def text_layer_job(
    doc_sha256: Sha256, pages: tuple[int, ...], names: Sequence[GlyphNames], tool: str
) -> WordJob:
    """Return the job that reads a file's text layer through the file's glyph names.

    `tool` is the PDF reader's tool string with no names. The key holds it as `named_tool` gives
    it, so a file with no names keeps the key that `tool` alone gives, and changed names give
    another key.
    """
    key = word_key(doc_sha256, pages, named_tool(tool, names))
    return WordJob(doc_sha256, pages, SourceKind.TEXT_LAYER, key, tuple(names))


@dataclass(frozen=True, slots=True)
class ParseJob:
    """One table to read from the words of one file.

    The parse result is not cached, so the job holds no key of its own (design section 18.4).

    Attributes
    ----------
    doc_sha256 : Sha256
        The sha256 of the publisher file.
    table : str
        The name of a `TABLES` entry.
    word_keys : tuple[WordKey, ...]
        The cache entries whose pages join into the document the parser reads.
    """

    doc_sha256: Sha256
    table: str
    word_keys: tuple[WordKey, ...]


def ocr_word_key(page: OcrPage) -> WordKey:
    """Return the key under which the word cache keeps the words of one OCR page.

    It is the word key of the page alone with the page's tool string, which names the config,
    the turn and `OCR_WORDS`, so a change to any of them gives another key.
    """
    return word_key(page.doc_sha256, (page.number,), page.tool)


@dataclass(frozen=True, slots=True)
class ParseSnapshot:
    """What `plan_parse` reads: the archive, the records and what the caches hold.

    Attributes
    ----------
    records : RepoRecords
        The checkout's records, whose word sources and `TablePages` name a scan's OCR pages.
    cached : frozenset[WordKey]
        The keys the word cache holds, read once by the shell.
    tool : str
        The tool string of the PDF reader, which every word key of a text layer holds.
    archived : frozenset[str]
        The keys of the OCR envelopes the archive holds, listed once by the shell.
    """

    index: ArchiveIndex
    records: RepoRecords
    cached: frozenset[WordKey]
    tool: str
    archived: frozenset[str]


@dataclass(frozen=True, slots=True)
class ParsePlan:
    """The words to extract and decode, the tables to parse and those that wait, in index order.

    Attributes
    ----------
    extract : tuple[WordJob, ...]
        One whole-document text-layer job for each parsed file that is not a scan and whose
        key the cache lacks.
    decode : tuple[OcrPage, ...]
        Each declared page of a scan whose words the cache lacks, when every page that its
        table declares has an archived envelope.
    parse : tuple[ParseJob, ...]
        One job for each current version and each table of its series, but a table of a scan
        that waits or that declares no page.
    waiting : tuple[ParsedDocument, ...]
        For each table of a scan one of whose own declared pages has no envelope, the
        `Waiting` result that stands for its parse.
    ocr_missing : tuple[OcrPage, ...]
        The declared pages with no archived envelope, each in `to_ask` or `to_import`.
    """

    extract: tuple[WordJob, ...]
    decode: tuple[OcrPage, ...]
    parse: tuple[ParseJob, ...]
    waiting: tuple[ParsedDocument, ...]
    ocr_missing: tuple[OcrPage, ...]

    @property
    def to_ask(self) -> tuple[OcrPage, ...]:
        """The missing pages that ``datadesk ocr --spend`` asks Textract for, one call each."""
        return tuple(page for page in self.ocr_missing if page.config == OCR_CONFIG)

    @property
    def to_import(self) -> tuple[OcrPage, ...]:
        """The missing pages whose saved responses ``datadesk ocr --saved`` archives."""
        return tuple(page for page in self.ocr_missing if page.config != OCR_CONFIG)


def plan_parse(snapshot: ParseSnapshot) -> ParsePlan:
    """Plan the parse of every table of every current version that the index holds.

    A version is current when no other version of its edition supersedes it. A version of a
    series that no `TABLES` entry names gets no job. A scan, whose records give `ocr_pages`, is
    read from the archived envelopes of its declared pages alone, each page under a word key of
    its own (`ocr_word_key`), and its text layer is never read. Each table of a scan waits for
    its own declared pages alone. When one of them has no envelope, the table gets a `Waiting`
    result in place of a parse and the page joins `ocr_missing`, and the scan's other tables
    are parsed. A table of a scan that declares no page gets no job, so `check_all` gives it
    ``not_parsed``. Every other version is read whole, from its text layer and through its glyph
    names, under one word key. A word job is planned only when the cache lacks its key, so the
    executor never reads the cache to decide again (design section 4.4).
    """
    current = (snapshot.index.current(version.edition) for version in snapshot.index.versions)
    versions = tuple(dict.fromkeys(version for version in current if version is not None))
    extract: list[WordJob] = []
    decode: list[OcrPage] = []
    jobs: list[ParseJob] = []
    waiting: list[ParsedDocument] = []
    missing: list[OcrPage] = []
    for version in versions:
        sha = version.sha256
        tables = [table.name for table in TABLES if table.series == version.edition.series]
        if not tables:
            continue
        records = records_for(snapshot.records, sha, version.edition.period)
        if not ocr_pages(records):
            job = text_layer_job(sha, (), records.glyph_names, snapshot.tool)
            if job.cache_key not in snapshot.cached:
                extract.append(job)
            jobs += (ParseJob(sha, name, (job.cache_key,)) for name in tables)
            continue
        for name in tables:
            pages = ocr_pages(records.of_tables(frozenset({name})))
            if lacking := tuple(page for page in pages if page.key not in snapshot.archived):
                missing += lacking
                waiting.append(ParsedDocument(version, name, Document(sha, ()), Waiting(lacking)))
            elif pages:
                decode += (page for page in pages if ocr_word_key(page) not in snapshot.cached)
                jobs.append(ParseJob(sha, name, tuple(ocr_word_key(page) for page in pages)))
    return ParsePlan(
        tuple(extract),
        tuple(dict.fromkeys(decode)),
        tuple(jobs),
        tuple(waiting),
        tuple(dict.fromkeys(missing)),
    )


def parse_context(job: ParseJob, repo: RepoSnapshot) -> ParseContext:
    """Give the parser of a job what it reads beside the words of the job's file.

    The context holds the file's index entry, the job's row schema narrowed by `schema_for` to
    the file's edition, when the table has a schema file, the registry, and the notes,
    readings, corrections, dash rules and `TablePages` records of the file and the job's table.
    Its confidence floor is `CONFIDENCE_FLOOR`, the one floor of every series (decision 8). An
    OCR word under it needs a reviewed reading or a correction, except in a number that the
    pinned floor of the table's catalog entry keeps for a check to pin (decision 46). A table
    with no entry keeps none.

    The tables of a dataset that print the same lines share the schema file of the dataset, as the
    six forms of the realty transfer reports do.

    Raises
    ------
    KeyError
        When the index holds no file of the job's sha, which is a bug of the job's builder.
    """
    version = repo.index.by_sha(job.doc_sha256)
    if version is None:
        raise KeyError(job.doc_sha256)
    table = next((table for table in TABLES if table.name == job.table), None)
    named = {job.table} if table is None else {job.table, table.dataset}
    schemas = tuple(
        schema_for(source, version, repo.registry) for source in repo.rows if source.table in named
    )
    records = records_for(repo.records, version.sha256, version.edition.period)
    records = records.of_tables(frozenset({job.table}))
    pinned_floor = None if table is None else table.pinned_floor
    rules = tuple(record.rule for record in records.dash_rules)
    cell_records = CellRecords(records.readings, rules, CONFIDENCE_FLOOR, pinned_floor)
    return ParseContext(
        version, schemas, repo.registry, cell_records, records.notes, records.table_pages
    )


def run_parse_job(job: ParseJob, doc: Document, ctx: ParseContext) -> ParsedDocument:
    """Run the parser of the job's table on the words of the job's file.

    On a scan the parser also reads the words that `unread_places` puts where OCR read none. The
    result holds the document with them, so each word that a cell names is found there.

    Raises
    ------
    ValueError
        When the document, the job and the context are not all of one file, so a table never
        takes the period of another edition (F064).
    KeyError
        When `TABLES` has no entry of the job's table.
    """
    if not doc.sha256 == job.doc_sha256 == ctx.version.sha256:
        shas = ", ".join(sha[:8] for sha in (doc.sha256, job.doc_sha256, ctx.version.sha256))
        raise ValueError(f"the document, the job and the context name the files {shas}")
    doc, unproven, used = unread_places(doc, job.table, ctx.notes, ctx.cell_records.readings)
    result = entry(job.table).parse(doc, ctx)
    match result:
        case Parsed():
            labels = misplaced_labels(doc, result.tables, ctx.notes)
            findings = tuple(sorted((*result.findings, *unproven, *labels)))
            result = replace(result, findings=findings, used=result.used | used)
        case Failed():
            result = Failed(tuple(sorted((*result.findings, *unproven))))
        case _:
            assert_never(result)
    return ParsedDocument(ctx.version, job.table, doc, result)

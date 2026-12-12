"""Which pages of a file to read and where their words are cached, and one table's parse of it.

A `WordJob` names the pages and the cache key of their words. A `ParseJob` names one table of
one file, `parse_context` gives the parser what it reads beside the words, and `run_parse_job`
runs the table's parser. `plan_parse` decides both kinds of job for the whole archive from a
`ParseSnapshot`. The OCR half of design section 3.2, `ocr_missing` and `plan_ocr`, joins at
steps 7 and 8 with the first page that needs OCR.
"""

from dataclasses import dataclass
from hashlib import sha256
from json import dumps
from re import compile

from checkedtables.kinds import SourceKind
from checkedtables.records import CellRecords
from checkedtables.refs import Sha256
from checkedtables.words import Document
from datadesk.core.codec import FORMAT
from datadesk.core.context import ParseContext, ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex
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
    compare : SourceKind or None
        A second source to read the same pages with, for `compare_sources`.
    cache_key : WordKey
        The key of the cache entry that holds the words.

    Raises
    ------
    ValueError
        When a page is below 1, or the pages are not strictly ascending, as when one is asked
        for twice.
    """

    doc_sha256: Sha256
    pages: tuple[int, ...]
    source: SourceKind
    compare: SourceKind | None
    cache_key: WordKey

    def __post_init__(self) -> None:
        """Refuse a page below 1 and pages that are not strictly ascending."""
        if any(page < 1 for page in self.pages):
            raise ValueError(f"a word job asks for a page below 1: {self.pages}")
        if list(self.pages) != sorted(set(self.pages)):
            raise ValueError(f"a word job's pages are not strictly ascending: {self.pages}")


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


@dataclass(frozen=True, slots=True)
class ParseSnapshot:
    """What `plan_parse` reads: the archive, the word cache's keys and the reader's tool.

    Attributes
    ----------
    cached : frozenset[WordKey]
        The keys the word cache holds, read once by the shell.
    tool : str
        The tool string of the PDF reader, which every word key holds.
    """

    index: ArchiveIndex
    cached: frozenset[WordKey]
    tool: str


@dataclass(frozen=True, slots=True)
class ParsePlan:
    """The words to extract and the tables to parse, in index order.

    Attributes
    ----------
    extract : tuple[WordJob, ...]
        One whole-document text-layer job for each parsed file whose key the cache lacks.
    parse : tuple[ParseJob, ...]
        One job for each current version and each table of its series.
    """

    extract: tuple[WordJob, ...]
    parse: tuple[ParseJob, ...]


def plan_parse(snapshot: ParseSnapshot) -> ParsePlan:
    """Plan the parse of every table of every current version that the index holds.

    A version is current when no other version of its edition supersedes it. Each one is read
    whole, from its text layer, under one word key, and gets a `ParseJob` for each `TABLES`
    entry of its series. A version of a series that no entry names gets no job. The word job
    is planned only when the cache lacks its key, so the executor never reads the cache to
    decide again (design section 4.4).
    """
    current = (snapshot.index.current(version.edition) for version in snapshot.index.versions)
    versions = tuple(dict.fromkeys(version for version in current if version is not None))
    keys = {version.sha256: word_key(version.sha256, (), snapshot.tool) for version in versions}
    jobs = tuple(
        ParseJob(version.sha256, table.name, (keys[version.sha256],))
        for version in versions
        for table in TABLES
        if table.series == version.edition.series
    )
    extract = tuple(
        WordJob(sha, (), SourceKind.TEXT_LAYER, None, keys[sha])
        for sha in dict.fromkeys(job.doc_sha256 for job in jobs)
        if keys[sha] not in snapshot.cached
    )
    return ParsePlan(extract, jobs)


def parse_context(job: ParseJob, repo: RepoSnapshot) -> ParseContext:
    """Give the parser of a job what it reads beside the words of the job's file.

    The context holds the file's index entry, the job's row schema narrowed by `schema_for` to
    the file's edition, when the table has a schema file, and the registry. It holds no reading,
    dash rule, note or `TablePages` record, since the checkout's records hold word sources
    alone, which a parser does not read. Its confidence floor is `CONFIDENCE_FLOOR`, the one
    floor of every series (decision 8). An OCR word under it needs a reviewed reading.

    Raises
    ------
    KeyError
        When the index holds no file of the job's sha, which is a bug of the job's builder.
    """
    version = repo.index.by_sha(job.doc_sha256)
    if version is None:
        raise KeyError(job.doc_sha256)
    schemas = tuple(
        schema_for(source, version, repo.registry)
        for source in repo.rows
        if source.table == job.table
    )
    records = CellRecords((), (), CONFIDENCE_FLOOR)
    return ParseContext(version, schemas, repo.registry, records, (), ())


def run_parse_job(job: ParseJob, doc: Document, ctx: ParseContext) -> ParsedDocument:
    """Run the parser of the job's table on the words of the job's file.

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
    return ParsedDocument(ctx.version, job.table, doc, entry(job.table).parse(doc, ctx))

"""What the checkout holds, what a table parser reads beside the words, and what it gives back.

The shell reads the checkout into a `RepoSnapshot`. `parse_context` builds a `ParseContext` from
it for one file, a table's `parse` returns `Parsed` or `Failed`, and `run_parse_job` keeps the
result with its file as a `ParsedDocument` (design section 2.2).
"""

from dataclasses import dataclass
from typing import assert_never

from checkedtables.pipeline import CutPages
from checkedtables.records import CellRecords
from checkedtables.refs import Sha256
from checkedtables.rows import RowSchema
from checkedtables.table import Finding, Severity, Table
from checkedtables.words import Document
from datadesk.core.catalog import SourceCatalog
from datadesk.core.domain import ArchiveIndex, DocumentVersion, Period
from datadesk.core.ocr import OcrPage
from datadesk.core.periods import fiscal_year_of
from datadesk.core.records import AcksFile, EditionNote, RepoRecords, TablePages
from datadesk.core.registry.model import Registry
from datadesk.core.rowschemas import RowSchemaSource


@dataclass(frozen=True, slots=True)
class RepoSnapshot:
    """What a command reads from the checkout, each file put through its loader.

    `gather_repo` in the shell reads the files once and builds it, so the functions that plan,
    parse and check read the checkout as this value (design section 4).

    Attributes
    ----------
    catalog : SourceCatalog
        The sources of catalog.toml.
    index : ArchiveIndex
        Every archived version of every file.
    registry : Registry
        The entities, aliases and relations of the registry's files.
    rows : tuple[RowSchemaSource, ...]
        The row schema of each table that has a schema file, before `schema_for` narrows it to
        an edition.
    records : RepoRecords
        The records that people wrote about the files, one `RecordsFile` for each file of
        ``data/records``.
    acks : tuple[AcksFile, ...]
        The acknowledgments that `check_all` matches, one `AcksFile` for each file of
        ``data/acks``, in path order.
    """

    catalog: SourceCatalog
    index: ArchiveIndex
    registry: Registry
    rows: tuple[RowSchemaSource, ...]
    records: RepoRecords
    acks: tuple[AcksFile, ...] = ()


@dataclass(frozen=True, slots=True)
class Refused:
    """Checkout text that a loader or `gather_repo` refuses, each problem as a BLOCK finding.

    Raises
    ------
    ValueError
        When there is no finding.
    """

    findings: tuple[Finding, ...]

    def __post_init__(self) -> None:
        """Refuse a refusal with no finding."""
        if not self.findings:
            raise ValueError("a refusal needs a finding")


@dataclass(frozen=True, slots=True)
class ParseContext:
    """Everything a table parser reads about one file but its words.

    Attributes
    ----------
    version : DocumentVersion
        The file's index entry, with its edition and period.
    schemas : tuple[RowSchema, ...]
        The row schemas of the file's closed tables, each narrowed to this edition by
        `schema_for`, one for each table.
    registry : Registry
        The registry, for a table that resolves labels itself.
    cell_records : CellRecords
        The readings of this file and the dash rules of its period.
    notes : tuple[EditionNote, ...]
        The notes on this file.
    table_pages : tuple[TablePages, ...]
        The records of the pages that hold a table in this file.

    Raises
    ------
    ValueError
        When two schemas are of one table, or a note, a `TablePages` record or a reading is
        about another file.
    """

    version: DocumentVersion
    schemas: tuple[RowSchema, ...]
    registry: Registry
    cell_records: CellRecords
    notes: tuple[EditionNote, ...]
    table_pages: tuple[TablePages, ...]

    def __post_init__(self) -> None:
        """Refuse two schemas of one table and a record of another file."""
        tables = [schema.table for schema in self.schemas]
        if repeated := sorted({table for table in tables if tables.count(table) > 1}):
            raise ValueError(f"two row schemas of {', '.join(repeated)}")
        shas = {
            *(note.doc_sha256 for note in self.notes),
            *(pages.doc_sha256 for pages in self.table_pages),
            *(reading.doc_sha256 for reading in self.cell_records.readings),
        }
        if others := sorted(shas - {self.version.sha256}):
            named = ", ".join(sha[:8] for sha in others)
            raise ValueError(f"records of {named} in the context of {self.version.sha256[:8]}")

    @property
    def period(self) -> Period:
        """The period the edition reports, such as 2025-07-01 to 2025-09-30 for FY2026 Q1."""
        return self.version.edition.period

    @property
    def fiscal_year(self) -> int:
        """The City's fiscal year of the period's end, which starts on July 1."""
        return fiscal_year_of(self.period.end)

    def schema(self, table: str) -> RowSchema:
        """Return the row schema of a table.

        Raises
        ------
        KeyError
            When the context holds no schema of the table, which is a bug of its builder.
        """
        for schema in self.schemas:
            if schema.table == table:
                return schema
        raise KeyError(table)


@dataclass(frozen=True, slots=True)
class Parsed:
    """The tables a parser read from one file, with its findings.

    Attributes
    ----------
    tables : tuple[Table, ...]
        The tables, in the order the parser built them.
    cuts : tuple[CutPages, ...]
        The cut that each table was assembled from, in the order of `tables`. Its header and
        furniture lines, and the raw rows that findings name, are the places of the words that
        no row of the table holds (design section 11.2).
    findings : tuple[Finding, ...]
        Every finding, sorted. A BLOCK finding beside a table fails the gate, as an unknown
        row does.
    used : frozenset[str]
        The ids of the records that changed a cell or chose a page, so that a record passed in
        and not used becomes an ``unused_record`` finding.

    Raises
    ------
    ValueError
        When the tables and the cuts differ in number, or a cut holds a word of another file
        than its table's, as the cut of another report does.
    """

    tables: tuple[Table, ...]
    cuts: tuple[CutPages, ...]
    findings: tuple[Finding, ...]
    used: frozenset[str]

    def __post_init__(self) -> None:
        """Refuse a table with no cut, a cut with no table, and a cut of another file."""
        if len(self.cuts) != len(self.tables):
            raise ValueError(f"{len(self.tables)} tables and {len(self.cuts)} cuts")
        for table, cut in zip(self.tables, self.cuts, strict=True):
            if others := sorted(_files_of(cut) - {table.doc_sha256}):
                named = ", ".join(sha[:8] for sha in others)
                raise ValueError(f"the cut of {table.id} holds words of {named}")


@dataclass(frozen=True, slots=True)
class Failed:
    """A file whose table a parser could not build, with the findings that say why.

    Raises
    ------
    ValueError
        When no finding is BLOCK, since a parse that fails has a problem that stops it.
    """

    findings: tuple[Finding, ...]

    def __post_init__(self) -> None:
        """Refuse a failure with no BLOCK finding."""
        if not any(finding.severity is Severity.BLOCK for finding in self.findings):
            raise ValueError("a failed parse needs a BLOCK finding")


ParseResult = Parsed | Failed


@dataclass(frozen=True, slots=True)
class Waiting:
    """A table of a scan that no parser read, since a declared page has no archived envelope.

    The plan gives it in place of a parse, so the edition stops alone with ``ocr_missing``
    while every other edition parses (design section 4.5).

    Attributes
    ----------
    pages : tuple[OcrPage, ...]
        The file's declared pages that lack an envelope, by number.

    Raises
    ------
    ValueError
        When there is no page.
    """

    pages: tuple[OcrPage, ...]

    def __post_init__(self) -> None:
        """Refuse a wait for no page."""
        if not self.pages:
            raise ValueError("a table waits for at least one page")


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    """What one table's parser gave for one file, kept with the file and the words it read.

    Attributes
    ----------
    version : DocumentVersion
        The file's index entry, with its edition.
    table : str
        The name of the `TABLES` entry whose parser ran.
    doc : Document
        The words the parser read, which `verify_cell_provenance` reads again. A table that
        waits holds its file with no page.
    result : ParseResult or Waiting
        What the parser gave, or `Waiting` when the plan ran no parser.

    Raises
    ------
    ValueError
        When the words or a table are of another file than `version`, or a table has another
        name than `table`.
    """

    version: DocumentVersion
    table: str
    doc: Document
    result: ParseResult | Waiting

    def __post_init__(self) -> None:
        """Refuse words or a table of another file, and a table of another name."""
        shas = {self.doc.sha256, *(table.doc_sha256 for table in self.tables)}
        if others := sorted(shas - {self.version.sha256}):
            named = ", ".join(sha[:8] for sha in others)
            raise ValueError(f"the parse of {self.version.sha256[:8]} holds {named}")
        if names := sorted({table.id.name for table in self.tables} - {self.table}):
            raise ValueError(f"the parse of {self.table} holds the table {', '.join(names)}")

    @property
    def tables(self) -> tuple[Table, ...]:
        """The tables of a `Parsed` result, and none of a `Failed` or `Waiting` one."""
        match self.result:
            case Parsed(tables=tables):
                return tables
            case Failed() | Waiting():
                return ()
            case _:
                assert_never(self.result)


def _files_of(cut: CutPages) -> frozenset[Sha256]:
    """Return the file of each word of a cut: its header, its raw rows and its furniture."""
    lines = tuple(line for page in cut.pages for line in (*page.header, *page.furniture))
    raws = tuple(raw for page in cut.pages for raw in page.raws)
    cells = (word for raw in raws for _, words in raw.cells for word in words)
    words = (
        *(word for line in lines for word in line.words),
        *(word for raw in raws for word in (*raw.prefix, *raw.label_words, *raw.stray)),
        *cells,
    )
    return frozenset(word.ref.doc_sha256 for word in words)

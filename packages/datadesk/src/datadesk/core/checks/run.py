"""The checks of each edition: its tables' declared checks, coverage, provenance and one gate.

`check_all` checks each edition of each dataset on its own, so no edition's report holds another
edition's results, and a finding blocks the gate of its own edition alone (design section 3.2,
change 17). It also holds the dataset's withheld records to the cells each edition prints
(decision 23), and each record of the edition's file to a parse that used it.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import assert_never

from checkedtables.checks.acks import Gate, match_acknowledgments
from checkedtables.checks.dsl import CheckSet
from checkedtables.checks.engine import CheckReport, run_checks
from checkedtables.columns import ColumnSpec
from checkedtables.table import Finding, Severity, Table
from datadesk.core.catalog import DatasetSpec
from datadesk.core.context import Failed, Parsed, ParsedDocument, RepoSnapshot
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period
from datadesk.core.records import records_for, unused_records
from datadesk.core.release.provenance import verify_cell_provenance
from datadesk.core.tables.catalog import TableEntry, entry


@dataclass(frozen=True, slots=True)
class CheckedEdition:
    """One edition of one dataset, checked, with the gate that decides whether it releases.

    Attributes
    ----------
    dataset : str
        The release dataset that the edition's tables feed.
    version : DocumentVersion
        The edition's file.
    parsed : tuple[ParsedDocument, ...]
        The parse of each of the dataset's tables in the file, by table name.
    report : CheckReport
        The results of the declared checks on the edition's tables alone, and every BLOCK
        finding of coverage, of the parse, of `verify_cell_provenance` and of the dataset's
        withheld records, sorted.
    gate : Gate
        The gate of the edition's file.

    Raises
    ------
    ValueError
        When a member of `parsed` is a parse of another version than `version`.
    """

    dataset: str
    version: DocumentVersion
    parsed: tuple[ParsedDocument, ...]
    report: CheckReport
    gate: Gate

    def __post_init__(self) -> None:
        """Refuse a parse of another version."""
        if others := sorted({d.version.sha256 for d in self.parsed if d.version != self.version}):
            named = ", ".join(sha[:8] for sha in others)
            raise ValueError(f"the edition of {self.version.sha256[:8]} holds the parse of {named}")


def checks_for_document(
    entry: TableEntry, tables: Sequence[Table], period: Period
) -> tuple[CheckSet, ...]:
    """Declare the checks of each table of one file, from the table's era and the edition's period.

    No family declares cross-table checks yet, so the sets are those of `entry.checks_for`, one
    for each table.
    """
    return tuple(entry.checks_for(table.era, period) for table in tables)


def check_all(parsed: Sequence[ParsedDocument], repo: RepoSnapshot) -> tuple[CheckedEdition, ...]:
    """Check each edition of each dataset on its own, and decide its gate.

    The documents of one edition are its file's parses of the dataset's tables. Their declared
    checks run on their tables alone. The gate holds every BLOCK finding of the parses, of
    coverage and of `verify_cell_provenance`, a BLOCK ``parse_failed`` finding for a parse that
    `Failed` and a BLOCK ``no_table`` finding for a parse that gave no table. Each of the last
    two names the document's own file, so an edition whose parse `Failed` or gave no table
    never passes, whatever file the parse's own findings name. `repo` holds no acknowledgment
    and no reviewed reading yet, so the gate matches none and each cell is read again with no
    reading. Each record of the edition's file whose id no `Parsed` result of the file used is
    a BLOCK ``unused_record`` finding on that edition's gate alone.

    Each cell that a withheld record of the dataset names in an edition must be on a row of
    one of the edition's tables, in a column that the table prints. Each cell that is not is a
    BLOCK ``unused_record`` finding on that edition's gate. A record that names an edition the
    index lacks matches no cell anywhere, so it is an ``unused_record`` finding on the gate of
    every edition of the dataset.

    Returns
    -------
    tuple[CheckedEdition, ...]
        One for each dataset and edition, sorted by dataset and then by edition.

    Raises
    ------
    ValueError
        When two files are parsed for one edition of a dataset.
    KeyError
        When the catalog has no dataset of a parsed table.
    """
    editions: dict[tuple[str, EditionKey], list[ParsedDocument]] = {}
    for document in parsed:
        key = (entry(document.table).dataset, document.version.edition)
        editions.setdefault(key, []).append(document)
    return tuple(_checked(key[0], editions[key], repo) for key in sorted(editions))


def _checked(
    dataset: str, documents: Sequence[ParsedDocument], repo: RepoSnapshot
) -> CheckedEdition:
    """Check one edition of one dataset from the parses of its file."""
    if len(files := sorted({document.version.sha256 for document in documents})) > 1:
        named = ", ".join(sha[:8] for sha in files)
        raise ValueError(f"one edition of {dataset} is parsed from the files {named}")
    version = documents[0].version
    checks = tuple(
        check_set
        for document in documents
        for check_set in checks_for_document(
            entry(document.table), document.tables, version.edition.period
        )
    )
    tables = tuple(table for document in documents for table in document.tables)
    checked = run_checks(tables, checks)
    used = frozenset(record for document in documents for record in _used(document.result))
    findings = (
        *checked.findings,
        *(f for document in documents for f in _blocks(document)),
        *_unused(repo.catalog.dataset(dataset), version, tables, repo.index),
        *unused_records(records_for(repo.records, version.sha256, version.edition.period), used),
    )
    report = CheckReport(checked.results, tuple(sorted(findings)))
    gate = match_acknowledgments(report, (), frozenset({version.sha256}))
    ordered = tuple(sorted(documents, key=lambda document: document.table))
    return CheckedEdition(dataset, version, ordered, report, gate)


def _used(result: Parsed | Failed) -> frozenset[str]:
    """Return the ids of the records a parse used, and none for a parse that failed."""
    match result:
        case Parsed(used=used):
            return used
        case Failed():
            return frozenset()
        case _:
            assert_never(result)


def _blocks(document: ParsedDocument) -> tuple[Finding, ...]:
    """Return the BLOCK findings of a parse, of provenance, of a failed parse and of no table.

    The ``parse_failed`` and ``no_table`` findings name the document's own file, so they block
    its gate whatever file the parse's own findings name.
    """
    parse = tuple(f for f in document.result.findings if f.severity is Severity.BLOCK)
    table_entry = entry(document.table)
    provenance = tuple(
        finding
        for table in document.tables
        for finding in verify_cell_provenance(
            table, document.doc, _columns(table_entry, table.era), ()
        )
    )
    subject = f"{document.version.sha256[:8]}:{document.table}"
    match document.result:
        case Parsed(tables=()):
            message = f"the parse gave no table of {document.table}"
            own = (Finding(Severity.BLOCK, "no_table", subject, message),)
        case Parsed():
            own = ()
        case Failed():
            message = f"the parse of {document.table} failed"
            own = (Finding(Severity.BLOCK, "parse_failed", subject, message),)
        case _:
            assert_never(document.result)
    return (*parse, *provenance, *own)


def _unused(
    spec: DatasetSpec, version: DocumentVersion, tables: Sequence[Table], index: ArchiveIndex
) -> tuple[Finding, ...]:
    """Return an ``unused_record`` finding for each withheld cell that the edition lacks.

    A cell the edition lacks is one that a record names in this edition and that no printed
    column of a row of the tables holds. A record that names an edition the index lacks gives
    a finding whose subject names no file, so it is on every edition's gate.
    """
    edition = version.edition.id()
    printed = {
        (row.key, column.name)
        for table in tables
        for row in table.rows
        for column in table.columns
        if column.printed
    }
    lacked = (
        Finding(
            Severity.BLOCK,
            "unused_record",
            f"{version.sha256[:8]}:{spec.id}:{row}",
            f"{column}: a withheld record names the cell, which the edition does not print",
        )
        for record in spec.withheld
        if edition in record.editions
        for row in record.rows
        for column in record.columns
        if (row, column) not in printed
    )
    indexed = {each.edition.id() for each in index.versions}
    unindexed = (
        Finding(
            Severity.BLOCK,
            "unused_record",
            f"{spec.id}:{named}",
            f"a withheld record names the edition {named}, which the index lacks",
        )
        for record in spec.withheld
        for named in record.editions
        if named not in indexed
    )
    return (*lacked, *unindexed)


def _columns(table_entry: TableEntry, era: str) -> tuple[ColumnSpec, ...]:
    """Return the columns of the entry's era called `era`, the era a table names.

    Raises
    ------
    KeyError
        When the entry has no era of the name, which is a bug of its parser.
    """
    for each in table_entry.eras:
        if each.name == era:
            return each.columns
    raise KeyError(era)

"""The checks of each edition: its tables' declared checks, coverage, provenance and one gate.

`check_all` checks each edition of each dataset on its own, so no edition's report holds another
edition's results, and a finding blocks the gate of its own edition alone (design section 3.2,
change 17). It also holds the dataset's withheld records to the cells each edition prints (decision
23), each record of the edition's file to a parse that used it, each corrected cell that changes a
digit to a passing sum, each untested cell to sums that pass with either value, each number kept
under the floor to a check that pins it, each proven cell of the panel to one sum that proves it,
and the kind of each acknowledgment to what its failure reads (decisions 36, 46, 49, 51, 52 and 57).
An edition whose scan waits for OCR stops alone, with ``ocr_missing``, and an edition the index
holds that no parse gave stops alone, with ``not_parsed``. Its gate matches the acknowledgments of
its own dataset and edition (design section 8.4).
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import assert_never

from checkedtables.cells import Amount, Cell, Dash, Reading
from checkedtables.checks.acks import (
    AckKind,
    Acknowledgment,
    ExpectedFailure,
    Gate,
    match_acknowledgments,
)
from checkedtables.checks.dsl import CellsEqual, CheckSet
from checkedtables.checks.engine import CheckReport, FailureKey, Outcome, Result, run_checks
from checkedtables.columns import ColumnSpec
from checkedtables.pipeline import CutPages
from checkedtables.records import (
    CellReading,
    PanelReading,
    correction_keeps_digits,
    faint_dash,
    pinnable,
    seen_value,
)
from checkedtables.refs import Sha256
from checkedtables.table import Finding, Row, Severity, Table, TableId
from checkedtables.words import Document
from datadesk.core.catalog import DatasetSpec
from datadesk.core.context import Failed, Parsed, ParsedDocument, RepoSnapshot, Waiting
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period
from datadesk.core.glyphs import named_tool
from datadesk.core.parse_plan import CONFIDENCE_FLOOR
from datadesk.core.records import (
    EditionRecords,
    ExpectedTables,
    GlyphNames,
    ocr_source,
    records_for,
    unused_records,
    words_of,
)
from datadesk.core.release.proof import CellAt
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

    The sets are those of `entry.checks_for`, one for each era that the tables print. A set that
    names no era runs on every instance of its table, so two instances of one era take one set, and
    so do two eras that declare the same checks, as the FY2015 book's two eras of a summary do.
    `run_checks` refuses two sets of one layout of a table (65-3). The checks between the tables of
    a family come from `cross_checks_for`, once for each edition.
    """
    eras = dict.fromkeys(table.era for table in tables)
    return tuple(dict.fromkeys(entry.checks_for(era, period) for era in eras))


def cross_checks_for(documents: Sequence[ParsedDocument]) -> tuple[CheckSet, ...]:
    """Declare the checks between the tables of each family that an edition's parses give.

    Each distinct `TableEntry.cross_checks` of the parses' tables runs once, on every table of
    the parses, as `qcmr_cash.cross_checks` compares page 1's closing with page 2's General.
    """
    families = dict.fromkeys(entry(document.table).cross_checks for document in documents)
    tables = tuple(table for document in documents for table in document.tables)
    return tuple(family(tables) for family in families if family is not None)


def declared_checks(documents: Sequence[ParsedDocument], period: Period) -> tuple[CheckSet, ...]:
    """Declare every check of one edition, of each table and between the tables of a family.

    `period` is the edition's. The sets are those that `check_all` runs.
    """
    own = (
        check_set
        for document in documents
        for check_set in checks_for_document(entry(document.table), document.tables, period)
    )
    return (*own, *cross_checks_for(documents))


def unsure_cells(edition: CheckedEdition) -> frozenset[CellAt]:
    """Return each cell of an edition that no sum beside it may lean on.

    Such a cell is untested, or its own proof is a sum: a corrected cell that changes a digit, as
    `unproven_corrections` tells one, a number that `unpinned_cells` finds unpinned, or a cell that
    the panel rule graded proven. A cell that it graded uncertain has no proof at all, nor has a
    dash that only its column's list makes one (`_faint_dashes`). A sum that reads two of them can
    pass with both wrong.
    """
    return _unsure(edition.parsed, edition.report)


def uncertain_cells(edition: CheckedEdition) -> frozenset[CellAt]:
    """Return each number of an edition that the panel rule graded uncertain."""
    tables = tuple(table for document in edition.parsed for table in document.tables)
    return frozenset(_amounts(tables, Reading.PANEL_UNCERTAIN))


def _unsure(documents: Sequence[ParsedDocument], report: CheckReport) -> frozenset[CellAt]:
    tables = tuple(table for document in documents for table in document.tables)
    return (
        frozenset(_untested(tables))
        | _unsettled(tables)
        | _faint_dashes(documents)
        | _needs_a_sum(tables, _declared_decimals(documents))
        | frozenset(unpinned_cells(documents, report))
    )


def check_all(parsed: Sequence[ParsedDocument], repo: RepoSnapshot) -> tuple[CheckedEdition, ...]:
    """Check each edition of each dataset on its own, and decide its gate.

    The documents of one edition are its file's parses of the dataset's tables. Their declared
    checks, and the checks between the tables of each family (`cross_checks_for`), run on their
    tables alone. The gate holds every BLOCK finding of the parses, of coverage and of
    `verify_cell_provenance`, a BLOCK ``parse_failed`` finding for a parse that `Failed` and a
    BLOCK ``no_table`` finding for a parse that gave no table. Where the table's entry gives
    `printed_on`, that finding is instead one for each page whose title names the table and that
    no parsed table holds, so a file with no such page passes without it. Each of the last
    two names the document's own file, so an edition whose parse `Failed` or gave no table
    never passes, whatever file the parse's own findings name. Where the table's entry gives
    `listed_as`, the tables of a `Parsed` result are held to the statements that the
    `ExpectedTables` of the file list, as `_not_as_listed` tells it. A check set that names no table
    of the edition, and holds a check that runs on its own table, is a BLOCK
    ``check_set_unmatched`` finding, since none of its checks ran (finding 2 of
    ``docs/reviews/codex-2026-12-03.md``). Each record of the edition's file and of a table of
    the dataset whose id no `Parsed` result of the dataset used is a BLOCK ``unused_record``
    finding on that edition's gate alone, so a record of another table of the file never stops
    this dataset. A word source holds for the whole file, so each dataset's gate counts it, and
    it is used when a parse of any table of the file used it. The `ocr_source` of a scan counts
    as used, since the plan read the scan's words through it. The `[[glyph_names]]` of a file count
    as used when every page of the edition's parses has the tool string that `named_tool` gives for
    all of them, and otherwise each is an ``unused_record``. An `ExpectedTables` counts as used
    when the entry of its table gives `listed_as`.

    Each corrected `Amount` of the edition's tables that `unproven_corrections` finds unproven is a
    BLOCK ``unproven_correction`` finding on its row's page (decisions 36, 42 and 49, design section
    16.4): the total of a FAIL result, a cell that a MISSING_TOTAL result reads, a part of a FAIL
    result of severity WARN with no exact proof, and a cell with no proof, unless it keeps every
    digit OCR saw in a column whose `ColumnSpec`, of its table's era, declares its decimals. A proof
    is one PASS result that refutes the value OCR read and reads no untested cell, no panel cell
    graded proven or uncertain, no faint dash, and no other corrected cell that needs one. A
    corrected part of a BLOCK FAIL is no finding of its own: that failure stops the gate unless an
    acknowledgment covers it, and the acknowledgment pins the corrected value among its operands.
    The report alone cannot find such a cell, since an `Operand` holds no reading kind, so the
    tables are read for it. It joins the report before any acknowledgment is matched, so no
    acknowledgment can cover an ``unproven_correction``.

    Each untested `Amount` that `refused_untested_readings` refuses is a BLOCK
    ``refused_untested_reading`` finding on its row's page (decision 51, design section 16.5). It
    joins the report in the same way, so no acknowledgment can cover one.

    Each number that the pinned rule keeps under the floor and that no exact check pins, as
    `unpinned_values` tells it, is a BLOCK ``unpinned_value`` finding on its row's page, so it
    needs a reading (decision 46). It joins the report in the same way.

    Each `Amount` that the panel rule graded proven and that `refused_panel_readings` refuses is a
    BLOCK ``refused_panel_reading`` finding on its row's page (decision 52, design section 16.6). It
    joins the report in the same way, so no acknowledgment can cover one.

    The gate matches the acknowledgments of each `AcksFile` of `repo` whose dataset is the
    edition's dataset and whose stem is the edition's, and none other. An acknowledgment of a
    failed parse expects a failure that no report holds, so it is unused and stops the gate.

    Each cell that a withheld record of the dataset names in an edition must be on a row of
    one of the edition's tables, in a column that the table prints. Each cell that is not is a
    BLOCK ``unused_record`` finding on that edition's gate. A record that names an edition the
    index lacks matches no cell anywhere, so it is an ``unused_record`` finding on the gate of
    every edition of the dataset.

    A document whose result is `Waiting` gives a BLOCK ``ocr_missing`` finding for each page
    with no envelope. Its edition's records and withheld cells are not held to it, since no
    parser ran that could use them, so ``ocr_missing`` is the only finding of its own.

    Each current version that `repo`'s index holds of a dataset's series is an edition of the
    dataset, whether or not a parse of it is given. Each table of the dataset in the edition's
    series that its file has no parse of is a BLOCK ``not_parsed`` finding, so an edition with
    none is checked as its current version, with no table, and `plan_release` names it as left
    out (finding 3 of ``docs/reviews/codex-2026-12-03.md``). Its records and withheld cells are
    not held to it, as for one that waits.

    Returns
    -------
    tuple[CheckedEdition, ...]
        One for each dataset and edition that a parse or the index gives, sorted by dataset and
        then by edition.

    Raises
    ------
    ValueError
        When two files are parsed for one edition of a dataset.
    KeyError
        When the catalog has no dataset of a parsed table.
    """
    indexed = _indexed(repo)
    editions: dict[tuple[str, EditionKey], list[ParsedDocument]] = {key: [] for key in indexed}
    read: dict[Sha256, frozenset[str]] = {}
    for document in parsed:
        key = (entry(document.table).dataset, document.version.edition)
        editions.setdefault(key, []).append(document)
        sha = document.version.sha256
        read[sha] = read.get(sha, frozenset()) | _used(document.result)
    checked: list[CheckedEdition] = []
    for key, documents in sorted(editions.items()):
        version = documents[0].version if documents else indexed[key]
        checked.append(
            _checked(key[0], version, documents, repo, read.get(version.sha256, frozenset()))
        )
    return tuple(checked)


def _indexed(repo: RepoSnapshot) -> dict[tuple[str, EditionKey], DocumentVersion]:
    """Return the current version of each edition of each dataset's series that the index holds.

    A dataset's series are those of its tables, so an edition of another series is none of its.
    """
    indexed: dict[tuple[str, EditionKey], DocumentVersion] = {}
    for spec in repo.catalog.datasets:
        series = {entry(table).series for table in spec.tables}
        for each in repo.index.versions:
            if each.edition.series in series and repo.index.current(each.edition) == each:
                indexed[(spec.id, each.edition)] = each
    return indexed


def _checked(
    dataset: str,
    version: DocumentVersion,
    documents: Sequence[ParsedDocument],
    repo: RepoSnapshot,
    read: frozenset[str],
) -> CheckedEdition:
    """Check one edition of one dataset from the parses of its file, of which there may be none.

    `version` is the file of the parses, or the edition's current version when none is given.
    `read` holds the ids of the records that any parse of the file used, of every dataset, so
    a word source that another dataset's table read counts as used here.
    """
    if len(files := sorted({document.version.sha256 for document in documents})) > 1:
        named = ", ".join(sha[:8] for sha in files)
        raise ValueError(f"one edition of {dataset} is parsed from the files {named}")
    checks = declared_checks(documents, version.edition.period)
    tables = tuple(table for document in documents for table in document.tables)
    checked = run_checks(tables, checks)
    declared = _declared_decimals(documents)
    records = records_for(repo.records, version.sha256, version.edition.period)
    used = frozenset(record for document in documents for record in _used(document.result))
    used |= {source.id for source in records.word_sources if source.id in read}
    if (source := ocr_source(records)) is not None:
        used |= {source.id}
    if _read_through(documents, records.glyph_names):
        used |= {names.id for names in records.glyph_names}
    listed = {each.table for each in documents if entry(each.table).listed_as is not None}
    used |= {record.id for record in records.expected_tables if record.table in listed}
    ran = bool(documents) and not any(isinstance(d.result, Waiting) for d in documents)
    spec = repo.catalog.dataset(dataset)
    lacked, unindexed = _unused(spec, version, tables, repo.index)
    own = records.of_tables(frozenset(spec.tables))
    unsure = _unsure(documents, checked)
    stem = version.edition.stem()
    acks = [
        a for f in repo.acks if (f.dataset, f.stem) == (dataset, stem) for a in f.acknowledgments
    ]
    findings = (
        *checked.findings,
        *_unmatched(checks, tables, version.sha256),
        *(f for document in documents for f in _blocks(document, records)),
        *unproven_corrections(tables, checks, checked, declared, _faint_dashes(documents)),
        *refused_untested_readings(tables, checks, checked),
        *unpinned_values(documents, checked),
        *refused_panel_readings(tables, checks, checked, records.readings, unsure),
        *refused_acknowledgments(tables, checked, acks),
        *_not_parsed(spec, version, documents),
        *unindexed,
        *((*lacked, *unused_records(own, used)) if ran else ()),
    )
    report = CheckReport(checked.results, tuple(sorted(findings)))
    gate = match_acknowledgments(report, acks, frozenset({version.sha256}))
    ordered = tuple(sorted(documents, key=lambda document: document.table))
    return CheckedEdition(dataset, version, ordered, report, gate)


def _read_through(documents: Sequence[ParsedDocument], names: Sequence[GlyphNames]) -> bool:
    """Return whether every page of the parses was read through all of a file's glyph names.

    A page's tool string holds one sha256 of all the names, so they are used together or not at
    all. A word names no font, and a font may print on no page of a table, so no parse can tell
    the use of one record from another's.
    """
    pages = [page for document in documents for page in document.doc.pages]
    return bool(pages) and all(page.source.tool.endswith(named_tool("", names)) for page in pages)


def _unmatched(
    checks: Sequence[CheckSet], tables: Sequence[Table], sha: Sha256
) -> tuple[Finding, ...]:
    """Return a ``check_set_unmatched`` finding for each set that names no table of the edition.

    A set whose checks are all `CellsEqual` names a cross-table relation, whose checks name
    their tables, so it is not held to a table of its name.
    """
    names = {table.id.name for table in tables}
    return tuple(
        Finding(
            Severity.BLOCK,
            "check_set_unmatched",
            f"{sha[:8]}:{check_set.table}",
            f"no table of the edition is called {check_set.table}, so none of its checks ran",
            None,
            sha,
        )
        for check_set in checks
        if check_set.table not in names
        and not all(isinstance(check, CellsEqual) for check in check_set.checks)
    )


def _not_parsed(
    spec: DatasetSpec, version: DocumentVersion, documents: Sequence[ParsedDocument]
) -> tuple[Finding, ...]:
    """Return a ``not_parsed`` finding for each table of the dataset that the file has no parse of.

    Only a table of the edition's series is held to a parse, and the finding names the file, so
    an edition the index holds and no parse gave is left out of the release by name (finding 3
    of ``docs/reviews/codex-2026-12-03.md``).
    """
    given = {document.table for document in documents}
    return tuple(
        Finding(
            Severity.BLOCK,
            "not_parsed",
            f"{version.sha256[:8]}:{table}",
            f"no parse of {table} was given for {version.edition.id()}",
            None,
            version.sha256,
        )
        for table in spec.tables
        if entry(table).series == version.edition.series and table not in given
    )


def _used(result: Parsed | Failed | Waiting) -> frozenset[str]:
    """Return the ids of the records a parse used, and none for a parse that failed or waits."""
    match result:
        case Parsed(used=used):
            return used
        case Failed() | Waiting():
            return frozenset()
        case _:
            assert_never(result)


def unproven_corrections(
    tables: Sequence[Table],
    checks: Sequence[CheckSet],
    report: CheckReport,
    declared: frozenset[tuple[TableId, str]],
    dashes: frozenset[CellAt] = frozenset(),
) -> tuple[Finding, ...]:
    """Return an ``unproven_correction`` finding for each corrected cell that lacks its proof.

    `declared` holds the table and the name of each column whose `ColumnSpec` declares its decimals.
    A corrected cell needs no sum when it keeps every digit OCR saw, as `correction_keeps_digits`
    tells it, in a column of `declared`, since its digits and its column's decimals leave one value
    (decision 49). Any other needs a proof: one PASS result that refutes the value OCR read, as
    `_refuting` tells it, and that reads no untested cell and no other corrected cell that needs a
    sum. Two corrections that one sum reads could both be wrong and still add, as 53 and 20 do under
    a total of 73 whose lines are 63 and 10, so each needs a proof of its own. An untested cell
    could hold the scan's value, and the sum could then pass with the value OCR read for both cells,
    so it proves nothing either (decision 51). Nor does a sum that reads a panel cell graded proven,
    whose own proof is another sum, or uncertain, which has none (decision 52), nor one that reads
    one of `dashes`, the edition's faint dashes (decision 71). Under a tolerance a proof shows that
    the value OCR read cannot stand while the sum's other cells are right, and it picks no value:
    the value is the reader's (fact 2 of ``docs/plans/fy2008-cash.md``).

    A corrected cell stops when it is the total of a FAIL result or a MISSING_TOTAL result reads
    it. A cell that a FAIL result of severity WARN reads as a part also stops, whether or not it
    needs a sum, unless a proof of it has severity BLOCK and bound zero, the pass that pins a
    cell under decision 46. A cell may be a part of a BLOCK FAIL: that failure stops the gate
    unless an acknowledgment covers it, and the acknowledgment pins every operand, the corrected
    value among them. A finding's subject is ``"<sha8>:correction:<id>"``.
    """
    passed: dict[CellAt, list[Result]] = {}
    stopped: set[CellAt] = set()
    warned: set[CellAt] = set()
    for result in report.results:
        cells = cells_read(result)
        if result.outcome is Outcome.PASS:
            for at in cells:
                passed.setdefault(at, []).append(result)
        elif result.outcome is Outcome.MISSING_TOTAL:
            stopped |= cells
        elif result.outcome is Outcome.FAIL:
            stopped.add((result.total.table, result.total.row, result.total.column))
            if result.severity is Severity.WARN:
                warned |= cells
    needs = _needs_a_sum(tables, declared)
    untested = frozenset(_untested(tables))
    unsettled = _unsettled(tables)
    held = needs | warned | stopped
    found: list[Finding] = []
    for table, at, row, cell in _corrected(tables):
        if at not in held:
            continue
        passing = passed.get(at, [])
        refuting = _refuting(tables, checks, at, cell, passing) if passing else ()
        proofs = [
            result
            for result in refuting
            if (cells_read(result) & (needs | untested | unsettled | dashes)) <= {at}
        ]
        exact = any(proof.severity is Severity.BLOCK and proof.bound == 0 for proof in proofs)
        if at in stopped or (at in warned and not exact):
            why = "a failing check reads"
        elif proofs:
            continue
        elif not passing:
            why = "no passing check reads"
        elif any(cells_read(result) & dashes for result in refuting):
            why = "each check that proves it reads a faint dash or another unsure cell beside"
        elif any(cells_read(result) & unsettled for result in refuting):
            why = (
                "each check that proves it reads a panel cell, an untested cell or another"
                " corrected cell beside"
            )
        elif any(cells_read(result) & untested for result in refuting):
            why = (
                "each check that proves it reads an untested cell or another corrected cell beside"
            )
        elif refuting:
            why = "each check that proves it reads another corrected cell beside"
        elif seen_value(cell) is None:
            why = "no exact passing check reads"
        else:
            why = "every passing check passes with the value OCR read for"
        subject = f"{table.doc_sha256[:8]}:correction:{cell.review_id}"
        message = f"{why} the corrected cell {at[2]} of {row.key}"
        found.append(
            Finding(
                Severity.BLOCK, "unproven_correction", subject, message, row.page, table.doc_sha256
            )
        )
    return tuple(found)


def _corrected(tables: Sequence[Table]) -> list[tuple[Table, CellAt, Row, Amount]]:
    """Return each corrected cell of the tables with its table and its row, in print order."""
    return [
        (table, (table.id, row.key, column.name), row, cell)
        for table in tables
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if isinstance(cell, Amount) and cell.reading is Reading.CORRECTED
    ]


def _needs_a_sum(
    tables: Sequence[Table], declared: frozenset[tuple[TableId, str]]
) -> frozenset[CellAt]:
    """Return each corrected cell whose proof is a sum: it changes a digit, or a point may move."""
    return frozenset(
        at
        for _, at, _, cell in _corrected(tables)
        if (at[0], at[2]) not in declared or not correction_keeps_digits(cell)
    )


def _declared_decimals(documents: Sequence[ParsedDocument]) -> frozenset[tuple[TableId, str]]:
    """Return the table and the name of each column whose `ColumnSpec` declares its decimals."""
    return frozenset(
        (table.id, spec.name)
        for document in documents
        for table in document.tables
        for spec in _columns(entry(document.table), table.era)
        if spec.fmt.decimals is not None
    )


def refused_untested_readings(
    tables: Sequence[Table], checks: Sequence[CheckSet], report: CheckReport
) -> tuple[Finding, ...]:
    """Return a ``refused_untested_reading`` finding for each untested cell the sums do not allow.

    An untested cell holds a reader's number that no sum can tell from the one OCR read, so it
    stands only while that claim is true and every sum around it holds (decision 51). All of
    these must be so. A result reads a cell as its total or as a part, at any severity.

    - At least one result reads the cell.
    - Each result that reads it is a PASS. A FAIL, a MISSING_TOTAL and a MISSING_OPERAND each stop
      it, and an acknowledgment of the failure lifts nothing.
    - None of them has a bound of zero. An exact sum tells the two values apart, and then the cell
      takes a correction, or it does not turn on the cell at all.
    - Each is a PASS again with the value OCR read in the cell's place. One that no longer has a
      value to compare, as a `Ratio` over a denominator of zero, stops the cell as a FAIL does.
    - Each reads two untested cells at most, and is a PASS with the value OCR read in both.

    Returns
    -------
    tuple[Finding, ...]
        One BLOCK finding for each cell refused, in the order the tables print them, on its row's
        page, with the subject ``"<sha8>:untested:<record id>"``.

    Raises
    ------
    ValueError
        When the text of an untested cell reads as no number, which `apply_reading` never gives.
    """
    untested = _untested(tables)
    shared = [frozenset(cells_read(result) & untested.keys()) for result in report.results]
    mixes = {frozenset({at}) for at in untested} | {cells for cells in shared if len(cells) == 2}
    passing = {
        mix: _passing_as_seen(tables, checks, {at: untested[at][2] for at in mix}) for mix in mixes
    }
    found: list[Finding] = []
    for at, (table, row, cell) in untested.items():
        reading = [
            (result, cells)
            for result, cells in zip(report.results, shared, strict=True)
            if at in cells
        ]
        if not reading:
            why = "no check reads"
        elif any(result.outcome is not Outcome.PASS for result, _ in reading):
            why = "a check that fails or lacks a value reads"
        elif any(result.bound == 0 for result, _ in reading):
            why = "an exact check reads"
        elif any(len(cells) > 2 for _, cells in reading):
            why = "a check reads two or more other untested cells beside"
        elif any(result.key not in passing[frozenset({at})] for result, _ in reading):
            why = "a check does not pass with the value OCR read for"
        elif any(result.key not in passing[cells] for result, cells in reading):
            why = "a check does not pass with the values OCR read for two cells, one of them"
        else:
            continue
        subject = f"{table.doc_sha256[:8]}:untested:{cell.review_id}"
        message = f"{why} the untested cell {at[2]} of {row.key}"
        found.append(
            Finding(
                Severity.BLOCK,
                "refused_untested_reading",
                subject,
                message,
                row.page,
                table.doc_sha256,
            )
        )
    return tuple(found)


def _untested(tables: Sequence[Table]) -> dict[CellAt, tuple[Table, Row, Amount]]:
    """Return each untested cell of the tables with its table and its row, in print order."""
    return _amounts(tables, Reading.UNTESTED)


def _amounts(tables: Sequence[Table], reading: Reading) -> dict[CellAt, tuple[Table, Row, Amount]]:
    """Return each number of one reading with its table and its row, in print order."""
    return {
        (table.id, row.key, column.name): (table, row, cell)
        for table in tables
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if isinstance(cell, Amount) and cell.reading is reading
    }


def _passing_as_seen(
    tables: Sequence[Table], checks: Sequence[CheckSet], cells: Mapping[CellAt, Amount]
) -> frozenset[FailureKey]:
    """Return the keys of the results that pass with the value OCR read in each of `cells`."""
    swapped = tuple(tables)
    for at, cell in cells.items():
        seen = seen_value(cell)
        if seen is None:
            raise ValueError(
                f"the untested cell of {cell.review_id} reads {cell.text!r}, no number"
            )
        swapped = tuple(with_cell(table, at, replace(cell, printed=seen)) for table in swapped)
    results = run_checks(swapped, checks).results
    return frozenset(result.key for result in results if result.outcome is Outcome.PASS)


@dataclass(frozen=True, slots=True)
class Tried:
    """One result that reads a cell, evaluated with a candidate in the cell's place.

    Attributes
    ----------
    result : Result
        What the check found.
    beside : frozenset[CellAt]
        The other cells it reads that are unsure. A pass beside one proves nothing.
    """

    result: Result
    beside: frozenset[CellAt]

    @property
    def fails(self) -> bool:
        """Whether the result fails or has no printed total to compare."""
        return self.result.outcome in {Outcome.FAIL, Outcome.MISSING_TOTAL}


def tried_at(results: Iterable[Result], at: CellAt, unsure: frozenset[CellAt]) -> tuple[Tried, ...]:
    """Return each result that reads a cell, with the unsure cells that it reads beside."""
    return tuple(
        Tried(result, (read & unsure) - {at})
        for result in results
        if at in (read := cells_read(result))
    )


def proven_alone(candidates: Sequence[Sequence[Tried]]) -> tuple[int, ...]:
    """Return the place of each candidate of a cell that one passing sum proves.

    Clause 6 of design section 16.6 asks for exactly one such candidate. No result that reads the
    cell fails with it, and one PASS that reads no unsure cell beside has a bound of zero, or is
    under a tolerance and fails with each other candidate, of which there is at least one. Both sums
    of A013 pass with 23.6 and with 23.8 (decision 50), so they prove neither when both are
    candidates.

    Parameters
    ----------
    candidates : Sequence[Sequence[Tried]]
        For each candidate, every result that reads the cell with that candidate in its place.
    """
    failed = [{each.result.key for each in tried if each.fails} for tried in candidates]
    return tuple(
        place
        for place, tried in enumerate(candidates)
        if not failed[place]
        and any(
            each.result.outcome is Outcome.PASS
            and not each.beside
            and (
                each.result.bound == 0
                or (
                    len(candidates) > 1
                    and all(
                        each.result.key in keys for at, keys in enumerate(failed) if at != place
                    )
                )
            )
            for each in tried
        )
    )


def refused_panel_readings(
    tables: Sequence[Table],
    checks: Sequence[CheckSet],
    report: CheckReport,
    readings: Sequence[CellReading],
    unsure: frozenset[CellAt],
) -> tuple[Finding, ...]:
    """Return a ``refused_panel_reading`` finding for each proven panel cell that no sum proves.

    The rule graded the cell from the edition as it stood before the panel's records. The cell must
    still be proven, by the same `proven_alone`, among the edition's cells as they are now. The gate
    does not hold an agreed or an uncertain cell, since its grade rests on reads and reports that no
    result shows.

    Parameters
    ----------
    readings : Sequence[CellReading]
        The records of the edition's file, among them the `PanelReading` that names each cell's
        other candidates.
    unsure : frozenset[CellAt]
        The cells that no proof may lean on, as `unsure_cells` tells them.

    Returns
    -------
    tuple[Finding, ...]
        One BLOCK finding for each cell refused, in the order the tables print them, on its row's
        page, with the subject ``"<sha8>:panel:<record id>"``.

    Raises
    ------
    KeyError
        When `readings` lacks the record of a proven cell, which no parse gives.
    """
    records = {each.id: each for each in readings if isinstance(each, PanelReading)}
    found: list[Finding] = []
    for at, (table, row, cell) in _amounts(tables, Reading.PANEL_PROVEN).items():
        tried = [tried_at(report.results, at, unsure)]
        for value in records[str(cell.review_id)].values[1:]:
            swapped = tuple(with_cell(each, at, replace(cell, printed=value)) for each in tables)
            tried.append(tried_at(run_checks(swapped, checks).results, at, unsure))
        if proven_alone(tried) == (0,):
            continue
        why = "no check that stands alone proves the value of"
        if any(each.fails for each in tried[0]):
            why = "a failing check reads"
        found.append(
            Finding(
                Severity.BLOCK,
                "refused_panel_reading",
                f"{table.doc_sha256[:8]}:panel:{cell.review_id}",
                f"{why} the panel cell {at[2]} of {row.key}",
                row.page,
                table.doc_sha256,
            )
        )
    return tuple(found)


def refused_acknowledgments(
    tables: Sequence[Table], report: CheckReport, acks: Sequence[Acknowledgment]
) -> tuple[Finding, ...]:
    """Return a ``refused_acknowledgment`` finding for each failure under a record of a wrong kind.

    A failure that reads an uncertain cell may come from a misreading, so only a record of the kind
    `AckKind.UNCERTAIN_READING` covers it, and such a record covers no other failure. So the record
    is refused once the cell takes a sure value. Nor does it cover a failure with no residual, since
    the release says how far off the sum is (decision 57). An expectation that claims no failure
    gets no finding here, since the gate stops on it.

    Returns
    -------
    tuple[Finding, ...]
        One BLOCK finding for each such failure, on the page of its total, with the subject
        ``"<sha8>:ack:<acknowledgment id>"``.
    """
    uncertain = _amounts(tables, Reading.PANEL_UNCERTAIN).keys()
    failures = {ExpectedFailure.of(each): each for each in report.failures()}
    found: list[Finding] = []
    for ack in acks:
        for failure in (failures[each] for each in ack.expects if each in failures):
            reads = bool(uncertain & cells_read(failure))
            if (ack.kind is AckKind.UNCERTAIN_READING) != reads:
                why = f"reads {'an' if reads else 'no'} uncertain cell"
            elif reads and failure.residual is None:
                why = "has no residual"
            else:
                continue
            found.append(
                Finding(
                    Severity.BLOCK,
                    "refused_acknowledgment",
                    f"{failure.key.doc_sha256[:8]}:ack:{ack.id}",
                    f"the kind {ack.kind} does not cover {failure.key.check_id} of"
                    f" {failure.total.row} in {failure.total.column}, which {why}",
                    failure.total.page,
                    failure.key.doc_sha256,
                )
            )
    return tuple(found)


def _unsettled(tables: Sequence[Table]) -> frozenset[CellAt]:
    """Return each panel cell that a sum beside it may not lean on.

    A proven cell rests on a sum of its own, and an uncertain cell on nothing. An agreed cell rests
    on its reads or on other reports, as a reviewed cell rests on its reader.
    """
    return frozenset(_amounts(tables, Reading.PANEL_PROVEN)) | frozenset(
        _amounts(tables, Reading.PANEL_UNCERTAIN)
    )


def _faint_dashes(documents: Sequence[ParsedDocument]) -> frozenset[CellAt]:
    """Return each cell that is a dash only because its column lists what OCR read there.

    `faint_dash` tells one, and only a column with `ocr_dashes` holds one (decision 71). It
    publishes, and no sum that reads it pins, proves or grades another cell. A `PlusIfPrinted` or a
    `PlusLines` drops a dash with no value and its result does not name it, so a table whose columns
    list such words adds them with `Plus`.
    """
    found: set[CellAt] = set()
    for document in documents:
        listing = {
            (table.id, spec.name)
            for table in document.tables
            for spec in _columns(entry(document.table), table.era)
            if spec.ocr_dashes
        }
        if not listing:
            continue
        words = words_of(document.doc, document.tables)
        found.update(
            (table.id, row.key, column.name)
            for table in document.tables
            for row in table.rows
            for column, cell in zip(table.columns, row.cells, strict=True)
            if (table.id, column.name) in listing
            and isinstance(cell, Dash)
            and faint_dash(
                cell, [words[ref] for ref in cell.words if ref in words], CONFIDENCE_FLOOR
            )
        )
    return frozenset(found)


def unpinned_values(
    documents: Sequence[ParsedDocument], report: CheckReport
) -> tuple[Finding, ...]:
    """Return the ``unpinned_value`` finding of each cell that `unpinned_cells` names."""
    return tuple(unpinned_cells(documents, report).values())


def unpinned_cells(
    documents: Sequence[ParsedDocument], report: CheckReport
) -> dict[CellAt, Finding]:
    """Return each number under the floor that no check pins, with its ``unpinned_value`` finding.

    The pinned rule keeps a number that OCR read under the floor, in a table whose catalog entry
    sets a pinned floor, as `pinnable` tells it (decision 46). A PASS of a BLOCK check with a
    bound of zero pins such a cell when it reads the cell, as its total or a part, and every
    other cell it reads is sure: a word at or over the floor, a reading, a correction, or a cell
    pinned the same way. A panel cell graded proven or uncertain is not sure, since a sum that reads
    it and a faint number could pass with both wrong. Nor is a faint dash (`_faint_dashes`), which
    is itself no finding. Pins are taken until no check pins another cell. A WARN check, a check
    that misses an operand, a rounded check and an acknowledged failure pin nothing, so a cell that
    no check pins needs a reading, and two cells that one check reads and nothing else pins stay
    unpinned, since any one wrong value printed in both could pass it. A finding is BLOCK on the
    row's page, with the subject ``"<doc sha8>:<table id>:<row key>"`` and a message that opens with
    the column's name.
    """
    faint: dict[CellAt, Finding] = {}
    for document in documents:
        pinned_floor = entry(document.table).pinned_floor
        if pinned_floor is None:
            continue
        words = {word.ref: word for page in document.doc.pages for word in page.words}
        for table in document.tables:
            sha = table.doc_sha256
            for row in table.rows:
                for column, cell in zip(table.columns, row.cells, strict=True):
                    if not isinstance(cell, Amount):
                        continue
                    own = [words[ref] for ref in cell.words if ref in words]
                    if not pinnable(cell, own, CONFIDENCE_FLOOR, pinned_floor):
                        continue
                    least = min(word.confidence for word in own if word.confidence is not None)
                    message = (
                        f"{column.name}: no exact BLOCK check that passes pins the value"
                        f" {cell.text!r}, which OCR read at a confidence of {least}"
                    )
                    subject = f"{sha[:8]}:{table.id}:{row.key}"
                    faint[(table.id, row.key, column.name)] = Finding(
                        Severity.BLOCK, "unpinned_value", subject, message, row.page, sha
                    )
    unsettled = _unsettled([table for document in documents for table in document.tables])
    unsettled |= _faint_dashes(documents)
    exact = [
        cells_read(result)
        for result in report.results
        if result.outcome is Outcome.PASS
        and result.severity is Severity.BLOCK
        and result.bound == 0
        and not cells_read(result) & unsettled
    ]
    pinned = _pinned(exact, frozenset(faint))
    return {at: finding for at, finding in faint.items() if at not in pinned}


def _pinned(exact: Sequence[frozenset[CellAt]], faint: frozenset[CellAt]) -> frozenset[CellAt]:
    """Return the faint cells that the exact passing checks pin, taken until none pins another.

    A check pins the one faint cell it reads that is not yet pinned, and pins none while it
    reads two or more.
    """
    pinned: frozenset[CellAt] = frozenset()
    while True:
        more = frozenset(
            cell for cells in exact if len(left := (cells & faint) - pinned) == 1 for cell in left
        )
        if not more:
            return pinned
        pinned |= more


def _refuting(
    tables: Sequence[Table],
    checks: Sequence[CheckSet],
    at: CellAt,
    cell: Amount,
    passing: Sequence[Result],
) -> tuple[Result, ...]:
    """Return the results of `passing` that refute the value OCR read for a corrected cell.

    A result refutes the number `seen_value` gives when it fails with that number in the cell
    and every other cell as it is. A text that reads as no number leaves none to try, so a
    result refutes it only when its bound is zero or when the correction keeps every digit OCR
    saw.
    """
    seen = seen_value(cell)
    if seen is None:
        keeps = correction_keeps_digits(cell)
        return tuple(result for result in passing if keeps or result.bound == 0)
    swapped = tuple(with_cell(table, at, replace(cell, printed=seen)) for table in tables)
    outcomes = {result.key: result.outcome for result in run_checks(swapped, checks).results}
    return tuple(result for result in passing if outcomes.get(result.key) is Outcome.FAIL)


def cells_read(result: Result) -> frozenset[CellAt]:
    """Return the cells that a result reads, its total and its parts."""
    return frozenset((o.table, o.row, o.column) for o in (result.total, *result.parts))


def with_cell(table: Table, at: CellAt, cell: Cell) -> Table:
    """Return the table with one cell in place of the cell at `at`, when the table holds it."""
    if table.id != at[0]:
        return table
    index = next(i for i, column in enumerate(table.columns) if column.name == at[2])
    rows = tuple(
        replace(row, cells=(*row.cells[:index], cell, *row.cells[index + 1 :]))
        if row.key == at[1]
        else row
        for row in table.rows
    )
    return replace(table, rows=rows)


def with_cells(edition: CheckedEdition, cells: Mapping[CellAt, Cell]) -> CheckedEdition:
    """Return an edition with other cells in some places, and its declared checks run again.

    Its findings and its gate stay the ones it was given, so they speak of the cells as they were.
    """
    parsed = []
    for document in edition.parsed:
        if isinstance(result := document.result, Parsed):
            tables = result.tables
            for at, cell in cells.items():
                tables = tuple(with_cell(table, at, cell) for table in tables)
            document = replace(document, result=replace(result, tables=tables))
        parsed.append(document)
    tables = tuple(table for document in parsed for table in document.tables)
    results = run_checks(tables, declared_checks(parsed, edition.version.edition.period)).results
    report = CheckReport(results, edition.report.findings)
    return replace(edition, parsed=tuple(parsed), report=report)


def _blocks(document: ParsedDocument, records: EditionRecords) -> tuple[Finding, ...]:
    """Return the BLOCK findings of a parse, its provenance, a failure, no table or a wait.

    Provenance reads each cell again with the file's readings of every kind and its dash rules,
    which the parse was given.

    The ``parse_failed``, ``no_table`` and ``ocr_missing`` findings name the document's own
    file, so they block its gate whatever file the parse's own findings name.
    """
    table_entry = entry(document.table)
    provenance = tuple(
        finding
        for table in document.tables
        for finding in verify_cell_provenance(
            table,
            document.doc,
            _columns(table_entry, table.era),
            records.readings,
            CONFIDENCE_FLOOR,
            table_entry.pinned_floor,
            tuple(record.rule for record in records.dash_rules),
        )
    )
    sha = document.version.sha256
    subject = f"{sha[:8]}:{document.table}"
    match document.result:
        case Parsed(findings=found) as result:
            excused = {
                f"{subject}:{instance}"
                for record in records.expected_tables
                if record.table == document.table
                for instance, _ in record.no_total
            }
            own = (
                *(f for f in found if f.code != "no_grand_total" or f.subject not in excused),
                *_no_table(document, result.tables, table_entry.printed_on),
                *_not_as_listed(document, result, table_entry.listed_as, records.expected_tables),
            )
        case Failed(findings=found):
            message = f"the parse of {document.table} failed"
            own = (*found, Finding(Severity.BLOCK, "parse_failed", subject, message, None, sha))
        case Waiting(pages=pages):
            own = tuple(
                Finding(
                    Severity.BLOCK,
                    "ocr_missing",
                    f"{sha[:8]}:p{page.number}",
                    f"{document.table} waits for the OCR envelope {page.key}",
                    None,
                    sha,
                )
                for page in pages
            )
        case _:
            assert_never(document.result)
    return (*(f for f in own if f.severity is Severity.BLOCK), *provenance)


def _no_table(
    document: ParsedDocument,
    tables: Sequence[Table],
    printed_on: Callable[[Document], frozenset[int]] | None,
) -> tuple[Finding, ...]:
    """Return a ``no_table`` finding for each place where a parse lacks a table its file prints.

    The place is the file, for a table that every file prints, and otherwise each page whose
    title names the table and that none of `tables` holds.
    """
    lacking: list[int | None] = [] if tables else [None]
    if printed_on is not None:
        held = {page for table in tables for page in table.pages}
        lacking = [*sorted(printed_on(document.doc) - held)]
    sha = document.version.sha256
    subject = f"{sha[:8]}:{document.table}"
    message = f"the parse gave no table of {document.table}"
    return tuple(
        Finding(Severity.BLOCK, "no_table", subject, message, page, sha) for page in lacking
    )


def _not_as_listed(
    document: ParsedDocument,
    result: Parsed,
    listed_as: Callable[[Table, CutPages], str] | None,
    records: Sequence[ExpectedTables],
) -> tuple[Finding, ...]:
    """Return a finding for each statement that a parse and its file's records do not share.

    A listed statement that no parsed table is gives ``statement_missing``, unless its record says
    why it is absent. A parsed table gives ``statement_unlisted`` on its first page when no record
    lists it, when one says that it is absent, and when an earlier table of the parse is the same
    statement. One that a record says prints no grand total, and that the parse gave no
    ``no_grand_total`` for, is ``grand_total_printed`` on its last page. Each subject is
    ``"<sha8>:<table>:<statement>"``.
    """
    if listed_as is None:
        return ()
    own = [record for record in records if record.table == document.table]
    due = [
        instance
        for record in own
        for instance in record.instances
        if instance not in dict(record.absent)
    ]
    no_total = {instance for record in own for instance, _ in record.no_total}
    sha = document.version.sha256
    subject = f"{sha[:8]}:{document.table}"
    lacking = {each.subject for each in result.findings if each.code == "no_grand_total"}
    printed: list[Finding] = []
    unlisted: list[Finding] = []
    for table, cut in zip(result.tables, result.cuts, strict=True):
        named = listed_as(table, cut)
        at = f"{subject}:{named}"
        if named in no_total and at not in lacking:
            message = "a record says that the statement prints no grand total, and a page prints it"
            last = table.pages[-1]
            printed.append(Finding(Severity.BLOCK, "grand_total_printed", at, message, last, sha))
        if named in due:
            due.remove(named)
            continue
        message = "the parse gave a statement that no record lists, or gave it again"
        unlisted.append(
            Finding(Severity.BLOCK, "statement_unlisted", at, message, table.pages[0], sha)
        )
    message = "a record lists the statement, and the parse gave no table of it"
    missing = (
        Finding(Severity.BLOCK, "statement_missing", f"{subject}:{each}", message, None, sha)
        for each in due
    )
    return (*printed, *unlisted, *missing)


def _unused(
    spec: DatasetSpec, version: DocumentVersion, tables: Sequence[Table], index: ArchiveIndex
) -> tuple[tuple[Finding, ...], tuple[Finding, ...]]:
    """Return the ``unused_record`` findings of the withheld cells that the edition lacks.

    A cell the edition lacks is one that a record names in this edition and that no printed
    column of a row of the tables holds. Those come first. Then, apart, a record that names an
    edition the index lacks gives a finding whose subject names no file, so it is on every
    edition's gate.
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
            None,
            version.sha256,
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
    return tuple(lacked), tuple(unindexed)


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

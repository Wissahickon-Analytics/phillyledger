"""Read the records files of the checkout with strict pydantic models.

A records file is ``data/records/<series>/<stem>.toml``, and its stem names one edition as
`EditionKey.stem` writes it, such as ``qcmr_2007_12_31``, since an edition id holds colons. It
holds an array of tables for each kind of record. ``[[word_source]]``, ``[[table_pages]]``,
``[[note]]``, ``[[reading]]``, ``[[correction]]``, ``[[untested]]``, ``[[panel]]``,
``[[glyph_names]]``, ``[[dash_rule]]`` and ``[[expected_tables]]`` have readers, and each other kind
joins with its reader (design section 2.2), so an array of another name is an unknown field. Each
record is read on its own, and its reader builds the core's value, so a value that breaks the rule
of its dataclass is a finding of the record.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import PurePosixPath
from tomllib import TOMLDecodeError, loads
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from checkedtables.kinds import DashMeaning, Grade, SourceKind
from checkedtables.lex import correction_ok, digits_kept, prints_confusable, untested_ok
from checkedtables.records import (
    CellReading,
    CorrectedReading,
    DashRule,
    EveryRow,
    PanelReading,
    ReviewedReading,
    UntestedReading,
)
from checkedtables.refs import Box, Sha256
from checkedtables.table import Finding, RowKey, Severity
from datadesk.core.context import Refused
from datadesk.core.domain import ArchiveIndex
from datadesk.core.records import (
    DashRuleRecord,
    EditionNote,
    ExpectedTables,
    GlyphNames,
    NoteKind,
    RecordsFile,
    Renderer,
    RepoRecords,
    TablePages,
    Turn,
    WordSourcePlan,
)
from datadesk.shell.loaders.findings import built_by, finding


class _WordSource(BaseModel):
    """One ``[[word_source]]``, whose ``pages`` is empty when the source reads every page."""

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    pages: list[int]
    source: Annotated[SourceKind, built_by(SourceKind)]
    reason: str

    def plan(self) -> WordSourcePlan:
        """Return the record as the core holds it, which refuses pages no word job reads."""
        return WordSourcePlan(self.id, self.doc_sha256, tuple(self.pages), self.source, self.reason)


_WORD_SOURCE = TypeAdapter(Annotated[WordSourcePlan, built_by(_WordSource.plan, _WordSource)])


def _by_number[T](keyed: Mapping[str, T]) -> tuple[tuple[int, T], ...]:
    """Return what a TOML table holds under each number, by number.

    A TOML key is text, so a number is written as Python prints it, with no sign and no zero before
    it, and the order of the keys means nothing.

    Raises
    ------
    ValueError
        When a key is no such number.
    """
    if bad := [key for key in keyed if not key.isdigit() or str(int(key)) != key]:
        raise ValueError(f"the keys {bad} are no numbers as Python prints them")
    return tuple(sorted((int(key), value) for key, value in keyed.items()))


class _TablePages(BaseModel):
    """One ``[[table_pages]]``, whose turns are integers that `Turn` holds.

    ``other_turns`` is a table from each page that lies another way than its run to its turn, such
    as ``{ 24 = 90 }``. A record whose pages all lie one way omits it. ``pages`` lists the pages of
    a table on more than one run, and ``render`` is ``"pymupdf"`` for pages whose saved response
    ``datadesk ocr --saved`` imports. Any other record omits both.
    """

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    table: str
    first: int
    last: int
    turn: Annotated[Turn, built_by(Turn, int)]
    other_turns: dict[str, Annotated[Turn, built_by(Turn, int)]] = Field(default_factory=dict)
    pages: list[int] = Field(default_factory=list)
    render: Annotated[Renderer, built_by(Renderer)] = Renderer.PDFIUM
    reason: str

    def table_pages(self) -> TablePages:
        """Return the record as the core holds it, which refuses pages that are not a run.

        Raises
        ------
        ValueError
            When `_by_number` refuses a page of ``other_turns``, or `TablePages` the record.
        """
        return TablePages(
            self.id,
            self.doc_sha256,
            self.table,
            self.first,
            self.last,
            self.turn,
            self.reason,
            _by_number(self.other_turns),
            tuple(self.pages),
            self.render,
        )


_TABLE_PAGES = TypeAdapter(Annotated[TablePages, built_by(_TablePages.table_pages, _TablePages)])


class _Note(BaseModel):
    """One ``[[note]]``. TOML has no null, so a note on no one page omits its page.

    A blank cell's note and a label's name their row as the text of a `RowKey`, and a label's its
    box as ``[x0, top, x1, bottom]`` in points. Any other note omits both.
    """

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    kind: Annotated[NoteKind, built_by(NoteKind)]
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    table: str
    page: int | None = None
    printed: str
    value: str
    reason: str
    row: Annotated[RowKey, built_by(RowKey.parse)] | None = None
    box: Annotated[list[float], Field(min_length=4, max_length=4)] | None = None

    def note(self) -> EditionNote:
        """Return the note as the core holds it.

        Raises
        ------
        ValueError
            When the note's kind takes no row or no box that it names, or lacks one it needs, or
            an inverted box.
        """
        return EditionNote(
            self.id,
            self.kind,
            self.doc_sha256,
            self.table,
            self.page,
            self.printed,
            self.value,
            self.reason,
            self.row,
            None if self.box is None else Box(*self.box),
        )


_NOTE = TypeAdapter(Annotated[EditionNote, built_by(_Note.note, _Note)])


class _Reading(BaseModel):
    """One ``[[reading]]``, whose box is ``[x0, top, x1, bottom]`` in points on its page.

    TOML has no null, so a null reading, which accepts its cell as unreadable, omits `reading`.
    """

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    table: str
    page: int
    box: Annotated[list[float], Field(min_length=4, max_length=4)]
    source: Annotated[SourceKind, built_by(SourceKind)]
    seen: str
    reading: str | None = None
    reason: str

    def reviewed(self) -> ReviewedReading:
        """Return the reading as the core holds it, after the two clauses that need no cell.

        Clause 1 of design section 16.2: the reading keeps the digits that `seen` prints.
        Clause 6: on a text layer, `seen` prints no letter that OCR confuses for a digit. A
        null reading needs neither.

        Raises
        ------
        ValueError
            When a clause fails, an inverted box, or a blank id or reason.
        """
        if self.reading is not None and not digits_kept(self.seen, self.reading):
            raise ValueError(f"{self.reading!r} does not keep the digits of {self.seen!r}")
        if (
            self.reading is not None
            and self.source is SourceKind.TEXT_LAYER
            and prints_confusable(self.seen)
        ):
            raise ValueError(f"the text layer prints {self.seen!r} with a confusable letter")
        return ReviewedReading(
            self.id,
            self.doc_sha256,
            self.table,
            self.page,
            Box(*self.box),
            self.source,
            self.seen,
            self.reading,
            self.reason,
        )


_READING = TypeAdapter(Annotated[ReviewedReading, built_by(_Reading.reviewed, _Reading)])


class _Correction(BaseModel):
    """One ``[[correction]]``, whose box is ``[x0, top, x1, bottom]`` and whose date is a TOML date.

    It has no source, since a correction reads OCR words alone, and no null reading.
    """

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    table: str
    page: int
    box: Annotated[list[float], Field(min_length=4, max_length=4)]
    seen: str
    reading: str
    reason: str
    read_by: str
    read_on: date

    def corrected(self) -> CorrectedReading:
        """Return the correction as the core holds it, after `correction_ok`, which needs no cell.

        Raises
        ------
        ValueError
            When `correction_ok` refuses the two texts, for an inverted box, or for a blank id,
            reason or reader.
        """
        if not correction_ok(self.seen, self.reading):
            message = f"{self.reading!r} reads {self.seen!r} as no other number with its sign"
            raise ValueError(message)
        return CorrectedReading(
            self.id,
            self.doc_sha256,
            self.table,
            self.page,
            Box(*self.box),
            self.seen,
            self.reading,
            self.reason,
            self.read_by,
            self.read_on,
        )


_CORRECTION = TypeAdapter(Annotated[CorrectedReading, built_by(_Correction.corrected, _Correction)])


class _Untested(_Correction):
    """One ``[[untested]]``, which has the keys of a ``[[correction]]``."""

    def untested(self) -> UntestedReading:
        """Return the untested reading as the core holds it, after `untested_ok`.

        Raises
        ------
        ValueError
            When `seen` reads as no number, or the reading is no other number with its sign, an
            inverted box, or a blank id, reason or reader.
        """
        if not untested_ok(self.seen, self.reading):
            message = f"{self.reading!r} reads {self.seen!r} as no other number with its sign"
            raise ValueError(message)
        return UntestedReading(
            self.id,
            self.doc_sha256,
            self.table,
            self.page,
            Box(*self.box),
            self.seen,
            self.reading,
            self.reason,
            self.read_by,
            self.read_on,
        )


_UNTESTED = TypeAdapter(Annotated[UntestedReading, built_by(_Untested.untested, _Untested)])


class _Panel(BaseModel):
    """One ``[[panel]]``, as ``datadesk panel decide`` prints it.

    It has no source and no reader, since the panel reads scans alone and code writes the record.
    """

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    table: str
    page: int
    box: Annotated[list[float], Field(min_length=4, max_length=4)]
    seen: str
    reading: str
    grade: Annotated[Grade, built_by(Grade)]
    others: list[str]
    reason: str

    def panel(self) -> PanelReading:
        """Return the panel reading as the core holds it.

        Raises
        ------
        ValueError
            When a candidate is no number or is given twice, an inverted box, or a blank id or
            reason.
        """
        return PanelReading(
            self.id,
            self.doc_sha256,
            self.table,
            self.page,
            Box(*self.box),
            self.seen,
            self.reading,
            self.grade,
            tuple(self.others),
            self.reason,
        )


_PANEL = TypeAdapter(Annotated[PanelReading, built_by(_Panel.panel, _Panel)])


class _GlyphNames(BaseModel):
    """One ``[[glyph_names]]``, whose ``names`` is a table from each code to its text."""

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    font: str
    like: list[Annotated[Sha256, built_by(Sha256)]]
    names: dict[str, str]
    reason: str

    def glyph_names(self) -> GlyphNames:
        """Return the record as the core holds it, which refuses a name of no character.

        Raises
        ------
        ValueError
            When `_by_number` refuses a code, or `GlyphNames` the record.
        """
        names = _by_number(self.names)
        return GlyphNames(self.id, self.doc_sha256, self.font, tuple(self.like), names, self.reason)


_GLYPH_NAMES = TypeAdapter(Annotated[GlyphNames, built_by(_GlyphNames.glyph_names, _GlyphNames)])


class _DashRule(BaseModel):
    """One ``[[dash_rule]]``, whose rows are the texts of row keys.

    A rule for every row of its table omits ``rows``, since TOML has no null.
    """

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    table: str
    columns: Annotated[list[str], Field(min_length=1)]
    rows: Annotated[list[Annotated[RowKey, built_by(RowKey.parse)]], Field(min_length=1)] | None = (
        None
    )
    meaning: Annotated[DashMeaning, built_by(DashMeaning)]
    evidence: str

    def dash_rule(self) -> DashRuleRecord:
        """Return the rule as the core holds it, beside its file.

        Raises
        ------
        ValueError
            When the id is blank.
        """
        rows = EveryRow() if self.rows is None else tuple(self.rows)
        rule = DashRule(self.id, self.table, tuple(self.columns), rows, self.meaning, self.evidence)
        return DashRuleRecord(self.doc_sha256, rule)


_DASH_RULE = TypeAdapter(Annotated[DashRuleRecord, built_by(_DashRule.dash_rule, _DashRule)])


class _ExpectedTables(BaseModel):
    """One ``[[expected_tables]]``.

    Its ``absent`` and ``no_total`` are each a table from a statement to its reason, and a record
    omits one that would name no statement.
    """

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    doc_sha256: Annotated[Sha256, built_by(Sha256)]
    table: str
    instances: list[str]
    absent: dict[str, str] = Field(default_factory=dict)
    no_total: dict[str, str] = Field(default_factory=dict)

    def expected_tables(self) -> ExpectedTables:
        """Return the list as the core holds it, which refuses a repeat and a bad exception."""
        return ExpectedTables(
            self.id,
            self.doc_sha256,
            self.table,
            tuple(self.instances),
            tuple(self.absent.items()),
            tuple(self.no_total.items()),
        )


_EXPECTED_TABLES = TypeAdapter(
    Annotated[ExpectedTables, built_by(_ExpectedTables.expected_tables, _ExpectedTables)]
)
_KINDS = (
    "word_source",
    "table_pages",
    "note",
    "reading",
    "correction",
    "untested",
    "panel",
    "glyph_names",
    "dash_rule",
    "expected_tables",
)


def load_records(
    texts: Sequence[tuple[str, str]], index: ArchiveIndex, tables: frozenset[str]
) -> RepoRecords | Refused:
    """Read the records from the text of each records file, and hold them to the index.

    A record waits while the index holds neither its file nor the edition its records file
    names, since a scan's record must exist before its fetch indexes it (shape 3 of
    docs/plans/step-07.md). Once the index holds either, the record's file must be a version of
    that edition.

    Parameters
    ----------
    texts : Sequence[tuple[str, str]]
        Each records file's path, whose stem names its edition and which the findings name, and
        its text, in the order to read them.
    index : ArchiveIndex
        The archive index of the checkout.
    tables : frozenset[str]
        The names of the `TABLES` entries, each the table of a catalog dataset. A
        ``[[table_pages]]``, ``[[note]]``, ``[[reading]]``, ``[[correction]]``, ``[[untested]]``,
        ``[[panel]]``, ``[[dash_rule]]`` or ``[[expected_tables]]`` names one of them, and a
        ``[[word_source]]`` and a ``[[glyph_names]]`` name none, since each holds for the whole
        file.

    Returns
    -------
    RepoRecords or Refused
        One `RecordsFile` for each path, in order. Or every problem as a BLOCK finding, and no
        exception: for a file, with the path as subject, records_not_toml, records_bad_value for
        TOML that `tomllib` cannot read for another reason, and records_unknown_field for an
        array of a kind with no reader; records_wrong_type, with ``"<path>:<array>"``, for a
        key of a kind that holds no array; for a record, with the subject
        ``"<path>:<array> <n>"``, its first problem as pydantic reports it, which is
        records_unknown_field, records_missing_field, records_wrong_type or records_bad_value,
        such as a sha that is not one, a source that is no `SourceKind`, pages that `WordSourcePlan`
        or `TablePages` refuses, a turn that is not 0, 90, 180 or 270, a render that is no
        `Renderer`, a note kind that is no `NoteKind`, a note's row that is no `RowKey`, a row, a
        box or printed words that the note's kind does not take, a LABEL_UNREAD note with no row or
        no box, a CUTOFF note's value that is no ``YYYY-MM``, an inverted box, a reading that fails
        clause 1 or clause 6 of design section 16.2, a correction that fails `correction_ok`, an
        untested reading that fails `untested_ok`, a panel reading whose grade is no `Grade` or
        whose candidates are not each another number, glyph names whose code is no number or that
        `GlyphNames` refuses, a dash rule whose meaning is no `DashMeaning`, whose row is no
        `RowKey`, or whose list of columns or of rows is empty, or a list of statements that
        `ExpectedTables` refuses;
        records_duplicate_id, with the id as subject, for two records of any kinds;
        records_two_word_sources, with the sha as subject, for two word sources of one file;
        records_two_table_pages, with ``"<sha>:<table>"``, for two `TablePages` of one file
        and table, which `declared_run` cannot choose between (F074); records_two_expected_tables,
        with ``"<sha>:<table>"``, for two lists of the statements of one file and table, which
        could contradict each other; records_two_cutoffs,
        with ``"<sha>:<table>"``, for two CUTOFF notes of one file and table, which
        `scope_for` cannot choose between (F076); records_two_glyph_names, with
        ``"<sha>:<font>"``, for two records of the names of one font of one file; and
        records_wrong_edition, with the record's id as subject, for a record whose file is no
        version of the edition its records file names; and records_unknown_table, with the
        record's id as subject, for a record of a table that no dataset has.
    """
    files: list[RecordsFile] = []
    findings: list[Finding] = []
    for path, text in texts:
        try:
            arrays = loads(text)
        except TOMLDecodeError as error:
            findings.append(Finding(Severity.BLOCK, "records_not_toml", path, str(error)))
            continue
        except (ValueError, RecursionError) as error:
            findings.append(Finding(Severity.BLOCK, "records_bad_value", path, str(error)))
            continue
        plans: list[WordSourcePlan] = []
        pages: list[TablePages] = []
        notes: list[EditionNote] = []
        readings: list[CellReading] = []
        names: list[GlyphNames] = []
        rules: list[DashRuleRecord] = []
        expected: list[ExpectedTables] = []
        for name, records in arrays.items():
            if name not in _KINDS:
                message = f"no reader reads the array {name}"
                findings.append(Finding(Severity.BLOCK, "records_unknown_field", path, message))
                continue
            if not isinstance(records, list):
                subject = f"{path}:{name}"
                findings.append(
                    Finding(Severity.BLOCK, "records_wrong_type", subject, "not an array")
                )
                continue
            for number, record in enumerate(records, 1):
                try:
                    match name:
                        case "word_source":
                            plans.append(_WORD_SOURCE.validate_python(record))
                        case "table_pages":
                            pages.append(_TABLE_PAGES.validate_python(record))
                        case "note":
                            notes.append(_NOTE.validate_python(record))
                        case "reading":
                            readings.append(_READING.validate_python(record))
                        case "correction":
                            readings.append(_CORRECTION.validate_python(record))
                        case "untested":
                            readings.append(_UNTESTED.validate_python(record))
                        case "panel":
                            readings.append(_PANEL.validate_python(record))
                        case "glyph_names":
                            names.append(_GLYPH_NAMES.validate_python(record))
                        case "dash_rule":
                            rules.append(_DASH_RULE.validate_python(record))
                        case _:
                            expected.append(_EXPECTED_TABLES.validate_python(record))
                except ValidationError as error:
                    findings.append(finding("records", f"{path}:{name} {number}", error))
        stem = PurePosixPath(path).stem
        files.append(
            RecordsFile(
                stem,
                tuple(plans),
                tuple(pages),
                tuple(notes),
                tuple(readings),
                tuple(names),
                tuple(rules),
                tuple(expected),
            )
        )
    findings += _repeated(files)
    findings += _misfiled(files, index)
    findings += _unknown_tables(files, tables)
    if findings:
        return Refused(tuple(findings))
    return RepoRecords(tuple(files))


def _repeated(files: Sequence[RecordsFile]) -> list[Finding]:
    """Return a finding for each shared id, and each record that another of its kind repeats.

    A word source repeats one of its file, a table pages record, a CUTOFF note or a list of
    statements one of its file and table, and a glyph names record one of its file and font.
    """
    plans = [plan for file in files for plan in file.word_sources]
    pages = [record for file in files for record in file.table_pages]
    listed = [record for file in files for record in file.expected_tables]
    cutoffs = [n for file in files for n in file.notes if n.kind is NoteKind.CUTOFF]
    fonts = Counter((n.doc_sha256, n.font) for file in files for n in file.glyph_names)
    ids = Counter(id for file in files for id, _ in _named(file))
    return [
        *(
            Finding(Severity.BLOCK, "records_duplicate_id", id, f"{count} records have the id {id}")
            for id, count in ids.items()
            if count > 1
        ),
        *(
            Finding(
                Severity.BLOCK,
                "records_two_word_sources",
                sha,
                f"{count} word source records name the file {sha}",
            )
            for sha, count in Counter(plan.doc_sha256 for plan in plans).items()
            if count > 1
        ),
        *(
            Finding(
                Severity.BLOCK,
                "records_two_table_pages",
                f"{sha}:{table}",
                f"{count} table pages records name the pages of {table} in the file {sha}",
            )
            for (sha, table), count in Counter(
                (record.doc_sha256, record.table) for record in pages
            ).items()
            if count > 1
        ),
        *(
            Finding(
                Severity.BLOCK,
                "records_two_expected_tables",
                f"{sha}:{table}",
                f"{count} records list the statements of {table} in the file {sha}",
            )
            for (sha, table), count in Counter(
                (record.doc_sha256, record.table) for record in listed
            ).items()
            if count > 1
        ),
        *(
            Finding(
                Severity.BLOCK,
                "records_two_cutoffs",
                f"{sha}:{table}",
                f"{count} cutoff notes name the last actual month of {table} in the file {sha}",
            )
            for (sha, table), count in Counter((n.doc_sha256, n.table) for n in cutoffs).items()
            if count > 1
        ),
        *(
            Finding(
                Severity.BLOCK,
                "records_two_glyph_names",
                f"{sha}:{font}",
                f"{count} records name the glyphs of the font {font} in the file {sha}",
            )
            for (sha, font), count in fonts.items()
            if count > 1
        ),
    ]


def _misfiled(files: Sequence[RecordsFile], index: ArchiveIndex) -> list[Finding]:
    """Return a finding for each record whose file is no version of its records file's edition.

    A record whose file the index holds must be filed under that file's edition, and a records
    file whose edition the index holds may name no file that the index lacks.
    """
    editions = {version.edition.stem() for version in index.versions}
    found: list[Finding] = []
    for file in files:
        for id, sha in _named(file):
            held = index.by_sha(sha)
            filed = None if held is None else held.edition.stem()
            if filed == file.stem or (filed is None and file.stem not in editions):
                continue
            if filed is None:
                message = f"the index holds {file.stem} and lacks the file {sha}"
            else:
                message = f"the index holds the file {sha} under {filed}, not {file.stem}"
            found.append(Finding(Severity.BLOCK, "records_wrong_edition", id, message))
    return found


def _unknown_tables(files: Sequence[RecordsFile], tables: frozenset[str]) -> list[Finding]:
    """Return a finding for each record of a table that no dataset of the catalog has."""
    named = (
        (record.id, record.table)
        for file in files
        for record in (
            *file.table_pages,
            *file.notes,
            *file.readings,
            *(ruled.rule for ruled in file.dash_rules),
            *file.expected_tables,
        )
    )
    return [
        Finding(Severity.BLOCK, "records_unknown_table", id, f"no dataset has the table {table}")
        for id, table in named
        if table not in tables
    ]


def _named(file: RecordsFile) -> tuple[tuple[str, Sha256], ...]:
    """Return the id and the file of each record of a records file, kind by kind."""
    return (
        *((plan.id, plan.doc_sha256) for plan in file.word_sources),
        *((record.id, record.doc_sha256) for record in file.table_pages),
        *((note.id, note.doc_sha256) for note in file.notes),
        *((reading.id, reading.doc_sha256) for reading in file.readings),
        *((names.id, names.doc_sha256) for names in file.glyph_names),
        *((ruled.rule.id, ruled.doc_sha256) for ruled in file.dash_rules),
        *((record.id, record.doc_sha256) for record in file.expected_tables),
    )

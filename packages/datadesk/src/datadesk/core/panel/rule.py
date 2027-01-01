"""The panel rule: the value that a scanned cell takes from its reads, and its grade.

Design section 16.6, clauses 4 to 7, as docs/plans/panel-readings.md settles them. The candidates
come from the reads alone. The checks and the other reports only choose among them, so no value
comes from a sum (hard rule 4). The same reads, results and reports give the same decision in
whatever order they come.

`THRESHOLDS` is the setting that the rule decides at, and a test holds it to the one that
`choose_thresholds` picks from the setting half of the scored cells. `DRAWN_BY` is the rule as it
stood when the second and third batches were drawn, before decision 58. Those lists keep what was
seen, so whatever draws one again uses it.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from decimal import Decimal
from enum import StrEnum
from itertools import product
from json import dumps
from re import compile
from types import MappingProxyType
from typing import assert_never

from checkedtables.cells import Amount, Reading
from checkedtables.checks.dsl import CheckSet
from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import Grade, SourceKind
from checkedtables.records import CellReading
from checkedtables.refs import Sha256, WordRef
from checkedtables.table import RowKey, Severity, Table
from datadesk.core.checks.run import (
    CheckedEdition,
    Tried,
    declared_checks,
    proven_alone,
    tried_at,
    unsure_cells,
    with_cell,
)
from datadesk.core.checks.series import fixed_cells
from datadesk.core.measures import Subject
from datadesk.core.panel.cells import column_of, is_read_again, record_reads
from datadesk.core.panel.ink import VOTERS, GlyphVotes, is_digit_glyph, number_in, render_votes
from datadesk.core.panel.reads import (
    MOST_OPEN,
    BlankRead,
    CellName,
    Glyphs,
    NoValue,
    PanelCell,
    Reader,
    parse_read,
)
from datadesk.core.parse_plan import CONFIDENCE_FLOOR
from datadesk.core.records import EditionNote
from datadesk.core.release.proof import CellAt
from datadesk.core.tables.catalog import TABLES


class Machine(StrEnum):
    """A read that no model gives: what OCR read in the cell, or the digit classifier's."""

    SCAN = "scan"
    INK = "ink"


@dataclass(frozen=True, slots=True, order=True)
class ModelRun:
    """One of the times that a model read each cell."""

    reader: Reader
    run: int


type Source = ModelRun | Machine
type Read = Glyphs | BlankRead | NoValue


@dataclass(frozen=True, slots=True)
class CellReads:
    """What the panel read in one cell, before `glyphs_of` tells what each read allows.

    Attributes
    ----------
    models : Mapping[ModelRun, str]
        The text of each model's read, as its read file holds it.
    votes : tuple[GlyphVotes, ...] or None
        The classifier's votes on each digit glyph of OCR's text, or None for no ink read.

    Raises
    ------
    ValueError
        When one of the three models has no read, since a rule of two models is not the one that
        the owner approves.
    """

    models: Mapping[ModelRun, str]
    votes: tuple[GlyphVotes, ...] | None

    def __post_init__(self) -> None:
        """Refuse reads that lack one of the three models."""
        if lacking := [each for each in Reader if each not in {run.reader for run in self.models}]:
            raise ValueError(f"the cell has no read of {', '.join(lacking)}")


class AgreedReads(StrEnum):
    """Which reads must each give a value, with no glyph open, for the reads to agree on it.

    Every read of each model must. `ALL` asks OCR and the classifier too, `MODELS_INK` the
    classifier and `MODELS_OCR` OCR. A value that they agree on then needs the classifier's consent,
    which is its best digits and not that read (decision 58). `MODELS_ALONE` asks for no consent, as
    the rule did before. No setting has it, and only `DRAWN_BY` does. The members stand from the
    strictest to the least strict, the order that breaks the last tie of two settings.
    """

    ALL = "all"
    MODELS_INK = "models_ink"
    MODELS_OCR = "models_ocr"
    MODELS = "models"
    MODELS_ALONE = "models_alone"


class InkUse(StrEnum):
    """What the digit classifier does besides ranking candidates and giving its consent.

    The members stand from the strictest to the least strict, as those of `AgreedReads` do. On a tie
    of two settings the least strict comes first, since a sum can only choose what a read allows.

    Attributes
    ----------
    RANK
        Nothing else. It is no read, so a setting that asks for its read agrees no value by reads.
    BEST
        Its best digit at each glyph is one more read.
    OPEN_3, OPEN_2
        That read also leaves a glyph open, to each other digit that has three, or two, of the
        nine votes.
    """

    RANK = "rank"
    BEST = "best"
    OPEN_3 = "open_3"
    OPEN_2 = "open_2"


@dataclass(frozen=True, slots=True)
class Thresholds:
    """One setting of the rule: what `agreed` asks, and what the classifier may do.

    Attributes
    ----------
    agreed_reads : AgreedReads
        The reads that must each give a value for the reads to agree on it.
    reports : int
        How many other reports must print a value for them to support it, 1 or 2.
    ink : InkUse
        What the classifier does besides ranking and giving its consent.
    """

    agreed_reads: AgreedReads
    reports: int
    ink: InkUse


THRESHOLDS = Thresholds(AgreedReads.MODELS, 2, InkUse.OPEN_2)
DRAWN_BY = Thresholds(AgreedReads.MODELS_ALONE, 2, InkUse.OPEN_3)

_ASKED = MappingProxyType(
    {
        AgreedReads.ALL: frozenset(Machine),
        AgreedReads.MODELS_INK: frozenset({Machine.INK}),
        AgreedReads.MODELS_OCR: frozenset({Machine.SCAN}),
        AgreedReads.MODELS: frozenset[Machine](),
        AgreedReads.MODELS_ALONE: frozenset[Machine](),
    }
)
_FOUND = MappingProxyType(
    {
        Outcome.PASS: "passes",
        Outcome.FAIL: "fails",
        Outcome.MISSING_TOTAL: "fails for want of a printed total",
        Outcome.MISSING_OPERAND: "misses an operand",
    }
)
_ID_TABLES = MappingProxyType(
    {
        "bib_fund_summary": "fund_summary",
        "bib_revenue_schedule": "revenue_schedule",
        "qcmr_obligations": "o2",
        "qcmr_personal_services": "o3",
        "qcmr_positions": "p1",
    }
)
_NOT_IN_AN_ID = compile(r"[^a-z0-9]+")
_COMMA_AS_POINT = compile(r"(?<=[0-9])\.(?=[0-9]{3}(?![0-9]))")
_CASH_COLUMNS = frozenset(
    column
    for table in TABLES
    if table.dataset == "qcmr_cash"
    for era in table.eras
    for column in era.columns
)
_NO_POINT = compile(r"^([^0-9.,]*(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+))([0-9])([^0-9.,]*)$")
_OPENS_AT = MappingProxyType({InkUse.BEST: VOTERS, InkUse.OPEN_3: 3, InkUse.OPEN_2: 2})


@dataclass(frozen=True, slots=True)
class Candidate:
    """A value that the reads allow for a cell, with the reads that allow it.

    Attributes
    ----------
    value : Decimal
        The number, in the fewest decimals that a read gives it. 23.60 and 23.6 are one value.
        (0.0) and 0.0 are one too, kept as 0.0.
    given : frozenset[Source]
        The reads that give it with no glyph open.
    fits : frozenset[Source]
        Those reads, and each that it fits at every glyph but the open ones.
    """

    value: Decimal
    given: frozenset[Source]
    fits: frozenset[Source]


def glyphs_of(cell: PanelCell, reads: CellReads, ink: InkUse) -> dict[Source, Read]:
    """Return each read of a cell, glyph by glyph: the models', OCR's and the classifier's.

    OCR's read is the text of its words as `lex_cell` would read them, so a letter that it took
    for a digit gives no value. The classifier names the digits alone and keeps OCR's marks. It
    has no read at `InkUse.RANK`.
    """
    found: dict[Source, Read] = {run: parse_read(text) for run, text in reads.models.items()}
    found[Machine.SCAN] = Glyphs(tuple(cell.seen))
    if ink is not InkUse.RANK:
        found[Machine.INK] = _ink_glyphs(cell.seen, reads.votes, _OPENS_AT[ink])
    return found


def _ink_glyphs(seen: str, votes: tuple[GlyphVotes, ...] | None, opens_at: int) -> Read:
    """Put the digits that the votes allow at each digit glyph of OCR's text.

    A glyph stays open to each digit but the best that has `opens_at` votes. No second digit has
    all nine, so `InkUse.BEST` leaves none open.
    """
    if votes is None or len(votes) != sum(map(is_digit_glyph, seen)):
        return NoValue(render_votes(votes))
    allowed = iter(
        "".join((best.digit, *(vote.digit for vote in others if vote.count >= opens_at)))
        for best, *others in (each.votes for each in votes)
    )
    options = tuple(next(allowed) if is_digit_glyph(mark) else mark for mark in seen)
    if sum(len(each) > 1 for each in options) > MOST_OPEN:
        return NoValue(render_votes(votes))
    return Glyphs(options)


def candidates(reads: Mapping[Source, Read], column: ColumnSpec) -> tuple[Candidate, ...]:
    """Return every value that a read of the cell gives or allows, from the least up.

    A value is a candidate when a read gives it, or when it fits a read at every glyph but the
    ones that read leaves open, and it reads as one number of the column. In a column that prints
    no decimals a point before three digits reads as the comma, since a scan can lose the tail of
    one. In a column of the cash tables a read with no mark for the point has it before its last
    digit (decision 61), so 3667 reads as 366.7. A read that shows a comma there, a read of one
    digit and two words of OCR's stay as they are, and so does one whose commas group its whole
    number, as 1,234. The function is given no check result, so no sum can add a candidate or open
    a glyph.
    """
    allowed = {source: _values(read, column) for source, read in reads.items()}
    closed = {
        source
        for source, read in reads.items()
        if isinstance(read, Glyphs) and all(len(each) == 1 for each in read.options)
    }
    longest_first = sorted(
        (value for values in allowed.values() for value in values),
        key=lambda value: (len(digits_of(value)), value.is_signed()),
        reverse=True,
    )
    shortest = {value: value for value in longest_first}
    found = []
    for value in sorted(shortest.values()):
        fits = frozenset(source for source, values in allowed.items() if value in values)
        found.append(Candidate(value, fits & closed, fits))
    return tuple(found)


def _values(read: Read, column: ColumnSpec) -> frozenset[Decimal]:
    """Return each number of the column that one read gives or fits."""
    texts = _texts(read)
    if column.fmt.decimals == 0:
        texts = (_COMMA_AS_POINT.sub(",", text) for text in texts)
    if column in _CASH_COLUMNS:
        texts = (_NO_POINT.sub(r"\1.\2\3", text) for text in texts)
    numbers = (number_in(text, column) for text in texts)
    return frozenset(number for number in numbers if number is not None)


def _texts(read: Read) -> Iterable[str]:
    """Return each text that one read allows, one for each choice of its open glyphs."""
    return map("".join, product(*read.options)) if isinstance(read, Glyphs) else ()


@dataclass(frozen=True, slots=True)
class Sums:
    """The checks of one edition, to run again with a candidate in a cell.

    Attributes
    ----------
    tables : tuple[Table, ...]
        The edition's tables as its records leave them.
    checks : tuple[CheckSet, ...]
        Every check that `check_all` runs on them.
    unsure : frozenset[CellAt]
        The cells that no proof may lean on, as `unsure_cells` tells them.
    """

    tables: tuple[Table, ...]
    checks: tuple[CheckSet, ...]
    unsure: frozenset[CellAt]


def sums_of(edition: CheckedEdition) -> Sums:
    """Return the checks of a checked edition with its tables and its unsure cells."""
    return Sums(
        tuple(table for document in edition.parsed for table in document.tables),
        declared_checks(edition.parsed, edition.version.edition.period),
        unsure_cells(edition),
    )


def beside(sums: Sums, cells: frozenset[CellAt]) -> Sums:
    """Return the checks with their tables cut to the rows of some cells, each with every column.

    Each result that reads no other cell is the same there. In Table O-3 it is found in a fraction
    of the time. The other columns stay, since a check of a row runs only in a table that has every
    column it names, and a cell that a sparse column leaves blank is no operand of its result. The
    budget check of the cash tables reads such columns.
    """
    tables = []
    for table in sums.tables:
        rows = {row for name, row, _ in cells if name == table.id}
        kept = tuple(
            replace(row, parent=row.parent if row.parent in rows else None)
            for row in table.rows
            if row.key in rows
        )
        tables.append(replace(table, rows=kept))
    return replace(sums, tables=tuple(tables))


def try_candidates(
    sums: Sums, at: CellAt, found: Sequence[Candidate]
) -> dict[Candidate, tuple[Tried, ...]]:
    """Evaluate every result that reads a cell with each candidate in its place, one at a time.

    Every other cell stays as the edition has it, so a sum that reads another cell with no value
    misses an operand and passes for no candidate. A check reads no words, so the value stands in
    the cell on a word of its file that no check looks at.
    """
    word = WordRef(sums.tables[0].doc_sha256, 1, 0)
    tried: dict[Candidate, tuple[Tried, ...]] = {}
    for each in found:
        cell = Amount(each.value, str(each.value), (word,), SourceKind.OCR)
        swapped = tuple(with_cell(table, at, cell) for table in sums.tables)
        tried[each] = tried_at(run_checks(swapped, sums.checks).results, at, sums.unsure)
    return tried


def other_reports(
    checked: Sequence[CheckedEdition],
    notes: Sequence[EditionNote],
    cells: frozenset[CellName],
) -> dict[CellName, tuple[tuple[str, Decimal], ...]]:
    """Return, for each cell, the other editions that print its figure in sure words.

    A figure is a table, a row key and a `Subject` that no later edition restates (section 6.4). It
    comes from the cell's row and column, so a cell with no value is matched too. An edition
    counts when it prints the figure in a cell read direct, from a text layer or from words that are
    each at or over the floor, whether or not its gate holds it. It counts once for each value it
    prints, and the cell's own edition never counts.

    Returns
    -------
    dict[CellName, tuple[tuple[str, Decimal], ...]]
        The id of each such edition with the value it prints, sorted, for every cell of `cells`.
    """
    figure: dict[CellName, tuple[str, tuple[str, str, Subject]]] = {}
    printed: dict[tuple[str, str, Subject], set[tuple[str, Decimal]]] = {}
    for edition in checked:
        edition_id = edition.version.edition.id()
        for document in edition.parsed:
            faint = {
                word.ref
                for page in document.doc.pages
                for word in page.words
                if word.confidence is not None and word.confidence < CONFIDENCE_FLOOR
            }
            for table in document.tables:
                for row, column, cell, subject in fixed_cells(edition.version, table, notes):
                    name = CellName(table.doc_sha256, str(table.id), str(row.key), column)
                    same = (name.table, name.row_key, subject)
                    if name in cells:
                        figure[name] = (edition_id, same)
                    if (
                        isinstance(cell, Amount)
                        and cell.reading is Reading.DIRECT
                        and faint.isdisjoint(cell.words)
                    ):
                        printed.setdefault(same, set()).add((edition_id, cell.printed))
    found: dict[CellName, tuple[tuple[str, Decimal], ...]] = dict.fromkeys(cells, ())
    for name, (own, same) in figure.items():
        found[name] = tuple(sorted(each for each in printed.get(same, ()) if each[0] != own))
    return found


@dataclass(frozen=True, slots=True)
class Weighed:
    """A candidate with the evidence that grades and ranks it.

    Attributes
    ----------
    candidate : Candidate
        The value and the reads that allow it.
    tried : tuple[Tried, ...]
        Each result that reads the cell, with this value in it.
    reports : tuple[str, ...]
        The ids of the other editions that print the value, sorted.
    votes : int
        The classifier's votes for the value's digits, added over the glyphs. 0 when it has no ink
        read, or when the value has another count of digits.
    """

    candidate: Candidate
    tried: tuple[Tried, ...]
    reports: tuple[str, ...]
    votes: int

    @property
    def fails(self) -> bool:
        """Whether a result that reads the cell, of any severity, fails with the value."""
        return any(each.fails for each in self.tried)


@dataclass(frozen=True, slots=True)
class Decided:
    """The value that the rule gives a cell, its grade and every other candidate.

    Attributes
    ----------
    grade : Grade
        The first grade that holds, as clause 6 of section 16.6 states each. In `PROVEN` and
        `AGREED` no result that reads the cell fails with the value.
    ranked : tuple[Weighed, ...]
        The cell's value, then the other candidates in the order that ranks an uncertain cell. The
        value of an uncertain cell ranks first too, unless its reads agree on it and only the
        classifier's consent is missing, or the cell starts from it (`start_from_reads`).
    """

    cell: PanelCell
    reads: CellReads
    grade: Grade
    ranked: tuple[Weighed, ...]

    @property
    def value(self) -> Decimal:
        """The value the cell takes."""
        return self.ranked[0].candidate.value

    @property
    def others(self) -> tuple[Decimal, ...]:
        """Every other candidate, in the order of `ranked`."""
        return tuple(each.candidate.value for each in self.ranked[1:])


@dataclass(frozen=True, slots=True)
class JointChoice:
    """The values that the open cells of one row took together (decision 57).

    Attributes
    ----------
    row : RowKey
        The row that prints the cells.
    values : tuple[tuple[str, Decimal], ...]
        The value of each open cell by its column, in print order. One that kept its value is here
        too.
    before, after : tuple[str, ...]
        Each result that reads one of the cells and fails, as `named` names it: with the values that
        stood, and with these.
    """

    row: RowKey
    values: tuple[tuple[str, Decimal], ...]
    before: tuple[str, ...]
    after: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Chosen:
    """A cell whose value changed when the open cells of its row were chosen together.

    `others` holds every other candidate, from the least up.
    """

    cell: PanelCell
    reads: CellReads
    value: Decimal
    others: tuple[Decimal, ...]
    choice: JointChoice

    @property
    def grade(self) -> Grade:
        """The grade, which is `UNCERTAIN` whatever the reads agree on."""
        return Grade.UNCERTAIN


@dataclass(frozen=True, slots=True)
class NoCandidate:
    """A cell that no read gives a value, so it stays blank and takes no grade."""

    cell: PanelCell
    reads: CellReads


type Decision = Decided | Chosen | NoCandidate


def decide(
    cell: PanelCell,
    reads: CellReads,
    results_by_candidate: Mapping[Candidate, Sequence[Tried]],
    other_reports: Sequence[tuple[str, Decimal]],
    thresholds: Thresholds,
) -> Decided | NoCandidate:
    """Give a cell its value and the first grade that holds.

    Parameters
    ----------
    results_by_candidate : Mapping[Candidate, Sequence[Tried]]
        Every candidate of the cell at `thresholds`, each with what `try_candidates` gives, or
        with no result for a cell that is scored.
    other_reports : Sequence[tuple[str, Decimal]]
        The other editions that print the cell's figure, each with the value it prints.
    """
    weighed = [
        Weighed(
            candidate,
            tuple(tried),
            tuple(sorted({report for report, value in other_reports if value == candidate.value})),
            _votes_for(candidate.value, reads.votes),
        )
        for candidate, tried in results_by_candidate.items()
    ]
    if not weighed:
        return NoCandidate(cell, reads)
    ranked = sorted(weighed, key=_rank)
    asked = frozenset(reads.models) | _ASKED[thresholds.agreed_reads]
    proven = [ranked[place] for place in proven_alone([each.tried for each in ranked])]
    backed = [
        each
        for each in ranked
        if len(each.reports) >= thresholds.reports or asked <= each.candidate.given
    ]
    if len(proven) == 1:
        grade, first = Grade.PROVEN, proven[0]
    elif len(backed) == 1 and not backed[0].fails:
        first = backed[0]
        sure = len(first.reports) >= thresholds.reports or _has_consent(
            first.candidate.value, cell, reads, thresholds
        )
        grade = Grade.AGREED if sure else Grade.UNCERTAIN
    else:
        grade, first = Grade.UNCERTAIN, ranked[0]
    return Decided(cell, reads, grade, (first, *(each for each in ranked if each is not first)))


def start_from_reads(decision: Decided) -> Decided | None:
    """Return the decision as `UNCERTAIN` at the value that every model read of the cell gives.

    A cell that the rounds of a batch leave unsettled starts there, before the classifier's votes
    rank its candidates (clause 6 of section 16.6, decision 67). The candidates and their evidence
    stay, and the others keep their order.

    Returns
    -------
    Decided or None
        None when the reads give more than one value, or when one gives none or leaves a glyph open.
    """
    every = frozenset(decision.reads.models)
    for each in decision.ranked:
        if every <= each.candidate.given:
            others = (other for other in decision.ranked if other is not each)
            return replace(decision, grade=Grade.UNCERTAIN, ranked=(each, *others))
    return None


def _has_consent(value: Decimal, cell: PanelCell, reads: CellReads, thresholds: Thresholds) -> bool:
    """Return whether the classifier's best digits give a value that the reads agree on.

    A classifier with no read gives no consent. The numbers are compared, so 23.60 has the consent
    of 23.6.
    """
    if thresholds.agreed_reads is AgreedReads.MODELS_ALONE:
        return True
    best = _ink_glyphs(cell.seen, reads.votes, VOTERS)
    return value in _values(best, column_of(cell.name))


def _rank(each: Weighed) -> tuple[object, ...]:
    """Order the candidates of an uncertain cell, the first one first (shape 7 of the plan).

    The classifier comes before the models, which often read the 6 of a scan as an 8 and its 5 as
    a 6 (entry 167 of docs/deviations/step-08.md).
    """
    return (
        -sum(tried.result.outcome is Outcome.PASS for tried in each.tried),
        -len(each.reports),
        -each.votes,
        -sum(isinstance(source, ModelRun) for source in each.candidate.fits),
        Machine.SCAN not in each.candidate.given,
        each.candidate.value,
    )


def _votes_for(value: Decimal, votes: tuple[GlyphVotes, ...] | None) -> int:
    """Return the classifier's votes for a value's digits, added over the glyphs."""
    digits = digits_of(value)
    if votes is None or len(votes) != len(digits):
        return 0
    return sum(
        vote.count
        for digit, each in zip(digits, votes, strict=True)
        for vote in each.votes
        if vote.digit == digit
    )


def digits_of(value: Decimal) -> str:
    """Return the digits that a value prints, from the left, with no sign, comma or point."""
    return "".join(glyph for glyph in f"{value:f}" if glyph.isdigit())


def render_panel(
    decisions: Sequence[Decision],
    readings: Sequence[CellReading],
    stems: Mapping[Sha256, str],
    doubts: Mapping[CellName, str],
) -> str:
    """Write the record of each cell of a batch, as TOML.

    A decided cell gets a ``[[panel]]`` record. It takes the id of the null reading in `readings`
    that leaves the cell blank, or of the build's record of the cell of `is_read_again`, and
    replaces it. A cell with no candidate keeps that null reading, and gets one when it has none, so
    no cell of the batch is left with no record.

    Parameters
    ----------
    stems : Mapping[Sha256, str]
        The stem of each file's edition, as ``qcmr_2007_12_31``, which opens a new record's id.
    doubts : Mapping[CellName, str]
        Why a number that the scan read is in doubt, as `decide_batch` says it. It opens the reason
        of that cell's record.

    Raises
    ------
    ValueError
        When a record of `readings` already gives a cell its value and it is not one that
        `is_read_again` names, or when two records are of one cell.
    """
    blocks = []
    for own in decisions:
        name, cell = own.cell.name, own.cell
        held = [each for each in readings if record_reads(each, cell)]
        if len(held) > 1 or any(
            each.reading is not None and not is_read_again(name, each) for each in held
        ):
            named = ", ".join(each.id for each in held)
            raise ValueError(f"a cell to decide has {named}, and not one null reading at most")
        box = (cell.box.x0, cell.box.top, cell.box.x1, cell.box.bottom)
        lines = [
            f"id = {dumps(held[0].id if held else _new_id(name, stems[name.doc_sha256]))}",
            f"doc_sha256 = {dumps(name.doc_sha256)}",
            f"table = {dumps(name.table.partition('|')[0])}",
            f"page = {cell.page}",
            f"box = [{', '.join(f'{side:.2f}' for side in box)}]",
        ]
        match own:
            case Decided() | Chosen():
                others = [str(each) for each in own.others]
                reason = f"{doubts.get(name, '')} {write_reason(own)}".lstrip()
                lines = [
                    "[[panel]]",
                    *lines,
                    f"seen = {dumps(cell.seen)}",
                    f"reading = {dumps(str(own.value))}",
                    f"grade = {dumps(own.grade)}",
                    f"others = {dumps(others)}",
                    f"reason = {dumps(reason)}",
                ]
            case NoCandidate():
                if held:
                    continue
                reason = f"The panel rule finds no value that a read allows. {_told_reads(own)}"
                lines = [
                    "[[reading]]",
                    *lines,
                    'source = "ocr"',
                    f"seen = {dumps(cell.seen)}",
                    f"reason = {dumps(reason)}",
                ]
            case _:
                assert_never(own)
        blocks.append("\n".join(lines) + "\n")
    return "\n".join(blocks)


def _new_id(name: CellName, stem: str) -> str:
    """Name a record as the records files do, such as ``qcmr_2007_12_31_o2_art_museum_adopted``.

    A cash table's name says its grid, so the id leaves that part of the row key out. The section
    or department comes first, then the line and the metric, or the breakdown of a Table P-1 row,
    as the page prints them. A report of wage by industry prints one row in two windows, so the id
    names the window, as ``wage_industry_2023_12_31_quarter_education_pct_current``. The window of a
    fund statement is its fund and category, and a source is keyed by the words of its label, whose
    spaces become underscores.
    """
    table, *windows = name.table.split("|")
    of = [] if stem.startswith(table) else [_ID_TABLES.get(table, table.removeprefix("qcmr_"))]
    of += [window.partition("=")[2].removeprefix("phl_fund_") for window in windows]
    parts = {part: value for part, value in RowKey.parse(name.row_key).parts if part != "grid"}
    order = sorted(parts, key=lambda part: (part in {"breakdown", "line", "metric"}, part))
    row = [parts[part].removeprefix("phl_dept_") for part in order]
    return _NOT_IN_AN_ID.sub("_", "_".join((stem, *of, *row, name.column)))


def failing_blocks(decision: Decided) -> tuple[str, ...]:
    """Name each BLOCK result that fails with the cell's value, which holds the cell's edition."""
    return tuple(
        named(each.result)
        for each in decision.ranked[0].tried
        if each.result.severity is Severity.BLOCK and each.fails
    )


def write_reason(decision: Decided | Chosen) -> str:
    """Say in words why a cell has its value and its grade, from the decision alone (clause 7).

    It names each read as the read files hold it, and says so when no read of the value shows its
    decimal point. Of a cell that `decide` decided it then tells each candidate with every result
    that reads the cell and every other report that prints it. Of one that was chosen with its row
    it tells the combination.
    """
    match decision:
        case Decided():
            why = [_evidence_for(each) for each in decision.ranked]
        case Chosen():
            why = _told_choice(decision)
        case _:
            assert_never(decision)
    opening = f"The panel rule reads {decision.value} and grades it {decision.grade}."
    reads = [_told_reads(decision)]
    if _lacks_its_point(decision):
        reads.append(
            f"No read of {decision.value} shows its point, so the rule puts it before the last"
            " digit (decision 61)."
        )
    return " ".join((opening, *reads, *why))


def _lacks_its_point(decision: Decided | Chosen) -> bool:
    """Return whether a value has a decimal point that no read of the value shows.

    The classifier's read shows the point that OCR read. It is taken at `THRESHOLDS`, the setting
    that every record is written at.
    """
    column = column_of(decision.cell.name)
    every = glyphs_of(decision.cell, decision.reads, THRESHOLDS.ink).values()
    return "." in str(decision.value) and not any(
        "." in text and number_in(text, column) == decision.value
        for read in every
        for text in _texts(read)
    )


def _told_choice(decision: Chosen) -> list[str]:
    """Return the sentences on the open cells that were chosen together, and the failing results."""
    choice = decision.choice
    values = listed([f"{value} in {column}" for column, value in choice.values])
    return [
        f"The open cells of {choice.row} were chosen together: {values}.",
        "No other combination of values that the reads allow leaves as few failing results.",
        f"With the values that stood, {_told_failing(choice.before)}.",
        f"With these, {_told_failing(choice.after)}.",
        f"The other candidates of this cell: {listed([str(each) for each in decision.others])}.",
    ]


def _told_failing(results: Sequence[str]) -> str:
    return (
        f"{listed(results)} {'fails' if len(results) == 1 else 'fail'}" if results else "none fails"
    )


def _told_reads(decision: Decision) -> str:
    """Return the sentence that names each read of a cell as the read files hold it."""
    reads = decision.reads
    texts = [
        [text for run, text in sorted(reads.models.items()) if run.reader is reader]
        for reader in Reader
    ]
    by_model = [f"{reader} {listed(own)}" for reader, own in zip(Reader, texts, strict=True)]
    ink = "no read of the classifier"
    if reads.votes is not None:
        ink = f"the classifier's votes {render_votes(reads.votes)}"
    return f"The reads are {listed((*by_model, f'OCR {decision.cell.seen or "no word"}', ink))}."


def _evidence_for(each: Weighed) -> str:
    """Return the sentence on one candidate: its results, then the reports that print it."""
    results = [_told(tried) for tried in each.tried] or ["no sum reads the cell"]
    reports = [f"{report} prints it" for report in each.reports]
    return f"With {each.candidate.value}, {listed((*results, *reports))}."


def _told(tried: Tried) -> str:
    """Say which result this is and what it found, and whether an unsure cell sits beside."""
    result = tried.result
    beside = " beside an unsure cell" if tried.beside else ""
    return f"{named(result)} {_FOUND[result.outcome]}{beside}"


def named(result: Result) -> str:
    """Name a result by its check and the cell of its total."""
    return f"{result.key.check_id} of {result.total.row} in {result.total.column}"


def listed(parts: Sequence[str]) -> str:
    """Return parts as a list in words, with commas and a last "and", or nothing for no part."""
    return " and ".join(filter(None, (", ".join(parts[:-1]), *parts[-1:])))

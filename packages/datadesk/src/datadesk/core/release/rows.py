"""The release row: one published cell beside its column's description and its evidence.

`to_release_rows` writes each published cell of one checked table as a `ReleaseRow`, with what
a reader needs to open the page and see the number: the file, page, box, source, reading and
proof (design section 2.2). It also carries the column's description in the vocabulary, so a
reader filters on `kind`, `version` and `window` and never on a column name.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import (
    MAX_EMAX,
    MAX_PREC,
    MIN_EMIN,
    ROUND_HALF_EVEN,
    Context,
    Decimal,
    DivisionByZero,
    InvalidOperation,
    Overflow,
)
from enum import StrEnum
from typing import assert_never

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Reading, Text, Unreadable
from checkedtables.columns import Binding
from checkedtables.kinds import DashMeaning, SourceKind
from checkedtables.pipeline import CutPage, CutPages
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Row, RowKey, RowKind, Table
from checkedtables.words import Document, Word
from datadesk.core.domain import Period
from datadesk.core.measures import (
    Basis,
    Derived,
    MeasureSet,
    MeasureSpec,
    NotPublished,
    Scope,
    Stated,
    dated_as,
    measure_for,
    period_of,
)
from datadesk.core.periods import fiscal_year_of
from datadesk.core.records import label_printed, lane_box, words_of
from datadesk.core.release.proof import CellAt, CellProof, Proof, ProofMap
from datadesk.core.vocab import How, Kind, Quantity, Version, Window

DERIVED = "derived"
DERIVED_DEFINITION = (
    "A value the publisher computed from other values, as how and derived_from say."
)


class BoundBy(StrEnum):
    """What tied a cell's lane to its column, which arithmetic never proves.

    Attributes
    ----------
    CAPTION
        The lane's printed caption matched the column's spec.
    POSITION
        The lanes were bound by their order alone, on a page that a HEADER_ILLEGIBLE note names,
        or on one that prints no caption and goes on with the page before it (MCITY-Q61).
    DECLARED
        A `TablePages` record chose the pages.
    """

    CAPTION = "caption"
    POSITION = "position"
    DECLARED = "declared"


class EntityStatus(StrEnum):
    """Whether a row names a registry entity.

    Attributes
    ----------
    LINKED
        The row names a registry entity.
    UNKNOWN
        The registry has no entity for the row's label (design section 7.3).
    NONE
        The row names no entity, such as a total or a Civilian row.
    """

    LINKED = "linked"
    UNKNOWN = "unknown"
    NONE = "none"


@dataclass(frozen=True, slots=True)
class ReleaseRow:
    """One published cell, with its column's description, its page and its proof.

    Text that joins parts writes a ``name=value`` part as `RowKey` does and joins parts with
    ``|``, and joins a list of names with ``,``.

    Attributes
    ----------
    edition_id : str
        The edition, as `EditionKey.id` writes it: "qcmr:2024-06-30:none".
    table_instance : str
        The table's instance parts, as "fund=phl_fund_general". Empty for a table printed once.
    row_key : str
        The row's `RowKey`, as "breakdown=civilian|dept=phl_dept_police".
    label_printed : str
        The label's words as printed, marks kept and the line number dropped, so the two digits
        of a sideways page number that join a row are not in it (QPOS-Q10).
    marks : str
        The label's marks in print order, joined by a space, such as "(1)". Empty for none.
    caption_printed : str
        The caption the column prints on the table's first page.
    kind : str
        A `Kind` value, or `DERIVED` for a column the publisher computed from others.
    version : Version
        Which budget a budget column holds. NONE for every other column, a derived one included.
    window : Window
        The span of days the column covers. A derived column takes the window of the stated
        column that `dated_as` gives.
    quantity : Quantity or None
        What the column counts, when that is not what the table mainly counts.
    dims : str
        The column's slices, sorted, as "fund=phl_fund_general". Empty for none.
    how : How or None
        How a derived column was computed. None for a stated column.
    derived_from : str or None
        A derived column's operand columns in the order `how` reads them, as
        "adopted_total,actual_total". None for a stated column.
    value : Decimal or None
        The printed number times `scale`, and 0 for a dash that a `DashRule` or its column
        reads as zero. None for any other cell: another dash, an N/A or a spreadsheet's error
        (MCITY-Q59), a blank cell that a BLANK_CELL note names, or a cell that a null reading
        accepted.
    printed : str or None
        The cell's text, verbatim. None for a blank cell, and for a cell that OCR read no word in,
        whose `review_id` names its record.
    mark_meaning : str or None
        What a mark that holds no number means: "zero" or "no_value" for a dash, as
        `DashMeaning` spells it, and "not_applicable" for an N/A or a spreadsheet's error. None
        for a cell that prints no such mark.
    unit : str
        What `value` counts, such as "positions" or "USD".
    scale : Decimal
        What the printed number is multiplied by, such as 1000 for a column printed in
        thousands.
    value_year : int
        The year of the period's end: the City's fiscal year, which starts on July 1, for
        quarter (decision 25), fiscal_ytd and fiscal_year, and the calendar year otherwise.
    period_start, period_end : date
        The first and last day the column covers in this edition, both included.
    reading : Reading
        Whether the number or the mark was read from its words, from a reviewed reading, from a
        named reader's correction of what a scan's words print (decisions 36, 41 and 49), from an
        untested reading (decision 51), or from the panel rule, with the grade it gave (decision
        52).
    review_id : str or None
        The record that gave the number, a dash rule of zero included, or the reading that
        read a dash where OCR read no word or accepted the cell as null.
    page : int
        The 1-based page of the row in the publisher's file.
    box : str
        The box that holds the cell's words, as "x0,top,x1,bottom" in points to 0.01. For a
        blank cell, the box of its column's lane across its row's line.
    word_source : SourceKind
        Whether the words came from the PDF's text layer or from OCR.
    check_ids : str
        The checks with a PASS that reads the cell, sorted and joined.
    ack_ids : str
        The acknowledgments that cover a failure that reads the cell, sorted and joined.
    is_canonical : bool
        Whether this edition's row is the one `select_canonical` chose for its subject.

    Raises
    ------
    ValueError
        When `kind` is neither a `Kind` value nor `DERIVED`, or an optional text field is empty
        rather than None.
    """

    dataset: str
    edition_id: str
    doc_sha256: Sha256
    table: str
    table_instance: str
    row_key: str
    row_kind: RowKind
    label_printed: str
    marks: str
    entity_id: str | None
    entity_status: EntityStatus
    column: str
    caption_printed: str
    kind: str
    version: Version
    window: Window
    quantity: Quantity | None
    dims: str
    how: How | None
    derived_from: str | None
    value: Decimal | None
    printed: str | None
    mark_meaning: str | None
    unit: str
    scale: Decimal
    value_year: int
    period_start: date
    period_end: date
    basis: Basis
    reading: Reading
    review_id: str | None
    page: int
    box: str
    word_source: SourceKind
    proof: Proof
    bound_by: BoundBy
    check_ids: str
    ack_ids: str
    is_canonical: bool

    def __post_init__(self) -> None:
        """Refuse a kind outside `Kind` and `DERIVED`, and an optional text that is empty."""
        if self.kind not in (*Kind, DERIVED):
            raise ValueError(f"{self.kind} is not a kind of a release row")
        texts = {
            "entity_id": self.entity_id,
            "derived_from": self.derived_from,
            "printed": self.printed,
            "mark_meaning": self.mark_meaning,
            "review_id": self.review_id,
        }
        if empty := [name for name, text in texts.items() if text == ""]:
            raise ValueError(f"an optional text is None or not empty: {', '.join(empty)}")


@dataclass(frozen=True, slots=True)
class _Description:
    """A column's description as a release row writes it, with the days it covers."""

    kind: str
    version: Version
    window: Window
    quantity: Quantity | None
    dims: str
    how: How | None
    derived_from: str | None
    period: Period


def to_release_rows(
    dataset: str,
    scope: Scope,
    table: Table,
    cut: CutPages,
    doc: Document,
    measures: MeasureSet,
    proof: ProofMap,
    withheld: frozenset[tuple[RowKey, str]],
) -> tuple[ReleaseRow, ...]:
    """Write each published cell of one checked table as a release row.

    A heading row gives no row, since it holds no value (`RowKind.HEADING`), and nor does a
    column that the edition does not print, as the City's monthly statement prints no revised
    budget in most months. A cell gives no row when `withheld` names its row key and column
    (decision 23) or its column is `NotPublished`. An `Amount` gives its number. A dash and a
    not-applicable mark give a row with no number, their text and what it means, a blank cell a
    row with no number and no text, and a cell that a null reading accepted a row with no number
    and the text OCR read, each with proof UNCHECKED. A dash that means zero gives 0 and its
    proof (`_shown`). A derived column's row has the kind `DERIVED` and the version NONE, and
    takes its window, `value_year` and period from the stated column that `dated_as` gives. A
    row's `bound_by` is what bound the columns of its own page in the cut: POSITION on a page
    that a HEADER_ILLEGIBLE note named or that prints no caption, CAPTION on any other, a page
    with no drawn rule included. Every row has `is_canonical` False until `select_canonical`
    decides it.

    Parameters
    ----------
    scope : Scope
        The scope that `measures` was built for, whose edition the rows publish.
    cut : CutPages
        The cut the table was assembled from, whose pages say how each page was bound.
    doc : Document
        The words of the table's file, whose boxes the rows give.
    proof : ProofMap
        The proof of each cell of the edition, from `proof_of`.
    withheld : frozenset[tuple[RowKey, str]]
        The row key and column of each cell that the dataset parses and checks and never
        writes, in this edition.

    Raises
    ------
    ValueError
        When a cell to publish is text or an `Unreadable` that no reading accepted, whose row
        no step has given a shape yet, or `dated_as` refuses a derived column.
    KeyError
        When `proof` has no proof of an `Amount` or a dash of zero to publish, or `doc` has no
        word that a cell names.
    """
    words = words_of(doc, [table])
    bound_by = {page.number: _bound_by(page.binding) for page in cut.pages}
    rows: list[ReleaseRow] = []
    for row in table.rows:
        if row.kind is RowKind.HEADING:
            continue
        for column, cell in zip(table.columns, row.cells, strict=True):
            if not column.printed:
                continue
            spec = measure_for(measures, row.key, column.name)
            described = _described(spec, measures, row.key, scope)
            if (row.key, column.name) in withheld or described is None:
                continue
            place = f"{table.doc_sha256[:8]}:{table.id}:{row.key}:{column.name}"
            shown = _shown(cell, place, (table.id, row.key, column.name), proof, words, cut, row)
            rows.append(
                ReleaseRow(
                    dataset=dataset,
                    edition_id=scope.edition.id(),
                    doc_sha256=table.doc_sha256,
                    table=table.id.name,
                    table_instance=_joined(table.id.instance),
                    row_key=str(row.key),
                    row_kind=row.kind,
                    label_printed=label_printed(row.label),
                    marks=" ".join(row.label.marks),
                    entity_id=row.entity,
                    entity_status=EntityStatus.NONE if row.entity is None else EntityStatus.LINKED,
                    column=column.name,
                    caption_printed=column.caption,
                    kind=described.kind,
                    version=described.version,
                    window=described.window,
                    quantity=described.quantity,
                    dims=described.dims,
                    how=described.how,
                    derived_from=described.derived_from,
                    value=None if shown.printed is None else _scaled(shown.printed, spec.scale),
                    printed=shown.text,
                    mark_meaning=shown.mark_meaning,
                    unit=spec.unit,
                    scale=spec.scale,
                    value_year=_value_year(described.window, described.period),
                    period_start=described.period.start,
                    period_end=described.period.end,
                    basis=spec.basis,
                    reading=shown.reading,
                    review_id=shown.review_id,
                    page=row.page,
                    box=shown.box,
                    word_source=shown.source,
                    proof=shown.proof.proof,
                    bound_by=bound_by[row.page],
                    check_ids=",".join(shown.proof.check_ids),
                    ack_ids=",".join(shown.proof.ack_ids),
                    is_canonical=False,
                )
            )
    return tuple(rows)


@dataclass(frozen=True, slots=True)
class _Shown:
    """What a release row shows of one cell: its number, its words and its evidence."""

    printed: Decimal | None
    text: str | None
    reading: Reading
    review_id: str | None
    box: str
    source: SourceKind
    proof: CellProof
    mark_meaning: str | None = None


_UNPROVEN = CellProof(Proof.UNCHECKED, (), ())


def _shown(
    cell: Cell,
    place: str,
    at: CellAt,
    proof: ProofMap,
    words: dict[WordRef, Word],
    cut: CutPages,
    row: Row,
) -> _Shown:
    """Return what a row shows of a cell to publish, by the cell's kind.

    An `Amount` shows its number, its words' box and its proof. A `Dash` that means zero shows 0,
    the rule that says so and its proof, and any other `Dash` and a `NotApplicable` show no
    number and proof UNCHECKED, each with its text and what that means. A `Blank` cell, which a
    BLANK_CELL note let through the gate, shows no number and no text, the box of its lane
    and its row's line on its page, and proof UNCHECKED. An `Unreadable` cell that a null
    reading accepted shows no number, the text OCR read, the reading's id and proof
    UNCHECKED (shape 9 of docs/plans/step-07.md, answer 5). A cell that OCR read no word in
    (`unread_places`) shows no text either, and the id of its record, also where that record
    reads a dash.

    Raises
    ------
    ValueError
        For a `Text` or an `Unreadable` that no reading accepted, whose row no step has given a
        shape yet, and for a blank cell of a column that its page does not print.
    KeyError
        When `proof` has no proof of an `Amount` or a dash of zero, or `words` has no word that a
        cell names.
    """
    match cell:
        case Amount():
            box = _written(Box.around(words[ref].box for ref in cell.words))
            return _Shown(
                cell.printed,
                cell.text or None,
                cell.reading,
                cell.review_id,
                box,
                cell.source,
                proof[at],
            )
        case Dash():
            zero = cell.meaning is DashMeaning.ZERO
            return _Shown(
                Decimal(0) if zero else None,
                cell.text or None,
                Reading.DIRECT if cell.review_id is None else Reading.REVIEWED,
                cell.review_id or cell.rule_id,
                _written(Box.around(words[ref].box for ref in cell.words)),
                _page(cut, row.page).source,
                proof[at] if zero else _UNPROVEN,
                cell.meaning.value,
            )
        case NotApplicable():
            return _Shown(
                None,
                cell.text,
                Reading.DIRECT,
                None,
                _written(Box.around(words[ref].box for ref in cell.words)),
                _page(cut, row.page).source,
                _UNPROVEN,
                "not_applicable",
            )
        case Blank():
            page = _page(cut, row.page)
            lane = lane_box(page, row, at[2])
            if lane is None:
                raise ValueError(f"{place} is blank in a column that its page does not print")
            return _Shown(
                None,
                None,
                Reading.DIRECT,
                None,
                _written(lane),
                page.source,
                _UNPROVEN,
            )
        case Unreadable(accepted_by=str() as review):
            box = _written(Box.around(words[ref].box for ref in cell.words))
            source = _page(cut, row.page).source
            return _Shown(None, cell.text or None, Reading.REVIEWED, review, box, source, _UNPROVEN)
        case Unreadable() | Text():
            raise ValueError(f"{place} is a {type(cell).__name__}, which has no row yet")
        case _:
            assert_never(cell)


def _page(cut: CutPages, number: int) -> CutPage:
    """Return the cut page of a row's page number."""
    (page,) = [page for page in cut.pages if page.number == number]
    return page


def _bound_by(binding: Binding) -> BoundBy:
    """Return what bound a page's columns: a binding by caption records each caption it read.

    `bind_by_position` records no caption, and `bind_columns` records one for each column it
    binds, of which an era has at least one required.
    """
    return BoundBy.CAPTION if binding.captions else BoundBy.POSITION


def _described(
    spec: MeasureSpec, measures: MeasureSet, row: RowKey, scope: Scope
) -> _Description | None:
    """Describe a column for a release row, or return None for a `NotPublished` one.

    A derived column takes the window and period of the stated column that `dated_as` gives.

    Raises
    ------
    ValueError
        When `dated_as` refuses a derived column.
    """
    match spec.meaning:
        case Stated() as stated:
            return _Description(
                kind=stated.kind,
                version=stated.version,
                window=stated.window,
                quantity=stated.quantity,
                dims=_joined(sorted(stated.dims)),
                how=None,
                derived_from=None,
                period=period_of(stated, scope),
            )
        case Derived(how=how, of=of, dims=dims):
            dating = dated_as(measures, row, spec.column)
            return _Description(
                kind=DERIVED,
                version=Version.NONE,
                window=dating.window,
                quantity=None,
                dims=_joined(sorted(dims)),
                how=how,
                derived_from=",".join(of),
                period=period_of(dating, scope),
            )
        case NotPublished():
            return None
        case _:
            assert_never(spec.meaning)


def _joined(parts: Iterable[tuple[str, str]]) -> str:
    """Write ``name=value`` parts in the order given, joined by ``|`` as a row key joins them."""
    return "|".join(f"{name}={value}" for name, value in parts)


def _scaled(printed: Decimal, scale: Decimal) -> Decimal:
    """Multiply a printed number by its column's scale, whatever the caller's context.

    The context sets every field, so none comes from the caller's context or from
    `DefaultContext`.
    """
    context = Context(
        prec=MAX_PREC,
        rounding=ROUND_HALF_EVEN,
        Emin=MIN_EMIN,
        Emax=MAX_EMAX,
        capitals=1,
        clamp=0,
        flags=[],
        traps=[InvalidOperation, DivisionByZero, Overflow],
    )
    return context.multiply(printed, scale)


def _value_year(window: Window, period: Period) -> int:
    """Return the year of a period's end, fiscal for a quarter and the fiscal windows."""
    match window:
        case Window.QUARTER | Window.FISCAL_YTD | Window.FISCAL_YEAR:
            return fiscal_year_of(period.end)
        case Window.MONTH | Window.CALENDAR_YTD | Window.CALENDAR_YEAR | Window.TAX_YEAR:
            return period.end.year
        case _:
            assert_never(window)


def _written(box: Box) -> str:
    """Write a box as "x0,top,x1,bottom" in points to 0.01."""
    return f"{box.x0:.2f},{box.top:.2f},{box.x1:.2f},{box.bottom:.2f}"

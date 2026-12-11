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
from checkedtables.kinds import SourceKind
from checkedtables.labels import Label
from checkedtables.pipeline import CutPages
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import RowKey, RowKind, Table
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
from datadesk.core.release.proof import Proof, ProofMap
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
        A HEADER_ILLEGIBLE note bound the lanes by their order alone.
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
        The printed number times `scale`. None unless the cell is an `Amount`.
    printed : str or None
        The cell's text, verbatim.
    mark_meaning : str or None
        What a mark that holds no number means: "zero", "no_value" or "not_applicable".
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
        Whether the number was read from its words or from a reviewed reading.
    review_id : str or None
        The reviewed reading that gave the number.
    page : int
        The 1-based page of the row in the publisher's file.
    box : str
        The box that holds the cell's words, as "x0,top,x1,bottom" in points to 0.01.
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

    A cell gives no row when `withheld` names its row key and column (decision 23) or its
    column is `NotPublished`. A derived column's row has the kind `DERIVED` and the version
    NONE, and takes its window, `value_year` and period from the stated column that `dated_as`
    gives. A row's `bound_by` is what bound the columns of its own page in the cut: POSITION
    on a page that a HEADER_ILLEGIBLE note named, CAPTION on any other, a page with no drawn
    rule included. Every row has `is_canonical` False until `select_canonical` decides it.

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
        When a cell to publish is not an `Amount`, whose row no step has given a shape yet, or
        `dated_as` refuses a derived column.
    KeyError
        When `proof` has no proof of a cell to publish, or `doc` has no word that a cell names.
    """
    words = {word.ref: word for page in doc.pages for word in page.words}
    bound_by = {page.number: _bound_by(page.binding) for page in cut.pages}
    rows: list[ReleaseRow] = []
    for row in table.rows:
        for column, cell in zip(table.columns, row.cells, strict=True):
            spec = measure_for(measures, row.key, column.name)
            described = _described(spec, measures, row.key, scope)
            if (row.key, column.name) in withheld or described is None:
                continue
            amount = _amount(cell, f"{table.doc_sha256[:8]}:{table.id}:{row.key}:{column.name}")
            proven = proof[(table.id, row.key, column.name)]
            rows.append(
                ReleaseRow(
                    dataset=dataset,
                    edition_id=scope.edition.id(),
                    doc_sha256=table.doc_sha256,
                    table=table.id.name,
                    table_instance=_joined(table.id.instance),
                    row_key=str(row.key),
                    row_kind=row.kind,
                    label_printed=_without_line_no(row.label),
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
                    value=_scaled(amount.printed, spec.scale),
                    printed=amount.text,
                    mark_meaning=None,
                    unit=spec.unit,
                    scale=spec.scale,
                    value_year=_value_year(described.window, described.period),
                    period_start=described.period.start,
                    period_end=described.period.end,
                    basis=spec.basis,
                    reading=amount.reading,
                    review_id=amount.review_id,
                    page=row.page,
                    box=_box(words, amount.words),
                    word_source=amount.source,
                    proof=proven.proof,
                    bound_by=bound_by[row.page],
                    check_ids=",".join(proven.check_ids),
                    ack_ids=",".join(proven.ack_ids),
                    is_canonical=False,
                )
            )
    return tuple(rows)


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


def _amount(cell: Cell, place: str) -> Amount:
    """Return a cell to publish as the `Amount` it must be.

    Raises
    ------
    ValueError
        For any other cell. Every cell of step 6 is an `Amount` (fact 2 of the step 6 plan), so
        the step that first publishes another kind gives its row a shape.
    """
    match cell:
        case Amount():
            return cell
        case Blank() | Dash() | NotApplicable() | Unreadable() | Text():
            raise ValueError(f"{place} is a {type(cell).__name__}, and only an Amount has a row")
        case _:
            assert_never(cell)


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


def _without_line_no(label: Label) -> str:
    """Return the label's printed words without the line number that leads them."""
    if label.line_no is None:
        return label.printed
    return label.printed.removeprefix(label.line_no).lstrip(" ")


def _value_year(window: Window, period: Period) -> int:
    """Return the year of a period's end, fiscal for a quarter and the fiscal windows."""
    match window:
        case Window.QUARTER | Window.FISCAL_YTD | Window.FISCAL_YEAR:
            return fiscal_year_of(period.end)
        case Window.MONTH | Window.CALENDAR_YTD | Window.CALENDAR_YEAR | Window.TAX_YEAR:
            return period.end.year
        case _:
            assert_never(window)


def _box(words: dict[WordRef, Word], refs: Iterable[WordRef]) -> str:
    """Return the box around the words of `refs`, as "x0,top,x1,bottom" in points to 0.01."""
    box = Box.around(words[ref].box for ref in refs)
    return f"{box.x0:.2f},{box.top:.2f},{box.x1:.2f},{box.bottom:.2f}"

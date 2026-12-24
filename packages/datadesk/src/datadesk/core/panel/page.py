"""The page that tells what the panel rule gave a batch, and what became of its editions.

`batch_page` writes ``batch_2.md`` (shape 7 of docs/plans/panel-fy2008.md), and code counts each
number on it. The owner reads it once the batch has landed, in place of any digit.
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import assert_never

from checkedtables.cells import Amount, Reading, Unreadable
from checkedtables.checks.engine import Operand, Outcome, Result
from checkedtables.table import Severity
from datadesk.core.checks.run import CheckedEdition, cells_read, uncertain_cells
from datadesk.core.panel.cells import PANEL_READINGS, BatchCell, scanned_cells
from datadesk.core.panel.reads import MODELS, Batch, Call, CellName
from datadesk.core.panel.rule import named
from datadesk.core.panel.score import markdown_table
from datadesk.core.panel.sums import CitysOwn, Holds, OpenSum, ReadsUncertain, SumCheck

_OF_THE_SUMS = (
    "The residual is the printed result of the sum less what its parts give now. The check is one"
    " more read, by one model, of each number of these sums that had no record, and it changed no"
    " value. Held is what the edition gave for the number then. The panel has read each number that"
    " the check read otherwise, and the panel rule alone can change one."
)


@dataclass(frozen=True, slots=True)
class OtherFigure:
    """One line of ``other_figures.tsv``: a figure that another report prints otherwise.

    `value` is what the edition holds, and `others` gives each other edition that prints the figure
    in sure words with its number, one that agrees too.
    """

    cell: CellName
    value: Decimal
    others: tuple[tuple[str, Decimal], ...]


@dataclass(frozen=True, slots=True)
class PageEdition:
    """An edition of the page, as the checkout's records and acknowledgments leave it.

    Attributes
    ----------
    rows : int
        How many rows the release adds for it, which is none while its gate does not pass.
    others : Mapping[str, tuple[str, ...]]
        The other candidates of each panel record, by its id.
    sums : tuple[OpenSum, ...]
        What `open_sums` says of each failure that no acknowledgment covers.
    """

    checked: CheckedEdition
    rows: int
    others: Mapping[str, tuple[str, ...]]
    sums: tuple[OpenSum, ...]


def other_figures(
    edition: CheckedEdition, reports: Mapping[CellName, tuple[tuple[str, Decimal], ...]]
) -> tuple[OtherFigure, ...]:
    """Return each number of an edition of which some report of `reports` prints another.

    `reports` is what `other_reports` gives. The list is the witness that each row and each column
    has its own name, since two that are swapped give figures that no other report prints.
    """
    return tuple(
        OtherFigure(shown.name, cell.printed, others)
        for cell, shown in scanned_cells(edition).values()
        if isinstance(cell, Amount)
        and (others := reports.get(shown.name, ()))
        and {value for _, value in others} != {cell.printed}
    )


def batch_page(
    editions: Sequence[PageEdition],
    cells: Sequence[BatchCell],
    batches: Sequence[Batch],
    calls: Sequence[Call],
    checks: Mapping[CellName, SumCheck],
    figures: Sequence[OtherFigure],
) -> str:
    """Write the page of a batch from its editions, its cells and the lines of three files.

    `cells` holds the batch and its second pass, and `batches` the calls that asked a reader for
    them. `calls` holds the lines of ``runs.tsv``, `checks` those of ``sum_checks.tsv`` and
    `figures` those of ``other_figures.tsv``.
    """
    names = frozenset(each.cell.name for each in cells)
    grades = ("Proven", "Agreed", "Uncertain", "No value", "As the scan gave it")
    header = ("Table", "Edition", *grades, "Rows the release adds")
    parts = [
        "# The second batch of the panel",
        "3 models and a digit classifier each read an image of every cell of the batch, and the"
        f" panel rule picked its value from those reads and graded it. {_size(cells)} `datadesk"
        " panel page` counted every number here from the files of `docs/evidence/panel/`, the"
        " records and the checks.",
        *_stand_ins(batches, calls),
        markdown_table(header, [_counts(each, names) for each in editions]),
        "A cell counted as the scan gave it is a number that a failing sum or another report put in"
        " question, or that such a number proved, and that the rule did not take.",
    ]
    for each in editions:
        parts += _sections(each, checks, figures)
    return "\n\n".join(parts) + "\n"


def _size(cells: Sequence[BatchCell]) -> str:
    """Say how many cells the batch holds, and how many of them its second pass added."""
    first = min((each.batch for each in cells), default=0)
    added = sum(each.batch > first for each in cells)
    told = f"It holds {len(cells)} cells."
    if not added:
        return told
    return (
        f"{told} {added} of them came in after the check of the sums below, and all were decided"
        " together."
    )


def _stand_ins(batches: Sequence[Batch], calls: Sequence[Call]) -> list[str]:
    """Name each call of `batches` that another model than the reader's own answered."""
    asked = {(each.run, each.number): len(each.cells) for each in batches}
    return [
        f"`{call.model}` answered call {call.batch} of run {call.run} in place of"
        f" `{MODELS[call.reader]}`. It read {asked[call.run, call.batch]} cells."
        for call in calls
        if (call.run, call.batch) in asked and call.model != MODELS[call.reader]
    ]


def _counts(own: PageEdition, names: frozenset[CellName]) -> tuple[object, ...]:
    """Return an edition's line of the first table, from its cells of the batch as they stand."""
    found = [cell for cell, shown in scanned_cells(own.checked).values() if shown.name in names]
    how = Counter(cell.reading for cell in found if isinstance(cell, Amount))
    graded = [how[reading] for reading in PANEL_READINGS.values()]
    return (
        *_edition(own.checked),
        *graded,
        sum(isinstance(cell, Unreadable) for cell in found),
        how.total() - sum(graded),
        f"{own.rows:,}",
    )


def _edition(checked: CheckedEdition) -> tuple[str, str]:
    return f"`{checked.dataset}`", f"`{checked.version.edition.id()}`"


def _sections(
    own: PageEdition, checks: Mapping[CellName, SumCheck], figures: Sequence[OtherFigure]
) -> list[str]:
    """Return what the page says of one edition: its gate, and then three lists."""
    scanned = scanned_cells(own.checked).values()
    pages = {shown.name: shown.page for _, shown in scanned}
    uncertain = [
        (*_place(shown.name), shown.page, f"{cell.printed:,}", _joined(own.others[cell.review_id]))
        for cell, shown in scanned
        if isinstance(cell, Amount)
        and cell.reading is Reading.PANEL_UNCERTAIN
        and cell.review_id is not None
    ]
    sums = _sums(own, {name: each for name, each in checks.items() if name in pages})
    printed = [
        (
            *_place(each.cell),
            pages[each.cell],
            f"{each.value:,}",
            _joined(map(_report, each.others)),
        )
        for each in figures
        if each.cell in pages
    ]
    gate = "Its gate does not pass, so the release adds no row of it."
    if own.checked.gate.passed:
        gate = f"Its gate passes, so the release adds its {own.rows:,} rows."
    elif findings := own.checked.gate.findings:
        gate += f" Its open findings: {_joined(sorted({f'`{each.code}`' for each in findings}))}."
    cell = ("Row", "Column", "Page", "Value")
    asked = ("Check", "Row", "Column", "Page", "Residual", "What the check read", "What was done")
    return [
        f"## {' of '.join(_edition(own.checked))}",
        gate,
        "### The uncertain cells",
        markdown_table((*cell, "Other candidates, in the rule's order"), uncertain)
        if uncertain
        else "There is none.",
        "### The sums that failed once the batch had its records",
        *([_OF_THE_SUMS, markdown_table(asked, sums)] if sums else ["There is none."]),
        "### The figures that another report prints otherwise",
        markdown_table((*cell, "Other reports"), printed) if printed else "There is none.",
    ]


def _sums(own: PageEdition, checks: Mapping[CellName, SumCheck]) -> list[tuple[object, ...]]:
    """Return a line for each sum that the check was asked about, that is open or has a record.

    The check is shown no cell with a record, so it was asked about no sum whose every operand has
    one.
    """
    asked = {name for each in checks.values() for name in each.sums}
    fates = {each.failure.key: each for each in own.sums}
    uncertain = uncertain_cells(own.checked)
    acks = {
        result.key: f"named in the release as `{ack}`, since it reads an uncertain cell"
        if uncertain & cells_read(result)
        else f"acknowledged as `{ack}`"
        for result, ack in own.checked.gate.covered
    }
    return [
        (
            f"`{result.key.check_id}`",
            *_place(_name(result, result.total)),
            result.total.page,
            "none" if result.residual is None else f"{result.residual:,}",
            _read(result, checks),
            _done(result, fates.get(result.key), acks.get(result.key)),
        )
        for result in own.checked.report.results
        if result.severity is Severity.BLOCK
        and (named(result) in asked or result.key in fates or result.key in acks)
    ]


def _name(result: Result, operand: Operand) -> CellName:
    sha = result.key.doc_sha256
    return CellName(sha, str(operand.table), str(operand.row), operand.column)


def _read(result: Result, checks: Mapping[CellName, SumCheck]) -> str:
    """Say how many numbers of a sum the check read as held, and what it read for each other."""
    names = [_name(result, each) for each in (result.total, *result.parts)]
    own = [checks[name] for name in names if name in checks]
    others = [
        f"{', '.join(_place(each.cell))}: held {each.held:,}, read {_plain(each.read)}"
        for each in own
        if not each.as_held
    ]
    if not own:
        return f"none of its {len(names)} numbers"
    counts = f"{len(own)} of its {len(names)} numbers, {len(own) - len(others)} as held"
    return ". ".join((counts, *others))


def _done(result: Result, fate: OpenSum | None, covered: str | None) -> str:
    """Say what became of a sum that failed, in words. `covered` says it of one with a record."""
    match fate:
        case Holds(why=why):
            return f"holds the edition, since {_plain(why)}"
        case CitysOwn():
            return "may take an acknowledgment"
        case ReadsUncertain():
            return "may take a record that names it, since it reads an uncertain cell"
        case None if covered is not None:
            return covered
        case None:
            return "it passes now" if result.outcome is Outcome.PASS else "it lacks a value now"
        case _:
            assert_never(fate)


def _place(name: CellName) -> tuple[str, str]:
    return f"`{_plain(name.row_key)}`", f"`{name.column}`"


def _report(each: tuple[str, Decimal]) -> str:
    return f"`{each[0]}` {each[1]:,}"


def _joined(parts: Iterable[str]) -> str:
    return ", ".join(parts) or "none"


def _plain(text: str) -> str:
    """Return text that a cell of a table can hold, where a bar would end the cell."""
    return text.replace("|", ", ")

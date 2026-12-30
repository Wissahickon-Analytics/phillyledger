"""The page that tells what the panel rule gave a batch, and what became of its editions.

`batch_page` writes ``batch_2.md`` (shape 7 of docs/plans/panel-fy2008.md) and the page of each
later piece, and code counts each number on it. The owner reads it once the batch has landed, in
place of any digit.
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from typing import assert_never

from checkedtables.cells import Amount, Cell, Reading, Unreadable
from checkedtables.checks.engine import Operand, Outcome, Result
from checkedtables.table import Severity
from datadesk.core.checks.run import CheckedEdition, cells_read, uncertain_cells
from datadesk.core.panel.cells import PANEL_READINGS, BatchCell, scanned_cells
from datadesk.core.panel.reads import MODELS, Batch, Call, CellName, Reader
from datadesk.core.panel.rule import named
from datadesk.core.panel.score import markdown_table
from datadesk.core.panel.sums import CitysOwn, Holds, OpenSum, ReadsUncertain, SumCheck

_RESIDUAL = "The residual is the printed result of the sum less what its parts give now."
_OF_THE_SUMS = (
    f"{_RESIDUAL} The check is one"
    " more read, by one model, of each number of these sums that had no record, and it changed no"
    " value. Held is what the edition gave for the number then. The panel has read each number that"
    " the check read otherwise, and the panel rule alone can change one."
)
_WITH_NO_CHECK = (
    f"{_RESIDUAL} No model checked these sums beside the values that they held. `datadesk panel"
    " sums` takes one as the City's own only when it reads no cell with a panel record and both"
    f" blind reads of `{MODELS[Reader.ASTRA]}` gave each of its numbers as held, or both of each of"
    " the other two models and OCR did."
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
    first = min((each.batch for each in cells), default=0)
    parts = [
        "# The second batch of the panel" if first == 2 else f"# Batch {first} of the panel",
        "3 models and a digit classifier each read an image of every cell of the batch, and the"
        f" panel rule picked its value from those reads and graded it. {_size(cells, checks)}"
        " `datadesk panel page` counted every number here from the files of `docs/evidence/panel/`,"
        " the records and the checks.",
        *_stand_ins(batches, calls),
        markdown_table(header, [line for each in editions for line in _counts(each, names)]),
        "A cell counted as the scan gave it is a number that a failing sum or another report put in"
        " question, or that such a number proved, and that the rule did not take.",
        *(line for each in editions for line in _corrected(each, names)),
    ]
    for each in editions:
        parts += _sections(each, cells, checks, figures)
    return "\n\n".join(parts) + "\n"


def _size(cells: Sequence[BatchCell], checks: Mapping[CellName, SumCheck]) -> str:
    """Say how many cells the batch holds, and how many of them its second pass added."""
    first = min((each.batch for each in cells), default=0)
    added = [each.cell.name for each in cells if each.batch > first]
    told = f"It holds {len(cells)} cells."
    if not added:
        return told
    how = "are its second pass"
    if any(name in checks for name in added):
        how = "came in after the check of the sums below"
    return f"{told} {len(added)} of them {how}, and all were decided together."


def _stand_ins(batches: Sequence[Batch], calls: Sequence[Call]) -> list[str]:
    """Name each call of `batches` that another model than the reader's own answered."""
    asked = {(each.run, each.number): len(each.cells) for each in batches}
    return [
        f"`{call.model}` answered call {call.batch} of run {call.run} in place of"
        f" `{MODELS[call.reader]}`. It read {asked[call.run, call.batch]} cells."
        for call in calls
        if (call.run, call.batch) in asked and call.model != MODELS[call.reader]
    ]


def _counts(own: PageEdition, names: frozenset[CellName]) -> list[tuple[object, ...]]:
    """Return an edition's line of the first table, from its cells of the batch as they stand.

    One with rows that OCR read in part gets a second line, of their cells alone.
    """
    found = _of_the_batch(own, names)
    dataset, edition = _edition(own.checked)
    lines: list[tuple[object, ...]] = [
        (dataset, edition, *_graded(found.values()), f"{own.rows:,}")
    ]
    if in_part := _in_part(found):
        which = f"{edition}, its {len(in_part)} rows that OCR read in part"
        of_them = [cell for name, cell in found.items() if name.row_key in in_part]
        lines.append((dataset, which, *_graded(of_them), ""))
    return lines


def _corrected(own: PageEdition, names: frozenset[CellName]) -> list[str]:
    """Name each cell of the batch that a person has corrected, which no column counts."""
    dataset, edition = _edition(own.checked)
    return [
        f"A person corrected `{name.column}` of `{_plain(name.row_key)}` in {dataset} of {edition},"
        f" so it has no grade and is in no count here. OCR read {cell.text}, and the page prints"
        f" {cell.printed}."
        for name, cell in _of_the_batch(own, names).items()
        if isinstance(cell, Amount) and cell.reading is Reading.CORRECTED
    ]


def _graded(cells: Iterable[Cell]) -> tuple[int, ...]:
    """Count some cells by grade, then those with no value and those as the scan gave them.

    A cell that a person corrected is in no count, and `_corrected` names it.
    """
    found = tuple(cells)
    how = Counter(cell.reading for cell in found if isinstance(cell, Amount))
    graded = [how[reading] for reading in PANEL_READINGS.values()]
    blank = sum(isinstance(cell, Unreadable) for cell in found)
    return (*graded, blank, how.total() - sum(graded) - how[Reading.CORRECTED])


def _in_part(cells: Mapping[CellName, Cell]) -> frozenset[str]:
    """Return the key of each row with a cell that OCR read no word in, which is the rule's."""
    return frozenset(name.row_key for name, cell in cells.items() if _no_word(cell))


def _no_word(cell: Cell) -> bool:
    return isinstance(cell, Amount | Unreadable) and not cell.text


def _of_the_batch(own: PageEdition, names: frozenset[CellName]) -> dict[CellName, Cell]:
    return {
        shown.name: cell
        for cell, shown in scanned_cells(own.checked).values()
        if shown.name in names
    }


def _told_in_part(own: PageEdition, cells: Sequence[BatchCell]) -> list[str]:
    """Return what the page says of the rows that OCR read in part, which is nothing for none.

    No scored cell is one of theirs. The figures that other reports print are the one measure of
    what the readers saw there.
    """
    reports = {each.cell.name: [value for _, value in each.other_reports] for each in cells}
    found = _of_the_batch(own, frozenset(reports))
    in_part = _in_part(found)
    if not in_part:
        return []
    printed = [
        (_candidates(cell, own.others), reports[name])
        for name, cell in found.items()
        if name.row_key in in_part and reports[name]
    ]
    among = sum(any(value in figures for value in values) for values, figures in printed)
    taken = sum(any(value in figures for value in values[:1]) for values, figures in printed)
    return [
        "### The rows that OCR read in part",
        f"OCR read no word in {sum(map(_no_word, found.values()))} cells of these {len(in_part)}"
        " rows, and no test measures a number that the panel read in one:"
        f" {_joined(f'`{_plain(row)}`' for row in sorted(in_part))}.",
        f"Another report prints the figure of {len(printed)} cells of these rows. {among} of the"
        f" {len(printed)} have it among their candidates, and {taken} take it.",
    ]


def _candidates(cell: Cell, others: Mapping[str, tuple[str, ...]]) -> tuple[Decimal, ...]:
    """Return the value of a cell and then its other candidates, or nothing for no value."""
    if not isinstance(cell, Amount):
        return ()
    return (cell.printed, *map(Decimal, others.get(cell.review_id or "", ())))


def _edition(checked: CheckedEdition) -> tuple[str, str]:
    return f"`{checked.dataset}`", f"`{checked.version.edition.id()}`"


def _sections(
    own: PageEdition,
    cells: Sequence[BatchCell],
    checks: Mapping[CellName, SumCheck],
    figures: Sequence[OtherFigure],
) -> list[str]:
    """Return what the page says of one edition: its gate, and then its lists."""
    scanned = scanned_cells(own.checked).values()
    pages = {shown.name: shown.page for _, shown in scanned}
    uncertain = [
        (*_place(shown.name), shown.page, f"{cell.printed:,}", _joined(own.others[cell.review_id]))
        for cell, shown in scanned
        if isinstance(cell, Amount)
        and cell.reading is Reading.PANEL_UNCERTAIN
        and cell.review_id is not None
    ]
    asked = {name: each for name, each in checks.items() if name in pages}
    sums = _sums(own, asked)
    found = _of_the_batch(own, frozenset(each.cell.name for each in cells))
    blank = [(*_place(n), pages[n]) for n, cell in found.items() if isinstance(cell, Unreadable)]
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
    header = ("Check", "Row", "Column", "Page", "Residual", "What the check read", "What was done")
    told = _OF_THE_SUMS if asked else _WITH_NO_CHECK
    no_value = ["### The cells with no value", markdown_table(cell[:3], blank)] if blank else []
    return [
        f"## {' of '.join(_edition(own.checked))}",
        gate,
        *_told_in_part(own, cells),
        *no_value,
        "### The uncertain cells",
        markdown_table((*cell, "Other candidates, in the rule's order"), uncertain)
        if uncertain
        else "There is none.",
        "### The sums that failed once the batch had its records",
        *([told, markdown_table(header, sums)] if sums else ["There is none."]),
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

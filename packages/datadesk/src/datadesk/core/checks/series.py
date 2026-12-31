"""Checks across editions: two editions that print one fact should print one value.

The first relation, `same_subject_agrees`, groups the printed cells of a dataset's editions by
the `series_of` their table, row key and `Subject`, which leaves the window out, so a year-end
actual meets the next year's prior-year column (design section 6.4). Each later edition's cell is
compared with the cell of the earliest edition that prints the subject. Comparing each edition
with the one before it would hide a restatement that later editions repeat: on Table P-1 it gives
4 of the 16 known differences, where the earliest edition gives all 16.

Only facts that do not move are compared: actuals, and the adopted and proposed budgets. A
projection, a target or a revised budget is restated by each edition on purpose, so comparing
one would report thousands of expected revisions (step 8, S8-E). A derived column has no
subject and is never compared.

The second, `month_is_the_change_in_the_year_to_date`, holds a monthly statement's month to its
year to date less that of the month before (MCITY A13). A June close prints the year to date
before and after accruals, and its month is held to the one before. July starts a year, so its own
table holds it (A14).

Every result is WARN (decision 2), and no edition's report holds
one, so a difference stops no gate and enters no release file. Both printed values stay as they
are.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta

from checkedtables.cells import Amount, Cell
from checkedtables.checks.dsl import EXACT, CellsEqual, CheckSet, FileCellSel, Tolerance
from checkedtables.checks.engine import Result, evaluate
from checkedtables.table import Row, RowKey, Severity, Table, TableId
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.domain import DocumentVersion
from datadesk.core.measures import Subject, measure_for, scope_for, subject_of
from datadesk.core.records import EditionNote
from datadesk.core.tables.catalog import entry, series_of
from datadesk.core.vocab import Kind, Version

RELATION = "same_subject_agrees"
MONTH_CHANGE = "month_is_the_change_in_the_year_to_date"
_YEAR_TO_DATE = ("fytd_pre_accrual", "fytd")
_FIXED_BUDGETS = frozenset({Version.ADOPTED, Version.PROPOSED})


@dataclass(frozen=True, slots=True)
class Comparison:
    """One cell of a later edition compared with what an earlier edition prints.

    Attributes
    ----------
    subject : Subject
        What the later cell is about. Under `same_subject_agrees` the earlier cell is about it too.
    earlier : DocumentVersion
        The earliest edition that prints the subject, or the month before. Its cell is the first
        part.
    later : DocumentVersion
        The later edition, whose file keys the result. Its cell is the total. Its month is the
        second part of a change in the year to date.
    result : Result
        What the engine found, WARN, with the later value less its parts as residual.
    """

    subject: Subject
    earlier: DocumentVersion
    later: DocumentVersion
    result: Result


@dataclass(frozen=True, slots=True)
class SeriesReport:
    """The comparisons across the editions of one dataset.

    Attributes
    ----------
    dataset : str
        The release dataset.
    comparisons : tuple[Comparison, ...]
        Every comparison, sorted by its result's key. A FAIL is a difference between two
        editions' printed values.
    """

    dataset: str
    comparisons: tuple[Comparison, ...]


@dataclass(frozen=True, slots=True)
class _Pair:
    """A check of one later cell against an earlier edition's cell, with its two tables."""

    subject: Subject
    earlier: DocumentVersion
    later: DocumentVersion
    tables: tuple[Table, Table]
    check: CellsEqual


def cross_edition_checks(
    dataset: str,
    tables: Sequence[tuple[DocumentVersion, Table]],
    notes: Sequence[EditionNote],
) -> CheckSet:
    """Declare the two relations for each cell that an earlier edition prints a part of.

    Each check is a `CellsEqual` at WARN of `FileCellSel` cells. `same_subject_agrees` has the later
    edition's cell on the left and the earliest edition's on the right. The change in the year to
    date has the later year to date on the left, and that of the month before and the later month
    on the right, for each row that prints all three. Each allows the rounding of the later
    table's own declared sums, so a cash balance printed to three decimals agrees with the same
    balance printed to one (fact 9). Only an `Amount` of a printed column is compared, since a
    blank or unreadable cell prints no value to agree with. Two cells of one file are never
    compared.

    Parameters
    ----------
    tables : Sequence[tuple[DocumentVersion, Table]]
        The parsed tables of the dataset's editions, each with its file.
    notes : Sequence[EditionNote]
        The records' notes, whose CUTOFF notes date the cash months (`scope_for`).

    Raises
    ------
    ValueError
        When a table is not one of the dataset's.
    """
    return CheckSet(dataset, tuple(pair.check for pair in _pairs(dataset, tables, notes)), EXACT)


def compare_editions(
    checked: Sequence[CheckedEdition], notes: Sequence[EditionNote]
) -> tuple[SeriesReport, ...]:
    """Evaluate the checks `cross_edition_checks` declares on each dataset's parsed tables.

    It reads the checked editions and changes none: their reports, gates and release files stay
    as `check_all` gave them.

    Returns
    -------
    tuple[SeriesReport, ...]
        One report for each dataset of `checked`, sorted by dataset.
    """
    reports: list[SeriesReport] = []
    for dataset in sorted({each.dataset for each in checked}):
        tables = [
            (document.version, table)
            for each in checked
            if each.dataset == dataset
            for document in each.parsed
            for table in document.tables
        ]
        comparisons = (
            Comparison(pair.subject, pair.earlier, pair.later, result)
            for pair in _pairs(dataset, tables, notes)
            for result in evaluate(pair.check, pair.tables)
        )
        reports.append(SeriesReport(dataset, tuple(sorted(comparisons, key=_by_key))))
    return tuple(reports)


def fixed_cells(
    version: DocumentVersion, table: Table, notes: Sequence[EditionNote]
) -> list[tuple[Row, str, Cell, Subject]]:
    """Return each cell of a printed column whose figure no later edition restates on purpose.

    Each comes with its row, its column's name and its `Subject`, an actual or an adopted or
    proposed budget. The subject comes from the row and the column, so a cell that is blank or
    unreadable has one too.
    """
    table_entry = entry(table.id.name)
    printed = frozenset(column.name for column in table.columns if column.printed)
    scope, _ = scope_for(version, table.id, printed, notes)
    eras = {era.name: era for era in table_entry.eras}
    measures = table_entry.measures(eras[table.era], scope)
    return [
        (row, column.name, cell, subject)
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if column.printed
        and (subject := subject_of(measure_for(measures, row.key, column.name), scope)) is not None
        and _fixed(subject)
    ]


def _by_key(comparison: Comparison) -> tuple[object, ...]:
    """Sort comparisons by the key of their result."""
    key = comparison.result.key
    return (key.doc_sha256, key.table, key.row, key.column)


def _fixed(subject: Subject) -> bool:
    """Return whether a subject is an actual or an adopted or proposed budget, never restated."""
    return subject.kind is Kind.ACTUAL or subject.version in _FIXED_BUDGETS


def _pairs(
    dataset: str,
    tables: Sequence[tuple[DocumentVersion, Table]],
    notes: Sequence[EditionNote],
) -> list[_Pair]:
    """Return the pairs of both relations, or raise ValueError for a table of another dataset."""
    for _, table in tables:
        if (of := entry(table.id.name).dataset) != dataset:
            raise ValueError(f"{table.id.name} is a table of {of}, not {dataset}")
    return [*_same_subjects(tables, notes), *_month_changes(tables, notes)]


def _month_changes(
    tables: Sequence[tuple[DocumentVersion, Table]], notes: Sequence[EditionNote]
) -> list[_Pair]:
    """Pair each row's year to date with the one of the month before in the same fiscal year."""
    by_end = {(table.id, version.edition.period.end): (version, table) for version, table in tables}
    pairs: list[_Pair] = []
    for later, table in tables:
        printed = {column.name for column in table.columns if column.printed}
        start = later.edition.period.start
        found = by_end.get((table.id, start - timedelta(days=1)))
        if found is None or start.month == 7 or "month" not in printed:
            continue
        earlier, before = found
        running = next(name for name in _YEAR_TO_DATE if name in printed)
        declared = entry(table.id.name).checks_for(table.era, later.edition.period)
        amounts = {
            (row.key, column): subject
            for row, column, cell, subject in fixed_cells(later, table, notes)
            if isinstance(cell, Amount)
        }
        for row, column, cell, _ in fixed_cells(earlier, before, notes):
            key = row.key
            if column != "fytd" or not isinstance(cell, Amount):
                continue
            if (key, running) not in amounts or (key, "month") not in amounts:
                continue
            check = CellsEqual(
                MONTH_CHANGE,
                (FileCellSel(later.sha256, table.id, key, running),),
                (
                    FileCellSel(earlier.sha256, table.id, key, "fytd"),
                    FileCellSel(later.sha256, table.id, key, "month"),
                ),
                declared.default_tolerance,
                Severity.WARN,
            )
            pairs.append(_Pair(amounts[key, running], earlier, later, (before, table), check))
    return pairs


def _same_subjects(
    tables: Sequence[tuple[DocumentVersion, Table]], notes: Sequence[EditionNote]
) -> list[_Pair]:
    """Group the dataset's cells by subject, and pair each later cell with the earliest one."""
    found: dict[tuple[TableId, RowKey, Subject], list[tuple[DocumentVersion, Table, str]]] = {}
    rounding: dict[tuple[DocumentVersion, TableId], Tolerance] = {}
    for version, table in sorted(tables, key=lambda pair: pair[0].edition.period.end):
        declared = entry(table.id.name).checks_for(table.era, version.edition.period)
        rounding[(version, table.id)] = declared.default_tolerance
        for row, column, cell, subject in fixed_cells(version, table, notes):
            if isinstance(cell, Amount):
                line = (series_of(table.id), row.key, subject)
                found.setdefault(line, []).append((version, table, column))
    pairs: list[_Pair] = []
    for (_, row_key, subject), cells in found.items():
        (earlier, first, earlier_column), *later_cells = cells
        right = (FileCellSel(earlier.sha256, first.id, row_key, earlier_column),)
        for later, table, column in later_cells:
            if later.sha256 == earlier.sha256:
                continue
            check = CellsEqual(
                RELATION,
                (FileCellSel(later.sha256, table.id, row_key, column),),
                right,
                rounding[(later, table.id)],
                Severity.WARN,
            )
            pairs.append(_Pair(subject, earlier, later, (first, table), check))
    return pairs

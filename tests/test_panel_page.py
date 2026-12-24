from collections import Counter
from collections.abc import Mapping
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from tests.test_panel_batch import O2, made_up
from tests.test_panel_reads import PANEL, batch, unread_checked
from tests.test_panel_release import batches_with_reads
from tests.test_panel_sums import made_up_checks, of_the_batches
from tests.test_qcmr_names import fixture_checked, repo

from checkedtables.cells import Amount
from checkedtables.kinds import Grade
from checkedtables.table import Table
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed
from datadesk.core.panel.cells import scanned_cells
from datadesk.core.panel.page import OtherFigure, other_figures
from datadesk.core.panel.reads import CellName
from datadesk.core.panel.rule import Decided, other_reports
from datadesk.shell.loaders.panel import (
    BATCH_CELLS,
    OTHER_FIGURES,
    SCORE_CELLS,
    SUM_CHECKS,
    render_other_figures,
    render_sum_checks,
)
from datadesk.shell.run_batch import piece_page

PAGE = "batch_2.md"
PAIRS = {"qcmr_obligations": 55, "qcmr_personal_services": 135}

type Reports = Mapping[CellName, tuple[tuple[str, Decimal], ...]]


def numbers_of(edition: CheckedEdition) -> dict[CellName, Decimal]:
    return {
        shown.name: cell.printed
        for cell, shown in scanned_cells(edition).values()
        if isinstance(cell, Amount)
    }


def reports_in_the_fixtures(edition: CheckedEdition) -> Reports:
    notes = [note for file in repo().records.files for note in file.notes]
    return other_reports(unread_checked(2), notes, frozenset(numbers_of(edition)))


def with_table(edition: CheckedEdition, table: Table) -> CheckedEdition:
    (document,) = edition.parsed
    assert isinstance(document.result, Parsed)
    return replace(
        edition, parsed=(replace(document, result=replace(document.result, tables=(table,))),)
    )


def disagree(edition: CheckedEdition, reports: Reports) -> set[tuple[str, str]]:
    return {(each.cell.row_key, each.cell.column) for each in other_figures(edition, reports)}


def agree(edition: CheckedEdition, reports: Reports) -> dict[tuple[str, str], Decimal]:
    otherwise = disagree(edition, reports)
    return {
        (name.row_key, name.column): value
        for name, value in numbers_of(edition).items()
        if reports[name] and (name.row_key, name.column) not in otherwise
    }


@pytest.mark.parametrize(("name", "count"), PAIRS.items())
def test_two_rows_with_their_names_swapped_fail_that_comparison(name: str, count: int) -> None:
    (own,) = (each for each in of_the_batches(unread_checked(2)) if each.dataset == name)
    ((table,),) = (document.tables for document in own.parsed)
    reports = reports_in_the_fixtures(own)
    witnessed = agree(own, reports)
    names = [column.name for column in table.columns]
    pairs = [
        (one, other)
        for one, other in zip(table.rows, table.rows[1:], strict=False)
        if any(
            witnessed[str(one.key), column] != witnessed[str(other.key), column]
            for column in names
            if {(str(one.key), column), (str(other.key), column)} <= witnessed.keys()
        )
    ]
    assert len(pairs) == count
    for one, other in pairs:
        keys = {one.key: other.key, other.key: one.key}
        rows = tuple(replace(row, key=keys.get(row.key, row.key)) for row in table.rows)
        swapped = with_table(own, replace(table, rows=rows))
        found = {row for row, _ in disagree(swapped, reports) - disagree(own, reports)}
        assert found == {str(one.key), str(other.key)}


@pytest.mark.parametrize("name", PAIRS)
def test_two_columns_with_their_names_swapped_fail_that_comparison(name: str) -> None:
    (own,) = (each for each in of_the_batches(unread_checked(2)) if each.dataset == name)
    ((table,),) = (document.tables for document in own.parsed)
    reports = reports_in_the_fixtures(own)
    names = [column.name for column in table.columns]
    witnessed = sorted({column for _, column in agree(own, reports)}, key=names.index)
    assert len(witnessed) > 1
    for at, one in enumerate(witnessed):
        for other in witnessed[at + 1 :]:
            order = list(names)
            order[names.index(one)], order[names.index(other)] = other, one
            columns = tuple(
                replace(column, name=named)
                for column, named in zip(table.columns, order, strict=True)
            )
            swapped = with_table(own, replace(table, columns=columns))
            found = disagree(swapped, reports) - disagree(own, reports)
            assert {column for _, column in found} == {one, other}


def test_the_page_of_a_made_up_batch_counts_its_decisions(tmp_path: Path) -> None:
    own = made_up()
    for name in (SCORE_CELLS, BATCH_CELLS):
        (tmp_path / name).write_bytes((PANEL / name).read_bytes())
    checks = made_up_checks(own.checked)
    (tmp_path / SUM_CHECKS).write_text(render_sum_checks(checks.values()), encoding="utf-8")
    decided = own.decided.decisions
    figure = OtherFigure(decided[0].cell.name, Decimal(1), (("qcmr:2008-03-31:none", Decimal(2)),))
    (tmp_path / OTHER_FIGURES).write_text(render_other_figures([figure]), encoding="utf-8")
    page = piece_page(tmp_path, own.after, [*fixture_checked()[:1], own.checked])
    grades = Counter(each.grade if isinstance(each, Decided) else None for each in decided)
    counted = [grades[grade] for grade in (*Grade, None)]
    kept = sum(each.cell.name.table == O2 for each in batch(2)) - len(decided)
    line = f"| `{O2}` | `qcmr:2007-12-31:none` | "
    assert line + " | ".join(map(str, (*counted, kept, 0))) + " |" in page.splitlines()
    for each in decided:
        if isinstance(each, Decided) and each.grade is Grade.UNCERTAIN:
            first, *others = (f"{one.candidate.value}" for one in each.ranked)
            row = each.cell.name.row_key.replace("|", ", ")
            told = f"| {int(first):,} | {', '.join(others) or 'none'} |"
            assert f"| `{row}` | `{each.cell.name.column}` | {each.cell.page} {told}" in page
    assert page.count("| acknowledged as") == 0
    assert page.count("| may take an acknowledgment |") == 2
    failing = own.checked.gate.blocking
    assert page.count("| holds the edition, since ") == len(failing) - 2


def test_the_batch_page_is_rebuilt_from_the_read_files() -> None:
    held = {path.name: path.read_text(encoding="utf-8") for path in PANEL.glob("batch_*.md")}
    if max(batches_with_reads()) == 1:
        assert held == {}
    else:
        assert held == {PAGE: piece_page(PANEL, repo(), fixture_checked())}

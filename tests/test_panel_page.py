import shutil
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest
from tests.test_fy2007_pages import JUNE, MARCH, P1, PAGES, checked_fy2007
from tests.test_panel_batch import O2, Q2, made_up
from tests.test_panel_reads import (
    PANEL,
    WAGE_SCAN,
    batch,
    batch_cells,
    checked_in,
    earlier_lines,
    made_up_fourth_batch,
    o2_of_fy2008_q1,
    put_the_earlier_lines_in,
    reparsed,
    score_cells,
    unread_checked,
    with_no_statement_of_a_scan,
)
from tests.test_panel_release import NO_STORE
from tests.test_panel_sums import O3, made_up_checks, of_the_batches
from tests.test_positions_checks import checked_81
from tests.test_qcmr_names import (
    O3_FIXTURES,
    fixture_checked,
    fixture_documents,
    held_o3_checked,
    notes,
    repo,
)

from checkedtables.cells import Amount
from checkedtables.kinds import Grade
from checkedtables.table import Table
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed, ParsedDocument, RepoSnapshot
from datadesk.core.panel.cells import before_the_panel, calls_of, scanned_cells
from datadesk.core.panel.page import OtherFigure, PageEdition, batch_page, other_figures
from datadesk.core.panel.reads import MODELS, CellName, Reader
from datadesk.core.panel.rule import Decided, other_reports
from datadesk.shell import run_batch
from datadesk.shell.loaders.panel import (
    BATCH_CELLS,
    CALLS,
    OTHER_FIGURES,
    SCORE_CELLS,
    SUM_CHECKS,
    load_calls,
    load_other_figures,
    render_calls,
    render_other_figures,
    render_sum_checks,
)
from datadesk.shell.ports import Deps
from datadesk.shell.run_batch import page_command, piece_page, piece_repo
from datadesk.shell.run_panel import PANEL_PATH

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


def of_fy2008_q2(editions: Iterable[CheckedEdition]) -> list[CheckedEdition]:
    return [each for each in of_the_batches(editions) if each.version.edition.id() == Q2]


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
    (own,) = (each for each in of_fy2008_q2(unread_checked(2)) if each.dataset == name)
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
    (own,) = (each for each in of_fy2008_q2(unread_checked(2)) if each.dataset == name)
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


def made_up_page(panel: Path) -> str:
    own = made_up()
    for name in (SCORE_CELLS, BATCH_CELLS, CALLS):
        if not (panel / name).exists():
            (panel / name).write_bytes((PANEL / name).read_bytes())
    checks = made_up_checks(own.checked)
    (panel / SUM_CHECKS).write_text(render_sum_checks(checks.values()), encoding="utf-8")
    first = own.decided.decisions[0].cell.name
    figure = OtherFigure(first, Decimal(1), (("qcmr:2008-03-31:none", Decimal(2)),))
    (panel / OTHER_FIGURES).write_text(render_other_figures([figure]), encoding="utf-8")
    return piece_page(panel, own.after, [*fixture_checked()[:1], own.checked], 2)


def test_the_page_of_a_made_up_batch_counts_its_decisions(tmp_path: Path) -> None:
    page = made_up_page(tmp_path)
    own = made_up()
    decided = own.decided.decisions
    grades = Counter(each.grade if isinstance(each, Decided) else None for each in decided)
    counted = [grades[grade] for grade in (*Grade, None)]
    held = [each for each in (*batch(2), *batch(3)) if each.cell.name.table == O2]
    kept = len(held) - len(decided)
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
    uncertain = {
        (each.cell.name.row_key, each.cell.name.column)
        for each in decided
        if isinstance(each, Decided) and each.grade is Grade.UNCERTAIN
    }
    named = sum(
        any((str(part.row), part.column) in uncertain for part in (each.total, *each.parts))
        for each in failing
    )
    assert named > 0
    assert page.count("| may take a record that names it, since it reads an uncertain cell |") == (
        named
    )
    assert page.count("| holds the edition, since ") == len(failing) - 2 - named


def test_the_page_names_each_call_that_another_model_answered(tmp_path: Path) -> None:
    calls = load_calls((PANEL / CALLS).read_text(encoding="utf-8"))
    assert isinstance(calls, tuple)
    score = [each.cell for each in score_cells()]
    last = max(call.number for call in calls_of(score, batch_cells(), 3, 2))
    planted = [
        replace(call, model="gpt-6.1-sol")
        if (call.reader, call.run, call.batch) == (Reader.SOL, 2, last)
        else call
        for call in calls
    ]
    first = [replace(call, model="gpt-6.1-sol") if call.batch == 1 else call for call in calls]
    own = [replace(call, model=MODELS[call.reader]) for call in calls]
    stood_in = (
        "`claude-opus-5-5` answered call 52 of run 1 in place of `claude-opus-5-6`. It read 19"
        " cells."
    )
    short = (
        f"`gpt-6.1-sol` answered call {last} of run 2 in place of `gpt-6.2-sol`. It read 5 cells."
    )
    told = {}
    for name, held in {"real": calls, "planted": planted, "first": first, "own": own}.items():
        (tmp_path / CALLS).write_text(render_calls(held), encoding="utf-8")
        page = made_up_page(tmp_path)
        told[name] = [line for line in page.splitlines() if " in place of " in line]
    assert told == {
        "real": [stood_in],
        "planted": [stood_in, short],
        "first": [stood_in],
        "own": [],
    }


def test_the_page_counts_the_rows_that_ocr_read_in_part_apart() -> None:
    cells, snapshot = made_up_fourth_batch()
    own = o2_of_fy2008_q1(snapshot)
    scanned = {shown.name: cell for cell, shown in scanned_cells(own).values()}
    no_word = [each.cell.name for each in cells if not each.cell.seen]
    printed = dict(zip(no_word, map(Decimal, (1, 1, 5, 7)), strict=False))
    cells = [
        replace(each, other_reports=(("qcmr:2008-03-31:none", printed[each.cell.name]),))
        if each.cell.name in printed
        else each
        for each in cells
    ]
    others: dict[str, tuple[str, ...]] = {
        str(cell.review_id): () for cell in scanned.values() if isinstance(cell, Amount)
    }
    others[str(getattr(scanned[no_word[2]], "review_id", None))] = ("3", "5")
    page = batch_page([PageEdition(own, 0, others, ())], cells, [], [], {}, [])
    lines = page.splitlines()
    assert lines[0] == "# Batch 4 of the panel"
    edition = "| `qcmr_obligations` | `qcmr:2007-09-30:none`"
    assert f"{edition} | 0 | 0 | 350 | 1 | 0 | 0 |" in lines
    assert f"{edition}, its 7 rows that OCR read in part | 0 | 0 | 62 | 1 | 0 |  |" in lines
    assert (
        "Another report prints the figure of 4 cells of these rows. 3 of the 4 have it among their"
        " candidates, and 2 take it."
    ) in lines
    left = no_word[-1]
    assert f"| `{left.row_key}` | `{left.column}` | 24 |" in lines
    assert "No model checked these sums" in page
    assert " the check of the sums below" not in page


def test_the_batch_page_is_rebuilt_from_the_read_files() -> None:
    held = {path.name: path.read_text(encoding="utf-8") for path in PANEL.glob("batch_*.md")}
    every = (*fixture_checked(), *checked_fy2007())
    assert held == {
        f"batch_{first}.md": piece_page(PANEL, repo(), every, first) for first in (2, 4, 6)
    }
    told = "A person corrected `m10` of `grid=balances, line=other_funds` in `qcmr_cash`"
    assert [page.count("A person corrected") for page in held.values() if told in page] == [1]


def test_page_writes_and_returns_what_the_checkout_holds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def parsed(_: Deps, snapshot: RepoSnapshot) -> tuple[ParsedDocument, ...]:
        return reparsed(fixture_documents(), repo(), snapshot)

    monkeypatch.setattr(run_batch, "run_parse", parsed)
    shutil.copytree(PANEL, tmp_path / PANEL_PATH)
    put_the_earlier_lines_in(tmp_path)
    page = page_command(NO_STORE, repo(), tmp_path)
    held = load_other_figures(earlier_lines(OTHER_FIGURES))
    assert isinstance(held, tuple), held
    in_the_fixtures = [
        replace(each, others=tuple(one for one in each.others if one[0] in O3_FIXTURES))
        if each.cell.table == O3
        else each
        for each in held
    ]
    wrote = (tmp_path / PANEL_PATH / OTHER_FIGURES).read_text(encoding="utf-8")
    assert wrote.splitlines() == render_other_figures(in_the_fixtures).splitlines()
    figures_of_o3 = "### The figures that another report prints otherwise"
    before, _, _ = page.rpartition(figures_of_o3)
    assert before == (PANEL / PAGE).read_text(encoding="utf-8").rpartition(figures_of_o3)[0]


def test_the_page_keeps_the_unread_places_once_a_batch_is_drawn_with_them() -> None:
    fourth, _ = made_up_fourth_batch()
    left = piece_repo(repo(), fourth)
    archived = {version.edition.id() for version in repo().index.versions}
    late = archived - {version.edition.id() for version in left.index.versions}
    assert late == {MARCH, JUNE, WAGE_SCAN}
    assert replace(left, index=repo().index) == with_no_statement_of_a_scan(repo())


@pytest.mark.enable_socket
def test_the_figures_of_fy2008_q2_are_the_ones_that_other_reports_print() -> None:
    drawn = [each for each in batch_cells() if each.batch < 4]
    left = piece_repo(before_the_panel(repo(), batch_cells(), 4), drawn)
    fixtures = checked_in(reparsed(fixture_documents(), repo(), left), left)
    every = (*(each for each in fixtures if each.dataset != O3), *held_o3_checked())
    own = of_fy2008_q2(every)
    names = frozenset(name for edition in own for name in numbers_of(edition))
    reports = other_reports(every, notes(), names)
    figures = [figure for edition in own for figure in other_figures(edition, reports)]
    assert render_other_figures(figures) == earlier_lines(OTHER_FIGURES)
    for edition in own:
        witnessed = {row for row, _ in agree(edition, reports)}
        assert {name.row_key for name in numbers_of(edition)} == witnessed, edition.dataset


@pytest.mark.enable_socket
@pytest.mark.parametrize(
    ("first", "editions", "count"),
    [(4, tuple(PAGES), 21), (6, (MARCH, JUNE), 238)],
    ids=["2006", "2007"],
)
def test_the_figures_of_fy2007_are_the_ones_that_other_reports_print(
    first: int, editions: tuple[str, ...], count: int
) -> None:
    printed = (
        *(e for e in fixture_checked() if e.dataset != O3),
        *held_o3_checked(),
        *checked_81().values(),
        *(e for e in checked_fy2007() if e.dataset != P1),
    )
    archived = {version.sha256 for version in piece_repo(repo(), batch(first)).index.versions}
    every = tuple(edition for edition in printed if edition.version.sha256 in archived)
    own = [edition for edition in checked_fy2007() if edition.version.edition.id() in editions]
    names = frozenset(name for edition in own for name in numbers_of(edition))
    reports = other_reports(every, notes(), names)
    figures = [figure for edition in own for figure in other_figures(edition, reports)]
    held = load_other_figures((PANEL / OTHER_FIGURES).read_text(encoding="utf-8"))
    assert isinstance(held, tuple), held
    shas = {edition.version.sha256 for edition in own}
    drawn = {(each.cell.name.doc_sha256, each.cell.name.table) for each in batch(first)}
    listed = [each for each in held if each.cell.doc_sha256 in shas]
    assert len(listed) == count
    assert render_other_figures(listed) == render_other_figures(
        [each for each in figures if (each.cell.doc_sha256, each.cell.table) in drawn]
    )

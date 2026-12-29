from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import cache
from random import Random

from packages.datadesk.tests.core.test_panel_rule import decide_batch
from tests.test_panel_reads import (
    FY2008,
    batch,
    documents_of_2007,
    readings_of,
    reparsed,
    unread_repo,
    with_records,
)
from tests.test_qcmr_names import document_of, fixture_checked, repo

from checkedtables.cells import Amount, Reading, Unreadable
from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.kinds import Grade
from datadesk.core.checks.run import CheckedEdition, cells_read, check_all, with_cells
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.panel.batch import DecidedBatch
from datadesk.core.panel.cells import PANEL_READINGS, BatchCell, BatchKind, column_of
from datadesk.core.panel.ink import GlyphVotes, is_digit_glyph, parse_votes
from datadesk.core.panel.reads import RUNS, PanelCell, Reader
from datadesk.core.panel.rule import (
    THRESHOLDS,
    CellReads,
    Decided,
    ModelRun,
    beside,
    candidates,
    glyphs_of,
    render_panel,
    sums_of,
)
from datadesk.core.records import RepoRecords
from datadesk.core.release.proof import CellAt
from datadesk.shell.loaders.records import load_records

O2, O3 = "qcmr_obligations", "qcmr_personal_services"
CASH, P1 = "qcmr_cash", "qcmr_positions"
Q2 = FY2008[1]
STEM = "qcmr_2007_12_31"
READS_OF_A_CELL = tuple(ModelRun(reader, run) for reader in Reader for run in RUNS)
REP = "dept=phl_group_city_representative_commerce"
SETTLED = {Reading.PANEL_PROVEN, Reading.PANEL_AGREED}


@dataclass(frozen=True, slots=True)
class MadeUp:
    before: CheckedEdition
    decided: DecidedBatch
    after: RepoSnapshot
    checked: CheckedEdition


def misread(text: str, rng: Random) -> str:
    at = rng.choice([place for place, mark in enumerate(text) if mark.isdigit()])
    return text[:at] + rng.choice([d for d in "0123456789" if d != text[at]]) + text[at + 1 :]


def votes_for(cell: PanelCell, text: str) -> tuple[GlyphVotes, ...] | None:
    best = [f"{mark}:9" for mark in text if mark.isdigit()]
    glyphs = sum(map(is_digit_glyph, cell.seen))
    return parse_votes("|".join(best)) if best and len(best) == glyphs else None


def read_by_all(cell: PanelCell, text: str) -> CellReads:
    return CellReads(dict.fromkeys(READS_OF_A_CELL, text), votes_for(cell, text))


def no_value_in_the_scan(cell: PanelCell) -> bool:
    reads = glyphs_of(cell, read_by_all(cell, "blank"), THRESHOLDS.ink)
    return candidates(reads, column_of(cell.name)) == ()


def made_up_reads(cells: Iterable[BatchCell]) -> dict[BatchCell, CellReads]:
    rng, found = Random(8), {}
    for each in cells:
        name, seen = each.cell.name, each.cell.seen
        if (name.row_key, name.column) == (REP, "adopted"):
            text = "10,106,154"
        elif no_value_in_the_scan(each.cell):
            text = "blank" if rng.random() < 0.5 else "0"
        else:
            text = misread(seen, rng) if rng.random() < 0.05 else seen
        found[each] = read_by_all(each.cell, text)
    return found


def edition_of(document: ParsedDocument, snapshot: RepoSnapshot) -> CheckedEdition:
    documents = reparsed([document], repo(), snapshot)
    (found,) = (each for each in check_all(documents, snapshot) if each.parsed)
    return found


def with_the_records_of(decided: DecidedBatch, before: RepoSnapshot) -> RepoSnapshot:
    stems = {each.cell.name.doc_sha256: STEM for each in decided.decisions}
    written = render_panel(decided.decisions, [*readings_of(before)], stems, decided.doubts)
    loaded = load_records([(f"{STEM}.toml", written)], before.index, frozenset({O2, O3}))
    assert isinstance(loaded, RepoRecords), loaded
    return with_records(before, {each.id: each for each in loaded.files[0].readings})


@cache
def made_up() -> MadeUp:
    before = unread_repo(2)
    cells = [each for each in batch(2) if each.cell.name.table == O2]
    edition = edition_of(document_of(O2, Q2), before)
    decided = decide_batch(edition, made_up_reads(cells), THRESHOLDS)
    after = with_the_records_of(decided, before)
    return MadeUp(edition, decided, after, edition_of(document_of(O2, Q2), after))


def cells_of(edition: CheckedEdition) -> dict[tuple[str, str], tuple[CellAt, Amount | Unreadable]]:
    return {
        (str(row.key), column.name): ((table.id, row.key, column.name), cell)
        for document in edition.parsed
        for table in document.tables
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if isinstance(cell, Amount | Unreadable)
    }


def settled_in_a_failing_result(editions: Iterable[CheckedEdition]) -> list[CellAt]:
    return [
        at
        for edition in editions
        for at, cell in cells_of(edition).values()
        if isinstance(cell, Amount)
        and cell.reading in SETTLED
        and any(
            at in cells_read(result)
            for result in edition.report.results
            if result.outcome in {Outcome.FAIL, Outcome.MISSING_TOTAL}
        )
    ]


def test_the_records_of_a_batch_give_the_edition_that_its_last_decision_left() -> None:
    own = made_up()
    decided = {
        (each.cell.name.row_key, each.cell.name.column): each for each in own.decided.decisions
    }
    grades = {each.grade if isinstance(each, Decided) else None for each in decided.values()}
    assert grades == {*Grade, None}
    before = cells_of(own.before)
    for place, (_, cell) in cells_of(own.checked).items():
        each = decided.get(place)
        if each is None:
            assert cell == before[place][1]
        elif isinstance(each, Decided):
            assert isinstance(cell, Amount)
            assert (cell.printed, cell.reading) == (each.value, PANEL_READINGS[each.grade])
        else:
            assert isinstance(cell, Unreadable)
            assert cell.accepted_by
    assert own.checked.gate.findings == ()


def test_the_doubted_number_that_a_read_mends_brings_its_freed_cells_to_the_rule() -> None:
    own = made_up()
    ruled = {
        (each.cell.name.row_key, each.cell.name.column): each for each in own.decided.decisions
    }
    freed = {
        (each.cell.name.row_key, each.cell.name.column)
        for each in batch(2)
        if each.kind is BatchKind.FREED and each.cell.name.row_key == REP
    }
    assert freed
    assert {(REP, "adopted"), *freed} <= ruled.keys()
    (name,) = [
        name for name in own.decided.doubts if (name.row_key, name.column) == (REP, "adopted")
    ]
    assert "qcmr:2008-03-31:none agrees with 10106154" in own.decided.doubts[name]


def test_no_settled_cell_of_the_records_sits_in_a_failing_result() -> None:
    assert settled_in_a_failing_result(fixture_checked()) == []
    assert settled_in_a_failing_result([made_up().checked]) == []
    moved = made_up().checked
    at = next(
        at
        for at, cell in cells_of(moved).values()
        if isinstance(cell, Amount) and cell.reading is Reading.PANEL_AGREED
    )
    cell = cells_of(moved)[str(at[1]), at[2]][1]
    assert isinstance(cell, Amount)
    wrong = with_cells(moved, {at: replace(cell, printed=cell.printed + 1)})
    assert at in settled_in_a_failing_result([wrong])


def one_of_each_kind(results: Iterable[Result]) -> Iterable[Result]:
    return {
        (each.key.check_id, each.outcome, frozenset(at[2] for at in cells_read(each))): each
        for each in results
    }.values()


def test_each_kind_of_result_is_found_again_in_tables_cut_to_the_cells_it_reads() -> None:
    snapshot = unread_repo(6)
    documents = reparsed(documents_of_2007(), repo(), snapshot)
    editions = [each for each in check_all(documents, snapshot) if each.parsed]
    assert {each.dataset for each in editions} == {CASH, O2, O3, P1}
    otherwise = []
    for edition in editions:
        sums = sums_of(edition)
        for result in one_of_each_kind(edition.report.results):
            cut = beside(sums, cells_read(result)).tables
            found = [
                each for each in run_checks(cut, sums.checks).results if each.key == result.key
            ]
            if found != [result]:
                otherwise.append((edition.dataset, result.key.check_id, len(found)))
    assert otherwise == []

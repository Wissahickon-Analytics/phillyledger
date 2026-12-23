from collections import Counter
from decimal import Decimal

from tests.test_panel_reads import FIRST_BATCH, FY2008, fixture_scans, score_cells
from tests.test_qcmr_names import fixture_checked, repo

from checkedtables.checks.engine import Outcome
from datadesk.core.panel.reads import RUNS, PanelCell, Reader
from datadesk.core.panel.rule import (
    AgreedReads,
    CellReads,
    Decided,
    Grade,
    InkUse,
    ModelRun,
    Thresholds,
    decide_cells,
    other_reports,
)
from datadesk.core.records import EditionNote

READS_ALONE = Thresholds(AgreedReads.MODELS, 2, InkUse.RANK)


def notes() -> tuple[EditionNote, ...]:
    return tuple(note for file in repo().records.files for note in file.notes)


def made_up(*texts: str) -> CellReads:
    runs = [ModelRun(reader, run) for reader in Reader for run in RUNS]
    every = texts * len(runs) if len(texts) == 1 else texts
    return CellReads(dict(zip(runs, every, strict=True)), None)


def test_the_other_reports_of_a_score_cell_are_the_ones_its_line_names() -> None:
    printed = {
        (table.id.name, edition.version.edition.id())
        for edition in fixture_checked()
        for document in edition.parsed
        for table in document.tables
    }
    named = {
        each.cell.name: tuple(
            one for one in each.other_reports if (each.cell.name.table, one[0]) in printed
        )
        for each in score_cells()
        if (each.cell.name.table, each.edition) in printed
    }
    assert other_reports(fixture_checked(), notes(), named) == named
    assert Counter(map(bool, named.values())) == {True: 19, False: 228}


def test_the_first_batch_is_weighed_by_the_two_sums_of_its_own_edition() -> None:
    cells: dict[PanelCell, CellReads] = {
        cell: made_up(*["23.2", "24.2", "2?.[2368]", "23.6", "23.8", "23.8"])
        for cell in fixture_scans().first_batch
        if cell.name.column == "m09"
    }
    (decision,) = decide_cells(fixture_checked(), notes(), cells, READS_ALONE)
    assert isinstance(decision, Decided)
    outcomes = {
        str(each.candidate.value): {
            (tried.result.key.check_id, tried.result.outcome) for tried in each.tried
        }
        for each in decision.ranked
    }
    passing = {(check, Outcome.PASS) for check in ("lines_add_up", "months_add_to_total")}
    failing = {(check, Outcome.FAIL) for check in ("lines_add_up", "months_add_to_total")}
    for value in ("23.2", "23.6", "23.8", "24.2"):
        assert outcomes[value] == passing
    for value in ("22.2", "25.8"):
        assert outcomes[value] == failing
    assert decision.grade is Grade.UNCERTAIN
    assert decision.value == Decimal("23.8")


def test_one_read_value_that_two_rounded_sums_allow_is_agreed_and_not_proven() -> None:
    first = fixture_scans().first_batch
    assert {cell.name.column for cell in first} == {column for _, _, column in FIRST_BATCH}
    cells = {cell: made_up(cell.seen) for cell in first}
    decisions = decide_cells(fixture_checked(), notes(), cells, READS_ALONE)
    assert [decision.cell for decision in decisions] == list(first)
    for decision in decisions:
        assert isinstance(decision, Decided)
        assert (decision.grade, str(decision.value)) == (Grade.AGREED, decision.cell.seen)
        assert [tried.result.outcome for tried in decision.ranked[0].tried] == [Outcome.PASS] * 2
        assert decision.ranked[0].reports == ()
    assert {cell.name.doc_sha256 for cell in first} == {
        edition.version.sha256
        for edition in fixture_checked()
        if edition.version.edition.id() == FY2008[0]
    }

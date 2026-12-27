import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import replace
from decimal import Decimal
from functools import cache
from pathlib import Path
from tomllib import loads

import pytest
from packages.datadesk.tests.core.test_panel_rule import decide_batch
from packages.datadesk.tests.shell.fakes import DictCache, DictStore, FakePdf
from tests.test_panel_reads import (
    FIRST_BATCH,
    FY2008,
    PANEL,
    cells_of_the_first_batch,
    first_batch,
    panel_cells,
    readings_of,
    score_cells,
    unread_checked,
    unread_documents,
    unread_repo,
)
from tests.test_qcmr_names import repo
from tests.test_registry_data import REPO

from checkedtables.checks.engine import Outcome
from datadesk.core.panel.cells import BatchCell, BatchKind, record_reads
from datadesk.core.panel.clauses import rewritten_clauses
from datadesk.core.panel.ink import InkRead
from datadesk.core.panel.reads import RUNS, PanelCell, PanelRead, Reader
from datadesk.core.panel.rule import (
    THRESHOLDS,
    AgreedReads,
    CellReads,
    Decided,
    Decision,
    Grade,
    InkUse,
    ModelRun,
    Thresholds,
    other_reports,
)
from datadesk.core.panel.score import ReadCell, choose_thresholds, owner_readings, score_page
from datadesk.core.records import EditionNote
from datadesk.shell import run_panel
from datadesk.shell.loaders.panel import (
    BATCH_CELLS,
    INK_READS,
    READS,
    SCORE_CELLS,
    render_ink_reads,
    render_reads,
)
from datadesk.shell.ports import Deps
from datadesk.shell.run_panel import (
    PANEL_PATH,
    decide_command,
    decided_panel,
    panel_clauses,
    panel_reads,
    scored_cells,
)

READS_ALONE = Thresholds(AgreedReads.MODELS_ALONE, 2, InkUse.RANK)


def notes() -> tuple[EditionNote, ...]:
    return tuple(note for file in repo().records.files for note in file.notes)


def made_up(*texts: str) -> CellReads:
    runs = [ModelRun(reader, run) for reader in Reader for run in RUNS]
    every = texts * len(runs) if len(texts) == 1 else texts
    return CellReads(dict(zip(runs, every, strict=True)), None)


def decided(cells: Mapping[PanelCell, CellReads], thresholds: Thresholds) -> tuple[Decision, ...]:
    batch = {BatchCell(1, BatchKind.RULE, each, None, ()): cells[each] for each in cells}
    (cash,) = [
        edition
        for edition in unread_checked()
        if (edition.dataset, edition.version.edition.id()) == ("qcmr_cash", FY2008[0])
    ]
    return decide_batch(cash, batch, thresholds).decisions


def test_the_other_reports_of_a_score_cell_are_the_ones_its_line_names() -> None:
    printed = {
        (table.id.name, edition.version.edition.id())
        for edition in unread_checked()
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
    assert other_reports(unread_checked(), notes(), frozenset(named)) == named
    assert Counter(map(bool, named.values())) == {True: 40, False: 307}


def test_the_first_batch_is_weighed_by_the_two_sums_of_its_own_edition() -> None:
    cells: dict[PanelCell, CellReads] = {
        cell: made_up(*["23.2", "24.2", "2?.[2368]", "23.6", "23.8", "23.8"])
        for cell in first_batch()
        if cell.name.column == "m09"
    }
    (decision,) = decided(cells, READS_ALONE)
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
    first = first_batch()
    assert {cell.name.column for cell in first} == {column for _, _, column in FIRST_BATCH}
    cells = {cell: made_up(cell.seen) for cell in first}
    decisions = decided(cells, READS_ALONE)
    assert [decision.cell for decision in decisions] == list(first)
    for decision in decisions:
        assert isinstance(decision, Decided)
        assert (decision.grade, str(decision.value)) == (Grade.AGREED, decision.cell.seen)
        assert [tried.result.outcome for tried in decision.ranked[0].tried] == [Outcome.PASS] * 2
        assert decision.ranked[0].reports == ()
    assert {cell.name.doc_sha256 for cell in first} == {
        edition.version.sha256
        for edition in unread_checked()
        if edition.version.edition.id() == FY2008[0]
    }


def test_a_far_misread_lets_a_rounded_sum_prove_a_value_that_its_neighbour_passes_too() -> None:
    (cell,) = (each for each in first_batch() if each.name.column == "m09")
    grades = {}
    for other in ("23.6", "28.6", "23.8"):
        cells = {cell: made_up(*["23.6"] * 5, other)}
        (decision,) = decided(cells, READS_ALONE)
        assert isinstance(decision, Decided)
        grades[other] = (decision.grade, str(decision.value))
    assert grades == {
        "23.6": (Grade.AGREED, "23.6"),
        "28.6": (Grade.PROVEN, "23.6"),
        "23.8": (Grade.UNCERTAIN, "23.6"),
    }


@pytest.mark.parametrize(
    ("month", "value", "other", "grade"),
    [
        pytest.param("m02", "6.5", "9.5", Grade.PROVEN, id="one_of_two_sums_reads_none"),
        pytest.param("m06", "5.4", "9.4", Grade.UNCERTAIN, id="both_sums_read_one"),
    ],
)
def test_a_sum_that_reads_another_unsure_cell_of_the_edition_proves_no_value(
    month: str, value: str, other: str, grade: Grade
) -> None:
    drawn = first_batch()[0]
    line = replace(
        drawn.name,
        table="qcmr_cash_expense",
        row_key="grid=expense|line=materials_equipment",
        column=month,
    )
    cells = {replace(drawn, name=line, seen=value): made_up(*[value] * 5, other)}
    (decision,) = decided(cells, READS_ALONE)
    assert isinstance(decision, Decided)
    assert [[each.result.outcome for each in one.tried] for one in decision.ranked] == [
        [Outcome.PASS] * 2,
        [Outcome.FAIL] * 2,
    ]
    assert (decision.grade, str(decision.value)) == (grade, value)


def test_the_panel_reads_again_the_signed_cells_that_a_sum_proves() -> None:
    signed = owner_readings(repo().records)
    again = {
        record.id: each
        for each in score_cells()
        for record in signed
        if record_reads(record, each.cell)
    }
    assert (len(signed), len(again)) == (269, 65)


@cache
def made_up_page() -> str:
    cells = [
        ReadCell(replace(each, cell=replace(each.cell, seen="t")), made_up(str(each.value)))
        for each in score_cells()
    ]
    first = {cell: made_up(cell.seen) for cell in first_batch()}
    pick = choose_thresholds(cells)
    batch = decided(first, pick)
    return score_page(cells, batch, unread_repo().records, panel_clauses(REPO))


def test_the_page_shows_each_clause_that_this_piece_rewrote_as_it_stood_and_stands() -> None:
    before = (PANEL / "clauses_before.md").read_text(encoding="utf-8")
    after = (REPO / "docs/design.md").read_text(encoding="utf-8")
    assert before.startswith("### 16.6 ")
    clauses = panel_clauses(REPO)
    said = re.search(r"release columns, and clauses ([\d, and]+) stand as it settles them", after)
    assert said is not None
    assert [own.name for own in clauses] == [
        *(f"Clause {number}" for number in re.findall(r"\d+", said[1])),
        "What the clauses leave open",
    ]
    page = made_up_page()
    for own in clauses:
        assert own.before in before
        assert own.after in after
        assert f"### {own.name}\n" in page
        for text in (own.before, own.after):
            assert "\n".join(f"> {line}".rstrip() for line in text.splitlines()) in page


@pytest.mark.parametrize("number", range(1, 11))
def test_a_word_changed_in_any_clause_of_the_section_puts_it_on_the_page(number: int) -> None:
    before = (PANEL / "clauses_before.md").read_text(encoding="utf-8")
    after = before.replace(f"\n{number}. ", f"\n{number}. Changed. ")
    (own,) = rewritten_clauses(before, after)
    assert own.name == f"Clause {number}"
    assert own.after == own.before.replace(f"{number}. ", f"{number}. Changed. ", 1)


def test_the_page_quotes_the_answer_that_left_the_first_batch_blank() -> None:
    page = made_up_page()
    batch = page.partition("\n## The first batch")[2].partition("\n## ")[0]
    assert batch.count("### ") == 3
    assert "On December 21, 2026 he was asked" in batch
    assert "A009, A063 and A013 left blank" in batch
    assert batch.count("he was asked") == 1
    for table, row, column in FIRST_BATCH:
        assert f"{table}, {row.replace('|', ', ')}, {column}, page 71" in batch


def test_the_page_counts_the_scored_cells_by_group_and_edition() -> None:
    page = made_up_page()
    assert "| all | 301 | 299 |" in page
    assert "| `misread` | 32 | 32 |" in page
    assert "| `qcmr:2007-09-30:none` | 0 | 2 | 43 | 111 | 5 |" in page
    assert "hold cells of `qcmr:2007-09-30:none` and `qcmr:2007-12-31:none`" in page
    assert "signed 269 cells" in page
    assert "read 65 of them again" in page
    assert "not the other 204" in page


def test_decide_prints_a_record_of_each_cell_of_the_first_batch_and_writes_no_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    panel = tmp_path / PANEL_PATH
    (panel / "reads").mkdir(parents=True)
    (panel / SCORE_CELLS).write_bytes((PANEL / SCORE_CELLS).read_bytes())
    (panel / BATCH_CELLS).write_text(cells_of_the_first_batch(), encoding="utf-8")
    for reader in Reader:
        text = {1: "2[36].6", 2: "23.6"}
        reads = [PanelRead(cell.name, run, text[run]) for cell in panel_cells() for run in RUNS]
        (panel / READS[reader]).write_text(render_reads(reads), encoding="utf-8")
    ink = render_ink_reads(InkRead(cell.name, None) for cell in panel_cells())
    (panel / INK_READS).write_text(ink, encoding="utf-8")
    monkeypatch.setattr(run_panel, "run_parse", lambda *_: unread_documents())
    monkeypatch.setattr(run_panel, "check_all", lambda *_: unread_checked())
    held = sorted(path for path in tmp_path.rglob("*"))
    deps = Deps(None, DictStore({}), FakePdf({}), DictCache(), None, None)
    printed = decide_command(deps, repo(), tmp_path)
    assert sorted(path for path in tmp_path.rglob("*")) == held
    records = {record["id"]: record for record in loads(printed)["panel"]}
    nulls = {
        reading.id: reading
        for file in unread_repo().records.files
        for reading in file.readings
        if reading.id in records
    }
    assert len(records) == len(nulls) == len(FIRST_BATCH)
    for own, record in records.items():
        null = nulls[own]
        assert null.reading is None
        assert (record["doc_sha256"], record["table"], record["page"], record["seen"]) == (
            null.doc_sha256,
            null.table,
            null.page,
            null.seen,
        )
        assert [round(side, 1) for side in record["box"]] == [
            round(side, 1) for side in (null.box.x0, null.box.top, null.box.x1, null.box.bottom)
        ]
        assert (record["grade"], record["reading"]) == ("proven", null.seen)
        assert set(record["others"]) == {"23.6", "26.6"} - {null.seen}
        assert record["reason"].startswith(f"The panel rule reads {null.seen} ")
        assert record.keys() == {
            *("id", "doc_sha256", "table", "page", "box", "seen"),
            *("reading", "grade", "others", "reason"),
        }


def test_the_thresholds_are_the_setting_half_s() -> None:
    reads = panel_reads(PANEL, panel_cells())
    cells = [ReadCell(each, reads[each.cell]) for each in score_cells()]
    assert choose_thresholds(cells) == THRESHOLDS


def test_the_score_page_is_rebuilt_from_the_read_files() -> None:
    ((_, first),) = decided_panel(
        PANEL, unread_checked(), readings_of(unread_repo()), 1, THRESHOLDS
    )
    page = score_page(
        scored_cells(PANEL), first.decisions, unread_repo().records, panel_clauses(REPO)
    )
    assert (PANEL / "scores.md").read_text(encoding="utf-8") == page


def test_the_page_shows_what_the_owner_was_told() -> None:
    page = (PANEL / "scores.md").read_text(encoding="utf-8")
    assert "\n| the rule | 284 | 299 | 0 |\n" in page
    assert "\n| `agreed` | 184 | 184 | 184 |\n" in page
    assert "\n| models | 2 | open_2 | 0 | 300 | 180 | picked |\n" in page
    assert "\n| models_ink | 2 | open_3 | 0 | 300 | 182 |  |\n" in page
    assert "with 182 `agreed` cells against 180. On the second half it gives 281 of the 299" in page
    assert "The way of picking changed too, after the results had been seen." in page
    assert "So neither half is an untouched check any more." in page
    wrong = "actual_total, page 40 of 27abb152 | 57 | 67 | `uncertain` |"
    assert f"\n| qcmr_positions, dept=phl_dept_mayors_office, {wrong}\n" in page

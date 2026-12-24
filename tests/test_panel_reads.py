import os
import re
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import astuple, dataclass, replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from pathlib import Path

import pytest
from tests.test_qcmr_names import fixture_checked, fixture_documents, repo
from tests.test_registry_data import REPO

from checkedtables.cells import Amount, Cell, Reading, Unreadable
from checkedtables.checks.engine import CheckReport, Outcome
from checkedtables.records import PanelReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import RowKey, Severity
from checkedtables.words import Word
from datadesk.core.catalog import DatasetSpec, Withheld
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.checks.series import _fixed
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.measures import measure_for, scope_for, subject_of
from datadesk.core.panel.cells import (
    PanelScans,
    ScoreCell,
    before_the_panel,
    clear_words,
    examples,
    panel_scans,
    rule_cells,
    scanned_pages,
)
from datadesk.core.panel.reads import MODELS, RUNS, CellName, PanelCell, Reader, plan_batches
from datadesk.core.parse_plan import CONFIDENCE_FLOOR, ParseJob, parse_context, run_parse_job
from datadesk.core.tables.catalog import entry
from datadesk.shell.adapters.cache_dir import DirCache
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import s3_store
from datadesk.shell.loaders.panel import (
    CALLS,
    INK_READS,
    READS,
    SCORE_CELLS,
    load_calls,
    load_ink_reads,
    load_reads,
    load_score_cells,
)
from datadesk.shell.ports import Deps
from datadesk.shell.run_panel import PANEL_PATH, ink_command
from datadesk.shell.run_parse import run_parse
from datadesk.shell.settings import MissingSettings, load_settings

PANEL = REPO / PANEL_PATH
FY2008 = ("qcmr:2007-09-30:none", "qcmr:2007-12-31:none")
PINNED = {
    "approval.tsv": "7233330d6ba2317069eb65c50d47b4aa696b08d877d2ec09e1df02f47d32d9bd",
    "clauses_before.md": "c5aacab2314f1b0b5a3808e64b2cd15dff50d9153a0a858f450584d654058b09",
    "first_batch.tsv": "09056fe1aaad510ccd548888f8a84e6a01223228531aa63a8d6c1f83522b9129",
    "prompt.md": "46f3b9a1208f214d168e2c5b3046f34b54a99057d0feba6a1ac76e16805a995d",
    "reads/astra.tsv": "66b54aebeb1e2601d1267447f3991893178f4b570c65254e87f9190c13921023",
    "reads/ink.tsv": "5ac9ff17aa4f77828eb4f41f3eab039615f3b74e8702667bf024cb35a9df0955",
    "reads/opus.tsv": "ca48fe1559487738ef76af7cb72df7c777fba3e5c6528e7c41a9ce835f614f54",
    "reads/sol.tsv": "02381650c4b5e6c1111ff6c6e41af5774d1222b3cb2f26e9945b59c06c83ba5d",
    "runs.tsv": "b6854ca44a292d079bc8a374475d9ea7dd7d7c94048a2d3ccb52d5fd6491e711",
    "scores.md": "cf2a730fc9fab68fed3eed5dad0b2954fef7340667ef6432b168ee639f33a821",
    "score_cells.tsv": "8f014d7849a99053548fb8cb4417a46511e1bd1e74189246b9e0a5ab2930d46e",
}
FIRST_BATCH = {
    ("qcmr_cash_revenue", "grid=revenue|line=sales_tax", "m04"): "11.8",
    ("qcmr_cash_revenue", "grid=revenue|line=business_income_receipts_tax", "m09"): "23.6",
    ("qcmr_cash_expense", "grid=expense|line=debt_service_long_term", "m10"): "3.6",
}
TOLD = re.compile(
    r"\b(?:add|budget|cash|check|city|column|department|dept|fiscal|fund|obligation|philadelphia|"
    r"proven|qcmr|quarter|report|revenue|row|score|sum|table|total|year)s?\b"
)
IN_FIXTURES = {
    (FY2008[0], "qcmr_cash_revenue"): 2,
    (FY2008[0], "qcmr_cash_expense"): 1,
    (FY2008[0], "qcmr_obligations"): 261,
    (FY2008[1], "qcmr_obligations"): 239,
}
STRATA = {
    "misread": 64,
    "number_fy2008": 268,
    "number_later": 193,
    "digit_fy2008": 40,
    "digit_later": 35,
}


type Place = tuple[Sha256, int, Box]


@cache
def score_cells() -> tuple[ScoreCell, ...]:
    found = load_score_cells((PANEL / SCORE_CELLS).read_text(encoding="utf-8"))
    assert isinstance(found, tuple), found
    return found


@cache
def unread_repo() -> RepoSnapshot:
    return before_the_panel(repo())


@cache
def unread_documents() -> tuple[ParsedDocument, ...]:
    paneled = {
        reading.doc_sha256
        for file in repo().records.files
        for reading in file.readings
        if isinstance(reading, PanelReading)
    }
    found = []
    for document in fixture_documents():
        if document.version.sha256 in paneled:
            job = ParseJob(document.version.sha256, document.table, ())
            document = run_parse_job(job, document.doc, parse_context(job, unread_repo()))
        found.append(document)
    return tuple(found)


@cache
def unread_checked() -> tuple[CheckedEdition, ...]:
    if unread_repo() == repo():
        return fixture_checked()
    datasets = {edition.dataset for edition in fixture_checked()}
    return tuple(
        each
        for each in check_all(unread_documents(), unread_repo())
        if each.dataset in datasets and each.parsed
    )


@cache
def fixture_scans() -> PanelScans:
    return panel_scans(
        unread_documents(), unread_repo(), frozenset(each.cell.name for each in score_cells())
    )


def panel_cells() -> tuple[PanelCell, ...]:
    return (*(each.cell for each in score_cells()), *fixture_scans().first_batch)


def in_boxes(places: Iterable[Place]) -> Callable[[Sha256, int, Box], bool]:
    boxes: dict[tuple[Sha256, int], list[Box]] = defaultdict(list)
    for sha, page, box in places:
        boxes[sha, page].append(box)

    def holds(sha: Sha256, page: int, box: Box) -> bool:
        x, y = (box.x0 + box.x1) / 2, (box.top + box.bottom) / 2
        return any(
            each.x0 <= x <= each.x1 and each.top <= y <= each.bottom for each in boxes[sha, page]
        )

    return holds


def of_the_panel(words: Iterable[Word]) -> list[Word]:
    cells = (*(each.cell for each in score_cells()), *fixture_scans().rule)
    taken = in_boxes((cell.name.doc_sha256, cell.page, cell.box) for cell in cells)
    return [word for word in words if taken(word.ref.doc_sha256, word.ref.page, word.box)]


def edition_of(cell: PanelCell) -> str:
    version = repo().index.by_sha(cell.name.doc_sha256)
    assert version is not None
    return version.edition.id()


def test_the_rule_s_cells_need_a_record_and_have_none_of_the_owner_s() -> None:
    rule = fixture_scans().rule
    assert Counter((edition_of(cell), cell.name.table) for cell in rule) == (IN_FIXTURES)
    signed = in_boxes(
        (reading.doc_sha256, reading.page, reading.box)
        for file in unread_repo().records.files
        for reading in file.readings
        if reading.reading is not None
    )
    assert [cell for cell in rule if signed(cell.name.doc_sha256, cell.page, cell.box)] == []
    assert [cell.seen for cell in rule if not re.search(r"\d|^.$", cell.seen)] == []


def test_the_first_batch_is_the_three_cash_cells() -> None:
    first = fixture_scans().first_batch
    assert {
        (cell.name.table, cell.name.row_key, cell.name.column): cell.seen for cell in first
    } == FIRST_BATCH
    assert {(edition_of(cell), cell.page) for cell in first} == {(FY2008[0], 71)}


def test_a_withheld_cell_is_not_the_rule_s_and_an_unpinned_number_is() -> None:
    cells = {(cell.name.table, cell.name.row_key, cell.name.column) for cell in fixture_cash()}
    assert cells == FIRST_BATCH.keys()
    spec = repo().catalog.dataset("qcmr_cash")
    column = Withheld(
        (RowKey.parse("grid=revenue|line=sales_tax"),), ("m04",), (FY2008[0],), "a test"
    )
    left = {cell.name.column for cell in fixture_cash(spec=replace(spec, withheld=(column,)))}
    assert left == {"m09", "m10"}
    unpinned = set(fixture_cash(report=CheckReport((), ()))) - set(fixture_cash())
    assert len(unpinned) > 0
    printed = {
        each.name: each for each in printed_cells(cash_of_fy2008_q1()).values() if each.faint
    }
    assert {cell.name for cell in unpinned} <= printed.keys()


def cash_of_fy2008_q1() -> CheckedEdition:
    return next(
        each
        for each in unread_checked()
        if (each.dataset, each.version.edition.id()) == ("qcmr_cash", FY2008[0])
    )


def fixture_cash(
    spec: DatasetSpec | None = None, report: CheckReport | None = None
) -> tuple[PanelCell, ...]:
    edition = cash_of_fy2008_q1()
    return rule_cells(
        replace(edition, report=report or edition.report),
        spec or repo().catalog.dataset(edition.dataset),
    )


def test_the_score_cells_are_split_as_shape_1_says() -> None:
    cells = score_cells()
    assert Counter(cell.stratum.value for cell in cells) == STRATA
    for stratum in STRATA:
        drawn = sorted(
            (cell for cell in cells if cell.stratum == stratum),
            key=lambda each: sha256(
                f"{each.cell.name.doc_sha256}|{each.cell.name.table}|{each.cell.name.row_key}|"
                f"{each.cell.name.column}".encode()
            ).hexdigest(),
        )
        halves = [cell.half.value for cell in drawn]
        assert halves == [("set", "score")[rank % 2] for rank in range(len(drawn))]
    assert {(cell.edition in FY2008, cell.stratum.value) for cell in cells} >= {
        (True, "number_fy2008"),
        (False, "number_later"),
        (True, "digit_fy2008"),
        (False, "digit_later"),
    }
    assert not {
        cell.cell.name
        for cell in cells
        if (cell.edition in FY2008) != cell.stratum.value.endswith("fy2008")
        and cell.stratum != "misread"
    }
    assert {cell.edition for cell in cells if edition_of(cell.cell) != cell.edition} == set()


def test_the_batches_of_a_run_follow_the_order_of_shape_3() -> None:
    cells = panel_cells()
    assert len({cell.name for cell in cells}) == 603
    places = []
    for run in RUNS:
        batches = plan_batches(cells, run)
        assert [len(batch.cells) for batch in batches] == [*[19] * 31, 14]
        drawn = [
            sha256(f"{run}|{cell.name.order}".encode()).hexdigest()
            for batch in batches
            for cell in batch.cells
        ]
        assert drawn == sorted(drawn)
        places.append({cell.name: batch.number for batch in batches for cell in batch.cells})
    assert places[0] != places[1]


def test_the_prompt_names_no_cell_no_sum_and_no_report() -> None:
    prompt = (PANEL / "prompt.md").read_text(encoding="utf-8").lower()
    words = set(re.findall(r"[a-z_]+", prompt))
    names = {
        part
        for each in score_cells()
        for text in (each.cell.name.table, each.cell.name.row_key, each.cell.name.column)
        for part in re.split(r"[|=]", text)
        if not part.isdigit()
    }
    assert words & names == set()
    assert TOLD.search(prompt) is None
    printed = {each.cell.seen for each in score_cells() if len(each.cell.seen) > 1}
    assert {each for each in printed if each in prompt} == set()


def test_no_example_word_is_of_a_score_cell_or_a_rule_cell() -> None:
    scans = fixture_scans()
    pages = {(cell.name.doc_sha256, cell.page) for cell in panel_cells()} & scans.clear.keys()
    shown = [word for at in pages for word in examples(scans.clear[at])]
    assert len(shown) == 6 * len(pages) > 0
    assert of_the_panel(shown) == []


def test_no_known_digit_is_of_a_score_cell_or_a_rule_cell() -> None:
    scans = fixture_scans()
    known = [word for words in scans.clear.values() for word in words]
    assert len(known) > 10_000
    assert of_the_panel(known) == []
    document = next(each for each in fixture_documents() if clear_words([each], frozenset()))
    free = clear_words([document], frozenset())
    names = frozenset(
        CellName(table.doc_sha256, str(table.id), str(row.key), column.name)
        for table in document.tables
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if free[0].ref in getattr(cell, "words", ())
    )
    assert clear_words([document], names) == free[1:]


def test_each_panel_file_has_its_pinned_sha256() -> None:
    held = {
        str(path.relative_to(PANEL)): sha256(path.read_bytes()).hexdigest()
        for path in PANEL.rglob("*")
        if path.is_file()
    }
    assert held == PINNED


def test_each_cell_has_two_reads_of_each_of_the_three_models() -> None:
    names = {cell.name for cell in panel_cells()}
    for reader, path in READS.items():
        reads = load_reads(reader, (PANEL / path).read_text(encoding="utf-8"), names)
        assert isinstance(reads, tuple), reads
        assert {(each.cell, each.run) for each in reads} == {
            (name, run) for name in names for run in RUNS
        }


def test_the_classifier_has_a_line_for_each_cell() -> None:
    names = {cell.name for cell in panel_cells()}
    reads = load_ink_reads((PANEL / INK_READS).read_text(encoding="utf-8"), names)
    assert isinstance(reads, tuple), reads
    assert {each.cell for each in reads} == names


def test_runs_names_the_model_and_the_prompt_of_each_read() -> None:
    calls = load_calls((PANEL / CALLS).read_text(encoding="utf-8"))
    assert isinstance(calls, tuple), calls
    made = {(call.reader, call.run, call.batch): call for call in calls}
    batches = {
        (reader, run, batch.number)
        for reader in Reader
        for run in RUNS
        for batch in plan_batches(panel_cells(), run)
    }
    assert made.keys() == batches
    prompt = sha256((PANEL / "prompt.md").read_bytes()).hexdigest()
    assert {(call.reader, call.model) for call in calls} == set(MODELS.items())
    assert {call.prompt_sha256 for call in calls} == {prompt}
    assert all(date(2026, 12, 23) <= call.read_on for call in calls)


def held_deps() -> Deps:
    try:
        settings = load_settings(os.environ)
    except MissingSettings as error:
        pytest.skip(str(error))
    cache_dir = DirCache(REPO / ".cache/words")
    return Deps(None, s3_store(settings), PdfPlumberReader(), cache_dir, None, None)


@dataclass(frozen=True)
class Printed:
    edition: str
    name: CellName
    page: int
    cell: Cell
    words: tuple[Word, ...]

    @property
    def faint(self) -> bool:
        return any((word.confidence or 100) < CONFIDENCE_FLOOR for word in self.words)

    @property
    def sure(self) -> bool:
        if isinstance(self.cell, Amount):
            return self.cell.reading is Reading.DIRECT and not self.faint
        return not isinstance(self.cell, Unreadable) and not self.faint


def printed_cells(edition: CheckedEdition) -> dict[CellName, Printed]:
    found = {}
    for document in edition.parsed:
        words = {word.ref: word for page in document.doc.pages for word in page.words}
        for table in document.tables:
            for row in table.rows:
                for column, cell in zip(table.columns, row.cells, strict=True):
                    name = CellName(table.doc_sha256, str(table.id), str(row.key), column.name)
                    own = tuple(words[ref] for ref in getattr(cell, "words", ()) if ref in words)
                    found[name] = Printed(edition.version.edition.id(), name, row.page, cell, own)
    return found


def figures(edition: CheckedEdition) -> dict[CellName, tuple[str, ...]]:
    notes = tuple(note for file in repo().records.files for note in file.notes)
    found = {}
    for table in (table for document in edition.parsed for table in document.tables):
        table_entry = entry(table.id.name)
        named = frozenset(column.name for column in table.columns if column.printed)
        scope, _ = scope_for(edition.version, table.id, named, notes)
        eras = {era.name: era for era in table_entry.eras}
        measures = table_entry.measures(eras[table.era], scope)
        for row in table.rows:
            for column in named:
                subject = subject_of(measure_for(measures, row.key, column), scope)
                if subject is not None and _fixed(subject):
                    name = CellName(table.doc_sha256, str(table.id), str(row.key), column)
                    found[name] = (edition.dataset, name.table, name.row_key, str(subject))
    return found


def drawn_score_cells(checked: Sequence[CheckedEdition]) -> str:
    proven: dict[CellName, Printed] = {}
    alone: set[CellName] = set()
    others: dict[tuple[str, ...], set[tuple[str, Decimal]]] = defaultdict(set)
    figure: dict[CellName, tuple[str, ...]] = {}
    for edition in checked:
        cells = printed_cells(edition)
        same = figures(edition)
        figure |= same
        for name, key in same.items():
            cell = cells[name].cell
            if isinstance(cell, Amount) and cells[name].sure:
                others[key].add((edition.version.edition.id(), cell.printed))
        if not scanned_pages(repo(), edition.version):
            continue
        at = {(name.table, name.row_key, name.column): name for name in cells}
        for result in edition.report.results:
            if (result.outcome, result.severity, result.bound) != (
                Outcome.PASS,
                Severity.BLOCK,
                Decimal(0),
            ):
                continue
            read = [
                cells[at[str(each.table), str(each.row), each.column]]
                for each in (result.total, *result.parts)
            ]
            unsure = {each.name for each in read if not each.sure}
            proven |= {name: cells[name] for name in unsure}
            alone |= unsure if len(unsure) == 1 else set()
    pools: dict[str, list[Printed]] = defaultdict(list)
    for name, each in proven.items():
        if not isinstance(each.cell, Amount):
            continue
        if each.cell.reading is Reading.CORRECTED:
            pools["misread"].append(each)
        elif name in alone and each.cell.reading is not Reading.UNTESTED:
            size = "digit" if len(re.sub(r"\D", "", str(each.cell.printed))) == 1 else "number"
            pools[f"{size}_{'fy2008' if each.edition in FY2008 else 'later'}"].append(each)
    lines = []
    for stratum, count in STRATA.items():
        drawn = sorted(pools[stratum], key=lambda each: each.name.order)
        for rank, each in enumerate(drawn[:count]):
            assert isinstance(each.cell, Amount)
            box = Box.around(word.box for word in each.words)
            reports = sorted(others[figure[each.name]]) if each.name in figure else []
            lines.append(
                (
                    stratum,
                    ("set", "score")[rank % 2],
                    each.edition,
                    *astuple(each.name),
                    str(each.page),
                    ",".join(f"{side:.2f}" for side in (box.x0, box.top, box.x1, box.bottom)),
                    each.cell.text,
                    str(each.cell.printed),
                    "|".join(f"{at}={value}" for at, value in reports if at != each.edition),
                    each.name.order[:12],
                )
            )
    lines.sort(key=lambda line: (line[2], line[4], line[7], line[5], line[6]))
    header = (PANEL / SCORE_CELLS).read_text(encoding="utf-8").partition("\n")[0]
    return "".join(f"{line}\n" for line in (header, *map("\t".join, lines)))


@pytest.mark.enable_socket
def test_the_score_cells_are_the_proven_cells_of_the_archive() -> None:
    deps = held_deps()
    parsed = run_parse(deps, unread_repo())
    checked = check_all(parsed, unread_repo())
    held = (PANEL / SCORE_CELLS).read_text(encoding="utf-8")
    assert drawn_score_cells(checked).splitlines() == held.splitlines()
    scans = panel_scans(parsed, unread_repo(), frozenset(each.cell.name for each in score_cells()))
    assert Counter((edition_of(cell), cell.name.table) for cell in scans.rule) == {
        **IN_FIXTURES,
        (FY2008[1], "qcmr_personal_services"): 555,
    }
    assert set(scans.first_batch) == set(fixture_scans().first_batch)


@pytest.mark.enable_socket
def test_the_ink_file_is_the_command_s(tmp_path: Path) -> None:
    deps = held_deps()
    (tmp_path / PANEL_PATH).mkdir(parents=True)
    (tmp_path / PANEL_PATH / SCORE_CELLS).write_bytes((PANEL / SCORE_CELLS).read_bytes())
    written = ink_command(deps, repo(), tmp_path)
    assert written.read_bytes() == (PANEL / INK_READS).read_bytes()

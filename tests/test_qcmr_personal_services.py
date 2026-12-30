import hashlib
import itertools
import json
import re
from collections import Counter
from dataclasses import replace
from functools import cache
from importlib import import_module

from packages.checkedtables.tests.ink import misplaced
from packages.datadesk.tests.fixtures.o3 import (
    CANARY_RUN,
    HELD_SCAN_RUN,
    RUNS,
    RUNS_TO_FY2026,
    SCAN_RUNS,
    O3Run,
    O3ScanRun,
)
from tests.test_fy2007_pages import FY2007
from tests.test_fy2007_pages import document as document_of_fy2007
from tests.test_p1_pages import fixture_page
from tests.test_positions_release import rows_of
from tests.test_qcmr_obligations import (
    Planted,
    as_ocr,
    cell_at,
    codes_of,
    edition_of,
    in_file,
    repo,
    retitled,
    stem,
    swaps_of,
    unpinned,
)
from tests.test_registry_data import versions
from tests.test_table_catalog import declared_rows, scopes

from checkedtables.cells import Amount, Reading
from checkedtables.checks.dsl import EXACT, ChildrenSum, Kinds, declare
from checkedtables.checks.engine import Outcome, run_checks
from checkedtables.checks.report import render_text
from checkedtables.kinds import SourceKind
from checkedtables.lines import group_lines
from checkedtables.pipeline import CutPages
from checkedtables.refs import WordRef
from checkedtables.table import RowKey, RowKind, Severity, Table
from checkedtables.text import normalize_label
from checkedtables.words import Document, Page
from datadesk.core.checks.run import CheckedEdition, check_all, unpinned_values
from datadesk.core.context import (
    Failed,
    ParseContext,
    Parsed,
    ParsedDocument,
    ParseResult,
    RepoSnapshot,
)
from datadesk.core.measures import (
    Basis,
    Derived,
    Meaning,
    NotPublished,
    Stated,
    description,
    measure_for,
)
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.rowschemas import RowSource, SchemaLabels
from datadesk.core.tables.catalog import PINNED_FLOOR, entry
from datadesk.core.tables.qcmr_personal_services import TABLE, checks_for, parse
from datadesk.core.vocab import How, Kind, Version, Window
from datadesk.shell.cli import FIXTURE_FOLDER

BY_EDITION = {run.edition: run for run in (*RUNS, *SCAN_RUNS, HELD_SCAN_RUN, CANARY_RUN)}
PRIORS = ("actual_fy3", "actual_fy2", "actual_fy1")
FULL_YEAR = ("adopted", "target", "projection", "projection_vs_adopted", "projection_vs_target")
IN_YEAR = (*PRIORS, "ytd_target", "ytd_actual", "ytd_variance", *FULL_YEAR)
YEAR_END = (*PRIORS, *FULL_YEAR)
FORMS = {
    "in_year": IN_YEAR,
    "year_end": YEAR_END,
    "in_year_qualified": IN_YEAR,
    "year_end_qualified": YEAR_END,
}
METRICS = ("positions", "class_100", "overtime")
CAPTIONS = {
    "ytd_target": "Target Budget Plan",
    "ytd_actual": "Actual",
    "ytd_variance": "Actual (Over) Under Target {budget}",
    "adopted": "Adopted Budget",
    "target": "Target Budget",
    "projection": "Year End Departmental Projection",
    "projection_vs_adopted": "Departmental Projection (Over) Under Adopted Budget",
    "projection_vs_target": "Departmental Projection (Over) Under Target Budget",
}
# QOBL-Q30: the words over the last prior year, by edition. The two before it print "Year End".
LAST_ACTUAL = {
    "2014-06-30": "FY 13 Year End Actual",
    "2014-09-30": "FY 14 Year End Actual",
    "2016-09-30": "FY 16 Year End Actual",
    "2016-12-31": "FY 16 Year End Actual",
    "2018-03-31": "FY 17 Year End Actual",
    "2021-09-30": "FY 21 Unaudited Actual",
    "2023-03-31": "FY 22 Actual",
    "2025-06-30": "FY 24 Year End Actual",
    "2026-03-31": "FY 25 Actual",
    "2026-09-30": "FY 26 Unaudited Actual **",
}
BUDGT = ("2014-09-30", "2016-09-30")
O3_LINES_AT_S8C = "7fa5d36673b7bf45705c20119d56a4134c3e89da0dab9c5fd4b83294d2d3bc6f"
# The notes of FY2026 Q3 by page (fact 20). The second line of the note on page 32 opens with
# no mark.
NOTES_FY2026_Q3 = {
    24: (
        "*Managing Director-Citizens Police Oversight Commission transferred to the Citizens "
        "Police Oversight Commission in FY26.",
        "* Department reestablished in FY26 and comprised of Special Events and City "
        "Representative offices.",
    ),
    25: (
        "*OT expenses will be transferred to the Grants Fd. at the end of the fiscal year.",
        "*OT includes $6,750,000 budgeted for 2026 special events.",
    ),
    26: ("*DHS expenses are transferred from the Grants Fd. at the end of the fiscal year.",),
    28: (
        "*Citizens Police Oversight Commission, Clean and Green, and Public Safety transferred "
        "out of MDO in FY26.",
        "*New department established in FY26.",
        "*Positions transferred from MDO in FY25.",
    ),
    29: ("*Positions transferred from DHS in FY26.",),
    30: (
        "*Managing Director-Public Safety transferred to the Office of Public Safety in FY26.",
        "*New office established under Public Safety in FY26.",
    ),
    31: (
        "*Police OT is abated as reimbursements occur. The department projects to stay within "
        "its class 100 total budget in FY26.",
    ),
    32: (
        "*Prior to FY24, this department included certain Streets department costs, as "
        "Sanitation used to be part of Streets; starting in FY24, transportation functions "
        "under Streets moved to the Transportation Fund and Streets",
        "and Sanitation were split into separate departments starting in FY26.",
        "*Managing Director-Clean and Green transferred to the Sanitation Department in FY26.",
    ),
}
FOOTER = "Note: The material in this report is preliminary"
# The labels of the three metrics: the one every edition prints, then Textract's misreadings of
# it on the scans of FY2007 Q3 and Q4, FY2008 Q2 and FY2014 Q2 (ENT-Q06), which OCR_LINE_LABELS
# dates.
METRIC_LABELS = (
    (
        "Full-Time Positions",
        "Fuß-Time Positions",
        "Full-Timo Positions",
        "Ful-Time Positions",
        "Fuß-Tlme Positions",
    ),
    (
        "Class 100 Total Oblig./Approp.",
        "Class 100 Total Obilg./Approp.",
        "Class 100 Total Obtig./Approp.",
    ),
    (
        "Class 100 Overtime Oblig./Approp.",
        "Class 100 Overtimo Oblig./Approp.",
        "Class 100 Overlime Oblig./Approp.",
        "Class 100 Overtime Oblig./Aporop.",
    ),
)


def context(edition: str) -> ParseContext:
    return parse_context(ParseJob(versions()[edition].sha256, TABLE, ()), repo())


def pages_of(run: O3Run | O3ScanRun) -> tuple[Page, ...]:
    return tuple(fixture_page(stem(run.edition, number)) for number in run.pages)


def document(run: O3Run | O3ScanRun) -> Document:
    return Document(versions()[run.edition].sha256, pages_of(run))


@cache
def parsed(edition: str) -> ParseResult:
    return parse(document(BY_EDITION[edition]), context(edition))


def table_of(edition: str) -> Table:
    result = parsed(edition)
    assert isinstance(result, Parsed), f"{edition}: {result}"
    (table,) = result.tables
    return table


def cut_of(edition: str) -> CutPages:
    result = parsed(edition)
    assert isinstance(result, Parsed), f"{edition}: {result}"
    (cut,) = result.cuts
    return cut


@cache
def parsed_document(edition: str) -> ParsedDocument:
    job = ParseJob(versions()[edition].sha256, TABLE, ())
    return run_parse_job(job, document(BY_EDITION[edition]), parse_context(job, repo()))


def checked(
    editions: tuple[str, ...], snapshot: RepoSnapshot | None = None
) -> dict[str, CheckedEdition]:
    every = check_all([parsed_document(edition) for edition in editions], snapshot or repo())
    return {
        each.version.edition.id(): each
        for each in every
        if each.dataset == TABLE and each.version.edition.id() in editions
    }


@cache
def checked_fixtures() -> dict[str, CheckedEdition]:
    return checked(tuple(run.edition for run in RUNS))


def test_each_fixture_edition_gives_its_blocks_from_its_pages_with_no_finding() -> None:
    assert len(RUNS) == 10
    assert sum(len(run.pages) for run in RUNS) == 101
    for run in RUNS:
        result = parsed(run.edition)
        assert isinstance(result, Parsed), f"{run.edition}: {result}"
        assert result.findings == (), run.edition
        table = table_of(run.edition)
        assert table.pages == run.pages, run.edition
        assert len(table.rows) == run.rows, run.edition
        declared = declared_rows(TABLE, run.edition)
        assert declared is not None
        assert {(row.key, row.kind) for row in table.rows} == set(declared), run.edition
    assert sum(run.rows for run in RUNS) == 2_496


def test_the_canary_s_fy2026_q4_gives_the_blocks_of_the_year_end_form_with_no_finding() -> None:
    run = CANARY_RUN
    result = parsed(run.edition)
    assert isinstance(result, Parsed), f"{run.edition}: {result}"
    assert result.findings == ()
    table = table_of(run.edition)
    assert (table.pages, len(table.rows), table.era) == (run.pages, run.rows, "year_end")
    assert tuple(column.name for column in table.columns) == FORMS[run.era]
    declared = declared_rows(TABLE, run.edition)
    assert declared is not None
    assert {(row.key, row.kind) for row in table.rows} == set(declared)


def test_each_block_is_its_heading_and_then_its_three_metrics() -> None:
    for run in RUNS:
        rows = table_of(run.edition).rows
        assert len(rows) % 4 == 0, run.edition
        for at in range(0, len(rows), 4):
            heading, *metrics = rows[at : at + 4]
            assert heading.kind is RowKind.HEADING, (run.edition, heading.key)
            assert heading.parent is None, (run.edition, heading.key)
            parts = dict(heading.key.parts)
            assert [row.key for row in metrics] == [
                RowKey.of(**parts, metric=metric) for metric in METRICS
            ], run.edition
            assert [row.label.text.rstrip(" .*") for row in metrics] == [
                "Full-Time Positions",
                "Class 100 Total Oblig./Approp",
                "Class 100 Overtime Oblig./Approp",
            ], (run.edition, heading.key)


def test_every_sub_block_names_its_parent_and_every_department_the_total() -> None:
    children: dict[str, set[str]] = {}
    total = RowKey.of(line="total_general_fund")
    for run in RUNS:
        for row in table_of(run.edition).rows:
            if row.kind is RowKind.HEADING:
                continue
            metric = dict(row.key.parts)["metric"]
            if row.key == RowKey.of(line="total_general_fund", metric=metric):
                assert row.parent is None, run.edition
                continue
            assert row.parent is not None, (run.edition, row.key)
            parent = dict(row.parent.parts)
            assert parent.pop("metric") == metric, (run.edition, row.key)
            section = {name: value for name, value in row.key.parts if name != "metric"}
            if RowKey.of(**parent) != total:
                assert row.kind is RowKind.BREAKDOWN, (run.edition, row.key)
                children.setdefault(str(RowKey.of(**parent)), set()).add(str(RowKey.of(**section)))
            else:
                assert row.kind is RowKind.ITEM, (run.edition, row.key)
    assert {parent: len(keys) for parent, keys in children.items()} == {
        "section=phl_dept_first_judicial_district": 4,
        "section=phl_dept_human_services": 5,
        "section=phl_dept_managing_directors_office": 4,
        "section=phl_dept_office_of_innovation_and_technology": 2,
        "section=phl_dept_office_of_public_safety": 2,
        "section=phl_dept_public_health": 8,
        "section=phl_group_streets_sanitation": 2,
    }


def test_the_captions_choose_the_form_of_table_o3() -> None:
    for run in RUNS:
        table, cut = table_of(run.edition), cut_of(run.edition)
        assert table.era == run.era, run.edition
        assert tuple(column.name for column in table.columns) == FORMS[run.era], run.edition
        assert {len(row.cells) for row in table.rows} == {len(FORMS[run.era])}, run.edition
        for page in cut.pages:
            assert page.binding.era == run.era, (run.edition, page.number)
            bound = tuple(spec.name for spec, lane in page.binding.columns if lane is not None)
            assert bound == FORMS[run.era], (run.edition, page.number)
    assert [run.era for run in RUNS].count("year_end") == 2
    june, march = BY_EDITION[edition_of("2025-06-30")], BY_EDITION[edition_of("2026-03-31")]
    for edition, pages, title, era, rows in (
        (
            edition_of("2025-03-31"),
            pages_of(june),
            {"JUNE": "MARCH", "30,": "31,"},
            "year_end",
            220,
        ),
        (
            edition_of("2026-06-30"),
            pages_of(march),
            {"MARCH": "JUNE", "31,": "30,"},
            "in_year",
            244,
        ),
    ):
        sha = versions()[edition].sha256
        moved = tuple(retitled(in_file(page, sha), title) for page in pages)
        result = parse(Document(sha, moved), context(edition))
        assert isinstance(result, Parsed), (edition, result)
        assert result.findings == (), edition
        (table,) = result.tables
        (cut,) = result.cuts
        assert table.era == era, edition
        assert tuple(column.name for column in table.columns) == FORMS[era], edition
        assert {page.binding.era for page in cut.pages} == {era}, edition
        assert len(table.rows) == rows, edition


def test_a_page_whose_title_prints_another_quarter_stops_its_edition() -> None:
    march = BY_EDITION[edition_of("2026-03-31")]
    edition = edition_of("2026-06-30")
    sha = versions()[edition].sha256
    moved = tuple(in_file(page, sha) for page in pages_of(march))
    result = parse(Document(sha, moved), context(edition))
    assert isinstance(result, Parsed), result
    assert {(f.severity, f.code, f.page) for f in result.findings} == {
        (Severity.BLOCK, "period_mismatch", page) for page in march.pages
    }


def test_a_page_that_prints_another_fiscal_year_stops_its_edition() -> None:
    june = BY_EDITION[edition_of("2025-06-30")]
    edition = edition_of("2026-06-30")
    sha = versions()[edition].sha256
    moved = tuple(retitled(in_file(page, sha), {"2025": "2026"}) for page in pages_of(june))
    result = parse(Document(sha, moved), context(edition))
    assert {(f.severity, f.code) for f in result.findings} >= {(Severity.BLOCK, "heading_mismatch")}
    assert {f.page for f in result.findings if f.code == "heading_mismatch"} == set(june.pages)


def test_each_column_of_table_o3_publishes_the_words_printed_over_it() -> None:
    for run in RUNS:
        end = run.edition.split(":")[1]
        year = context(run.edition).fiscal_year
        budget = "Budgt." if end in BUDGT else "Budget"
        printed = {
            "actual_fy3": f"FY {(year - 3) % 100:02d} Year End Actual",
            "actual_fy2": f"FY {(year - 2) % 100:02d} Year End Actual",
            "actual_fy1": LAST_ACTUAL[end],
            **{name: caption.format(budget=budget) for name, caption in CAPTIONS.items()},
        }
        published = {
            (row.column, row.caption_printed) for row in rows_of(checked_fixtures()[run.edition])
        }
        assert published == {(name, printed[name]) for name in FORMS[run.era]}, run.edition


def test_no_ink_is_lost_on_the_101_pages() -> None:
    words = 0
    for run in RUNS:
        result = parsed(run.edition)
        assert isinstance(result, Parsed), run.edition
        pages = pages_of(run)
        assert misplaced(pages, cut_of(run.edition), table_of(run.edition), result.findings) == {}
        words += sum(len(page.words) for page in pages)
    assert words == 37_324


def test_a_note_never_becomes_a_heading() -> None:
    edition = edition_of("2026-03-31")
    notes = {
        page.number: tuple(
            line.text
            for line in page.furniture
            if not line.text.startswith(FOOTER) and not line.text.isdigit()
        )
        for page in cut_of(edition).pages
    }
    assert {number: lines for number, lines in notes.items() if lines} == NOTES_FY2026_Q3
    labels = {row.label.text for row in table_of(edition).rows}
    assert not labels & {line for lines in NOTES_FY2026_Q3.values() for line in lines}
    (total,) = (
        row for row in table_of(edition).rows if row.key == RowKey.of(line="total_general_fund")
    )
    assert total.label.text == "TOTAL GENERAL FUND"


def without_heading(page: Page, heading: str) -> Page:
    (line,) = (line for line in group_lines(page) if line.text == heading)
    refs = {word.ref for word in line.words}
    return replace(page, words=tuple(word for word in page.words if word.ref not in refs))


def test_a_block_whose_heading_is_taken_away_stops_its_edition() -> None:
    run = BY_EDITION[edition_of("2026-03-31")]
    pages = tuple(
        without_heading(page, "Register of Wills") if page.number == 32 else page
        for page in pages_of(run)
    )
    job = ParseJob(versions()[run.edition].sha256, TABLE, ())
    document = run_parse_job(job, Document(job.doc_sha256, pages), parse_context(job, repo()))
    assert isinstance(document.result, Failed), document.result
    found = [f for f in document.result.findings if f.severity is Severity.BLOCK]
    assert {f.code for f in found} == {"missing_row", "duplicate_row", "duplicate_key"}
    assert {f.message for f in found if f.code == "missing_row"} == {
        f"no row prints {' or '.join(map(repr, labels))}"
        for labels in (("Register of Wills",), *METRIC_LABELS)
    }
    (checked,) = (
        each
        for each in check_all([document], repo())
        if each.dataset == TABLE and each.version.edition.id() == run.edition
    )
    assert not checked.gate.passed


def test_the_word_fixtures_of_table_o3_are_the_101_pages_of_its_ten_runs() -> None:
    names = sorted(stem(run.edition, page) for run in RUNS for page in run.pages)
    assert len(names) == 101
    for run in RUNS:
        for number, page in zip(run.pages, pages_of(run), strict=True):
            name = stem(run.edition, number)
            module = import_module(f"{FIXTURE_FOLDER.replace('/', '.')}.{name}")
            assert versions()[run.edition].sha256 == module.SHA, name
            assert page.number == number, name
            assert page.source.kind is SourceKind.TEXT_LAYER, name
            band = " ".join(line.text for line in group_lines(page)[:2])
            assert "TABLE O-3" in band, name


def test_the_lines_of_the_92_pages_of_the_nine_runs_to_fy2026_are_what_they_were() -> None:
    names = sorted(stem(run.edition, page) for run in RUNS_TO_FY2026 for page in run.pages)
    assert (len(RUNS_TO_FY2026), len(names)) == (9, 92)
    lines = [
        [name, [[*(w.ref.index for w in line.words)] for line in group_lines(fixture_page(name))]]
        for name in names
    ]
    assert hashlib.sha256(json.dumps(lines).encode()).hexdigest() == O3_LINES_AT_S8C


def test_the_form_of_each_page_binds_each_of_its_columns_to_a_lane() -> None:
    for run in RUNS:
        for page in cut_of(run.edition).pages:
            bound = [(spec.name, lane is not None) for spec, lane in page.binding.columns]
            assert bound == [(name, True) for name in FORMS[run.era]], (run.edition, page.number)


def test_the_columns_of_table_o3_have_one_description_each_on_every_row() -> None:
    table = entry(TABLE)
    fiscal_year = Window.FISCAL_YEAR
    meanings: dict[str, Meaning] = {
        "actual_fy3": Stated(Kind.ACTUAL, fiscal_year, year=-3),
        "actual_fy2": Stated(Kind.ACTUAL, fiscal_year, year=-2),
        "actual_fy1": Stated(Kind.ACTUAL, fiscal_year, year=-1),
        "ytd_target": Stated(Kind.BUDGET, Window.FISCAL_YTD, version=Version.TARGET),
        "ytd_actual": Stated(Kind.ACTUAL, Window.FISCAL_YTD),
        "ytd_variance": Derived(How.DIFFERENCE, of=("ytd_target", "ytd_actual")),
        "adopted": Stated(Kind.BUDGET, fiscal_year, version=Version.ADOPTED),
        "target": Stated(Kind.BUDGET, fiscal_year, version=Version.TARGET),
        "projection": Stated(Kind.PROJECTION, fiscal_year),
        "projection_vs_adopted": Derived(How.DIFFERENCE, of=("adopted", "projection")),
        "projection_vs_target": Derived(How.DIFFERENCE, of=("target", "projection")),
    }
    assert [era.name for era in table.eras] == [
        "in_year",
        "year_end",
        "in_year_qualified",
        "year_end_qualified",
    ]
    seen: Counter[str] = Counter()
    for era in table.eras:
        columns = FORMS[era.name]
        for scope in scopes(table, era):
            measures = table.measures(era, scope)
            assert [spec.column for spec in measures.columns] == list(columns)
            assert {spec.column: spec.meaning for spec in measures.columns} == {
                c: meanings[c] for c in columns
            }
            declared = declared_rows(TABLE, scope.edition.id())
            assert declared, scope.edition.id()
            for key, kind in declared:
                if kind is RowKind.HEADING:
                    continue
                cells = [measure_for(measures, key, column) for column in columns]
                published = [s for s in cells if not isinstance(s.meaning, NotPublished)]
                assert len(published) == len(columns), key
                assert len({description(spec.meaning) for spec in published}) == len(columns), key
                assert [spec.meaning for spec in cells] == [meanings[c] for c in columns], key
                counted = dict(key.parts)["metric"] == "positions"
                unit = ("positions", Basis.POINT) if counted else ("USD", Basis.FLOW)
                assert {(spec.unit, spec.basis, spec.scale) for spec in cells} == {(*unit, 1)}, key
            seen[era.name] += 1
    assert seen == {
        "in_year": 3 * 81,
        "year_end": 3 * 62,
        "in_year_qualified": 3 * 10,
        "year_end_qualified": 3 * 9,
    }


MARCH_2023 = "qcmr:2023-03-31:none"
ETHICS = RowKey.of(metric="positions", section="phl_dept_board_of_ethics")
POLICE_OVERSIGHT = RowKey.of(
    metric="positions", section="phl_managing_director_citizens_police_oversight_commission"
)
POSITIONS = RowKey.of(line="total_general_fund", metric="positions")


def planted(edition: str, cells: Planted) -> Document:
    pages = as_ocr(pages_of(BY_EDITION[edition]), swaps_of(table_of(edition), cells))
    return Document(versions()[edition].sha256, pages)


def parsed_o3(edition: str, cells: Planted) -> ParsedDocument:
    job = ParseJob(versions()[edition].sha256, TABLE, ())
    return run_parse_job(job, planted(edition, cells), context(edition))


def checked_o3(edition: str, cells: Planted) -> CheckedEdition:
    (each,) = [
        each
        for each in check_all([parsed_o3(edition, cells)], repo())
        if each.dataset == TABLE and each.version.edition.id() == edition
    ]
    return each


def test_an_o3_value_under_the_floor_reads_when_one_passing_exact_check_pins_it() -> None:
    table = table_of(MARCH_2023)
    (row,) = [row for row in table.rows if row.key == ETHICS]
    printed = row.cells[[c.name for c in table.columns].index("ytd_actual")]
    assert isinstance(printed, Amount) and printed.text == "9"
    for confidence in (3.0, 94.9):
        each = checked_o3(MARCH_2023, {(ETHICS, "ytd_actual"): ("9", confidence)})
        assert each.gate.passed, (confidence, codes_of(each))
        cell = cell_at(each, ETHICS, "ytd_actual")
        assert cell == replace(printed, source=SourceKind.OCR), confidence
        assert isinstance(cell, Amount) and cell.reading is Reading.DIRECT


def test_a_wrong_o3_value_under_the_floor_fails_its_checks_and_stops_its_edition() -> None:
    wrong = checked_o3(MARCH_2023, {(ETHICS, "ytd_actual"): ("8", 80.0)})
    assert not wrong.gate.passed
    assert codes_of(wrong) == [("unpinned_value", str(ETHICS))]
    assert unpinned(wrong.gate.findings) == [(ETHICS, "ytd_actual")]
    blocking = {(result.key.check_id, result.key.row) for result in wrong.gate.blocking}
    assert {("ytd_variance", ETHICS), ("departments_add_up", POSITIONS)} <= blocking


def test_the_warn_sum_of_a_departments_sub_blocks_pins_no_o3_value() -> None:
    faint = {(POLICE_OVERSIGHT, "actual_fy1"): ("13", 60.0)}
    each = checked_o3(MARCH_2023, faint)
    reading = [
        (result.key.check_id, result.severity, result.outcome)
        for result in each.report.results
        if (POLICE_OVERSIGHT, "actual_fy1")
        in {(o.row, o.column) for o in (result.total, *result.parts)}
    ]
    assert reading == [("parent_is_sub_blocks", Severity.WARN, Outcome.PASS)]
    assert codes_of(each) == [("unpinned_value", str(POLICE_OVERSIGHT))]
    assert unpinned(each.gate.findings) == [(POLICE_OVERSIGHT, "actual_fy1")]
    document = parsed_o3(MARCH_2023, faint)
    sums = ChildrenSum(
        "parent_is_sub_blocks", parents=Kinds((RowKind.ITEM,)), columns=("actual_fy1",)
    )
    report = run_checks(document.tables, (declare(TABLE, tolerance=EXACT).add(sums),))
    assert unpinned(unpinned_values([document], report)) == []


def test_the_pinned_rule_leaves_every_cell_of_the_ten_text_editions_as_it_was() -> None:
    for run in RUNS:
        pages = pages_of(run)
        assert {word.confidence for page in pages for word in page.words} == {None}, run.edition
        ctx = context(run.edition)
        assert ctx.cell_records.pinned_floor == PINNED_FLOOR, run.edition
        floorless = replace(ctx, cell_records=replace(ctx.cell_records, pinned_floor=None))
        assert parse(document(run), floorless) == parsed(run.edition), run.edition
    for each in checked_fixtures().values():
        assert "unpinned_value" not in {f.code for f in each.gate.findings}


FY2008_Q1, FY2011_Q3, FY2012_Q4, FY2013_Q1 = (run.edition for run in SCAN_RUNS)
STREETS = "phl_dept_streets"
# Fact 21: through FY2013 Streets prints these five divisions in italics, in this order.
DIVISIONS = (
    "engineering_design_and_surveying",
    "highways",
    "street_lighting",
    "traffic_engineering",
    "general_support",
)
FOOTNOTE = "(See footnote above)"
# Risk 6 of docs/plans/step-08.md: the page number in a scan's left margin, as Textract reads it.
MARGIN = re.compile(r"-?\d{1,2}-?|-|I")
CHRONIC = RowKey.of(
    line="chronic_disease_control", metric="class_100", section="phl_dept_public_health"
)
EARLY_CHILDHOOD = RowKey.of(
    line="early_childhood_youth_and_womens_health", section="phl_dept_public_health"
)
HITH = "Early Childhood, Youth & Women's Hith."
RELARDATION = "Behavioral Health Montal Relardation"
NON_REP_LINE = "non_rep_exempt_compensation_package"
NON_REP = RowKey.of(line=NON_REP_LINE)


def built_scans() -> list[O3ScanRun]:
    return [run for run in SCAN_RUNS if run.rows is not None]


def test_the_word_fixtures_of_the_o3_scans_are_the_65_pages_their_records_declare() -> None:
    runs = (*SCAN_RUNS, HELD_SCAN_RUN)
    assert sum(len(run.pages) for run in runs) == 65
    assert [(run.turn, run.era) for run in runs] == [
        (0, "in_year"),
        (90, "in_year_qualified"),
        (90, "year_end"),
        (90, "in_year_qualified"),
        (0, "in_year"),
    ]
    for run in runs:
        (declared,) = (pages for pages in context(run.edition).table_pages if pages.table == TABLE)
        assert run.pages == tuple(range(declared.first, declared.last + 1)), run.edition
        assert declared.turn == run.turn, run.edition
        for number, page in zip(run.pages, pages_of(run), strict=True):
            name = stem(run.edition, number)
            module = import_module(f"{FIXTURE_FOLDER.replace('/', '.')}.{name}")
            assert versions()[run.edition].sha256 == module.SHA, name
            assert (page.number, page.rotation) == (number, run.turn), name
            assert page.source.kind is SourceKind.OCR, name
            band = [line.text for line in group_lines(page)[:3]]
            assert band[1:] == ["QUARTERLY CITY MANAGERS REPORT", "PERSONAL SERVICES SUMMARY"], name


def blocks_of(table: Table) -> list[tuple[RowKey, list[RowKey]]]:
    starts = [at for at, row in enumerate(table.rows) if row.kind is RowKind.HEADING]
    return [
        (table.rows[first].key, [row.key for row in table.rows[first + 1 : last]])
        for first, last in itertools.pairwise([*starts, len(table.rows)])
    ]


def test_the_five_o3_scans_give_their_blocks() -> None:
    assert built_scans() == list(SCAN_RUNS)
    for run in (*built_scans(), HELD_SCAN_RUN):
        table = table_of(run.edition)
        assert (table.era, table.pages, len(table.rows)) == (run.era, run.pages, run.rows)
        declared = declared_rows(TABLE, run.edition)
        assert declared is not None
        assert {(row.key, row.kind) for row in table.rows} == set(declared), run.edition
        assert tuple(column.name for column in table.columns) == FORMS[run.era], run.edition
        assert table.rows[0].kind is RowKind.HEADING, run.edition
        for heading, metrics in blocks_of(table):
            opened = ("class_100",) if heading == NON_REP else METRICS
            parts = dict(heading.parts)
            assert metrics == [RowKey.of(**parts, metric=metric) for metric in opened], (
                run.edition,
                heading,
            )
    assert {run.edition: parsed(run.edition).findings for run in SCAN_RUNS} == {
        run.edition: () for run in SCAN_RUNS
    }


def test_the_target_of_each_o3_scan_publishes_the_whole_caption_printed_over_it() -> None:
    printed = {
        FY2008_Q1: "Target Budget",
        FY2011_Q3: "Original Target Budget",
        FY2012_Q4: "Target Budget",
        FY2013_Q1: "Original Target Budget",
    }
    every = checked(tuple(printed))
    for edition, caption in printed.items():
        published = {
            (row.kind, row.version, row.caption_printed)
            for row in rows_of(every[edition])
            if row.column == "target"
        }
        assert published == {(Kind.BUDGET, Version.TARGET, caption)}, edition
    current = tuple(
        replace(
            page,
            words=tuple(
                replace(word, text="Current") if word.text == "Original" else word
                for word in page.words
            ),
        )
        for page in pages_of(BY_EDITION[FY2013_Q1])
    )
    result = parse(Document(versions()[FY2013_Q1].sha256, current), context(FY2013_Q1))
    assert isinstance(result, Parsed), result
    (table,) = result.tables
    captions = {column.name: column.caption for column in table.columns}
    assert captions["target"] == "Current Target Budget"


def without_edition_labels(row: RowSource) -> RowSource:
    match row.labels:
        case SchemaLabels(labels=printed):
            return replace(row, labels=SchemaLabels(printed))
        case _:
            return row


def test_hith_binds_its_heading_in_the_20_scans_whose_words_print_it_and_no_other() -> None:
    qcmr = [name for name, version in versions().items() if version.edition.series == "qcmr"]
    assert len(qcmr) == 81
    binding = {
        name.split(":")[1]
        for name in qcmr
        if any(HITH in row.labels for row in context(name).schema(TABLE).rows)
    }
    assert binding == set(OCR_LINE_LABELS[HITH])
    row = table_of(FY2008_Q1).row(EARLY_CHILDHOOD)
    assert row is not None and (row.kind, row.page, row.label.text) == (RowKind.HEADING, 32, HITH)
    for run in SCAN_RUNS[1:]:
        row = table_of(run.edition).row(EARLY_CHILDHOOD)
        assert row is not None and row.label.text == "Early Childhood, Youth & Women's Hlth."
    sources = tuple(
        replace(source, rows=tuple(map(without_edition_labels, source.rows)))
        for source in repo().rows
    )
    job = ParseJob(versions()[FY2008_Q1].sha256, TABLE, ())
    ctx = parse_context(job, replace(repo(), rows=sources))
    result = parse(document(BY_EDITION[FY2008_Q1]), ctx)
    under = (
        "Full-Time Positions",
        "Class 100 Total Oblig./Approp.",
        "Class 100 Overtime Oblig./Approp.",
    )
    assert isinstance(result, Parsed), result
    assert {
        (f.severity, f.page, f.message) for f in result.findings if f.code == "unknown_row"
    } == {
        (Severity.BLOCK, 32, f"no row of the schema prints {label!r}") for label in (HITH, *under)
    }


def misspelled(page: Page, printed: str, damaged: str) -> Page:
    swaps = dict(zip(printed.split(), damaged.split(), strict=True))
    margin = margin_words(page)
    refs = {
        word.ref
        for line in group_lines(page)
        for words in ([word for word in line.words if word.ref not in margin],)
        if " ".join(word.text for word in words[: len(swaps)]) == printed
        for word in words[: len(swaps)]
    }
    return replace(
        page,
        words=tuple(
            replace(word, text=swaps[word.text]) if word.ref in refs else word
            for word in page.words
        ),
    )


def test_a_metric_label_as_textract_misreads_it_on_two_scans_still_opens_its_metric() -> None:
    run = BY_EDITION[FY2011_Q3]
    printed = [(row.key, row.cells) for row in table_of(FY2011_Q3).rows]
    sha = versions()[FY2011_Q3].sha256
    for metric, (label, *damaged) in zip(METRICS, METRIC_LABELS, strict=True):
        rows = [
            row.key
            for row in table_of(FY2011_Q3).rows
            if dict(row.key.parts).get("metric") == metric
        ]
        for spelling in damaged:
            pages = tuple(misspelled(page, label, spelling) for page in pages_of(run))
            result = parse(Document(sha, pages), context(FY2011_Q3))
            assert isinstance(result, Parsed), spelling
            (table,) = result.tables
            assert [(row.key, row.cells) for row in table.rows] == printed, spelling
            spelled = [row.key for row in table.rows if row.label.text == spelling]
            assert spelled == rows, spelling


def test_fy2013_q1_prints_the_non_rep_package_as_a_block_of_its_class_100_total_alone() -> None:
    table = table_of(FY2013_Q1)
    package = RowKey.of(line=NON_REP_LINE, metric="class_100")
    total = RowKey.of(line="total_general_fund", metric="class_100")
    rows = [
        (row.key, row.kind, row.parent, row.page, row.label.text)
        for row in table.rows
        if dict(row.key.parts).get("line") == NON_REP_LINE
    ]
    assert rows == [
        (NON_REP, RowKind.HEADING, None, 36, "Non-Rep/Exempt Compensation Package"),
        (package, RowKind.ITEM, total, 36, "Class 100 Total Oblig./Approp."),
    ]
    row = table.row(package)
    assert row is not None
    assert [getattr(cell, "text", None) for cell in row.cells] == [
        *("0",) * 8,
        "3,400,000",
        "(3,400,000)",
        "(3,400,000)",
    ]
    zoning = RowKey.of(section="phl_dept_zoning_code_commission")
    assert (zoning, [RowKey.of(**dict(zoning.parts), metric=m) for m in METRICS]) in blocks_of(
        table
    )
    report = run_checks([table], [checks_for("in_year", context(FY2013_Q1).period)])
    sums = [r for r in report.results if r.key.check_id == "departments_add_up"]
    assert len(sums) == len(METRICS) * len(IN_YEAR)
    assert {r.outcome for r in sums} == {Outcome.PASS}
    adds = {r.key for r in sums if package in {operand.row for operand in r.parts}}
    assert adds == {r.key for r in sums if r.key.row == total}
    sources = tuple(
        replace(source, rows=tuple(row for row in source.rows if row.key != NON_REP))
        for source in repo().rows
    )
    job = ParseJob(versions()[FY2013_Q1].sha256, TABLE, ())
    result = parse(
        document(BY_EDITION[FY2013_Q1]), parse_context(job, replace(repo(), rows=sources))
    )
    assert isinstance(result, Failed), result
    assert Counter(f.code for f in result.findings) == {"duplicate_key": 1, "duplicate_row": 1}


def test_streets_is_five_divisions_and_sanitation_a_department_on_the_scans() -> None:
    for run in built_scans():
        table = table_of(run.edition)
        headings = [
            parts["line"]
            for row in table.rows
            for parts in (dict(row.key.parts),)
            if row.kind is RowKind.HEADING and parts.get("section") == STREETS and "line" in parts
        ]
        assert headings == list(DIVISIONS), run.edition
        for metric in METRICS:
            total = RowKey.of(line="total_general_fund", metric=metric)
            for section in (STREETS, "phl_dept_streets_sanitation"):
                row = table.row(RowKey.of(metric=metric, section=section))
                assert row is not None and row.kind is RowKind.ITEM, (run.edition, section)
                assert row.parent == total, (run.edition, section)
            parent = RowKey.of(metric=metric, section=STREETS)
            children = [(row.key, row.kind) for row in table.rows if row.parent == parent]
            assert children == [
                (RowKey.of(line=line, metric=metric, section=STREETS), RowKind.BREAKDOWN)
                for line in DIVISIONS
            ], (run.edition, metric)
        report = run_checks([table], [checks_for(run.era, context(run.edition).period)])
        for result in report.results:
            if result.key.check_id != "departments_add_up":
                continue
            lines = {dict(operand.row.parts).get("line") for operand in result.parts}
            sections = {dict(operand.row.parts).get("section") for operand in result.parts}
            metric = dict(result.total.row.parts)["metric"]
            alone = {NON_REP_LINE} if (run.edition, metric) == (FY2013_Q1, "class_100") else set()
            assert lines == {None, *alone}, (run.edition, result.key)
            assert {STREETS, "phl_dept_streets_sanitation"} <= sections, run.edition
        streets = [
            result
            for result in report.results
            if result.key.check_id == "parent_is_sub_blocks"
            and dict(result.total.row.parts).get("section") == STREETS
        ]
        assert len(streets) == len(METRICS) * len(FORMS[run.era]), run.edition
        assert {result.severity for result in streets} == {Severity.WARN}, run.edition
        assert {
            dict(operand.row.parts)["line"] for result in streets for operand in result.parts
        } == set(DIVISIONS), run.edition


def test_see_footnote_above_is_a_note_of_its_page_and_breaks_no_block() -> None:
    found: dict[str, list[tuple[int, str]]] = {}
    for run in built_scans():
        table = table_of(run.edition)
        assert not [row.label.text for row in table.rows if "footnote" in row.label.text]
        words = {word.ref: word for page in pages_of(run) for word in page.words}
        found[run.edition] = []
        for page in cut_of(run.edition).pages:
            rows = sorted(
                (
                    (max(words[ref].box.bottom for ref in row.label_words), row)
                    for row in table.rows
                    if row.page == page.number
                ),
                key=lambda each: each[0],
            )
            for note in (line for line in page.furniture if line.text == FOOTNOTE):
                above = [row for bottom, row in rows if bottom < note.box.top][-1]
                below = table.rows[table.rows.index(above) + 1]
                parts = dict(above.key.parts)
                assert parts.pop("metric") == "overtime", (run.edition, note.box)
                assert below.kind is RowKind.HEADING, (run.edition, note.box)
                found[run.edition].append((page.number, str(RowKey.of(**parts))))
    divisions = {line: f"line={line}|section={STREETS}" for line in DIVISIONS}
    sanitation = "section=phl_dept_streets_sanitation"
    assert found == {
        FY2008_Q1: [
            (34, divisions["highways"]),
            (34, divisions["street_lighting"]),
            (35, divisions["traffic_engineering"]),
        ],
        FY2011_Q3: [
            (30, divisions["highways"]),
            (30, divisions["street_lighting"]),
            (30, divisions["traffic_engineering"]),
        ],
        FY2012_Q4: [
            (34, divisions["highways"]),
            (34, divisions["street_lighting"]),
            (34, divisions["traffic_engineering"]),
            (35, sanitation),
        ],
        FY2013_Q1: [],
    }
    printed = [
        line.text
        for page in pages_of(BY_EDITION[FY2008_Q1])
        for line in group_lines(page)
        if line.text == FOOTNOTE
    ]
    assert len(printed) == 3
    result = parsed(FY2008_Q1)
    assert not [f for f in result.findings if "footnote" in f"{f.subject} {f.message}"]


def test_a_title_whose_comma_ocr_reads_as_a_point_prints_the_period_end() -> None:
    run = BY_EDITION[FY2008_Q1]
    damaged = {
        page.number
        for page in pages_of(run)
        for line in group_lines(page)
        if "SEPTEMBER 30. 2007" in line.text
    }
    assert damaged == {25, 27, 33}
    assert "period_mismatch" not in {f.code for f in parsed(FY2008_Q1).findings}
    sha = versions()[FY2008_Q1].sha256
    for words in ({"30.": "29."}, {"2007": "2008"}):
        moved = tuple(retitled(page, words) for page in pages_of(run))
        result = parse(Document(sha, moved), context(FY2008_Q1))
        stops = {f.page for f in result.findings if f.code == "period_mismatch"}
        assert stops >= damaged, words


def margin_words(page: Page) -> frozenset[WordRef]:
    return frozenset(
        word.ref for word in page.words if word.box.x1 < 36 and MARGIN.fullmatch(word.text)
    )


def test_a_margin_digit_of_an_o3_scan_changes_no_number() -> None:
    counts = []
    for run in SCAN_RUNS:
        pages = pages_of(run)
        margins = [margin_words(page) for page in pages]
        counts.append(sum(map(len, margins)))
        bare = tuple(
            replace(page, words=tuple(word for word in page.words if word.ref not in margin))
            for page, margin in zip(pages, margins, strict=True)
        )
        result = parse(Document(versions()[run.edition].sha256, bare), context(run.edition))
        original = parsed(run.edition)
        match original:
            case Parsed():
                assert isinstance(result, Parsed), run.edition
                assert result.findings == original.findings, run.edition
                (built,) = result.tables
                printed = table_of(run.edition).rows
                rows = [(row.key, row.label.text, row.cells) for row in built.rows]
                assert rows == [(row.key, row.label.text, row.cells) for row in printed], (
                    run.edition
                )
                taken = {ref for row in printed for cell in row.cells for ref in cell_refs(cell)}
                assert not taken & set().union(*margins), run.edition
            case Failed():
                assert isinstance(result, Failed), run.edition
                assert said(result) == said(original), run.edition
    assert counts == [7, 12, 17, 13]


def said(result: Failed) -> list[tuple[str, int | None, str]]:
    return sorted(
        ((finding.code, finding.page, finding.message) for finding in result.findings), key=str
    )


def cell_refs(cell: object) -> tuple[WordRef, ...]:
    return tuple(getattr(cell, "words", ()))


def test_the_prior_year_zeros_of_chronic_disease_control_need_a_reading_in_fy2012_q4() -> None:
    run = BY_EDITION[FY2012_Q4]
    version = versions()[FY2012_Q4]
    words = {word.ref: word for page in pages_of(run) for word in page.words}
    stem = version.edition.stem()
    ids = {
        column: f"{stem}_o3_public_health_chronic_disease_control_class_100_{column}"
        for column in PRIORS
    }
    records = repo().records
    (held,) = (file for file in records.files if file.stem == stem)
    assert set(ids.values()) <= {reading.id for reading in held.readings}
    fewer = replace(held, readings=tuple(r for r in held.readings if r.id not in ids.values()))
    files = tuple(fewer if file is held else file for file in records.files)
    snapshot = replace(repo(), records=replace(records, files=files))
    job = ParseJob(version.sha256, TABLE, ())
    unread = run_parse_job(job, document(run), parse_context(job, snapshot))
    (before,) = (
        each
        for each in check_all([unread], snapshot)
        if each.dataset == TABLE and each.version.edition.id() == FY2012_Q4
    )
    confidence = {}
    for column in PRIORS:
        cell = cell_at(before, CHRONIC, column)
        assert isinstance(cell, Amount), column
        assert (cell.text, cell.reading) == ("0", Reading.DIRECT), column
        (ref,) = cell.words
        confidence[column] = round(words[ref].confidence or 0, 1)
        reading = [
            (result.key.check_id, result.severity, result.outcome)
            for result in before.report.results
            if (CHRONIC, column) in {(o.row, o.column) for o in (result.total, *result.parts)}
        ]
        assert reading == [("parent_is_sub_blocks", Severity.WARN, Outcome.PASS)], column
    assert confidence == {"actual_fy3": 88.2, "actual_fy2": 70.5, "actual_fy1": 94.1}
    assert unpinned(before.gate.findings) == sorted((CHRONIC, column) for column in PRIORS)
    after = checked((FY2012_Q4,))[FY2012_Q4]
    assert after.gate.passed, render_text(after.report, after.gate)
    for column in PRIORS:
        cell = cell_at(after, CHRONIC, column)
        assert isinstance(cell, Amount), column
        assert (cell.text, cell.reading, cell.review_id) == ("0", Reading.REVIEWED, ids[column])


# Design section 7: an alias that names editions binds in those alone. The City prints the
# first three names in those editions, and the last three are Textract's misreadings of "Dev.",
# "L & I" and "Sheriff" on the scans.
PRINTED_ALIASES = {
    "Fleet Management": {"2021-09-30"},
    "Creative Philadelphia": {"2025-03-31", "2025-06-30"},
    "Office of the Chief Admnistrative Officer": {"2016-09-30"},
}
OCR_ALIASES = {
    "City Rep. I Commerce": {"2006-12-31"},
    "City Rep. 1 Commerce": {"2007-06-30"},
    "Office of Behavioral Health/Montal Retardation Services": {"2007-06-30"},
    "Office of Housing & Community Dov.": {"2007-09-30"},
    "Board of L & 1 Review": {"2012-03-31"},
    "Sherlff": {"2010-12-31"},
}
# ENT-Q06: the spellings of Table O-3's own lines that only Textract gives, each with the pages of
# the scans whose words start a line with it. The first two are edition labels of the rows file, and
# the metrics' spellings are labels of every block (METRIC_LABELS).
OCR_LINE_LABELS = {
    HITH: {
        "2006-09-30": [30],
        "2007-03-31": [31],
        "2007-06-30": [32],
        "2007-09-30": [32],
        "2007-12-31": [29],
        "2008-03-31": [29],
        "2008-06-30": [30],
        "2008-09-30": [27],
        "2008-12-31": [27],
        "2009-03-31": [26],
        "2009-06-30": [27],
        "2009-09-30": [30],
        "2010-03-31": [28],
        "2010-09-30": [31],
        "2010-12-31": [28],
        "2011-09-30": [28],
        "2011-12-31": [31],
        "2012-03-31": [31],
        "2013-06-30": [36],
        "2013-12-31": [35],
    },
    RELARDATION: {"2007-06-30": [33]},
    "Fuß-Time Positions": {"2007-12-31": [22, 23, 26, 27, 28, 29, 30]},
    "Full-Timo Positions": {
        "2007-03-31": [31, 32],
        "2007-06-30": [26, 30, 31, 33, 35],
        "2007-12-31": [22, 23, 26],
    },
    "Ful-Time Positions": {"2007-12-31": [27]},
    "Fuß-Tlme Positions": {"2007-12-31": [32]},
    "Class 100 Total Obilg./Approp.": {"2007-12-31": [27]},
    "Class 100 Total Obtig./Approp.": {"2007-12-31": [25]},
    "Class 100 Overtimo Oblig./Approp.": {"2007-06-30": [31], "2007-12-31": [32]},
    "Class 100 Overlime Oblig./Approp.": {"2007-06-30": [30]},
    "Class 100 Overtime Oblig./Aporop.": {"2013-12-31": [35]},
}


def edition_aliases() -> dict[str, set[str]]:
    by_sha = {version.sha256: name.split(":")[1] for name, version in versions().items()}
    return {
        alias.label: {by_sha[sha] for sha in alias.editions}
        for alias in repo().registry.aliases
        if alias.editions and TABLE in alias.tables
    }


def printed_lines(pages: tuple[Page, ...]) -> set[str]:
    texts = [
        " ".join(word.text for word in line.words if word.ref not in margin)
        for page in pages
        for margin in (margin_words(page),)
        for line in group_lines(page)
    ]
    wrapped = [f"{first} {second}" for first, second in itertools.pairwise(texts)]
    return {normalize_label(text) for text in (*texts, *wrapped)}


def starts_a_line(lines: set[str], label: str) -> bool:
    norm = f"{normalize_label(label)} "
    return any(f"{text} ".startswith(norm) for text in lines)


def test_each_ocr_spelling_of_a_metric_is_dated_by_the_scans_that_print_it() -> None:
    spelled = {label for labels in METRIC_LABELS for label in labels[1:]}
    assert spelled == set(OCR_LINE_LABELS) - {HITH, RELARDATION}


def test_each_edition_alias_of_table_o3_binds_in_the_editions_it_names_alone() -> None:
    assert edition_aliases() == PRINTED_ALIASES | OCR_ALIASES
    qcmr = [name for name, version in versions().items() if version.edition.series == "qcmr"]
    assert len(qcmr) == 81
    schemas = {name: context(name).schema(TABLE) for name in qcmr}
    runs = (*RUNS, *SCAN_RUNS)
    printed = {run.edition: printed_lines(pages_of(run)) for run in runs} | {
        name: printed_lines(document_of_fy2007(name, TABLE).pages) for name in FY2007
    }
    for label, ends in (PRINTED_ALIASES | OCR_ALIASES).items():
        years = {context(edition_of(end)).fiscal_year for end in ends}
        binding = {
            name.split(":")[1]
            for name, schema in schemas.items()
            if any(label in row.labels for row in schema.rows)
            if label in OCR_ALIASES or context(name).fiscal_year in years
        }
        assert binding == ends, label
        printing = {
            edition.split(":")[1]
            for edition, lines in printed.items()
            if context(edition).fiscal_year in years and normalize_label(label) in lines
        }
        assert printing == {end for end in ends if edition_of(end) in printed}, label

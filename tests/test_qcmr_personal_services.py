import hashlib
import json
from collections import Counter
from dataclasses import replace
from functools import cache
from importlib import import_module

from packages.checkedtables.tests.ink import misplaced
from packages.datadesk.tests.fixtures.o3 import RUNS, O3Run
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
from checkedtables.kinds import SourceKind
from checkedtables.lines import group_lines
from checkedtables.pipeline import CutPages
from checkedtables.table import RowKey, RowKind, Severity, Table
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
from datadesk.core.tables.catalog import PINNED_FLOOR, entry
from datadesk.core.tables.qcmr_personal_services import TABLE, parse
from datadesk.core.vocab import How, Kind, Version, Window
from datadesk.shell.cli import FIXTURE_FOLDER

BY_EDITION = {run.edition: run for run in RUNS}
PRIORS = ("actual_fy3", "actual_fy2", "actual_fy1")
FULL_YEAR = ("adopted", "target", "projection", "projection_vs_adopted", "projection_vs_target")
IN_YEAR = (*PRIORS, "ytd_target", "ytd_actual", "ytd_variance", *FULL_YEAR)
YEAR_END = (*PRIORS, *FULL_YEAR)
FORMS = {"in_year": IN_YEAR, "year_end": YEAR_END}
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


def context(edition: str) -> ParseContext:
    return parse_context(ParseJob(versions()[edition].sha256, TABLE, ()), repo())


def pages_of(run: O3Run) -> tuple[Page, ...]:
    return tuple(fixture_page(stem(run.edition, number)) for number in run.pages)


def document(run: O3Run) -> Document:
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
    assert len(RUNS) == 9
    assert sum(len(run.pages) for run in RUNS) == 92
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
    assert sum(run.rows for run in RUNS) == 2_252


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


def test_no_ink_is_lost_on_the_92_pages() -> None:
    words = 0
    for run in RUNS:
        result = parsed(run.edition)
        assert isinstance(result, Parsed), run.edition
        pages = pages_of(run)
        assert misplaced(pages, cut_of(run.edition), table_of(run.edition), result.findings) == {}
        words += sum(len(page.words) for page in pages)
    assert words == 33_456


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
        f"no row prints {label!r}"
        for label in (
            "Register of Wills",
            "Full-Time Positions",
            "Class 100 Total Oblig./Approp.",
            "Class 100 Overtime Oblig./Approp.",
        )
    }
    (checked,) = (
        each
        for each in check_all([document], repo())
        if each.dataset == TABLE and each.version.edition.id() == run.edition
    )
    assert not checked.gate.passed


def test_the_word_fixtures_of_table_o3_are_the_92_pages_of_its_nine_runs() -> None:
    names = sorted(stem(run.edition, page) for run in RUNS for page in run.pages)
    assert len(names) == 92
    for run in RUNS:
        for number, page in zip(run.pages, pages_of(run), strict=True):
            name = stem(run.edition, number)
            module = import_module(f"{FIXTURE_FOLDER.replace('/', '.')}.{name}")
            assert versions()[run.edition].sha256 == module.SHA, name
            assert page.number == number, name
            assert page.source.kind is SourceKind.TEXT_LAYER, name
            band = " ".join(line.text for line in group_lines(page)[:2])
            assert "TABLE O-3" in band, name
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
    assert [era.name for era in table.eras] == ["in_year", "year_end"]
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
    assert seen == {"in_year": 3 * 76, "year_end": 3 * 61}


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


def test_the_pinned_rule_leaves_every_cell_of_the_nine_text_editions_as_it_was() -> None:
    assert entry(TABLE).pinned_floor == PINNED_FLOOR
    for run in RUNS:
        pages = pages_of(run)
        assert {word.confidence for page in pages for word in page.words} == {None}, run.edition
        ctx = context(run.edition)
        assert ctx.cell_records.pinned_floor == PINNED_FLOOR, run.edition
        floorless = replace(ctx, cell_records=replace(ctx.cell_records, pinned_floor=None))
        assert parse(document(run), floorless) == parsed(run.edition), run.edition
    for each in checked_fixtures().values():
        assert "unpinned_value" not in {f.code for f in each.gate.findings}

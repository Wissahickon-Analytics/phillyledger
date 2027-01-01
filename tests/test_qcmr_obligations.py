import hashlib
import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache
from importlib import import_module
from itertools import combinations, pairwise
from pathlib import Path

from packages.checkedtables.tests.ink import misplaced
from packages.datadesk.tests.fixtures.o2 import RUNS, RUNS_TO_FY2026, O2Run
from packages.datadesk.tests.fixtures.scans import RUNS as SCANS
from packages.datadesk.tests.fixtures.scans import ScanRun
from tests.test_fy2007_pages import FY2007
from tests.test_fy2007_pages import parsed as parsed_of_fy2007
from tests.test_p1_pages import fixture_page
from tests.test_registry_data import versions
from tests.test_table_catalog import declared_rows, scopes

from checkedtables.cells import Amount, Blank, Cell, Reading, Unreadable
from checkedtables.checks.dsl import EXACT, PerOperand, RowDifference, Tolerance, declare
from checkedtables.checks.engine import Outcome, run_checks
from checkedtables.kinds import Grade, SourceKind
from checkedtables.lines import group_lines
from checkedtables.pipeline import CutPages
from checkedtables.records import CellReading, PanelReading, ReviewedReading
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.table import Finding, Row, RowKey, Severity, Table, TableId
from checkedtables.text import normalize_label
from checkedtables.words import Document, Page, Word
from datadesk.core.checks.run import CheckedEdition, check_all, unpinned_values
from datadesk.core.context import (
    ParseContext,
    Parsed,
    ParsedDocument,
    ParseResult,
    RepoSnapshot,
    Waiting,
)
from datadesk.core.domain import Period
from datadesk.core.measures import (
    Derived,
    Meaning,
    NotPublished,
    Stated,
    description,
    measure_for,
)
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.records import EditionNote, NoteKind, lane_box
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_obligations import ERAS, TABLE, parse
from datadesk.core.vocab import How, Kind, Version, Window
from datadesk.shell.cli import FIXTURE_FOLDER
from datadesk.shell.gather import gather_repo

REPO = Path(__file__).parents[1]
BY_EDITION = {run.edition: run for run in RUNS}
NINE = (
    "prior_actual",
    "ytd_target",
    "ytd_actual",
    "ytd_variance",
    "adopted",
    "target",
    "projection",
    "projection_vs_adopted",
    "projection_vs_target",
)
YEAR_END = ("prior_actual", "adopted", "target", "projection", *NINE[-2:])
FORMS = {"nine": NINE, "year_end": YEAR_END}
CAPTIONS = {
    "ytd_target": "TARGET BUDGET PLAN",
    "ytd_actual": "ACTUAL",
    "ytd_variance": "ACTUAL (OVER) UNDER TARGET BUDGET",
    "adopted": "ORIGINAL ADOPTED BUDGET",
    "target": "TARGET BUDGET",
    "projection": "CURRENT PROJECTION",
    "projection_vs_adopted": "CURRENT PROJECTION{mark} (OVER) UNDER ADOPTED BUDGET",
    "projection_vs_target": "CURRENT PROJECTION{mark} (OVER) UNDER TARGET",
}
# QOBL-Q48: the editions that print the mark "(11)" in the heading over the two differences.
MARKED = ("2025-09-30", "2025-12-31", "2026-03-31")
UNAUDITED = (
    *(f"{year}-{end}" for year in (2016, *range(2018, 2026)) for end in ("09-30", "12-31")),
    "2026-09-30",
)
# The lines of the 103 pages of Table O-2, as `group_lines` gives them at the head of S8-B.
O2_LINES_AT_S8B = "29b4bf3181bfeb18c88a30c33634a5b052d666a325958aa01583acb2dfeaf22a"
# Each edition, as (before, after), where a row of the rows file starts or stops printing.
SEAMS = (
    ("2014-06-30", "2014-09-30"),
    ("2015-06-30", "2015-09-30"),
    ("2016-06-30", "2016-09-30"),
    ("2016-09-30", "2016-12-31"),
    ("2017-06-30", "2017-09-30"),
    ("2017-09-30", "2017-12-31"),
    ("2018-06-30", "2018-09-30"),
    ("2019-06-30", "2019-09-30"),
    ("2020-06-30", "2020-09-30"),
    ("2021-06-30", "2021-09-30"),
    ("2022-06-30", "2022-09-30"),
    ("2023-06-30", "2023-09-30"),
    ("2024-06-30", "2024-09-30"),
    ("2025-06-30", "2025-09-30"),
    ("2025-12-31", "2026-03-31"),
    ("2026-06-30", "2026-09-30"),
)
# The labels each department prints, with the first and last edition of each, for the
# departments of fact 17, of F049, of risk 5 and of the reserves that Finance administers.
LABEL_RUNS: dict[str, list[tuple[str, str, str]]] = {
    "dept=phl_dept_commerce": [("2014-03-31", "2026-09-30", "Commerce")],
    "dept=phl_dept_streets": [("2014-03-31", "2016-06-30", "Streets-Transportation")],
    "dept=phl_dept_streets_sanitation": [
        ("2014-03-31", "2016-06-30", "Streets-Sanitation"),
        ("2025-09-30", "2026-09-30", "Sanitation"),
    ],
    "dept=phl_group_streets_sanitation": [("2016-09-30", "2025-06-30", "Streets")],
    "dept=phl_dept_neighborhood_community_action_centers": [
        ("2025-09-30", "2026-09-30", "Mayor's Office-Neighborhood Community Action Centers")
    ],
    "dept=phl_dept_mayors_office_of_community_empowerment_and_oppo": [
        ("2014-09-30", "2026-09-30", "Mayor's Office-Comm. Empowerment & Opp.")
    ],
    "dept=phl_dept_office_of_behavioral_health_and_intellectual_dis": [
        ("2014-03-31", "2016-06-30", "Off. of Behavioral Hlth & Intellectual disAbility"),
        ("2016-09-30", "2026-09-30", "Office of Behavioral Hlth & Intellectual disAbility"),
    ],
    "dept=phl_dept_art_museum": [("2014-03-31", "2026-09-30", "Art Museum Subsidy")],
    "dept=phl_dept_labor_mayors_office_of": [
        ("2014-03-31", "2016-06-30", "Labor Relations"),
        ("2016-09-30", "2026-09-30", "Labor"),
    ],
    "dept=phl_dept_office_of_the_chief_administrative_officer": [
        ("2016-09-30", "2026-09-30", "Office of the Chief Administrative Officer")
    ],
    "dept=phl_managing_director_citizens_police_oversight_commission": [
        ("2022-09-30", "2025-06-30", "Managing Director-Citizens Police Oversight Commission"),
        ("2025-09-30", "2026-06-30", "Managing Director-Citizens Police Oversight Com."),
    ],
    "dept=phl_dept_citizens_police_oversight_commission": [
        ("2025-09-30", "2026-09-30", "Citizens Police Oversight Commission")
    ],
    "dept=phl_dept_fleet_management": [
        ("2014-03-31", "2021-09-30", "Fleet Management"),
        ("2021-12-31", "2026-09-30", "Fleet Services"),
    ],
    "dept=phl_dept_fleet_vehicle_lease_purchase": [
        ("2014-03-31", "2021-09-30", "Fleet Management - Vehicle Purchases"),
        ("2021-12-31", "2026-09-30", "Fleet Services - Vehicle Purchases"),
    ],
    "dept=phl_dept_office_of_arts_and_culture": [
        ("2014-03-31", "2021-06-30", "Office of Arts and Culture"),
        ("2024-09-30", "2024-12-31", "Office of Arts and Culture"),
        ("2025-03-31", "2026-09-30", "Creative Philadelphia"),
    ],
    "dept=phl_finance_federal_grant_reserve": [
        ("2017-09-30", "2021-06-30", "Finance-Federal Grant Reserve")
    ],
    "dept=phl_finance_recession_reserve": [
        ("2021-09-30", "2022-06-30", "Finance-Recession Reserve and Reopening"),
        ("2022-09-30", "2024-06-30", "Finance-Recession and Inflation Reserve and Reopening"),
    ],
    "dept=phl_finance_federal_reserve": [
        ("2024-09-30", "2024-09-30", "Finance-Grant Match"),
        ("2024-12-31", "2025-03-31", "Finance-Grant Match and Federal Reserve"),
        ("2025-06-30", "2025-06-30", "Finance-Federal Uncertainty"),
        ("2025-09-30", "2026-09-30", "Finance-Federal Reserve"),
    ],
}


@cache
def repo() -> RepoSnapshot:
    snapshot = gather_repo(REPO)
    assert isinstance(snapshot, RepoSnapshot), snapshot
    return snapshot


def stem(edition: str, page: int) -> str:
    return f"qcmr_{edition.split(':')[1].replace('-', '_')}_p{page}"


def context(edition: str) -> ParseContext:
    return parse_context(ParseJob(versions()[edition].sha256, TABLE, ()), repo())


def pages_of(run: O2Run) -> tuple[Page, ...]:
    return tuple(fixture_page(stem(run.edition, number)) for number in run.pages)


def document(run: O2Run) -> Document:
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


def in_file(page: Page, sha: Sha256) -> Page:
    words = tuple(replace(word, ref=replace(word.ref, doc_sha256=sha)) for word in page.words)
    return replace(page, doc_sha256=sha, words=words)


def edition_of(end: str) -> str:
    return f"qcmr:{end}:none"


def test_the_nine_columns_of_table_o2_have_nine_descriptions() -> None:
    table = entry(TABLE)
    fiscal_year = Stated(Kind.ACTUAL, Window.FISCAL_YEAR, year=-1)
    meanings: dict[str, Meaning] = {
        "prior_actual": fiscal_year,
        "ytd_target": Stated(Kind.BUDGET, Window.FISCAL_YTD, version=Version.TARGET),
        "ytd_actual": Stated(Kind.ACTUAL, Window.FISCAL_YTD),
        "ytd_variance": Derived(How.DIFFERENCE, of=("ytd_target", "ytd_actual")),
        "adopted": Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.ADOPTED),
        "target": Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.TARGET),
        "projection": Stated(Kind.PROJECTION, Window.FISCAL_YEAR),
        "projection_vs_adopted": Derived(How.DIFFERENCE, of=("adopted", "projection")),
        "projection_vs_target": Derived(How.DIFFERENCE, of=("target", "projection")),
    }
    assert [era.name for era in table.eras] == ["nine", "year_end"]
    seen = {}
    for era, columns in zip(table.eras, (NINE, YEAR_END), strict=True):
        assert tuple(column.name for column in era.columns) == columns
        for scope in scopes(table, era):
            measures = table.measures(era, scope)
            specs = measures.columns
            assert [spec.column for spec in specs] == list(columns)
            assert [s.column for s in specs if isinstance(s.meaning, NotPublished)] == []
            assert {spec.column: spec.meaning for spec in specs} == {
                c: meanings[c] for c in columns
            }
            assert {(spec.unit, spec.scale) for spec in specs} == {("USD", 1)}
            declared = declared_rows(TABLE, scope.edition.id())
            assert declared, scope.edition.id()
            for key, _ in declared:
                cells = [measure_for(measures, key, column) for column in columns]
                assert len({description(spec.meaning) for spec in cells}) == len(columns), key
            seen[era.name] = seen.get(era.name, 0) + 1
    assert seen == {"nine": 3 * 81, "year_end": 3 * 62}


def test_the_captions_choose_the_form_of_table_o2() -> None:
    for run in RUNS:
        table, cut = table_of(run.edition), cut_of(run.edition)
        assert table.era == run.era, run.edition
        assert tuple(column.name for column in table.columns) == FORMS[run.era], run.edition
        assert {len(row.cells) for row in table.rows} == {len(FORMS[run.era])}, run.edition
        for page in cut.pages:
            assert page.binding.era == run.era, (run.edition, page.number)
            bound = tuple(spec.name for spec, lane in page.binding.columns if lane is not None)
            assert bound == FORMS[run.era], (run.edition, page.number)
    assert {run.era for run in RUNS if run.edition.endswith("-06-30:none")} == {"year_end"}
    assert {run.era for run in RUNS if not run.edition.endswith("-06-30:none")} == {"nine"}
    march, june = BY_EDITION[edition_of("2017-03-31")], BY_EDITION[edition_of("2017-06-30")]
    for edition, pages, title, era in (
        (june.edition, pages_of(march), {"MARCH": "JUNE", "31,": "30,"}, "nine"),
        (march.edition, pages_of(june), {"JUNE": "MARCH", "30,": "31,"}, "year_end"),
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
        assert len(table.rows) == 98, edition


def scan_words(edition: str) -> Document:
    (run,) = [run for run in SCANS if run.edition == edition]
    pages = tuple(fixture_page(stem(edition, number)) for number in run.o2_pages)
    return Document(versions()[edition].sha256, pages)


@cache
def scan_document(edition: str) -> ParsedDocument:
    doc = scan_words(edition)
    return run_parse_job(ParseJob(doc.sha256, TABLE, ()), doc, context(edition))


def scan_parsed(run: ScanRun) -> ParseResult:
    result = scan_document(run.edition).result
    assert not isinstance(result, Waiting), run.edition
    return result


def scan_table(run: ScanRun) -> Table:
    result = scan_parsed(run)
    assert isinstance(result, Parsed), (run.edition, result)
    (table,) = result.tables
    return table


def test_the_captions_choose_the_form_of_table_o2_on_the_scans() -> None:
    forms = {}
    for run in SCANS:
        result = scan_parsed(run)
        assert isinstance(result, Parsed), (run.edition, result)
        (table,), (cut,) = result.tables, result.cuts
        assert table.era == run.o2_form, run.edition
        assert tuple(column.name for column in table.columns) == FORMS[run.o2_form], run.edition
        assert cut.pages and {page.number for page in cut.pages} <= set(run.o2_pages)
        for page in cut.pages:
            assert page.binding.era == run.o2_form, (run.edition, page.number)
            bound = tuple(spec.name for spec, lane in page.binding.columns if lane is not None)
            assert bound == FORMS[run.o2_form], (run.edition, page.number)
        forms[run.edition.split(":")[1]] = len(table.columns)
    assert forms["2010-06-30"] == 9
    assert {end: n for end, n in forms.items() if end.endswith("-06-30")} == {
        "2008-06-30": 9,
        "2009-06-30": 9,
        "2010-06-30": 9,
        "2011-06-30": 6,
        "2012-06-30": 6,
        "2013-06-30": 6,
    }
    assert {n for end, n in forms.items() if not end.endswith("-06-30")} == {9}
    assert len(forms) == len(SCANS) == 26


def test_each_column_of_the_skewed_scan_of_fy2013_q2_is_one_lane() -> None:
    (run,) = [run for run in SCANS if run.edition == "qcmr:2012-12-31:none"]
    result = scan_parsed(run)
    assert isinstance(result, Parsed), result
    (cut,) = result.cuts
    assert [page.number for page in cut.pages] == list(run.o2_pages)
    for page in cut.pages:
        lanes = [lane for _, lane in page.binding.columns]
        assert all(lane is not None for lane in lanes), page.number
        assert len(lanes) == 9, page.number


def test_the_pension_row_of_fy2012_q1_holds_each_word_in_the_column_printed_over_it() -> None:
    (run,) = [run for run in SCANS if run.edition == "qcmr:2011-09-30:none"]
    (row,) = [
        row
        for row in scan_table(run).rows
        if row.key == RowKey.of(dept="phl_dept_finance_employee_benefits", line="pension")
    ]
    page = fixture_page(stem(run.edition, 18))
    at = {word.ref: round(word.box.x0, 1) for word in page.words}
    cells = dict(zip(FORMS[run.o2_form], row.cells, strict=True))
    for column, printed, x0 in (
        ("ytd_target", "-7841215", 304.5),
        ("ytd_actual", "-7841215", 352.1),
        ("ytd_variance", "0", 425.3),
    ):
        cell = cells[column]
        assert isinstance(cell, Amount), (column, cell)
        assert cell.printed == Decimal(printed), column
        assert [at[ref] for ref in cell.words] == [x0], column


def test_the_prisons_row_of_fy2008_q1_holds_the_words_printed_on_its_line() -> None:
    (run,) = [run for run in SCANS if run.edition == "qcmr:2007-09-30:none"]
    (row,) = [row for row in scan_table(run).rows if row.key == RowKey.of(dept="phl_dept_prisons")]
    printed = [
        "208,401,291",
        "114,899,600",
        "101,852,562",
        "13,047,038",
        "218,534,089",
        "218,534,089",
        "219,034,089",
        "(500,000)",
        "(500,000)",
    ]
    texts = [cell.text if isinstance(cell, Amount | Unreadable) else cell for cell in row.cells]
    assert row.page == 24
    assert texts == printed


def test_every_o2_row_of_the_scans_binds() -> None:
    for run in SCANS:
        result = scan_parsed(run)
        assert isinstance(result, Parsed), (run.edition, result)
        unbound = [f for f in result.findings if f.code in {"missing_row", "unknown_row"}]
        assert unbound == [], run.edition


SEPTEMBER_2007 = edition_of("2007-09-30")
UNREAD_LABELS = {
    RowKey.of(dept="phl_dept_historical_commission"): (23, "Historical Commission"),
    RowKey.of(dept="phl_dept_human_services"): (23, "Human Services"),
    RowKey.of(dept="phl_dept_managing_directors_office"): (24, "Managing Director (MDO)"),
    RowKey.of(dept="phl_dept_office_of_homeless_services"): (24, "Office of Supportive Housing"),
    RowKey.of(dept="phl_dept_police"): (24, "Police"),
    RowKey.of(dept="phl_dept_public_property"): (24, "Public Property"),
}
# OCR reads three words of the label of the seventh shaded row. An alias of the edition binds it.
INFORMATION = RowKey.of(dept="phl_dept_office_of_innovation_and_technology")


def test_table_o2_of_fy2008_q1_binds_its_101_rows() -> None:
    result = scan_document(SEPTEMBER_2007).result
    assert isinstance(result, Parsed), result
    (table,) = result.tables
    assert (len(table.rows), len(table.columns)) == (101, 9)
    assert {(row.key, row.kind) for row in table.rows} == set(
        declared_rows(TABLE, SEPTEMBER_2007) or ()
    )
    assert Counter(each.code for each in result.findings) == {"unreadable_cell": 11}
    services = RowKey.of(dept="phl_dept_human_services")
    assert len([row for row in table.rows if row.parent == services]) == 5
    printed = {row.key: (row.page, row.label.printed) for row in table.rows}
    assert {key: printed[key] for key in UNREAD_LABELS} == UNREAD_LABELS


def test_the_ocr_spelling_of_prevention_is_a_label_of_fy2008_q1_and_of_no_other_edition() -> None:
    qcmr = [name for name, version in versions().items() if version.edition.series == "qcmr"]
    assert len(qcmr) == 81
    spelling = "Community Based Provention Services"
    assert [
        name
        for name in qcmr
        if any(spelling in row.labels for row in context(name).schema(TABLE).rows)
    ] == [SEPTEMBER_2007]


def test_each_row_that_took_a_label_sits_where_the_later_reports_of_fy2008_print_it() -> None:
    noted = [
        note.row for note in context(SEPTEMBER_2007).notes if note.kind is NoteKind.LABEL_UNREAD
    ]
    assert noted == list(UNREAD_LABELS)

    def neighbours(end: str) -> dict[RowKey, tuple[RowKey, RowKey]]:
        ((table,),) = [scan_document(edition_of(end)).tables]
        keys = [row.key for row in table.rows]
        at = {key: keys.index(key) for key in UNREAD_LABELS}
        return {key: (keys[i - 1], keys[i + 1]) for key, i in at.items()}

    here = neighbours("2007-09-30")
    assert not {key for pair in here.values() for key in pair} & set(UNREAD_LABELS)
    for end in ("2007-12-31", "2008-03-31", "2008-06-30"):
        assert neighbours(end) == here, end


def test_each_null_reading_of_a_shaded_cell_has_the_box_of_its_lane_and_line() -> None:
    ctx = context(SEPTEMBER_2007)
    nothing = [each for each in ctx.cell_records.readings if not each.seen]
    kept = tuple(each for each in ctx.cell_records.readings if each.seen)
    doc = scan_words(SEPTEMBER_2007)
    blank = run_parse_job(
        ParseJob(doc.sha256, TABLE, ()),
        doc,
        replace(ctx, cell_records=replace(ctx.cell_records, readings=kept)),
    ).result
    assert isinstance(blank, Parsed), blank
    (cut,) = blank.cuts
    pages = {page.number: page for page in cut.pages}
    worked_out = {}
    for row in blank.tables[0].rows:
        for name, cell in zip(NINE, row.cells, strict=True):
            if not isinstance(cell, Blank):
                continue
            assert row.key in {*UNREAD_LABELS, INFORMATION}
            lane = lane_box(pages[row.page], row, name)
            assert lane is not None
            sides = (lane.x0 + 1, lane.top, lane.x1 - 1, lane.bottom)
            worked_out[row.key, name] = (row.page, Box(*(round(side, 2) for side in sides)))
    at = {each.id: (each.page, each.box) for each in nothing}
    assert len(at) == len(nothing) == len(worked_out) == 50
    taken = {
        (row.key, name): at.pop(cell.accepted_by)
        for row in scan_document(SEPTEMBER_2007).tables[0].rows
        for name, cell in zip(NINE, row.cells, strict=True)
        if isinstance(cell, Unreadable) and cell.accepted_by in at
    }
    assert taken == worked_out
    assert {each.reading for each in nothing} == {None}


def test_a_dash_is_read_in_no_cell_of_table_o2_that_ocr_read_no_word_in() -> None:
    ctx = context(SEPTEMBER_2007)
    (first, *_) = [each for each in ctx.cell_records.readings if not each.seen]
    assert isinstance(first, ReviewedReading)
    readings = tuple(
        replace(each, reading="--") if each is first else each for each in ctx.cell_records.readings
    )
    doc = scan_words(SEPTEMBER_2007)
    job = ParseJob(doc.sha256, TABLE, ())
    records = replace(ctx, cell_records=replace(ctx.cell_records, readings=readings))
    before = scan_document(SEPTEMBER_2007).result
    result = run_parse_job(job, doc, records).result
    assert isinstance(before, Parsed) and isinstance(result, Parsed)
    added = Counter(each.code for each in result.findings)
    added.subtract(Counter(each.code for each in before.findings))
    assert +added == {"reading_refused": 1, "unreadable_cell": 1}


def out_of_lane(table: Table, cut: CutPages, doc: Document, names: Sequence[str]) -> list[str]:
    words = {word.ref: word for page in doc.pages for word in page.words}
    captions = {"prior_actual": "FY 07 ACTUAL"} | {
        name: caption.format(mark="") for name, caption in CAPTIONS.items()
    }
    heading = "CURRENT PROJECTION (OVER) UNDER "
    faults = []
    for page in cut.pages:
        lanes = [lane for _, lane in page.binding.columns]
        printed = [word for line in page.header[-3:] for word in line.words]
        assert printed[0].text == "TARGET"
        over = [
            " ".join(word.text for word in printed if lane and lane.x0 <= middle(word) <= lane.x1)
            for lane in lanes
        ]
        shared = " ".join(word.text for word in printed if lanes[7] and middle(word) >= lanes[7].x0)
        if shared != f"{heading}ADOPTED BUDGET TARGET":
            faults.append(f"{page.number} {shared}")
        for name, text in zip(names, over, strict=True):
            own = captions[name].removeprefix(heading)
            if not (text.endswith(own) if own != captions[name] else text == own):
                faults.append(f"{page.number} {name} {text}")
        faults += (
            f"{page.number} {row.key} {name}"
            for row in table.rows
            if row.page == page.number
            for name, lane, cell in zip(names, lanes, row.cells, strict=True)
            for ref in getattr(cell, "words", ())
            if lane is None or not lane.x0 <= middle(words[ref]) <= lane.x1
        )
    return faults


def middle(word: Word) -> float:
    return (word.box.x0 + word.box.x1) / 2


def test_each_column_of_table_o2_of_fy2008_q1_sits_under_its_printed_caption() -> None:
    document = scan_document(SEPTEMBER_2007)
    assert isinstance(document.result, Parsed)
    (table,), (cut,) = document.result.tables, document.result.cuts
    assert tuple(column.name for column in table.columns) == NINE
    for page in cut.pages:
        assert tuple(spec.name for spec, _ in page.binding.columns) == NINE
        lanes = [lane for _, lane in page.binding.columns if lane is not None]
        assert len(lanes) == 9 and lanes == sorted(lanes, key=lambda lane: lane.x0)
    later = {
        tuple((column.name, column.caption) for column in each.tables[0].columns)
        for each in map(scan_document, map(edition_of, ("2007-12-31", "2008-03-31", "2008-06-30")))
    }
    assert later == {tuple((column.name, column.caption) for column in table.columns)}
    assert out_of_lane(table, cut, document.doc, NINE) == []
    for one, other in combinations(NINE, 2):
        swapped = [{one: other, other: one}.get(name, name) for name in NINE]
        assert out_of_lane(table, cut, document.doc, swapped), (one, other)


def retitled(page: Page, words: dict[str, str]) -> Page:
    (title,) = (line for line in group_lines(page) if "PERIOD ENDING" in line.text)
    refs = {word.ref for word in title.words}
    return replace(
        page,
        words=tuple(
            replace(word, text=words.get(word.text, word.text)) if word.ref in refs else word
            for word in page.words
        ),
    )


def test_each_column_of_table_o2_publishes_the_words_printed_over_it() -> None:
    for run in RUNS:
        end = run.edition.split(":")[1]
        year = context(run.edition).fiscal_year - 1
        actual = "UNAUDITED ACTUAL" if end in UNAUDITED else "ACTUAL"
        mark = " (11)" if end in MARKED else ""
        printed = {
            "prior_actual": f"FY {year % 100 if year < 2015 else year} {actual}",
            **{name: caption.format(mark=mark) for name, caption in CAPTIONS.items()},
        }
        captions = {column.name: column.caption for column in table_of(run.edition).columns}
        assert captions == {name: printed[name] for name in FORMS[run.era]}, run.edition
        for page in cut_of(run.edition).pages:
            assert dict(page.binding.captions) == captions, (run.edition, page.number)


def test_each_text_edition_gives_its_rows_from_its_pages_with_no_finding() -> None:
    assert len(RUNS) == 51
    assert sum(len(run.pages) for run in RUNS) == 106
    for run in RUNS:
        result = parsed(run.edition)
        assert isinstance(result, Parsed), f"{run.edition}: {result}"
        table = table_of(run.edition)
        assert result.findings == (), run.edition
        assert table.pages == run.pages, run.edition
        assert len(table.rows) == run.rows, run.edition
        declared = declared_rows(TABLE, run.edition)
        assert declared is not None
        assert {(row.key, row.kind) for row in table.rows} == set(declared), run.edition
    assert sum(run.rows for run in RUNS) == 4_520


def test_no_ink_is_lost_on_the_106_pages() -> None:
    words = 0
    for run in RUNS:
        result = parsed(run.edition)
        assert isinstance(result, Parsed), run.edition
        pages = pages_of(run)
        assert misplaced(pages, cut_of(run.edition), table_of(run.edition), result.findings) == {}
        words += sum(len(page.words) for page in pages)
    assert words == 59_698


def test_each_seam_of_a_row_is_held_by_the_fixtures_of_both_its_editions() -> None:
    keys = {run.edition: {row.key for row in table_of(run.edition).rows} for run in RUNS}
    seams = tuple(
        (before.edition.split(":")[1], after.edition.split(":")[1])
        for before, after in pairwise(RUNS)
        if keys[before.edition] != keys[after.edition]
    )
    assert seams == SEAMS
    held = {path.stem for path in Path(FIXTURE_FOLDER).glob("qcmr_*.py")}
    for before, after in seams:
        for end in (before, after):
            run = BY_EDITION[edition_of(end)]
            assert {stem(run.edition, page) for page in run.pages} <= held, end


SEPTEMBER_2026 = edition_of("2026-09-30")
UNASSIGNED = RowKey.of(line="unassigned")
# Rows of docs/plans/fy2027-q1.md, "The rows that changed".
ENDED = {
    RowKey.of(dept=dept)
    for dept in (
        "phl_dept_mayors_office_scholarships",
        "phl_managing_director_citizens_police_oversight_commission",
        "phl_managing_director_clean_and_green",
        "phl_managing_director_public_safety",
    )
}


def test_o2_of_september_2026_binds_88_rows() -> None:
    result = parsed(SEPTEMBER_2026)
    assert isinstance(result, Parsed), result
    assert result.findings == ()
    (table,) = result.tables
    assert len(table.rows) == 88
    june = {row.key for row in table_of(edition_of("2026-06-30")).rows}
    september = {row.key for row in table.rows}
    assert (june - september, september - june) == (ENDED, {UNASSIGNED})
    (unassigned,) = (row for row in table.rows if row.key == UNASSIGNED)
    printed = [cell.printed for cell in unassigned.cells if isinstance(cell, Amount)]
    assert printed == [Decimal(16_710_133), *[Decimal(0)] * 8]


def periods_of(key: RowKey) -> tuple[Period, ...]:
    (schema,) = (each for each in repo().rows if each.table == TABLE)
    (row,) = (row for row in schema.rows if row.key == key)
    return row.periods


def test_the_four_rows_end_on_june_30_2026() -> None:
    assert {str(key): {span.end for span in periods_of(key)} for key in ENDED} == {
        str(key): {date(2026, 6, 30)} for key in ENDED
    }
    for run in RUNS[-5:]:
        printed = ENDED & {row.key for row in table_of(run.edition).rows}
        assert printed == (set() if run.edition == SEPTEMBER_2026 else ENDED), run.edition


def test_unassigned_has_two_periods_and_the_second_is_open() -> None:
    assert periods_of(UNASSIGNED) == (
        Period(date(2025, 7, 1), date(2025, 12, 31)),
        Period(date(2026, 7, 1), date.max),
    )
    printing = [
        run.edition for run in RUNS if UNASSIGNED in {row.key for row in table_of(run.edition).rows}
    ]
    assert printing == [
        edition_of("2025-09-30"),
        edition_of("2025-12-31"),
        SEPTEMBER_2026,
    ]


def test_each_department_of_a_seam_prints_its_labels_in_its_editions() -> None:
    printed: dict[str, list[tuple[str, str, str]]] = {key: [] for key in LABEL_RUNS}
    for run in RUNS:
        end = run.edition.split(":")[1]
        for row in table_of(run.edition).rows:
            runs = printed.get(str(row.key))
            if runs is None:
                continue
            if runs and runs[-1][2] == row.label.text and runs[-1][1] == previous(end):
                runs[-1] = (runs[-1][0], end, row.label.text)
            else:
                runs.append((end, end, row.label.text))
    assert printed == LABEL_RUNS


def previous(end: str) -> str:
    ends = [run.edition.split(":")[1] for run in RUNS]
    return ends[ends.index(end) - 1]


def test_every_component_row_names_its_department_as_its_parent() -> None:
    parents: dict[str, set[str]] = {}
    for run in RUNS:
        table = table_of(run.edition)
        root = RowKey.of(line="total_general_fund")
        for row in table.rows:
            if row.key == root or row.key == RowKey.of(line="unassigned"):
                assert row.parent == (None if row.key == root else root), run.edition
                continue
            assert row.parent is not None, (run.edition, row.key)
            if row.parent != root:
                parents.setdefault(str(row.parent), set()).add(row.label.text)
    assert {key: len(labels) for key, labels in parents.items()} == {
        "dept=phl_dept_first_judicial_district": 4,
        "dept=phl_dept_human_services": 4,
        "dept=phl_dept_public_health": 8,
        "dept=phl_dept_finance_employee_benefits": 13,
    }


def test_the_word_fixtures_of_table_o2_are_the_106_pages_of_its_51_text_runs() -> None:
    names = sorted(stem(run.edition, page) for run in RUNS for page in run.pages)
    assert len(names) == 106
    for run in RUNS:
        for number, page in zip(run.pages, pages_of(run), strict=True):
            name = stem(run.edition, number)
            module = import_module(f"{FIXTURE_FOLDER.replace('/', '.')}.{name}")
            assert versions()[run.edition].sha256 == module.SHA, name
            assert page.number == number, name
            assert page.source.kind is SourceKind.TEXT_LAYER, name
            band = " ".join(line.text for line in group_lines(page)[:2])
            assert "TABLE O-2" in band, name


def test_the_lines_of_the_103_pages_of_the_50_text_runs_to_fy2026_are_what_they_were() -> None:
    names = sorted(stem(run.edition, page) for run in RUNS_TO_FY2026 for page in run.pages)
    assert (len(RUNS_TO_FY2026), len(names)) == (50, 103)
    lines = [
        [name, [[*(w.ref.index for w in line.words)] for line in group_lines(fixture_page(name))]]
        for name in names
    ]
    assert hashlib.sha256(json.dumps(lines).encode()).hexdigest() == O2_LINES_AT_S8B


def test_the_form_of_each_page_binds_each_of_its_columns_to_a_lane() -> None:
    for run in RUNS:
        (era,) = (era for era in ERAS if era.name == run.era)
        for page in cut_of(run.edition).pages:
            bound = [(spec.name, lane is not None) for spec, lane in page.binding.columns]
            assert bound == [(column.name, True) for column in era.columns], (
                run.edition,
                page.number,
            )


QUARTER_ENDS = ("03-31", "06-30", "09-30", "12-31")


def test_each_edition_alias_of_table_o2_holds_in_the_editions_that_print_it_alone() -> None:
    by_sha = {version.sha256: name.split(":")[1] for name, version in versions().items()}
    held = {
        alias.label: {by_sha[sha] for sha in alias.editions}
        for alias in repo().registry.aliases
        if alias.editions and TABLE in alias.tables
    }
    assert held == {
        "Fleet Management": {"2021-09-30"},
        "Fleet Management - Vehicle Purchases": {"2021-09-30"},
        "Creative Philadelphia": {"2025-03-31", "2025-06-30"},
        "Finance-Grant Match": {"2024-09-30"},
        "Finance-Federal Uncertainty": {"2025-06-30"},
        "City Commerce": {"2007-09-30"},
        "City Rep. Commarce": {"2007-03-31"},
        "Clark of Quarter Sessions": {"2007-12-31"},
        "Community Collage Subsidy": {"2007-12-31"},
        "Flast Management": {"2007-12-31"},
        "Fisst Management ・ Vehicle Purchases": {"2007-12-31"},
        "Fieet Management - Vehicle Purchases": {"2008-06-30"},
        "Board of L & 1 Review": {"2007-06-30", "2007-12-31"},
        "Board of L & Review": {"2011-03-31"},
        "Legal Services Ict. Defender Association": {"2007-03-31"},
        "Legal Services ici. Defender Association": {"2007-09-30", "2008-12-31"},
        "Off. of Behavioral Hith./Mental Retard. Svcs.": {
            "2006-12-31",
            "2007-03-31",
            "2007-06-30",
            "2007-09-30",
            *(f"{year}-{end}" for year in (2008, 2009, 2010) for end in QUARTER_ENDS),
            "2011-03-31",
            "2011-06-30",
        },
        "Information Mayors Office": {"2007-09-30"},
        "Off. of Behavioral Kith./Mental Retard. Svcs.": {"2007-12-31"},
        "Off. of Behavioral Hith & Intellectual Disability": {
            "2011-09-30",
            "2011-12-31",
            *(f"2012-{end}" for end in QUARTER_ENDS),
            "2013-03-31",
            "2013-06-30",
            "2013-09-30",
            "2013-12-31",
        },
        "Register of Wille": {"2007-09-30"},
        "Shariff": {"2007-09-30"},
        "Sherlff": {"2013-06-30"},
    }
    printed = {run.edition: table_of(run.edition).rows for run in RUNS} | {
        run.edition: scan_table(run).rows for run in SCANS
    }
    for edition in FY2007:
        result = parsed_of_fy2007(edition, TABLE)
        assert isinstance(result, Parsed), edition
        (table,) = result.tables
        printed[edition] = table.rows
    for label, ends in held.items():
        years = {context(edition_of(end)).fiscal_year for end in ends}
        printing = {
            edition.split(":")[1]
            for edition, rows in printed.items()
            if context(edition).fiscal_year in years
            and any(normalize_label(row.label.text) == normalize_label(label) for row in rows)
        }
        assert printing == ends, label


POLICE = RowKey.of(dept="phl_dept_police")
MARCH_2008 = edition_of("2008-03-31")


def parsed_with(
    doc: Document, edition: str, *records: EditionNote | CellReading
) -> tuple[ParsedDocument, Parsed]:
    ctx = context(edition)
    notes = tuple(each for each in records if isinstance(each, EditionNote))
    readings = tuple(each for each in records if not isinstance(each, EditionNote))
    ctx = replace(
        ctx,
        notes=(*ctx.notes, *notes),
        cell_records=replace(ctx.cell_records, readings=(*ctx.cell_records.readings, *readings)),
    )
    document = run_parse_job(ParseJob(doc.sha256, TABLE, ()), doc, ctx)
    assert isinstance(document.result, Parsed), document.result
    return document, document.result


def without(doc: Document, refs: Sequence[WordRef]) -> tuple[Document, Box]:
    lost = [word for page in doc.pages for word in page.words if word.ref in refs]
    pages = tuple(
        replace(page, words=tuple(word for word in page.words if word not in lost))
        for page in doc.pages
    )
    return replace(doc, pages=pages), Box.around(word.box for word in lost)


def row_at(result: Parsed, key: RowKey) -> Row:
    ((row,),) = [[row for row in table.rows if row.key == key] for table in result.tables]
    return row


def label_note(row: Row, box: Box) -> EditionNote:
    return EditionNote(
        "made_up",
        NoteKind.LABEL_UNREAD,
        row.label_words[0].doc_sha256,
        TABLE,
        row.page,
        "",
        row.label.printed,
        "a made-up note",
        row.key,
        box,
    )


def test_a_label_note_gives_an_unread_row_its_label() -> None:
    _, whole = parsed_with(scan_words(MARCH_2008), MARCH_2008)
    services = RowKey.of(dept="phl_dept_human_services")
    for key in (POLICE, services):
        row = row_at(whole, key)
        doc, box = without(scan_words(MARCH_2008), row.label_words)
        _, unread = parsed_with(doc, MARCH_2008)
        assert "missing_row" in {f.code for f in unread.findings}, key
        document, read = parsed_with(doc, MARCH_2008, label_note(row, box))
        assert read.findings == whole.findings, key
        assert read.used == whole.used | {"made_up"}, key
        assert [(r.key, r.label, r.cells) for r in read.tables[0].rows] == [
            (r.key, r.label, r.cells) for r in whole.tables[0].rows
        ], key
        words = {word.ref: word.text for page in document.doc.pages for word in page.words}
        assert " ".join(words[ref] for ref in row_at(read, key).label_words) == row.label.printed


def test_a_label_note_that_binds_another_row_is_refused() -> None:
    _, whole = parsed_with(scan_words(MARCH_2008), MARCH_2008)
    row = row_at(whole, POLICE)
    doc, box = without(scan_words(MARCH_2008), row.label_words)
    note = label_note(row, box)
    fire = RowKey.of(dept="phl_dept_fire")
    for planted_note in (replace(note, row=fire), replace(note, value="Police Dept")):
        _, read = parsed_with(doc, MARCH_2008, planted_note)
        unproven = [f for f in read.findings if f.code == "label_note_unproven"]
        assert [(f.severity, f.subject, f.page) for f in unproven] == [
            (Severity.BLOCK, f"{doc.sha256[:8]}:made_up", row.page)
        ], planted_note
    _, unplaced = parsed_with(scan_words(MARCH_2008), MARCH_2008, note)
    assert "unread_place_unproven" in {f.code for f in unplaced.findings}


def test_a_record_that_saw_nothing_gives_its_cell_a_word_with_no_text() -> None:
    _, whole = parsed_with(scan_words(MARCH_2008), MARCH_2008)
    (table,) = whole.tables
    at = [column.name for column in table.columns].index("adopted")
    row = row_at(whole, POLICE)
    cell = row.cells[at]
    assert isinstance(cell, Amount)
    doc, box = without(scan_words(MARCH_2008), cell.words)
    sha = doc.sha256
    _, unread = parsed_with(doc, MARCH_2008)
    assert [f.code for f in unread.findings if f not in whole.findings] == ["blank_cell"]
    null = ReviewedReading("made_up", sha, TABLE, row.page, box, SourceKind.OCR, "", None, "r")
    given = PanelReading("made_up", sha, TABLE, row.page, box, "", "12", Grade.UNCERTAIN, (), "r")
    for record in (null, given):
        document, read = parsed_with(doc, MARCH_2008, record)
        assert read.findings == whole.findings
        assert read.used == whole.used | {"made_up"}
        held = row_at(read, POLICE).cells
        assert [*held[:at], *held[at + 1 :]] == [*row.cells[:at], *row.cells[at + 1 :]]
        blank = held[at]
        if record is null:
            assert isinstance(blank, Unreadable)
            assert (blank.text, blank.accepted_by) == ("", "made_up")
        else:
            assert isinstance(blank, Amount)
            assert (blank.text, blank.printed, blank.review_id) == ("", Decimal(12), "made_up")
        (word,) = [w for p in document.doc.pages for w in p.words if w.ref in blank.words]
        assert (word.text, word.box, word.confidence) == ("", box, 0.0)
        elsewhere = replace(record, box=Box(box.x0, box.top, box.x0 + 0.5, box.top + 0.5))
        _, astray = parsed_with(scan_words(MARCH_2008), MARCH_2008, elsewhere)
        assert "made_up" not in astray.used


ART_MUSEUM = RowKey.of(dept="phl_dept_art_museum")
ATWATER_KENT = RowKey.of(dept="phl_dept_atwater_kent_museum")
TOTAL = RowKey.of(line="total_general_fund")
Planted = dict[tuple[RowKey, str], tuple[str, float]]


def as_ocr(pages: tuple[Page, ...], swaps: dict[WordRef, tuple[str, float]]) -> tuple[Page, ...]:
    """Read the pages as OCR that is sure of every word but the swapped words.

    Each swapped word takes the text and the confidence given, as a scan could read it.
    """
    return tuple(
        replace(
            page,
            source=replace(page.source, kind=SourceKind.OCR),
            words=tuple(
                replace(
                    word,
                    text=swaps[word.ref][0],
                    confidence=swaps[word.ref][1],
                    bold=None,
                    size=None,
                )
                if word.ref in swaps
                else replace(word, confidence=99.0, bold=None, size=None)
                for word in page.words
            ),
        )
        for page in pages
    )


def swaps_of(table: Table, cells: Planted) -> dict[WordRef, tuple[str, float]]:
    names = [column.name for column in table.columns]
    swaps = {}
    for (key, column), (text, confidence) in cells.items():
        (row,) = [row for row in table.rows if row.key == key]
        cell = row.cells[names.index(column)]
        assert isinstance(cell, Amount), (key, column)
        (ref,) = cell.words
        swaps[ref] = (text, confidence)
    return swaps


def planted(edition: str, cells: Planted) -> Document:
    pages = as_ocr(pages_of(BY_EDITION[edition]), swaps_of(table_of(edition), cells))
    return Document(versions()[edition].sha256, pages)


def parsed_o2(edition: str, cells: Planted) -> ParsedDocument:
    job = ParseJob(versions()[edition].sha256, TABLE, ())
    return run_parse_job(job, planted(edition, cells), context(edition))


def checked_o2(edition: str, cells: Planted) -> CheckedEdition:
    (checked,) = [
        each
        for each in check_all([parsed_o2(edition, cells)], repo())
        if each.dataset == TABLE and each.version.edition.id() == edition
    ]
    return checked


def codes_of(checked: CheckedEdition) -> list[tuple[str, str]]:
    return sorted((f.code, f.subject.rsplit(":", 1)[-1]) for f in checked.gate.findings)


def unpinned(findings: Sequence[Finding]) -> list[tuple[RowKey, str]]:
    return sorted(
        (RowKey.parse(f.subject.rsplit(":", 1)[-1]), f.message.split(":")[0])
        for f in findings
        if f.code == "unpinned_value"
    )


def cell_at(checked: CheckedEdition, key: RowKey, column: str) -> Cell:
    (table,) = checked.parsed[0].tables
    (row,) = [row for row in table.rows if row.key == key]
    return row.cells[[c.name for c in table.columns].index(column)]


def test_a_value_under_the_floor_reads_when_one_passing_exact_check_pins_it() -> None:
    for end, key, column in (
        ("2017-03-31", ART_MUSEUM, "ytd_actual"),
        ("2016-09-30", ART_MUSEUM, "ytd_variance"),
        ("2019-12-31", ATWATER_KENT, "prior_actual"),
    ):
        edition = edition_of(end)
        (row,) = [row for row in table_of(edition).rows if row.key == key]
        printed = row.cells[[c.name for c in table_of(edition).columns].index(column)]
        assert isinstance(printed, Amount)
        for confidence in (3.0, 94.9):
            checked = checked_o2(edition, {(key, column): (printed.text, confidence)})
            assert checked.gate.passed, (end, confidence, codes_of(checked))
            cell = cell_at(checked, key, column)
            assert cell == replace(printed, source=SourceKind.OCR), (end, confidence)
            assert isinstance(cell, Amount) and cell.reading is Reading.DIRECT


def test_a_wrong_value_under_the_floor_fails_its_check_and_stops_its_edition() -> None:
    march = edition_of("2017-03-31")
    for text in ("0", "1,912,600"):
        wrong = checked_o2(march, {(ART_MUSEUM, "ytd_target"): (text, 80.0)})
        assert not wrong.gate.passed, text
        assert codes_of(wrong) == [("unpinned_value", str(ART_MUSEUM))], text
        assert unpinned(wrong.gate.findings) == [(ART_MUSEUM, "ytd_target")], text
        blocking = {(result.key.check_id, result.key.row) for result in wrong.gate.blocking}
        assert {("ytd_variance", ART_MUSEUM), ("departments_add_up", TOTAL)} <= blocking, text


def test_two_values_under_the_floor_that_pass_one_check_only_together_are_both_unpinned() -> None:
    # Example 9 of decision 46: on page 20 of FY2008 Q2 the projection and the adopted budget of
    # Art Museum Subsidy both read 2,500,000 under the floor, and the projection's difference
    # from the adopted budget, 0, holds for any one value printed in both.
    march = edition_of("2017-03-31")
    unread = {
        (TOTAL, "adopted"): ("x", 99.0),
        (TOTAL, "projection"): ("x", 99.0),
        (ART_MUSEUM, "projection_vs_target"): ("x", 99.0),
    }
    for text in ("2,550,000", "2,650,000"):
        faint = {(ART_MUSEUM, "adopted"): (text, 70.0), (ART_MUSEUM, "projection"): (text, 70.0)}
        checked = checked_o2(march, {**faint, **unread})
        (both,) = [
            result
            for result in checked.report.results
            if result.key.check_id == "projection_vs_adopted" and result.key.row == ART_MUSEUM
        ]
        assert both.outcome is Outcome.PASS and both.bound == 0, text
        assert not checked.gate.passed, text
        assert unpinned(checked.gate.findings) == [
            (ART_MUSEUM, "adopted"),
            (ART_MUSEUM, "projection"),
        ], text


def test_a_value_that_one_check_pins_pins_its_partner_in_another() -> None:
    march = edition_of("2017-03-31")
    faint = {
        (ART_MUSEUM, "ytd_actual"): ("1,912,500", 60.0),
        (ATWATER_KENT, "ytd_actual"): ("232,386", 60.0),
        (ATWATER_KENT, "ytd_variance"): ("0", 60.0),
    }
    checked = checked_o2(march, faint)
    assert checked.gate.passed, codes_of(checked)
    planted_at = {(TableId(TABLE), key, column) for key, column in faint}
    partner = (TableId(TABLE), ATWATER_KENT, "ytd_actual")
    reading = [
        result
        for result in checked.report.results
        if partner in {(o.table, o.row, o.column) for o in (result.total, *result.parts)}
    ]
    assert {result.key.check_id for result in reading} == {"ytd_variance", "departments_add_up"}
    for result in reading:
        assert result.outcome is Outcome.PASS and result.bound == 0
        others = {(o.table, o.row, o.column) for o in (result.total, *result.parts)} - {partner}
        assert others & planted_at, result.key


def test_a_value_under_the_floor_whose_only_exact_check_misses_an_operand_is_unpinned() -> None:
    december = edition_of("2019-12-31")
    cells = {
        (ATWATER_KENT, "prior_actual"): ("250,000", 90.0),
        (ART_MUSEUM, "prior_actual"): ("x", 99.0),
    }
    checked = checked_o2(december, cells)
    assert not checked.gate.passed
    assert unpinned(checked.gate.findings) == [(ATWATER_KENT, "prior_actual")]
    assert codes_of(checked) == [
        ("unpinned_value", str(ATWATER_KENT)),
        ("unreadable_cell", str(ART_MUSEUM)),
    ]


def test_a_warn_check_or_a_rounded_check_pins_nothing() -> None:
    march = edition_of("2017-03-31")
    document = parsed_o2(march, {(ART_MUSEUM, "ytd_actual"): ("1,912,500", 60.0)})
    tables = document.tables

    def unpinned_under(check: RowDifference, tolerance: Tolerance) -> list[tuple[RowKey, str]]:
        report = run_checks(tables, (declare(TABLE, tolerance=tolerance).add(check),))
        assert {result.outcome for result in report.results} == {Outcome.PASS}
        return unpinned(unpinned_values([document], report))

    sums = RowDifference(
        "ytd_variance", minuend="ytd_target", subtrahend="ytd_actual", result="ytd_variance"
    )
    assert unpinned_under(sums, EXACT) == []
    warned = replace(sums, severity=Severity.WARN)
    assert unpinned_under(warned, EXACT) == [(ART_MUSEUM, "ytd_actual")]
    assert unpinned_under(sums, PerOperand(Decimal(1))) == [(ART_MUSEUM, "ytd_actual")]

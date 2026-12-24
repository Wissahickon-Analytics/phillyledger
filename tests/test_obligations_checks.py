from collections import Counter
from dataclasses import replace
from decimal import Decimal
from functools import cache
from hashlib import sha256

from packages.datadesk.tests.fixtures.o2 import RUNS
from packages.datadesk.tests.fixtures.scans import RUNS as SCANS
from tests.test_p1_pages import fixture_page
from tests.test_qcmr_obligations import BY_EDITION, document, repo, stem, table_of
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Blank
from checkedtables.checks.engine import Outcome, run_checks
from checkedtables.checks.report import render_text
from checkedtables.table import Row, RowKey, Severity, Table
from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.domain import Period
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.tables.qcmr_obligations import TABLE, checks_for

DATASET = "qcmr_obligations"
TOTAL = RowKey.of(line="total_general_fund")
FJD = RowKey.of(dept="phl_dept_first_judicial_district")
WILLS = RowKey.of(dept="phl_dept_register_of_wills")
MARCH_2014, MARCH_2018 = "qcmr:2014-03-31:none", "qcmr:2018-03-31:none"
# Fact 15 of docs/plans/step-08.md: the six cells of the 50 text editions that miss their check.
FAILURES = {
    (MARCH_2014, "components_add_up", FJD, "ytd_target", Decimal(-1)),
    (MARCH_2014, "components_add_up", FJD, "ytd_variance", Decimal(-1)),
    (MARCH_2014, "departments_add_up", TOTAL, "ytd_target", Decimal(1)),
    (MARCH_2014, "departments_add_up", TOTAL, "ytd_variance", Decimal(1)),
    (MARCH_2018, "departments_add_up", TOTAL, "ytd_variance", Decimal(1)),
    (MARCH_2018, "ytd_variance", WILLS, "ytd_variance", Decimal(-1)),
}
# The two cells of each of two rows that print no difference in FY2016 Q1 to Q3, each with a
# BLANK_CELL note.
BLANK_EDITIONS = ("qcmr:2015-09-30:none", "qcmr:2015-12-31:none", "qcmr:2016-03-31:none")
BLANK_ROWS = (
    RowKey.of(dept="phl_dept_oit_911"),
    RowKey.of(dept="phl_dept_office_of_sustainability"),
)
BLANK_COLUMNS = ("projection_vs_adopted", "projection_vs_target")
TEXT_STEMS = {f"qcmr_{run.edition.split(':')[1].replace('-', '_')}" for run in RUNS}
# S8-G drew each failing sum of the scans at 300 dpi on December 18, 2026. In each the printed
# figures disagree, and each acknowledgment's reason says what the crop prints. FY2009 Q2's
# fourth is the variance total that the owner's 0 of December 21, 2026 lets run (decision 49).
SCAN_ACKNOWLEDGED = {
    "2007-09-30": 3,
    "2008-03-31": 2,
    "2008-09-30": 20,
    "2008-12-31": 4,
    "2009-03-31": 7,
    "2009-06-30": 7,
    "2009-12-31": 1,
    "2010-03-31": 2,
    "2010-09-30": 2,
    "2010-12-31": 3,
    "2011-03-31": 3,
    "2012-03-31": 5,
    "2012-06-30": 5,
    "2012-09-30": 3,
    "2012-12-31": 7,
    "2013-03-31": 8,
    "2013-06-30": 3,
    "2013-12-31": 2,
}
# The sums of FY2008 Q2 that fail with the panel's records. Each reads a cell with one.
SCAN_UNREAD = {
    ("2007-12-31", "departments_add_up", RowKey.of(line="total_general_fund")),
    ("2007-12-31", "projection_vs_adopted", RowKey.of(dept="phl_dept_free_library")),
    ("2007-12-31", "ytd_variance", RowKey.of(dept="phl_dept_city_planning_commission")),
    ("2007-12-31", "ytd_variance", RowKey.of(dept="phl_dept_district_attorney")),
    ("2007-12-31", "ytd_variance", RowKey.of(dept="phl_dept_l_and_i_zoning_board_of_adjustment")),
    ("2007-12-31", "ytd_variance", RowKey.of(dept="phl_dept_records")),
}

# The sha256 of what `render_text` gives of the two gates that stop. FY2008 Q1's is as it was at
# 12f0be8, and FY2008 Q2's has the panel's records of docs/plans/panel-fy2008.md. The plan of each
# held gate changes its own.
HELD_GATES = {
    "qcmr:2007-09-30:none": "e9ef6dbcad0e7d5ae9f97d096b43552a0d95607c87cf9e2cbeb14ac8e135eff4",
    "qcmr:2007-12-31:none": "599cf6cdb478f37a627d2121ae02638697c2e3cb9c112bf3ac25e4d970871945",
}


def job(edition: str) -> ParseJob:
    return ParseJob(versions()[edition].sha256, TABLE, ())


@cache
def parsed_document(edition: str) -> ParsedDocument:
    return run_parse_job(
        job(edition), document(BY_EDITION[edition]), parse_context(job(edition), repo())
    )


def checked(
    editions: tuple[str, ...], snapshot: RepoSnapshot | None = None
) -> dict[str, CheckedEdition]:
    every = check_all([parsed_document(edition) for edition in editions], snapshot or repo())
    return {
        each.version.edition.id(): each
        for each in every
        if each.dataset == DATASET and each.version.edition.id() in editions
    }


@cache
def checked_50() -> dict[str, CheckedEdition]:
    return checked(tuple(run.edition for run in RUNS))


def test_every_text_edition_misses_only_the_six_cells_of_fact_15() -> None:
    outcomes: Counter[Outcome] = Counter()
    failures = set()
    missing = set()
    for run in RUNS:
        table = table_of(run.edition)
        report = run_checks([table], [checks_for(run.era, repo_period(run.edition))])
        assert report.findings == (), run.edition
        keys = [result.key for result in report.results]
        assert len(keys) == len(set(keys)), run.edition
        for result in report.results:
            outcomes[result.outcome] += 1
            key = (run.edition, result.key.check_id, result.key.row, result.key.column)
            match result.outcome:
                case Outcome.FAIL:
                    failures.add((*key, result.residual))
                case Outcome.MISSING_OPERAND:
                    missing.add(key)
                case _:
                    assert result.outcome is Outcome.PASS, (key, result.outcome)
    assert failures == FAILURES
    assert missing == {
        (edition, check, row, column)
        for edition in BLANK_EDITIONS
        for column in BLANK_COLUMNS
        for check, row in (
            (column, BLANK_ROWS[0]),
            (column, BLANK_ROWS[1]),
            ("departments_add_up", TOTAL),
        )
    }
    assert outcomes == {Outcome.PASS: 13_248, Outcome.FAIL: 6, Outcome.MISSING_OPERAND: 18}


def repo_period(edition: str) -> Period:
    return parse_context(job(edition), repo()).period


def test_the_gates_of_the_50_text_editions_pass_with_the_six_acknowledgments() -> None:
    each = checked_50()
    assert list(each) == [run.edition for run in RUNS]
    for edition, result in each.items():
        assert result.gate.passed, render_text(result.report, result.gate)
        assert result.report.findings == (), edition
    covered = {
        edition: len(result.gate.covered) for edition, result in each.items() if result.gate.covered
    }
    assert covered == {MARCH_2014: 4, MARCH_2018: 2}
    files = {
        file.stem: file
        for file in repo().acks
        if file.dataset == DATASET and file.stem in TEXT_STEMS
    }
    assert {stem: len(file.acknowledgments) for stem, file in files.items()} == {
        "qcmr_2014_03_31": 4,
        "qcmr_2018_03_31": 2,
    }


def test_taking_away_one_acknowledgment_stops_its_edition_and_no_other() -> None:
    files = [file for file in repo().acks if file.dataset == DATASET and file.stem in TEXT_STEMS]
    taken = 0
    for file in files:
        for ack in file.acknowledgments:
            fewer = replace(
                file, acknowledgments=tuple(a for a in file.acknowledgments if a is not ack)
            )
            acks = tuple(fewer if other is file else other for other in repo().acks)
            each = checked((MARCH_2014, MARCH_2018), replace(repo(), acks=acks))
            stopped = [edition for edition, result in each.items() if not result.gate.passed]
            assert stopped == [f"qcmr:{file.stem[5:].replace('_', '-')}:none"], ack.id
            taken += 1
    assert taken == 6


def test_the_scans_of_table_o2_are_withheld_by_name_until_their_pages_are_read() -> None:
    assert [spec.id for spec in repo().catalog.datasets] == [
        "qcmr_positions",
        DATASET,
        "qcmr_personal_services",
        "qcmr_cash",
        "bib_obligation_history",
    ]
    spec = repo().catalog.dataset(DATASET)
    assert (spec.tables, spec.withheld) == ((TABLE,), ())
    every = check_all([parsed_document(run.edition) for run in RUNS], repo())
    scans = [each for each in every if each.dataset == DATASET and not each.parsed]
    assert len(scans) == 26
    assert {each.version.edition.period.end.isoformat() for each in scans} == {
        version.edition.period.end.isoformat()
        for version in repo().index.versions
        if version.edition.series == "qcmr" and version.edition.id() not in BY_EDITION
    }
    for each in scans:
        sha8 = each.version.sha256[:8]
        assert [(f.severity, f.code, f.subject) for f in each.gate.findings] == [
            (Severity.BLOCK, "not_parsed", f"{sha8}:{TABLE}")
        ]


@cache
def scan_document(edition: str) -> ParsedDocument:
    (run,) = (run for run in SCANS if run.edition == edition)
    pages = tuple(fixture_page(stem(edition, number)) for number in run.o2_pages)
    doc = Document(versions()[edition].sha256, pages)
    return run_parse_job(job(edition), doc, parse_context(job(edition), repo()))


def test_the_scans_of_table_o2_pass_with_their_acknowledgments_but_fy2008_q1_and_q2() -> None:
    editions = {run.edition for run in SCANS}
    every = check_all([scan_document(edition) for edition in sorted(editions)], repo())
    each = {
        result.version.edition.id().split(":")[1]: result
        for result in every
        if result.dataset == DATASET and result.version.edition.id() in editions
    }
    assert len(each) == 26
    covered = {end: len(result.gate.covered) for end, result in each.items() if result.gate.covered}
    assert covered == SCAN_ACKNOWLEDGED
    for end, result in each.items():
        gate = result.gate
        assert (gate.unused, gate.mismatched, gate.double_covered) == ((), (), ()), end
        assert [f.subject for f in gate.findings if f.code == "unused_record"] == [], end
    blocking = {
        (end, failure.key.check_id, failure.key.row)
        for end, result in each.items()
        for failure in result.gate.blocking
    }
    assert blocking == SCAN_UNREAD
    assert sorted(end for end, result in each.items() if not result.gate.passed) == [
        "2007-09-30",
        "2007-12-31",
    ]
    files = {file.stem for file in repo().acks if file.dataset == DATASET} - TEXT_STEMS
    assert files == {f"qcmr_{end.replace('-', '_')}" for end in SCAN_ACKNOWLEDGED}


def test_the_held_gates_of_table_o2_print_what_they_printed() -> None:
    every = check_all([scan_document(edition) for edition in HELD_GATES], repo())
    printed = {
        each.version.edition.id(): sha256(render_text(each.report, each.gate).encode()).hexdigest()
        for each in every
        if each.dataset == DATASET and each.version.edition.id() in HELD_GATES
    }
    assert printed == HELD_GATES


def moved(table: Table, row: RowKey, column: str, value: Decimal) -> Table:
    index = [each.name for each in table.columns].index(column)

    def edited(each: Row) -> Row:
        if each.key != row:
            return each
        amount = each.cells[index]
        assert isinstance(amount, Amount), (row, column)
        cells = list(each.cells)
        cells[index] = replace(amount, printed=value)
        return replace(each, cells=tuple(cells))

    return replace(table, rows=tuple(edited(each) for each in table.rows))


def test_a_number_moved_one_row_or_one_column_fails_a_check() -> None:
    tried = 0
    for edition in ("qcmr:2017-03-31:none", "qcmr:2017-06-30:none"):
        table = table_of(edition)
        checks = [checks_for(table.era, repo_period(edition))]
        assert {r.outcome for r in run_checks([table], checks).results} == {Outcome.PASS}
        names = [column.name for column in table.columns]
        for at, row in enumerate(table.rows):
            for index, cell in enumerate(row.cells):
                if isinstance(cell, Blank):
                    continue
                assert isinstance(cell, Amount), (edition, row.key, names[index])
                neighbours = []
                if at + 1 < len(table.rows):
                    neighbours.append(table.rows[at + 1].cells[index])
                if index + 1 < len(row.cells):
                    neighbours.append(row.cells[index + 1])
                for other in neighbours:
                    if not isinstance(other, Amount) or other.printed == cell.printed:
                        continue
                    changed = moved(table, row.key, names[index], other.printed)
                    outcomes = {r.outcome for r in run_checks([changed], checks).results}
                    assert Outcome.FAIL in outcomes, (edition, row.key, names[index])
                    tried += 1
    assert tried == 2_041

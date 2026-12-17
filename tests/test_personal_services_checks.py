from collections import Counter
from dataclasses import replace
from decimal import Decimal
from functools import cache

from packages.datadesk.tests.fixtures.o3 import RUNS
from packages.datadesk.tests.fixtures.p1 import SCAN_RUNS
from tests.test_qcmr_personal_services import (
    FORMS,
    METRICS,
    checked,
    checked_fixtures,
    context,
    parsed_document,
    repo,
    table_of,
)

from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.checks.report import render_text
from checkedtables.table import RowKey, Severity
from datadesk.core.checks.run import check_all
from datadesk.core.tables.qcmr_personal_services import TABLE, checks_for

TOTAL = "line=total_general_fund"
FJD = "section=phl_dept_first_judicial_district"
HEALTH = "section=phl_dept_public_health"
ARTS = "section=phl_dept_office_of_arts_and_culture"
WILLS = "section=phl_dept_register_of_wills"
Q4_2014, Q1_2015 = "qcmr:2014-06-30:none", "qcmr:2014-09-30:none"
Q1_2017, Q2_2017 = "qcmr:2016-09-30:none", "qcmr:2016-12-31:none"
Q3_2018, Q1_2022 = "qcmr:2018-03-31:none", "qcmr:2021-09-30:none"
# Fact 21 of docs/plans/step-08.md: the 14 sums of the 50 text editions where TOTAL GENERAL FUND
# is not the sum of the departments, as (edition, metric, column, residual).
CITYWIDE_FAILURES = {
    (Q4_2014, "class_100", "projection_vs_adopted", Decimal(-808_435)),
    (Q4_2014, "class_100", "projection_vs_target", Decimal(-1_200_000)),
    (Q4_2014, "positions", "projection_vs_adopted", Decimal(-39)),
    (Q4_2014, "positions", "projection_vs_target", Decimal(-39)),
    (Q1_2015, "class_100", "projection_vs_adopted", Decimal(-352_429)),
    (Q1_2017, "class_100", "projection_vs_adopted", Decimal(8_843)),
    (Q1_2017, "overtime", "ytd_variance", Decimal(-278)),
    (Q2_2017, "class_100", "projection_vs_adopted", Decimal(953_179)),
    (Q2_2017, "class_100", "projection_vs_target", Decimal(944_336)),
    (Q2_2017, "class_100", "ytd_variance", Decimal(-147_641)),
    (Q2_2017, "overtime", "ytd_variance", Decimal(-775)),
    (Q3_2018, "class_100", "ytd_variance", Decimal(1)),
    (Q1_2022, "overtime", "projection_vs_adopted", Decimal(1)),
    (Q1_2022, "overtime", "projection_vs_target", Decimal(1)),
}
# Fact 21: the 30 cells whose printed difference is not its budget less the projection or the
# actual, as (edition, section, metric, column, residual).
DIFFERENCE_FAILURES = {
    (Q4_2014, TOTAL, "class_100", "projection_vs_adopted", Decimal(-808_435)),
    (Q4_2014, TOTAL, "class_100", "projection_vs_target", Decimal(-1_200_000)),
    (Q4_2014, TOTAL, "positions", "projection_vs_adopted", Decimal(-39)),
    (Q4_2014, TOTAL, "positions", "projection_vs_target", Decimal(-39)),
    (Q1_2015, TOTAL, "class_100", "projection_vs_adopted", Decimal(-352_429)),
    (Q1_2017, TOTAL, "class_100", "projection_vs_adopted", Decimal(8_843)),
    (Q1_2017, TOTAL, "overtime", "ytd_variance", Decimal(-278)),
    (Q1_2017, TOTAL, "positions", "ytd_variance", Decimal(1_839)),
    (Q1_2017, FJD, "positions", "ytd_variance", Decimal(1_839)),
    (Q2_2017, TOTAL, "class_100", "projection_vs_adopted", Decimal(953_179)),
    (Q2_2017, TOTAL, "class_100", "projection_vs_target", Decimal(944_336)),
    (Q2_2017, TOTAL, "class_100", "ytd_variance", Decimal(-147_641)),
    (Q2_2017, TOTAL, "overtime", "ytd_variance", Decimal(-775)),
    (Q2_2017, TOTAL, "positions", "ytd_variance", Decimal(1_843)),
    (Q2_2017, FJD, "positions", "ytd_variance", Decimal(1_843)),
    ("qcmr:2017-03-31:none", TOTAL, "positions", "ytd_variance", Decimal(1_837)),
    ("qcmr:2017-03-31:none", FJD, "positions", "ytd_variance", Decimal(1_837)),
    ("qcmr:2017-09-30:none", TOTAL, "positions", "ytd_variance", Decimal(1_856)),
    ("qcmr:2017-09-30:none", FJD, "positions", "ytd_variance", Decimal(1_856)),
    (Q3_2018, WILLS, "class_100", "ytd_variance", Decimal(-1)),
    ("qcmr:2019-09-30:none", TOTAL, "class_100", "projection_vs_adopted", Decimal(650_556)),
    ("qcmr:2019-09-30:none", ARTS, "class_100", "projection_vs_adopted", Decimal(650_556)),
    ("qcmr:2019-12-31:none", TOTAL, "class_100", "projection_vs_adopted", Decimal(650_556)),
    ("qcmr:2019-12-31:none", ARTS, "class_100", "projection_vs_adopted", Decimal(650_556)),
    ("qcmr:2020-03-31:none", TOTAL, "class_100", "projection_vs_adopted", Decimal(650_556)),
    ("qcmr:2020-03-31:none", ARTS, "class_100", "projection_vs_adopted", Decimal(650_556)),
    ("qcmr:2020-06-30:none", TOTAL, "class_100", "projection_vs_adopted", Decimal(650_556)),
    ("qcmr:2020-06-30:none", ARTS, "class_100", "projection_vs_adopted", Decimal(650_556)),
    (Q1_2022, TOTAL, "overtime", "projection_vs_adopted", Decimal(1)),
    (Q1_2022, TOTAL, "overtime", "projection_vs_target", Decimal(1)),
}
# Fact 21: the 30 sums of the 50 where a parent is not the sum of its sub-blocks, as (edition,
# section, metric, column, residual).
PARENT_MISSES = {
    ("qcmr:2014-03-31:none", HEALTH, "class_100", "actual_fy2", Decimal(1_902_842)),
    (Q4_2014, HEALTH, "class_100", "actual_fy2", Decimal(1_902_842)),
    (Q1_2015, FJD, "class_100", "actual_fy1", Decimal(1_814_028)),
    (Q1_2015, FJD, "class_100", "adopted", Decimal(7_028_540)),
    (Q1_2015, FJD, "class_100", "projection", Decimal(7_428_540)),
    (Q1_2015, FJD, "class_100", "projection_vs_adopted", Decimal(-400_000)),
    (Q1_2015, FJD, "class_100", "target", Decimal(7_428_540)),
    (Q1_2015, FJD, "class_100", "ytd_actual", Decimal(920_506)),
    (Q1_2015, FJD, "class_100", "ytd_target", Decimal(920_506)),
    (Q1_2015, HEALTH, "class_100", "actual_fy3", Decimal(1_902_842)),
    ("qcmr:2014-12-31:none", FJD, "class_100", "actual_fy1", Decimal(1_814_028)),
    ("qcmr:2014-12-31:none", FJD, "class_100", "adopted", Decimal(7_028_540)),
    ("qcmr:2014-12-31:none", FJD, "class_100", "projection_vs_adopted", Decimal(7_028_540)),
    ("qcmr:2014-12-31:none", FJD, "class_100", "ytd_actual", Decimal(2_365_393)),
    ("qcmr:2014-12-31:none", FJD, "class_100", "ytd_target", Decimal(2_365_393)),
    ("qcmr:2014-12-31:none", HEALTH, "class_100", "actual_fy3", Decimal(1_902_842)),
    ("qcmr:2014-12-31:none", HEALTH, "positions", "ytd_actual", Decimal(-15)),
    ("qcmr:2014-12-31:none", HEALTH, "positions", "ytd_variance", Decimal(15)),
    ("qcmr:2015-03-31:none", FJD, "class_100", "actual_fy1", Decimal(1_814_028)),
    ("qcmr:2015-03-31:none", FJD, "class_100", "adopted", Decimal(7_028_540)),
    ("qcmr:2015-03-31:none", FJD, "class_100", "projection_vs_adopted", Decimal(7_028_540)),
    ("qcmr:2015-03-31:none", FJD, "class_100", "ytd_actual", Decimal(4_284_551)),
    ("qcmr:2015-03-31:none", FJD, "class_100", "ytd_target", Decimal(4_284_551)),
    ("qcmr:2015-03-31:none", HEALTH, "class_100", "actual_fy3", Decimal(1_902_842)),
    ("qcmr:2015-03-31:none", HEALTH, "positions", "ytd_actual", Decimal(-15)),
    ("qcmr:2015-03-31:none", HEALTH, "positions", "ytd_variance", Decimal(15)),
    ("qcmr:2015-06-30:none", FJD, "class_100", "actual_fy1", Decimal(1_814_028)),
    ("qcmr:2015-06-30:none", FJD, "class_100", "adopted", Decimal(7_028_540)),
    ("qcmr:2015-06-30:none", FJD, "class_100", "projection_vs_adopted", Decimal(7_028_540)),
    ("qcmr:2015-06-30:none", HEALTH, "class_100", "actual_fy3", Decimal(1_902_842)),
}
DIFFERENCES = ("ytd_variance", "projection_vs_adopted", "projection_vs_target")


def section_of(result: Result) -> str:
    assert result.key.row is not None
    parts = dict(result.key.row.parts)
    del parts["metric"]
    return str(RowKey.of(**parts))


def metric_of(result: Result) -> str:
    assert result.key.row is not None
    return dict(result.key.row.parts)["metric"]


Outcomes = dict[tuple[str, str, str, str | None], tuple[Outcome, Decimal | None]]


def outcomes(editions: list[str], results: dict[str, tuple[Result, ...]], check: str) -> Outcomes:
    return {
        (edition, section_of(r), metric_of(r), r.key.column): (r.outcome, r.residual)
        for edition in editions
        for r in results[edition]
        if r.key.check_id == check
    }


def citywide_sums(forms: dict[str, str]) -> Outcomes:
    expected: Outcomes = {
        (edition, TOTAL, metric, column): (Outcome.PASS, Decimal(0))
        for edition, form in forms.items()
        for metric in METRICS
        for column in FORMS[form]
    }
    for edition, metric, column, residual in CITYWIDE_FAILURES:
        expected[(edition, TOTAL, metric, column)] = (Outcome.FAIL, residual)
    return expected


@cache
def fixture_results() -> dict[str, tuple[Result, ...]]:
    results = {}
    for run in RUNS:
        table = table_of(run.edition)
        report = run_checks([table], [checks_for(run.era, context(run.edition).period)])
        assert report.findings == (), run.edition
        assert {result.bound for result in report.results} == {Decimal(0)}, run.edition
        results[run.edition] = report.results
    return results


def test_the_citywide_rows_are_the_exact_sums_of_the_departments() -> None:
    forms = {run.edition: run.era for run in RUNS}
    found = outcomes(list(forms), fixture_results(), "departments_add_up")
    assert found == citywide_sums(forms)
    assert Counter(outcome for outcome, _ in found.values()) == {
        Outcome.PASS: 265,
        Outcome.FAIL: 14,
    }


def test_each_printed_difference_holds_but_in_the_cells_of_fact_21() -> None:
    editions = [run.edition for run in RUNS]
    results = fixture_results()
    found: Outcomes = {}
    for column in DIFFERENCES:
        found |= outcomes(editions, results, column)
    failed = {
        (*key, residual) for key, (outcome, residual) in found.items() if outcome is Outcome.FAIL
    }
    assert failed == {each for each in DIFFERENCE_FAILURES if each[0] in editions}
    assert Counter(outcome for outcome, _ in found.values()) == {
        Outcome.PASS: 4_674,
        Outcome.FAIL: 18,
    }


def test_the_gates_of_the_fixture_editions_pass_with_their_acknowledgments() -> None:
    each = checked_fixtures()
    assert list(each) == [run.edition for run in RUNS]
    for edition, result in each.items():
        assert result.gate.passed, render_text(result.report, result.gate)
        assert result.report.findings == (), edition
    covered = {
        edition: len(result.gate.covered) for edition, result in each.items() if result.gate.covered
    }
    assert covered == {Q4_2014: 8, Q1_2015: 2, Q1_2017: 6, Q2_2017: 10, Q3_2018: 2, Q1_2022: 4}
    files = {file.stem: file for file in repo().acks if file.dataset == TABLE}
    assert {stem: len(file.acknowledgments) for stem, file in files.items()} == {
        "qcmr_2014_06_30": 8,
        "qcmr_2014_09_30": 2,
        "qcmr_2016_09_30": 6,
        "qcmr_2016_12_31": 10,
        "qcmr_2017_03_31": 2,
        "qcmr_2017_09_30": 2,
        "qcmr_2018_03_31": 2,
        "qcmr_2019_09_30": 2,
        "qcmr_2019_12_31": 2,
        "qcmr_2020_03_31": 2,
        "qcmr_2020_06_30": 2,
        "qcmr_2021_09_30": 4,
    }


def test_taking_away_one_acknowledgment_stops_its_edition_and_no_other() -> None:
    editions = (Q4_2014, Q1_2015, Q1_2017, Q2_2017, Q3_2018, Q1_2022)
    files = [file for file in repo().acks if file.dataset == TABLE]
    taken = 0
    for file in files:
        edition = f"qcmr:{file.stem[5:].replace('_', '-')}:none"
        if edition not in editions:
            continue
        for ack in file.acknowledgments:
            fewer = replace(
                file, acknowledgments=tuple(a for a in file.acknowledgments if a is not ack)
            )
            acks = tuple(fewer if other is file else other for other in repo().acks)
            each = checked(editions, replace(repo(), acks=acks))
            stopped = [name for name, result in each.items() if not result.gate.passed]
            assert stopped == [edition], ack.id
            taken += 1
    assert taken == 32


def test_a_parent_that_misses_its_sub_blocks_warns_and_stops_nothing() -> None:
    editions = [run.edition for run in RUNS]
    results = fixture_results()
    sums = [r for e in editions for r in results[e] if r.key.check_id == "parent_is_sub_blocks"]
    assert {r.severity for r in sums} == {Severity.WARN}
    found = outcomes(editions, results, "parent_is_sub_blocks")
    failed = {
        (*key, residual) for key, (outcome, residual) in found.items() if outcome is Outcome.FAIL
    }
    assert failed == {each for each in PARENT_MISSES if each[0] in editions}
    assert Counter(outcome for outcome, _ in found.values()) == {
        Outcome.PASS: 705,
        Outcome.FAIL: 9,
    }
    gate = checked_fixtures()[Q1_2015].gate
    assert gate.passed
    assert gate.blocking == ()
    misses = {r.key for r in sums if r.outcome is Outcome.FAIL}
    assert not misses & {result.key for result, _ in gate.covered}


def test_the_scans_of_table_o3_are_withheld_by_name_until_their_pages_are_read() -> None:
    assert [spec.id for spec in repo().catalog.datasets] == [
        "qcmr_positions",
        "qcmr_obligations",
        TABLE,
        "qcmr_cash",
        "bib_obligation_history",
    ]
    spec = repo().catalog.dataset(TABLE)
    assert (spec.tables, spec.withheld) == ((TABLE,), ())
    every = check_all([parsed_document(run.edition) for run in RUNS], repo())
    scans = {run.edition for run in SCAN_RUNS}
    assert len(scans) == 26
    withheld = [
        each for each in every if each.dataset == TABLE and each.version.edition.id() in scans
    ]
    assert len(withheld) == 26
    for each in withheld:
        assert not each.parsed
        sha8 = each.version.sha256[:8]
        assert [(f.severity, f.code, f.subject) for f in each.gate.findings] == [
            (Severity.BLOCK, "not_parsed", f"{sha8}:{TABLE}")
        ]

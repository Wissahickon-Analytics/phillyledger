from collections import Counter
from dataclasses import replace
from decimal import Decimal
from functools import cache

from packages.datadesk.tests.fixtures.o3 import RUNS
from packages.datadesk.tests.fixtures.o3 import SCAN_RUNS as O3_SCAN_RUNS
from packages.datadesk.tests.fixtures.p1 import SCAN_RUNS
from tests.test_qcmr_obligations import edition_of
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

from checkedtables.cells import Amount
from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.checks.report import render_text
from checkedtables.table import RowKey, Severity, Table
from datadesk.core.checks.run import check_all
from datadesk.core.tables.qcmr_personal_services import TABLE, checks_for

TOTAL = "line=total_general_fund"
CLASS_100_TOTAL = RowKey.of(line="total_general_fund", metric="class_100")
NON_REP = "non_rep_exempt_compensation_package"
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
# S8-H: the sums of the 26 scans, each of which builds Table O-3, that do not pass with
# Textract's words, as the text editions' sets above give them. A gap is a sum that misses an
# operand, a cell that prints no word Textract read or one it read as no number. A reading of
# each faint or unread cell will move every gap and may move a failure.
SCAN_CITYWIDE_FAILURES = {
    (edition_of("2007-09-30"), "class_100", "actual_fy1", Decimal(-20_000)),
    (edition_of("2007-09-30"), "class_100", "actual_fy3", Decimal(-2_000_000)),
    (edition_of("2007-09-30"), "class_100", "projection", Decimal(200_001)),
    (edition_of("2007-09-30"), "class_100", "target", Decimal(3_000_000)),
    (edition_of("2007-09-30"), "overtime", "projection_vs_adopted", Decimal(200)),
    (edition_of("2007-09-30"), "overtime", "projection_vs_target", Decimal(-2_000_010)),
    (edition_of("2007-09-30"), "overtime", "ytd_actual", Decimal(-20)),
    (edition_of("2007-09-30"), "positions", "actual_fy1", Decimal(10)),
    (edition_of("2007-09-30"), "positions", "actual_fy2", Decimal(20)),
    (edition_of("2007-12-31"), "class_100", "adopted", Decimal(-2_019)),
    (edition_of("2007-12-31"), "class_100", "projection", Decimal(3_230)),
    (edition_of("2007-12-31"), "class_100", "target", Decimal(1_970)),
    (edition_of("2007-12-31"), "class_100", "ytd_actual", Decimal(-3_732)),
    (edition_of("2007-12-31"), "class_100", "ytd_target", Decimal(-1)),
    (edition_of("2007-12-31"), "class_100", "ytd_variance", Decimal(200_219)),
    (edition_of("2007-12-31"), "overtime", "actual_fy1", Decimal(2_000)),
    (edition_of("2007-12-31"), "overtime", "projection", Decimal(2_200)),
    (edition_of("2007-12-31"), "overtime", "ytd_actual", Decimal(200_029)),
    (edition_of("2007-12-31"), "positions", "adopted", Decimal(-9)),
    (edition_of("2007-12-31"), "positions", "projection", Decimal(-10)),
    (edition_of("2007-12-31"), "positions", "target", Decimal(-10)),
    (edition_of("2007-12-31"), "positions", "ytd_target", Decimal(-7)),
    (edition_of("2008-09-30"), "class_100", "ytd_target", Decimal(-4)),
    (edition_of("2008-09-30"), "class_100", "ytd_variance", Decimal(-3)),
    (edition_of("2008-09-30"), "overtime", "ytd_variance", Decimal(-1)),
    (edition_of("2008-12-31"), "class_100", "ytd_target", Decimal(-1)),
    (edition_of("2008-12-31"), "class_100", "ytd_variance", Decimal(-1)),
    (edition_of("2008-12-31"), "overtime", "adopted", Decimal(-1)),
    (edition_of("2008-12-31"), "overtime", "ytd_target", Decimal(-1)),
    (edition_of("2009-03-31"), "class_100", "ytd_target", Decimal(-1)),
    (edition_of("2009-03-31"), "class_100", "ytd_variance", Decimal(-1)),
    (edition_of("2009-03-31"), "overtime", "ytd_target", Decimal(1)),
    (edition_of("2009-03-31"), "overtime", "ytd_variance", Decimal(1)),
    (edition_of("2009-09-30"), "class_100", "ytd_target", Decimal(-1)),
    (edition_of("2010-03-31"), "class_100", "ytd_target", Decimal(-1)),
    (edition_of("2010-03-31"), "class_100", "ytd_variance", Decimal(-1)),
    (edition_of("2010-03-31"), "overtime", "ytd_target", Decimal(-1)),
    (edition_of("2010-03-31"), "overtime", "ytd_variance", Decimal(1)),
    (edition_of("2010-12-31"), "class_100", "ytd_variance", Decimal(-1)),
    (edition_of("2011-03-31"), "class_100", "ytd_target", Decimal(-1)),
    (edition_of("2011-03-31"), "class_100", "ytd_variance", Decimal(-1)),
    (edition_of("2011-03-31"), "overtime", "ytd_variance", Decimal(1_066)),
    (edition_of("2011-09-30"), "class_100", "projection_vs_adopted", Decimal(-2_673_618)),
    (edition_of("2011-09-30"), "class_100", "projection_vs_target", Decimal(-4_127_977)),
    (edition_of("2011-12-31"), "class_100", "projection_vs_adopted", Decimal(-2_561_233)),
    (edition_of("2011-12-31"), "class_100", "projection_vs_target", Decimal(-4_127_977)),
    (edition_of("2011-12-31"), "class_100", "ytd_variance", Decimal(-1)),
    (edition_of("2012-03-31"), "class_100", "projection_vs_adopted", Decimal(-2_561_233)),
    (edition_of("2012-03-31"), "class_100", "projection_vs_target", Decimal(-4_127_977)),
    (edition_of("2012-03-31"), "overtime", "adopted", Decimal(-2_001)),
    (edition_of("2013-03-31"), "overtime", "ytd_variance", Decimal(-1)),
    (edition_of("2013-09-30"), "overtime", "projection_vs_adopted", Decimal(3_000)),
    (edition_of("2013-12-31"), "class_100", "ytd_target", Decimal(-1)),
}
SCAN_CITYWIDE_GAPS = {
    (edition_of("2007-09-30"), "class_100", "actual_fy2"),
    (edition_of("2007-09-30"), "class_100", "adopted"),
    (edition_of("2007-09-30"), "class_100", "projection_vs_adopted"),
    (edition_of("2007-09-30"), "class_100", "projection_vs_target"),
    (edition_of("2007-09-30"), "overtime", "actual_fy1"),
    (edition_of("2007-09-30"), "overtime", "actual_fy2"),
    (edition_of("2007-09-30"), "overtime", "actual_fy3"),
    (edition_of("2007-09-30"), "overtime", "target"),
    (edition_of("2007-09-30"), "overtime", "ytd_target"),
    (edition_of("2007-09-30"), "overtime", "ytd_variance"),
    (edition_of("2007-09-30"), "positions", "adopted"),
    (edition_of("2007-09-30"), "positions", "projection_vs_adopted"),
    (edition_of("2007-09-30"), "positions", "projection_vs_target"),
    (edition_of("2007-09-30"), "positions", "target"),
    (edition_of("2007-09-30"), "positions", "ytd_variance"),
    (edition_of("2007-12-31"), "class_100", "actual_fy1"),
    (edition_of("2007-12-31"), "class_100", "actual_fy2"),
    (edition_of("2007-12-31"), "class_100", "actual_fy3"),
    (edition_of("2007-12-31"), "class_100", "projection_vs_adopted"),
    (edition_of("2007-12-31"), "class_100", "projection_vs_target"),
    (edition_of("2007-12-31"), "overtime", "actual_fy2"),
    (edition_of("2007-12-31"), "overtime", "actual_fy3"),
    (edition_of("2007-12-31"), "overtime", "adopted"),
    (edition_of("2007-12-31"), "overtime", "projection_vs_adopted"),
    (edition_of("2007-12-31"), "overtime", "target"),
    (edition_of("2007-12-31"), "overtime", "ytd_target"),
    (edition_of("2007-12-31"), "overtime", "ytd_variance"),
    (edition_of("2007-12-31"), "positions", "actual_fy2"),
    (edition_of("2007-12-31"), "positions", "actual_fy3"),
    (edition_of("2007-12-31"), "positions", "projection_vs_adopted"),
    (edition_of("2007-12-31"), "positions", "projection_vs_target"),
    (edition_of("2007-12-31"), "positions", "ytd_actual"),
    (edition_of("2007-12-31"), "positions", "ytd_variance"),
    (edition_of("2008-03-31"), "positions", "projection_vs_adopted"),
    (edition_of("2008-12-31"), "class_100", "actual_fy3"),
    (edition_of("2008-12-31"), "overtime", "target"),
    (edition_of("2008-12-31"), "overtime", "ytd_variance"),
    (edition_of("2008-12-31"), "positions", "actual_fy2"),
    (edition_of("2008-12-31"), "positions", "ytd_variance"),
    (edition_of("2009-03-31"), "class_100", "projection_vs_target"),
    (edition_of("2009-06-30"), "class_100", "projection_vs_target"),
    (edition_of("2009-06-30"), "class_100", "ytd_variance"),
    (edition_of("2009-06-30"), "overtime", "actual_fy1"),
    (edition_of("2009-06-30"), "positions", "projection_vs_target"),
    (edition_of("2009-09-30"), "overtime", "actual_fy1"),
    (edition_of("2009-09-30"), "overtime", "actual_fy2"),
    (edition_of("2009-09-30"), "overtime", "adopted"),
    (edition_of("2009-09-30"), "overtime", "projection_vs_adopted"),
    (edition_of("2009-09-30"), "overtime", "projection_vs_target"),
    (edition_of("2009-09-30"), "overtime", "ytd_actual"),
    (edition_of("2009-09-30"), "positions", "projection_vs_adopted"),
    (edition_of("2009-09-30"), "positions", "ytd_variance"),
    (edition_of("2009-12-31"), "overtime", "projection_vs_adopted"),
    (edition_of("2009-12-31"), "overtime", "ytd_actual"),
    (edition_of("2010-03-31"), "overtime", "actual_fy1"),
    (edition_of("2010-03-31"), "overtime", "projection_vs_adopted"),
    (edition_of("2010-03-31"), "positions", "projection"),
    (edition_of("2010-06-30"), "class_100", "projection_vs_target"),
    (edition_of("2010-06-30"), "overtime", "actual_fy2"),
    (edition_of("2010-06-30"), "overtime", "projection"),
    (edition_of("2010-06-30"), "overtime", "projection_vs_adopted"),
    (edition_of("2010-06-30"), "overtime", "target"),
    (edition_of("2010-06-30"), "overtime", "ytd_actual"),
    (edition_of("2010-09-30"), "overtime", "projection_vs_adopted"),
    (edition_of("2010-12-31"), "class_100", "projection_vs_target"),
    (edition_of("2010-12-31"), "overtime", "projection_vs_adopted"),
    (edition_of("2010-12-31"), "overtime", "ytd_target"),
    (edition_of("2010-12-31"), "overtime", "ytd_variance"),
    (edition_of("2011-03-31"), "overtime", "actual_fy3"),
    (edition_of("2011-03-31"), "overtime", "projection"),
    (edition_of("2011-03-31"), "overtime", "projection_vs_adopted"),
    (edition_of("2011-03-31"), "overtime", "target"),
    (edition_of("2011-03-31"), "positions", "ytd_variance"),
    (edition_of("2011-06-30"), "overtime", "projection_vs_adopted"),
    (edition_of("2011-12-31"), "overtime", "actual_fy3"),
    (edition_of("2012-03-31"), "overtime", "target"),
    (edition_of("2012-03-31"), "positions", "projection_vs_target"),
    (edition_of("2012-03-31"), "positions", "ytd_variance"),
    (edition_of("2012-12-31"), "overtime", "projection"),
    (edition_of("2013-03-31"), "overtime", "projection"),
    (edition_of("2013-06-30"), "overtime", "adopted"),
    (edition_of("2013-06-30"), "overtime", "projection"),
}
SCAN_DIFFERENCE_FAILURES = {
    (
        edition_of("2007-09-30"),
        "line=general_support|section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(145_817),
    ),
    (
        edition_of("2007-09-30"),
        "line=general_support|section=phl_dept_streets",
        "overtime",
        "ytd_variance",
        Decimal(10),
    ),
    (
        edition_of("2007-09-30"),
        "section=phl_dept_board_of_revision_of_taxes",
        "class_100",
        "projection_vs_adopted",
        Decimal(-1),
    ),
    (
        edition_of("2007-09-30"),
        "section=phl_dept_board_of_revision_of_taxes",
        "class_100",
        "projection_vs_target",
        Decimal(2_999_999),
    ),
    (
        edition_of("2007-09-30"),
        "section=phl_dept_fire",
        "overtime",
        "projection_vs_adopted",
        Decimal(-200),
    ),
    (edition_of("2007-09-30"), FJD, "class_100", "projection_vs_adopted", Decimal(2_000_000)),
    (
        edition_of("2007-09-30"),
        "section=phl_dept_free_library",
        "class_100",
        "projection_vs_adopted",
        Decimal(-200_000),
    ),
    (
        edition_of("2007-09-30"),
        "section=phl_dept_free_library",
        "class_100",
        "projection_vs_target",
        Decimal(-200_000),
    ),
    (
        edition_of("2007-09-30"),
        "section=phl_dept_office_of_homeless_services",
        "class_100",
        "projection_vs_target",
        Decimal(1),
    ),
    (
        edition_of("2007-09-30"),
        "section=phl_dept_police",
        "overtime",
        "projection_vs_target",
        Decimal(10),
    ),
    (
        edition_of("2007-09-30"),
        "section=phl_dept_prisons",
        "overtime",
        "projection_vs_target",
        Decimal(2_000_000),
    ),
    (edition_of("2007-09-30"), "section=phl_dept_records", "overtime", "ytd_variance", Decimal(20)),
    (
        edition_of("2007-12-31"),
        "line=administration_and_management|section=phl_dept_human_services",
        "class_100",
        "ytd_variance",
        Decimal(200),
    ),
    (
        edition_of("2007-12-31"),
        "line=administration_and_support_svcs|section=phl_dept_public_health",
        "class_100",
        "projection_vs_adopted",
        Decimal(-1_000),
    ),
    (
        edition_of("2007-12-31"),
        "line=children_and_youth_child_welfare|section=phl_dept_human_services",
        "overtime",
        "ytd_variance",
        Decimal(1),
    ),
    (
        edition_of("2007-12-31"),
        "line=community_based_prevention_services|section=phl_dept_human_services",
        "class_100",
        "projection_vs_target",
        Decimal(1),
    ),
    (
        edition_of("2007-12-31"),
        "line=general_support|section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(153_508),
    ),
    (
        edition_of("2007-12-31"),
        "line=juvenile_justice_services|section=phl_dept_human_services",
        "overtime",
        "projection_vs_target",
        Decimal(-2_000),
    ),
    (
        edition_of("2007-12-31"),
        "line=municipal_court|section=phl_dept_first_judicial_district",
        "class_100",
        "projection_vs_adopted",
        Decimal(-100),
    ),
    (
        edition_of("2007-12-31"),
        "line=municipal_court|section=phl_dept_first_judicial_district",
        "class_100",
        "projection_vs_target",
        Decimal(-100),
    ),
    (
        edition_of("2007-12-31"),
        "line=office_of_court_administrator|section=phl_dept_first_judicial_district",
        "overtime",
        "ytd_variance",
        Decimal(-1),
    ),
    (edition_of("2007-12-31"), TOTAL, "class_100", "projection_vs_adopted", Decimal(20)),
    (edition_of("2007-12-31"), TOTAL, "overtime", "ytd_variance", Decimal(-1)),
    (edition_of("2007-12-31"), TOTAL, "positions", "ytd_variance", Decimal(-300)),
    (
        edition_of("2007-12-31"),
        "line=traffic_engineering|section=phl_dept_streets",
        "overtime",
        "projection_vs_adopted",
        Decimal(20_000),
    ),
    (
        edition_of("2007-12-31"),
        "line=traffic_engineering|section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(20_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_atwater_kent_museum",
        "class_100",
        "ytd_variance",
        Decimal(2_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_atwater_kent_museum",
        "overtime",
        "projection_vs_adopted",
        Decimal(-2_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_atwater_kent_museum",
        "overtime",
        "projection_vs_target",
        Decimal(-2_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_atwater_kent_museum",
        "positions",
        "projection_vs_target",
        Decimal(-1),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_auditing_city_controllers_office",
        "class_100",
        "projection_vs_adopted",
        Decimal(-30),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_auditing_city_controllers_office",
        "class_100",
        "projection_vs_target",
        Decimal(-30),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_city_commissioners_election_board",
        "positions",
        "ytd_variance",
        Decimal(2),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_city_council",
        "class_100",
        "ytd_variance",
        Decimal(2_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_district_attorney",
        "class_100",
        "ytd_variance",
        Decimal(-200),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_district_attorney",
        "overtime",
        "ytd_variance",
        Decimal(2),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_fairmount_park",
        "class_100",
        "projection_vs_target",
        Decimal(-30),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_fairmount_park",
        "overtime",
        "projection_vs_target",
        Decimal(3_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_fairmount_park",
        "overtime",
        "ytd_variance",
        Decimal(-200_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_historical_commission",
        "class_100",
        "ytd_variance",
        Decimal(-20),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_human_services",
        "positions",
        "ytd_variance",
        Decimal(-1),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_l_and_i_zoning_board_of_adjustment",
        "class_100",
        "ytd_variance",
        Decimal(-200),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_l_and_i_zoning_board_of_adjustment",
        "positions",
        "projection_vs_adopted",
        Decimal(1),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_l_and_i_zoning_board_of_adjustment",
        "positions",
        "projection_vs_target",
        Decimal(1),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_managing_directors_office",
        "class_100",
        "ytd_variance",
        Decimal(-199_998),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_office_of_homeless_services",
        "class_100",
        "ytd_variance",
        Decimal(-30),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_office_of_human_resources",
        "class_100",
        "projection_vs_target",
        Decimal(2_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_office_of_human_resources",
        "overtime",
        "ytd_variance",
        Decimal(-31),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_office_of_innovation_and_technology",
        "overtime",
        "projection_vs_adopted",
        Decimal(-200),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_office_of_innovation_and_technology",
        "overtime",
        "projection_vs_target",
        Decimal(-200),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_prisons",
        "class_100",
        "projection_vs_adopted",
        Decimal(-2_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_procurement",
        "class_100",
        "ytd_variance",
        Decimal(-20),
    ),
    (edition_of("2007-12-31"), HEALTH, "class_100", "projection_vs_adopted", Decimal(-20)),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_public_property",
        "class_100",
        "projection_vs_adopted",
        Decimal(-200),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_public_property",
        "class_100",
        "projection_vs_target",
        Decimal(-200),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_records",
        "class_100",
        "projection_vs_adopted",
        Decimal(-3_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_records",
        "class_100",
        "projection_vs_target",
        Decimal(-3_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_recreation",
        "class_100",
        "ytd_variance",
        Decimal(-20),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_sheriff",
        "class_100",
        "projection_vs_adopted",
        Decimal(1),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_adopted",
        Decimal(2_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_group_city_representative_commerce",
        "overtime",
        "ytd_variance",
        Decimal(200),
    ),
    (
        edition_of("2008-03-31"),
        "line=general_support|section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(166_012),
    ),
    (
        edition_of("2008-06-30"),
        "line=general_support|section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(165_005),
    ),
    (
        edition_of("2008-09-30"),
        "line=general_support|section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(145_666),
    ),
    (edition_of("2008-09-30"), TOTAL, "overtime", "ytd_variance", Decimal(-1)),
    (
        edition_of("2008-09-30"),
        "section=phl_dept_city_commissioners_election_board",
        "class_100",
        "ytd_variance",
        Decimal(-1),
    ),
    (
        edition_of("2008-12-31"),
        "line=general_support|section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(144_604),
    ),
    (
        edition_of("2008-12-31"),
        "section=phl_dept_board_of_ethics",
        "overtime",
        "projection_vs_adopted",
        Decimal(-1),
    ),
    (
        edition_of("2008-12-31"),
        "section=phl_dept_managing_directors_office",
        "overtime",
        "ytd_variance",
        Decimal(-1),
    ),
    (
        edition_of("2009-03-31"),
        "line=general_support|section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(156_182),
    ),
    (
        edition_of("2009-06-30"),
        "line=general_support|section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(151_791),
    ),
    (edition_of("2009-09-30"), TOTAL, "class_100", "ytd_variance", Decimal(1)),
    (edition_of("2010-03-31"), TOTAL, "class_100", "ytd_variance", Decimal(-1)),
    (
        edition_of("2010-03-31"),
        "section=phl_dept_atwater_kent_museum",
        "class_100",
        "ytd_variance",
        Decimal(-1),
    ),
    (edition_of("2010-03-31"), "section=phl_dept_finance", "overtime", "ytd_variance", Decimal(-1)),
    (
        edition_of("2010-03-31"),
        "section=phl_dept_managing_directors_office",
        "overtime",
        "ytd_variance",
        Decimal(-1),
    ),
    (
        edition_of("2010-09-30"),
        "line=early_childhood_youth_and_womens_health|section=phl_dept_public_health",
        "overtime",
        "ytd_variance",
        Decimal(37_645),
    ),
    (
        edition_of("2010-12-31"),
        "line=early_childhood_youth_and_womens_health|section=phl_dept_public_health",
        "overtime",
        "ytd_variance",
        Decimal(23_195),
    ),
    (edition_of("2010-12-31"), TOTAL, "class_100", "ytd_variance", Decimal(-1)),
    (edition_of("2010-12-31"), TOTAL, "overtime", "ytd_variance", Decimal(1_066)),
    (
        edition_of("2011-03-31"),
        "line=early_childhood_youth_and_womens_health|section=phl_dept_public_health",
        "overtime",
        "ytd_variance",
        Decimal(7_285),
    ),
    (edition_of("2011-03-31"), TOTAL, "overtime", "ytd_variance", Decimal(1_066)),
    (
        edition_of("2011-09-30"),
        "line=community_based_prevention_services|section=phl_dept_human_services",
        "positions",
        "ytd_variance",
        Decimal(1),
    ),
    (
        edition_of("2011-09-30"),
        "section=phl_dept_law",
        "class_100",
        "projection_vs_adopted",
        Decimal(2_673_618),
    ),
    (
        edition_of("2011-09-30"),
        "section=phl_dept_law",
        "class_100",
        "projection_vs_target",
        Decimal(4_127_977),
    ),
    (edition_of("2011-12-31"), TOTAL, "class_100", "ytd_variance", Decimal(-1)),
    (
        edition_of("2011-12-31"),
        "section=phl_dept_law",
        "class_100",
        "projection_vs_adopted",
        Decimal(2_561_233),
    ),
    (
        edition_of("2011-12-31"),
        "section=phl_dept_law",
        "class_100",
        "projection_vs_target",
        Decimal(4_127_977),
    ),
    (
        edition_of("2012-03-31"),
        "section=phl_dept_capital_program_office",
        "overtime",
        "projection_vs_adopted",
        Decimal(-1),
    ),
    (edition_of("2012-03-31"), FJD, "overtime", "projection_vs_adopted", Decimal(-2_000)),
    (
        edition_of("2012-03-31"),
        "section=phl_dept_law",
        "class_100",
        "projection_vs_adopted",
        Decimal(2_561_233),
    ),
    (
        edition_of("2012-03-31"),
        "section=phl_dept_law",
        "class_100",
        "projection_vs_target",
        Decimal(4_127_977),
    ),
    (edition_of("2013-03-31"), TOTAL, "overtime", "ytd_variance", Decimal(-1)),
    (
        edition_of("2013-06-30"),
        "line=administration_and_management|section=phl_dept_human_services",
        "overtime",
        "projection_vs_target",
        Decimal(-1),
    ),
    (
        edition_of("2013-06-30"),
        "line=juvenile_justice_services|section=phl_dept_human_services",
        "overtime",
        "projection_vs_target",
        Decimal(1),
    ),
    (edition_of("2013-09-30"), TOTAL, "overtime", "projection_vs_adopted", Decimal(3_000)),
    (
        edition_of("2013-12-31"),
        "section=phl_dept_mayors_office_of_transportation_and_utilities",
        "class_100",
        "ytd_variance",
        Decimal(-1),
    ),
}
SCAN_PARENT_FAILURES = {
    (edition_of("2007-09-30"), FJD, "class_100", "adopted", Decimal(-2_000_000)),
    (edition_of("2007-09-30"), HEALTH, "positions", "actual_fy1", Decimal(-10)),
    (
        edition_of("2007-09-30"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(-145_817),
    ),
    (edition_of("2007-09-30"), "section=phl_dept_streets", "overtime", "ytd_target", Decimal(10)),
    (edition_of("2007-12-31"), FJD, "class_100", "actual_fy1", Decimal(-30_200_000)),
    (edition_of("2007-12-31"), FJD, "class_100", "actual_fy2", Decimal(-20_000_000)),
    (edition_of("2007-12-31"), FJD, "class_100", "projection", Decimal(100)),
    (edition_of("2007-12-31"), FJD, "overtime", "ytd_actual", Decimal(1)),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "actual_fy1",
        Decimal(211),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "actual_fy3",
        Decimal(-20_000_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_target",
        Decimal(200),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_human_services",
        "overtime",
        "actual_fy3",
        Decimal(10),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_human_services",
        "overtime",
        "target",
        Decimal(-2_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_human_services",
        "overtime",
        "ytd_target",
        Decimal(1),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_human_services",
        "positions",
        "ytd_actual",
        Decimal(-1),
    ),
    (edition_of("2007-12-31"), HEALTH, "class_100", "actual_fy3", Decimal(-20)),
    (edition_of("2007-12-31"), HEALTH, "class_100", "adopted", Decimal(20)),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_streets",
        "overtime",
        "actual_fy3",
        Decimal(1_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_streets",
        "overtime",
        "projection",
        Decimal(-20_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_adopted",
        Decimal(2_000),
    ),
    (
        edition_of("2007-12-31"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(-153_508),
    ),
    (
        edition_of("2008-03-31"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(-166_012),
    ),
    (
        edition_of("2008-06-30"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(-165_005),
    ),
    (edition_of("2008-09-30"), FJD, "class_100", "ytd_target", Decimal(-1)),
    (edition_of("2008-09-30"), FJD, "class_100", "ytd_variance", Decimal(-1)),
    (
        edition_of("2008-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_target",
        Decimal(-1),
    ),
    (
        edition_of("2008-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_variance",
        Decimal(-1),
    ),
    (edition_of("2008-09-30"), HEALTH, "class_100", "ytd_target", Decimal(-2)),
    (edition_of("2008-09-30"), HEALTH, "class_100", "ytd_variance", Decimal(-2)),
    (
        edition_of("2008-09-30"),
        "section=phl_dept_streets",
        "class_100",
        "ytd_target",
        Decimal(561_808),
    ),
    (
        edition_of("2008-09-30"),
        "section=phl_dept_streets",
        "class_100",
        "ytd_variance",
        Decimal(561_808),
    ),
    (
        edition_of("2008-09-30"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(-145_666),
    ),
    (
        edition_of("2008-12-31"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(-144_604),
    ),
    (
        edition_of("2009-03-31"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(-156_182),
    ),
    (
        edition_of("2009-06-30"),
        "section=phl_dept_streets",
        "overtime",
        "projection_vs_target",
        Decimal(-151_791),
    ),
    (
        edition_of("2010-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "actual_fy1",
        Decimal(-212_688_106),
    ),
    (
        edition_of("2010-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "adopted",
        Decimal(-219_825_531),
    ),
    (
        edition_of("2010-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "projection",
        Decimal(-211_266_194),
    ),
    (
        edition_of("2010-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "projection_vs_adopted",
        Decimal(-8_559_337),
    ),
    (
        edition_of("2010-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "target",
        Decimal(-210_611_194),
    ),
    (
        edition_of("2010-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_actual",
        Decimal(-179_357_775),
    ),
    (
        edition_of("2010-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_target",
        Decimal(-205_086_619),
    ),
    (
        edition_of("2010-09-30"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_variance",
        Decimal(-25_728_844),
    ),
    (edition_of("2010-09-30"), HEALTH, "overtime", "ytd_variance", Decimal(-37_645)),
    (
        edition_of("2010-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "actual_fy1",
        Decimal(-212_688_106),
    ),
    (
        edition_of("2010-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "adopted",
        Decimal(-219_825_531),
    ),
    (
        edition_of("2010-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "projection",
        Decimal(-210_611_196),
    ),
    (
        edition_of("2010-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "projection_vs_adopted",
        Decimal(-9_214_335),
    ),
    (
        edition_of("2010-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "projection_vs_target",
        Decimal(2),
    ),
    (
        edition_of("2010-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "target",
        Decimal(-210_611_194),
    ),
    (
        edition_of("2010-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_actual",
        Decimal(-197_532_896),
    ),
    (
        edition_of("2010-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_target",
        Decimal(-216_149_780),
    ),
    (
        edition_of("2010-12-31"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_variance",
        Decimal(-18_616_884),
    ),
    (edition_of("2010-12-31"), HEALTH, "overtime", "ytd_variance", Decimal(-23_195)),
    (edition_of("2011-03-31"), HEALTH, "overtime", "ytd_variance", Decimal(-7_285)),
    (
        edition_of("2011-09-30"),
        "section=phl_dept_human_services",
        "positions",
        "ytd_actual",
        Decimal(-1),
    ),
    (edition_of("2011-12-31"), FJD, "positions", "projection", Decimal(21)),
    (edition_of("2012-03-31"), FJD, "overtime", "adopted", Decimal(2_000)),
    (edition_of("2012-06-30"), HEALTH, "class_100", "projection", Decimal(167_499)),
    (edition_of("2012-06-30"), HEALTH, "class_100", "projection_vs_adopted", Decimal(-167_499)),
    (edition_of("2012-06-30"), HEALTH, "class_100", "projection_vs_target", Decimal(-167_499)),
    (edition_of("2012-09-30"), HEALTH, "class_100", "actual_fy1", Decimal(1_902_842)),
    (edition_of("2012-09-30"), HEALTH, "class_100", "adopted", Decimal(2_379_996)),
    (edition_of("2012-09-30"), HEALTH, "class_100", "projection", Decimal(2_379_996)),
    (edition_of("2012-09-30"), HEALTH, "class_100", "target", Decimal(2_379_996)),
    (edition_of("2012-09-30"), HEALTH, "class_100", "ytd_actual", Decimal(304_931)),
    (edition_of("2012-09-30"), HEALTH, "class_100", "ytd_target", Decimal(304_931)),
    (edition_of("2012-12-31"), HEALTH, "class_100", "actual_fy1", Decimal(1_902_842)),
    (edition_of("2012-12-31"), HEALTH, "class_100", "adopted", Decimal(2_379_996)),
    (edition_of("2012-12-31"), HEALTH, "class_100", "projection", Decimal(2_177_507)),
    (edition_of("2012-12-31"), HEALTH, "class_100", "projection_vs_adopted", Decimal(202_489)),
    (edition_of("2012-12-31"), HEALTH, "class_100", "target", Decimal(2_177_507)),
    (edition_of("2012-12-31"), HEALTH, "class_100", "ytd_actual", Decimal(633_220)),
    (edition_of("2012-12-31"), HEALTH, "class_100", "ytd_target", Decimal(1_003_155)),
    (edition_of("2012-12-31"), HEALTH, "class_100", "ytd_variance", Decimal(369_935)),
    (
        edition_of("2012-12-31"),
        "section=phl_dept_streets",
        "class_100",
        "ytd_target",
        Decimal(-1_026_702),
    ),
    (
        edition_of("2012-12-31"),
        "section=phl_dept_streets",
        "class_100",
        "ytd_variance",
        Decimal(-1_026_702),
    ),
    (
        edition_of("2013-03-31"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_target",
        Decimal(-1),
    ),
    (
        edition_of("2013-03-31"),
        "section=phl_dept_human_services",
        "class_100",
        "ytd_variance",
        Decimal(-1),
    ),
    (
        edition_of("2013-03-31"),
        "section=phl_dept_human_services",
        "positions",
        "projection_vs_target",
        Decimal(-1),
    ),
    (
        edition_of("2013-03-31"),
        "section=phl_dept_human_services",
        "positions",
        "target",
        Decimal(-1),
    ),
    (edition_of("2013-03-31"), HEALTH, "class_100", "actual_fy1", Decimal(1_902_842)),
    (edition_of("2013-03-31"), HEALTH, "class_100", "adopted", Decimal(2_379_996)),
    (edition_of("2013-03-31"), HEALTH, "class_100", "projection", Decimal(2_177_507)),
    (edition_of("2013-03-31"), HEALTH, "class_100", "projection_vs_adopted", Decimal(202_489)),
    (edition_of("2013-03-31"), HEALTH, "class_100", "target", Decimal(2_177_507)),
    (edition_of("2013-03-31"), HEALTH, "class_100", "ytd_actual", Decimal(1_282_648)),
    (edition_of("2013-03-31"), HEALTH, "class_100", "ytd_target", Decimal(1_282_648)),
    (edition_of("2013-06-30"), HEALTH, "class_100", "actual_fy1", Decimal(1_902_842)),
    (edition_of("2013-06-30"), HEALTH, "class_100", "adopted", Decimal(2_379_996)),
    (edition_of("2013-06-30"), HEALTH, "class_100", "projection", Decimal(2_177_507)),
    (edition_of("2013-06-30"), HEALTH, "class_100", "projection_vs_adopted", Decimal(202_489)),
    (edition_of("2013-06-30"), HEALTH, "class_100", "target", Decimal(2_177_507)),
    (edition_of("2013-09-30"), HEALTH, "class_100", "actual_fy2", Decimal(1_902_842)),
    (edition_of("2013-12-31"), HEALTH, "class_100", "actual_fy2", Decimal(1_902_842)),
}
# The gaps of each of the 26, as (citywide sums, differences, parent sums). A sum is a gap
# exactly when a cell it reads holds no number (`gaps_of`).
SCAN_GAPS = {
    edition_of("2007-09-30"): (15, 72, 48),
    edition_of("2007-12-31"): (18, 58, 27),
    edition_of("2008-03-31"): (1, 6, 4),
    edition_of("2008-06-30"): (0, 2, 4),
    edition_of("2008-09-30"): (0, 22, 18),
    edition_of("2008-12-31"): (5, 26, 21),
    edition_of("2009-03-31"): (1, 12, 10),
    edition_of("2009-06-30"): (4, 30, 21),
    edition_of("2009-09-30"): (8, 11, 5),
    edition_of("2009-12-31"): (2, 9, 6),
    edition_of("2010-03-31"): (3, 9, 6),
    edition_of("2010-06-30"): (6, 14, 7),
    edition_of("2010-09-30"): (1, 11, 8),
    edition_of("2010-12-31"): (4, 13, 8),
    edition_of("2011-03-31"): (5, 11, 7),
    edition_of("2011-06-30"): (1, 10, 9),
    edition_of("2011-09-30"): (0, 11, 11),
    edition_of("2011-12-31"): (1, 15, 16),
    edition_of("2012-03-31"): (3, 8, 11),
    edition_of("2012-06-30"): (0, 2, 6),
    edition_of("2012-09-30"): (0, 0, 0),
    edition_of("2012-12-31"): (1, 2, 0),
    edition_of("2013-03-31"): (1, 2, 0),
    edition_of("2013-06-30"): (2, 5, 4),
    edition_of("2013-09-30"): (0, 2, 2),
    edition_of("2013-12-31"): (0, 1, 1),
}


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


def gaps_of(table: Table, results: tuple[Result, ...]) -> tuple[int, int, int]:
    empty = {
        (row.key, column.name)
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if not isinstance(cell, Amount)
    }
    counts: Counter[str] = Counter()
    for result in results:
        reads = {(operand.row, operand.column) for operand in (result.total, *result.parts)}
        missing = result.outcome is Outcome.MISSING_OPERAND
        assert missing is bool(reads & empty), (table.doc_sha256, result.key)
        if missing:
            check = result.key.check_id
            counts["differences" if check in DIFFERENCES else check] += 1
    return (
        counts["departments_add_up"],
        counts["differences"],
        counts["parent_is_sub_blocks"],
    )


def citywide_sums(forms: dict[str, str]) -> Outcomes:
    expected: Outcomes = {
        (edition, TOTAL, metric, column): (Outcome.PASS, Decimal(0))
        for edition, form in forms.items()
        for metric in METRICS
        for column in FORMS[form]
    }
    for edition, metric, column, residual in CITYWIDE_FAILURES | SCAN_CITYWIDE_FAILURES:
        if edition in forms:
            expected[(edition, TOTAL, metric, column)] = (Outcome.FAIL, residual)
    for edition, metric, column in SCAN_CITYWIDE_GAPS:
        if edition in forms:
            expected[(edition, TOTAL, metric, column)] = (Outcome.MISSING_OPERAND, None)
    return expected


def fixture_forms() -> dict[str, str]:
    scans = {run.edition: run.era for run in O3_SCAN_RUNS if run.rows is not None}
    return {run.edition: run.era for run in RUNS} | scans


@cache
def fixture_results() -> dict[str, tuple[Result, ...]]:
    results = {}
    for edition, era in fixture_forms().items():
        table = table_of(edition)
        report = run_checks([table], [checks_for(era, context(edition).period)])
        assert report.findings == (), edition
        assert {result.bound for result in report.results} == {Decimal(0)}, edition
        results[edition] = report.results
    return results


def test_the_citywide_rows_are_the_exact_sums_of_the_departments() -> None:
    forms = fixture_forms()
    assert len(forms) == 13
    found = outcomes(list(forms), fixture_results(), "departments_add_up")
    assert found == citywide_sums(forms)
    assert Counter(outcome for outcome, _ in found.values()) == {
        Outcome.PASS: 356,
        Outcome.FAIL: 26,
        Outcome.MISSING_OPERAND: 20,
    }
    streets = {"phl_dept_streets", "phl_dept_streets_sanitation"}
    for edition in forms:
        for result in fixture_results()[edition]:
            if result.key.check_id != "departments_add_up":
                continue
            parts = [dict(operand.row.parts) for operand in result.parts]
            lines = {part["line"] for part in parts if "line" in part}
            package = result.key.row == CLASS_100_TOTAL and edition == edition_of("2012-09-30")
            assert lines == ({NON_REP} if package else set()), (edition, result.key)
            if edition in {run.edition for run in O3_SCAN_RUNS}:
                assert streets <= {part.get("section") for part in parts}, (edition, result.key)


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
    editions = list(fixture_forms())
    results = fixture_results()
    sums = [r for e in editions for r in results[e] if r.key.check_id == "parent_is_sub_blocks"]
    assert {r.severity for r in sums} == {Severity.WARN}
    found = outcomes(editions, results, "parent_is_sub_blocks")
    failed = {
        (*key, residual) for key, (outcome, residual) in found.items() if outcome is Outcome.FAIL
    }
    misses = PARENT_MISSES | SCAN_PARENT_FAILURES
    assert failed == {each for each in misses if each[0] in editions}
    for edition in editions:
        gaps = gaps_of(table_of(edition), results[edition])
        assert gaps == SCAN_GAPS.get(edition, (0, 0, 0)), edition
    assert Counter(outcome for outcome, _ in found.values()) == {
        Outcome.PASS: 1_122,
        Outcome.FAIL: 23,
        Outcome.MISSING_OPERAND: 61,
    }
    gate = checked_fixtures()[Q1_2015].gate
    assert gate.passed
    assert gate.blocking == ()
    missed = {r.key for r in sums if r.outcome is Outcome.FAIL}
    assert not missed & {result.key for result, _ in gate.covered}
    scans = tuple(edition for edition in editions if edition not in {run.edition for run in RUNS})
    assert scans == tuple(run.edition for run in O3_SCAN_RUNS)
    for edition, each in checked(scans).items():
        blocking = {result.key.check_id for result in each.gate.blocking}
        assert "parent_is_sub_blocks" not in blocking, edition


def test_the_scans_of_table_o3_are_parsed_once_their_pages_are_read() -> None:
    assert [spec.id for spec in repo().catalog.datasets] == [
        "qcmr_positions",
        "qcmr_obligations",
        TABLE,
        "qcmr_cash",
        "bib_obligation_history",
    ]
    spec = repo().catalog.dataset(TABLE)
    assert (spec.tables, spec.withheld) == ((TABLE,), ())
    read = tuple(run.edition for run in O3_SCAN_RUNS)
    every = check_all(
        [parsed_document(edition) for edition in (*(run.edition for run in RUNS), *read)], repo()
    )
    scans = {run.edition for run in SCAN_RUNS}
    assert len(scans) == 26
    gated = {
        each.version.edition.id(): each
        for each in every
        if each.dataset == TABLE and each.version.edition.id() in scans
    }
    assert len(gated) == 26
    for name, each in gated.items():
        sha8 = each.version.sha256[:8]
        codes = [(f.severity, f.code, f.subject) for f in each.gate.findings]
        if name not in read:
            assert not each.parsed, name
            assert codes == [(Severity.BLOCK, "not_parsed", f"{sha8}:{TABLE}")], name
            continue
        (document,) = each.parsed
        assert document.doc.sha256 == each.version.sha256, name
        assert (Severity.BLOCK, "not_parsed", f"{sha8}:{TABLE}") not in codes, name
        assert not each.gate.passed, name
    assert len([name for name in gated if name not in read]) == 22
    stops = {
        name: Counter(f.code for f in gated[name].gate.findings if f.severity is Severity.BLOCK)
        for name in read
    }
    assert stops == {
        "qcmr:2007-09-30:none": {"unpinned_value": 266, "unreadable_cell": 95},
        "qcmr:2011-03-31:none": {"unpinned_value": 43, "unreadable_cell": 11, "blank_cell": 2},
        "qcmr:2012-06-30:none": {"unpinned_value": 9, "blank_cell": 6},
        "qcmr:2012-09-30:none": {"unpinned_value": 28},
    }

import os
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum
from fnmatch import fnmatchcase
from functools import cache
from hashlib import sha256
from itertools import product
from json import loads
from pathlib import Path
from typing import Any, assert_never

import pyarrow.parquet as pq
import pytest
from packages.checkedtables.tests.ink import cell_refs
from packages.datadesk.tests.fixtures.cash import RUNS as CASH_RUNS
from packages.datadesk.tests.fixtures.o2 import RUNS as O2_RUNS
from packages.datadesk.tests.fixtures.o3 import HELD_SCAN_RUN as O3_HELD_SCAN_RUN
from packages.datadesk.tests.fixtures.o3 import RUNS as O3_RUNS
from packages.datadesk.tests.fixtures.o3 import SCAN_RUNS as O3_SCAN_RUNS
from packages.datadesk.tests.fixtures.p1 import ALL_RUNS
from packages.datadesk.tests.fixtures.scans import RUNS as SCANS
from pyarrow import BufferReader
from tests.test_fy2007_pages import (
    PAGES,
    checked_fy2007,
    read_as_the_run_does,
)
from tests.test_held_reports import EVERY as HELD_SPAN
from tests.test_held_reports import held_o3_scans, held_reports, text_words
from tests.test_obligations_checks import parsed_document as o2_document
from tests.test_obligations_checks import scan_document as o2_scan_document
from tests.test_positions_checks import EDITIONS_TO_FY2026
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique
from tests.test_positions_release import measures_of
from tests.test_qcmr_cash import SCAN_BY_EDITION, context, job
from tests.test_qcmr_cash import parsed_document as cash_document
from tests.test_qcmr_cash import scan_document as cash_scan_document
from tests.test_qcmr_obligations import repo
from tests.test_qcmr_personal_services import parsed_document as o3_document
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable, Text, Unreadable
from checkedtables.checks.acks import Gate
from checkedtables.refs import Box
from checkedtables.table import RowKey, RowKind, Table
from checkedtables.words import Page
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import Failed, Parsed, ParsedDocument, Waiting
from datadesk.core.measures import (
    Derived,
    MeasureSet,
    NotPublished,
    Scope,
    Stated,
    dated_as,
    measure_for,
    period_of,
    scope_for,
)
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.records import EditionNote, label_printed
from datadesk.core.release.plan import PanelNotes
from datadesk.core.release.proof import proof_of
from datadesk.core.release.rows import DERIVED, ReleaseRow, to_release_rows
from datadesk.core.vintage import select_canonical
from datadesk.core.vocab import Window
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.run_panel import PANEL_PATH, panel_notes

REPO = Path(__file__).parents[1]
BASELINE = REPO / "docs" / "evidence" / "baseline"
PINNED = "2026.08.02"
FAMILIES = ("qcmr_cash", "qcmr_obligations", "qcmr_personal_services")
REVENUE = "qcmr_cash_revenue"
EXPENSE = "qcmr_cash_expense"
LIFECYCLE = "qcmr_cash_lifecycle"
BALANCES = "qcmr_cash_balances"
OBLIGATIONS = "qcmr_obligations"
PERSONAL_SERVICES = "qcmr_personal_services"
TABLES = (REVENUE, EXPENSE, LIFECYCLE, BALANCES, OBLIGATIONS, PERSONAL_SERVICES)
MONTHS = tuple(f"m{month:02d}" for month in range(1, 13))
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
PRIORS = ("actual_fy3", "actual_fy2", "actual_fy1")
COLUMNS = {
    REVENUE: (*MONTHS, "total", "accrued", "not_accrued", "under_over", "budget", "estimate"),
    EXPENSE: (
        *MONTHS,
        "total",
        "vouchers_payable",
        "encumbrances",
        "mergers",
        "budget",
        "estimate",
    ),
    LIFECYCLE: (*MONTHS, "total"),
    BALANCES: MONTHS,
    OBLIGATIONS: NINE,
    PERSONAL_SERVICES: (*PRIORS, *NINE[1:]),
}
IDENTITY = ("edition", "row", "entity_id", "entity_qualifier", "section", "label")
COLUMNS_FILE = BASELINE / f"qcmr_columns_{PINNED}.tsv"
COLUMNS_HEADER = ("table", "edition", "column", "index", "caption", "value_year", "role")
FIELDS = (
    "document_id",
    "row_index",
    "row_kind",
    "section",
    "label",
    "entity_id",
    "entity_qualifier",
    "column_index",
    "column_name",
    "column_role",
    "value_year",
    "value",
    "value_text",
)
DOCUMENT = re.compile(r"(?P<family>qcmr_[a-z_]+)_fy(?P<year>\d\d)_q(?P<quarter>[1-4])")
LAST_LEGACY = "2010-06-30"
FIRST_NOT_ACCRUED = "2016-09-30"
FIRST_YEAR_END = "2011-06-30"
# The old FY2014 Q4 O-2 holds five of the six columns the page prints, read from the right: its
# first column holds Projection (Over) Under Adopted, its fifth FY 13 Actual.
REVERSED = {
    (OBLIGATIONS, "qcmr:2014-06-30:none"): (
        "projection_vs_adopted",
        "projection",
        "target",
        "adopted",
        "prior_actual",
    ),
}
CASH_ROWS = {
    f"phl_cash_{entity}": key
    for entity, key in (
        ("real_estate_tax", "grid=revenue|line=real_estate_tax"),
        ("wage_earnings_np", "grid=revenue|line=wage_earnings_net_profits"),
        ("realty_transfer", "grid=revenue|line=realty_transfer_tax"),
        ("sales_tax", "grid=revenue|line=sales_tax"),
        ("birt", "grid=revenue|line=business_income_receipts_tax"),
        ("beverage_tax", "grid=revenue|line=beverage_tax"),
        ("other_taxes", "grid=revenue|line=other_taxes"),
        ("local_nontax", "grid=revenue|line=locally_generated_non_tax"),
        ("other_governments", "grid=revenue|line=other_governments"),
        ("pica_other_governments", "grid=revenue|line=pica_other_governments"),
        ("interfund_transfers", "grid=revenue|line=interfund_transfers"),
        ("total_current_revenue", "grid=revenue|line=total_current_revenue"),
        ("prior_year_revenue", "grid=revenue|line=collection_of_prior_year_revenue"),
        ("total_receipts", "grid=revenue|line=total_cash_receipts"),
        ("nonbudget_items", "grid=revenue|line=non_budget_items"),
        ("nonrevenue_receipts", "grid=revenue|line=non_revenue_receipts"),
        ("fund_balance_adjustments", "grid=revenue|line=other_fund_balance_adjustments"),
        (
            "city_pica_wage_earnings_np_gross",
            "grid=revenue|memo=city_pica_wage_earnings_net_profits",
        ),
        ("tax_to_pica", "grid=revenue|memo=tax_to_pica"),
        ("other_governments_current_year", "grid=revenue|memo=other_governments_current_year"),
        ("other_governments_prior_year", "grid=revenue|memo=other_governments_prior_year"),
        ("pica_city_account", "grid=revenue|memo=pica_city_account"),
        ("pica_debt_service", "grid=revenue|memo=pica_debt_service"),
        ("payroll", "grid=expense|line=payroll"),
        ("employee_benefits", "grid=expense|line=employee_benefits"),
        ("pension", "grid=expense|line=pension"),
        ("purchase_services", "grid=expense|line=purchase_of_services"),
        ("materials_equipment", "grid=expense|line=materials_equipment"),
        ("contributions", "grid=expense|line=contributions_indemnities"),
        ("debt_service_short", "grid=expense|line=debt_service_short_term"),
        ("debt_service_long", "grid=expense|line=debt_service_long_term"),
        ("interfund_charges", "grid=expense|line=interfund_charges"),
        ("advances_misc", "grid=expense|line=advances_misc_payments_labor_obligations"),
        ("current_year_appropriation", "grid=expense|line=current_year_appropriation"),
        ("prior_year_vouchers", "grid=expense|line=prior_year_vouchers_payable"),
        ("prior_year_encumbrances", "grid=expense|line=prior_year_encumbrances"),
        ("total_disbursements", "grid=expense|line=total_disbursements"),
        ("opening_balance", "grid=lifecycle|line=opening_balance"),
        ("excess_receipts", "grid=lifecycle|line=excess_of_receipts_over_disbursements"),
        ("tran", "grid=lifecycle|line=tran"),
        ("closing_balance", "grid=lifecycle|line=closing_balance"),
        ("fund_general", "grid=balances|line=general"),
        ("fund_grants", "grid=balances|line=grants_revenue"),
        ("fund_community_dev", "grid=balances|line=community_development"),
        ("fund_vehicle_rental", "grid=balances|line=vehicle_rental_tax"),
        ("fund_hospital_assessment", "grid=balances|line=hospital_assessment_fund"),
        ("fund_housing_trust", "grid=balances|line=housing_trust_fund"),
        ("fund_budget_stabilization", "grid=balances|line=budget_stabilization_fund"),
        ("fund_transportation", "grid=balances|line=transportation_fund"),
        ("fund_other", "grid=balances|line=other_funds"),
        ("total_operating_funds", "grid=balances|line=total_operating_funds"),
        ("fund_capital_improvement", "grid=balances|line=capital_improvement"),
        ("fund_industrial_dev", "grid=balances|line=industrial_and_commercial_development"),
        ("total_capital_funds", "grid=balances|line=total_capital_funds"),
        ("total_fund_equity", "grid=balances|line=total_fund_equity"),
    )
}
GRID = re.compile(r"grid=(?P<grid>[a-z]+)\|")
NUMBER = re.compile(
    r"(?P<open>\()?(?P<minus>-)?(?P<whole>\d{1,3}(?:,\d{3})+|\d+)(?P<point>\.\d+)?(?(open)\))"
)
# QCASH: the old reads a comma, a space or a colon where the page prints the decimal point, as
# "211,3", "98 9", "(29 1)", "67: 3" and "297 .3".
CASH_POINT = re.compile(r"(?P<open>\()?(?P<whole>\d+)(?:,| \.?|: ?)(?P<tenth>\d)(?(open)\))")
TICK = re.compile(r"(?P<text>.*?) ?`")
# The old FY2007 Q3 and Q4 cash reads most texts without a decimal point as tenths, "140" as 14.0.
# ODD lists the cells it reads as whole millions, such as "338".
TENTHS = {"qcmr:2007-03-31:none", "qcmr:2007-06-30:none"}
OLD_ZERO_LETTER = "o"
ODD = """
qcmr_cash_expense | qcmr:2007-03-31:none | 5 | m04 | 338 | 338000000
qcmr_cash_expense | qcmr:2007-03-31:none | 5 | m11 | 322 | 322000000
qcmr_cash_expense | qcmr:2007-03-31:none | 7 | m04 | 173 | 173000000
qcmr_cash_expense | qcmr:2007-03-31:none | 7 | m11 | (41) | -41000000
qcmr_cash_expense | qcmr:2007-03-31:none | 9 | m10 | 63 | 63000000
qcmr_cash_expense | qcmr:2007-03-31:none | 9 | m11 | 76 | 76000000
qcmr_cash_expense | qcmr:2007-03-31:none | 10 | m04 | 13 | 13000000
qcmr_cash_expense | qcmr:2007-03-31:none | 10 | mergers | (2 1) | -21000000
qcmr_cash_expense | qcmr:2007-03-31:none | 12 | m04 | 07 | 7000000
qcmr_cash_expense | qcmr:2007-03-31:none | 12 | m10 | 08 | 8000000
qcmr_cash_expense | qcmr:2007-06-30:none | 6 | m09 | 6.0 | 8000000
qcmr_cash_expense | qcmr:2007-06-30:none | 7 | m11 | 38.8 | 39800000
qcmr_cash_expense | qcmr:2007-06-30:none | 9 | m12 | 6.6 | 8600000
qcmr_cash_expense | qcmr:2010-12-31:none | 5 | m02 | 34.D | 34000000
qcmr_cash_expense | qcmr:2010-12-31:none | 7 | m07 | 88.B | 88800000
qcmr_cash_lifecycle | qcmr:2009-09-30:none | 24 | m01 | (59.8j | -59800000
qcmr_cash_lifecycle | qcmr:2010-12-31:none | 21 | m05 | 2&0.9 | 260900000
qcmr_cash_lifecycle | qcmr:2010-12-31:none | 21 | m12 | 1o4.o | 104000000
qcmr_cash_revenue | qcmr:2007-06-30:none | 3 | m06 | 65.8 | 85800000
qcmr_cash_revenue | qcmr:2007-06-30:none | 3 | m11 | 108.7 | 109700000
qcmr_cash_revenue | qcmr:2007-06-30:none | 3 | total | 1,165.9 | 1185900000
qcmr_cash_revenue | qcmr:2007-06-30:none | 6 | m12 | 25.B | 25800000
qcmr_cash_revenue | qcmr:2007-09-30:none | 4 | under_over | 0,0 | -
qcmr_cash_revenue | qcmr:2007-09-30:none | 9 | under_over | 0,0 | -
qcmr_cash_revenue | qcmr:2007-09-30:none | 10 | under_over | 0,0 | -
qcmr_obligations | qcmr:2011-03-31:none | 13 | projection_vs_target | 0 0 | 0
qcmr_obligations | qcmr:2011-03-31:none | 20 | projection_vs_target | 0 0 | 0
qcmr_personal_services | qcmr:2008-06-30:none | 110 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 242 | projection_vs_target | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 243 | projection_vs_target | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 244 | target | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 261 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 261 | projection_vs_target | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 262 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 266 | projection_vs_target | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 304 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 304 | projection_vs_target | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 325 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2008-06-30:none | 325 | projection_vs_target | o | 0
qcmr_personal_services | qcmr:2009-06-30:none | 226 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2010-06-30:none | 137 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2010-06-30:none | 138 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2010-06-30:none | 223 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2010-06-30:none | 231 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2010-06-30:none | 252 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2010-06-30:none | 300 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2010-06-30:none | 305 | projection_vs_adopted | o | 0
qcmr_personal_services | qcmr:2011-06-30:none | 156 | projection_vs_target | o | 0
qcmr_personal_services | qcmr:2011-06-30:none | 267 | projection_vs_target | o | 0
qcmr_personal_services | qcmr:2011-06-30:none | 322 | projection_vs_target | o | 0
qcmr_personal_services | qcmr:2011-06-30:none | 337 | projection_vs_target | o | 0
"""
CASH_SCALE = Decimal(1_000_000)
MANAGING_DIRECTOR = "phl_dept_managing_directors_office"
RENAMED = (
    (
        EXPENSE,
        "2013-03-31",
        "2013-06-30",
        "phl_cash_advances_misc",
        "grid=expense|line=provision_for_labor_obligations",
    ),
    (
        OBLIGATIONS,
        "2008-03-31",
        "2008-06-30",
        "phl_rollup_city_representative_and_commerce",
        "dept=phl_group_city_representative_commerce",
    ),
    (
        OBLIGATIONS,
        "2013-09-30",
        "2016-06-30",
        "phl_dept_streets_transportation",
        "dept=phl_dept_streets",
    ),
    (
        OBLIGATIONS,
        "2016-09-30",
        "2025-06-30",
        "phl_dept_streets",
        "dept=phl_group_streets_sanitation",
    ),
    (
        OBLIGATIONS,
        "2015-09-30",
        "2026-06-30",
        "phl_oit_base",
        "dept=phl_dept_office_of_innovation_and_technology",
    ),
    (
        OBLIGATIONS,
        "2022-09-30",
        "2025-06-30",
        "phl_dept_citizens_police_oversight_commission",
        "dept=phl_managing_director_citizens_police_oversight_commission",
    ),
)
OBLIGATION_LINES = {
    "phl_obligations_general_fund_total": "line=total_general_fund",
    "phl_obligations_unassigned": "line=unassigned",
}
OBLIGATION_LABELS = {
    label: key
    for key, labels in (
        ("dept=phl_dept_sinking_fund_commission", ("Sinking Fund (Debt Service)",)),
        ("dept=phl_dept_finance_hero_scholarship_awards", ("Hero Award",)),
        (
            "dept=phl_dept_managing_director_legal_services",
            (
                "Legal Services icl. Defender Association",
                "Legal Services Icl. Defender Association",
            ),
        ),
        (
            "dept=phl_dept_finance_school_district_contribution",
            (
                "Finance Contribution to the School District",
                "Finance - Contribution to the School District",
            ),
        ),
        (
            "dept=phl_dept_licenses_and_inspections_demolition",
            ("Licenses & Inspections Demolitions",),
        ),
        (
            "dept=phl_finance_federal_reserve",
            (
                "Finance-Federal Reserve",
                "Finance-Grant Match and Federal Reserve",
                "Finance-Grant Match",
                "Finance-Federal Uncertainty",
            ),
        ),
        ("dept=phl_dept_commerce_economic_stimulus", ("City Rep. / Commerce-Economic Stimulus",)),
        ("dept=phl_dept_public_property_space_rentals", ("Public Property Space Rentais",)),
        (
            "line=provision_for_iaff_arbitration",
            ("Provision for a portion of the IAFF Arbitration",),
        ),
        ("line=provision_for_dc_33_contract", ("Provision for DC #33 Contract",)),
        ("line=non_rep_exempt_compensation_package", ("Non-Rep/Exempt Compensation Package",)),
        (
            "dept=phl_managing_director_citizens_police_oversight_commission",
            ("Managing Director-Citizens Police Oversight Com. (5)",),
        ),
    )
    for label in labels
}
METRICS = {
    "full time positions": "positions",
    "class 100 total oblig approp": "class_100",
    "class 100 overtime oblig approp": "overtime",
}
METRIC_LABELS = (
    ("Full-Time Positions", "positions"),
    ("Class 100 Total", "class_100"),
    ("Class 100 Overtime", "overtime"),
)
MOVED = (
    (
        "2007-07-01",
        "2026-06-30",
        "phl_oit_base",
        ("base", "phl_dept_office_of_innovation_and_technology"),
    ),
    (
        "2008-06-30",
        "2008-06-30",
        "phl_rollup_city_representative_and_commerce",
        ("", "phl_group_city_representative_commerce"),
    ),
    ("2014-06-30", "2015-06-30", "phl_dept_streets_transportation", ("", "phl_dept_streets")),
    ("2016-06-30", "2025-06-30", "phl_dept_streets", ("", "phl_group_streets_sanitation")),
    (
        "2016-06-30",
        "2017-06-30",
        "phl_dept_streets_sanitation",
        ("sanitation", "phl_group_streets_sanitation"),
    ),
)
PAGE_NUMBER = re.compile(r"\d+")
# The old FY2008 Q4 O-3 holds the block of the Medical Examiner's Office under the section of the
# block above it; the label of its first row prints the name.
BLOCKS = {("qcmr:2008-06-30:none", row): "Medical Examiner's Office" for row in (257, 258, 259)}
HUMAN_SERVICES = "phl_dept_human_services"
PUBLIC_HEALTH = "phl_dept_public_health"
COURTS = "phl_dept_first_judicial_district"
STREETS = "phl_dept_streets"
DIVISIONS = {
    "Administration & Management": ("administration_and_management", HUMAN_SERVICES),
    "Children & Youth": ("children_and_youth_child_welfare", HUMAN_SERVICES),
    "Community Based Prevention Services": ("community_based_prevention_services", HUMAN_SERVICES),
    "Contract Admin. and Program Evaluation": (
        "contract_admin_and_program_evaluation",
        HUMAN_SERVICES,
    ),
    "Juvenile Justice Services": ("juvenile_justice_services", HUMAN_SERVICES),
    "Performance Mgmt. & Accountability": (
        "performance_management_and_accountability",
        HUMAN_SERVICES,
    ),
    "Administration and Support Svcs.": ("administration_and_support_svcs", PUBLIC_HEALTH),
    "Aids Activities Coordinating Office": ("aids_activities_coordinating_office", PUBLIC_HEALTH),
    "Ambulatory Health Services": ("ambulatory_health_services", PUBLIC_HEALTH),
    "Chronic Disease": ("chronic_disease", PUBLIC_HEALTH),
    "Chronic Disease Control": ("chronic_disease_control", PUBLIC_HEALTH),
    "Early Childhood, Youth & Women's Hith.": (
        "early_childhood_youth_and_womens_health",
        PUBLIC_HEALTH,
    ),
    "Early Childhood, Youth & Women's Hlth.": (
        "early_childhood_youth_and_womens_health",
        PUBLIC_HEALTH,
    ),
    "Environmental Protection Services": ("environmental_protection_services", PUBLIC_HEALTH),
    "Infectious Disease Control": ("infectious_disease_control", PUBLIC_HEALTH),
    "Medical Examiner's Office": ("medical_examiners_office", PUBLIC_HEALTH),
    "Phila. Nursing Home": ("phila_nursing_home", PUBLIC_HEALTH),
    "Common Pleas Court": ("common_pleas_court", COURTS),
    "Court Administrator": ("office_of_court_administrator", COURTS),
    "Municipal Court": ("municipal_court", COURTS),
    "Traffic Court": ("traffic_court", COURTS),
    "Engineering Design & Surveying": ("engineering_design_and_surveying", STREETS),
    "General Support": ("general_support", STREETS),
    "Highways": ("highways", STREETS),
    "Street Lighting": ("street_lighting", STREETS),
    "Traffic Engineering": ("traffic_engineering", STREETS),
    "Transportation": ("transportation", "phl_group_streets_sanitation"),
    "MDO-Citizens Police Oversight Comm.": (
        "",
        "phl_managing_director_citizens_police_oversight_commission",
    ),
    "MDO-Clean and Green": ("", "phl_managing_director_clean_and_green"),
    "MDO-Public Safety": ("", "phl_managing_director_public_safety"),
    "OPS-Prison Oversight": ("", "phl_dept_office_of_prison_oversight"),
    "OPS-Base": ("base", "phl_dept_office_of_public_safety"),
    "Office of Housing & Community Dev.": (
        "",
        "phl_dept_office_of_housing_and_community_development",
    ),
    "Office of Behavioral Health and Intellectual disAbility": (
        "",
        "phl_dept_office_of_behavioral_health_and_intellectual_dis",
    ),
    "Office of Behavioral Health/Mental Retardation Services": (
        "",
        "phl_dept_office_of_behavioral_health_and_intellectual_dis",
    ),
    "Human Services": ("", HUMAN_SERVICES),
    "Capital Program Office, Mayor -": ("", "phl_dept_capital_program_office"),
    "Mayor's Office of Community Empowerment and Opportunity": (
        "",
        "phl_dept_mayors_office_of_community_empowerment_and_oppo",
    ),
    "Office of Community Schools and Pre-K": ("", "phl_dept_office_of_community_schools_and_pre_k"),
    "Office of the Chief Administrative Officer": (
        "",
        "phl_dept_office_of_the_chief_administrative_officer",
    ),
}


@dataclass(frozen=True, slots=True)
class OldLine:
    table: str
    edition: str
    row: int
    entity_id: str
    entity_qualifier: str
    section: str
    label: str
    texts: dict[str, str]


@dataclass(frozen=True, slots=True)
class OldColumn:
    index: int
    caption: str
    value_year: str
    role: str


def edition_of(document: str) -> tuple[str, str]:
    match = DOCUMENT.fullmatch(document)
    assert match, document
    fiscal_year, quarter = 2000 + int(match["year"]), int(match["quarter"])
    month = (quarter * 3 + 5) % 12 + 1
    year = fiscal_year - 1 if month >= 7 else fiscal_year
    return match["family"], f"qcmr:{year}-{month:02d}-{31 if month in (3, 12) else 30}:none"


def form_of(table: str, edition: str) -> tuple[str, ...]:
    end = edition.split(":")[1]
    legacy = end <= LAST_LEGACY
    year_end = end >= FIRST_YEAR_END and end.endswith("-06-30")
    match table:
        case "qcmr_cash_revenue" if legacy:
            return (*MONTHS, "total", "accrued", "under_over", "budget")
        case "qcmr_cash_revenue":
            accrued = ("accrued", "not_accrued") if end >= FIRST_NOT_ACCRUED else ("accrued",)
            return (*MONTHS, "total", *accrued, "estimate")
        case "qcmr_cash_expense":
            last = ("mergers", "budget") if legacy else ("estimate",)
            return (*MONTHS, "total", "vouchers_payable", "encumbrances", *last)
        case "qcmr_cash_lifecycle":
            return (*MONTHS, "total") if legacy else MONTHS
        case "qcmr_cash_balances":
            return MONTHS
    return tuple(
        column for column in COLUMNS[table] if not (year_end and column.startswith("ytd_"))
    )


def table_of(family: str, entity: str | None) -> str:
    if family != "qcmr_cash":
        return family
    grid = GRID.match(CASH_ROWS[entity or ""])
    assert grid, entity
    return f"qcmr_cash_{grid['grid']}"


def odd() -> dict[tuple[str, str, int, str], tuple[str, Decimal | None]]:
    return unique(
        ((table, edition, int(row), column), (text, Decimal(value) if value != "-" else None))
        for line in ODD.strip().splitlines()
        for table, edition, row, column, text, value in (line.split(" | "),)
    )


def read_number(family: str, edition: str, text: str) -> Decimal | None:
    ticked = TICK.fullmatch(text)
    if ticked:
        text = ticked["text"]
    if family == PERSONAL_SERVICES and text == OLD_ZERO_LETTER:
        return None
    scale = CASH_SCALE if family == "qcmr_cash" else Decimal(1)
    number = NUMBER.fullmatch(text)
    if number:
        value = Decimal(number["whole"].replace(",", "") + (number["point"] or ""))
        if edition in TENTHS and family == "qcmr_cash" and not number["point"]:
            value /= 10
        negative = number["open"] or number["minus"]
    else:
        point = CASH_POINT.fullmatch(text) if family == "qcmr_cash" else None
        if not point:
            return None
        value = Decimal(f"{point['whole']}.{point['tenth']}")
        negative = point["open"]
    return (-value if negative else value) * scale


def old_value(cell: tuple[str, str, int, str], family: str, text: str) -> Decimal | None:
    exceptions = odd()
    if cell in exceptions:
        listed, value = exceptions[cell]
        assert text == listed, (cell, text)
        return value
    return read_number(family, cell[1], text)


def spaced(text: str | None) -> str:
    return " ".join((text or "").split())


def baseline_lines(
    family: str, edition: str, cells: list[dict[str, Any]]
) -> tuple[dict[str, list[str]], list[str]]:
    grouped: dict[str, dict[int, list[dict[str, Any]]]] = {}
    for cell in cells:
        table = table_of(family, cell["entity_id"])
        grouped.setdefault(table, {}).setdefault(cell["row_index"], []).append(cell)
    lines: dict[str, list[str]] = {}
    columns: list[str] = []
    for table, rows in sorted(grouped.items()):
        indexes = sorted({cell["column_index"] for row in rows.values() for cell in row})
        form = REVERSED.get((table, edition), form_of(table, edition))
        assert len(indexes) <= len(form), (table, edition, indexes, form)
        named = dict(zip(indexes, form, strict=False))
        facts: dict[str, set[tuple[str, str, str]]] = {}
        for row_index, row in sorted(rows.items()):
            (head,) = {
                (
                    cell["entity_id"] or "",
                    cell["entity_qualifier"] or "",
                    cell["section"],
                    cell["label"],
                )
                for cell in row
            }
            texts = unique((named[cell["column_index"]], cell["value_text"] or "") for cell in row)
            for cell in row:
                column = named[cell["column_index"]]
                key = (table, edition, row_index, column)
                value = Decimal(cell["value"]) if cell["value"] is not None else None
                assert value == old_value(key, family, cell["value_text"] or ""), (key, cell)
                facts.setdefault(column, set()).add(
                    (
                        spaced(cell["column_name"]),
                        str(cell["value_year"] or ""),
                        cell["column_role"],
                    )
                )
            fields = (
                edition,
                str(row_index),
                *(spaced(field) for field in head),
                *(spaced(texts.get(column)) for column in COLUMNS[table]),
            )
            lines.setdefault(table, []).append("\t".join(fields))
        for index, column in named.items():
            (caption, value_year), roles = (
                unique_of({fact[:2] for fact in facts[column]}),
                sorted({fact[2] for fact in facts[column]}),
            )
            columns.append(
                "\t".join(
                    (table, edition, column, str(index), caption, value_year, "|".join(roles))
                )
            )
    return lines, columns


def unique_of[T](values: set[T]) -> T:
    (value,) = values
    return value


def resolved_paths(manifest: bytes) -> dict[str, str]:
    return unique(
        (path.split("/")[1], path)
        for artifact in loads(manifest)["artifacts"]
        for path in (artifact["path"],)
        if artifact["kind"] == "resolved"
        and any(path.split("/")[1].startswith(f"{family}_fy") for family in FAMILIES)
    )


def baseline_files(folder: Path) -> dict[str, bytes]:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    shas = unique(
        (artifact["path"], artifact["sha256"]) for artifact in loads(manifest)["artifacts"]
    )
    lines: dict[str, list[str]] = {
        table: ["\t".join((*IDENTITY, *COLUMNS[table]))] for table in TABLES
    }
    columns: list[str] = ["\t".join(COLUMNS_HEADER)]
    for document, path in sorted(resolved_paths(manifest).items()):
        content = (data / path).read_bytes()
        assert sha256(content).hexdigest() == shas[path], path
        family, edition = edition_of(document)
        cells = pq.read_table(BufferReader(content), columns=list(FIELDS)).to_pylist()
        assert {cell["document_id"] for cell in cells} == {document}, path
        tables, described = baseline_lines(family, edition, cells)
        for table, table_lines in tables.items():
            lines[table] += table_lines
        columns += described
    files = {f"{table}_{PINNED}.tsv": table_lines for table, table_lines in lines.items()}
    files[COLUMNS_FILE.name] = columns
    return {name: "".join(f"{line}\n" for line in body).encode() for name, body in files.items()}


@cache
def baseline(table: str) -> dict[tuple[str, int], OldLine]:
    header, *lines = (
        line.split("\t")
        for line in (BASELINE / f"{table}_{PINNED}.tsv").read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == (*IDENTITY, *COLUMNS[table])
    return unique(
        (
            (edition, int(row)),
            OldLine(
                table,
                edition,
                int(row),
                entity,
                qualifier,
                section,
                label,
                {column: text for column, text in zip(COLUMNS[table], texts, strict=True) if text},
            ),
        )
        for edition, row, entity, qualifier, section, label, *texts in lines
    )


@cache
def old_columns() -> dict[tuple[str, str, str], OldColumn]:
    header, *lines = (
        line.split("\t") for line in COLUMNS_FILE.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == COLUMNS_HEADER
    return unique(
        ((table, edition, column), OldColumn(int(index), caption, value_year, role))
        for table, edition, column, index, caption, value_year, role in lines
    )


def test_the_baseline_is_the_pinned_old_release() -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    built = baseline_files(Path(folder))
    assert sorted(built) == sorted(
        [f"{table}_{PINNED}.tsv" for table in TABLES] + [COLUMNS_FILE.name]
    )
    for name, content in built.items():
        assert content == (BASELINE / name).read_bytes(), name


@dataclass(frozen=True, slots=True)
class Unmapped:
    cause: str


def renamed(table: str, edition: str, old: str) -> str | None:
    end = edition.split(":")[1]
    (found,) = {
        key
        for named, first, last, before, key in RENAMED
        if (named, before) == (table, old) and first <= end <= last
    } or {None}
    return found


def metric_of(line: OldLine) -> str | None:
    if line.entity_qualifier in METRICS:
        return METRICS[line.entity_qualifier]
    return next((metric for label, metric in METRIC_LABELS if label in line.label), None)


def division_of(section: str) -> tuple[str, str] | None:
    name = section.removesuffix(" *")
    return next((place for printed, place in DIVISIONS.items() if name.endswith(printed)), None)


def blocks(lines: dict[tuple[str, int], OldLine]) -> dict[tuple[str, int], tuple[str, str]]:
    found: dict[tuple[str, int], tuple[str, str]] = {}
    above: dict[str, tuple[str, str]] = {}
    for place, line in sorted(lines.items()):
        block = (line.entity_id, BLOCKS.get(place, line.section))
        if not line.entity_id and PAGE_NUMBER.fullmatch(line.section) and line.edition in above:
            block = above[line.edition]
        found[place] = above[line.edition] = block
    return found


def moved(edition: str, entity: str) -> tuple[str, str]:
    end = edition.split(":")[1]
    places = {place for first, last, old, place in MOVED if old == entity and first <= end <= last}
    (place,) = places or {("", entity)}
    return place


def service_key(
    line: OldLine, block: tuple[str, str], metric: str, totals: set[tuple[str, int]]
) -> str | Unmapped:
    entity, section = block
    if (line.edition, line.row) in totals:
        return f"line=total_general_fund|metric={metric}"
    if entity == MANAGING_DIRECTOR and section.startswith("MDO-Base"):
        place = ("base", MANAGING_DIRECTOR)
    elif entity:
        place = moved(line.edition, entity)
    else:
        division = division_of(section)
        if division is None:
            return Unmapped("the old row names no department and its section names no division")
        place = division
    division_line, department = place
    return "|".join(
        part
        for part in (
            f"line={division_line}" if division_line else "",
            f"metric={metric}",
            f"section={department}",
        )
        if part
    )


def obligation_key(line: OldLine) -> str | Unmapped:
    if line.label in OBLIGATION_LABELS:
        return OBLIGATION_LABELS[line.label]
    moved = renamed(OBLIGATIONS, line.edition, line.entity_id)
    if moved:
        return moved
    if line.entity_id in OBLIGATION_LINES:
        return OBLIGATION_LINES[line.entity_id]
    if line.entity_id:
        return f"dept={line.entity_id}"
    return Unmapped("the old row has no entity id and its label names no row")


def old_keys(table: str) -> dict[tuple[str, int], str | Unmapped]:
    lines = baseline(table)
    if table.startswith("qcmr_cash"):
        return {
            place: renamed(table, line.edition, line.entity_id) or CASH_ROWS[line.entity_id]
            for place, line in lines.items()
        }
    if table == OBLIGATIONS:
        return {place: obligation_key(line) for place, line in lines.items()}
    metrics = {place: metric_of(line) for place, line in lines.items()}
    first: dict[str, int] = {}
    for (edition, row), metric in sorted(metrics.items()):
        if metric == "positions":
            first[edition] = row
    totals = {(edition, row) for edition, row in lines if row >= first[edition]}
    named = blocks(lines)
    return {
        place: service_key(line, named[place], metric, totals)
        if (metric := metrics[place])
        else Unmapped("the old row names no metric")
        for place, line in lines.items()
    }


def old_cells(table: str) -> dict[tuple[str, str, str], tuple[OldLine, str]]:
    keys = old_keys(table)
    return unique(
        ((line.edition, key, column), (line, text))
        for place, line in sorted(baseline(table).items())
        for key in (keys[place],)
        if isinstance(key, str)
        for column, text in line.texts.items()
    )


def unmapped(table: str) -> dict[tuple[str, int], Unmapped]:
    return {place: key for place, key in old_keys(table).items() if isinstance(key, Unmapped)}


def test_every_old_row_maps_to_one_key() -> None:
    for table in TABLES:
        assert unmapped(table) == {}, table
        keys = old_keys(table)
        assert len({(edition, key) for (edition, _), key in keys.items()}) == len(keys), table


# P1: every cell of the three tables, held to the old release (docs/plans/step-08.md, shape 18).
Key = tuple[str, str, str, str]
CASH = (REVENUE, EXPENSE, LIFECYCLE, BALANCES)
DATASET_OF = dict.fromkeys(CASH, "qcmr_cash") | {
    OBLIGATIONS: OBLIGATIONS,
    PERSONAL_SERVICES: PERSONAL_SERVICES,
}
OPENING = "grid=lifecycle|line=opening_balance"
CLOSING = "grid=lifecycle|line=closing_balance"
PRIOR_VOUCHERS = "grid=expense|line=prior_year_vouchers_payable"
SUBTOTAL = "grid=expense|memo=appropriation_and_prior_year_encumbrances"
SUBTOTAL_PARTS = (
    "grid=expense|line=current_year_appropriation",
    "grid=expense|line=prior_year_encumbrances",
)
YEARS_BACK = {"prior_actual": 1, "actual_fy1": 1, "actual_fy2": 2, "actual_fy3": 3}
FISCAL_WINDOWS = frozenset({Window.QUARTER, Window.FISCAL_YTD, Window.FISCAL_YEAR})
RESOLVED = REPO / "docs" / "evidence" / "resolved"
RULES_FILE = RESOLVED / "qcmr_rules.tsv"
LINE_HEADER = (
    "edition",
    "row",
    "column",
    "page",
    "old",
    "new",
    "value",
    "review_id",
    "prints",
    "kind",
    "note",
    "read_by",
)
RULE_HEADER = (
    "id",
    "rule",
    "table",
    "editions",
    "other",
    "rows",
    "columns",
    "edition",
    "page",
    "prints",
    "note",
    "read_by",
)
EVERY = "*"
TOLERANCE = Decimal("0.1")


class RuleKind(StrEnum):
    """What one line of the rules file says about every cell of its region."""

    OLD_LACKS = "old_lacks"
    OURS_LACKS = "ours_lacks"
    SAME_REPORT = "same_report"
    SUBTOTAL_FILED_BELOW = "subtotal_filed_below"
    OLD_MARK = "old_mark"
    OPENING_DATED_BEFORE = "opening_dated_before"
    PRIOR_YEAR_FILED_CURRENT = "prior_year_filed_current"
    CUTOFF_MOVED = "cutoff_moved"
    DECIMAL_MARK = "decimal_mark"
    ZERO_LETTER = "zero_letter"
    BACKTICK = "backtick"
    OLD_GLYPH = "old_glyph"
    OLD_NO_NUMBER = "old_no_number"


REMAP_RULES = frozenset({RuleKind.SAME_REPORT, RuleKind.SUBTOTAL_FILED_BELOW})
REGION_RULES = frozenset(
    {RuleKind.OLD_LACKS, RuleKind.OURS_LACKS, RuleKind.OLD_MARK, RuleKind.SAME_REPORT}
)
PERIOD_RULES = frozenset(
    {RuleKind.OPENING_DATED_BEFORE, RuleKind.PRIOR_YEAR_FILED_CURRENT, RuleKind.CUTOFF_MOVED}
)
VALUE_RULES = frozenset(set(RuleKind) - REMAP_RULES - REGION_RULES - PERIOD_RULES)


@dataclass(frozen=True, slots=True)
class Held:
    number: Decimal | None
    text: str
    period: str
    page: int
    review: str


Cells = dict[Key, Held]


@dataclass(frozen=True, slots=True)
class CellLine:
    key: Key
    page: int
    old: str
    new: str
    value: Decimal | None
    review: str
    prints: str
    kind: str
    note: str
    read_by: str


@dataclass(frozen=True, slots=True)
class RuleLine:
    id: str
    rule: RuleKind
    table: str
    editions: frozenset[str] | None
    other: str
    rows: tuple[str, ...]
    columns: tuple[str, ...]
    edition: str
    page: int
    prints: str
    note: str
    read_by: str

    def covers(self, key: Key) -> bool:
        table, edition, row, column = key
        return (
            table == self.table
            and (self.editions is None or edition in self.editions)
            and (not self.rows or any(fnmatchcase(row, pattern) for pattern in self.rows))
            and (not self.columns or column in self.columns)
        )


@dataclass(frozen=True, slots=True)
class Compared:
    problems: tuple[str, ...]
    claims: frozenset[tuple[str, Key]]
    moved: Mapping[Key, Key]


def fiscal_year(day: date) -> int:
    return day.year + 1 if day.month >= 7 else day.year


def month_end(fiscal: int, column: str) -> date:
    month = (int(column[1:]) + 5) % 12 + 1
    year = fiscal - 1 if month >= 7 else fiscal
    return date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)


def period_text(table: str, row: str, column: str, end: date, kind: str) -> str:
    if column in MONTHS:
        return f"{end.isoformat()} {kind}"
    if (table, row, column) == (LIFECYCLE, OPENING, "total"):
        return end.isoformat()
    return f"FY{fiscal_year(end)}"


def old_period(table: str, row: str, column: str, old: OldColumn) -> str:
    year = int(old.value_year)
    if column in MONTHS:
        kind = {"month_actual": "actual", "month_projected": "projection"}[old.role]
        return period_text(table, row, column, month_end(year, column), kind)
    if (table, row, column) == (LIFECYCLE, OPENING, "total"):
        return date(year - 1, 6, 30).isoformat()
    return f"FY{year}"


def scale_of(table: str) -> Decimal:
    return CASH_SCALE if table in CASH else Decimal(1)


@cache
def old_side() -> Cells:
    columns = old_columns()
    cells: Cells = {}
    for table in TABLES:
        family = "qcmr_cash" if table in CASH else table
        for (edition, row, column), (line, text) in old_cells(table).items():
            value = old_value((table, edition, line.row, column), family, text)
            period = old_period(table, row, column, columns[(table, edition, column)])
            number = None if value is None else value / scale_of(table)
            cells[(table, edition, row, column)] = Held(number, text, period, 0, "")
    return cells


def held_of(cell: Cell) -> tuple[Decimal | None, str, str]:
    match cell:
        case Amount(printed=printed, text=text, review_id=review):
            return printed, text, review or ""
        case Unreadable(text=text, accepted_by=accepted):
            return None, text, accepted or ""
        case Dash(text=text) | NotApplicable(text=text) | Text(text=text):
            return None, text, ""
        case Blank():
            return None, "", ""
        case _:
            assert_never(cell)


def stated_period(measures: MeasureSet, row: RowKey, column: str, scope: Scope) -> tuple[date, str]:
    match measure_for(measures, row, column).meaning:
        case Stated() as stated:
            return period_of(stated, scope).end, str(stated.kind)
        case Derived():
            return period_of(dated_as(measures, row, column), scope).end, DERIVED
        case NotPublished():
            return date.min, "not_published"
        case meaning:
            assert_never(meaning)


def parsed_side(documents: Iterable[ParsedDocument], notes: Sequence[EditionNote]) -> Cells:
    cells: Cells = {}
    for document in documents:
        match document.result:
            case Parsed(tables=tables):
                pass
            case Failed() | Waiting():
                continue
            case result:
                assert_never(result)
        for table in tables:
            printed = frozenset(column.name for column in table.columns if column.printed)
            scope, _ = scope_for(document.version, table.id, printed, notes)
            measures = measures_of(table, scope)
            edition = document.version.edition.id()
            for row in table.rows:
                if row.kind is RowKind.HEADING:
                    continue
                for column, cell in zip(table.columns, row.cells, strict=True):
                    number, text, review = held_of(cell)
                    end, kind = stated_period(measures, row.key, column.name, scope)
                    key = (table.id.name, edition, str(row.key), column.name)
                    period = period_text(*key[:1], *key[2:], end, kind)
                    assert key not in cells, key
                    cells[key] = Held(number, spaced(text), period, row.page, review)
    return cells


def released_period(row: ReleaseRow) -> str:
    period = period_text(row.table, row.row_key, row.column, row.period_end, row.kind)
    year = fiscal_year(row.period_end) if row.window in FISCAL_WINDOWS else row.period_end.year
    return period if row.value_year == year else f"{period} filed under {row.value_year}"


def released_side(rows: Iterable[ReleaseRow]) -> Cells:
    cells: Cells = {}
    for row in rows:
        key = (row.table, row.edition_id, row.row_key, row.column)
        number = None if row.value is None else row.value / scale_of(row.table)
        period = released_period(row)
        assert key not in cells, key
        cells[key] = Held(number, spaced(row.printed), period, row.page, row.review_id or "")
    return cells


def printed_cells(cells: Cells) -> Cells:
    return {key: cell for key, cell in cells.items() if cell.number is not None or cell.text}


def agrees(old: Held, ours: Held) -> bool:
    return (old.number, old.text, old.period) == (ours.number, ours.text, ours.period)


def split_list(text: str) -> tuple[str, ...]:
    return () if text == EVERY else tuple(text.split(","))


def cell_lines() -> dict[Key, CellLine]:
    lines: dict[Key, CellLine] = {}
    for table in TABLES:
        path = RESOLVED / f"{table}.tsv"
        header, *rows = (line.split("\t") for line in path.read_text(encoding="utf-8").splitlines())
        assert tuple(header) == LINE_HEADER, path
        for fields in rows:
            line = dict(zip(LINE_HEADER, fields, strict=True))
            key = (table, line["edition"], line["row"], line["column"])
            assert key not in lines, f"two lines of {path.name} name {key}"
            lines[key] = CellLine(
                key,
                int(line["page"]),
                line["old"],
                line["new"],
                Decimal(line["value"]) if line["value"] else None,
                line["review_id"],
                line["prints"],
                line["kind"],
                line["note"],
                line["read_by"],
            )
    return lines


def rule_lines() -> tuple[RuleLine, ...]:
    header, *rows = (
        line.split("\t") for line in RULES_FILE.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == RULE_HEADER
    rules = []
    for fields in rows:
        line = dict(zip(RULE_HEADER, fields, strict=True))
        editions = split_list(line["editions"])
        rules.append(
            RuleLine(
                line["id"],
                RuleKind(line["rule"]),
                line["table"],
                frozenset(editions) if editions else None,
                line["other"],
                split_list(line["rows"]),
                split_list(line["columns"]),
                line["edition"],
                int(line["page"]),
                line["prints"],
                line["note"],
                line["read_by"],
            )
        )
    assert len({rule.id for rule in rules}) == len(rules), "two rules share an id"
    return tuple(rules)


ZEROS = frozenset({"0", "o", "O"})
NO_NUMBER = frozenset({"o", "0,0"})
DECIMAL = re.compile(r"(?<=\d)(?:[.,:]| \.?)(?=\d\)?$)")
LINE = "line"
GATE = "gate"


def decimal_point(text: str) -> str:
    return DECIMAL.sub(".", text)


def read_as_digits(old: str, ours: str) -> bool:
    pairs = [(a, b) for a, b in zip(old, ours, strict=True) if a != b]
    return bool(pairs) and all(
        not a.isdigit() and a not in ".,()-" and (b.isdigit() or b == ")") for a, b in pairs
    )


def ended(period: str) -> tuple[date, str]:
    end, kind = period.split(" ")
    return date.fromisoformat(end), kind


def value_rule_holds(rule: RuleLine, old: Held, ours: Held) -> bool:
    same = old.number == ours.number and old.text != ours.text
    match rule.rule:
        case RuleKind.DECIMAL_MARK:
            return same and decimal_point(old.text) == decimal_point(ours.text)
        case RuleKind.ZERO_LETTER:
            return same and old.number == 0 and {old.text, ours.text} <= ZEROS
        case RuleKind.BACKTICK:
            return same and ours.text in {f"{old.text} `", f"{old.text}`"}
        case RuleKind.OLD_GLYPH:
            digits = any(char.isdigit() for char in old.text) and len(old.text) == len(ours.text)
            return same and digits and read_as_digits(old.text, ours.text)
        case RuleKind.OLD_NO_NUMBER:
            return old.number is None and old.text in NO_NUMBER and ours.number == 0
        case _:
            return False


def period_rule_holds(rule: RuleLine, key: Key, old: Held, ours: Held, side: Cells) -> bool:
    table, edition, _, column = key
    match rule.rule:
        case RuleKind.OPENING_DATED_BEFORE:
            (old_end, _), (end, kind) = ended(old.period), ended(ours.period)
            if end != old_end.replace(day=1) - timedelta(days=1):
                return False
            month = int(column[1:])
            if month == 1:
                return kind == "actual"
            before = side.get((table, edition, CLOSING, f"m{month - 1:02d}"))
            return before is not None and before.period == ours.period
        case RuleKind.PRIOR_YEAR_FILED_CURRENT:
            current = fiscal_year(date.fromisoformat(edition.split(":")[1]))
            back = YEARS_BACK.get(column)
            return back is not None and (old.period, ours.period) == (
                f"FY{current}",
                f"FY{current - back}",
            )
        case RuleKind.CUTOFF_MOVED:
            (old_end, old_kind), (end, kind) = ended(old.period), ended(ours.period)
            return old_end == end and (old_kind, kind) == ("projection", "actual")
        case _:
            return False


def region_claims(rule: RuleLine, old: Held | None, ours: Held | None) -> bool:
    match rule.rule:
        case RuleKind.OLD_LACKS | RuleKind.SAME_REPORT:
            return old is None and ours is not None
        case RuleKind.OURS_LACKS | RuleKind.OLD_MARK:
            return old is not None and ours is None
        case _:
            return False


def region_problem(rule: RuleLine, key: Key, old: Held | None) -> str | None:
    marked = old is not None and (old.number is not None or any(c.isdigit() for c in old.text))
    if rule.rule is RuleKind.OLD_MARK and marked:
        return f"{rule.id}: the old {key} holds a number, not a mark"
    return None


def line_problem(line: CellLine, old: Held | None, ours: Held | None) -> str | None:
    shown = (
        old.text if old else "",
        ours.text if ours else "",
        ours.number if ours else None,
        ours.review if ours else "",
    )
    expected = (line.old, line.new, line.value, line.review)
    if shown != expected:
        return f"{line.key}: the line holds {expected}, and the cells {shown}"
    if ours is not None and ours.page != line.page:
        return f"{line.key}: the line names page {line.page}, and the cell prints on {ours.page}"
    if ours is None and line.kind != "withheld":
        return f"{line.key}: only the old holds it, and the line is not withheld"
    return None


def target_of(rule: RuleLine, key: Key) -> Key:
    table, edition, row, column = key
    if rule.rule is RuleKind.SAME_REPORT:
        return (table, rule.other, row, column)
    return (table, edition, rule.other, column)


class Rules:
    def __init__(self, rules: Sequence[RuleLine]) -> None:
        self.by_place: dict[tuple[str, str], list[RuleLine]] = {}
        self.anywhere: dict[str, list[RuleLine]] = {}
        for rule in rules:
            if rule.editions is None:
                self.anywhere.setdefault(rule.table, []).append(rule)
            for edition in rule.editions or ():
                self.by_place.setdefault((rule.table, edition), []).append(rule)

    def covering(self, key: Key, kinds: frozenset[RuleKind]) -> list[RuleLine]:
        found = (*self.by_place.get(key[:2], ()), *self.anywhere.get(key[0], ()))
        return [rule for rule in found if rule.rule in kinds and rule.covers(key)]


def compare(
    old: Cells,
    ours: Cells,
    lines: Mapping[Key, CellLine],
    rules: Sequence[RuleLine],
    blocked: frozenset[tuple[str, str]] = frozenset(),
) -> Compared:
    problems: list[str] = []
    claims: set[tuple[str, Key]] = set()
    index = Rules(rules)
    moved: dict[Key, tuple[RuleLine, Key]] = {}
    for key in old:
        movers = index.covering(key, REMAP_RULES)
        if len(movers) > 1:
            problems.append(f"{key}: moved by {[rule.id for rule in movers]}")
        elif movers:
            moved[key] = (movers[0], target_of(movers[0], key))
    targets = {target for _, target in moved.values()}

    def claim(name: str, key: Key, problem: str | None) -> None:
        if problem is not None:
            problems.append(problem)
        claims.add((name, key))

    def resolve(at: Key, before: Held | None, after: Held | None, via: RuleLine | None) -> None:
        line = lines.get(at)
        if before is not None and after is not None and agrees(before, after):
            if line is not None:
                problems.append(f"{at}: a line names a cell that agrees")
            elif via is not None:
                claims.add((via.id, at))
            return
        if after is None and (DATASET_OF[at[0]], at[1]) in blocked:
            claims.add((GATE, at))
            return
        if before is None or after is None:
            claimers = [
                rule
                for rule in index.covering(at, REGION_RULES)
                if region_claims(rule, before, after)
            ]
            named = [rule.id for rule in claimers] + ([LINE] if line is not None else [])
            if not named or (line is not None and claimers) or (before and len(named) > 1):
                held = "ours" if before is None else "the old"
                problems.append(f"{at}: only {held} holds it, resolved by {named}")
            elif line is not None:
                claim(LINE, at, line_problem(line, before, after))
            for rule in claimers:
                claim(rule.id, at, region_problem(rule, at, before))
            return
        if via is not None:
            claims.add((via.id, at))
        value_differs = (before.number, before.text) != (after.number, after.text)
        if value_differs:
            found = [
                rule.id
                for rule in index.covering(at, VALUE_RULES)
                if value_rule_holds(rule, before, after)
            ] + ([LINE] if line is not None else [])
            if len(found) != 1:
                problems.append(f"{at}: the old {before} and ours {after} differ, by {found}")
            elif line is not None:
                claim(LINE, at, line_problem(line, before, after))
            else:
                claims.add((found[0], at))
        elif line is not None:
            problems.append(f"{at}: a line names a cell whose number and text agree")
        if before.period != after.period:
            numbers_meet = before.number == after.number or (line is not None and value_differs)
            dated = [
                rule.id
                for rule in index.covering(at, PERIOD_RULES)
                if period_rule_holds(rule, at, before, after, ours)
            ]
            if not numbers_meet or len(dated) != 1:
                problems.append(
                    f"{at}: the old dates it {before.period} and ours {after.period}, by {dated}"
                )
            else:
                claims.add((dated[0], at))

    for key in sorted(set(old) | set(ours)):
        if key in moved:
            rule, target = moved[key]
            resolve(target, old[key], ours.get(target), rule)
        before = None if key in moved else old.get(key)
        after = ours.get(key)
        if before is None and (after is None or (key in targets and key not in old)):
            continue
        resolve(key, before, after, None)
    return Compared(
        tuple(problems), frozenset(claims), {key: target for key, (_, target) in moved.items()}
    )


def in_region(rule: RuleLine, places: Mapping[tuple[str, str], list[Key]]) -> list[Key]:
    return [
        key
        for (table, edition), keys in places.items()
        if table == rule.table and (rule.editions is None or edition in rule.editions)
        for key in keys
        if rule.covers(key)
    ]


def places_of(cells: Iterable[Key]) -> dict[tuple[str, str], list[Key]]:
    found: dict[tuple[str, str], list[Key]] = {}
    for key in cells:
        found.setdefault(key[:2], []).append(key)
    return found


def stopped_of_fy2007(table: str) -> frozenset[str]:
    return frozenset(
        edition for dataset, edition in blocked_of(checked_fy2007()) if dataset == DATASET_OF[table]
    )


def region_problems(
    rules: Sequence[RuleLine], old: Cells, ours: Cells, covered: Mapping[str, frozenset[str]]
) -> list[str]:
    old_places, our_places = places_of(old), places_of(ours)
    indexed = {version.edition.id() for version in versions().values()}
    problems: list[str] = []
    for rule in rules:
        olds, theirs = in_region(rule, old_places), in_region(rule, our_places)
        held, had = {key[1] for key in theirs}, {key[1] for key in olds}
        listed = covered[rule.table] if rule.editions is None else rule.editions
        wanted = listed & covered[rule.table]
        match rule.rule:
            case RuleKind.OLD_LACKS:
                if olds:
                    problems.append(f"{rule.id}: the old holds {len(olds)} cells, {olds[0]}")
                if not held or (rule.editions is not None and held != wanted):
                    problems.append(f"{rule.id}: ours holds the region in {sorted(held)}")
            case RuleKind.OURS_LACKS:
                if theirs or rule.editions is None or had != set(rule.editions):
                    problems.append(f"{rule.id}: ours holds {len(theirs)} cells there")
                held_back = stopped_of_fy2007(rule.table)
                if rule.editions is None or rule.editions & (indexed - held_back):
                    problems.append(f"{rule.id}: the index holds the edition, and no gate stops it")
            case RuleKind.SAME_REPORT:
                others = (rule.table, rule.other) in our_places
                if had != wanted or rule.other == rule.edition or not others:
                    problems.append(f"{rule.id}: no report of {rule.other} to hold the old to")
            case RuleKind.SUBTOTAL_FILED_BELOW:
                problems += subtotal_problems(rule, old, ours, wanted)
            case _:
                if not olds and not theirs:
                    problems.append(f"{rule.id}: neither side holds a cell of its region")
    return problems


def subtotal_problems(
    rule: RuleLine, old: Cells, ours: Cells, editions: frozenset[str]
) -> list[str]:
    problems = []
    for edition in sorted(editions):
        for column in rule.columns:
            below, subtotal = (
                (rule.table, edition, row, column) for row in (PRIOR_VOUCHERS, rule.other)
            )
            if below in ours or subtotal in old or below not in old or subtotal not in ours:
                problems.append(f"{rule.id}: {edition} {column} holds no subtotal filed below")
                continue
            parts = [
                ours[(rule.table, edition, row, column)]
                for row in SUBTOTAL_PARTS
                if (rule.table, edition, row, column) in ours
            ]
            numbers = [part.number for part in parts if part.number is not None]
            total = ours[subtotal].number
            if not parts:
                problems.append(f"{rule.id}: {edition} {column} prints no part of its subtotal")
            elif (
                total is not None
                and len(numbers) == len(parts)
                and abs(sum(numbers, Decimal(0)) - total) > TOLERANCE
            ):
                problems.append(f"{rule.id}: {edition} {column} is not the sum of {numbers}")
    return problems


O3_FIXTURES = frozenset(run.edition for run in (*O3_RUNS, *O3_SCAN_RUNS, O3_HELD_SCAN_RUN))
O3_COMPARED = (O3_FIXTURES | PAGES.keys()) & set(EDITIONS_TO_FY2026)
DATASETS = frozenset(DATASET_OF.values())
FY2007_Q3 = "qcmr:2007-03-31:none"
FY2008_Q1, FY2008_Q2 = "qcmr:2007-09-30:none", "qcmr:2007-12-31:none"
BLOCKED = frozenset({(OBLIGATIONS, FY2008_Q1)})


def in_fixtures(key: Key) -> bool:
    return key[0] != PERSONAL_SERVICES or key[1] in O3_COMPARED


def touches_fixtures(rule: RuleLine) -> bool:
    return (
        rule.table != PERSONAL_SERVICES
        or rule.editions is None
        or bool(rule.editions & O3_COMPARED)
    )


@cache
def notes() -> tuple[EditionNote, ...]:
    return tuple(note for file in repo().records.files for note in file.notes)


@cache
def panel() -> PanelNotes | None:
    return panel_notes(REPO / PANEL_PATH, repo().records)


@cache
def cash_scan(edition: str, table: str) -> ParsedDocument:
    doc = cash_scan_document(SCAN_BY_EDITION[edition])
    return run_parse_job(job(edition, table), doc, context(edition, table))


SCAN_EDITIONS = frozenset(run.edition for run in SCANS)


def document_of(table: str, edition: str) -> ParsedDocument:
    if edition in PAGES:
        return read_as_the_run_does(edition, table)
    if table in CASH:
        scan = edition in SCAN_EDITIONS
        return cash_scan(edition, table) if scan else cash_document(edition, table)
    if table == OBLIGATIONS:
        return o2_scan_document(edition) if edition in SCAN_EDITIONS else o2_document(edition)
    return o3_document(edition)


@cache
def fixture_documents() -> tuple[ParsedDocument, ...]:
    return tuple(
        document_of(table, edition)
        for table, editions in (
            *((table, [run.edition for run in (*CASH_RUNS, *SCANS)]) for table in CASH),
            (OBLIGATIONS, [run.edition for run in (*O2_RUNS, *SCANS)]),
            (PERSONAL_SERVICES, sorted(O3_FIXTURES)),
        )
        for edition in editions
    )


def gated(documents: Sequence[ParsedDocument]) -> tuple[CheckedEdition, ...]:
    return tuple(
        each
        for each in check_all(list(documents), repo())
        if each.dataset in DATASETS and each.parsed
    )


@cache
def fixture_checked() -> tuple[CheckedEdition, ...]:
    return gated(fixture_documents())


def to_fy2026(checked: Iterable[CheckedEdition]) -> tuple[CheckedEdition, ...]:
    return tuple(
        each
        for each in checked
        if each.version.edition.series != "qcmr" or each.version.edition.id() in EDITIONS_TO_FY2026
    )


def checked_of_2006(dataset: str) -> tuple[CheckedEdition, ...]:
    return tuple(
        each
        for each in checked_fy2007()
        if each.dataset == dataset and each.version.edition.id() in PAGES
    )


def documents_of(checked: Iterable[CheckedEdition]) -> tuple[ParsedDocument, ...]:
    return tuple(document for each in checked for document in each.parsed)


def edition_rows(
    edition: CheckedEdition, repeats: dict[tuple[str, str, str], str]
) -> tuple[ReleaseRow, ...]:
    tables = tuple(table for document in edition.parsed for table in document.tables)
    proof = proof_of(edition.report, edition.gate, tables)
    withheld = repo().catalog.dataset(edition.dataset).withheld_in(edition.version.edition)
    rows = []
    for document in edition.parsed:
        assert isinstance(document.result, Parsed), document.result
        for table, cut in zip(document.result.tables, document.result.cuts, strict=True):
            printed = frozenset(column.name for column in table.columns if column.printed)
            scope, _ = scope_for(edition.version, table.id, printed, notes())
            measures = measures_of(table, scope)
            specs = (*measures.columns, *(each.spec for each in measures.rows))
            for column in {spec.column for spec in specs if spec.repeats is not None}:
                for row in table.rows:
                    repeated = measure_for(measures, row.key, column).repeats
                    if repeated is not None:
                        repeats[(table.id.name, str(row.key), column)] = repeated
            rows += to_release_rows(
                edition.dataset, scope, table, cut, document.doc, measures, proof, withheld
            )
    return tuple(rows)


def blocked_of(checked: Iterable[CheckedEdition]) -> frozenset[tuple[str, str]]:
    return frozenset(
        (each.dataset, each.version.edition.id()) for each in checked if not each.gate.passed
    )


def released_rows(checked: Iterable[CheckedEdition]) -> tuple[ReleaseRow, ...]:
    repeats: dict[tuple[str, str, str], str] = {}
    rows = {dataset: [] for dataset in sorted(DATASETS)}
    for each in checked:
        if each.gate.passed:
            rows[each.dataset] += edition_rows(each, repeats)
    return tuple(
        row
        for dataset, found in rows.items()
        for row in select_canonical(repo().catalog.dataset(dataset).vintage, found, repeats)
    )


def grid_of(row: RowKey) -> str:
    (grid,) = [value for part, value in row.parts if part == "grid"]
    return f"qcmr_cash_{grid}"


def withheld_reasons() -> dict[Key, str]:
    return unique(
        ((grid_of(row), edition, str(row), column), record.reason)
        for record in repo().catalog.dataset("qcmr_cash").withheld
        for edition in record.editions
        for row in record.rows
        for column in record.columns
    )


def blocked_at(key: Key, blocked: frozenset[tuple[str, str]]) -> bool:
    return (DATASET_OF[key[0]], key[1]) in blocked


def released_problems(
    parsed: Cells, released: Cells, blocked: frozenset[tuple[str, str]], withheld: Iterable[Key]
) -> list[str]:
    kept = set(withheld)
    wanted = {
        key: cell
        for key, cell in parsed.items()
        if not blocked_at(key, blocked) and key not in kept
    }
    problems = [
        f"{key}: ours holds {cell}, and the release {released.get(key)}"
        for key, cell in sorted(wanted.items())
        if released.get(key) != cell
    ]
    return problems + [
        f"{key}: the release holds {cell}, and ours publishes none"
        for key, cell in sorted(released.items())
        if key not in wanted
    ]


def held_to_the_old_release(
    old: Cells,
    parsed: Cells,
    released: Cells,
    blocked: frozenset[tuple[str, str]],
    lines: Mapping[Key, CellLine],
    rules: Sequence[RuleLine],
    covered: Mapping[str, frozenset[str]],
) -> None:
    assert released_problems(parsed, released, blocked, withheld_reasons()) == []
    parsed, released = printed_cells(parsed), printed_cells(released)
    assert region_problems(rules, old, parsed, covered) == []
    read = {key: line for key, line in lines.items() if line.kind != "withheld"}
    compared = compare(old, parsed, read, rules)
    assert compared.problems == ()
    assert {key for name, key in compared.claims if name == LINE} == set(read)
    used = {name for name, _ in compared.claims} - {LINE}
    inside = {rule.id for rule in rules if within(rule, covered)}
    assert inside <= used <= {rule.id for rule in rules}
    assert unclaimed_prior_years(old, parsed, compared, rules, covered) == set()
    shown = compare(old, released, lines, rules, blocked)
    assert shown.problems == ()
    withheld = {key for key, line in lines.items() if line.kind == "withheld"}
    kept = {(name, key) for name, key in compared.claims if not blocked_at(key, blocked)}
    stopped = {compared.moved.get(key, key) for key in old}
    gate = {(GATE, key) for key in stopped if blocked_at(key, blocked)}
    assert shown.claims == kept | {(LINE, key) for key in withheld} | gate
    reasons = withheld_reasons()
    assert {key: (lines[key].note, lines[key].page) for key in withheld} == {
        key: (reasons[key], parsed[key].page) for key in withheld
    }


def within(rule: RuleLine, covered: Mapping[str, frozenset[str]]) -> bool:
    return rule.editions is None or rule.editions <= covered[rule.table]


def unclaimed_prior_years(
    old: Cells,
    parsed: Cells,
    compared: Compared,
    rules: Sequence[RuleLine],
    covered: Mapping[str, frozenset[str]],
) -> set[Key]:
    return {
        key
        for rule in rules
        if rule.rule is RuleKind.PRIOR_YEAR_FILED_CURRENT and within(rule, covered)
        for key in old.keys() & parsed.keys()
        if rule.covers(key) and (rule.id, key) not in compared.claims
    }


def coverage(o3: frozenset[str]) -> dict[str, frozenset[str]]:
    every = frozenset(EDITIONS_TO_FY2026)
    return {table: o3 if table == PERSONAL_SERVICES else every for table in TABLES}


@dataclass(frozen=True, slots=True)
class Sides:
    old: Cells
    every_parsed: Cells
    every_released: Cells
    parsed: Cells
    released: Cells
    blocked: frozenset[tuple[str, str]]


@cache
def fixture_sides() -> Sides:
    of_2006 = [each for dataset in sorted(DATASETS) for each in checked_of_2006(dataset)]
    checked = (*to_fy2026(fixture_checked()), *of_2006)
    parsed = parsed_side(documents_of(checked), notes())
    released = released_side(released_rows(checked))
    return Sides(
        {key: cell for key, cell in old_side().items() if in_fixtures(key)},
        parsed,
        released,
        printed_cells(parsed),
        printed_cells(released),
        blocked_of(checked),
    )


def fixture_lines() -> dict[Key, CellLine]:
    return {key: line for key, line in cell_lines().items() if in_fixtures(key)}


def fixture_rules() -> list[RuleLine]:
    return [rule for rule in rule_lines() if touches_fixtures(rule)]


def test_every_cell_of_the_three_tables_matches_the_old_release() -> None:
    sides = fixture_sides()
    held_to_the_old_release(
        sides.old,
        sides.every_parsed,
        sides.every_released,
        sides.blocked,
        fixture_lines(),
        fixture_rules(),
        coverage(O3_COMPARED),
    )
    assert sides.blocked == BLOCKED


TEXT_EDITION = "qcmr:2016-09-30:none"
SALES_TAX = "grid=revenue|line=sales_tax"


def problems_of(parsed: Cells, rules: Sequence[RuleLine] | None = None) -> tuple[str, ...]:
    read = {key: line for key, line in fixture_lines().items() if line.kind != "withheld"}
    found = fixture_rules() if rules is None else rules
    return compare(fixture_sides().old, parsed, read, found).problems


def region_of(rules: Sequence[RuleLine]) -> list[str]:
    sides = fixture_sides()
    return region_problems(rules, sides.old, sides.parsed, coverage(O3_COMPARED))


def changed(rule_id: str, **fields: Any) -> list[RuleLine]:
    rules = fixture_rules()
    (rule,) = [rule for rule in rules if rule.id == rule_id]
    return [replace(each, **fields) if each is rule else each for each in rules]


def test_p1_fails_on_a_dropped_cell() -> None:
    key = (REVENUE, TEXT_EDITION, SALES_TAX, "m01")
    parsed = dict(fixture_sides().parsed)
    del parsed[key]
    assert problems_of(parsed) == (f"{key}: only the old holds it, resolved by []",)


def test_p1_fails_on_a_cell_the_old_release_lacks() -> None:
    sides = fixture_sides()
    key = (REVENUE, TEXT_EDITION, SALES_TAX, "not_accrued")
    assert key not in sides.old and key not in sides.parsed
    cell = Held(Decimal("1.2"), "1.2", "FY2017", 68, "")
    assert problems_of(sides.parsed | {key: cell}) == (
        f"{key}: only ours holds it, resolved by []",
    )


def test_p1_fails_on_a_right_number_under_a_wrong_period() -> None:
    sides = fixture_sides()
    month = (REVENUE, TEXT_EDITION, SALES_TAX, "m03")
    year = (OBLIGATIONS, TEXT_EDITION, "dept=phl_dept_police", "adopted")
    assert (sides.old[month].period, sides.old[year].period) == ("2016-09-30 actual", "FY2017")
    parsed = sides.parsed | {
        month: replace(sides.parsed[month], period="2016-09-30 projection"),
        year: replace(sides.parsed[year], period="FY2016"),
    }
    assert set(problems_of(parsed)) == {
        f"{month}: the old dates it 2016-09-30 actual and ours 2016-09-30 projection, by []",
        f"{year}: the old dates it FY2017 and ours FY2016, by []",
    }


def test_p1_fails_on_two_departments_swapped_in_one_edition() -> None:
    sides = fixture_sides()
    first, second = "dept=phl_dept_police", "dept=phl_dept_prisons"
    parsed = dict(sides.parsed)
    expected = set()
    for column in NINE:
        one, two = ((OBLIGATIONS, TEXT_EDITION, row, column) for row in (first, second))
        parsed[one], parsed[two] = sides.parsed[two], sides.parsed[one]
        for key in (one, two):
            if sides.old[key].number != parsed[key].number:
                expected.add(
                    f"{key}: the old {sides.old[key]} and ours {parsed[key]} differ, by []"
                )
    assert len(expected) > 2
    assert set(problems_of(parsed)) == expected


def test_p1_fails_on_a_same_report_rule_at_the_wrong_edition() -> None:
    sides = fixture_sides()
    wrong = "qcmr:2014-06-30:none"
    rules = changed("qcmr_cash_revenue-fy2014q2-report", other=wrong)
    assert region_of(rules) == []
    moved = {
        (REVENUE, wrong, row, column): cell
        for (table, edition, row, column), cell in sides.old.items()
        if (table, edition) == (REVENUE, "qcmr:2013-12-31:none")
    }
    differ = {
        key
        for key, cell in moved.items()
        if key not in sides.parsed or not agrees(cell, sides.parsed[key])
    }
    assert differ
    keys = {problem[: problem.index(")") + 1] for problem in problems_of(sides.parsed, rules)}
    assert keys == {str(key) for key in differ}


def test_p1_fails_on_an_absent_table_rule_where_the_old_release_holds_the_table() -> None:
    rule = replace(fixture_rules()[0], id="o2-absent", rule=RuleKind.OLD_LACKS)
    rule = replace(rule, table=OBLIGATIONS, editions=frozenset({TEXT_EDITION}), rows=(), columns=())
    (problem,) = region_of([*fixture_rules(), rule])
    assert problem.startswith("o2-absent: the old holds ")


def test_p1_fails_on_a_column_rule_naming_a_column_the_old_release_holds() -> None:
    rules = changed("qcmr_cash_expense-2019-09-30-columns", columns=("estimate", "total"))
    (problem,) = region_of(rules)
    assert problem.startswith("qcmr_cash_expense-2019-09-30-columns: the old holds ")


def test_p1_fails_on_a_dating_rule_whose_numbers_differ() -> None:
    sides = fixture_sides()
    key = (LIFECYCLE, TEXT_EDITION, OPENING, "m02")
    old, ours = sides.old[key], sides.parsed[key]
    assert (old.number, old.period, ours.period) == (
        Decimal("342.1"),
        "2016-08-31 actual",
        "2016-07-31 actual",
    )
    moved = replace(ours, number=Decimal("342.2"), text="342.2")
    assert set(problems_of(sides.parsed | {key: moved})) == {
        f"{key}: the old {old} and ours {moved} differ, by []",
        f"{key}: the old dates it 2016-08-31 actual and ours 2016-07-31 actual, "
        "by ['qcmr_cash_lifecycle-opening-dated-before']",
    }


def test_p1_fails_on_a_text_rule_whose_numbers_differ() -> None:
    sides = fixture_sides()
    (rule,) = [rule for rule in fixture_rules() if rule.id == "qcmr_cash_balances-decimal-mark"]
    key = next(
        key
        for key in sorted(sides.parsed)
        if key[:2] == (BALANCES, rule.edition)
        and key in sides.old
        and sides.old[key].text != sides.parsed[key].text
        and sides.old[key].number == sides.parsed[key].number is not None
    )
    number = sides.parsed[key].number
    assert number is not None
    moved = replace(sides.parsed[key], number=number + Decimal("0.1"))
    assert problems_of(sides.parsed | {key: moved}) == (
        f"{key}: the old {sides.old[key]} and ours {moved} differ, by []",
    )


def test_p1_fails_on_a_legacy_subtotal_that_is_not_its_sum() -> None:
    sides = fixture_sides()
    edition = "qcmr:2008-03-31:none"
    key = (EXPENSE, edition, SUBTOTAL, "vouchers_payable")
    below = (EXPENSE, edition, PRIOR_VOUCHERS, "vouchers_payable")
    moved = replace(sides.parsed[key], number=Decimal("51.5"), text="51.5")
    parsed = sides.parsed | {key: moved}
    rules = fixture_rules()
    assert region_problems(rules, sides.old, parsed, coverage(O3_COMPARED)) == [
        "qcmr_cash_expense-subtotal-filed-below: qcmr:2008-03-31:none vouchers_payable is not "
        "the sum of [Decimal('51.6'), Decimal('0.3')]"
    ]
    assert problems_of(parsed) == (
        f"{key}: the old {sides.old[below]} and ours {moved} differ, by []",
    )


def test_p1_fails_on_an_ours_lacks_rule_naming_an_indexed_edition() -> None:
    rule = next(rule for rule in fixture_rules() if rule.id == "qcmr_cash_revenue-fy2007")
    assert rule.editions is not None
    rules = changed(rule.id, editions=rule.editions | {FY2008_Q1})
    held, indexed = region_of(rules)
    assert held.startswith(f"{rule.id}: ours holds ")
    assert indexed == f"{rule.id}: the index holds the edition, and no gate stops it"


def test_p1_fails_on_an_ours_lacks_rule_once_a_gate_of_fy2007_passes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert region_of(fixture_rules()) == []
    passing = [
        replace(each, gate=Gate((), (), (), (), (), (), ()))
        if (each.dataset, each.version.edition.id()) == ("qcmr_cash", FY2007_Q3)
        else each
        for each in checked_fy2007()
    ]
    monkeypatch.setattr("tests.test_qcmr_names.checked_fy2007", lambda: tuple(passing))
    assert region_of(fixture_rules()) == [
        f"{table}-fy2007: the index holds the edition, and no gate stops it" for table in CASH
    ]


FY2016_Q4, FY2017_Q4 = "qcmr:2016-06-30:none", "qcmr:2017-06-30:none"


def test_p1_fails_on_an_old_year_tag_that_no_rule_resolves() -> None:
    sides = fixture_sides()
    filed = {
        key: cell
        for key, cell in sides.old.items()
        if key[:2] == (OBLIGATIONS, FY2016_Q4) and key[3] == "prior_actual"
    }
    assert {cell.period for cell in filed.values()} == {"FY2016"}
    assert {sides.parsed[key].period for key in filed} == {"FY2015"}
    rules = [rule for rule in fixture_rules() if rule.id != f"{OBLIGATIONS}-2016-06-30-prior-year"]
    assert set(problems_of(sides.parsed, rules)) == {
        f"{key}: the old dates it FY2016 and ours FY2015, by []" for key in filed
    }


def test_p1_fails_on_a_released_cell_that_is_not_ours() -> None:
    sides = fixture_sides()
    payroll = (EXPENSE, "qcmr:2019-09-30:none", "grid=expense|line=payroll", "estimate")
    blank = next(
        key
        for key, cell in sorted(sides.every_released.items())
        if key[0] in CASH and (cell.number, cell.text) == (None, "")
    )
    cell = sides.every_released[payroll]
    assert cell.number is not None
    moved = replace(cell, number=cell.number + 1)
    released = {**sides.every_released, payroll: moved}
    del released[blank]
    withheld = withheld_reasons()
    ours = sides.every_parsed
    assert released_problems(ours, sides.every_released, sides.blocked, withheld) == []
    assert set(released_problems(ours, released, sides.blocked, withheld)) == {
        f"{payroll}: ours holds {cell}, and the release {moved}",
        f"{blank}: ours holds {sides.every_parsed[blank]}, and the release None",
    }


def test_p1_fails_on_a_prior_year_actual_dated_as_the_old_release_dates_it() -> None:
    sides = fixture_sides()
    read = {key: line for key, line in fixture_lines().items() if line.kind != "withheld"}
    police = (OBLIGATIONS, FY2017_Q4, "dept=phl_dept_police", "prior_actual")
    assert (sides.old[police].period, sides.parsed[police].period) == ("FY2017", "FY2016")
    filed = {**sides.parsed, police: replace(sides.parsed[police], period="FY2017")}
    compared = compare(sides.old, filed, read, fixture_rules())
    assert compared.problems == ()
    covered = coverage(O3_COMPARED)
    assert unclaimed_prior_years(sides.old, filed, compared, fixture_rules(), covered) == {police}


def test_p1_fails_on_a_published_value_out_of_scale_or_a_year_that_is_not_its_period() -> None:
    documents = [
        *(document_of(table, TEXT_EDITION) for table in CASH),
        document_of(OBLIGATIONS, FY2016_Q4),
    ]
    rows = released_rows(gated(documents))
    parsed = parsed_side(documents, notes())
    assert released_problems(parsed, released_side(rows), frozenset(), ()) == []
    (payroll,) = [
        row
        for row in rows
        if (row.table, row.row_key, row.column) == (EXPENSE, "grid=expense|line=payroll", "total")
    ]
    (police,) = [
        row
        for row in rows
        if (row.table, row.row_key, row.column)
        == (OBLIGATIONS, "dept=phl_dept_police", "prior_actual")
    ]
    assert payroll.value is not None and police.value_year == 2015
    unscaled = replace(payroll, value=payroll.value / CASH_SCALE, scale=Decimal(1))
    filed = replace(police, value_year=2016)
    changed = [{payroll: unscaled, police: filed}.get(row, row) for row in rows]
    keys = [(row.table, row.edition_id, row.row_key, row.column) for row in (payroll, police)]
    assert {
        problem[: problem.index(")") + 1]
        for problem in released_problems(parsed, released_side(changed), frozenset(), ())
    } == {str(key) for key in keys}


# The labeled files: one page of each layout of the three tables, read blind (S8-I).
LABELED = REPO / "docs" / "evidence" / "labeled"
LABELED_HEADER = (
    "edition",
    "sha256",
    "page",
    "under",
    "row_label",
    "group_caption",
    "caption",
    "value",
    "read_by",
)
LABELED_FILES = {
    "qcmr_cash": CASH,
    OBLIGATIONS: (OBLIGATIONS,),
    PERSONAL_SERVICES: (PERSONAL_SERVICES,),
}
LABELED_READER = "agent sonnet 2026-12-20"
GLYPH = re.compile(r"\[([^\[\]]+)\]|(.)")
BAND = re.compile(
    r"(?:\(Amounts in \$millions\)|Amounts in Millions)(?: (?P<kind>Actual|Estimate))?"
    r"|(?:(?:FISCAL YEAR|FY) (?P<year>\d{4}) )?(?P<span>FULL YEAR|YEAR TO DATE)"
)
BAND_KINDS = {"Actual": "actual", "Estimate": "projection"}
NAMED_YEAR = re.compile(r"\bFY ?(\d{2}|\d{4})\b|FISCAL YEAR (\d{4})")
MONTH_CAPTION = re.compile(r"(?P<month>Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d\d")
MONTH_NUMBERS = {
    name: number
    for number, name in enumerate(
        ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1
    )
}
LABELED_NUMBER = re.compile(r"(?P<sign>\(|-)?(?P<digits>\d[\d,]*(?:\.\d+)?)\)?")
WRAPPED = re.compile(r"(?<=\w-) (?=\w)")
TEXTRACT_LABELS = {
    ("qcmr:2012-03-31:none", "Finance - Employee Benefits"): "Finance Employee Benefits"
}
TEXTRACT_CAPTIONS = {("qcmr:2008-12-31:none", "V. P."): "V.P."}
TAX_ROWS = ("Real Estate Tax", "Total Wage, Earnings, Net Profits", "Realty Transfer Tax")
UNROWED_UNDERS = {
    ("qcmr:2008-12-31:none", 61, "REVENUES"): (
        "Property Taxes",
        "Wage, Earnings, NP Tax",
        "Realty Transfer Tax",
    ),
    ("qcmr:2012-03-31:none", 72, "REVENUES"): TAX_ROWS,
    ("qcmr:2015-03-31:none", 85, "REVENUES"): TAX_ROWS,
    ("qcmr:2021-09-30:none", 72, "REVENUES"): TAX_ROWS,
    **{
        (edition, page, "EXPENSES AND OBLIGATIONS"): ("Payroll", "Employee Benefits", "Pension")
        for edition, page in (
            ("qcmr:2008-12-31:none", 61),
            ("qcmr:2012-03-31:none", 72),
            ("qcmr:2015-03-31:none", 85),
            ("qcmr:2021-09-30:none", 72),
        )
    },
    ("qcmr:2008-12-31:none", 61, "Non-budget Items"): ("TOTAL CASH RECEIPTS",),
    ("qcmr:2008-12-31:none", 61, "Opening Balance"): ("TRANS",),
    ("qcmr:2012-03-31:none", 72, "Other fund balance adjustments"): ("TOTAL CASH RECEIPTS",),
    ("qcmr:2015-03-31:none", 85, "Other fund balance adjustments"): ("TOTAL CASH RECEIPTS",),
    ("qcmr:2021-09-30:none", 23, "Finance"): ("Finance-Disability-Reg #32 Payroll",),
    ("qcmr:2021-06-30:none", 23, "Finance"): ("Finance-Disability-Reg #32 Payroll",),
}
LABELED_PAGES = {
    ("qcmr:2008-12-31:none", 61): (14, 217, 16),
    ("qcmr:2008-12-31:none", 62): (5, 60, 0),
    ("qcmr:2012-03-31:none", 72): (14, 203, 16),
    ("qcmr:2012-03-31:none", 73): (5, 60, 0),
    ("qcmr:2015-03-31:none", 85): (14, 203, 16),
    ("qcmr:2015-03-31:none", 86): (5, 60, 0),
    ("qcmr:2021-09-30:none", 72): (14, 208, 16),
    ("qcmr:2021-09-30:none", 73): (5, 60, 0),
    ("qcmr:2021-09-30:none", 23): (6, 54, 0),
    ("qcmr:2021-06-30:none", 23): (6, 36, 0),
    ("qcmr:2012-03-31:none", 21): (5, 45, 0),
    ("qcmr:2012-06-30:none", 18): (5, 29, 0),
    ("qcmr:2016-09-30:none", 26): (5, 55, 0),
    ("qcmr:2014-06-30:none", 28): (5, 40, 0),
    ("qcmr:2007-09-30:none", 25): (5, 53, 0),
    ("qcmr:2012-06-30:none", 20): (5, 40, 0),
    ("qcmr:2011-03-31:none", 20): (5, 55, 0),
}


@dataclass(frozen=True, slots=True)
class Labeled:
    record: dict[str, str]
    row: ReleaseRow | None


def glyph_texts(prints: str) -> set[str]:
    glyphs = (digits or char for digits, char in GLYPH.findall(prints))
    return {"".join(text) for text in product(*glyphs)}


def labeled_records(name: str) -> list[dict[str, str]]:
    header, *lines = (
        line.split("\t")
        for line in (LABELED / f"{name}.tsv").read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == LABELED_HEADER
    return [dict(zip(LABELED_HEADER, line, strict=True)) for line in lines]


def labeled_editions() -> dict[str, frozenset[str]]:
    return {
        name: frozenset(record["edition"] for record in labeled_records(name))
        for name in LABELED_FILES
    }


@cache
def labeled_documents() -> tuple[ParsedDocument, ...]:
    return tuple(
        document_of(table, edition)
        for name, tables in LABELED_FILES.items()
        for edition in sorted(labeled_editions()[name])
        for table in tables
    )


@cache
def labeled_release() -> tuple[ReleaseRow, ...]:
    checked = gated(labeled_documents())
    assert [each.version.edition.id() for each in checked if not each.gate.passed] == []
    return released_rows(checked)


def unders_of(documents: Iterable[ParsedDocument]) -> dict[tuple[str, str, str], str]:
    found: dict[tuple[str, str, str], str] = {}
    for document in documents:
        assert isinstance(document.result, Parsed), document.result
        edition = document.version.edition.id()
        for table in document.result.tables:
            labels = {row.key: spaced(label_printed(row.label)) for row in table.rows}
            heading = ""
            for row in table.rows:
                key = (table.id.name, edition, str(row.key))
                if row.kind is RowKind.HEADING:
                    heading = labels[row.key]
                elif row.kind is RowKind.BREAKDOWN and table.id.name == OBLIGATIONS:
                    assert row.parent is not None, row
                    found[key] = labels[row.parent]
                else:
                    found[key] = heading
    return found


def unbroken(text: str) -> str:
    return WRAPPED.sub("", spaced(text))


def labeled_number(text: str) -> Decimal | None:
    found = LABELED_NUMBER.fullmatch(text)
    if found is None:
        return None
    number = Decimal(found["digits"].replace(",", ""))
    return -number if found["sign"] else number


def period_problems(full: str, band: re.Match[str] | None, row: ReleaseRow) -> list[str]:
    problems = []
    if band is not None:
        if band["year"] and int(band["year"]) != row.value_year:
            problems.append(f"the band names {band['year']}")
        if band["span"] == "FULL YEAR" and row.period_end != date(row.value_year, 6, 30):
            problems.append("a full year that ends before June 30")
        ended = date.fromisoformat(row.edition_id.split(":")[1])
        if band["span"] == "YEAR TO DATE" and row.period_end != ended:
            problems.append("a year to date that ends before the edition")
        if band["kind"] and BAND_KINDS[band["kind"]] != str(row.kind):
            problems.append(f"the band names {band['kind']}")
    for named in NAMED_YEAR.finditer(full):
        year = int(named[1] or named[2])
        if year not in {row.value_year, row.value_year % 100}:
            problems.append(f"the caption names FY {year}")
    month = MONTH_CAPTION.search(full)
    if month is not None and month.end() == len(full):
        number = MONTH_NUMBERS[month["month"]]
        after = row.period_end + timedelta(days=1)
        opening = row.row_key == OPENING
        if (after.month, after.day) != (number, 1) if opening else row.period_end.month != number:
            problems.append(f"{month[0]} over a cell of {row.period_end}")
    return problems


def tie(
    record: dict[str, str],
    page: Sequence[ReleaseRow],
    unders: Mapping[tuple[str, str, str], str],
) -> Labeled:
    edition, number = record["edition"], int(record["page"])
    label = spaced(record["row_label"])
    under = spaced(record["under"])
    if label in UNROWED_UNDERS.get((edition, number, under), ()):
        under = ""
    named = (
        TEXTRACT_LABELS.get((edition, under), under),
        TEXTRACT_LABELS.get((edition, label), label),
    )
    cells = [
        row
        for row in page
        if (unders[(row.table, edition, row.row_key)], spaced(row.label_printed)) == named
    ]
    keys = sorted({(row.table, row.row_key) for row in cells})
    assert len(keys) == 1, f"{record}: rows {keys}"
    caption = unbroken(record["caption"])
    caption = TEXTRACT_CAPTIONS.get((edition, caption), caption)
    tied: dict[str, list[tuple[str, re.Match[str] | None, ReleaseRow]]] = {}
    for full in glyph_texts(unbroken(f"{record['group_caption']} {caption}")):
        for row in cells:
            ours = unbroken(row.caption_printed)
            band = BAND.fullmatch(full[: -len(ours) - 1]) if full.endswith(f" {ours}") else None
            if full == ours or band is not None:
                tied.setdefault(row.column, []).append((full, band, row))
    if not tied and record["value"] == "blank":
        printed = {unbroken(row.caption_printed) for row in page if row.table != keys[0][0]}
        assert unbroken(record["caption"]) in printed or caption in printed, f"{record}: no column"
        return Labeled(record, None)
    assert len(tied) == 1, f"{record}: columns {sorted(tied)}"
    (choices,) = tied.values()
    periods = {full: period_problems(full, band, row) for full, band, row in choices}
    assert [] in periods.values(), f"{record}: {periods}"
    row = choices[0][2]
    if record["value"] == "blank":
        assert (row.value, row.printed) == (None, None), f"{record}: ours prints {row.printed}"
    else:
        numbers = {labeled_number(text) for text in glyph_texts(record["value"])}
        assert row.value is not None and row.value / scale_of(row.table) in numbers, (
            f"{record}: ours publishes {row.printed}"
        )
    return Labeled(record, row)


def labeled_ties(records: Iterable[dict[str, str]]) -> list[Labeled]:
    unders = unders_of(labeled_documents())
    on_page: dict[tuple[str, str, int], list[ReleaseRow]] = {}
    for row in labeled_release():
        on_page.setdefault((row.edition_id, row.doc_sha256, row.page), []).append(row)
    return [
        tie(record, on_page[(record["edition"], record["sha256"], int(record["page"]))], unders)
        for record in records
    ]


def test_each_labeled_qcmr_cell_is_released_under_its_label_and_captions() -> None:
    records = [record for name in LABELED_FILES for record in labeled_records(name)]
    assert {record["read_by"] for record in records} == {LABELED_READER}
    ties = labeled_ties(records)
    shape: dict[tuple[str, int], tuple[set[str], set[tuple[str, str]], int]] = {}
    for each in ties:
        where = (each.record["edition"], int(each.record["page"]))
        rows, cells, unpublished = shape.setdefault(where, (set(), set(), 0))
        if each.row is None:
            shape[where] = (rows, cells, unpublished + 1)
            continue
        assert each.record["sha256"] == versions()[each.row.edition_id].sha256
        rows.add(each.row.row_key)
        cells.add((each.row.row_key, each.row.column))
    assert {
        where: (len(rows), len(cells), unpublished)
        for where, (rows, cells, unpublished) in shape.items()
    } == LABELED_PAGES
    cells = [
        (each.row.table, each.row.edition_id, each.row.row_key, each.row.column)
        for each in ties
        if each.row
    ]
    assert (
        len(cells) == len(set(cells)) == 1_542 - sum(count for *_, count in LABELED_PAGES.values())
    )
    used = {
        (
            record["edition"],
            int(record["page"]),
            *map(spaced, (record["under"], record["row_label"])),
        )
        for record in records
    }
    assert {(*where, label) for where, labels in UNROWED_UNDERS.items() for label in labels} <= used
    names = {
        (record["edition"], spaced(record[field]))
        for record in records
        for field in ("under", "row_label")
    }
    assert set(TEXTRACT_LABELS) <= names
    captions = {(record["edition"], unbroken(record["caption"])) for record in records}
    assert set(TEXTRACT_CAPTIONS) <= captions


def test_the_labeled_tie_fails_on_a_wrong_label_caption_or_value() -> None:
    first, finance = (
        record
        for record in labeled_records(OBLIGATIONS)
        if record["edition"] == "qcmr:2021-09-30:none"
        and record["caption"] == "FY 2021 UNAUDITED ACTUAL"
        and record["row_label"] in {"Art Museum Subsidy", "Finance-Disability-Reg #32 Payroll"}
    )
    for record, changed, refusal in (
        (first, {"row_label": "Board of Ethics"}, "ours publishes"),
        (first, {"caption": "TARGET BUDGET PLAN"}, "ours publishes"),
        (first, {"row_label": "Art Museum"}, r"rows \[\]"),
        (first, {"under": "Finance"}, r"rows \[\]"),
        (finance, {"under": "Finance - Employee Benefits *"}, r"rows \[\]"),
        (first, {"caption": "BUDGET"}, r"columns \[\]"),
        (first, {"group_caption": "FISCAL YEAR 2022 FULL YEAR"}, "the band names 2022"),
        (first, {"value": "1"}, "ours publishes"),
        (first, {"value": "blank"}, "ours prints"),
    ):
        labeled_ties([record])
        with pytest.raises(AssertionError, match=refusal):
            labeled_ties([{**record, **changed}])


CROPS = REPO / "docs" / "evidence" / "crops"
CELL_CROPS = CROPS / "qcmr_resolved.tsv"
RULE_CROPS = CROPS / "qcmr_rules.tsv"
CELL_CROP_HEADER = (
    "edition",
    "sha256",
    "page",
    "turn",
    "table",
    "row",
    "columns",
    "cell_box",
    "band_box",
    "zoom_box",
    "band_dpi",
    "zoom_dpi",
)
RULE_CROP_HEADER = (
    "id",
    "edition",
    "sha256",
    "page",
    "turn",
    "words",
    "words_box",
    "band_box",
    "zoom_box",
    "band_dpi",
    "zoom_dpi",
)


def crop_lines(path: Path, header: tuple[str, ...]) -> list[dict[str, str]]:
    first, *lines = (line.split("\t") for line in path.read_text(encoding="utf-8").splitlines())
    assert tuple(first) == header, path
    return [dict(zip(header, line, strict=True)) for line in lines]


@cache
def turns() -> dict[tuple[str, int], int]:
    return {
        (record.doc_sha256, page): int(record.turn_of(page))
        for file in repo().records.files
        for record in file.table_pages
        for page in range(record.first, record.last + 1)
    }


def box_text(box: Box) -> str:
    return ",".join(f"{side:.2f}" for side in (box.x0, box.top, box.x1, box.bottom))


def box_of(text: str) -> Box:
    return Box(*(float(side) for side in text.split(",")))


def assert_crop_frames(crop: dict[str, str], inner: Box) -> None:
    assert crop["sha256"] == versions()[crop["edition"]].sha256, crop
    assert box_of(crop["band_box"]).contains(inner, 0), f"the band box misses its words: {crop}"
    assert box_of(crop["zoom_box"]).contains(inner, 0), f"the zoom box misses its words: {crop}"
    turn = turns().get((crop["sha256"], int(crop["page"])), 0)
    assert int(crop["turn"]) == turn, f"the records turn the page {turn}: {crop}"


def assert_qcmr_crop_holds_its_cell(crop: dict[str, str], cell: Cell, page: Page) -> None:
    boxes = {word.ref: word.box for word in page.words}
    refs = cell_refs(cell)
    assert refs and {ref.page for ref in refs} == {page.number}, crop
    assert crop["cell_box"] == box_text(Box.around(boxes[ref] for ref in refs)), crop
    assert_crop_frames(crop, box_of(crop["cell_box"]))


def centered_in(page: Page, box: Box) -> list[str]:
    return sorted(
        word.text
        for word in page.words
        if box.x0 <= (word.box.x0 + word.box.x1) / 2 <= box.x1
        and box.top <= (word.box.top + word.box.bottom) / 2 <= box.bottom
    )


def assert_crop_shows_its_words(crop: dict[str, str], page: Page) -> None:
    shown = centered_in(page, box_of(crop["words_box"]))
    assert shown == sorted(crop["words"].split(" ")), f"the words box shows other words: {crop}"
    assert_crop_frames(crop, box_of(crop["words_box"]))


def tables_of(documents: Iterable[ParsedDocument]) -> dict[tuple[str, str], Table]:
    found = {}
    for document in documents:
        if isinstance(document.result, Parsed):
            for table in document.result.tables:
                found[(table.id.name, document.version.edition.id())] = table
    return found


def cell_of(table: Table, row: str, column: str) -> Cell:
    (found,) = [each for each in table.rows if str(each.key) == row]
    (index,) = [i for i, each in enumerate(table.columns) if each.name == column]
    return found.cells[index]


def pages_of(documents: Iterable[ParsedDocument]) -> dict[tuple[str, int], Page]:
    return {
        (document.version.edition.id(), page.number): page
        for document in documents
        for page in document.doc.pages
    }


@cache
def held_o3() -> tuple[ParsedDocument, ...]:
    reports = held_reports(HELD_SPAN, ALL_RUNS)
    scans = held_o3_scans()
    reader = PdfPlumberReader()
    documents = []
    for name, version, path in reports:
        job = ParseJob(version.sha256, PERSONAL_SERVICES, ())
        doc = scans.get(name) or text_words(reader, version, path)
        documents.append(run_parse_job(job, doc, parse_context(job, repo())))
    return tuple(documents)


@cache
def held_o3_checked() -> tuple[CheckedEdition, ...]:
    return gated(held_o3())


@pytest.mark.enable_socket
def test_every_held_edition_of_table_o3_matches_the_old_release() -> None:
    of_2006 = checked_of_2006(PERSONAL_SERVICES)
    checked = (*to_fy2026(held_o3_checked()), *of_2006)
    documents = documents_of(checked)
    blocked = blocked_of(checked)
    every = frozenset(EDITIONS_TO_FY2026)
    parsed = parsed_side(documents, notes())
    held_to_the_old_release(
        {key: cell for key, cell in old_side().items() if key[0] == PERSONAL_SERVICES},
        parsed,
        released_side(released_rows(checked)),
        blocked,
        {key: line for key, line in cell_lines().items() if key[0] == PERSONAL_SERVICES},
        [rule for rule in rule_lines() if rule.table == PERSONAL_SERVICES],
        {PERSONAL_SERVICES: every},
    )
    assert blocked == {gate for gate in BLOCKED if gate[0] == PERSONAL_SERVICES}
    pages = pages_of(documents)
    named = {rule.id: rule for rule in rule_lines() if rule.table == PERSONAL_SERVICES}
    crops = [crop for crop in crop_lines(RULE_CROPS, RULE_CROP_HEADER) if crop["id"] in named]
    assert {crop["id"] for crop in crops} == set(named)
    for crop in crops:
        assert_crop_shows_its_words(crop, pages[(crop["edition"], int(crop["page"]))])

import os
import re
from dataclasses import dataclass
from decimal import Decimal
from functools import cache
from hashlib import sha256
from json import loads
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest
from pyarrow import BufferReader
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique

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

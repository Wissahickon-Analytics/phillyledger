from collections.abc import Iterable
from csv import DictReader
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from pathlib import Path

import pytest
from packages.datadesk.tests.core.test_release_plan import blob, inputs, parquet_rows, planned
from packages.datadesk.tests.fixtures.scans import RUNS as SCANS
from tests.test_held_reports import held_o3_scans
from tests.test_p1_pages import fixture_page
from tests.test_positions_release_plan import CORRECTED_NOTE, manifest_of
from tests.test_qcmr_names import (
    OBLIGATIONS,
    PERSONAL_SERVICES,
    fixture_checked,
    held_o3_checked,
    notes,
    panel,
    repo,
)
from tests.test_qcmr_obligations import stem
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Reading
from checkedtables.checks.dsl import CheckSet
from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.kinds import Grade, SourceKind
from checkedtables.records import (
    CorrectedReading,
    PanelReading,
    ReviewedReading,
    UntestedReading,
    correction_keeps_digits,
    seen_value,
)
from checkedtables.table import RowKey, Severity, Table, TableId
from checkedtables.words import Document
from datadesk.core.checks.run import (
    CheckedEdition,
    check_all,
    checks_for_document,
    cross_checks_for,
)
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.records import RepoRecords
from datadesk.core.release.diff import diff_rows, key_of
from datadesk.core.release.encode import decode_csv
from datadesk.core.release.plan import ReleasePlanned, plan_release
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.tables.catalog import entry

QUESTION = "Do you sign off on the 43 corrections, with the 5 left blank?"
ANSWER = "Yes, sign off on the 43"
SIGNED_ON = date(2026, 12, 21)
TABLES = (OBLIGATIONS, PERSONAL_SERVICES)
# The owner's 43 cells of December 21, 2026 (docs/plans/signed-scan-cells.md, "The records"):
# the sheet's id, the record's id, what Textract read and what he reads.
SIGNED = (
    ("P01", "qcmr_2008_12_31_o2_capital_program_office_projection_vs_target", ",", "0"),
    ("P02", "qcmr_2008_12_31_o2_city_council_projection_vs_target", "t", "0"),
    ("P03", "qcmr_2008_12_31_o2_fairmount_park_projection_vs_target", "t", "0"),
    ("P04", "qcmr_2008_12_31_o2_finance_school_district_contribution_ytd_variance", "4", "0"),
    ("P05", "qcmr_2009_06_30_o2_art_museum_projection_vs_adopted", "D", "0"),
    ("P06", "qcmr_2012_03_31_o2_city_treasurer_projection_vs_target", ",", "0"),
    ("P10", "qcmr_2009_12_31_o2_streets_traffic_engineering_projection_vs_adopted", "a", "0"),
    ("P11", "qcmr_2011_09_30_o2_streets_highways_projection_vs_adopted", "Q", "0"),
    (
        "P12",
        "qcmr_2010_09_30_o2_public_health_environmental_protection_services_projection_vs_adopted",
        "2.853,000",
        "2,853,000",
    ),
    (
        "P13",
        "qcmr_2010_09_30_o2_public_health_administration_and_support_svcs_projection",
        "11.186,792",
        "11,186,792",
    ),
    ("P14", "qcmr_2007_09_30_o3_city_council_positions_ytd_variance", "B", "8"),
    (
        "P15",
        "qcmr_2007_09_30_o3_first_judicial_district_municipal_court_overtime_target",
        "4.524",
        "4,524",
    ),
    ("P16", "qcmr_2007_09_30_o3_managing_directors_office_positions_actual_fy2", "67", "87"),
    (
        "P17",
        "qcmr_2007_09_30_o3_police_overtime_projection_vs_target",
        "(1,469,455)",
        "(1,469,465)",
    ),
    (
        "P18",
        "qcmr_2007_09_30_o3_public_health_administration_and_support_svcs_class_100_projection",
        "6.436.292",
        "6,436,292",
    ),
    (
        "P19",
        "qcmr_2007_09_30_o3_public_health_administration_and_support_svcs_class_100_ytd_actual",
        "1.438,420",
        "1,438,420",
    ),
    ("P20", "qcmr_2007_09_30_o3_revenue_class_100_adopted", "13.002.458", "13,002,458"),
    ("P21", "qcmr_2007_09_30_o3_streets_street_lighting_class_100_adopted", "657.688", "657,688"),
    (
        "P22",
        "qcmr_2007_09_30_o3_streets_traffic_engineering_class_100_ytd_variance",
        "(1.043)",
        "(1,043)",
    ),
    ("P23", "qcmr_2007_09_30_o3_streets_general_support_overtime_ytd_target", "13,553", "13,563"),
    ("P24", "qcmr_2008_12_31_o3_board_of_ethics_overtime_adopted", "1", "0"),
    (
        "P25",
        "qcmr_2009_09_30_o3_human_services_performance_management_and_accountability_overtime_ytd_variance",
        "a",
        "0",
    ),
    (
        "P26",
        "qcmr_2010_03_31_o3_public_health_early_childhood_youth_and_womens_health_overtime_target",
        "9.1,145",
        "91,145",
    ),
    (
        "P27",
        "qcmr_2010_09_30_o3_first_judicial_district_common_pleas_court_overtime_projection_vs_target",
        "(4.920)",
        "(4,920)",
    ),
    (
        "P28",
        "qcmr_2010_09_30_o3_first_judicial_district_office_of_court_administrator_class_100_ytd_variance",
        "(198.254)",
        "(198,254)",
    ),
    (
        "P29",
        "qcmr_2010_09_30_o3_human_services_administration_and_management_overtime_projection_vs_adopted",
        "(31.474)",
        "(31,474)",
    ),
    (
        "P30",
        "qcmr_2010_09_30_o3_human_services_performance_management_and_accountability_class_100_projection_vs_target",
        "(55.000)",
        "(55,000)",
    ),
    (
        "P31",
        "qcmr_2010_09_30_o3_human_services_community_based_prevention_services_overtime_projection_vs_target",
        "24.101",
        "24,101",
    ),
    ("P32", "qcmr_2010_09_30_o3_streets_street_lighting_overtime_projection", "77.766", "77,766"),
    ("P33", "qcmr_2012_03_31_o3_atwater_kent_museum_positions_ytd_variance", ",", "0"),
    ("P34", "qcmr_2012_03_31_o3_capital_program_office_overtime_adopted", "1", "0"),
    ("P35", "qcmr_2012_03_31_o3_first_judicial_district_overtime_adopted", "258,000", "256,000"),
    (
        "P36",
        "qcmr_2013_09_30_o3_public_health_early_childhood_youth_and_womens_health_overtime_projection_vs_target",
        "(1.537)",
        "(1,537)",
    ),
    (
        "P37",
        "qcmr_2013_09_30_o3_public_health_early_childhood_youth_and_womens_health_overtime_projection_vs_adopted",
        "(1.537)",
        "(1,537)",
    ),
    (
        "P38",
        "qcmr_2013_12_31_o3_first_judicial_district_common_pleas_court_class_100_ytd_actual",
        "33,042,397.",
        "33,042,397",
    ),
    (
        "P39",
        "qcmr_2007_09_30_o3_first_judicial_district_traffic_court_class_100_ytd_target",
        "1,061,797",
        "1,061,797",
    ),
    (
        "P43",
        "qcmr_2007_09_30_o3_public_health_administration_and_support_svcs_class_100_adopted",
        "6.525.771",
        "6,525,771",
    ),
    ("P45", "qcmr_2007_09_30_o3_register_of_wills_overtime_actual_fy1", "D", "0"),
    ("P46", "qcmr_2007_09_30_o3_revenue_class_100_actual_fy2", "12.037.221", "12,037,221"),
    ("P47", "qcmr_2007_09_30_o3_streets_street_lighting_overtime_actual_fy2", "95.923", "95,923"),
    (
        "P49",
        "qcmr_2010_09_30_o3_streets_street_lighting_overtime_projection_vs_adopted",
        "6,604",
        "6,604",
    ),
    (
        "P50",
        "qcmr_2010_09_30_o3_streets_traffic_engineering_overtime_actual_fy3",
        "350,988",
        "350,988",
    ),
    (
        "P51",
        "qcmr_2010_12_31_o3_public_health_infectious_disease_control_class_100_actual_fy2",
        "2,642,223",
        "2,642,223",
    ),
)
READINGS = frozenset({"P38", "P39", "P49", "P50", "P51"})
SHEET = {record: sheet for sheet, record, _, _ in SIGNED}
O2, O3 = OBLIGATIONS, PERSONAL_SERVICES
# The doc_sha256 of the null readings of the 43 in each records file, at 6cfc661.
FILES = {
    "qcmr_2007_09_30": "7b7bae79629090785261508bdbb8fc931e6b78da077d63595a18606b1b6ba6a2",
    "qcmr_2008_12_31": "73ee1399b74e6cdd9d5f503683f12adb98e2cae54a9c161248a6fc727dbddb45",
    "qcmr_2009_06_30": "dd05f1236aeb94dd0abd5eec080efee193daf95b175103213da8c1b73ca51d7b",
    "qcmr_2009_09_30": "a4e3b3ad4520df538c8fb4679b5de3b2aa9bf016fe78dad73cb0d36cd58f0cb1",
    "qcmr_2009_12_31": "51bb34487daa5c9e4f0badb1c9b78e0f83fc6c22d9c4c5724dc92a1d29547b21",
    "qcmr_2010_03_31": "7f59b976dee19e5b1d4729f751abb7f283eb10f9a84094001e41ce8a28530845",
    "qcmr_2010_09_30": "b701e9ab971463f78596f5af73643181c9e2ee6564c11e2fd841d9001a8bd592",
    "qcmr_2010_12_31": "74e24b10f79547bc246c22a7916f30fb8da4b6ef37c31fdb2476e12d7c3a140d",
    "qcmr_2011_09_30": "52d7f3a0dbc4887134643d22e0c9ef4ecb25104c962443271707ebb49aeca40e",
    "qcmr_2012_03_31": "c8ddcefa4a1aa00102b8ec52dc2e1469d9bbf4d4e6fff0b52e0e3e762f66e57d",
    "qcmr_2013_09_30": "7a58c8a8f62ac57e68fb84d2739082d44d66b4e4d565d20362b2d0104a72693d",
    "qcmr_2013_12_31": "12624a3187feb3f64e5ab9eec2d3a23a6689fd32a73a3a4916d1ac4d56049d47",
}
# Where each null reading of the 43 stood at 6cfc661: its records file, table, page and box.
PLACES = {
    "P01": ("qcmr_2008_12_31", O2, 18, (665.21, 185.93, 668.73, 190.53)),
    "P02": ("qcmr_2008_12_31", O2, 18, (665.24, 199.21, 668.77, 203.74)),
    "P03": ("qcmr_2008_12_31", O2, 18, (665.24, 272.18, 668.78, 276.74)),
    "P04": ("qcmr_2008_12_31", O2, 18, (420.48, 285.3, 424.0, 289.79)),
    "P05": ("qcmr_2009_06_30", O2, 18, (622.51, 135.6, 626.03, 139.79)),
    "P06": ("qcmr_2012_03_31", O2, 21, (660.02, 206.97, 663.51, 211.29)),
    "P10": ("qcmr_2009_12_31", O2, 20, (626.72, 444.38, 630.43, 448.88)),
    "P11": ("qcmr_2011_09_30", O2, 19, (624.08, 453.2, 627.91, 458.06)),
    "P12": ("qcmr_2010_09_30", O2, 22, (603.89, 308.06, 630.45, 313.36)),
    "P13": ("qcmr_2010_09_30", O2, 22, (547.21, 314.98, 576.27, 320.15)),
    "P14": ("qcmr_2007_09_30", O3, 26, (467.23, 281.72, 471.14, 287.02)),
    "P15": ("qcmr_2007_09_30", O3, 28, (557.33, 189.7, 573.22, 195.46)),
    "P16": ("qcmr_2007_09_30", O3, 30, (255.99, 399.5, 263.17, 405.15)),
    "P17": ("qcmr_2007_09_30", O3, 31, (711.06, 486.0, 743.83, 492.55)),
    "P18": ("qcmr_2007_09_30", O3, 32, (597.6, 527.02, 626.1, 533.15)),
    "P19": ("qcmr_2007_09_30", O3, 32, (391.23, 528.54, 419.92, 534.88)),
    "P20": ("qcmr_2007_09_30", O3, 34, (485.49, 187.93, 517.8, 194.21)),
    "P21": ("qcmr_2007_09_30", O3, 34, (492.44, 518.21, 516.0, 524.49)),
    "P22": ("qcmr_2007_09_30", O3, 35, (444.36, 237.88, 464.78, 244.19)),
    "P23": ("qcmr_2007_09_30", O3, 35, (343.39, 307.34, 362.8, 313.45)),
    "P24": ("qcmr_2008_12_31", O3, 20, (517.93, 351.97, 521.34, 356.34)),
    "P25": ("qcmr_2009_09_30", O3, 27, (460.1, 409.74, 463.93, 414.37)),
    "P26": ("qcmr_2010_03_31", O3, 28, (556.89, 507.87, 576.42, 513.49)),
    "P27": ("qcmr_2010_09_30", O3, 26, (714.33, 350.36, 733.66, 356.36)),
    "P28": ("qcmr_2010_09_30", O3, 26, (447.33, 392.25, 473.86, 398.47)),
    "P29": ("qcmr_2010_09_30", O3, 27, (661.33, 350.52, 684.33, 356.62)),
    "P30": ("qcmr_2010_09_30", O3, 27, (716.65, 392.76, 739.5, 398.48)),
    "P31": ("qcmr_2010_09_30", O3, 28, (718.52, 192.98, 737.75, 198.31)),
    "P32": ("qcmr_2010_09_30", O3, 33, (609.33, 258.26, 627.96, 263.34)),
    "P33": ("qcmr_2012_03_31", O3, 23, (455.03, 159.81, 458.38, 164.02)),
    "P34": ("qcmr_2012_03_31", O3, 24, (502.1, 180.96, 505.5, 185.15)),
    "P35": ("qcmr_2012_03_31", O3, 26, (484.67, 179.64, 505.71, 184.79)),
    "P36": ("qcmr_2013_09_30", O3, 30, (723.11, 188.43, 743.08, 194.8)),
    "P37": ("qcmr_2013_09_30", O3, 30, (666.04, 188.64, 685.68, 195.08)),
    "P38": ("qcmr_2013_12_31", O3, 29, (403.04, 373.8, 437.89, 380.15)),
    "P39": ("qcmr_2007_09_30", O3, 27, (340.68, 521.61, 369.3, 527.95)),
    "P43": ("qcmr_2007_09_30", O3, 32, (491.14, 527.93, 519.37, 534.25)),
    "P45": ("qcmr_2007_09_30", O3, 33, (312.11, 540.39, 315.94, 544.91)),
    "P46": ("qcmr_2007_09_30", O3, 34, (226.72, 186.5, 258.22, 192.62)),
    "P47": ("qcmr_2007_09_30", O3, 34, (236.23, 530.06, 256.15, 535.71)),
    "P49": ("qcmr_2010_09_30", O3, 33, (667.55, 258.15, 683.09, 263.24)),
    "P50": ("qcmr_2010_09_30", O3, 33, (210.82, 319.55, 233.23, 325.02)),
    "P51": ("qcmr_2010_12_31", O3, 28, (243.62, 518.69, 271.68, 524.27)),
}
# The owner's 45 cells of December 22, 2026 (docs/plans/fy2008-q1-o3-cells.md).
O3_CELLS = Path(__file__).parents[1] / "docs/evidence/signed/fy2008_q1_o3_cells.tsv"


@dataclass(frozen=True, slots=True)
class O3Cell:
    sheet: str
    record_id: str
    edition: str
    table: str
    page: str
    row_key: str
    column: str
    seen: str
    reading: str
    record: str
    proving_check: str
    residual_reading: str
    residual_seen: str
    bound: str
    ink: str

    def proof(self) -> tuple[str, str, str]:
        check, place = self.proving_check.split("@")
        _, row, column = place.split("/")
        return check, row, column


@cache
def o3_cells() -> dict[str, O3Cell]:
    lines = DictReader(O3_CELLS.read_text(encoding="utf-8").splitlines(), delimiter="\t")
    return {line["sheet"]: O3Cell(**line) for line in lines}


# The corrections he signed after the 43: two of the eight he left unsigned here (decision 50), and
# the 16 of Table O-3 of FY2008 Q1 (decision 54).
SIGNED_LATER = {
    "qcmr_2007_12_31_o2_public_property_projection_vs_target",
    "qcmr_2007_09_30_o3_records_overtime_ytd_actual",
} | {cell.record_id for cell in o3_cells().values() if cell.record == "correction"}
UNSIGNED = {
    "P07": "qcmr_2007_12_31_o2_city_treasurer_projection_vs_adopted",
    "P08": "qcmr_2007_12_31_o2_human_relations_commission_projection_vs_adopted",
}
# The sha256 of each records file's text less the blocks of the 43, at 6cfc661 less their null
# readings. The first file's holds the 84 records of docs/plans/fy2008-cash.md, A056 of
# docs/plans/untested-readings.md and the 45 of docs/plans/fy2008-q1-o3-cells.md too, and the
# three `[[panel]]` records and A015's new reason of docs/plans/panel-readings.md, and the six label
# notes and 50 null readings of docs/plans/fy2008-q1-o2.md.
REST = {
    "qcmr_2007_09_30": "4845b7c9e3687d6b4ee43a62d137fa410e9e0db0fe6b93e0b1037420835ce335",
    "qcmr_2008_12_31": "87bb91a37b8c64f9f8308a88324e45783d0e9945eb3622c38c4d3cf5dbee89ff",
    "qcmr_2009_06_30": "a2b670b952f5d359bdb429e5d2241005dd7473ebc387334447a4d8322d61fcab",
    "qcmr_2009_09_30": "91f6cc943f315f11f88cf10db648557e0e299d5bb45ba971be8f4dec15b0fb55",
    "qcmr_2009_12_31": "c8e97a588e1e67da228a170cbc58dd14682b1c5004b330a1bc5d88872d8a977c",
    "qcmr_2010_03_31": "c7cbe0d65173d2065a0885fa8e344589cc48781fe3721d52dd9addbe372d8b35",
    "qcmr_2010_09_30": "a9d899443cdbddd5d9e956363ed9adc103a5114081df232166e1244fcafd103f",
    "qcmr_2010_12_31": "b17608b9128a8da8efa647816132ad7ff0630954428dac04e6214e0a990399c2",
    "qcmr_2011_09_30": "4da87d743b121ea2b87900b028c6100b973c63be2179ec7789ef3c11997270f8",
    "qcmr_2012_03_31": "e6abe07285205cadf4d110deea6f3d2306ea26348a1343a26a8b6f1fa7b3df59",
    "qcmr_2013_09_30": "22f96a47215c4ee4e9c0f916fb155780b4fb2272586a443d1157c38a4af85dfc",
    "qcmr_2013_12_31": "56c89655e5b241b36c0299d471a85c95903efbcdf28213598a96409fc2a285b8",
}
# Each result that reads a signed cell, as check/row/column/total or part/severity/outcome/
# residual. Every one has bound 0.
READS = {
    "P01": (
        "departments_add_up/line=total_general_fund/projection_vs_target/part/block/pass/0",
        "projection_vs_target/dept=phl_dept_capital_program_office/projection_vs_target/total/block/pass/0",
    ),
    "P02": (
        "departments_add_up/line=total_general_fund/projection_vs_target/part/block/pass/0",
        "projection_vs_target/dept=phl_dept_city_council/projection_vs_target/total/block/pass/0",
    ),
    "P03": (
        "departments_add_up/line=total_general_fund/projection_vs_target/part/block/pass/0",
        "projection_vs_target/dept=phl_dept_fairmount_park/projection_vs_target/total/block/pass/0",
    ),
    "P04": (
        "departments_add_up/line=total_general_fund/ytd_variance/part/block/fail/-1",
        "ytd_variance/dept=phl_dept_finance_school_district_contribution/ytd_variance/total/block/pass/0",
    ),
    "P05": (
        "departments_add_up/line=total_general_fund/projection_vs_adopted/part/block/pass/0",
        "projection_vs_adopted/dept=phl_dept_art_museum/projection_vs_adopted/total/block/pass/0",
    ),
    "P06": (
        "departments_add_up/line=total_general_fund/projection_vs_target/part/block/pass/0",
        "projection_vs_target/dept=phl_dept_city_treasurer/projection_vs_target/total/block/pass/0",
    ),
    "P10": (
        "components_add_up/dept=phl_dept_streets/projection_vs_adopted/part/block/pass/0",
        "projection_vs_adopted/dept=phl_dept_streets|line=traffic_engineering/projection_vs_adopted/total/block/pass/0",
    ),
    "P11": (
        "components_add_up/dept=phl_dept_streets/projection_vs_adopted/part/block/pass/0",
        "projection_vs_adopted/dept=phl_dept_streets|line=highways/projection_vs_adopted/total/block/pass/0",
    ),
    "P12": (
        "components_add_up/dept=phl_dept_public_health/projection_vs_adopted/part/block/pass/0",
        "projection_vs_adopted/dept=phl_dept_public_health|line=environmental_protection_services/projection_vs_adopted/total/block/pass/0",
    ),
    "P13": (
        "components_add_up/dept=phl_dept_public_health/projection/part/block/pass/0",
        "projection_vs_adopted/dept=phl_dept_public_health|line=administration_and_support_svcs/projection_vs_adopted/part/block/pass/0",
        "projection_vs_target/dept=phl_dept_public_health|line=administration_and_support_svcs/projection_vs_target/part/block/pass/0",
    ),
    "P14": (
        "departments_add_up/line=total_general_fund|metric=positions/ytd_variance/part/block/pass/0",
        "ytd_variance/metric=positions|section=phl_dept_city_council/ytd_variance/total/block/pass/0",
    ),
    "P15": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_first_judicial_district/target/part/warn/pass/0",
        "projection_vs_target/line=municipal_court|metric=overtime|section=phl_dept_first_judicial_district/projection_vs_target/part/block/pass/0",
    ),
    "P16": (
        "departments_add_up/line=total_general_fund|metric=positions/actual_fy2/part/block/pass/0",
    ),
    "P17": (
        "departments_add_up/line=total_general_fund|metric=overtime/projection_vs_target/part/block/pass/0",
        "projection_vs_target/metric=overtime|section=phl_dept_police/projection_vs_target/total/block/pass/0",
    ),
    "P18": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_public_health/projection/part/warn/pass/0",
        "projection_vs_adopted/line=administration_and_support_svcs|metric=class_100|section=phl_dept_public_health/projection_vs_adopted/part/block/pass/0",
        "projection_vs_target/line=administration_and_support_svcs|metric=class_100|section=phl_dept_public_health/projection_vs_target/part/block/pass/0",
    ),
    "P19": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_public_health/ytd_actual/part/warn/pass/0",
        "ytd_variance/line=administration_and_support_svcs|metric=class_100|section=phl_dept_public_health/ytd_variance/part/block/pass/0",
    ),
    "P20": (
        "departments_add_up/line=total_general_fund|metric=class_100/adopted/part/block/pass/0",
        "projection_vs_adopted/metric=class_100|section=phl_dept_revenue/projection_vs_adopted/part/block/pass/0",
    ),
    "P21": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_streets/adopted/part/warn/pass/0",
        "projection_vs_adopted/line=street_lighting|metric=class_100|section=phl_dept_streets/projection_vs_adopted/part/block/pass/0",
    ),
    "P22": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_streets/ytd_variance/part/warn/pass/0",
        "ytd_variance/line=traffic_engineering|metric=class_100|section=phl_dept_streets/ytd_variance/total/block/pass/0",
    ),
    "P23": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_streets/ytd_target/part/warn/pass/0",
        "ytd_variance/line=general_support|metric=overtime|section=phl_dept_streets/ytd_variance/part/block/pass/0",
    ),
    "P24": (
        "departments_add_up/line=total_general_fund|metric=overtime/adopted/part/block/pass/0",
        "projection_vs_adopted/metric=overtime|section=phl_dept_board_of_ethics/projection_vs_adopted/part/block/pass/0",
    ),
    "P25": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_human_services/ytd_variance/part/warn/pass/0",
        "ytd_variance/line=performance_management_and_accountability|metric=overtime|section=phl_dept_human_services/ytd_variance/total/block/pass/0",
    ),
    "P26": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_public_health/target/part/warn/pass/0",
        "projection_vs_target/line=early_childhood_youth_and_womens_health|metric=overtime|section=phl_dept_public_health/projection_vs_target/part/block/pass/0",
    ),
    "P27": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_first_judicial_district/projection_vs_target/part/warn/pass/0",
        "projection_vs_target/line=common_pleas_court|metric=overtime|section=phl_dept_first_judicial_district/projection_vs_target/total/block/pass/0",
    ),
    "P28": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_first_judicial_district/ytd_variance/part/warn/pass/0",
        "ytd_variance/line=office_of_court_administrator|metric=class_100|section=phl_dept_first_judicial_district/ytd_variance/total/block/pass/0",
    ),
    "P29": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_human_services/projection_vs_adopted/part/warn/pass/0",
        "projection_vs_adopted/line=administration_and_management|metric=overtime|section=phl_dept_human_services/projection_vs_adopted/total/block/pass/0",
    ),
    "P30": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_human_services/projection_vs_target/part/warn/fail/655000",
        "projection_vs_target/line=performance_management_and_accountability|metric=class_100|section=phl_dept_human_services/projection_vs_target/total/block/pass/0",
    ),
    "P31": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_human_services/projection_vs_target/part/warn/pass/0",
        "projection_vs_target/line=community_based_prevention_services|metric=overtime|section=phl_dept_human_services/projection_vs_target/total/block/pass/0",
    ),
    "P32": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_streets/projection/part/warn/pass/0",
        "projection_vs_adopted/line=street_lighting|metric=overtime|section=phl_dept_streets/projection_vs_adopted/part/block/pass/0",
        "projection_vs_target/line=street_lighting|metric=overtime|section=phl_dept_streets/projection_vs_target/part/block/pass/0",
    ),
    "P33": (
        "departments_add_up/line=total_general_fund|metric=positions/ytd_variance/part/block/pass/0",
        "ytd_variance/metric=positions|section=phl_dept_atwater_kent_museum/ytd_variance/total/block/pass/0",
    ),
    "P34": (
        "departments_add_up/line=total_general_fund|metric=overtime/adopted/part/block/pass/0",
        "projection_vs_adopted/metric=overtime|section=phl_dept_capital_program_office/projection_vs_adopted/part/block/pass/0",
    ),
    "P35": (
        "departments_add_up/line=total_general_fund|metric=overtime/adopted/part/block/pass/0",
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_first_judicial_district/adopted/total/warn/pass/0",
        "projection_vs_adopted/metric=overtime|section=phl_dept_first_judicial_district/projection_vs_adopted/part/block/pass/0",
    ),
    "P36": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_public_health/projection_vs_target/part/warn/pass/0",
        "projection_vs_target/line=early_childhood_youth_and_womens_health|metric=overtime|section=phl_dept_public_health/projection_vs_target/total/block/pass/0",
    ),
    "P37": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_public_health/projection_vs_adopted/part/warn/pass/0",
        "projection_vs_adopted/line=early_childhood_youth_and_womens_health|metric=overtime|section=phl_dept_public_health/projection_vs_adopted/total/block/pass/0",
    ),
    "P38": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_first_judicial_district/ytd_actual/part/warn/pass/0",
        "ytd_variance/line=common_pleas_court|metric=class_100|section=phl_dept_first_judicial_district/ytd_variance/part/block/pass/0",
    ),
    "P39": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_first_judicial_district/ytd_target/part/warn/pass/0",
        "ytd_variance/line=traffic_court|metric=class_100|section=phl_dept_first_judicial_district/ytd_variance/part/block/pass/0",
    ),
    "P43": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_public_health/adopted/part/warn/pass/0",
        "projection_vs_adopted/line=administration_and_support_svcs|metric=class_100|section=phl_dept_public_health/projection_vs_adopted/part/block/pass/0",
    ),
    "P45": (
        "departments_add_up/line=total_general_fund|metric=overtime/actual_fy1/part/block/pass/0",
    ),
    "P46": (
        "departments_add_up/line=total_general_fund|metric=class_100/actual_fy2/part/block/pass/0",
    ),
    "P47": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_streets/actual_fy2/part/warn/pass/0",
    ),
    "P49": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_streets/projection_vs_adopted/part/warn/pass/0",
        "projection_vs_adopted/line=street_lighting|metric=overtime|section=phl_dept_streets/projection_vs_adopted/total/block/pass/0",
    ),
    "P50": (
        "parent_is_sub_blocks/metric=overtime|section=phl_dept_streets/actual_fy3/part/warn/pass/0",
    ),
    "P51": (
        "parent_is_sub_blocks/metric=class_100|section=phl_dept_public_health/actual_fy2/part/warn/pass/0",
    ),
}
CHANGES_A_DIGIT = frozenset(
    {
        "P01",
        "P02",
        "P03",
        "P04",
        "P06",
        "P10",
        "P16",
        "P17",
        "P23",
        "P24",
        "P25",
        "P33",
        "P34",
        "P35",
    }
)
READ_AS_NUMBER = frozenset({"P04", "P16", "P17", "P23", "P24", "P34", "P35"})
PROOFS = dict.fromkeys(SHEET.values(), Proof.ARITHMETIC) | {"P04": Proof.ACKNOWLEDGED}
FY2008_Q1, FY2009_Q2 = "qcmr:2007-09-30:none", "qcmr:2008-12-31:none"
EDITIONS = tuple(sorted({f"qcmr:{record[5:15].replace('_', '-')}:none" for record in SHEET}))
# What stops O-2 of FY2008 Q1 at 6cfc661 (decision 48): each finding's code, subject and message.
FY2008_Q1_O2_STOPS = (
    (
        "blank_cell",
        "7b7bae79:qcmr_obligations:dept=phl_dept_office_of_innovation_and_technology",
        "prior_actual of 'Information Mayors Office' prints no word, and no note says it is blank",
    ),
    (
        "blank_cell",
        "7b7bae79:qcmr_obligations:dept=phl_dept_office_of_innovation_and_technology",
        "projection of 'Information Mayors Office' prints no word, and no note says it is blank",
    ),
    (
        "blank_cell",
        "7b7bae79:qcmr_obligations:dept=phl_dept_office_of_innovation_and_technology",
        "projection_vs_adopted of 'Information Mayors Office' prints no word, "
        "and no note says it is blank",
    ),
    (
        "blank_cell",
        "7b7bae79:qcmr_obligations:dept=phl_dept_office_of_innovation_and_technology",
        "projection_vs_target of 'Information Mayors Office' prints no word, "
        "and no note says it is blank",
    ),
    (
        "blank_cell",
        "7b7bae79:qcmr_obligations:dept=phl_dept_office_of_innovation_and_technology",
        "target of 'Information Mayors Office' prints no word, and no note says it is blank",
    ),
    (
        "blank_cell",
        "7b7bae79:qcmr_obligations:dept=phl_dept_office_of_innovation_and_technology",
        "ytd_actual of 'Information Mayors Office' prints no word, and no note says it is blank",
    ),
    (
        "blank_cell",
        "7b7bae79:qcmr_obligations:dept=phl_dept_office_of_innovation_and_technology",
        "ytd_target of 'Information Mayors Office' prints no word, and no note says it is blank",
    ),
    (
        "blank_cell",
        "7b7bae79:qcmr_obligations:dept=phl_dept_office_of_innovation_and_technology",
        "ytd_variance of 'Information Mayors Office' prints no word, and no note says it is blank",
    ),
    (
        "check_all_missing",
        "7b7bae79:qcmr_obligations:departments_add_up",
        "every result of departments_add_up misses an operand",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_historical_commission",
        "no row prints 'Historical Commission'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_human_services",
        "no row prints 'Human Services'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_human_services|line=administration_and_management",
        "no row prints 'Administration & Management'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_human_services|line=children_and_youth_child_welfare",
        "no row prints 'Children & Youth (Child Welfare)' or 'Children & Youth (Child Wellare)'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_human_services|line=community_based_prevention_services",
        "no row prints 'Community Based Prevention Services'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_human_services|line=contract_admin_and_program_evaluation",
        "no row prints 'Contract Admin. & Program Evaluation'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_human_services|line=juvenile_justice_services",
        "no row prints 'Juvenile Justice Services'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_managing_directors_office",
        "no row prints 'Managing Director (MDO)'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_office_of_homeless_services",
        "no row prints 'Off. of Supportive Housing' or 'Office of Supportive Housing'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_police",
        "no row prints 'Police'",
    ),
    (
        "missing_row",
        "7b7bae79:qcmr_obligations:dept=phl_dept_public_property",
        "no row prints 'Public Property'",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:",
        "no row of the schema prints ''",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:",
        "no row of the schema prints ''",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:",
        "no row of the schema prints ''",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:",
        "no row of the schema prints ''",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:",
        "no row of the schema prints ''",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:Administration & Management",
        "no row of the schema prints 'Administration & Management'",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:Children & Youth (Child Welfare)",
        "no row of the schema prints 'Children & Youth (Child Welfare)'",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:Community Based Provention Services",
        "no row of the schema prints 'Community Based Provention Services'",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:Contract Admin. & Program Evaluation",
        "no row of the schema prints 'Contract Admin. & Program Evaluation'",
    ),
    (
        "unknown_row",
        "7b7bae79:qcmr_obligations:Juvenile Justice Services",
        "no row of the schema prints 'Juvenile Justice Services'",
    ),
)
VARIANCE_ACK = "qcmr-obligations-fy2009-q2-total-general-fund-ytd-variance"
TARGET_ACK = "qcmr-obligations-fy2009-q2-total-general-fund-ytd-target"

CellAt = tuple[TableId, RowKey, str]


def value_of(read: str) -> Decimal:
    number = Decimal(read.strip("()").replace(",", ""))
    return -number if read.startswith("(") else number


def signed_records() -> dict[str, tuple[str, ReviewedReading | CorrectedReading | UntestedReading]]:
    return {
        reading.id: (file.stem, reading)
        for file in repo().records.files
        for reading in file.readings
        if isinstance(reading, ReviewedReading | CorrectedReading | UntestedReading)
    }


def test_the_signed_cells_are_the_owner_s_43() -> None:
    records = signed_records()
    assert len(SIGNED) == len(SHEET) == 43
    for sheet, record, seen, read in SIGNED:
        _, found = records[record]
        assert (found.seen, found.reading) == (seen, read), sheet
        if sheet in READINGS:
            assert isinstance(found, ReviewedReading), sheet
            assert found.source is SourceKind.OCR, sheet
        else:
            assert isinstance(found, CorrectedReading), sheet
            assert (found.read_by, found.read_on) == ("owner", SIGNED_ON), sheet
    assert sum(isinstance(records[record][1], CorrectedReading) for record in SHEET) == 38


def test_each_signed_record_stands_where_its_null_reading_stood() -> None:
    records = signed_records()
    assert sorted(PLACES) == sorted(SHEET.values())
    for record, sheet in SHEET.items():
        file, found = records[record]
        box = (found.box.x0, found.box.top, found.box.x1, found.box.bottom)
        assert (file, found.table, found.page, box) == PLACES[sheet], sheet
        assert found.doc_sha256 == FILES[file], sheet


def test_each_signed_record_says_why() -> None:
    records = signed_records()
    for record, sheet in SHEET.items():
        reason = records[record][1].reason
        assert f'"{QUESTION}"' in reason, sheet
        assert f'"{ANSWER}"' in reason, sheet
        assert reason.startswith("The crop shows "), sheet
        for check, row, column, _, _, outcome, _ in (each.split("/") for each in READS[sheet]):
            if outcome == Outcome.PASS:
                assert f"{check} of {row} in {column}" in reason, (sheet, check, row)


def test_the_corrections_of_the_two_tables_are_the_38() -> None:
    corrected = {
        reading.id
        for file in repo().records.files
        for reading in file.readings
        if isinstance(reading, CorrectedReading) and reading.table in TABLES
    }
    signed = {record for record, sheet in SHEET.items() if sheet not in READINGS}
    assert corrected == signed | SIGNED_LATER


def without_signed(text: str) -> str:
    return "\n\n".join(
        block
        for block in text.split("\n\n")
        if not any(f'\nid = "{record}"\n' in f"\n{block}\n" for record in SHEET)
    )


def test_the_rest_of_the_twelve_records_files_is_as_it_was() -> None:
    folder = Path(__file__).parents[1] / "packages/datadesk/src/datadesk/data/records/qcmr"
    assert {
        name: sha256(without_signed((folder / f"{name}.toml").read_text()).encode()).hexdigest()
        for name in REST
    } == REST


def test_the_two_unsigned_proposals_have_the_panel_s_reading_and_no_signature() -> None:
    signed = signed_records()
    panel = {
        found.id: found
        for file in repo().records.files
        for found in file.readings
        if isinstance(found, PanelReading)
    }
    for sheet, record in UNSIGNED.items():
        assert record not in signed, sheet
        assert (panel[record].reading, panel[record].grade) == ("0", Grade.PROVEN), sheet


def with_null_readings(snapshot: RepoSnapshot, ids: frozenset[str]) -> RepoSnapshot:
    nulls = {
        found.id: ReviewedReading(
            found.id,
            found.doc_sha256,
            found.table,
            found.page,
            found.box,
            SourceKind.OCR,
            found.seen,
            None,
            "The null reading this cell held before the owner signed it.",
        )
        for _, found in signed_records().values()
        if found.id in ids
    }
    files = tuple(
        replace(file, readings=tuple(nulls.get(reading.id, reading) for reading in file.readings))
        for file in snapshot.records.files
    )
    return replace(snapshot, records=RepoRecords(files))


def values_signed() -> dict[str, str]:
    later = {cell.record_id: cell.reading for cell in o3_cells().values()}
    return {record: read for _, record, _, read in SIGNED} | later


def repo_with_null_readings() -> RepoSnapshot:
    snapshot = with_null_readings(repo(), frozenset(values_signed()))
    acks = tuple(
        replace(
            file, acknowledgments=tuple(a for a in file.acknowledgments if a.id != VARIANCE_ACK)
        )
        for file in snapshot.acks
    )
    return replace(snapshot, acks=acks)


def words_of(table: str, edition: str) -> Document:
    if table == PERSONAL_SERVICES:
        return held_o3_scans()[edition]
    (run,) = (run for run in SCANS if run.edition == edition)
    pages = tuple(fixture_page(stem(edition, number)) for number in run.o2_pages)
    return Document(versions()[edition].sha256, pages)


def parsed(table: str, edition: str, snapshot: RepoSnapshot) -> ParsedDocument:
    job = ParseJob(versions()[edition].sha256, table, ())
    return run_parse_job(job, words_of(table, edition), parse_context(job, snapshot))


def gated(snapshot: RepoSnapshot) -> dict[tuple[str, str], CheckedEdition]:
    documents = [parsed(table, edition, snapshot) for edition in EDITIONS for table in TABLES]
    return {
        (each.dataset, each.version.edition.id()): each
        for each in check_all(documents, snapshot)
        if each.dataset in TABLES and each.version.edition.id() in EDITIONS
    }


@cache
def signed() -> dict[tuple[str, str], CheckedEdition]:
    return gated(repo())


@cache
def null() -> dict[tuple[str, str], CheckedEdition]:
    return gated(repo_with_null_readings())


def released(checked: Iterable[CheckedEdition]) -> ReleasePlanned:
    datasets = tuple(spec for spec in repo().catalog.datasets if spec.id in TABLES)
    return planned(plan_release(inputs(checked, datasets=datasets, notes=notes(), panel=panel())))


@cache
def signed_release() -> ReleasePlanned:
    return released(signed().values())


@cache
def null_release() -> ReleasePlanned:
    return released(null().values())


def signed_cells(edition: CheckedEdition) -> dict[str, tuple[Table, CellAt, Amount]]:
    found = {}
    for document in edition.parsed:
        for table in document.tables:
            for row in table.rows:
                for column, cell in zip(table.columns, row.cells, strict=True):
                    if isinstance(cell, Amount) and cell.review_id in SHEET:
                        at = (table.id, row.key, column.name)
                        found[SHEET[cell.review_id]] = (table, at, cell)
    return found


def reads(result: Result, at: CellAt) -> str | None:
    if (result.total.table, result.total.row, result.total.column) == at:
        return "total"
    if at in {(part.table, part.row, part.column) for part in result.parts}:
        return "part"
    return None


def results_of(edition: CheckedEdition, at: CellAt) -> set[str]:
    found = set()
    for r in edition.report.results:
        if (role := reads(r, at)) is not None:
            key, residual = r.key, str(r.residual).lower()
            held = (
                key.check_id,
                key.row,
                key.column,
                role,
                r.severity,
                r.outcome,
                residual,
                r.bound,
            )
            found.add("/".join(str(each) for each in held))
    return found


@pytest.mark.enable_socket
def test_each_signed_cell_is_read_by_the_results_of_the_plan() -> None:
    seen = {}
    for edition in signed().values():
        for sheet, (_, at, _) in signed_cells(edition).items():
            seen[sheet] = results_of(edition, at)
    assert seen == {
        sheet: {f"{result}/0" for result in results} for sheet, results in READS.items()
    }


@pytest.mark.enable_socket
def test_no_check_that_reads_a_signed_cell_has_a_tolerance() -> None:
    bounds = {
        result.bound
        for edition in signed().values()
        for _, at, _ in signed_cells(edition).values()
        for result in edition.report.results
        if reads(result, at) is not None
    }
    assert bounds == {Decimal(0)}


def checks_of(edition: CheckedEdition) -> tuple[CheckSet, ...]:
    period = edition.version.edition.period
    return (
        *(
            check_set
            for document in edition.parsed
            for check_set in checks_for_document(entry(document.table), document.tables, period)
        ),
        *cross_checks_for(edition.parsed),
    )


def with_cell(table: Table, at: CellAt, cell: Amount) -> Table:
    index = [column.name for column in table.columns].index(at[2])
    rows = tuple(
        replace(row, cells=(*row.cells[:index], cell, *row.cells[index + 1 :]))
        if row.key == at[1]
        else row
        for row in table.rows
    )
    return replace(table, rows=rows)


@pytest.mark.enable_socket
def test_each_signed_cell_that_changes_a_digit_has_an_exact_pass() -> None:
    changed = set()
    for edition in signed().values():
        tables = tuple(table for document in edition.parsed for table in document.tables)
        for sheet, (table, at, cell) in signed_cells(edition).items():
            if sheet in READINGS or correction_keeps_digits(cell):
                continue
            changed.add(sheet)
            exact = [
                r.key
                for r in edition.report.results
                if reads(r, at) is not None
                and (r.severity, r.outcome, r.bound) == (Severity.BLOCK, Outcome.PASS, 0)
            ]
            assert exact, sheet
            seen = seen_value(cell)
            if sheet not in READ_AS_NUMBER:
                assert seen is None, sheet
                continue
            assert seen is not None, sheet
            swapped = tuple(
                with_cell(each, at, replace(cell, printed=seen)) if each is table else each
                for each in tables
            )
            outcomes = {r.key: r.outcome for r in run_checks(swapped, checks_of(edition)).results}
            assert Outcome.FAIL in {outcomes[key] for key in exact}, sheet
    assert changed == CHANGES_A_DIGIT


@pytest.mark.enable_socket
def test_the_variance_total_of_fy2009_q2_is_one_off_as_its_target_total_is() -> None:
    edition = signed()[(OBLIGATIONS, FY2009_Q2)]
    _, at, cell = signed_cells(edition)["P04"]
    assert cell.printed == 0

    def result(check: str, row: str, column: str) -> Result:
        (found,) = (
            r
            for r in edition.report.results
            if (r.key.check_id, str(r.key.row), r.key.column) == (check, row, column)
        )
        return found

    variance = result("departments_add_up", "line=total_general_fund", "ytd_variance")
    target = result("departments_add_up", "line=total_general_fund", "ytd_target")
    assert (variance.outcome, variance.residual) == (Outcome.FAIL, -1)
    assert (target.outcome, target.residual) == (Outcome.FAIL, -1)
    assert reads(variance, at) == "part"
    row_check = result("ytd_variance", "line=total_general_fund", "ytd_variance")
    actual = result("departments_add_up", "line=total_general_fund", "ytd_actual")
    assert (row_check.outcome, actual.outcome) == (Outcome.PASS, Outcome.PASS)
    covered = {failure.key: ack for failure, ack in edition.gate.covered}
    assert covered[variance.key] == VARIANCE_ACK
    assert covered[target.key] == TARGET_ACK
    assert edition.gate.passed


@pytest.mark.enable_socket
def test_the_gates_of_the_twelve_editions_pass_with_the_signed_cells() -> None:
    gates = signed()
    assert len(gates) == 24
    for gate, checked in gates.items():
        assert "unproven_correction" not in {f.code for f in checked.gate.findings}, gate
        assert checked.gate.passed is (gate != (OBLIGATIONS, FY2008_Q1)), gate
    stopped = gates[(OBLIGATIONS, FY2008_Q1)].gate
    assert stopped.blocking == ()
    stops = sorted((f.code, f.subject, f.message) for f in stopped.findings)
    assert stops == sorted(FY2008_Q1_O2_STOPS)


def rows_files(release: ReleasePlanned) -> tuple[tuple[ReleaseRow, ...], ...]:
    return (
        (*parquet_rows(release, OBLIGATIONS), *parquet_rows(release, PERSONAL_SERVICES)),
        (
            *decode_csv(blob(release, f"{OBLIGATIONS}.csv")),
            *decode_csv(blob(release, f"{PERSONAL_SERVICES}.csv")),
        ),
    )


def signed_rows(rows: Iterable[ReleaseRow]) -> dict[str, ReleaseRow]:
    found: dict[str, ReleaseRow] = {}
    for row in rows:
        if row.review_id in SHEET:
            assert SHEET[row.review_id] not in found, row.review_id
            found[SHEET[row.review_id]] = row
    return found


@pytest.mark.enable_socket
def test_the_rows_of_the_signed_cells_carry_their_value_and_their_record() -> None:
    for rows in rows_files(signed_release()):
        found = signed_rows(rows)
        assert sorted(found) == sorted(SHEET.values())
        for sheet, record, seen, read in SIGNED:
            row = found[sheet]
            reading = Reading.REVIEWED if sheet in READINGS else Reading.CORRECTED
            held = (row.value, row.printed, row.review_id, row.reading)
            assert held == (value_of(read), seen, record, reading), sheet


@pytest.mark.enable_socket
def test_the_rows_of_the_signed_cells_carry_their_proof() -> None:
    for rows in rows_files(signed_release()):
        assert {sheet: row.proof for sheet, row in signed_rows(rows).items()} == PROOFS


@pytest.mark.enable_socket
def test_the_signed_records_change_88_values_and_no_other() -> None:
    signed_as = values_signed()
    assert len(signed_as) == 88
    counts = [
        {dataset.id: dataset.rows for dataset in manifest_of(release).datasets}
        for release in (null_release(), signed_release())
    ]
    assert counts[0] == counts[1]
    files = zip(rows_files(null_release()), rows_files(signed_release()), strict=True)
    for before, after in files:
        assert len(before) == len(after) == sum(counts[1].values())
        diff = diff_rows(before, after)
        assert (diff.added, diff.removed, diff.entity_changed, diff.key_changed) == ((),) * 4
        keys = {key_of(row): row.review_id for row in after if row.review_id in signed_as}
        assert sorted(keys[change.key] for change in diff.value_changed) == sorted(signed_as)
        for change in diff.value_changed:
            assert change.before is not None, change.key
            assert change.after is not None, change.key
            values = (change.before.value, change.after.value)
            assert values == (None, value_of(signed_as[keys[change.key]])), change.key


@pytest.mark.enable_socket
def test_the_two_tables_keep_their_rows() -> None:
    o2 = tuple(each for each in fixture_checked() if each.dataset == OBLIGATIONS)
    release = released((*o2, *held_o3_checked()))
    rows = {dataset.id: dataset.rows for dataset in manifest_of(release).datasets}
    assert rows == {OBLIGATIONS: 59874, PERSONAL_SERVICES: 157949}


@pytest.mark.enable_socket
def test_the_notes_of_the_two_tables_count_their_corrected_rows() -> None:
    held = {dataset.id: dataset.notes for dataset in manifest_of(signed_release()).datasets}
    for dataset, count in ((OBLIGATIONS, 10), (PERSONAL_SERVICES, 45)):
        corrected = [note for note in held[dataset] if note.startswith(CORRECTED_NOTE)]
        assert corrected == [f"{CORRECTED_NOTE}: {count}."], dataset

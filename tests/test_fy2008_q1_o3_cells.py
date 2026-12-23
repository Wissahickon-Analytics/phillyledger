import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

from tests.test_qcmr_names import PERSONAL_SERVICES
from tests.test_signed_cells import O3_CELLS, SHEET, o3_cells, signed_records

REPO = Path(__file__).parents[1]
RECORDS = REPO / "packages/datadesk/src/datadesk/data/records/qcmr/qcmr_2007_09_30.toml"
CELLS_SHA256 = "2cceef7b999815953bc07b3017943fdfccdaa9e65a9c257b6409fe2517c82279"
ROWS = REPO / "docs/evidence/signed/fy2008_q1_o3_rows.tsv"
ROWS_SHA256 = "437450cc2a4518e2a551b0a2511d1e5704e6542ec5149ac5c624bb32627a43b1"
DOC_SHA256 = "7b7bae79629090785261508bdbb8fc931e6b78da077d63595a18606b1b6ba6a2"
# The page and the box of each null reading of the 45 at c199a82.
PLACES = {
    "F001": (25, (299.75, 420.5, 316.03, 426.8)),
    "F002": (25, (491.58, 467.71, 520.82, 474.59)),
    "F003": (25, (545.03, 468.37, 574.18, 474.96)),
    "F004": (25, (596.84, 468.58, 625.4, 475.14)),
    "F005": (25, (194.1, 479.49, 210.87, 485.86)),
    "F006": (25, (244.03, 479.26, 263.23, 485.77)),
    "F007": (26, (289.3, 234.22, 318.48, 240.76)),
    "F008": (26, (289.9, 246.07, 318.69, 252.33)),
    "F009": (26, (180.69, 292.7, 212.7, 299.1)),
    "F010": (26, (310.84, 363.59, 318.38, 369.18)),
    "F011": (26, (201.01, 541.92, 211.91, 547.43)),
    "F012": (27, (287.17, 169.66, 315.53, 176.19)),
    "F013": (27, (240.15, 181.31, 263.13, 187.8)),
    "F014": (27, (662.88, 416.53, 685.65, 423.0)),
    "F015": (27, (490.0, 463.25, 522.44, 469.75)),
    "F016": (27, (240.57, 474.62, 263.85, 481.06)),
    "F017": (27, (181.74, 521.73, 210.54, 528.22)),
    "F018": (27, (397.98, 521.77, 421.37, 528.08)),
    "F019": (27, (445.54, 521.66, 468.38, 527.85)),
    "F020": (28, (233.82, 176.72, 262.08, 183.0)),
    "F021": (28, (291.32, 246.75, 315.19, 253.11)),
    "F022": (28, (595.0, 413.2, 627.37, 419.59)),
    "F023": (28, (239.09, 424.59, 262.05, 430.92)),
    "F024": (29, (387.94, 439.6, 420.01, 445.92)),
    "F025": (29, (180.53, 451.56, 209.68, 458.08)),
    "F026": (30, (243.33, 187.4, 262.72, 193.55)),
    "F027": (31, (721.04, 298.32, 744.88, 305.11)),
    "F028": (31, (291.88, 308.34, 314.67, 314.68)),
    "F029": (31, (710.82, 544.72, 743.1, 551.35)),
    "F030": (32, (303.45, 222.16, 314.65, 227.52)),
    "F031": (32, (176.3, 233.65, 207.65, 239.95)),
    "F032": (33, (180.36, 233.59, 208.75, 239.79)),
    "F033": (33, (180.99, 350.16, 209.61, 356.63)),
    "F034": (33, (233.76, 350.05, 262.83, 356.57)),
    "F035": (33, (287.54, 361.85, 315.98, 368.33)),
    "F036": (34, (177.37, 257.0, 205.35, 263.22)),
    "F037": (34, (282.6, 257.51, 310.69, 263.83)),
    "F038": (34, (487.74, 387.77, 516.45, 393.84)),
    "F039": (34, (593.36, 387.7, 621.83, 393.84)),
    "F040": (35, (173.57, 354.43, 205.58, 360.96)),
    "F041": (35, (278.66, 354.44, 310.47, 360.9)),
    "F042": (35, (275.58, 496.21, 311.25, 502.78)),
    "P40": (31, (286.63, 296.51, 315.01, 303.19)),
    "P41": (31, (283.92, 543.99, 315.14, 550.45)),
    "P48": (35, (282.25, 366.29, 311.23, 372.78)),
}
# The sha256 of the records file at c199a82 less the 45 and less the reasons of the six.
REST = "cbe908d8b04d9bf9e16da595d4febbe393eb85209ffadbe443ad18873b2316db"
# The six reasons at c199a82 that say a sum misses an operand which the 45 give.
REASONS = {
    "P17": (
        "The crop shows (1,469,465), its tens digit a 6, where Textract read (1,469,455). As "
        "(1,469,465), the check projection_vs_target of "
        "metric=overtime|section=phl_dept_police in projection_vs_target passes. The check "
        "departments_add_up of line=total_general_fund|metric=overtime in projection_vs_target "
        'misses an operand and proves nothing. Asked on December 21, 2026 "Do you sign off on '
        'the 43 corrections, with the 5 left blank?", the owner answered "Yes, sign off on the '
        '43" (docs/plans/signed-scan-cells.md).'
    ),
    "P20": (
        "The crop shows 13,002,458, both separators commas with tails, where Textract read "
        "13.002.458. As 13,002,458, the check projection_vs_adopted of "
        "metric=class_100|section=phl_dept_revenue in projection_vs_adopted passes. The check "
        "departments_add_up of line=total_general_fund|metric=class_100 in adopted misses an "
        'operand and proves nothing. Asked on December 21, 2026 "Do you sign off on the 43 '
        'corrections, with the 5 left blank?", the owner answered "Yes, sign off on the 43" '
        "(docs/plans/signed-scan-cells.md)."
    ),
    "P21": (
        "The crop shows 657,688, its separator a comma with a short tail, where Textract read "
        "657.688. As 657,688, the check projection_vs_adopted of "
        "line=street_lighting|metric=class_100|section=phl_dept_streets in "
        "projection_vs_adopted passes. The check parent_is_sub_blocks of "
        "metric=class_100|section=phl_dept_streets in adopted at WARN misses an operand and "
        'proves nothing. Asked on December 21, 2026 "Do you sign off on the 43 corrections, '
        'with the 5 left blank?", the owner answered "Yes, sign off on the 43" '
        "(docs/plans/signed-scan-cells.md)."
    ),
    "P39": (
        "The crop shows 1,061.797 as drawn: its second separator shows no tail, in a column "
        "that prints whole numbers, where Textract read 1,061,797. As 1,061,797, the check "
        "parent_is_sub_blocks of metric=class_100|section=phl_dept_first_judicial_district in "
        "ytd_target at WARN passes. The check ytd_variance of "
        "line=traffic_court|metric=class_100|section=phl_dept_first_judicial_district in "
        'ytd_variance misses an operand and proves nothing. Asked on December 21, 2026 "Do you '
        'sign off on the 43 corrections, with the 5 left blank?", the owner answered "Yes, '
        'sign off on the 43" (docs/plans/signed-scan-cells.md).'
    ),
    "P45": (
        "The crop shows a 0, a heavy oval whose left side ink makes straight, where Textract "
        "read a D. As 0, no check that reads it passes. The check departments_add_up of "
        "line=total_general_fund|metric=overtime in actual_fy1 misses an operand and proves "
        'nothing. Asked on December 21, 2026 "Do you sign off on the 43 corrections, with the '
        '5 left blank?", the owner answered "Yes, sign off on the 43" '
        "(docs/plans/signed-scan-cells.md)."
    ),
    "P46": (
        "The crop shows 12,037,221, both separators commas with short tails, where Textract "
        "read 12.037.221. As 12,037,221, no check that reads it passes. The check "
        "departments_add_up of line=total_general_fund|metric=class_100 in actual_fy2 misses "
        'an operand and proves nothing. Asked on December 21, 2026 "Do you sign off on the 43 '
        'corrections, with the 5 left blank?", the owner answered "Yes, sign off on the 43" '
        "(docs/plans/signed-scan-cells.md)."
    ),
}


def test_the_signed_list_is_the_one_the_plan_reviewed() -> None:
    assert sha256(O3_CELLS.read_bytes()).hexdigest() == CELLS_SHA256
    assert len(o3_cells()) == 45
    assert Counter(cell.record for cell in o3_cells().values()) == {"reading": 29, "correction": 16}
    assert Counter(cell.ink for cell in o3_cells().values()) == {"read": 7, "unsettled": 38}
    assert sha256(ROWS.read_bytes()).hexdigest() == ROWS_SHA256
    _, *lines = ROWS.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1195
    assert len({tuple(line.split("\t")[:2]) for line in lines}) == 743


def test_each_signed_record_stands_where_its_null_reading_stood() -> None:
    records = signed_records()
    assert sorted(PLACES) == sorted(o3_cells())
    for sheet, cell in o3_cells().items():
        file, found = records[cell.record_id]
        box = (found.box.x0, found.box.top, found.box.x1, found.box.bottom)
        assert (found.page, box) == PLACES[sheet], sheet
        assert (file, found.doc_sha256, found.table) == (
            RECORDS.stem,
            DOC_SHA256,
            PERSONAL_SERVICES,
        ), sheet


def id_of(block: str) -> str | None:
    found = re.search(r'^id = "(.*)"$', block, re.MULTILINE)
    return found[1] if found else None


def test_the_rest_of_the_records_file_is_as_it_was() -> None:
    signed = {cell.record_id for cell in o3_cells().values()}
    rest = []
    for block in RECORDS.read_text(encoding="utf-8").split("\n\n"):
        record = id_of(block)
        if record in signed:
            continue
        lines = block.split("\n")
        if SHEET.get(record or "") in REASONS:
            lines = [line for line in lines if not line.startswith("reason = ")]
        rest.append("\n".join(lines))
    assert sha256("\n\n".join(rest).encode()).hexdigest() == REST


def test_the_six_earlier_reasons_are_the_ones_of_december_21() -> None:
    sheets = {
        SHEET[record]: found.reason
        for record, (_, found) in signed_records().items()
        if record in SHEET
    }
    assert {sheet: sheets[sheet] for sheet in REASONS} == REASONS

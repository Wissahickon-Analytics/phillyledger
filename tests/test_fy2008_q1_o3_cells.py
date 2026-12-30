import re
from collections import Counter
from collections.abc import Callable, Iterable
from csv import DictReader
from dataclasses import fields, replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from pathlib import Path

import pytest
from packages.datadesk.tests.core.test_release_plan import blob, inputs, parquet_rows, planned
from tests.test_fy2008_cash_cells import (
    CellAt,
    amounts,
    cells_read,
    result_of,
    rows_by_record,
    tables_of,
)
from tests.test_held_reports import held_o3_scans
from tests.test_positions_release_plan import NULL_NOTE, manifest_of
from tests.test_qcmr_names import FY2008_Q1, PERSONAL_SERVICES, notes, repo
from tests.test_qcmr_personal_services import BY_EDITION, document
from tests.test_registry_data import versions
from tests.test_signed_cells import (
    O3_CELLS,
    SHEET,
    O3Cell,
    checks_of,
    o3_cells,
    reads,
    signed_records,
    value_of,
    with_cell,
    with_null_readings,
)

from checkedtables.cells import Reading
from checkedtables.checks.engine import Operand, Outcome, Result, run_checks
from checkedtables.kinds import SourceKind
from checkedtables.records import (
    CorrectedReading,
    ReviewedReading,
    correction_keeps_digits,
    seen_value,
)
from checkedtables.table import Severity
from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.release.diff import diff_rows, key_of
from datadesk.core.release.encode import decode_csv
from datadesk.core.release.plan import ReleasePlanned, plan_release
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import ReleaseRow

REPO = Path(__file__).parents[1]
RECORDS = REPO / "packages/datadesk/src/datadesk/data/records/qcmr/qcmr_2007_09_30.toml"
CELLS_SHA256 = "2cceef7b999815953bc07b3017943fdfccdaa9e65a9c257b6409fe2517c82279"
ROWS = REPO / "docs/evidence/signed/fy2008_q1_o3_rows.tsv"
ROWS_SHA256 = "437450cc2a4518e2a551b0a2511d1e5704e6542ec5149ac5c624bb32627a43b1"
DOC_SHA256 = "7b7bae79629090785261508bdbb8fc931e6b78da077d63595a18606b1b6ba6a2"
# The cell reads `.0` or `,0`, and decision 68 lets its null reading stand.
BLANK_OF_MARCH_2007 = (
    "qcmr_2007_03_31_o3_l_and_i_zoning_board_of_adjustment_class_100_projection_vs_target"
)
# The page and the box of each null reading of the 45 at f09d0e1.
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
QUESTION = "Do you sign off on the 45 cells as Astra decided them?"
ANSWER = "Yes, sign off on the 45"
SIGNED_ON = date(2026, 12, 22)
KEEPS_EVERY_DIGIT = {"F017", "F024", "F025", "F039"}
CHANGES_A_DIGIT = {
    "F003",
    "F004",
    "F013",
    "F014",
    "F015",
    "F022",
    "F027",
    "F029",
    "F030",
    "F037",
    "F040",
    "F041",
}
# The sha of the diff that the 45 make, from fact 7 of docs/plans/fy2008-q1-o3-cells.md.
DIFF_SHA256 = "c36ad48d4d5ae195deeb9f817af82880695022f577f89804c9fea8afb8c31412"
# The sha256 of the records file less the 45 and less the reasons of the six: its text at f09d0e1
# with the three `[[panel]]` records and A015's new reason of docs/plans/panel-readings.md in, and
# the six label notes and 50 null readings of docs/plans/fy2008-q1-o2.md.
REST = "1a75cdd45ca49a6b62bc48e57fbb6aaf5c6a81fcba669e331c5eb5a19ca964ec"
# The six reasons at f09d0e1 that say a sum misses an operand which the 45 give.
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
TOTAL = "line=total_general_fund"
SUMS = {
    "P17": ("departments_add_up", f"{TOTAL}|metric=overtime in projection_vs_target", ""),
    "P20": ("departments_add_up", f"{TOTAL}|metric=class_100 in adopted", ""),
    "P21": (
        "parent_is_sub_blocks",
        "metric=class_100|section=phl_dept_streets in adopted",
        " at WARN",
    ),
    "P39": (
        "ytd_variance",
        "line=traffic_court|metric=class_100|section=phl_dept_first_judicial_district in "
        "ytd_variance",
        "",
    ),
    "P45": ("departments_add_up", f"{TOTAL}|metric=overtime in actual_fy1", ""),
    "P46": ("departments_add_up", f"{TOTAL}|metric=class_100 in actual_fy2", ""),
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


def test_the_six_earlier_reasons_change_by_the_sentences_of_shape_3() -> None:
    records = {SHEET[key]: found for key, (_, found) in signed_records().items() if key in SHEET}
    assert sorted(SUMS) == sorted(REASONS)
    for sheet, (check, place, at_warn) in SUMS.items():
        cut = [f"The check {check} of {place}{at_warn} misses an operand and proves nothing. "]
        if sheet in {"P45", "P46"}:
            cut.append(f"As {records[sheet].reading}, no check that reads it passes. ")
        expected = REASONS[sheet]
        for sentence in cut:
            assert expected.count(sentence) == 1, sheet
            expected = expected.replace(sentence, "")
        assert records[sheet].reason == (
            f"{expected} With the 45 cells the owner signed on December 22, 2026 in, the check "
            f"{check} of {place}{at_warn} passes (docs/plans/fy2008-q1-o3-cells.md)."
        ), sheet


def test_the_signed_cells_are_the_owner_s_45() -> None:
    records = signed_records()
    for sheet, cell in o3_cells().items():
        _, found = records[cell.record_id]
        assert (found.seen, found.reading) == (cell.seen, cell.reading), sheet
        if cell.record == "reading":
            assert isinstance(found, ReviewedReading), sheet
            assert found.source is SourceKind.OCR, sheet
        else:
            assert isinstance(found, CorrectedReading), sheet
            assert (found.read_by, found.read_on) == ("owner", SIGNED_ON), sheet


def test_no_reading_of_table_o3_is_null_but_the_one_of_march_2007() -> None:
    readings = [reading for file in repo().records.files for reading in file.readings]
    of_o3 = [reading for reading in readings if reading.table == PERSONAL_SERVICES]
    assert of_o3
    assert [reading.id for reading in of_o3 if reading.reading is None] == [BLANK_OF_MARCH_2007]


def fixture_words() -> Document:
    return document(BY_EDITION[FY2008_Q1])


def scan_words() -> Document:
    return held_o3_scans()[FY2008_Q1]


@cache
def edition(words: Callable[[], Document], nulls: frozenset[str]) -> CheckedEdition:
    snapshot = with_null_readings(repo(), nulls)
    job = ParseJob(versions()[FY2008_Q1].sha256, PERSONAL_SERVICES, ())
    parsed = run_parse_job(job, words(), parse_context(job, snapshot))
    (found,) = (
        each
        for each in check_all([parsed], snapshot)
        if (each.dataset, each.version.edition.id()) == (PERSONAL_SERVICES, FY2008_Q1)
    )
    return found


@cache
def release(words: Callable[[], Document], nulls: frozenset[str]) -> ReleasePlanned:
    datasets = (repo().catalog.dataset(PERSONAL_SERVICES),)
    checked = (edition(words, nulls),)
    return planned(plan_release(inputs(checked, datasets=datasets, notes=notes())))


AS_BUILT: frozenset[str] = frozenset()
THE_45 = frozenset(cell.record_id for cell in o3_cells().values())


def place_of(cell: O3Cell) -> CellAt:
    (place,) = (
        place
        for place, held in amounts(edition(fixture_words, AS_BUILT)).items()
        if held.review_id == cell.record_id
    )
    assert (str(place[1]), place[2]) == (cell.row_key, cell.column), cell.sheet
    return place


def results_that_read(cell: O3Cell) -> list[Result]:
    place = place_of(cell)
    results = edition(fixture_words, AS_BUILT).report.results
    return sorted(
        (result for result in results if reads(result, place)),
        key=lambda result: (result.key.check_id, str(result.key.row), str(result.key.column)),
    )


SENTENCES = {
    "read": r"Textract read (\S+)\.",
    "passes": r"As (\S+), the check (\S+) of (\S+) in (\S+?)( at WARN|) passes\.",
    "fails": r"With (\S+) it is (\S+) off and fails\.",
    "keeps": r"The reading keeps every digit Textract read\.",
    "asked": r'Asked on December 22, 2026 "(.+?)", the owner answered "(.+?)" '
    r"\(docs/plans/fy2008-q1-o3-cells\.md\)\.",
}


def taken_apart(reason: str) -> list[tuple[str, ...]]:
    told: list[tuple[str, ...]] = []
    rest = reason
    while rest:
        for kind, sentence in SENTENCES.items():
            if found := re.match(rf"{sentence}(?: (?=.)|\Z)", rest):
                told.append((kind, *found.groups()))
                rest = rest[found.end() :]
                break
        else:
            return [*told, ("left over", rest)]
    return told


def sources_of(cell: O3Cell) -> list[tuple[str, ...]]:
    told: list[tuple[str, ...]] = [("read", cell.seen)]
    for result in results_that_read(cell):
        if result.outcome is not Outcome.PASS:
            continue
        place = (result.key.check_id, str(result.key.row), str(result.key.column))
        at_warn = " at WARN" if result.severity is Severity.WARN else ""
        told.append(("passes", cell.reading, *place, at_warn))
        if cell.sheet in CHANGES_A_DIGIT and place == cell.proof():
            told.append(("fails", cell.seen, f"{abs(int(cell.residual_seen)):,}"))
    if cell.sheet in KEEPS_EVERY_DIGIT:
        told.append(("keeps",))
    return [*told, ("asked", QUESTION, ANSWER)]


def test_each_reason_says_what_the_list_and_the_results_give() -> None:
    records = signed_records()
    for sheet, cell in o3_cells().items():
        assert taken_apart(records[cell.record_id][1].reason) == sources_of(cell), sheet


def test_a_false_reason_is_refused() -> None:
    cell = o3_cells()["F015"]
    reason = signed_records()[cell.record_id][1].reason
    assert taken_apart(reason) == sources_of(cell)
    last = f"As {cell.reading}, the check projection_vs_adopted of {cell.row_key} in "
    for name, true, false in (
        ("seen after As", f"As {cell.reading}, the check d", f"As {cell.seen}, the check d"),
        ("a result left out", f"{last}projection_vs_adopted passes. ", ""),
        ("an added sentence", " Asked on ", " Three later reports print it. Asked on "),
        ("a wrong residual", " it is 2,000,000 off", " it is 200,000 off"),
        ("at WARN left out", " at WARN passes.", " passes."),
    ):
        assert reason.count(true) == 1, name
        assert taken_apart(reason.replace(true, false)) != sources_of(cell), name


def test_each_correction_is_proven_by_the_sum_the_list_names() -> None:
    checked = edition(fixture_words, AS_BUILT)
    held = amounts(checked)
    corrected = {place for place, cell in held.items() if cell.reading is Reading.CORRECTED}
    need_a_sum = {place for place in corrected if not correction_keeps_digits(held[place])}
    signed = {place_of(cell): cell for cell in o3_cells().values() if cell.record == "correction"}
    assert {signed[place].sheet for place in need_a_sum & signed.keys()} == CHANGES_A_DIGIT
    assert {signed[place].sheet for place in signed.keys() - need_a_sum} == KEEPS_EVERY_DIGIT
    for sheet in CHANGES_A_DIGIT:
        cell = o3_cells()[sheet]
        place = place_of(cell)
        result = result_of(checked.report.results, *cell.proof())
        assert (result.outcome, result.severity) == (Outcome.PASS, Severity.BLOCK), sheet
        assert (result.residual, result.bound) == (0, 0), sheet
        assert set(cells_read(result)) & need_a_sum == {place}, sheet
        seen = seen_value(held[place])
        assert seen is not None, sheet
        swapped = tuple(
            with_cell(table, place, replace(held[place], printed=seen))
            for table in tables_of(checked)
        )
        failed = result_of(run_checks(swapped, checks_of(checked)).results, *cell.proof())
        assert failed.outcome is Outcome.FAIL, sheet
        assert failed.residual == Decimal(cell.residual_seen), sheet


def test_no_correction_of_table_o3_of_fy2008_q1_is_unproven() -> None:
    checked = edition(fixture_words, AS_BUILT)
    readings = Counter(cell.reading for cell in amounts(checked).values())
    assert readings[Reading.CORRECTED] == 31
    assert "unproven_correction" not in {finding.code for finding in checked.gate.findings}


def test_the_gate_of_table_o3_of_fy2008_q1_passes_with_the_45() -> None:
    checked = edition(fixture_words, AS_BUILT)
    assert checked.gate.passed
    assert (checked.report.findings, checked.gate.findings) == ((), ())
    assert len(checked.report.results) == 822
    streets = "metric=overtime|section=phl_dept_streets"
    column = "projection_vs_target"
    assert {
        (r.key.check_id, str(r.key.row), r.key.column, r.severity, r.outcome, r.residual)
        for r in checked.report.results
        if r.outcome is not Outcome.PASS
    } == {
        (column, f"line=general_support|{streets}", column, Severity.BLOCK, Outcome.FAIL, 145_817),
        ("parent_is_sub_blocks", streets, column, Severity.WARN, Outcome.FAIL, -145_817),
    }
    ((covered, _),) = checked.gate.covered
    assert (covered.key.check_id, covered.residual) == (column, 145_817)


def test_every_sum_that_reads_a_signed_cell_passes_exactly() -> None:
    warned = set()
    for sheet, cell in o3_cells().items():
        results = results_that_read(cell)
        assert {(r.outcome, r.residual, r.bound) for r in results} == {(Outcome.PASS, 0, 0)}, sheet
        if {r.severity for r in results} == {Severity.WARN}:
            warned.add(sheet)
    assert warned == {"F017", "F020", "F021", "F025", "F032"}


def test_the_45_let_38_sums_run_and_change_no_other_result() -> None:
    states = [edition(fixture_words, nulls).report.results for nulls in (THE_45, AS_BUILT)]
    for results in states:
        assert (len(results), len({result.key for result in results})) == (822, 822)
    before, after = ({result.key: result for result in results} for results in states)
    assert before.keys() == after.keys()
    moved = [key for key in after if before[key] != after[key]]
    assert (len(after), len(after) - len(moved)) == (822, 784)
    assert Counter(key.check_id for key in moved) == {
        "departments_add_up": 13,
        "parent_is_sub_blocks": 13,
        "projection_vs_adopted": 5,
        "projection_vs_target": 5,
        "ytd_variance": 2,
    }
    signed = {place_of(cell) for cell in o3_cells().values()}

    def place(operand: Operand) -> tuple[CellAt, int]:
        return (operand.table, operand.row, operand.column), operand.page

    for key in moved:
        old, new = before[key], after[key]
        assert (old.outcome, new.outcome) == (Outcome.MISSING_OPERAND, Outcome.PASS), key
        assert (old.severity, old.bound) == (new.severity, new.bound), key
        for was, now in zip((old.total, *old.parts), (new.total, *new.parts), strict=True):
            assert place(was) == place(now), key
            assert was == now or place(now)[0] in signed, key


@pytest.mark.parametrize(("null", "unproven"), [("P40", "F041"), ("P41", "F037"), ("P48", "F037")])
def test_a_cell_of_batch_1_put_back_as_null_leaves_a_correction_unproven(
    null: str, unproven: str
) -> None:
    gate = edition(fixture_words, frozenset({o3_cells()[null].record_id})).gate
    assert not gate.passed
    assert gate.blocking == ()
    subject = f"{DOC_SHA256[:8]}:correction:{o3_cells()[unproven].record_id}"
    assert [(f.code, f.subject) for f in gate.findings] == [("unproven_correction", subject)]


ReleaseRows = tuple[ReleaseRow, ...]
Line = tuple[str, str, str, str | Decimal | None, str | Decimal | None]


def rows_files(planned_release: ReleasePlanned) -> tuple[ReleaseRows, ReleaseRows]:
    return (
        parquet_rows(planned_release, PERSONAL_SERVICES),
        decode_csv(blob(planned_release, f"{PERSONAL_SERVICES}.csv")),
    )


def lines_of_the_list() -> set[Line]:
    def read(field: str, text: str) -> str | Decimal | None:
        if field != "value":
            return text
        return Decimal(text) if text else None

    lines = DictReader(ROWS.read_text(encoding="utf-8").splitlines(), delimiter="\t")
    return {
        (
            line["row_key"],
            line["column"],
            line["field"],
            read(line["field"], line["before"]),
            read(line["field"], line["after"]),
        )
        for line in lines
    }


def lines_that_differ(before: Iterable[ReleaseRow], after: Iterable[ReleaseRow]) -> set[Line]:
    def told(field: str, value: object) -> str | Decimal | None:
        if isinstance(value, Decimal) or (field == "value" and value is None):
            return value
        return "" if value is None else str(value)

    old, new = ({key_of(row): row for row in rows} for rows in (before, after))
    assert old.keys() == new.keys()
    return {
        (key.row_key, key.column, name, told(name, was), told(name, now))
        for key in old
        for name in (field.name for field in fields(ReleaseRow))
        if (was := getattr(old[key], name)) != (now := getattr(new[key], name))
    }


def assert_the_rows_change_as_the_list_says(words: Callable[[], Document]) -> None:
    signed = {(c.row_key, c.column): value_of(c.reading) for c in o3_cells().values()}
    states = (rows_files(release(words, nulls)) for nulls in (THE_45, AS_BUILT))
    for before, after in zip(*states, strict=True):
        assert {(row.dataset, row.edition_id) for row in after} == {(PERSONAL_SERVICES, FY2008_Q1)}
        assert len(before) == len(after) == 2409
        assert lines_that_differ(before, after) == lines_of_the_list()
        diff = diff_rows(before, after)
        assert (diff.added, diff.removed, diff.entity_changed, diff.key_changed) == ((),) * 4
        assert diff.sha == DIFF_SHA256
        values = {}
        for change in diff.value_changed:
            assert change.before is not None, change.key
            assert change.after is not None, change.key
            place = (change.key.row_key, change.key.column)
            values[place] = (change.before.value, change.after.value)
        assert len(diff.value_changed) == 45
        assert values == {place: (None, value) for place, value in signed.items()}


def test_the_rows_change_by_the_lines_of_the_list_and_no_other() -> None:
    assert_the_rows_change_as_the_list_says(fixture_words)


@pytest.mark.enable_socket
def test_the_signed_records_change_45_values_and_no_other() -> None:
    assert_the_rows_change_as_the_list_says(scan_words)


@pytest.mark.enable_socket
def test_the_rows_of_the_signed_cells_carry_their_value_and_their_record() -> None:
    for rows in rows_files(release(scan_words, AS_BUILT)):
        found = rows_by_record(rows)
        for sheet, cell in o3_cells().items():
            row = found[cell.record_id]
            reading = Reading.REVIEWED if cell.record == "reading" else Reading.CORRECTED
            assert (row.row_key, row.column) == (cell.row_key, cell.column), sheet
            assert (row.value, row.printed) == (value_of(cell.reading), cell.seen), sheet
            assert (row.reading, row.proof) == (reading, Proof.ARITHMETIC), sheet


def test_table_o3_has_no_note_on_rows_with_no_value() -> None:
    for nulls, count in ((AS_BUILT, 0), (THE_45, 45)):
        planned_release = release(fixture_words, nulls)
        for rows in rows_files(planned_release):
            assert sum(row.value is None and row.review_id is not None for row in rows) == count
        (dataset,) = manifest_of(planned_release).datasets
        noted = [note for note in dataset.notes if note.startswith(NULL_NOTE)]
        assert noted == ([f"{NULL_NOTE}: {count}."] if count else [])

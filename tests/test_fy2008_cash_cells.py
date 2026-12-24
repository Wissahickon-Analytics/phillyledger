import re
from collections import Counter
from collections.abc import Iterable
from csv import DictReader
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from pathlib import Path

from packages.datadesk.tests.core.test_release_plan import blob, inputs, parquet_rows, planned
from tests.test_positions_release_plan import (
    CORRECTED_NOTE,
    NULL_NOTE,
    UNTESTED_NOTE,
    manifest_of,
)
from tests.test_qcmr_cash import DATASET as QCMR_CASH
from tests.test_qcmr_cash import EXPENSE, SCAN_BY_EDITION, context, job, scan_document
from tests.test_qcmr_names import (
    CASH,
    FY2008_Q1,
    FY2008_Q2,
    OBLIGATIONS,
    PERSONAL_SERVICES,
    cell_lines,
    document_of,
    edition_rows,
    gated,
    glyph_texts,
    notes,
    panel,
    repo,
)
from tests.test_signed_cells import checks_of, reads, signed_records, value_of, with_cell

from checkedtables.cells import Amount, Cell, Reading, Unreadable
from checkedtables.checks.engine import FailureKey, Outcome, Result, run_checks
from checkedtables.kinds import Grade, SourceKind
from checkedtables.records import (
    CellReading,
    CorrectedReading,
    PanelReading,
    ReviewedReading,
    UntestedReading,
    correction_keeps_digits,
    seen_value,
)
from checkedtables.table import RowKey, Severity, Table, TableId
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import Parsed, RepoSnapshot
from datadesk.core.parse_plan import run_parse_job
from datadesk.core.records import RepoRecords
from datadesk.core.release.encode import decode_csv
from datadesk.core.release.plan import ReleasePlanned, plan_release
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.tables.catalog import entry

REPO = Path(__file__).parents[1]
RECORDS = REPO / "packages/datadesk/src/datadesk/data/records/qcmr"
CELLS = REPO / "docs/evidence/signed/fy2008_cash_cells.tsv"
FIRST_BATCH = REPO / "docs/evidence/panel/first_batch.tsv"
CELLS_SHA256 = "d47c9661967c3ac41adb6e79518e84de8241b88fde5625bbc0333de912735969"
QUESTION = (
    "Do you sign off on the 169 cells of batch 1, with A009, A063 and A013 left blank and the five "
    "waiting for batch 2?"
)
ANSWER = "Yes, sign off on the 169"
SIGNED_ON = date(2026, 12, 21)
Q1, Q2 = "qcmr_2007_09_30", "qcmr_2007_12_31"
OPEN = {
    "A009": f"{Q1}_cash_revenue_sales_tax_m04",
    "A013": f"{Q1}_cash_revenue_business_income_receipts_tax_m09",
    "A063": f"{Q1}_cash_expense_debt_service_long_term_m10",
}
# No sum can tell his value of A056, A107 and the May cell from the scan's (fact 1 of
# docs/plans/untested-readings.md). The signed list holds the first two as `waits`.
WAITS = {"A056", "A107"}
A056 = f"{Q1}_cash_expense_materials_equipment_m01"
A107 = f"{Q2}_cash_revenue_pica_other_governments_m11"
# The four blind reads of A107's crop: 27.8 by `agent opus` of December 20, 2026
# (docs/evidence/resolved/qcmr_cash_revenue.tsv) and by Astra, and 27.6 twice by Opus 5.6, each
# with the doubt 27.[68] (entry 131 of docs/deviations/step-08.md).
CROP_READS_OF_A107 = (
    "two blind reads of the crop gave 27.8, and two more gave 27.6 with the digit marked as a 6 or "
    "an 8"
)
MAY = f"{Q2}_cash_revenue_locally_generated_non_tax_m11"
UNTESTED = {
    A056: (FY2008_Q1, "5.6", "5.8"),
    A107: (FY2008_Q2, "27.0", "27.6"),
    MAY: (FY2008_Q2, "17.8", "17.6"),
}
ACKNOWLEDGED = {"A112", "A115", "A154"}
# The sha256 of where each null reading of the 167 stood at 69ad904, and of each records file's
# text at 12f0be8 less the 167 and the untested cells. The first file's holds the 45 records and
# the six reasons of docs/plans/fy2008-q1-o3-cells.md too, and the three `[[panel]]` records of
# docs/plans/panel-readings.md. The second's holds the four header notes and the 802 `[[panel]]`
# records of docs/plans/panel-fy2008.md.
PLACES = "cb878532ae8b1c36876467e50edf90d025cbad569ba771bf411536bd61ff7dae"
REST = {
    Q1: "b7ae54b988724e1b03102a06c39488185dd666584d033f3e97edbc71cb09e47e",
    Q2: "83925230dcd23ef6c96e2a8903bb7f71d48f44ad09b269095c2dda664d78489a",
}
MILLIONS = Decimal(1_000_000)
TOTAL_DISBURSEMENTS = RowKey.of(grid="expense", line="total_disbursements")
TOTAL_CASH_RECEIPTS = RowKey.of(grid="revenue", line="total_cash_receipts")

CellAt = tuple[TableId, RowKey, str]


@dataclass(frozen=True, slots=True)
class SignedCell:
    sheet: str
    record_id: str
    edition: str
    table: str
    page: str
    row: str
    column: str
    seen: str
    reading: str
    record: str
    proving_check: str
    residual_reading: str
    residual_seen: str
    bound: str

    def proof(self) -> tuple[str, str, str, str]:
        check, place = self.proving_check.split("@")
        table, row, column = place.split("/")
        return check, table, row, column


@cache
def signed_cells() -> dict[str, SignedCell]:
    lines = DictReader(CELLS.read_text(encoding="utf-8").splitlines(), delimiter="\t")
    return {line["sheet"]: SignedCell(**line) for line in lines}


def recorded() -> dict[str, SignedCell]:
    return {sheet: cell for sheet, cell in signed_cells().items() if sheet not in WAITS}


def corrections() -> dict[str, SignedCell]:
    return {sheet: cell for sheet, cell in recorded().items() if cell.record == "correction"}


def test_the_signed_list_is_the_one_the_plan_reviewed() -> None:
    assert sha256(CELLS.read_bytes()).hexdigest() == CELLS_SHA256
    assert Counter(cell.record for cell in signed_cells().values()) == {
        "reading": 148,
        "correction": 19,
        "waits": 2,
    }
    assert {sheet for sheet, cell in signed_cells().items() if cell.record == "waits"} == WAITS


def test_the_signed_cells_are_the_owner_s_167() -> None:
    records = signed_records()
    counts: Counter[tuple[str, str]] = Counter()
    for sheet, cell in recorded().items():
        file, found = records[cell.record_id]
        counts[(file, cell.record)] += 1
        assert (found.seen, found.reading) == (cell.seen, cell.reading), sheet
        if cell.record == "reading":
            assert isinstance(found, ReviewedReading), sheet
            assert found.source is SourceKind.OCR, sheet
        else:
            assert isinstance(found, CorrectedReading), sheet
            assert (found.read_by, found.read_on) == ("owner", SIGNED_ON), sheet
        assert found.reason.startswith("The crop "), sheet
        assert f'"{QUESTION}"' in found.reason, sheet
        assert f'"{ANSWER}"' in found.reason, sheet
    assert counts == {
        (Q1, "reading"): 76,
        (Q1, "correction"): 8,
        (Q2, "reading"): 72,
        (Q2, "correction"): 11,
    }


def test_each_signed_record_stands_where_its_null_reading_stood() -> None:
    records = signed_records()
    places = []
    for cell in recorded().values():
        file, found = records[cell.record_id]
        box = (found.box.x0, found.box.top, found.box.x1, found.box.bottom)
        place = (found.id, file, found.doc_sha256, found.table, found.page, *box)
        places.append("\t".join(str(each) for each in place))
    text = "".join(f"{place}\n" for place in sorted(places))
    assert sha256(text.encode()).hexdigest() == PLACES


def panel_records() -> dict[str, PanelReading]:
    return {
        reading.id: reading
        for file in repo().records.files
        for reading in file.readings
        if isinstance(reading, PanelReading)
    }


def test_the_three_cells_he_left_blank_take_the_panel_s_records() -> None:
    records = panel_records()
    assert set(OPEN.values()) <= records.keys()
    assert not set(OPEN.values()) & signed_records().keys()
    for sheet, record in OPEN.items():
        assert records[record].grade is Grade.UNCERTAIN, sheet
        assert len(records[record].others) == 1, sheet


def test_the_two_cells_that_waited_are_untested_readings() -> None:
    records = signed_records()
    assert {signed_cells()[sheet].record_id for sheet in WAITS} == {A056, A107}
    for sheet in WAITS:
        cell = signed_cells()[sheet]
        _, found = records[cell.record_id]
        assert isinstance(found, UntestedReading), sheet
        assert (found.seen, found.reading) == (cell.seen, cell.reading), sheet
        assert (found.read_by, found.read_on) == ("owner", SIGNED_ON), sheet
        assert f'"{QUESTION}"' in found.reason, sheet
        assert f'"{ANSWER}"' in found.reason, sheet
    assert CROP_READS_OF_A107 in records[A107][1].reason


def test_the_may_cell_is_an_untested_reading_of_december_22() -> None:
    _, found = signed_records()[MAY]
    assert isinstance(found, UntestedReading)
    assert (found.seen, found.reading) == ("17.8", "17.6")
    assert (found.read_by, found.read_on) == ("owner", date(2026, 12, 22))
    held = {key for key, (_, r) in signed_records().items() if isinstance(r, UntestedReading)}
    assert held == set(UNTESTED)


def test_the_rest_of_the_two_records_files_is_as_it_was() -> None:
    ids = {cell.record_id for cell in recorded().values()} | set(UNTESTED)
    for stem, expected in REST.items():
        blocks = (RECORDS / f"{stem}.toml").read_text(encoding="utf-8").split("\n\n")
        rest = [
            block
            for block in blocks
            if not any(f'\nid = "{record}"\n' in f"\n{block}\n" for record in ids)
        ]
        assert sha256("\n\n".join(rest).encode()).hexdigest() == expected, stem


def test_each_correction_says_which_sum_proves_it() -> None:
    records = signed_records()
    for sheet, cell in corrections().items():
        check, _, row, column = cell.proof()
        assert f"the check {check} of {row} in {column} passes" in (
            records[cell.record_id][1].reason
        ), sheet


@cache
def checked() -> dict[tuple[str, str], CheckedEdition]:
    documents = [
        *(document_of(table, edition) for edition in (FY2008_Q1, FY2008_Q2) for table in CASH),
        document_of(PERSONAL_SERVICES, FY2008_Q1),
        document_of(OBLIGATIONS, FY2008_Q2),
    ]
    return {(each.dataset, each.version.edition.id()): each for each in gated(documents)}


def tables_of(edition: CheckedEdition) -> tuple[Table, ...]:
    return tuple(table for document in edition.parsed for table in document.tables)


def cells_read(result: Result) -> list[CellAt]:
    return [(each.table, each.row, each.column) for each in (result.total, *result.parts)]


def amounts(edition: CheckedEdition) -> dict[CellAt, Amount]:
    return {
        (table.id, row.key, column.name): cell
        for table in tables_of(edition)
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if isinstance(cell, Amount)
    }


def result_of(results: Iterable[Result], check: str, row: str, column: str) -> Result:
    (found,) = (
        result
        for result in results
        if (result.key.check_id, str(result.key.row), result.key.column) == (check, row, column)
    )
    return found


LEANS_ON_NONE = {
    Reading.CORRECTED,
    Reading.UNTESTED,
    Reading.PANEL_PROVEN,
    Reading.PANEL_UNCERTAIN,
}


def test_each_correction_is_proven_by_the_sum_the_list_names() -> None:
    proven = set()
    for edition in checked().values():
        held = amounts(edition)
        at = {cell.review_id: place for place, cell in held.items() if cell.review_id}
        for sheet, signed in corrections().items():
            if signed.record_id not in at:
                continue
            proven.add(sheet)
            place = at[signed.record_id]
            cell = held[place]
            check, table, row, column = signed.proof()
            result = result_of(edition.report.results, check, row, column)
            assert (result.outcome, result.severity) == (Outcome.PASS, Severity.BLOCK), sheet
            assert result.total.table.name == table, sheet
            assert result.residual == Decimal(signed.residual_reading), sheet
            assert result.bound == Decimal(signed.bound), sheet
            assert reads(result, place) is not None, sheet
            read = {
                each
                for each in cells_read(result)
                if each in held and held[each].reading in LEANS_ON_NONE
            }
            assert read == {place}, sheet
            seen = seen_value(cell)
            if signed.residual_seen == "no number":
                assert seen is None, sheet
                assert correction_keeps_digits(cell) or result.bound == 0, sheet
                continue
            assert seen is not None, sheet
            swapped = tuple(
                with_cell(each, place, replace(cell, printed=seen)) if each.id == place[0] else each
                for each in tables_of(edition)
            )
            failed = result_of(run_checks(swapped, checks_of(edition)).results, check, row, column)
            assert failed.outcome is Outcome.FAIL, sheet
            assert failed.residual == Decimal(signed.residual_seen), sheet
    assert proven == set(corrections())


def test_no_correction_of_the_two_editions_is_unproven() -> None:
    assert sorted(checked()) == [
        (QCMR_CASH, FY2008_Q1),
        (QCMR_CASH, FY2008_Q2),
        (OBLIGATIONS, FY2008_Q2),
        (PERSONAL_SERVICES, FY2008_Q1),
    ]
    for name, edition in checked().items():
        codes = {finding.code for finding in edition.gate.findings}
        assert "unproven_correction" not in codes, name


def test_no_untested_reading_of_the_two_editions_is_refused() -> None:
    held = set()
    for edition in (FY2008_Q1, FY2008_Q2):
        cash = checked()[(QCMR_CASH, edition)]
        assert cash.gate.passed, edition
        assert "refused_untested_reading" not in {f.code for f in cash.report.findings}, edition
        cells = amounts(cash).values()
        held |= {cell.review_id for cell in cells if cell.reading is Reading.UNTESTED}
    assert held == set(UNTESTED)


CURRENT_YEAR = "grid=expense|line=current_year_appropriation"
CURRENT_REVENUE = "grid=revenue|line=total_current_revenue"
# Fact 1 of docs/plans/untested-readings.md: the values in the cells, then the residual of each
# sum that reads one, as check, row and column.
RESIDUALS = (
    (
        {A056: "5.8"},
        {
            ("classes_add_up", CURRENT_YEAR, "m01"): "0.0",
            ("months_add_to_total", "grid=expense|line=materials_equipment", "total"): "0.0",
        },
    ),
    (
        {A056: "5.6"},
        {
            ("classes_add_up", CURRENT_YEAR, "m01"): "0.2",
            ("months_add_to_total", "grid=expense|line=materials_equipment", "total"): "0.2",
        },
    ),
    *(
        (
            {A107: a107, MAY: may},
            {
                ("lines_add_up", CURRENT_REVENUE, "m11"): column,
                ("months_add_to_total", "grid=revenue|line=pica_other_governments", "total"): own,
                ("months_add_to_total", "grid=revenue|line=locally_generated_non_tax", "total"): (
                    row
                ),
            },
        )
        for a107, may, column, own, row in (
            ("27.6", "17.6", "-0.1", "0.0", "0.0"),
            ("27.0", "17.6", "0.5", "0.6", "0.0"),
            ("27.6", "17.8", "-0.3", "0.0", "-0.2"),
            ("27.0", "17.8", "0.3", "0.6", "-0.2"),
        )
    ),
)
BOUNDS = {
    "classes_add_up": Decimal("0.55"),
    "lines_add_up": Decimal("0.55"),
    "months_add_to_total": Decimal("0.65"),
}


def test_each_untested_cell_passes_its_row_and_its_column_at_both_values() -> None:
    tried = set()
    for values, expected in RESIDUALS:
        (name,) = {UNTESTED[record][0] for record in values}
        edition = checked()[(QCMR_CASH, name)]
        held = amounts(edition)
        at = {cell.review_id: place for place, cell in held.items() if cell.review_id in values}
        tables = tables_of(edition)
        for record, value in values.items():
            tried.add((record, value))
            place = at[record]
            cell = replace(held[place], printed=Decimal(value))
            tables = tuple(
                with_cell(table, place, cell) if table.id == place[0] else table for table in tables
            )
        found = {
            (each.key.check_id, str(each.key.row), each.key.column): each
            for each in run_checks(tables, checks_of(edition)).results
            if any(reads(each, place) for place in at.values())
        }
        assert {key: str(each.residual) for key, each in found.items()} == expected, values
        for (check, _, _), each in found.items():
            assert (each.outcome, each.bound) == (Outcome.PASS, BOUNDS[check]), values
    assert tried == {(record, value) for record, (_, *both) in UNTESTED.items() for value in both}


def records_of_the_two_editions() -> dict[str, CellReading]:
    return {key: record for key, (file, record) in signed_records().items() if file in (Q1, Q2)}


CLAIMED_NUMBER = re.compile(r"The crop shows ([(\d.,]*\d\)?)")
CLAIMS_NO_NUMBER = {f"{Q2}_cash_expense_current_year_appropriation_vouchers_payable"}


def test_a_reason_claims_the_crop_only_where_the_blind_read_holds_the_value() -> None:
    lines = {line.review: line for line in cell_lines().values() if line.review}
    claims = {
        key: record
        for key, record in records_of_the_two_editions().items()
        if record.reason.startswith("The crop shows")
    }
    with_line = {
        key: CLAIMED_NUMBER.match(record.reason) for key, record in claims.items() if key in lines
    }
    assert with_line
    assert {
        key
        for key, record in claims.items()
        if record.table in CASH and not isinstance(record, ReviewedReading)
    } <= set(with_line)
    assert {key for key, claimed in with_line.items() if claimed is None} == CLAIMS_NO_NUMBER
    wrong = {
        key: (claimed[1], lines[key].prints)
        for key, claimed in with_line.items()
        if claimed is not None and claimed[1] not in glyph_texts(lines[key].prints)
    }
    assert wrong == {}


OUTCOMES_THAT_REFUTE = {
    "No sum that reads it runs": {Outcome.PASS, Outcome.FAIL},
    "no check that reads it passes": {Outcome.PASS},
}


def refuted_claims(records: dict[str, CellReading]) -> list[tuple[str, FailureKey, str]]:
    claims: dict[str, set[Outcome]] = {}
    for key, record in records.items():
        for claim, outcomes in OUTCOMES_THAT_REFUTE.items():
            if claim in record.reason:
                claims[key] = claims.get(key, set()) | outcomes
    held, wrong = set(), []
    for edition in checked().values():
        for place, cell in amounts(edition).items():
            if cell.review_id not in claims:
                continue
            held.add(cell.review_id)
            wrong += [
                (cell.review_id, each.key, str(each.residual))
                for each in edition.report.results
                if reads(each, place) and each.outcome in claims[cell.review_id]
            ]
    assert held == set(claims)
    return wrong


def test_a_reason_says_no_sum_runs_only_where_none_does() -> None:
    records = records_of_the_two_editions()
    assert refuted_claims(records) == []


def test_a_planted_claim_that_no_check_passes_is_refused() -> None:
    p45 = f"{Q1}_o3_register_of_wills_overtime_actual_fy1"
    receipts = f"{Q2}_cash_revenue_non_revenue_receipts_total"
    records = records_of_the_two_editions()
    for key, claim in (
        (p45, "As 0, no check that reads it passes."),
        (receipts, "No sum that reads it runs. As 0.0, no check that reads it passes."),
    ):
        false = f"{claim} {records[key].reason}"
        planted = records | {key: replace(records[key], reason=false)}
        assert {record for record, _, _ in refuted_claims(planted)} == {key}


def test_the_two_totals_of_fy2008_q2_miss_their_parts_as_the_page_prints_them() -> None:
    edition = checked()[(QCMR_CASH, FY2008_Q2)]
    covered = {
        (failure.key.check_id, failure.key.row, failure.key.column): (failure, ack)
        for failure, ack in edition.gate.covered
    }
    expected = {
        ("disbursements_add_up", TOTAL_DISBURSEMENTS): (
            "179.4",
            "0.2",
            ["3982.7", "3676.2", "0.0", "127.1"],
            "qcmr-cash-fy2008-q2-total-disbursements-total",
        ),
        ("receipts_add_up", TOTAL_CASH_RECEIPTS): (
            "0.4",
            "0.3",
            ["3787.9", "3696.3", "90.3", "0.9", "0.0", "0.0"],
            "qcmr-cash-fy2008-q2-total-cash-receipts-total",
        ),
    }
    assert len(covered) == 4
    assert edition.gate.blocking == ()
    for (check, row), (residual, bound, operands, ack) in expected.items():
        failure, covering = covered[(check, row, "total")]
        assert covering == ack
        assert (failure.residual, failure.bound) == (Decimal(residual), Decimal(bound)), check
        printed = [each.value for each in (failure.total, *failure.parts)]
        assert printed == [Decimal(operand) for operand in operands], check
        months = result_of(edition.report.results, "months_add_to_total", str(row), "total")
        assert months.outcome is Outcome.PASS, check


def test_december_and_february_of_fy2008_q2_add_without_the_line_that_prints_nothing() -> None:
    results = checked()[(QCMR_CASH, FY2008_Q2)].report.results
    for month, total, parts in (
        ("m06", "299.6", ["278.1", "21.5"]),
        ("m08", "231.6", ["226.8", "4.8"]),
    ):
        result = result_of(results, "disbursements_add_up", str(TOTAL_DISBURSEMENTS), month)
        assert result.outcome is Outcome.PASS, month
        assert result.total.value == Decimal(total), month
        assert [part.value for part in result.parts] == [Decimal(part) for part in parts], month


def with_null_reading(record: str) -> RepoSnapshot:
    snapshot = repo()

    def null(reading: CellReading) -> CellReading:
        if reading.id != record:
            return reading
        assert isinstance(reading, ReviewedReading)
        return replace(reading, reading=None)

    files = tuple(
        replace(file, readings=tuple(null(reading) for reading in file.readings))
        for file in snapshot.records.files
    )
    return replace(snapshot, records=RepoRecords(files))


def test_a_signed_part_put_back_as_unread_stops_its_total() -> None:
    part = signed_cells()["A148"]
    assert (part.page, part.row, part.column) == ("68", "Prior Year Vouchers Payable", "Aug 31")
    for snapshot, outcome in (
        (repo(), Outcome.PASS),
        (with_null_reading(part.record_id), Outcome.MISSING_OPERAND),
    ):
        document = run_parse_job(
            job(FY2008_Q2, EXPENSE),
            scan_document(SCAN_BY_EDITION[FY2008_Q2]),
            context(FY2008_Q2, EXPENSE, snapshot),
        )
        (built,) = document.tables
        checks = entry(EXPENSE).checks_for(built.era, document.version.edition.period)
        results = run_checks((built,), (checks,)).results
        august = result_of(results, "disbursements_add_up", str(TOTAL_DISBURSEMENTS), "m02")
        assert august.outcome is outcome


def test_the_gate_of_table_o2_of_fy2008_q2_stops_on_ten_sums_and_no_finding() -> None:
    gate = checked()[(OBLIGATIONS, FY2008_Q2)].gate
    assert not gate.passed
    assert gate.findings == ()
    blocking = {
        (failure.key.check_id, str(failure.key.row), failure.key.column, failure.residual)
        for failure in gate.blocking
    }
    assert blocking == {
        ("departments_add_up", "line=total_general_fund", "adopted", -2_020),
        ("departments_add_up", "line=total_general_fund", "projection", -2_000),
        ("departments_add_up", "line=total_general_fund", "target", -2_000),
        ("departments_add_up", "line=total_general_fund", "ytd_actual", 689_998),
        ("departments_add_up", "line=total_general_fund", "ytd_variance", 59_940),
        ("projection_vs_adopted", "dept=phl_dept_free_library", "projection_vs_adopted", -20),
        ("ytd_variance", "dept=phl_dept_city_planning_commission", "ytd_variance", -799_940),
        ("ytd_variance", "dept=phl_dept_district_attorney", "ytd_variance", 40_000),
        (
            "ytd_variance",
            "dept=phl_dept_l_and_i_zoning_board_of_adjustment",
            "ytd_variance",
            10_000,
        ),
        ("ytd_variance", "dept=phl_dept_records", "ytd_variance", 2),
    }
    assert gate.covered == ()


def with_open_cells_accepted(table: Table) -> Table:
    def accepted(cell: Cell) -> Cell:
        is_open = isinstance(cell, Unreadable) and cell.accepted_by is None
        return replace(cell, accepted_by="a_null_reading") if is_open else cell

    rows = tuple(replace(row, cells=tuple(map(accepted, row.cells))) for row in table.rows)
    return replace(table, rows=rows)


def test_the_headings_of_fy2008_q2_read_as_their_other_pages_print_them() -> None:
    years = {OBLIGATIONS: r"FISCAL YEAR (\d{4})", PERSONAL_SERVICES: r"FY (\d\d)"}
    printed = {OBLIGATIONS: ["2008"], PERSONAL_SERVICES: ["05", "06", "07"]}
    captions = {
        OBLIGATIONS: {
            "prior_actual": "FY 07 ACTUAL",
            "ytd_target": "TARGET BUDGET PLAN",
            "ytd_actual": "ACTUAL",
            "ytd_variance": "ACTUAL (OVER) UNDER TARGET BUDGET",
            "adopted": "ORIGINAL ADOPTED BUDGET",
            "target": "TARGET BUDGET",
            "projection": "CURRENT PROJECTION",
            "projection_vs_adopted": "CURRENT PROJECTION (OVER) UNDER ADOPTED BUDGET",
            "projection_vs_target": "CURRENT PROJECTION (OVER) UNDER TARGET",
        },
        PERSONAL_SERVICES: {
            "actual_fy3": "FY 05 Year End Actual",
            "actual_fy2": "FY 06 Year End Actual",
            "actual_fy1": "FY 07 Year End Actual",
            "ytd_target": "Target Budget Plan",
            "ytd_actual": "Actual",
            "ytd_variance": "Actual (Over) Under Target Budgt.",
            "adopted": "Adopted Budget",
            "target": "Target Budget",
            "projection": "Year End Departmental Projection",
            "projection_vs_adopted": "Departmental Projection (Over) Under Adopted Budget",
            "projection_vs_target": "Departmental Projection (Over) Under Target Budget",
        },
    }
    misread_by_ocr = {
        23: {"target": "Targot Budget"},
        31: {"projection_vs_target": "Departmental Projection (Over) Under Targot Budget"},
    }
    for table, pages in ((OBLIGATIONS, range(20, 22)), (PERSONAL_SERVICES, range(22, 33))):
        document = document_of(table, FY2008_Q2)
        result = document.result
        assert isinstance(result, Parsed), result
        assert "heading_mismatch" not in {finding.code for finding in result.findings}
        (built,), (cut,) = result.tables, result.cuts
        assert [page.number for page in cut.pages] == list(pages)
        for page in cut.pages:
            headings = " ".join(line.text for line in page.header)
            assert re.findall(years[table], headings) == printed[table], page.number
            read = captions[table] | misread_by_ocr.get(page.number, {})
            assert dict(page.binding.captions) == read, page.number
        assert {column.name: column.caption for column in built.columns} == captions[table]
        accepted = replace(result, tables=(with_open_cells_accepted(built),))
        (edition,) = gated([replace(document, result=accepted)])
        released = {(row.column, row.caption_printed) for row in edition_rows(edition, {})}
        assert released == set(captions[table].items())


DATASETS = (OBLIGATIONS, PERSONAL_SERVICES, QCMR_CASH)


@cache
def release() -> ReleasePlanned:
    datasets = tuple(spec for spec in repo().catalog.datasets if spec.id in DATASETS)
    return planned(
        plan_release(inputs(checked().values(), datasets=datasets, notes=notes(), panel=panel()))
    )


def rows_files() -> tuple[tuple[ReleaseRow, ...], ...]:
    held = [dataset.id for dataset in manifest_of(release()).datasets if dataset.rows]
    assert held == [QCMR_CASH, PERSONAL_SERVICES]
    return (
        tuple(row for dataset in held for row in parquet_rows(release(), dataset)),
        tuple(row for dataset in held for row in decode_csv(blob(release(), f"{dataset}.csv"))),
    )


def rows_by_record(rows: Iterable[ReleaseRow]) -> dict[str, ReleaseRow]:
    found: dict[str, ReleaseRow] = {}
    for row in rows:
        if row.review_id:
            assert row.review_id not in found, row.review_id
            found[row.review_id] = row
    return found


def released_cells() -> dict[str, SignedCell]:
    return {sheet: cell for sheet, cell in recorded().items() if sheet != "P09"}


def test_the_rows_of_the_signed_cells_carry_their_value_and_their_record() -> None:
    assert len(released_cells()) == 166
    for rows in rows_files():
        found = rows_by_record(rows)
        for sheet, cell in released_cells().items():
            row = found[cell.record_id]
            scale = MILLIONS if cell.table in CASH else Decimal(1)
            reading = Reading.REVIEWED if cell.record == "reading" else Reading.CORRECTED
            assert (row.edition_id, row.table, str(row.page)) == (
                cell.edition,
                cell.table,
                cell.page,
            ), sheet
            assert row.value == value_of(cell.reading) * scale, sheet
            assert (row.printed, row.reading) == (cell.seen, reading), sheet


def test_the_rows_of_the_signed_cells_carry_their_proof() -> None:
    for rows in rows_files():
        found = rows_by_record(rows)
        proofs = {sheet: found[cell.record_id].proof for sheet, cell in released_cells().items()}
        assert Proof.UNCHECKED not in proofs.values()
        assert {sheet for sheet, proof in proofs.items() if proof is Proof.ACKNOWLEDGED} == (
            ACKNOWLEDGED
        )
        assert Counter(proofs.values())[Proof.ARITHMETIC] == 163


def test_the_rows_of_the_untested_cells_carry_their_mark() -> None:
    for rows in rows_files():
        found = {row.review_id: row for row in rows if row.reading is Reading.UNTESTED}
        assert set(found) == set(UNTESTED)
        for record, (edition, seen, reading) in UNTESTED.items():
            row = found[record]
            assert (row.edition_id, row.printed) == (edition, seen), record
            assert row.value == Decimal(reading) * MILLIONS, record
            assert (row.proof, row.ack_ids) == (Proof.UNCHECKED, ""), record
            column = "classes_add_up" if record == A056 else "lines_add_up"
            assert row.check_ids == f"{column},months_add_to_total", record


def test_the_three_cells_he_left_blank_publish_what_the_first_batch_lists() -> None:
    lines = DictReader(FIRST_BATCH.read_text(encoding="utf-8").splitlines(), delimiter="\t")
    listed = {
        (each["table"], each["row_key"], each["column"], each["field"]): each for each in lines
    }
    assert sum(field == "value" for *_, field in listed) == len(OPEN)
    records = panel_records()
    for rows in rows_files():
        found = rows_by_record(rows)
        for sheet, record in OPEN.items():
            row = found[record]
            at = (row.table, row.row_key, row.column)
            value, reading = listed[(*at, "value")], listed[(*at, "reading")]
            assert value["before"] == "", sheet
            assert row.value == Decimal(value["after"]), sheet
            assert row.value == value_of(records[record].reading) * MILLIONS, sheet
            assert (reading["before"], reading["after"]) == ("reviewed", row.reading), sheet
            assert row.reading is Reading.PANEL_UNCERTAIN, sheet
            assert row.printed == records[record].seen, sheet
            assert (row.proof, row.ack_ids) == (Proof.UNCHECKED, ""), sheet


def test_table_o2_of_fy2008_q2_releases_no_row() -> None:
    assert repo().catalog.dataset(OBLIGATIONS).tables == (OBLIGATIONS,)
    for rows in rows_files():
        assert {row.table for row in rows} == {*CASH, PERSONAL_SERVICES}


def test_the_notes_of_the_cash_tables_count_their_null_corrected_untested_and_panel_rows() -> None:
    held = {dataset.id: dataset.notes for dataset in manifest_of(release()).datasets}
    for rows in rows_files():
        cash = [row for row in rows if row.dataset == QCMR_CASH]
        assert not [row for row in cash if row.value is None and row.review_id]
        assert {row.review_id for row in cash if row.reading is Reading.PANEL_UNCERTAIN} == set(
            OPEN.values()
        )
        assert {row.review_id for row in cash if row.reading is Reading.CORRECTED} == {
            cell.record_id for cell in corrections().values() if cell.table in CASH
        }
        for dataset in (QCMR_CASH, PERSONAL_SERVICES):
            mine = [row for row in rows if row.dataset == dataset]
            nulls = sum(row.value is None and row.review_id is not None for row in mine)
            corrected = sum(row.reading is Reading.CORRECTED for row in mine)
            untested = sum(row.reading is Reading.UNTESTED for row in mine)
            assert untested == (3 if dataset == QCMR_CASH else 0)
            for note, count in (
                (NULL_NOTE, nulls),
                (CORRECTED_NOTE, corrected),
                (UNTESTED_NOTE, untested),
            ):
                counted = [f"{note}: {count}."] if count else []
                assert [each for each in held[dataset] if each.startswith(note)] == counted, dataset

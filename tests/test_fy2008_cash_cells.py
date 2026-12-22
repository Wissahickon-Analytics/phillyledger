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
from tests.test_positions_release_plan import CORRECTED_NOTE, NULL_NOTE, manifest_of
from tests.test_qcmr_cash import DATASET as QCMR_CASH
from tests.test_qcmr_cash import EXPENSE, SCAN_BY_EDITION, context, job, scan_document
from tests.test_qcmr_names import (
    CASH,
    FY2008_Q1,
    FY2008_Q2,
    OBLIGATIONS,
    PERSONAL_SERVICES,
    document_of,
    gated,
    notes,
    repo,
)
from tests.test_signed_cells import checks_of, reads, signed_records, value_of, with_cell

from checkedtables.cells import Amount, Reading
from checkedtables.checks.engine import Outcome, Result, run_checks
from checkedtables.kinds import SourceKind
from checkedtables.records import (
    CellReading,
    CorrectedReading,
    ReviewedReading,
    correction_keeps_digits,
    seen_value,
)
from checkedtables.table import RowKey, Severity, Table, TableId
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.context import RepoSnapshot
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
CELLS_SHA256 = "d47c9661967c3ac41adb6e79518e84de8241b88fde5625bbc0333de912735969"
QUESTION = (
    "Do you sign off on the 169 cells of batch 1, with A009, A063 and A013 left blank and the five "
    "waiting for batch 2?"
)
ANSWER = "Yes, sign off on the 169"
SIGNED_ON = date(2026, 12, 21)
Q1, Q2 = "qcmr_2007_09_30", "qcmr_2007_12_31"
# He left A009, A013 and A063 blank. He signed A056 and A107, which no sum can tell from the
# scan's value, so they wait (docs/plans/fy2008-cash.md, fact 5).
OPEN = {
    "A009": f"{Q1}_cash_revenue_sales_tax_m04",
    "A013": f"{Q1}_cash_revenue_business_income_receipts_tax_m09",
    "A056": f"{Q1}_cash_expense_materials_equipment_m01",
    "A063": f"{Q1}_cash_expense_debt_service_long_term_m10",
    "A107": f"{Q2}_cash_revenue_pica_other_governments_m11",
}
WAITS = {"A056", "A107"}
UNCHECKED = {"A015", "A054"}
ACKNOWLEDGED = {"A112", "A115", "A154"}
# The sha256 of where each null reading of the 167 stood at 69ad904, and of each records file's
# text there less the 167.
PLACES = "cb878532ae8b1c36876467e50edf90d025cbad569ba771bf411536bd61ff7dae"
REST = {
    Q1: "e110cb543f660f2978ed80caf453ed2afd8a6ddc5c16be43d4e93a0e1f58b3ef",
    Q2: "f4e31923f813ccaf214d5032bf001bf69cf03cc2060f8987820d987f7a2cc959",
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


def test_the_five_open_cells_keep_their_null_readings() -> None:
    records = signed_records()
    for sheet, record in OPEN.items():
        _, found = records[record]
        assert isinstance(found, ReviewedReading), sheet
        assert found.reading is None, sheet
    assert {sheet: signed_cells()[sheet].record_id for sheet in WAITS} == {
        sheet: OPEN[sheet] for sheet in WAITS
    }


def test_the_rest_of_the_two_records_files_is_as_it_was() -> None:
    ids = {cell.record_id for cell in recorded().values()}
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
            corrected = {
                each
                for each in cells_read(result)
                if each in held and held[each].reading is Reading.CORRECTED
            }
            assert corrected == {place}, sheet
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


def test_the_gate_of_table_o2_of_fy2008_q2_stops_as_before_less_one_finding() -> None:
    gate = checked()[(OBLIGATIONS, FY2008_Q2)].gate
    assert not gate.passed
    assert [(f.code, f.subject, f.message) for f in gate.findings] == [
        (
            "heading_mismatch",
            "27abb152:qcmr_obligations",
            "the headings print fiscal years [2003], not 2008",
        )
    ]
    blocking = {
        (failure.key.check_id, str(failure.key.row), failure.key.column, failure.residual)
        for failure in gate.blocking
    }
    assert blocking == {
        ("projection_vs_target", "dept=phl_finance_indemnities", "projection_vs_target", 600_000),
        ("ytd_variance", "dept=phl_dept_fleet_vehicle_lease_purchase", "ytd_variance", -60),
        ("ytd_variance", "dept=phl_dept_public_property_space_rentals", "ytd_variance", 99_950),
    }
    assert gate.covered == ()


DATASETS = (OBLIGATIONS, PERSONAL_SERVICES, QCMR_CASH)


@cache
def release() -> ReleasePlanned:
    datasets = tuple(spec for spec in repo().catalog.datasets if spec.id in DATASETS)
    return planned(plan_release(inputs(checked().values(), datasets=datasets, notes=notes())))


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
        assert {sheet for sheet, proof in proofs.items() if proof is Proof.UNCHECKED} == UNCHECKED
        assert {sheet for sheet, proof in proofs.items() if proof is Proof.ACKNOWLEDGED} == (
            ACKNOWLEDGED
        )
        assert Counter(proofs.values())[Proof.ARITHMETIC] == 161


def test_the_five_open_cells_are_null_rows() -> None:
    for rows in rows_files():
        found = rows_by_record(rows)
        for sheet, record in OPEN.items():
            assert found[record].value is None, sheet
            assert found[record].reading is Reading.REVIEWED, sheet
            assert found[record].printed, sheet


def test_table_o2_of_fy2008_q2_releases_no_row() -> None:
    assert repo().catalog.dataset(OBLIGATIONS).tables == (OBLIGATIONS,)
    for rows in rows_files():
        assert {row.table for row in rows} == {*CASH, PERSONAL_SERVICES}


def test_the_notes_of_the_cash_tables_count_their_null_and_corrected_rows() -> None:
    held = {dataset.id: dataset.notes for dataset in manifest_of(release()).datasets}
    for rows in rows_files():
        cash = [row for row in rows if row.dataset == QCMR_CASH]
        assert {row.review_id for row in cash if row.value is None and row.review_id} == set(
            OPEN.values()
        )
        assert {row.review_id for row in cash if row.reading is Reading.CORRECTED} == {
            cell.record_id for cell in corrections().values() if cell.table in CASH
        }
        for dataset in (QCMR_CASH, PERSONAL_SERVICES):
            mine = [row for row in rows if row.dataset == dataset]
            nulls = sum(row.value is None and row.review_id is not None for row in mine)
            corrected = sum(row.reading is Reading.CORRECTED for row in mine)
            for note, count in ((NULL_NOTE, nulls), (CORRECTED_NOTE, corrected)):
                assert [each for each in held[dataset] if each.startswith(note)] == [
                    f"{note}: {count}."
                ], dataset

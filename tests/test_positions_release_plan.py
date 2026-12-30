from collections import Counter
from collections.abc import Iterable
from csv import DictReader
from dataclasses import replace
from decimal import Decimal
from functools import cache
from hashlib import sha256
from io import StringIO

import pyarrow.parquet as pq
from packages.datadesk.tests.core.editions import checked_of
from packages.datadesk.tests.core.test_release_plan import (
    DATASET,
    NEXT,
    blob,
    blocked,
    edition_id,
    inputs,
    parquet_rows,
    planned,
    previous_of,
    spec,
)
from packages.datadesk.tests.fixtures.p1 import ALL_RUNS_TO_FY2026, RUNS_TO_FY2026
from pyarrow import BufferReader
from tests.test_fy2007_pages import FY2007, FY2007_BLOCKED, read_as_the_run_does
from tests.test_fy2007_pages import PAGES as PAGES_OF_2006
from tests.test_fy2013_counts import before_decision_64
from tests.test_positions_checks import (
    ACK_ID,
    EDITIONS_OF_THE_PINS,
    FORTY,
    LAST,
    checked_78,
    checked_with,
    finance_133,
    parsed_document,
    record_id,
    repo,
    table_in,
    with_records,
)
from tests.test_positions_release import OLDER_WITHHELD, PRIOR, WITHHELD, checked
from tests.test_registry_data import versions
from tests.test_release_plan import CHECKS_HEADER

from checkedtables.cells import Amount, Reading
from checkedtables.checks.engine import Outcome, Result
from checkedtables.kinds import SourceKind
from checkedtables.records import ReviewedReading
from checkedtables.table import RowKey
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import ParsedDocument
from datadesk.core.ocr import ocr_pages
from datadesk.core.parse_plan import ParseSnapshot, plan_parse
from datadesk.core.records import EditionNote, NoteKind, records_for
from datadesk.core.release.diff import ReleaseKey, RowDiff, key_of
from datadesk.core.release.encode import decode_csv, encode_checks, encode_csv, encode_parquet
from datadesk.core.release.plan import ReleaseInputs, ReleasePlanned, plan_release
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.tables.qcmr_positions import TABLE
from datadesk.shell.report import render_plan
from phillyledger.manifest import BlockedEdition, Manifest, parse_manifest, vocabulary_problems

BLOCKED = "qcmr:2026-03-31:none"
FY2008_Q2 = "qcmr:2007-12-31:none"
DROPPED = "qcmr:2015-12-31:none"
SCAN = "qcmr:2009-06-30:none"
FY2009 = tuple(
    f"qcmr:{end}:none" for end in ("2008-09-30", "2008-12-31", "2009-03-31", "2009-06-30")
)
FY2010 = tuple(
    f"qcmr:{end}:none" for end in ("2009-09-30", "2009-12-31", "2010-03-31", "2010-06-30")
)
FY2011 = tuple(
    f"qcmr:{end}:none" for end in ("2010-09-30", "2010-12-31", "2011-03-31", "2011-06-30")
)
DECISION_32 = OLDER_WITHHELD | {
    (edition, row, column)
    for editions, row in (
        (FY2009, str(RowKey.of(group="commerce_with_aviation"))),
        (FY2011, str(RowKey.of(dept="phl_dept_parks_and_recreation"))),
    )
    for edition in editions
    for column in PRIOR
}
RELEASE_2026_12_02 = {
    "qcmr_positions.parquet": "10eeb21f3efcc61d6d44ccf09e0edfd4c30d9094d7a27b17a68c163ac599d35c",
    "qcmr_positions.csv": "a2331b51606bb1641164ba9419802985fbc87c8bb10ed52b603e60cf255a8a72",
    "qcmr_positions.checks.parquet": (
        "b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293"
    ),
}
PINNED_DATA_FILES = {
    "qcmr_positions.parquet": "5d72955b409441884c47dec51fa487dde0a20ccfa7f3a134a8dfb92614c86d48",
    "qcmr_positions.csv": "1a439c59ba0da5c71d2d7454ab98db08b6347431494d48deca226c504b5eb425",
    "qcmr_positions.checks.parquet": (
        "b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293"
    ),
}
RELEASE_2026_12_11 = {
    "qcmr_positions.parquet": "a847bff0ed3511d3444e4eb68bb5f2b22fb8384af45f8fb805b0aa6951ee43d3",
    "qcmr_positions.csv": "f57321971741ca640baa12ac22d01e6291c3489a457a0ae93ec598ca44cb5f46",
    "qcmr_positions.checks.parquet": (
        "5e18e035e8f0f263c1115bbe67a9ff88e00329e0cb3c43f4a7a4e2307b6b45fd"
    ),
}
PINNED_76_DATA_FILES = {
    "qcmr_positions.parquet": "62d89b822244941de5c1569c63c020ffe7de34387e46faa7d8b22703f7659ffb",
    "qcmr_positions.csv": "b1007c7742ae9ea67c3dd9565bda7a164bdcfeb5e8fa592e7cf7b5cc8e39e0c9",
    "qcmr_positions.checks.parquet": (
        "dde879ce6d68cb10e9a92fe26c6cf9f37490ed778c7174b3b563fab521d593d8"
    ),
}
BLANK_NOTE = "Rows with no value and no printed text, since the page prints the cell blank"
NULL_NOTE = (
    "Rows with no value, since a reviewer could not read the cell on the page with confidence, "
    "so printed holds the words read and review_id names the reading"
)
CORRECTED_NOTE = (
    "Rows whose value a named reader gave in place of the scan's words, so printed holds those "
    "words, reading is corrected and review_id names the record"
)
UNTESTED_NOTE = (
    "Rows whose value a named reader gave in place of the scan's words, where each sum that reads "
    "the cell holds with either, so printed holds those words, reading is untested and review_id "
    "names the record"
)


def checked_20() -> tuple[CheckedEdition, ...]:
    return tuple(each for each in checked() if edition_id(each) in EDITIONS_OF_THE_PINS)


@cache
def twenty() -> ReleasePlanned:
    return planned(plan_release(inputs(checked_20(), datasets=before_decision_64((spec(),)))))


def cells_of(release: ReleasePlanned) -> set[tuple[str, str, str]]:
    rows = (*parquet_rows(release), *decode_csv(blob(release, f"{DATASET}.csv")))
    return {(row.edition_id, row.row_key, row.column) for row in rows}


def next_inputs(
    editions: Iterable[CheckedEdition], rows: Iterable[ReleaseRow] | None
) -> ReleaseInputs:
    kept = (blocked(each) if edition_id(each) == BLOCKED else each for each in editions)
    return inputs(kept, previous_of(twenty(), rows), NEXT, before_decision_64((spec(),)))


def test_the_plan_of_the_20_tables_holds_11704_rows_in_each_rows_file() -> None:
    manifest = parse_manifest(blob(twenty(), "manifest.json").decode())
    text = blob(twenty(), f"{DATASET}.csv").decode()
    read = list(DictReader(StringIO(text, newline="")))
    assert len(read) == len(parquet_rows(twenty())) == 11_704
    (dataset,) = manifest.datasets
    assert (dataset.id, dataset.rows) == (DATASET, 11_704)
    assert dataset.editions == tuple(run.edition for run in RUNS_TO_FY2026)
    assert vocabulary_problems(manifest, read) == ()


def test_no_file_of_the_plan_of_the_20_tables_holds_a_withheld_cell() -> None:
    assert len(WITHHELD) == 36
    assert len(cells_of(twenty())) == 11_704
    assert cells_of(twenty()) & WITHHELD == set()
    checks = pq.read_table(BufferReader(blob(twenty(), f"{DATASET}.checks.parquet")))
    assert tuple(checks.column_names) == CHECKS_HEADER
    assert checks.num_rows == 5_476
    assert set(checks.column("outcome").to_pylist()) == {Outcome.PASS.value}


def test_two_plans_of_the_20_tables_give_identical_bytes() -> None:
    apart = checked_of([parsed_document(run.edition) for run in reversed(RUNS_TO_FY2026)], repo())
    datasets = before_decision_64((spec(),))
    first = planned(plan_release(inputs(reversed(apart), datasets=datasets)))
    assert dict(first.blobs) == dict(twenty().blobs)
    assert first.plan == twenty().plan
    a = planned(plan_release(next_inputs(checked_20(), None)))
    built = next_inputs(apart, reversed(decode_csv(blob(twenty(), f"{DATASET}.csv"))))
    b = planned(plan_release(replace(built, checked=tuple(reversed(built.checked)))))
    assert dict(a.blobs) == dict(b.blobs)
    assert a.plan == b.plan
    assert parquet_rows(a) == parquet_rows(twenty())


def test_the_plan_of_the_20_tables_gives_the_pinned_data_files() -> None:
    files = {file.path: str(file.sha256) for file in twenty().plan.files}
    assert {path: files[path] for path in PINNED_DATA_FILES} == PINNED_DATA_FILES
    hashed = {path: sha256(blob(twenty(), path)).hexdigest() for path in PINNED_DATA_FILES}
    assert hashed == PINNED_DATA_FILES


def test_only_the_variance_s_window_and_period_differ_from_release_2026_12_02() -> None:
    rows = parquet_rows(twenty())
    adopted = {(row.edition_id, row.row_key): row for row in rows if row.column == "adopted_total"}

    def set_back(row: ReleaseRow) -> ReleaseRow:
        if row.column != "over_under":
            return row
        budget = adopted[(row.edition_id, row.row_key)]
        return replace(
            row,
            window=budget.window,
            period_start=budget.period_start,
            period_end=budget.period_end,
        )

    published = [set_back(row) for row in rows]
    checks = f"{DATASET}.checks.parquet"
    assert {
        f"{DATASET}.parquet": sha256(encode_parquet(published)).hexdigest(),
        f"{DATASET}.csv": sha256(encode_csv(published)).hexdigest(),
        checks: sha256(blob(twenty(), checks)).hexdigest(),
    } == RELEASE_2026_12_02


def test_a_blank_row_and_a_null_reading_row_pass_the_planner_and_read_back_from_both_formats() -> (
    None
):
    amount, blank = finance_133()
    (ref,) = amount.words
    table = table_in(parsed_document(LAST))
    finance = table.row(RowKey.of(dept="phl_dept_finance"))
    assert finance is not None
    adopted = finance.cells[[column.name for column in table.columns].index("adopted_total")]
    assert isinstance(adopted, Amount)
    (adopted_ref,) = adopted.words
    box = parsed_document(LAST).doc.page(ref.page).words[adopted_ref.index].box
    note = EditionNote(
        "blank",
        NoteKind.BLANK_CELL,
        ref.doc_sha256,
        TABLE,
        ref.page,
        "Finance",
        "actual_total",
        "test",
    )
    null = ReviewedReading(
        "null",
        ref.doc_sha256,
        TABLE,
        ref.page,
        box,
        SourceKind.TEXT_LAYER,
        adopted.text,
        None,
        "test",
    )
    edition = checked_with(blank, with_records((note,), (null,)))
    assert edition.gate.passed
    release = planned(plan_release(inputs([edition])))
    read = {
        name: {(row.row_key, row.column): row for row in rows if row.value is None}
        for name, rows in (
            ("parquet", parquet_rows(release)),
            ("csv", decode_csv(blob(release, f"{DATASET}.csv"))),
        )
    }
    assert read["parquet"] == read["csv"]
    key = str(finance.key)
    nulls = read["csv"]
    assert sorted(nulls) == [(key, "actual_total"), (key, "adopted_total")]
    blank_row, null_row = nulls[(key, "actual_total")], nulls[(key, "adopted_total")]
    assert (blank_row.printed, blank_row.review_id, blank_row.proof) == (
        None,
        None,
        Proof.UNCHECKED,
    )
    assert (null_row.printed, null_row.review_id, null_row.proof) == (
        adopted.text,
        "null",
        Proof.UNCHECKED,
    )
    manifest = parse_manifest(blob(release, "manifest.json").decode())
    (dataset,) = manifest.datasets
    assert dataset.notes[-2:] == (f"{BLANK_NOTE}: 1.", f"{NULL_NOTE}: 1.")
    assert dataset.notes[:-2] == spec().notes


@cache
def seventy_six() -> ReleasePlanned:
    return planned(
        plan_release(inputs(checked_78().values(), datasets=before_decision_64((spec(),))))
    )


def released_editions() -> list[str]:
    return sorted(run.edition for run in ALL_RUNS_TO_FY2026)


def manifest_of(release: ReleasePlanned) -> Manifest:
    return parse_manifest(blob(release, "manifest.json").decode())


def both_files(release: ReleasePlanned) -> tuple[tuple[ReleaseRow, ...], ...]:
    return parquet_rows(release), decode_csv(blob(release, f"{DATASET}.csv"))


def by_key(rows: Iterable[ReleaseRow]) -> dict[ReleaseKey, ReleaseRow]:
    return {key_of(row): row for row in rows}


def test_the_plan_releases_76_editions_and_names_the_two_of_2006() -> None:
    checked = checked_78()
    assert sorted(checked) == [*PAGES_OF_2006, *released_editions()]
    for edition in released_editions():
        (parsed,) = checked[edition].parsed
        assert table_in(parsed)
    assert [e for e, each in checked.items() if not each.gate.passed] == list(PAGES_OF_2006)
    release = seventy_six()
    manifest = manifest_of(release)
    (dataset,) = manifest.datasets
    assert len(released_editions()) == 76
    assert dataset.editions == tuple(released_editions())
    for rows in both_files(release):
        assert sorted({row.edition_id for row in rows}) == released_editions()
        assert len(rows) == dataset.rows == 46_396
    assert manifest.withheld.editions == FY2007_BLOCKED
    assert release.plan.withheld == manifest.withheld
    blocked = [line for line in render_plan(release).splitlines() if line.startswith("blocked")]
    assert blocked == [f"blocked {DATASET} {edition}" for edition in PAGES_OF_2006]
    checks = pq.read_table(BufferReader(blob(release, f"{DATASET}.checks.parquet")))
    shas = {versions()[edition].sha256 for edition in released_editions()}
    assert set(checks.column("doc_sha256").to_pylist()) == shas


def test_the_plan_less_fy2008_q2_is_release_2026_12_11() -> None:
    release = seventy_six()
    sha = versions()[FY2008_Q2].sha256
    for rows in both_files(release):
        assert sum(row.edition_id == FY2008_Q2 for row in rows) == 600
    rows = [row for row in parquet_rows(release) if row.edition_id != FY2008_Q2]
    checks = pq.read_table(BufferReader(blob(release, f"{DATASET}.checks.parquet")))
    results = [tuple(result.values()) for result in checks.to_pylist()]
    kept = [result for result in results if result[0] != sha]
    assert len(results) - len(kept) == 279
    assert {
        f"{DATASET}.parquet": sha256(encode_parquet(rows)).hexdigest(),
        f"{DATASET}.csv": sha256(encode_csv(rows)).hexdigest(),
        f"{DATASET}.checks.parquet": sha256(encode_checks([CHECKS_HEADER, *kept])).hexdigest(),
    } == RELEASE_2026_12_11


def null_readings() -> list[str]:
    return [
        reading.id
        for file in repo().records.files
        if file.stem.startswith("qcmr_")
        for reading in file.readings
        if reading.table == TABLE
        and isinstance(reading, ReviewedReading)
        and reading.reading is None
    ]


def test_the_notes_count_the_blank_and_the_corrected_rows() -> None:
    assert null_readings() == []
    (dataset,) = manifest_of(seventy_six()).datasets
    assert dataset.notes == (*spec().notes, f"{BLANK_NOTE}: 12.", f"{CORRECTED_NOTE}: 10.")
    assert [note for note in dataset.notes if note.startswith(NULL_NOTE)] == []


def test_the_plan_of_the_76_tables_holds_no_null_reading_and_12_blank_rows() -> None:
    assert null_readings() == []
    for rows in both_files(seventy_six()):
        assert [row for row in rows if row.value is None and row.printed is not None] == []
        blank = [row for row in rows if row.value is None and row.printed is None]
        assert len(blank) == 12
        assert {row.edition_id for row in blank} <= set(FY2010)
        assert {(row.printed, row.review_id) for row in blank} == {(None, None)}


def test_no_file_of_the_plan_of_the_76_tables_holds_a_withheld_cell() -> None:
    assert len(DECISION_32) == 48
    cells = cells_of(seventy_six())
    assert cells & DECISION_32 == set()
    assert cells & WITHHELD == set()
    assert {edition for edition, _, _ in cells} == set(released_editions())
    assert {(edition, row, "actual_total") for edition, row, _ in DECISION_32} <= cells


CORRECTED = {
    ("dept=phl_dept_city_planning_commission", "adopted_total"): (
        Decimal(53),
        "63",
        "qcmr_2007_12_31_city_planning_commission_adopted_total",
    ),
    ("dept=phl_dept_human_services", "actual_general"): (
        Decimal(1756),
        "1,766",
        "qcmr_2007_12_31_human_services_actual_general",
    ),
    ("dept=phl_dept_mayors_office", "actual_total"): (
        Decimal(57),
        "67",
        "qcmr_2007_12_31_mayors_office_actual_total",
    ),
}


def test_the_rows_of_fy2008_q2_are_600_with_a_value_and_10_corrected() -> None:
    forty = {
        (str(row), column): (
            Decimal(value.replace(",", "")),
            seen,
            Reading.REVIEWED if kind == "reading" else Reading.CORRECTED,
            record_id(row, column),
        )
        for row, cells in FORTY.items()
        for column, _, _, seen, value, kind in cells
    }
    for rows in both_files(seventy_six()):
        q2 = [row for row in rows if row.edition_id == FY2008_Q2]
        assert len(q2) == 600
        assert [row for row in q2 if row.value is None] == []
        assert {
            (row.row_key, row.column): (row.value, row.printed, row.reading, row.review_id)
            for row in q2
            if (row.row_key, row.column) in forty
        } == forty
        corrected = {
            (row.row_key, row.column): (row.value, row.printed, row.review_id)
            for row in q2
            if row.reading is Reading.CORRECTED
        }
        assert len(corrected) == 10
        assert {key: corrected[key] for key in CORRECTED} == CORRECTED
        assert {
            (row.row_key, row.column): row.proof for row in q2 if row.reading is Reading.CORRECTED
        } == {
            key: Proof.ACKNOWLEDGED
            if key[1] in ("adopted_total", "actual_total")
            else Proof.ARITHMETIC
            for key in corrected
        }


def test_each_row_of_fy2008_q2_has_the_proof_its_checks_give() -> None:
    edition = checked_78()[FY2008_Q2]
    covered = dict(edition.gate.covered)
    reads: dict[tuple[str, str], list[Result]] = {}
    for result in edition.report.results:
        for operand in (result.total, *result.parts):
            reads.setdefault((str(operand.row), operand.column), []).append(result)
    for rows in both_files(seventy_six()):
        q2 = [row for row in rows if row.edition_id == FY2008_Q2]
        counts = Counter(row.proof for row in q2)
        for row in q2:
            results = reads.get((row.row_key, row.column), [])
            passed = sorted({r.key.check_id for r in results if r.outcome is Outcome.PASS})
            failing = [r for r in results if r.outcome in (Outcome.FAIL, Outcome.MISSING_TOTAL)]
            acked = sorted({covered[r] for r in failing if r in covered})
            open_failure = any(r not in covered for r in failing)
            if row.value is None:
                proof = Proof.UNCHECKED
            elif acked and not open_failure:
                proof = Proof.ACKNOWLEDGED
            elif passed and row.reading is Reading.DIRECT and row.word_source is SourceKind.OCR:
                proof = Proof.OCR_ARITHMETIC
            elif passed:
                proof = Proof.ARITHMETIC
            else:
                proof = Proof.UNCHECKED
            assert row.proof == proof, (row.row_key, row.column)
            assert row.check_ids == (",".join(passed) if row.value is not None else ""), row
            assert row.ack_ids == ",".join(acked), row
        assert counts == {
            Proof.OCR_ARITHMETIC: 393,
            Proof.ARITHMETIC: 95,
            Proof.ACKNOWLEDGED: 112,
        }
        assert {row.ack_ids for row in q2 if row.proof is Proof.ACKNOWLEDGED} == {ACK_ID}


def test_the_plan_of_the_76_tables_holds_the_rows_of_the_plan_of_the_20_tables() -> None:
    editions = {run.edition for run in RUNS_TO_FY2026}
    newer = [row for row in parquet_rows(seventy_six()) if row.edition_id in editions]
    assert newer == list(parquet_rows(twenty()))


def test_the_plan_of_the_76_tables_gives_the_pinned_data_files() -> None:
    files = {file.path: str(file.sha256) for file in seventy_six().plan.files}
    assert {path: files[path] for path in PINNED_76_DATA_FILES} == PINNED_76_DATA_FILES
    hashed = {path: sha256(blob(seventy_six(), path)).hexdigest() for path in PINNED_76_DATA_FILES}
    assert hashed == PINNED_76_DATA_FILES


def left_out(
    edition: str, parsed: list[ParsedDocument]
) -> tuple[dict[str, CheckedEdition], ReleasePlanned, ReleasePlanned]:
    every = check_all(parsed, repo())
    checked = {
        edition_id(each): each
        for each in every
        if each.dataset == DATASET and edition_id(each) in EDITIONS_OF_THE_PINS
    }
    assert sorted(checked) == [*PAGES_OF_2006, *released_editions()]
    stopped = sorted(e for e, each in checked.items() if not each.gate.passed)
    assert stopped == [*PAGES_OF_2006, edition]
    datasets = before_decision_64((spec(),))
    first = planned(plan_release(inputs(checked.values(), datasets=datasets)))
    later = planned(
        plan_release(inputs(checked.values(), previous_of(seventy_six()), NEXT, datasets))
    )
    for release in (first, later):
        assert release.plan.withheld.editions == (
            *FY2007_BLOCKED,
            BlockedEdition(DATASET, edition),
        )
        assert manifest_of(release).withheld == release.plan.withheld
    return checked, first, later


def assert_left_out_and_the_others_written(
    edition: str, first: ReleasePlanned, later: ReleasePlanned
) -> None:
    every = by_key(parquet_rows(seventy_six()))
    others = {key: row for key, row in every.items() if key.edition_id != edition}
    for rows in both_files(first):
        assert {key: replace(row, is_canonical=False) for key, row in by_key(rows).items()} == {
            key: replace(row, is_canonical=False) for key, row in others.items()
        }
    (dataset,) = manifest_of(first).datasets
    assert dataset.editions == tuple(e for e in released_editions() if e != edition)
    for rows in both_files(later):
        assert by_key(rows) == every
    assert later.plan.diff == RowDiff((), (), (), (), ())


def test_an_indexed_edition_with_no_parse_is_left_out_by_name() -> None:
    parsed = [parsed_document(run.edition) for run in ALL_RUNS_TO_FY2026 if run.edition != DROPPED]
    checked, first, later = left_out(DROPPED, parsed)
    sha8 = versions()[DROPPED].sha256[:8]
    assert checked[DROPPED].parsed == ()
    assert [(f.code, f.subject) for f in checked[DROPPED].gate.findings] == [
        ("not_parsed", f"{sha8}:{TABLE}")
    ]
    assert f"blocked {DATASET} {DROPPED}" in render_plan(first).splitlines()
    assert_left_out_and_the_others_written(DROPPED, first, later)


def test_an_edition_that_waits_for_ocr_is_left_out_and_the_others_release() -> None:
    index, records = repo().index, repo().records
    pages = {
        version.sha256: ocr_pages(
            records_for(records, version.sha256, version.edition.period).of_tables(
                frozenset({TABLE})
            )
        )
        for version in index.versions
        if version.edition.series == "qcmr"
    }
    archived = frozenset(page.key for each in pages.values() for page in each)
    assert len(archived) == 60
    scan = versions()[SCAN]
    lacking = pages[scan.sha256][1]
    plan = plan_parse(ParseSnapshot(index, records, frozenset(), "tool", archived - {lacking.key}))
    waiting = [
        each for each in plan.waiting if each.version.sha256 in pages and each.table == TABLE
    ]
    assert [each.version for each in waiting] == [scan]
    editions = {version.sha256: edition for edition, version in versions().items()}
    jobs = [editions[job.doc_sha256] for job in plan.parse if job.table == TABLE]
    parsed = [
        read_as_the_run_does(edition, TABLE) if edition in FY2007 else parsed_document(edition)
        for edition in jobs
    ]
    checked, first, later = left_out(SCAN, [*parsed, *waiting])
    assert [(f.code, f.subject) for f in checked[SCAN].gate.findings] == [
        ("ocr_missing", f"{scan.sha256[:8]}:p{lacking.number}")
    ]
    assert_left_out_and_the_others_written(SCAN, first, later)

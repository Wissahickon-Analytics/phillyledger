import csv
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import replace
from decimal import Decimal
from functools import cache
from hashlib import sha256
from io import StringIO
from re import findall, split

import pytest
from packages.datadesk.tests.core.residency import SERIES as RESIDENCY
from packages.datadesk.tests.core.test_release_plan import (
    blob,
    inputs,
    planned,
    previous_of,
)
from tests.bib_statements import DATASET as STATEMENTS
from tests.bib_statements import SCHEDULE, SUMMARY, VALUES, every_book, evidence
from tests.collections_reports import archived
from tests.supp_tables import REPORTS, report
from tests.tax_reports import BIRT, SALES
from tests.test_bib_history_checks import checked as bib_texts
from tests.test_bib_history_release_plan import PINNED_DATA_FILES as BIB_DATA_FILES
from tests.test_bib_history_release_plan import release as release_2026_12_15
from tests.test_bib_history_scans import checked_scans as bib_scans
from tests.test_collections_common import CITY, SCHOOL
from tests.test_fy2007_pages import FY2007, JUNE, MARCH, PAGES, checked_fy2007
from tests.test_fy2013_counts import FY2013, before_decision_64, record_of_fy2013
from tests.test_fy2013_counts import listed as listed_counts_of_fy2013
from tests.test_panel_batch import cells_of
from tests.test_panel_reads import (
    FY2008,
    PANEL,
    SHADED,
    batch_cells,
    made_up_fourth_batch,
    o2_of_fy2008_q1,
    readings_of,
    unread_checked,
    with_records,
)
from tests.test_positions_checks import checked_81
from tests.test_positions_names import as_number
from tests.test_positions_release_plan import (
    BLANK_NOTE,
    CORRECTED_NOTE,
    NULL_NOTE,
    PINNED_76_DATA_FILES,
    UNTESTED_NOTE,
    manifest_of,
)
from tests.test_qcmr_names import (
    BLOCKED,
    DATASET_OF,
    FY2008_Q2,
    OBLIGATIONS,
    PERSONAL_SERVICES,
    document_of,
    fixture_checked,
    fixture_documents,
    gated,
    held_o3_checked,
    notes,
    panel,
    repo,
    scale_of,
    to_fy2026,
)
from tests.test_registry_data import REPO
from tests.test_september_2026 import EDITION as SEPTEMBER_2026
from tests.test_september_2026 import JUNE as JUNE_2026
from tests.test_september_2026 import (
    O3_LISTED,
    P1_LISTED,
    compared_with_earlier,
    listed,
    listed_differences,
    number,
)
from tests.wage_reports import WAGE

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import Gate
from checkedtables.checks.engine import Outcome
from checkedtables.kinds import Grade, SourceKind
from checkedtables.records import PanelReading
from datadesk.core.checks.run import CheckedEdition, check_all, with_cells
from datadesk.core.panel.cells import record_reads
from datadesk.core.panel.reads import CellName
from datadesk.core.panel.rule import named
from datadesk.core.release.diff import ReleaseKey, diff_rows, key_of
from datadesk.core.release.encode import decode_csv, decode_parquet, encode_csv
from datadesk.core.release.plan import ReleaseBlocked, ReleasePlanned, plan_release
from datadesk.core.release.proof import Proof
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.tables.rtt import DATASET as TRANSFER
from datadesk.shell.report import render_plan
from phillyledger.manifest import BlockedEdition, ReleaseId, WithheldCells

PAGE = "batch_2.md"
P1, BIB, CASH = "qcmr_positions", "bib_obligation_history", "qcmr_cash"
SUPPLEMENTAL = "supplemental_operating"
PUBLISHED = (P1, BIB)
NEW = (CASH, OBLIGATIONS, PERSONAL_SERVICES)
ARCHIVED_EDITIONS = Counter(
    {CITY: 147, SCHOOL: 145, BIRT: 6, SALES: 7, RESIDENCY: 4, TRANSFER: 60, WAGE: 108}
)
DATASETS = tuple(sorted((*PUBLISHED, *NEW)))
# One of the five gates that decision 48 held still stops, and FY2008_GATES in
# tests/test_obligations_checks.py pins what stops it.
OF_FY2007 = {(P1, edition) for edition in PAGES}
HELD = BLOCKED | OF_FY2007
# Nothing was spent in the fund of pages 77 and 78, and no acknowledgment takes that finding.
FY2012 = "supplemental:2012-06-30:none"
LATER = ReleaseId("2026.12.03")
# S8-B acknowledges the City's own sums of Table O-2 in FY2018 Q3 (fact 15).
BROKEN = (OBLIGATIONS, "qcmr:2018-03-31:none")
FILES_2026_12_28 = {
    "qcmr_cash.parquet": "197a0bd825ffd10d12df93a50053d66a65f4fb1e8526726e07ed253a38564ddd",
    "qcmr_cash.csv": "0b74ad7fd09088e1e232261024f24f64f2e1138585123f3299310ee6da8f3ee1",
    "qcmr_cash.checks.parquet": "d79d0148c73015eb77059fd5f43887f0fba110fd7738a2d9e9b43a07df3bbe6b",
    "qcmr_obligations.parquet": "b5ea32791920ebc471997236cc2b14d192d1964abf3c3b37a3775b567c113cab",
    "qcmr_obligations.csv": "55b44a5e20e821a94cf17c2ecd38c86ec272591be368db60b50d2b91f84f7aee",
    "qcmr_obligations.checks.parquet": (
        "4366874e1d1f0a00070aa70f15cb5f72e9c89909ec5960114b24ed5870151158"
    ),
}
O3_FILES_2026_12_28 = {
    "qcmr_personal_services.parquet": (
        "98268a7421c6194cb835865270bce04ba7f16a7c167d8ec11a93fb29eb87812d"
    ),
    "qcmr_personal_services.csv": (
        "998cc1baab40434382b3c6f16745bbf891eb3fc94c2b43867cc8edc94be17248"
    ),
    "qcmr_personal_services.checks.parquet": (
        "f093e5cc4856e7a4ddfd59f4e354f3a951be3c645684c973ffd29b3d47072f24"
    ),
}
# The release's own rows of the 17 older editions of Table O-3 that CI reads, as `encode_csv` writes
# them with is_canonical false, since a plan of fewer editions marks other rows.
O3_ROWS_2026_12_28 = "baf658ec65294e372316c6f151a282cd93be39bfdec4e8b86240e39a28bdcf0b"
FILES_2026_12_29 = {
    **BIB_DATA_FILES,
    "qcmr_cash.parquet": "856bcb79587cc1efa0428fb6b95a73bfa5282cc5296907246090c120178888b8",
    "qcmr_cash.csv": "381a02886f4cf77a59410f9f73a7d3313203cbfbda25a3ae5666fa9d47e3e9bd",
    "qcmr_cash.checks.parquet": "03acec49b64cb137654886e7e5fe30b0a10a99b43c8c7a6667a8c0a98b52884b",
    "qcmr_obligations.parquet": "1f9d6288536e18ce8ef1db80fbc7a0b577fde33c83631469753c275109948924",
    "qcmr_obligations.csv": "10e762f38813cd4f2fc9045f0b4e9d0c02742c9da4c7f47ddbdc8ccc503b7412",
    "qcmr_obligations.checks.parquet": (
        "577f653e06b3581e5bd75915c8c9c11c23ff33a7ca2f719993b6cfe7ea61d7c9"
    ),
    "qcmr_positions.parquet": "273fdb47fec987236e069a707a0fd74ca26fee477d037a354ca767cfbf1dffa8",
    "qcmr_positions.csv": "eef9b47d93de8ea082af96c86b1b381ec35a4fd1f9efc1bddc480f29b5aaedad",
    "qcmr_positions.checks.parquet": (
        "c0d43aa75f2e34684b356a2bd971e1a435537cbcb52235ffdec3a5b14467b49d"
    ),
}
O3_FILES_2026_12_29 = {
    "qcmr_personal_services.parquet": (
        "61bf2049b67c44261a88925011d7d6250f695a0b87dc21f79d5becd1b394b8f5"
    ),
    "qcmr_personal_services.csv": (
        "85a1837b77ce7c1db23c0157907d6544d99e053281f7b215e67a904e5f1367c7"
    ),
    "qcmr_personal_services.checks.parquet": (
        "5b3bfbcaec1127afdc16302c794cf6d266e227978bd48addbfbbad5a50f828c5"
    ),
}
# As O3_ROWS_2026_12_28, with September 2026: 18 editions.
O3_ROWS_2026_12_29 = "7ec52e0f57631abece8cd14158567c0c3d783b4490242cf46548aab33bb819e8"

rows_of_parquet, rows_of_csv = cache(decode_parquet), cache(decode_csv)


def parquet_rows(release: ReleasePlanned, dataset: str) -> tuple[ReleaseRow, ...]:
    return rows_of_parquet(blob(release, f"{dataset}.parquet"))


def rows_files(release: ReleasePlanned, dataset: str) -> tuple[tuple[ReleaseRow, ...], ...]:
    places = repo().catalog.dataset(dataset).value_places
    return parquet_rows(release, dataset), rows_of_csv(blob(release, f"{dataset}.csv"), places)


def listed_as_regraded() -> list[dict[str, str]]:
    path = REPO / "docs/evidence/fy2007/regraded.tsv"
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def before_decision_67(checked: Iterable[CheckedEdition]) -> tuple[CheckedEdition, ...]:
    regraded = {line["review_id"] for line in listed_as_regraded()}
    found = []
    for edition in checked:
        cells = {
            at: replace(cell, reading=Reading.PANEL_UNCERTAIN)
            for at, cell in cells_of(edition).values()
            if isinstance(cell, Amount) and cell.review_id in regraded
        }
        found.append(with_cells(edition, cells) if cells else edition)
    return tuple(found)


def before_the_reports_of_2007(checked: Iterable[CheckedEdition]) -> tuple[CheckedEdition, ...]:
    return tuple(each for each in checked if each.version.edition.id() not in {MARCH, JUNE})


def corpus(qcmr: Iterable[CheckedEdition]) -> tuple[CheckedEdition, ...]:
    fy2007 = (each for each in checked_fy2007() if each.dataset != P1)
    books = (*bib_texts().values(), *bib_scans().values())
    return (*checked_81().values(), *books, *fy2007, *qcmr)


def previous_rows() -> tuple[ReleaseRow, ...]:
    return tuple(
        row for dataset in PUBLISHED for row in parquet_rows(release_2026_12_15(), dataset)
    )


def planned_as_graded(checked: Iterable[CheckedEdition]) -> ReleasePlanned:
    previous = previous_of(release_2026_12_15(), previous_rows())
    datasets = before_decision_64(repo().catalog.datasets)
    return planned(plan_release(inputs(checked, previous, LATER, datasets, notes(), panel())))


def planned_on_2026_12_15(checked: Iterable[CheckedEdition]) -> ReleasePlanned:
    return planned_as_graded(before_decision_67(before_the_reports_of_2007(checked)))


@cache
def release_with_2007() -> ReleasePlanned:
    return planned_as_graded(corpus(fixture_checked()))


@cache
def regraded_release() -> ReleasePlanned:
    return planned_as_graded(before_the_reports_of_2007(corpus(fixture_checked())))


@cache
def fixture_release() -> ReleasePlanned:
    return planned_on_2026_12_15(corpus(fixture_checked()))


@cache
def fixture_release_to_fy2026() -> ReleasePlanned:
    return planned_on_2026_12_15(to_fy2026(corpus(fixture_checked())))


def gates(checked: Iterable[CheckedEdition]) -> dict[tuple[str, str], bool]:
    return {(each.dataset, each.version.edition.id()): each.gate.passed for each in checked}


def assert_each_passing_gate_releases_and_the_others_are_left_out(
    checked: tuple[CheckedEdition, ...], release: ReleasePlanned, held: frozenset[tuple[str, str]]
) -> None:
    passed = gates(checked)
    assert {gate for gate, passes in passed.items() if not passes} == held
    manifest = manifest_of(release)
    assert manifest.withheld.editions == tuple(BlockedEdition(*gate) for gate in sorted(held))
    assert release.plan.withheld == manifest.withheld
    assert manifest.previous == manifest_of(release_2026_12_15()).release_id
    lines = render_plan(release).splitlines()
    assert {line for line in lines if line.startswith("blocked ")} == {
        f"blocked {dataset} {edition}" for dataset, edition in held
    }
    assert [dataset.id for dataset in manifest.datasets] == sorted({d for d, _ in passed})
    for dataset in manifest.datasets:
        released = sorted(e for (d, e), passes in passed.items() if d == dataset.id and passes)
        assert dataset.editions == tuple(released), dataset.id
        for rows in rows_files(release, dataset.id):
            assert len(rows) == dataset.rows, dataset.id
            assert sorted({row.edition_id for row in rows}) == released, dataset.id
        for gate in held & BLOCKED:
            if gate[0] == dataset.id:
                assert [note for note in dataset.notes if gate[1] in note], gate
        left_out = [note for note in dataset.notes if "withheld, so this release" in note]
        assert not [e for e in dataset.editions if any(e in note for note in left_out)], dataset.id


def assert_it_holds_the_pinned_files(release: ReleasePlanned, pinned: dict[str, str]) -> None:
    files = {file.path: str(file.sha256) for file in release.plan.files}
    assert {path: files[path] for path in pinned} == pinned
    assert {path: sha256(blob(release, path)).hexdigest() for path in pinned} == pinned


def assert_the_published_datasets_keep_their_files_and_the_new_ones_are_added(
    release: ReleasePlanned,
) -> None:
    assert_it_holds_the_pinned_files(release, {**PINNED_76_DATA_FILES, **BIB_DATA_FILES})
    for dataset in PUBLISHED:
        assert parquet_rows(release, dataset) == parquet_rows(release_2026_12_15(), dataset)
    diff = release.plan.diff
    assert (diff.removed, diff.value_changed, diff.entity_changed, diff.key_changed) == ((),) * 4
    added = {key_of(row) for dataset in NEW for row in parquet_rows(release, dataset)}
    assert {change.key for change in diff.added} == added
    assert {change.before for change in diff.added} == {None}


def held_corpus() -> tuple[CheckedEdition, ...]:
    others = tuple(each for each in fixture_checked() if each.dataset != PERSONAL_SERVICES)
    return corpus((*others, *held_o3_checked()))


@cache
def held_release_with_2007() -> ReleasePlanned:
    return planned_as_graded(held_corpus())


@cache
def held_release() -> ReleasePlanned:
    return planned_on_2026_12_15(held_corpus())


@cache
def held_release_to_fy2026() -> ReleasePlanned:
    return planned_on_2026_12_15(to_fy2026(held_corpus()))


def rows_added_by_step_10(release: ReleasePlanned) -> dict[str, int]:
    return Counter(
        row.edition_id
        for dataset in (BIRT, TRANSFER, SALES, WAGE, RESIDENCY)
        for row in parquet_rows(release, dataset)
    )


def listed_as_added_by_step_10() -> dict[str, int]:
    page = (REPO / "docs/evidence/step-10/release-diff.md").read_text(encoding="utf-8")
    lines = findall(r"(?m)^\| `(\S+)` \| ([\d,]+) \|$", page)
    return {edition: int(rows.replace(",", "")) for edition, rows in lines}


def listed_as_added_by_step_12() -> dict[tuple[str, str], int]:
    page = (REPO / "docs/evidence/step-12/release-operating.md").read_text(encoding="utf-8")
    lines = findall(r"(?m)^\| `(supplemental:\S+)` \| ([\d, |]+) \|$", page)
    (head,) = findall(r"(?m)^\| Report \| (.+) \| Added rows \|$", page)
    tables = [name.strip("`") for name in head.split(" | ")]
    return {
        (edition, table): int(rows.replace(",", ""))
        for edition, cells in lines
        for table, rows in zip(tables, cells.split(" | ")[:-1], strict=True)
    }


def cells_of_the_statement_pages() -> Counter[tuple[str, str]]:
    cells: Counter[tuple[str, str]] = Counter()
    for line in evidence("step-11/pages.tsv"):
        cells[line["edition"], line["table"]] += len(VALUES) * int(line["rows"])
    return cells


@pytest.mark.enable_socket
def test_every_edition_of_every_dataset_releases() -> None:
    every = {(each.dataset, each.version.edition.id()) for each in check_all([], repo())}
    assert len(every) == 343 + ARCHIVED_EDITIONS.total() + 19 + 23
    read = (edition for series in ARCHIVED_EDITIONS for edition in archived(series).values())
    checked = (*held_corpus(), *read, *every_book().values(), *map(report, REPORTS))
    assert sorted(gates(checked)) == sorted(every)
    assert Counter(d for (d, _), passes in gates(checked).items() if passes) == {
        P1: 79,
        BIB: 19,
        CASH: 81,
        OBLIGATIONS: 80,
        PERSONAL_SERVICES: 81,
        STATEMENTS: 19,
        SUPPLEMENTAL: 22,
        **ARCHIVED_EDITIONS,
    }
    release = planned_as_graded(checked)
    assert_each_passing_gate_releases_and_the_others_are_left_out(
        checked, release, HELD | {(SUPPLEMENTAL, FY2012)}
    )
    assert rows_added_by_step_10(release) == listed_as_added_by_step_10()
    statements = parquet_rows(release, STATEMENTS)
    assert Counter(row.table for row in statements) == {SUMMARY: 52_224, SCHEDULE: 50_838}
    assert Counter((row.edition_id, row.table) for row in statements) == (
        cells_of_the_statement_pages()
    )
    operating = parquet_rows(release, SUPPLEMENTAL)
    assert Counter((row.edition_id, row.table) for row in operating) == listed_as_added_by_step_12()
    before = held_release_to_fy2026()
    assert_the_published_datasets_keep_their_files_and_the_new_ones_are_added(before)
    assert_it_holds_the_pinned_files(before, {**FILES_2026_12_28, **O3_FILES_2026_12_28})


NO_WORD_NOTE = (
    "Rows of a cell where OCR read no word, so printed is null and review_id names the record "
    "that reads the cell or leaves it with no value"
)
PANEL_NOTES = {
    Reading.PANEL_PROVEN: "Rows whose value the panel rule took from blind reads",
    Reading.PANEL_AGREED: "Rows whose value the panel rule took from blind reads",
    Reading.PANEL_UNCERTAIN: "Rows whose value the panel rule could not settle",
}


def counted_panel_notes(rows: Iterable[ReleaseRow]) -> list[tuple[str, str]]:
    counts = Counter(row.reading for row in rows)
    return [
        (text, f"reading is {grade} and review_id names the record: {counts[grade]}.")
        for grade, text in PANEL_NOTES.items()
        if counts[grade]
    ]


def counted_notes(rows: Iterable[ReleaseRow]) -> list[str]:
    counts: Counter[str] = Counter()
    for row in rows:
        if row.review_id is not None and row.printed is None:
            counts[NO_WORD_NOTE] += 1
        elif row.value is None:
            counts[BLANK_NOTE if row.review_id is None else NULL_NOTE] += 1
        if row.reading is Reading.CORRECTED:
            counts[CORRECTED_NOTE] += 1
        elif row.reading is Reading.UNTESTED:
            counts[UNTESTED_NOTE] += 1
    order = (BLANK_NOTE, NULL_NOTE, NO_WORD_NOTE, CORRECTED_NOTE, UNTESTED_NOTE)
    return [f"{note}: {counts[note]}." for note in order if counts[note]]


@pytest.mark.enable_socket
def test_the_notes_of_every_dataset_count_its_rows_in_the_new_words() -> None:
    release = held_release_with_2007()
    datasets = manifest_of(release).datasets
    assert [dataset.id for dataset in datasets] == list(DATASETS)
    for dataset in datasets:
        for rows in rows_files(release, dataset.id):
            told = [note for note in dataset.notes if note.startswith("Rows ")]
            counted, paneled = counted_notes(rows), counted_panel_notes(rows)
            assert told[: len(counted)] == counted
            assert len(told) == len(counted) + len(paneled)
            for note, (text, tail) in zip(told[len(counted) :], paneled, strict=True):
                assert note.startswith(text)
                assert tail in note
        assert not [note for note in dataset.notes if "read on the page" in note], dataset.id
    corrected = {
        dataset.id
        for dataset in datasets
        if any(note.startswith(CORRECTED_NOTE) for note in dataset.notes)
    }
    assert corrected == set(DATASETS)
    untested = [d.id for d in datasets if any(n.startswith(UNTESTED_NOTE) for n in d.notes)]
    assert untested == [CASH]


def test_every_edition_of_the_fixtures_releases_but_the_held_gates() -> None:
    checked = corpus(fixture_checked())
    assert Counter(d for (d, _), passes in gates(checked).items() if passes) == {
        P1: 79,
        BIB: 19,
        CASH: 81,
        OBLIGATIONS: 80,
        PERSONAL_SERVICES: 19,
    }
    release = release_with_2007()
    assert_each_passing_gate_releases_and_the_others_are_left_out(checked, release, HELD)
    assert_the_published_datasets_keep_their_files_and_the_new_ones_are_added(
        fixture_release_to_fy2026()
    )


def counts_of_the_page() -> dict[tuple[str, str], tuple[int, ...]]:
    lines = (PANEL / PAGE).read_text(encoding="utf-8").splitlines()
    table = [line.strip("| ").split(" | ") for line in lines if line.startswith("| `qcmr_")]
    return {
        (dataset.strip("`"), edition.strip("`")): tuple(
            int(count.replace(",", "")) for count in counts
        )
        for dataset, edition, *counts in table
    }


def subject_of(row: ReleaseRow) -> tuple[object, ...]:
    return (
        *(row.table, row.table_instance, row.row_key, row.kind, row.version),
        *(row.window, row.period_start, row.period_end),
    )


def test_the_second_batch_adds_the_rows_of_its_page_and_changes_no_other() -> None:
    earlier = planned_on_2026_12_15(corpus(unread_checked(2)))
    before, after = (
        {key_of(row): row for dataset in DATASETS for row in parquet_rows(release, dataset)}
        for release in (earlier, fixture_release())
    )
    diff = diff_rows(tuple(before.values()), tuple(after.values()))
    assert (diff.removed, diff.value_changed, diff.entity_changed, diff.key_changed) == ((),) * 4
    kept = {key: replace(after[key], is_canonical=row.is_canonical) for key, row in before.items()}
    assert kept == before
    added = [after[change.key] for change in diff.added]
    superseded = [row for key, row in before.items() if after[key] != row]
    assert superseded and all(row.is_canonical for row in superseded)
    newest = {subject_of(row) for row in added if row.is_canonical}
    assert {subject_of(row) for row in superseded} <= newest
    counts = counts_of_the_page()
    assert counts.keys() == {(OBLIGATIONS, FY2008_Q2), (PERSONAL_SERVICES, FY2008_Q2)}
    rows = Counter((row.dataset, row.edition_id) for row in added)
    assert rows == {edition: told[-1] for edition, told in counts.items()}
    grades = Counter((row.dataset, row.reading) for row in added)
    for (dataset, _), told in counts.items():
        assert tuple(grades[dataset, reading] for reading in PANEL_NOTES) == told[:3], dataset


def listed_of_fy2007(heading: str) -> list[tuple[str, ...]]:
    return listed("release.md", heading, "fy2007")


def test_release_adds_the_listed_editions() -> None:
    rows = [row for dataset in DATASETS for row in parquet_rows(release_with_2007(), dataset)]
    added = Counter((row.dataset, row.edition_id) for row in rows if row.edition_id in FY2007)
    assert added == {
        (dataset, edition): int(number(count))
        for heading in ("The rows of the reports of 2006", "The rows of the reports of 2007")
        for dataset, edition, count in listed_of_fy2007(heading)
    }
    assert added.keys() == {(dataset, edition) for dataset in NEW for edition in FY2007} | {
        (P1, edition) for edition in (MARCH, JUNE)
    }


def test_notes_name_each_held_fy2007_edition() -> None:
    held = "withheld, so this release holds no row of them. "
    for dataset in manifest_of(release_with_2007()).datasets:
        reasons = {
            edition: note.partition(held)[2]
            for edition in FY2007
            for note in dataset.notes
            if edition in note and held in note
        }
        left_out = {edition for name, edition in OF_FY2007 if name == dataset.id}
        assert reasons.keys() == left_out, dataset.id
        assert all(reasons.values()), dataset.id


def test_notes_name_each_sum_of_fy2007_that_fails() -> None:
    notes_of = {each.id: each.notes for each in manifest_of(release_with_2007()).datasets}
    failing: dict[str, set[str]] = {}
    for own in checked_fy2007():
        if own.dataset == P1 and own.version.edition.id() in PAGES:
            continue
        sums = [each for each in own.report.results if each.outcome is Outcome.FAIL]
        failing.setdefault(own.dataset, set()).update(
            f"{own.version.edition.id()} {named(each)}, residual {each.residual}" for each in sums
        )
    assert {name: len(sums) for name, sums in failing.items()} == {
        P1: 0,
        CASH: 0,
        OBLIGATIONS: 21,
        PERSONAL_SERVICES: 16,
    }
    for name, sums in failing.items():
        told = [
            f"{edition} {each}"
            for note in notes_of[name]
            for edition, tail in zip(
                findall(r"qcmr:\d{4}-\d\d-\d\d:none", note),
                split(r"qcmr:\d{4}-\d\d-\d\d:none", note)[1:],
                strict=True,
            )
            if edition in FY2007
            for each in findall(r"\w+ of \S+ in \w+, residual -?\d+(?:\.\d+)?", tail)
        ]
        assert sorted(told) == sorted(sums), name


Rows = tuple[ReleaseRow, ...]


def without_and_with(
    before: ReleasePlanned, after: ReleasePlanned, datasets: Iterable[str] = DATASETS
) -> Iterator[tuple[Rows, Rows]]:
    for dataset in datasets:
        path = f"{dataset}.parquet"
        yield decode_parquet(blob(before, path)), decode_parquet(blob(after, path))


def test_release_adds_the_listed_rows_of_september_2026() -> None:
    added: list[ReleaseRow] = []
    for before, after in without_and_with(fixture_release_to_fy2026(), fixture_release()):
        diff = diff_rows(before, after)
        moved = (diff.removed, diff.value_changed, diff.entity_changed, diff.key_changed)
        assert moved == ((),) * 4
        rows = {key_of(row): row for row in after}
        added += [rows[change.key] for change in diff.added]
    assert {row.edition_id for row in added} == {SEPTEMBER_2026}
    assert {(row.word_source, row.reading) for row in added} == {
        (SourceKind.TEXT_LAYER, Reading.DIRECT)
    }
    by_dataset = Counter((row.dataset, row.edition_id) for row in added)
    assert by_dataset == {
        (dataset, edition): int(number(count))
        for dataset, edition, count in listed("release.md", "The rows it adds")
    }
    assert Counter((row.dataset, row.table, row.column) for row in added) == {
        (dataset, table, column): int(number(count))
        for dataset, table, column, count in listed("release.md", "The rows of each column")
    }
    unchecked = [row for row in added if row.proof is not Proof.ARITHMETIC]
    assert (len(added), len(unchecked)) == (4_035, 43)
    assert {(row.dataset, row.proof, row.value, row.printed) for row in unchecked} == {
        (CASH, Proof.UNCHECKED, None, None)
    }


def assert_september_2026_moves_the_listed_marks_alone(pairs: Iterable[tuple[Rows, Rows]]) -> None:
    lost: Counter[tuple[str, str, str]] = Counter()
    for older, newer in pairs:
        rows = {key_of(row): row for row in newer}
        for row in older:
            new = rows.pop(key_of(row))
            if new != row:
                assert (row.is_canonical, new.is_canonical) == (True, False), key_of(row)
                assert replace(new, is_canonical=True) == row, key_of(row)
                lost[row.dataset, row.edition_id, row.column] += 1
        assert {(row.edition_id, row.is_canonical) for row in rows.values()} <= {
            (SEPTEMBER_2026, True)
        }
    assert lost == {
        (dataset, edition, column): int(number(count))
        for dataset, edition, column, count in listed("release.md", "The rows that lose the mark")
    }
    assert lost == {
        (PERSONAL_SERVICES, JUNE_2026, "actual_fy1"): 183,
        (PERSONAL_SERVICES, JUNE_2026, "actual_fy2"): 183,
    }


def listed_as_superseded() -> set[ReleaseKey]:
    path = REPO / "docs/evidence/fy2007/superseded.tsv"
    with path.open(encoding="utf-8", newline="") as file:
        return {ReleaseKey(**line) for line in csv.DictReader(file, delimiter="\t")}


def assert_the_reports_of_2007_add_their_rows_and_take_the_listed_marks_alone(
    before: ReleasePlanned, after: ReleasePlanned
) -> None:
    lost = set()
    for older, newer in without_and_with(before, after):
        rows = {key_of(row): row for row in newer}
        for row in older:
            new = rows.pop(key_of(row))
            if new != row:
                assert row.is_canonical, key_of(row)
                assert new == replace(row, is_canonical=False), key_of(row)
                lost.add(key_of(row))
        assert {row.edition_id for row in rows.values()} <= {MARCH, JUNE}
    assert lost == listed_as_superseded()
    assert Counter((key.dataset, key.edition_id, key.column) for key in lost) == {
        (dataset, edition, column): int(number(count))
        for dataset, edition, column, count in listed_of_fy2007(
            "The rows of 2006 that lose the mark"
        )
    }
    assert {key.edition_id for key in lost} <= set(PAGES)


def test_the_reports_of_2007_change_no_field_of_an_earlier_row_but_the_listed_marks() -> None:
    assert_the_reports_of_2007_add_their_rows_and_take_the_listed_marks_alone(
        regraded_release(), release_with_2007()
    )


@pytest.mark.enable_socket
def test_the_whole_release_loses_the_listed_marks_of_2006_alone() -> None:
    before = planned_as_graded(before_the_reports_of_2007(held_corpus()))
    assert_the_reports_of_2007_add_their_rows_and_take_the_listed_marks_alone(
        before, held_release_with_2007()
    )


def o3_without_and_with() -> Iterator[tuple[Rows, Rows]]:
    fixtures = [each for each in fixture_checked() if each.dataset == PERSONAL_SERVICES]
    after = (*fixtures, *gated([document_of(PERSONAL_SERVICES, JUNE_2026)]))
    spec = (repo().catalog.dataset(PERSONAL_SERVICES),)
    releases = (
        planned(plan_release(inputs(checked, None, LATER, spec, notes(), panel())))
        for checked in (to_fy2026(after), after)
    )
    yield from without_and_with(*releases, (PERSONAL_SERVICES,))


def digest_of_o3_rows(release: ReleasePlanned, with_june: Rows) -> str:
    june = [row for row in with_june if row.edition_id == JUNE_2026]
    rows = [
        replace(row, is_canonical=False)
        for row in (*parquet_rows(release, PERSONAL_SERVICES), *june)
    ]
    return sha256(encode_csv(rows)).hexdigest()


def test_without_september_2026_the_rows_are_those_of_release_2026_12_28() -> None:
    release = fixture_release_to_fy2026()
    assert_it_holds_the_pinned_files(release, FILES_2026_12_28)
    ((with_june, _),) = o3_without_and_with()
    assert digest_of_o3_rows(release, with_june) == O3_ROWS_2026_12_28


def test_september_2026_takes_the_mark_from_366_rows_of_june_2026() -> None:
    others = [dataset for dataset in DATASETS if dataset != PERSONAL_SERVICES]
    pairs = without_and_with(fixture_release_to_fy2026(), fixture_release(), others)
    assert_september_2026_moves_the_listed_marks_alone((*pairs, *o3_without_and_with()))


@pytest.mark.enable_socket
def test_no_other_field_of_an_earlier_row_changes() -> None:
    assert_september_2026_moves_the_listed_marks_alone(
        without_and_with(held_release_to_fy2026(), held_release())
    )


@pytest.mark.enable_socket
def test_the_listed_differences_are_the_series_results_that_fail() -> None:
    compared = compared_with_earlier(each for each in held_corpus() if each.dataset != BIB)
    assert {dataset: count for dataset, (count, _) in compared.items()} == {
        CASH: 0,
        OBLIGATIONS: 0,
        PERSONAL_SERVICES: 366,
        P1: 189,
    }
    apart = {dataset: found for dataset, (_, found) in compared.items() if found}
    assert apart == {
        PERSONAL_SERVICES: listed_differences(O3_LISTED),
        P1: listed_differences(P1_LISTED),
    }
    assert {dataset: len(found) for dataset, found in apart.items()} == {
        PERSONAL_SERVICES: 11,
        P1: 64,
    }


def assert_the_240_counts_leave_and_no_other_row_changes(
    checked: Iterable[CheckedEdition], before: ReleasePlanned
) -> None:
    rows = {dataset: parquet_rows(before, dataset) for dataset in DATASETS}
    lines = {
        (line["edition"], line["row_key"], line["column"]): line
        for line in listed_counts_of_fy2013()
    }

    def in_the_list(row: ReleaseRow) -> bool:
        return row.dataset == P1 and (row.edition_id, row.row_key, row.column) in lines

    leaving = [row for each in rows.values() for row in each if in_the_list(row)]
    assert len(leaving) == len(lines) == 240
    for row in leaving:
        line = lines[row.edition_id, row.row_key, row.column]
        assert (row.value, str(row.page)) == (as_number(line["before"]), line["page"])
        assert str(row.is_canonical).lower() == line["is_canonical"]
    assert sum(row.is_canonical for row in leaving) == 60
    built = inputs(
        checked,
        previous_of(before, [row for each in rows.values() for row in each]),
        ReleaseId("2026.12.04"),
        repo().catalog.datasets,
        notes(),
        panel(),
    )
    stopped = plan_release(built)
    assert isinstance(stopped, ReleaseBlocked)
    assert [finding.code for finding in stopped.findings] == ["diff_not_accepted"]
    diff = stopped.diff
    assert (diff.added, diff.removed, diff.value_changed, diff.entity_changed) == ((),) * 4
    assert [change.key for change in diff.key_changed] == sorted(key_of(row) for row in leaving)
    assert {change.after for change in diff.key_changed} == {None}
    after = planned(plan_release(replace(built, accepted_diff=diff.sha)))
    for dataset, held in rows.items():
        kept = tuple(row for row in held if not in_the_list(row))
        for written in rows_files(after, dataset):
            assert written == kept, dataset
    old, new = ({file.path: file.sha256 for file in each.plan.files} for each in (before, after))
    assert {path for path in old if old[path] != new[path]} == {
        f"{P1}.parquet",
        f"{P1}.csv",
        "manifest.json",
        "SHA256SUMS",
    }
    (added,) = set(manifest_of(after).withheld.cells) - set(manifest_of(before).withheld.cells)
    record = record_of_fy2013()
    assert added == WithheldCells(
        P1,
        tuple(str(row) for row in record.rows),
        ("prior_other", "prior_total"),
        FY2013,
        record.reason,
    )
    assert len(added.rows) == 30


def test_the_release_loses_the_240_counts_of_fy2013_and_no_other_row() -> None:
    before = fixture_release()
    assert_it_holds_the_pinned_files(before, FILES_2026_12_29)
    ((_, with_june),) = o3_without_and_with()
    assert digest_of_o3_rows(before, with_june) == O3_ROWS_2026_12_29
    checked = before_decision_67(before_the_reports_of_2007(corpus(fixture_checked())))
    assert_the_240_counts_leave_and_no_other_row_changes(checked, before)


@pytest.mark.enable_socket
def test_the_whole_release_loses_the_240_counts_of_fy2013_and_no_other_row() -> None:
    before = held_release()
    assert_it_holds_the_pinned_files(before, {**FILES_2026_12_29, **O3_FILES_2026_12_29})
    checked = before_decision_67(before_the_reports_of_2007(held_corpus()))
    assert_the_240_counts_leave_and_no_other_row_changes(checked, before)


def test_decision_67_regrades_the_13_listed_rows_and_changes_no_other() -> None:
    before, after = fixture_release(), regraded_release()
    lines = {line["review_id"]: line for line in listed_as_regraded()}
    assert len(lines) == 13
    regraded = set()
    for older, newer in without_and_with(before, after):
        for old, new in zip(older, newer, strict=True):
            if old == new:
                continue
            line = lines[old.review_id or ""]
            regraded.add(old.review_id)
            assert replace(old, reading=new.reading, proof=new.proof) == new
            assert (old.proof, new.proof) == (Proof.UNCHECKED, Proof.ARITHMETIC)
            assert old.value == Decimal(line["value"]) * 1_000_000
            assert line == {
                "edition": old.edition_id,
                "row_key": old.row_key,
                "column": old.column,
                "page": str(old.page),
                "value": line["value"],
                "before": old.reading,
                "after": new.reading,
                "review_id": old.review_id,
            }
            assert (old.reading, new.reading) == (Reading.PANEL_UNCERTAIN, Reading.PANEL_AGREED)
    assert regraded == lines.keys()
    old, new = ({file.path: file.sha256 for file in each.plan.files} for each in (before, after))
    assert {path for path in old if old[path] != new[path]} == {
        f"{CASH}.parquet",
        f"{CASH}.csv",
        "manifest.json",
        "SHA256SUMS",
    }


def told_of(rows: Iterable[ReleaseRow]) -> dict[CellName, tuple[object, ...]]:
    told: dict[CellName, tuple[object, ...]] = {
        CellName(
            row.doc_sha256,
            "|".join(filter(None, (row.table, row.table_instance))),
            row.row_key,
            row.column,
        ): (row.review_id, row.reading, row.value, row.printed, row.page)
        for row in rows
        if row.reading in PANEL_NOTES
    }
    assert len(told) == sum(row.reading in PANEL_NOTES for row in rows)
    return told


RECORDS_OF_THE_PANEL = ((CASH, 714), (OBLIGATIONS, 1_048), (PERSONAL_SERVICES, 1_934), (P1, 140))


def test_each_panel_row_has_the_grade_the_value_and_the_words_of_its_record() -> None:
    for dataset, count in RECORDS_OF_THE_PANEL:
        records = [
            record
            for file in repo().records.files
            for record in file.readings
            if isinstance(record, PanelReading)
            and DATASET_OF.get(record.table, record.table) == dataset
        ]
        given = {}
        for record in records:
            (cell,) = (each.cell for each in batch_cells() if record_reads(record, each.cell))
            given[cell.name] = (
                record.id,
                f"panel_{record.grade}",
                Decimal(record.reading) * scale_of(record.table),
                record.seen,
                record.page,
            )
        assert (len(records), len(given)) == (count, count)
        for rows in rows_files(release_with_2007(), dataset):
            assert told_of(rows) == given


def test_a_panel_row_under_a_made_up_table_instance_matches_no_record() -> None:
    rows = parquet_rows(fixture_release(), OBLIGATIONS)
    names = {each.cell.name for each in batch_cells()}
    assert told_of(rows).keys() <= names
    (moved, *_) = (row for row in rows if row.reading in PANEL_NOTES)
    planted = [replace(row, table_instance="fund=made_up") if row is moved else row for row in rows]
    (stray,) = told_of(planted).keys() - names
    assert (stray.row_key, stray.column) == (moved.row_key, moved.column)


@cache
def shaded_rows_read(proven: str = "") -> ReleasePlanned:
    cells, decided = made_up_fourth_batch()
    of_the_row = [each.cell for each in cells if each.cell.name.row_key == proven]
    regraded = {
        each.id: replace(each, grade=Grade.PROVEN)
        for each in readings_of(decided)
        if isinstance(each, PanelReading) and any(record_reads(each, cell) for cell in of_the_row)
    }
    snapshot = with_records(decided, regraded)
    edition = o2_of_fy2008_q1(snapshot)
    passing = replace(edition, gate=Gate((), (), (), (), (), (), ()))
    held = panel()
    assert held is not None
    panels = [each.id for each in readings_of(snapshot) if isinstance(each, PanelReading)]
    others = {**held.others, **{name: held.others.get(name, ()) for name in panels}}
    spec = repo().catalog.dataset(OBLIGATIONS)
    built = inputs([passing], None, LATER, (spec,), notes(), replace(held, others=others))
    return planned(plan_release(built))


def no_word_records() -> tuple[set[str], str]:
    *read, left = (each.before or "" for each in made_up_fourth_batch()[0] if not each.cell.seen)
    return set(read), left


def test_a_row_of_a_cell_that_ocr_read_no_word_in_names_its_record_and_prints_nothing() -> None:
    read, left = no_word_records()
    nulls = {each.id: each for each in readings_of(repo())}
    for rows in rows_files(shaded_rows_read(), OBLIGATIONS):
        assert len(rows) == 909
        nothing = {row.review_id or "": row for row in rows if row.printed is None}
        assert nothing.keys() == {*read, left}
        for name, row in nothing.items():
            box = nulls[name].box
            assert row.box == f"{box.x0:.2f},{box.top:.2f},{box.x1:.2f},{box.bottom:.2f}"
            assert (row.value, row.reading) == (
                (None, Reading.REVIEWED) if name == left else (1, Reading.PANEL_UNCERTAIN)
            )
    text = blob(shaded_rows_read(), f"{OBLIGATIONS}.csv").decode("utf-8")
    header, *lines = csv.reader(StringIO(text))
    at = header.index("review_id"), header.index("printed")
    assert [line[at[1]] for line in lines if line[at[0]] in {*read, left}] == [""] * 50


def test_the_blank_note_counts_no_row_that_a_record_reads() -> None:
    (dataset,) = manifest_of(shaded_rows_read()).datasets
    told = {note.partition(":")[0] for note in dataset.notes}
    assert told.isdisjoint({BLANK_NOTE, NULL_NOTE})
    assert f"{NO_WORD_NOTE}: 50." in dataset.notes
    counted = counted_notes(parquet_rows(shaded_rows_read(), OBLIGATIONS))
    assert [note for note in dataset.notes if note in counted] == counted


UNDER_A_SHADE = (
    " OCR read no word in some cell of each of these rows, and no test measures a number that the"
    " panel read in one: "
)


def test_the_uncertain_note_names_the_rows_read_under_a_shade() -> None:
    settled = parquet_rows(shaded_rows_read(SHADED[0]), OBLIGATIONS)
    readings = {row.reading for row in settled if row.row_key == SHADED[0]}
    assert readings == {Reading.PANEL_PROVEN}
    rows = "; ".join(f"{row} of {FY2008[0]}" for row in SHADED)
    for proven in ("", SHADED[0]):
        (dataset,) = manifest_of(shaded_rows_read(proven)).datasets
        (note,) = (each for each in dataset.notes if "panel_uncertain and" in each)
        assert f"{UNDER_A_SHADE}{rows}." in note, proven
    for each in manifest_of(fixture_release()).datasets:
        assert not any(UNDER_A_SHADE in note for note in each.notes)


def test_a_grade_s_note_says_printed_is_null_only_when_a_row_of_it_prints_nothing() -> None:
    words = "so printed holds the scan's words"
    or_null = f"{words}, or is null where OCR read none"
    for proven, told in ((SHADED[0], or_null), ("dept=phl_dept_sheriff", words)):
        (dataset,) = manifest_of(shaded_rows_read(proven)).datasets
        notes = [each for each in dataset.notes if " and review_id names the record: " in each]
        (settled, uncertain) = (each for each in notes if "reading is panel_" in each)
        assert f"{told}, reading is panel_proven" in settled
        assert f"{or_null}, reading is panel_uncertain" in uncertain


def test_an_edition_whose_acknowledgment_is_taken_away_is_left_out_and_the_others_release() -> None:
    dataset, edition = BROKEN
    snapshot = repo()
    stem = f"qcmr_{edition.split(':')[1].replace('-', '_')}"
    kept = tuple(file for file in snapshot.acks if (file.dataset, file.stem) != (dataset, stem))
    assert len(snapshot.acks) - len(kept) == 1
    (document,) = [
        d for d in fixture_documents() if (d.table, d.version.edition.id()) == (dataset, edition)
    ]
    (rechecked,) = [
        each
        for each in check_all([document], replace(snapshot, acks=kept))
        if (each.dataset, each.version.edition.id()) == BROKEN
    ]
    (before,) = [
        each for each in fixture_checked() if (each.dataset, each.version.edition.id()) == BROKEN
    ]
    acknowledged = {failure for failure, _ in before.gate.covered}
    assert acknowledged
    assert (rechecked.gate.covered, set(rechecked.gate.blocking)) == ((), acknowledged)
    checked = corpus(rechecked if each is before else each for each in fixture_checked())
    release = planned_as_graded(checked)
    assert_each_passing_gate_releases_and_the_others_are_left_out(checked, release, HELD | {BROKEN})
    whole = [row for d in DATASETS for row in parquet_rows(release_with_2007(), d)]
    others = {
        key_of(row): replace(row, is_canonical=False)
        for row in whole
        if (row.dataset, row.edition_id) != BROKEN
    }
    assert len(whole) > len(others)
    for files in zip(*(rows_files(release, d) for d in DATASETS), strict=True):
        left = {key_of(row): replace(row, is_canonical=False) for rows in files for row in rows}
        assert left == others


def test_two_plans_of_the_corpus_give_identical_bytes() -> None:
    previous = previous_of(
        release_2026_12_15(),
        reversed(
            [row for d in PUBLISHED for row in decode_csv(blob(release_2026_12_15(), f"{d}.csv"))]
        ),
    )
    built = inputs(
        reversed(corpus(fixture_checked())),
        previous,
        LATER,
        tuple(reversed(before_decision_64(repo().catalog.datasets))),
        tuple(reversed(notes())),
        panel(),
    )
    again = planned(plan_release(built))
    assert {file.path for file in again.plan.files} == {
        "manifest.json",
        "SHA256SUMS",
        *(f"{d}.{end}" for d in DATASETS for end in ("parquet", "csv", "checks.parquet")),
    }
    for file in release_with_2007().plan.files:
        assert blob(again, file.path) == blob(release_with_2007(), file.path), file.path
    assert dict(again.blobs) == dict(release_with_2007().blobs)
    assert again.plan == release_with_2007().plan

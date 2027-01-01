from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import replace
from datetime import date
from decimal import Decimal
from functools import cache
from hashlib import sha256
from pathlib import Path
from re import findall
from shutil import copytree

import pytest
from packages.datadesk.tests.core.test_panel_rule import decide_batch
from packages.datadesk.tests.shell.fakes import DictCache, DictStore, FakePdf
from tests.test_fy2007_pages import (
    DECEMBER,
    FY2007,
    JUNE,
    MARCH,
    PAGES,
    SEPTEMBER,
    checked_fy2007,
)
from tests.test_panel_batch import (
    O2,
    Q2,
    cells_of,
    edition_of,
    made_up,
    made_up_reads,
    read_by_all,
    with_the_records_of,
)
from tests.test_panel_reads import (
    PANEL,
    batch,
    batch_cells,
    documents_of_2006,
    held_deps,
    o2_of_fy2008_q1,
    panel_record,
    readings_of,
    reparsed,
    rule_of,
    score_cells,
    unread_checked,
    unread_repo,
    with_records,
)
from tests.test_qcmr_names import document_of, fixture_checked, repo
from tests.test_registry_data import REPO, versions

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import (
    AckKind,
    Acknowledgment,
    ExpectedFailure,
    match_acknowledgments,
)
from checkedtables.checks.engine import Outcome
from checkedtables.records import PanelReading
from checkedtables.refs import Sha256
from datadesk.core.acks_migrate import render_acks
from datadesk.core.checks.run import (
    CheckedEdition,
    cells_read,
    check_all,
    uncertain_cells,
    with_cells,
)
from datadesk.core.context import ParsedDocument, RepoSnapshot
from datadesk.core.panel.cells import (
    CHECKED_BY,
    BatchCell,
    BatchKind,
    before_the_panel,
    last_reads,
    record_reads,
    scanned_cells,
)
from datadesk.core.panel.reads import RUNS, CellName, PanelCell, Reader
from datadesk.core.panel.rule import DRAWN_BY, THRESHOLDS, Decided
from datadesk.core.panel.sums import (
    CitysOwn,
    HeldOperand,
    Holds,
    OpenSum,
    ReadsUncertain,
    SumCheck,
    open_sums,
    third_batch,
    unfit,
    unread_operands,
    unread_parts,
)
from datadesk.core.records import AcksFile
from datadesk.shell import run_batch
from datadesk.shell.gather import ACKS_PATH
from datadesk.shell.loaders.panel import (
    BATCH_CELLS,
    READS,
    SUM_CHECKS,
    load_batch_cells,
    load_reads,
    load_sum_checks,
    render_batch_cells,
)
from datadesk.shell.ports import Deps
from datadesk.shell.run_batch import SUMS_PROMPT, open_sums_of, sums_command
from datadesk.shell.run_panel import PANEL_PATH, calls_taken, decided_panel

type Checks = Mapping[CellName, SumCheck]

DAY = date(2026, 12, 24)
LEASE = "dept=phl_dept_fleet_vehicle_lease_purchase"
RENTALS = "dept=phl_dept_public_property_space_rentals"
ZONING = CellName(
    Sha256("27abb15278d16ba05605d62eb6b14f8e38646d6039382f6b9b9b8382938f1182"),
    O2,
    "dept=phl_dept_l_and_i_zoning_board_of_adjustment",
    "ytd_actual",
)
ZONING_RECORD = "qcmr_2007_12_31_o2_l_and_i_zoning_board_of_adjustment_ytd_actual"
O3 = "qcmr_personal_services"
TOLD_OF = {
    ZONING: 167_440,
    replace(ZONING, row_key="dept=phl_dept_district_attorney"): 14_630_791,
    replace(ZONING, row_key="dept=phl_dept_records"): 5_233_708,
    replace(ZONING, table=O3, row_key="metric=class_100|section=phl_dept_city_council"): 5_298_500,
    replace(
        ZONING,
        table=O3,
        row_key="metric=positions|section=phl_dept_l_and_i_zoning_board_of_adjustment",
        column="projection",
    ): 6,
}

OF_FY2008_Q2 = frozenset(
    f"qcmr-personal-services-fy2008-q2-{sum_}"
    for sum_ in (
        "departments-add-up-total-general-fund-class-100-actual-fy2",
        "departments-add-up-total-general-fund-class-100-ytd-target",
        "departments-add-up-total-general-fund-class-100-ytd-variance",
        "departments-add-up-total-general-fund-overtime-ytd-variance",
        "departments-add-up-total-general-fund-positions-adopted",
        "departments-add-up-total-general-fund-positions-projection",
        "departments-add-up-total-general-fund-positions-target",
        "departments-add-up-total-general-fund-positions-ytd-actual",
        "departments-add-up-total-general-fund-positions-ytd-target",
        "departments-add-up-total-general-fund-positions-ytd-variance",
        "projection-vs-target-general-support-overtime-phl-dept-streets-projection-vs-target",
        "ytd-variance-total-general-fund-overtime-ytd-variance",
        "ytd-variance-total-general-fund-positions-ytd-variance",
    )
)
OF_2006 = {
    SEPTEMBER: {
        "qcmr-obligations-fy2007-q1-departments-add-up-total-general-fund-ytd-target",
        "qcmr-obligations-fy2007-q1-ytd-variance-phl-dept-managing-directors-office-ytd-variance",
        "qcmr-obligations-fy2007-q1-ytd-variance-phl-finance-indemnities-ytd-variance",
        "qcmr-personal-services-fy2007-q1-departments-add-up-total-general-fund-class-100"
        "-ytd-variance",
        "qcmr-personal-services-fy2007-q1-projection-vs-target-general-support-overtime"
        "-phl-dept-streets-projection-vs-target",
        "qcmr-personal-services-fy2007-q1-ytd-variance-class-100-phl-dept-managing-directors-office"
        "-ytd-variance",
    },
    DECEMBER: {
        "qcmr-personal-services-fy2007-q2-departments-add-up-total-general-fund-class-100"
        "-ytd-target",
        "qcmr-personal-services-fy2007-q2-departments-add-up-total-general-fund-class-100"
        "-ytd-variance",
        "qcmr-personal-services-fy2007-q2-projection-vs-target-general-support-overtime"
        "-phl-dept-streets-projection-vs-target",
    },
}
OF_2007 = {
    MARCH: {AckKind.UNCERTAIN_READING: 6, AckKind.SOURCE_ARITHMETIC: 1},
    JUNE: {AckKind.UNCERTAIN_READING: 16, AckKind.SOURCE_ARITHMETIC: 1},
}
MISREAD_BY_ASTRA = {
    (SEPTEMBER, "ytd_target", "dept=phl_dept_labor_mayors_office_of"): "160621",
    (SEPTEMBER, "ytd_target", "dept=phl_dept_office_of_homeless_services"): "22387994",
    (SEPTEMBER, "ytd_target", "dept=phl_dept_public_property_space_rentals"): "15329160",
    (SEPTEMBER, "ytd_target", "dept=phl_dept_records"): "4156310",
    (SEPTEMBER, "ytd_actual", "dept=phl_finance_indemnities"): "8801924",
    (
        *(DECEMBER, "ytd_variance"),
        "metric=class_100|section=phl_group_city_representative_commerce",
    ): "208160",
}


@cache
def sum_checks() -> Checks:
    path = PANEL / SUM_CHECKS
    if not path.exists():
        return {}
    found = load_sum_checks(path.read_text(encoding="utf-8"))
    assert isinstance(found, tuple), found
    return {each.cell: each for each in found}


def of_the_batches(editions: Iterable[CheckedEdition]) -> list[CheckedEdition]:
    own = {
        (each.cell.name.doc_sha256, each.cell.name.table)
        for each in batch_cells()
        if each.batch > 1
    }
    return [
        edition
        for edition in editions
        for document in edition.parsed
        for table in document.tables
        if (table.doc_sha256, str(table.id)) in own
    ]


def made_up_checks(own: CheckedEdition, **otherwise: str) -> dict[CellName, SumCheck]:
    prompt = Sha256("e" * 64)
    return {
        each.cell.name: SumCheck(
            each.cell.name,
            each.held,
            each.sums,
            otherwise.get(each.cell.name.column, f"{each.held:,}")
            if each.cell.name.row_key == LEASE
            else f"{each.held:,}",
            1,
            DAY,
            prompt,
        )
        for each in unread_operands(own)
    }


def wrongly_acknowledged(
    editions: Iterable[CheckedEdition], acks: Iterable[Acknowledgment], checks: Checks
) -> list[str]:
    kinds = {ack.id: ack.kind for ack in acks}
    wrong = []
    for edition in editions:
        cells = cells_of(edition)
        for failure, ack in edition.gate.covered:
            if ack not in kinds or kinds[ack] is AckKind.UNCERTAIN_READING:
                continue
            for each in (failure.total, *failure.parts):
                name = CellName(failure.key.doc_sha256, str(each.table), str(each.row), each.column)
                _, cell = cells[name.row_key, name.column]
                check = checks.get(name)
                if (
                    not isinstance(cell, Amount)
                    or cell.reading is not Reading.DIRECT
                    or check is None
                    or not check.as_held
                    or check.held != cell.printed
                ):
                    wrong.append(ack)
                    break
    return wrong


def sums_of(own: CheckedEdition, snapshot: RepoSnapshot, checks: Checks) -> tuple[OpenSum, ...]:
    read = last_reads([each.cell for each in score_cells()], batch_cells(), calls_taken(PANEL))
    readings = [each for each in readings_of(snapshot) if isinstance(each, PanelReading)]
    return open_sums(own, checks, read, {each.id: each.others for each in readings})


def acknowledged(own: CheckedEdition, acks: list[Acknowledgment]) -> CheckedEdition:
    gate = match_acknowledgments(own.report, acks, frozenset({own.version.sha256}))
    return replace(own, gate=gate)


def written_by_the_command() -> list[Acknowledgment]:
    held = [
        ack for file in repo().acks for ack in file.acknowledgments if ack.reviewed_by == CHECKED_BY
    ]
    assert len(OF_FY2008_Q2) == 13
    reports: dict[str, list[Acknowledgment]] = {}
    for ack in held:
        reports.setdefault(ack.expects[0].key.doc_sha256, []).append(ack)
    of_2007 = {edition: reports.pop(versions()[edition].sha256) for edition in OF_2007}
    assert {
        edition: Counter(ack.kind for ack in acks) for edition, acks in of_2007.items()
    } == OF_2007
    assert {report: {ack.id for ack in acks} for report, acks in reports.items()} == {
        ZONING.doc_sha256: OF_FY2008_Q2,
        **{versions()[edition].sha256: ids for edition, ids in OF_2006.items()},
    }
    return held


def blocks_of_the_command(text: str) -> str:
    opening = "[[acknowledgment]]\n"
    first, *blocks = text.split(opening)
    own = [f"{opening}{each}" for each in blocks if f'\nreviewed_by = "{CHECKED_BY}"\n' in each]
    return "".join((first, *own))


def ids_of(text: str) -> tuple[str, ...]:
    return tuple(findall(r'\nid = "(.*)"\n', f"\n{text}"))


def test_each_acknowledgment_of_the_batch_has_every_operand_read_as_held() -> None:
    held = written_by_the_command()
    assert {
        ack
        for own in of_the_batches(fixture_checked())
        if own.version.sha256 == ZONING.doc_sha256
        for _, ack in own.gate.covered
    } == OF_FY2008_Q2
    assert wrongly_acknowledged(of_the_batches(fixture_checked()), held, sum_checks()) == []
    own = made_up().checked
    checks = made_up_checks(own)
    sums = sums_of(own, made_up().after, checks)
    acks = [each.acknowledgment for each in sums if isinstance(each, CitysOwn)]
    assert {str(ack.expects[0].key.row) for ack in acks} == {LEASE, RENTALS}
    after = acknowledged(own, acks)
    assert len(after.gate.covered) == 2
    assert not after.gate.unused
    assert wrongly_acknowledged([after], acks, checks) == []
    (lease,) = [ack for ack in acks if str(ack.expects[0].key.row) == LEASE]
    otherwise = made_up_checks(own, ytd_actual="12,477,964")
    assert wrongly_acknowledged([after], acks, otherwise) == [lease.id]
    of_the_panel = next(each for each in sums if isinstance(each, ReadsUncertain))
    pinned = ExpectedFailure.of(of_the_panel.failure)
    forced = replace(lease, id="forced", expects=(pinned,))
    assert wrongly_acknowledged([acknowledged(own, [forced])], [forced], checks) == ["forced"]
    of_uncertain = [each.acknowledgment for each in sums if isinstance(each, ReadsUncertain)]
    named = acknowledged(own, of_uncertain)
    assert wrongly_acknowledged([named], of_uncertain, checks) == []
    of_the_citys_kind = [replace(ack, kind=AckKind.SOURCE_ARITHMETIC) for ack in of_uncertain]
    assert sorted(wrongly_acknowledged([named], of_the_citys_kind, checks)) == sorted(
        ack.id for ack in of_uncertain
    )


def number_read(text: str) -> Decimal:
    number = Decimal(text.strip("()").replace(",", ""))
    return -number if text.startswith("(") else number


def gives(texts: Iterable[str], value: str) -> bool:
    return all("[" not in text and number_read(text) == Decimal(value) for text in texts)


@pytest.mark.parametrize(
    ("numbers", "editions", "records_of", "citys_own", "misread_by_astra"),
    [
        pytest.param((4, 5), OF_2006, 611, 9, MISREAD_BY_ASTRA, id="2006"),
        pytest.param((6, 7), OF_2007, 2_404, 2, {}, id="2007"),
    ],
)
def test_each_sum_of_fy2007_that_is_the_citys_own_has_every_operand_read_as_held(
    numbers: tuple[int, ...],
    editions: Iterable[str],
    records_of: int,
    citys_own: int,
    misread_by_astra: dict[tuple[str, str, str], str],
) -> None:
    read: dict[tuple[CellName, Reader], list[str]] = {}
    for reader in Reader:
        lines = load_reads(reader, (PANEL / READS[reader]).read_text(encoding="utf-8"), None)
        assert isinstance(lines, tuple), lines
        for each in lines:
            read.setdefault((each.cell, reader), []).append(each.text)
    drawn = {each.cell.name: each.cell for number in numbers for each in batch(number)}
    records = [each for each in readings_of(repo()) if isinstance(each, PanelReading)]
    ruled = {
        name for name, cell in drawn.items() if any(record_reads(each, cell) for each in records)
    }
    assert len(ruled) == records_of
    edition_by_sha = {versions()[edition].sha256: edition for edition in editions}
    acks = [
        ack
        for ack in written_by_the_command()
        if ack.kind is AckKind.SOURCE_ARITHMETIC and ack.expects[0].key.doc_sha256 in edition_by_sha
    ]
    assert len(acks) == citys_own
    misread = {}
    for ack in acks:
        for expected in ack.expects:
            for table, row, column, value in expected.operands:
                name = CellName(expected.key.doc_sha256, table, row, column)
                assert name not in ruled, name
                twice = {reader: read[name, reader] for reader in Reader}
                assert {len(texts) for texts in twice.values()} == {len(RUNS)}
                if gives(twice.pop(Reader.ASTRA), value):
                    continue
                assert gives((*twice[Reader.SOL], *twice[Reader.OPUS], drawn[name].seen), value)
                assert f"{column} of {row}" in ack.reason
                misread[edition_by_sha[name.doc_sha256], column, row] = value
    assert misread == misread_by_astra


def test_each_open_sum_of_a_made_up_batch_that_reads_an_uncertain_cell_takes_a_record() -> None:
    own, after = made_up().checked, made_up().after
    uncertain = uncertain_cells(own)
    sums = sums_of(own, after, made_up_checks(own))
    reads = {each.failure.key: bool(uncertain & cells_read(each.failure)) for each in sums}
    assert {type(each) for each in sums} == {ReadsUncertain, CitysOwn, Holds}
    assert all(isinstance(each, ReadsUncertain) is reads[each.failure.key] for each in sums)
    acks = [each.acknowledgment for each in sums if not isinstance(each, Holds)]
    assert len({each.id for each in acks}) == len(acks)
    assert {each.kind for each in acks} == {AckKind.SOURCE_ARITHMETIC, AckKind.UNCERTAIN_READING}
    file = AcksFile(O2, own.version.edition.stem(), tuple(acks))
    covered = edition_of(document_of(O2, Q2), replace(after, acks=(file,)))
    assert covered.gate.findings == ()
    assert covered.gate.unused == covered.gate.mismatched == covered.gate.double_covered == ()
    assert len(covered.gate.covered) == len(acks)
    held = [each.failure.key for each in sums if isinstance(each, Holds)]
    assert [each.key for each in covered.gate.blocking] == held


def test_the_acknowledgments_files_of_the_batch_are_rebuilt_from_its_records_and_checks() -> None:
    of_people = [
        ack for file in repo().acks for ack in file.acknowledgments if ack.reviewed_by != CHECKED_BY
    ]
    editions = [
        acknowledged(
            each,
            [
                ack
                for ack in of_people
                if any(own.key.doc_sha256 == each.version.sha256 for own in ack.expects)
                and any(own.key.table.name == each.dataset for own in ack.expects)
            ],
        )
        for each in of_the_batches((*fixture_checked(), *checked_fy2007()))
    ]
    held, built = {}, {}
    for each, sums in zip(editions, open_sums_of(PANEL, repo(), editions), strict=True):
        name = f"{each.dataset}/{each.version.edition.stem()}.toml"
        if (path := REPO / ACKS_PATH / name).exists():
            held[name] = blocks_of_the_command(path.read_text(encoding="utf-8"))
        if acks := [own.acknowledgment for own in sums if not isinstance(own, Holds)]:
            built[name] = render_acks(acks)
        if each.version.edition.id() in FY2007:
            assert not [own for own in sums if isinstance(own, Holds)], name
    assert {name: text for name, text in held.items() if text} == built
    ids = {each for text in held.values() for each in ids_of(text)}
    assert ids >= OF_FY2008_Q2
    assert ids == {ack.id for ack in written_by_the_command()}


ART = "dept=phl_dept_art_museum"
HEALTH = "dept=phl_dept_public_health|line=environmental_protection_services"
SEPTA = "dept=phl_dept_public_property_septa_subsidy"
OF_DECEMBER_18 = {
    ART: "qcmr-obligations-fy2008-q1-art-museum-projection-vs-target",
    HEALTH: "qcmr-obligations-fy2008-q1-environmental-protection-services-projection-vs-target",
    SEPTA: "qcmr-obligations-fy2008-q1-public-property-septa-subsidy-ytd-variance",
}
IN_DOUBT = {
    (ART, "projection"),
    (HEALTH, "projection"),
    (HEALTH, "target"),
    (SEPTA, "ytd_target"),
}


def rests_on_no_read(
    edition: CheckedEdition, acks: Iterable[Acknowledgment], read: frozenset[CellName]
) -> dict[str, list[CellName]]:
    of_people = {ack.id for ack in acks if ack.reviewed_by != CHECKED_BY}
    amounts = {
        shown.name: cell
        for cell, shown in scanned_cells(edition).values()
        if isinstance(cell, Amount)
    }
    return {
        ack: unread_parts(failure, amounts, read)
        for failure, ack in edition.gate.covered
        if ack in of_people
    }


def with_the_projection_of_the_museum(value: str) -> RepoSnapshot:
    ((shown, cell),) = (
        (shown, cell)
        for cell, shown in scanned_cells(o2_of_fy2008_q1(repo())).values()
        if (shown.name.row_key, shown.name.column) == (ART, "projection")
    )
    assert isinstance(cell, Amount)
    assert (cell.printed, cell.reading) == (2_500_000, Reading.DIRECT)
    line = BatchCell(4, BatchKind.DOUBTED, shown, None, ())
    record = replace(panel_record(line, "made_up"), reading=value, others=("2800000",))
    return with_records(repo(), {"made_up": record})


def with_acks(snapshot: RepoSnapshot, acks: Iterable[Acknowledgment]) -> RepoSnapshot:
    stem = "qcmr_2007_09_30"
    others = [file for file in snapshot.acks if (file.dataset, file.stem) != (O2, stem)]
    return replace(snapshot, acks=(*others, AcksFile(O2, stem, tuple(acks))))


def test_an_acknowledgment_of_a_person_stands_only_while_it_fits() -> None:
    every = [ack for file in repo().acks for ack in file.acknowledgments]
    read = last_reads([each.cell for each in score_cells()], batch_cells(), calls_taken(PANEL))
    for edition in of_the_batches(fixture_checked()):
        assert not any(rests_on_no_read(edition, every, frozenset(read)).values())

    own = o2_of_fy2008_q1(repo())
    held = [ack for ack in every if ack.id in OF_DECEMBER_18.values()]
    assert unfit(own) == frozenset()
    scored = {each.cell.name for each in score_cells()}
    ruled = {cell.name for cell in rule_of(own)}
    doubted = {CellName(own.version.sha256, O2, *place) for place in IN_DOUBT}
    of_the_batch = frozenset(scored | ruled | doubted)
    assert rests_on_no_read(own, every, of_the_batch) == {
        id_: [] for id_ in OF_DECEMBER_18.values()
    }
    for name in doubted:
        found = rests_on_no_read(own, every, of_the_batch - {name})
        assert {ack: names for ack, names in found.items() if names} == {
            OF_DECEMBER_18[name.row_key]: [name]
        }

    for value in ("2400000", "2600000"):
        moved = o2_of_fy2008_q1(with_the_projection_of_the_museum(value))
        assert unfit(moved) == {OF_DECEMBER_18[ART]}
    snapshot = with_the_projection_of_the_museum("2500000")
    uncertain = o2_of_fy2008_q1(snapshot)
    assert {ack for _, ack in uncertain.gate.covered} == {*OF_DECEMBER_18.values()}
    assert unfit(uncertain) == {OF_DECEMBER_18[ART]}

    two = [ack for ack in held if ack.id != OF_DECEMBER_18[ART]]
    again = o2_of_fy2008_q1(with_acks(snapshot, two))
    assert unfit(again) == frozenset()
    assert {ack for _, ack in again.gate.covered} == {ack.id for ack in two}
    sums = open_sums(again, {}, dict.fromkeys(of_the_batch, DAY), {"made_up": ("2800000",)})
    (named,) = (each for each in sums if str(each.failure.key.row) == ART)
    assert isinstance(named, ReadsUncertain)
    taken = o2_of_fy2008_q1(with_acks(snapshot, [*two, named.acknowledgment]))
    assert unfit(taken) == frozenset()
    assert len(taken.gate.covered) == 3


def test_the_prompt_of_the_check_is_the_one_its_file_names() -> None:
    prompt = sha256((PANEL / SUMS_PROMPT).read_bytes()).hexdigest()
    assert {each.prompt_sha256 for each in sum_checks().values()} <= {prompt}


def thirds(editions: Iterable[CheckedEdition], checks: Checks) -> dict[PanelCell, BatchKind]:
    drawn = frozenset(each.cell.name for each in batch_cells() if each.batch < 3)
    score = frozenset(each.cell.name for each in score_cells())
    return {
        cell: kind
        for edition in editions
        for cell, kind in third_batch(
            edition, repo().catalog.dataset(edition.dataset), checks, score, drawn
        ).items()
    }


@cache
def left_by_the_second_batch() -> tuple[CheckedEdition, ...]:
    if not batch(3):
        return tuple(acknowledged(each, []) for each in of_the_batches(fixture_checked()))
    before = unread_repo(2)
    return tuple(
        edition_of(document_of(edition.dataset, Q2), with_the_records_of(decided, before))
        for edition, decided in decided_panel(
            PANEL, unread_checked(2), readings_of(before), 2, DRAWN_BY
        )
    )


def test_the_third_batch_of_the_checkout_is_what_its_sum_checks_give() -> None:
    assert {each.batch for each in batch_cells()} <= {1, 2, 3, 4, 5, 6, 7, 8, 9}
    found = thirds(left_by_the_second_batch(), sum_checks())
    drawn = [BatchCell(3, kind, cell, None, ()) for cell, kind in found.items()]
    held = [replace(each, before=None, other_reports=()) for each in batch(3)]
    assert sorted(render_batch_cells(drawn).splitlines()) == sorted(
        render_batch_cells(held).splitlines()
    )
    before = {each.cell.name: each.before for each in batch(3) if each.before}
    assert before in ({}, {ZONING: ZONING_RECORD})


def test_the_third_batch_of_the_checkout_holds_the_five_numbers_that_the_owner_was_told_of() -> (
    None
):
    kinds = {each.cell.name: each.kind for each in batch(3)}
    assert {name: kinds.get(name) for name in TOLD_OF} == dict.fromkeys(TOLD_OF, BatchKind.DOUBTED)
    checks = sum_checks()
    assert {name: checks[name].held for name in TOLD_OF} == TOLD_OF
    assert all(checks[name].as_held for name in TOLD_OF)
    doubted = {name for name, kind in kinds.items() if kind is BatchKind.DOUBTED}
    assert {name for name in doubted if checks[name].as_held} == TOLD_OF.keys()


def test_the_check_of_the_checkout_shows_one_cell_with_a_record() -> None:
    shown = {
        each.cell.name: each.held
        for edition in left_by_the_second_batch()
        for each in unread_operands(edition)
    }
    recorded = {
        name: cell.review_id
        for edition in left_by_the_second_batch()
        for cell, own in scanned_cells(edition).values()
        if (name := own.name) in shown
        and isinstance(cell, Amount)
        and cell.reading is not Reading.DIRECT
    }
    assert recorded == {ZONING: ZONING_RECORD}
    assert shown[ZONING] == 167_440


def test_the_batch_cells_are_written_as_the_file_holds_them() -> None:
    held = (PANEL / BATCH_CELLS).read_text(encoding="utf-8")
    assert render_batch_cells(batch_cells()) == held


def mended(own: CheckedEdition) -> tuple[HeldOperand, Decimal]:
    read = {each.cell.name for each in (*batch_cells(), *score_cells())}
    held = {each.cell.name: each for each in unread_operands(own) if each.cell.name not in read}
    for failure in own.gate.blocking:
        for operand in (failure.total, *failure.parts):
            name = CellName(own.version.sha256, O2, str(operand.row), operand.column)
            if name not in held or failure.residual is None or len(failure.parts) > 2:
                continue
            at, cell = cells_of(own)[name.row_key, name.column]
            assert isinstance(cell, Amount)
            for value in (cell.printed - failure.residual, cell.printed + failure.residual):
                results = with_cells(own, {at: replace(cell, printed=value)}).report.results
                (tried,) = (each for each in results if each.key == failure.key)
                if value > 0 and tried.outcome is Outcome.PASS:
                    return held[name], value
    raise AssertionError("no open sum of this edition has an operand that the panel has not read")


def test_undoing_the_batch_of_the_cell_that_is_read_again_gives_the_build_s_record_back() -> None:
    before = replace(unread_repo(3), acks=unread_repo(2).acks)
    (build,) = (each for each in readings_of(before) if each.id == ZONING_RECORD)
    (cell,) = (
        each.cell
        for edition in left_by_the_second_batch()
        for each in unread_operands(edition)
        if each.cell.name == ZONING
    )
    line = BatchCell(3, BatchKind.DOUBTED, cell, build.id, ())
    read = with_records(before, {build.id: panel_record(line, build.id)})
    assert read != before
    assert before_the_panel(read, [line], 3) == before


def test_a_number_that_the_check_reads_otherwise_is_decided_with_the_second_batch() -> None:
    own = made_up()
    operand, value = mended(own.checked)
    checks = made_up_checks(own.checked)
    name = operand.cell.name
    checks[name] = replace(checks[name], read=f"{value:,}")
    ((cell, kind),) = (
        each for each in thirds([own.checked], checks).items() if each[0].name not in TOLD_OF
    )
    assert (cell, kind) == (operand.cell, BatchKind.DOUBTED)
    second = made_up_reads(each for each in batch(2) if each.cell.name.table == O2)
    third = {BatchCell(3, kind, cell, None, ()): read_by_all(cell, f"{value:,}")}
    decided = decide_batch(own.before, second | third, THRESHOLDS)
    (decision,) = (each for each in decided.decisions if each.cell.name == name)
    assert isinstance(decision, Decided)
    assert decision.value == value
    assert decided.doubts.keys() - own.decided.doubts.keys() == {name}
    after = edition_of(document_of(O2, Q2), with_the_records_of(decided, unread_repo(2)))
    assert after.gate.findings == ()
    failing = {each.key for each in after.gate.blocking}
    assert {each.key for each in own.checked.gate.blocking} - failing
    assert name not in {each.cell.name for each in unread_operands(after)}


NO_STORE = Deps(None, DictStore({}), FakePdf({}), DictCache(), None, None)


def test_sums_takes_an_edition_with_no_drawn_cell(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = unread_repo(4)
    documents = reparsed(documents_of_2006(), repo(), before)
    (own,) = (
        each
        for each in check_all(documents, before)
        if (each.dataset, each.version.edition.id()) == (O2, DECEMBER)
    )
    assert own.gate.passed
    first, sha = [each for each in batch_cells() if each.batch <= 4], own.version.sha256
    tables = {each.cell.name.table for each in first if each.cell.name.doc_sha256 == sha}
    assert tables
    assert O2 not in tables

    def second_pass_of(name: str, given: Iterable[ParsedDocument]) -> dict[CellName, BatchKind]:
        monkeypatch.setattr(run_batch, "run_parse", lambda *_: tuple(given))
        root, folder = tmp_path / name, tmp_path / "logs"
        copytree(PANEL, root / PANEL_PATH)
        path = root / PANEL_PATH / BATCH_CELLS
        path.write_text(render_batch_cells(first), encoding="utf-8")
        (line,) = sums_command(NO_STORE, before, root, folder, folder)
        assert line.startswith(f"wrote batch 5 to {BATCH_CELLS}.")
        held = load_batch_cells(path.read_text(encoding="utf-8"))
        assert isinstance(held, tuple), held
        return {each.cell.name: each.kind for each in held if each.batch == 5}

    as_printed = second_pass_of("as_printed", documents)
    assert as_printed
    assert not any((name.doc_sha256, name.table) == (sha, O2) for name in as_printed)

    (total,) = (
        each.total
        for each in own.report.results
        if (each.key.check_id, each.key.column) == ("departments_add_up", "adopted")
    )
    at, cell = cells_of(own)[str(total.row), total.column]
    assert isinstance(cell, Amount)
    misread = with_cells(own, {at: replace(cell, printed=cell.printed + 1)})
    others = [each for each in documents if each not in own.parsed]
    added = {
        name: kind
        for name, kind in second_pass_of("misread", [*others, *misread.parsed]).items()
        if name not in as_printed
    }
    operands = {
        CellName(sha, str(each.table), str(each.row), each.column)
        for result in misread.report.results
        if result.outcome is Outcome.FAIL
        for each in (result.total, *result.parts)
    }
    assert len(operands) > 2
    assert {name for name, kind in added.items() if kind is BatchKind.DOUBTED} == operands
    assert {(name.doc_sha256, name.table) for name in added} == {(sha, O2)}


@pytest.mark.enable_socket
@pytest.mark.parametrize(
    ("last", "editions", "files"),
    [pytest.param(5, tuple(PAGES), 3, id="2006"), pytest.param(7, (MARCH, JUNE), 4, id="2007")],
)
def test_acks_of_fy2007_are_what_sums_prints(
    last: int, editions: tuple[str, ...], files: int, tmp_path: Path
) -> None:
    stems = {versions()[edition].edition.stem() for edition in editions}
    unacknowledged = replace(
        repo(), acks=tuple(file for file in repo().acks if file.stem not in stems)
    )
    copytree(PANEL, tmp_path / PANEL_PATH)
    drawn = [each for each in batch_cells() if each.batch <= last]
    cells = tmp_path / PANEL_PATH / BATCH_CELLS
    cells.write_text(render_batch_cells(drawn), encoding="utf-8")
    lines = sums_command(held_deps(), unacknowledged, tmp_path, tmp_path / "logs", tmp_path)
    assert all(line.startswith("# ") for line in lines), lines
    printed = dict(line.removeprefix("# ").split("\n", 1) for line in lines)
    assert len(printed) == len(lines) == files
    assert printed == {
        f"{file.dataset}/{file.stem}.toml": (
            REPO / ACKS_PATH / file.dataset / f"{file.stem}.toml"
        ).read_text(encoding="utf-8")
        for file in repo().acks
        if file.stem in stems
    }

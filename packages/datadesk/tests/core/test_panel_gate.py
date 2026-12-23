from dataclasses import replace
from decimal import Decimal

import pytest
from packages.checkedtables.tests.built import BLANK, SHA, WORDS, T, key, n, root, row, table
from packages.datadesk.tests.core.test_check_run import (
    CENTS,
    REPO,
    cells_adds,
    column_adds,
    corrected,
    parsed_of,
    proofs_of,
    untested,
)

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure, Gate
from checkedtables.checks.dsl import (
    EXACT,
    ChildrenSum,
    Keys,
    RowDifference,
    RowSum,
    declare,
)
from checkedtables.checks.engine import CheckReport, run_checks
from checkedtables.kinds import Grade, SourceKind
from checkedtables.records import PanelReading
from checkedtables.refs import Box, WordRef
from checkedtables.table import Row, Severity, TableId
from checkedtables.words import Document, Page, Word, WordSource
from datadesk.core.catalog import DatasetSpec, SourceCatalog
from datadesk.core.checks.run import (
    CheckedEdition,
    check_all,
    refused_panel_readings,
    unpinned_cells,
    unsure_cells,
)
from datadesk.core.context import Parsed, ParsedDocument
from datadesk.core.records import AcksFile, RecordsFile, RepoRecords
from datadesk.core.release.proof import CellAt
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_obligations import TABLE as O2
from datadesk.core.vintage import VintagePolicy

READINGS = {
    Grade.PROVEN: Reading.PANEL_PROVEN,
    Grade.AGREED: Reading.PANEL_AGREED,
    Grade.UNCERTAIN: Reading.PANEL_UNCERTAIN,
}
CELL = "the panel cell general of line=a"
FAILS = f"aaaaaaaa:panel:p1 a failing check reads {CELL}"
UNPROVEN = f"aaaaaaaa:panel:p1 no check that stands alone proves the value of {CELL}"


def panel(printed: str, grade: Grade = Grade.PROVEN, record: str = "p1") -> Amount:
    return Amount(Decimal(printed), "t", WORDS, SourceKind.OCR, READINGS[grade], record)


def record(
    reading: str, *others: str, grade: Grade = Grade.PROVEN, own: str = "p1", name: str = "t"
) -> PanelReading:
    box = Box(0, 0, 9, 9)
    return PanelReading(own, SHA, name, 1, box, "t", reading, grade, others, "code wrote it")


def refused_of(
    rows: tuple[Row, ...],
    readings: tuple[PanelReading, ...],
    *added: ChildrenSum | RowSum | RowDifference,
    unsure: frozenset[CellAt] = frozenset(),
) -> list[str]:
    tables = (table(*rows),)
    check_set = declare(T.name, EXACT)
    for check in added:
        check_set = check_set.add(check)
    report = run_checks(tables, (check_set,))
    found = refused_panel_readings(tables, (check_set,), report, readings, unsure)
    assert {(f.severity, f.code, f.page, f.doc_sha256) for f in found} <= {
        (Severity.BLOCK, "refused_panel_reading", 1, SHA)
    }
    return [f"{f.subject} {f.message}" for f in found]


def a_row(value: str = "6.0", total: str = "10.0", grade: Grade = Grade.PROVEN) -> Row:
    return row("a", n(total), panel(value, grade), n("4.0"))


@pytest.mark.parametrize(
    ("others", "check"),
    [
        pytest.param((), cells_adds("a"), id="an_exact_pass_and_no_other_candidate"),
        pytest.param(("6.1",), cells_adds("a"), id="an_exact_pass_and_another_candidate"),
        pytest.param(("6.3", "8.0"), cells_adds("a", CENTS), id="a_rounded_pass_no_other_has"),
    ],
)
def test_a_proven_panel_cell_stands_where_one_sum_proves_it(
    others: tuple[str, ...], check: RowSum
) -> None:
    assert refused_of((a_row(),), (record("6.0", *others),), check) == []


@pytest.mark.parametrize("severity", list(Severity))
def test_a_sum_that_fails_or_has_no_total_stops_a_proven_panel_cell(severity: Severity) -> None:
    fails = RowSum("fails", "other", ("general",), Keys((key("a"),)), EXACT, severity)
    records = (record("6.0", "8.0"),)
    assert refused_of((a_row(),), records, cells_adds("a"), fails) == [FAILS]
    rows = (root(BLANK, BLANK), a_row())
    assert refused_of(rows, records, cells_adds("a"), column_adds("general")) == [FAILS]


@pytest.mark.parametrize(
    ("rows", "others", "checks"),
    [
        pytest.param(
            (a_row(), row("c", n("1"), n("1"), n("0"))), (), (cells_adds("c"),), id="none"
        ),
        pytest.param((a_row(),), (), (cells_adds("a", CENTS),), id="rounded_and_no_other"),
        pytest.param((a_row(),), ("6.1", "8.0"), (cells_adds("a", CENTS),), id="rounded_with_both"),
        pytest.param(
            (row("a", n("10.0"), panel("6.0"), n("0")),),
            ("8.0",),
            (RowDifference("same", "general", "general", "other", Keys((key("a"),))),),
            id="exact_with_every_candidate",
        ),
        pytest.param((a_row(), row("b")), (), (column_adds("general"),), id="a_missing_operand"),
    ],
)
def test_a_proven_panel_cell_that_no_sum_proves_is_refused(
    rows: tuple[Row, ...], others: tuple[str, ...], checks: tuple[RowSum | ChildrenSum, ...]
) -> None:
    assert refused_of((root(BLANK, n("6.0")), *rows), (record("6.0", *others),), *checks) == [
        UNPROVEN
    ]


def test_a_sum_that_reads_an_unsure_cell_proves_no_panel_cell() -> None:
    records = (record("6.0", "8.0"),)
    beside = frozenset({(T, key("a"), "other")})
    assert refused_of((a_row(),), records, cells_adds("a"), unsure=beside) == [UNPROVEN]
    own = frozenset({(T, key("a"), "general")})
    assert refused_of((a_row(),), records, cells_adds("a"), unsure=own) == []


@pytest.mark.parametrize("grade", [Grade.AGREED, Grade.UNCERTAIN])
def test_the_gate_holds_only_a_proven_panel_cell_to_the_sums(grade: Grade) -> None:
    rows = (row("a", n("99.0"), panel("6.0", grade), n("4.0")),)
    assert refused_of(rows, (record("6.0", grade=grade),), cells_adds("a")) == []


@pytest.mark.parametrize(
    ("beside", "proves"),
    [
        (panel("20", Grade.UNCERTAIN), False),
        (panel("20", Grade.PROVEN), False),
        (panel("20", Grade.AGREED), True),
    ],
)
def test_a_sum_that_reads_a_panel_cell_no_other_sum_settled_proves_no_correction(
    beside: Amount, proves: bool
) -> None:
    rows = (
        root(BLANK, n("73")),
        row("a", n("60"), corrected("53", "63"), n("7")),
        row("b", BLANK, beside),
    )
    found = proofs_of(rows, column_adds("general"))[1]
    why = (
        "each check that proves it reads a panel cell, an untested cell or another corrected cell"
        " beside the corrected cell general of line=a"
    )
    assert found == ([] if proves else [f"aaaaaaaa:correction:fix {why}"])
    assert proofs_of(rows, column_adds("general"), cells_adds("a"))[1] == []


FAINT = WordRef(SHA, 1, 1)


def document_of(*rows: Row, name: str = O2) -> ParsedDocument:
    era = entry(name).eras[0]
    built = replace(
        table(*rows, columns=tuple(c.name for c in era.columns[:3]), table_id=TableId(name)),
        era=era.name,
    )
    document = parsed_of(SHA, name, frozenset())
    assert isinstance(document.result, Parsed)
    words = tuple(
        Word(WordRef(SHA, 1, at), "6", Box(0, 0, 1, 1), None, None, confidence)
        for at, confidence in ((0, 99.0), (1, 60.0))
    )
    page = Page(SHA, 1, 612, 792, 0, WordSource(SourceKind.OCR, "a test"), words)
    return replace(
        document,
        doc=Document(SHA, (page,)),
        result=replace(document.result, tables=(built,)),
    )


@pytest.mark.parametrize(
    ("grade", "pinned"), [(Grade.UNCERTAIN, False), (Grade.PROVEN, False), (Grade.AGREED, True)]
)
def test_a_sum_that_reads_a_panel_cell_no_other_sum_settled_pins_no_faint_number(
    grade: Grade, pinned: bool
) -> None:
    faint = Amount(Decimal(4), "4", (FAINT,), SourceKind.OCR)
    document = document_of(row("a", n("10"), panel("6", grade), faint))
    (built,) = document.tables
    total, first, second = (column.name for column in built.columns)
    check = declare(O2, EXACT).add(RowSum("adds", total, (first, second)))
    found = unpinned_cells([document], run_checks((built,), (check,)))
    assert set(found) == (set() if pinned else {(built.id, key("a"), second)})


def test_an_acknowledged_failure_still_stops_a_proven_panel_cell() -> None:
    document = document_of(a_row())
    assert isinstance(document.result, Parsed)
    document = replace(document, result=replace(document.result, used=frozenset({"p1"})))
    (built,) = document.tables
    total, own, part = (column.name for column in built.columns)
    checks = (
        declare(O2, EXACT)
        .add(RowSum("adds", total, (own, part)))
        .add(RowSum("fails", part, (own,)))
    )
    (failure,) = run_checks((built,), (checks,)).failures()
    day = document.version.edition.period.end
    ack = Acknowledgment(
        "ack", AckKind.SOURCE_ARITHMETIC, (ExpectedFailure.of(failure),), "r", "s", day
    )
    stem = document.version.edition.stem()
    repo = replace(
        REPO,
        catalog=SourceCatalog((), (DatasetSpec(O2, (O2,), VintagePolicy.ALL_VINTAGES, (), ()),)),
        records=RepoRecords((RecordsFile(stem, (), readings=(record("6.0", name=O2),)),)),
        acks=(AcksFile(O2, stem, (ack,)),),
    )
    declared = replace(entry(O2), checks_for=lambda _, __: checks, cross_checks=None)
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr("datadesk.core.checks.run.entry", lambda _: declared)
        (checked,) = check_all([document], repo)
    assert checked.gate.covered == ((failure, "ack"),)
    assert not checked.gate.passed
    assert "aaaaaaaa:panel:p1" in {
        f.subject for f in checked.gate.findings if f.code == "refused_panel_reading"
    }


def test_the_unsure_cells_hold_each_panel_cell_but_an_agreed_one() -> None:
    document = document_of(
        row("a", n("10"), panel("6", Grade.UNCERTAIN), panel("4", Grade.PROVEN, "p2")),
        row("b", n("10"), panel("6", Grade.AGREED, "p3"), untested("4", "5")),
    )
    (built,) = document.tables
    _, first, second = (column.name for column in built.columns)
    edition = CheckedEdition(
        O2, document.version, (document,), CheckReport((), ()), Gate((), (), (), (), (), (), ())
    )
    assert unsure_cells(edition) == {
        (built.id, key("a"), first),
        (built.id, key("a"), second),
        (built.id, key("b"), second),
    }

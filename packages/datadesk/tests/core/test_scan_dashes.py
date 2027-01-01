from collections.abc import Sequence
from dataclasses import replace
from datetime import date

import pytest
from packages.checkedtables.tests.built import key, row, table
from packages.datadesk.tests.core.test_check_run import JUNE, REPO, parsed_of, version

from checkedtables.cells import Cell
from checkedtables.checks.dsl import (
    EXACT,
    Check,
    ColumnSum,
    Keys,
    Plus,
    RowDifference,
    declare,
)
from checkedtables.columns import ColumnSpec
from checkedtables.kinds import DashMeaning, Grade, SourceKind, ValueKind
from checkedtables.lex import lex_cell
from checkedtables.records import (
    CellReading,
    CellRecords,
    CorrectedReading,
    PanelReading,
    apply_reading,
    left_by_floor,
)
from checkedtables.refs import Box, Sha256
from checkedtables.table import Finding, TableId
from checkedtables.testing import doc_of, page_from_text
from datadesk.core.catalog import DatasetSpec, SourceCatalog
from datadesk.core.checks.run import CheckedEdition, check_all, unsure_cells
from datadesk.core.context import Parsed
from datadesk.core.parse_plan import CONFIDENCE_FLOOR
from datadesk.core.records import RecordsFile, RepoRecords
from datadesk.core.tables.bib_common import SCAN_DASHES
from datadesk.core.tables.catalog import PINNED_FLOOR, TABLES, entry
from datadesk.core.tables.qcmr_obligations import TABLE as O2
from datadesk.core.vintage import VintagePolicy

SHA = Sha256("a" * 64)
NAMES = ("current_estimate", "budget", "increase")
SPECS = tuple(
    ColumnSpec(name, name, ValueKind.MONEY, dash=DashMeaning.ZERO, ocr_dashes=("--", ":", ";", "I"))
    for name in NAMES
)
NUMBERS = ("9", "10", "11", "12")
LINES = tuple(map(key, NUMBERS))
LAST = (LINES[3], "increase")
SUBTOTAL = ColumnSum("compensation", LINES[3], (Plus(Keys(LINES[:3])),), ("increase",))
DIFFERENCE = RowDifference("increase", "budget", "current_estimate", "increase", Keys(LINES[3:]))
# What OCR read under the increase of lines 9 to 11, and of their sum on line 12, of page 70 of the
# FY2011 Budget in Brief, with each confidence.
FAINT = (("--", 88.25), ("--", 80.40), ("--", 87.53))
ZERO = ("0", 45.35)
SURE = (("--", 95.0), ("--", 96.0), ("--", 99.0))


def fund_summary(
    parts: Sequence[tuple[str, float]],
    total: tuple[str, float],
    *checks: Check,
    record: CellReading | None = None,
    specs: tuple[ColumnSpec, ...] = SPECS,
) -> tuple[CheckedEdition, set[object]]:
    """Check four lines whose increase prints `parts` over `total`, and tell the unsure cells."""
    printed = [
        *(part for each in parts for part in (("--", 97.0), ("--", 97.0), each)),
        *(("0", 99.01), ("0", 99.04), total),
    ]
    laid = page_from_text("#ocr\n" + " ".join(text for text, _ in printed), SHA, 1)
    words = tuple(
        replace(word, confidence=confidence)
        for word, (_, confidence) in zip(laid.words, printed, strict=True)
    )

    floors = CellRecords((), (), CONFIDENCE_FLOOR, PINNED_FLOOR)

    def read(at: int) -> Cell:
        own, spec = words[at : at + 1], SPECS[at % 3]
        cell = lex_cell(own, spec, SourceKind.OCR)
        if record is None or at < len(words) - 1:
            return left_by_floor(cell, own, spec, floors)
        applied = apply_reading(cell, own, SourceKind.OCR, record)
        assert not isinstance(applied, Finding), applied
        return applied

    rows = (row(each, *(read(3 * at + n) for n in range(3))) for at, each in enumerate(NUMBERS))
    built = table(*rows, columns=NAMES, table_id=TableId(O2))
    declared = declare(O2, EXACT)
    for check in checks:
        declared = declared.add(check)
    era = replace(entry(O2).eras[0], name=built.era, columns=specs)
    listing = replace(entry(O2), eras=(era,), checks_for=lambda _, __: declared)
    records = () if record is None else (record,)
    document = parsed_of(SHA, O2, frozenset(each.id for each in records))
    assert isinstance(document.result, Parsed)
    document = replace(
        document,
        doc=doc_of(replace(laid, words=words)),
        result=replace(document.result, tables=(built,)),
    )
    dataset = DatasetSpec(O2, (O2,), VintagePolicy.ALL_VINTAGES, (), ())
    file = RecordsFile(version(SHA, JUNE).edition.stem(), (), readings=records)
    repo = replace(REPO, catalog=SourceCatalog((), (dataset,)), records=RepoRecords((file,)))
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr("datadesk.core.checks.run.entry", lambda _: listing)
        (checked,) = check_all([document], repo)
        return checked, {at[1:] for at in unsure_cells(checked)}


def stops(checked: CheckedEdition) -> list[tuple[str, str]]:
    return [(f.code, f.subject.removeprefix("aaaaaaaa:")) for f in checked.gate.findings]


UNPINNED = [("unpinned_value", f"{O2}:{LINES[3]}")]


@pytest.mark.parametrize(
    ("parts", "checks", "found"),
    [
        pytest.param(FAINT, (SUBTOTAL,), UNPINNED, id="page_70"),
        pytest.param(FAINT, (SUBTOTAL, DIFFERENCE), [], id="page_70_with_its_row"),
        pytest.param((*SURE[:2], FAINT[0]), (SUBTOTAL,), UNPINNED, id="one_faint_dash"),
        pytest.param((*SURE[:2], (":", 99.0)), (SUBTOTAL,), UNPINNED, id="a_sure_colon"),
        pytest.param(SURE, (SUBTOTAL,), [], id="sure_dashes"),
    ],
)
def test_a_faint_dash_pins_no_faint_number(
    parts: Sequence[tuple[str, float]], checks: tuple[Check, ...], found: list[tuple[str, str]]
) -> None:
    checked, unsure = fund_summary(parts, ZERO, *checks)
    assert stops(checked) == found
    assert {each.outcome for each in checked.report.results} == {"pass"}
    dashes = {
        (line, "increase") for line, part in zip(LINES, parts, strict=False) if part not in SURE
    }
    assert unsure == dashes | ({LAST} if found else set())


@pytest.mark.parametrize(
    ("record", "refused", "why"),
    [
        pytest.param(
            CorrectedReading(
                "r1", SHA, O2, 1, Box(0, 0, 999, 12), "8", "0", "ink", "owner", date(2026, 12, 31)
            ),
            ("unproven_correction", "correction:r1"),
            "each check that proves it reads a faint dash or another unsure cell beside",
            id="a_correction",
        ),
        pytest.param(
            PanelReading(
                "r1", SHA, O2, 1, Box(0, 0, 999, 12), "8", "0", Grade.PROVEN, ("8",), "code"
            ),
            ("refused_panel_reading", "panel:r1"),
            "",
            id="a_proven_panel_cell",
        ),
    ],
)
def test_no_correction_and_no_panel_grade_leans_on_a_faint_dash(
    record: CellReading, refused: tuple[str, str], why: str
) -> None:
    for parts, checks, found in (
        (FAINT, (SUBTOTAL,), [refused]),
        (FAINT, (SUBTOTAL, DIFFERENCE), []),
        (SURE, (SUBTOTAL,), []),
    ):
        checked, _ = fund_summary(parts, ("8", 45.35), *checks, record=record)
        assert stops(checked) == found, parts
        for finding in checked.gate.findings:
            assert finding.message.startswith(why), finding.message


def test_provenance_reads_a_listed_dash_as_the_parse_did() -> None:
    parts = (("--", 80.40), (":", 44.0), ("I", 60.0))
    assert stops(fund_summary(parts, ("0", 99.0), DIFFERENCE)[0]) == []
    bare = tuple(replace(spec, ocr_dashes=()) for spec in SPECS)
    checked, _ = fund_summary(parts, ("0", 99.0), DIFFERENCE, specs=bare)
    assert stops(checked) == sorted(("provenance_mismatch", f"{O2}:{line}") for line in LINES[:3])


def test_only_the_fund_statements_may_list_the_dashes_of_a_scan() -> None:
    listing = {
        (each.name, era.name, column.ocr_dashes)
        for each in TABLES
        for era in each.eras
        for column in era.columns
        if column.ocr_dashes
    }
    assert listing == {
        ("bib_fund_summary", "ruled_scan", SCAN_DASHES),
        ("bib_fund_summary", "ruled_scan_with_no_change_year", SCAN_DASHES),
        ("bib_revenue_schedule", "ruled_scan", SCAN_DASHES),
    }

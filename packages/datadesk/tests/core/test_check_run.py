from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from packages.checkedtables.tests.built import WORDS, T, n, root, row, table

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.checks.dsl import EXACT, ChildrenSum, Kinds, PerOperand, declare
from checkedtables.checks.engine import FailureKey, run_checks
from checkedtables.columns import Binding
from checkedtables.kinds import SourceKind
from checkedtables.pipeline import CutPage, CutPages
from checkedtables.records import ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import Finding, Row, RowKey, RowKind, Severity, Table, TableId
from checkedtables.words import Document
from datadesk.core.catalog import DatasetSpec, SourceCatalog, Withheld
from datadesk.core.checks.run import check_all, checks_for_document, unproven_corrections
from datadesk.core.context import Failed, Parsed, ParsedDocument, RepoSnapshot, Waiting
from datadesk.core.domain import (
    ArchiveIndex,
    DocumentVersion,
    EditionKey,
    Period,
    sort_versions,
)
from datadesk.core.ocr import OCR_CONFIG, OcrPage
from datadesk.core.records import (
    AcksFile,
    EditionNote,
    NoteKind,
    RecordsFile,
    RepoRecords,
    TablePages,
    Turn,
    WordSourcePlan,
)
from datadesk.core.registry.model import Registry
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_positions import TABLE, checks_for
from datadesk.core.vintage import VintagePolicy

JUNE = Period(date(2025, 4, 1), date(2025, 6, 30))
SEPTEMBER = Period(date(2025, 7, 1), date(2025, 9, 30))
POSITIONS = DatasetSpec(TABLE, (TABLE,), VintagePolicy.ALL_VINTAGES, (), ())
REPO = RepoSnapshot(
    SourceCatalog((), (POSITIONS,)), ArchiveIndex(()), Registry((), (), ()), (), RepoRecords(())
)


def version(sha: Sha256, period: Period) -> DocumentVersion:
    return DocumentVersion(sha, EditionKey("qcmr", period), "1", (), "title", period, None)


def failed(sha: Sha256, period: Period, named: Sha256 | None = None) -> ParsedDocument:
    subject = f"{(named or sha)[:8]}:{TABLE}"
    finding = Finding(Severity.BLOCK, "table_not_found", subject, "no band", None, named or sha)
    return ParsedDocument(version(sha, period), TABLE, Document(sha, ()), Failed((finding,)))


def test_check_all_gives_one_checked_edition_for_each_edition_sorted() -> None:
    september = failed(Sha256("a" * 64), SEPTEMBER)
    june = failed(Sha256("b" * 64), JUNE)
    checked = check_all([september, june], REPO)
    assert [(each.dataset, each.version, each.parsed) for each in checked] == [
        ("qcmr_positions", june.version, (june,)),
        ("qcmr_positions", september.version, (september,)),
    ]
    for each, document in zip(checked, (june, september), strict=True):
        assert isinstance(document.result, Failed)
        assert each.report.results == ()
        (parse_failed,) = [f for f in each.gate.findings if f.code == "parse_failed"]
        assert parse_failed.subject == f"{document.version.sha256[:8]}:{TABLE}"
        assert each.gate.findings == tuple(sorted((*document.result.findings, parse_failed)))
        assert not each.gate.passed


def test_an_edition_the_index_holds_and_no_parse_gives_is_checked_with_not_parsed_alone() -> None:
    june, older, september = Sha256("a" * 64), Sha256("b" * 64), Sha256("c" * 64)
    current = replace(version(september, SEPTEMBER), listed_at="2", supersedes=older)
    other = replace(version(Sha256("d" * 64), JUNE), edition=EditionKey("other", JUNE))
    index = ArchiveIndex(
        sort_versions((version(june, JUNE), version(older, SEPTEMBER), current, other))
    )
    source = WordSourcePlan("ws", september, (), SourceKind.OCR, None, "a scan")
    lacked = Withheld(
        (RowKey.of(dept="phl_dept_aviation"),),
        ("prior_total",),
        (f"qcmr:{SEPTEMBER.end}:none",),
        "r",
    )
    repo = replace(
        REPO,
        index=index,
        catalog=SourceCatalog((), (replace(POSITIONS, withheld=(lacked,)),)),
        records=RepoRecords((RecordsFile("qcmr_2025_09_30", (source,)),)),
    )
    parsed = failed(june, JUNE)
    checked = check_all([parsed], repo)
    assert [(each.version, each.parsed) for each in checked] == [
        (parsed.version, (parsed,)),
        (current, ()),
    ]
    assert [(f.severity, f.code, f.subject) for f in checked[1].gate.findings] == [
        (Severity.BLOCK, "not_parsed", f"cccccccc:{TABLE}")
    ]
    assert checked[1].report.results == ()
    assert not checked[1].gate.passed
    assert "not_parsed" not in {f.code for f in checked[0].gate.findings}


def test_check_all_refuses_two_files_of_one_edition() -> None:
    first = failed(Sha256("a" * 64), JUNE)
    second = failed(Sha256("b" * 64), JUNE)
    with pytest.raises(ValueError, match="aaaaaaaa"):
        check_all([first, second], REPO)


def test_checks_for_document_declares_the_checks_of_each_table_s_era() -> None:
    table = Table(TableId(TABLE), Sha256("a" * 64), "p1_ten_columns", (35,), (), ())
    assert checks_for_document(entry(TABLE), [table], JUNE) == (checks_for("p1_ten_columns", JUNE),)


def test_checks_for_document_declares_one_set_for_two_instances_of_one_era() -> None:
    general = Table(
        TableId(TABLE, (("fund", "general"),)), Sha256("a" * 64), "p1_ten_columns", (35,), (), ()
    )
    other = replace(general, id=TableId(TABLE, (("fund", "other"),)))
    assert checks_for_document(entry(TABLE), [general, other], JUNE) == (
        checks_for("p1_ten_columns", JUNE),
    )


def test_a_withheld_record_that_names_an_edition_the_index_lacks_stops_every_gate() -> None:
    record = Withheld((RowKey.of(dept="phl_dept_aviation"),), ("prior_total",), ("qcmr:x",), "r")
    planted = replace(POSITIONS, withheld=(record,))
    repo = replace(REPO, catalog=SourceCatalog((), (planted,)))
    september = failed(Sha256("a" * 64), SEPTEMBER)
    june = failed(Sha256("b" * 64), JUNE)
    unused = Finding(
        Severity.BLOCK,
        "unused_record",
        f"{TABLE}:qcmr:x",
        "a withheld record names the edition qcmr:x, which the index lacks",
    )
    for each in check_all([september, june], repo):
        assert unused in each.gate.findings


@pytest.mark.parametrize(
    ("named", "expected"),
    [
        pytest.param(Sha256("c" * 64), [("parse_failed", "aaaaaaaa")], id="another_file"),
        pytest.param(
            None,
            [("parse_failed", "aaaaaaaa"), ("table_not_found", "aaaaaaaa")],
            id="its_own_file",
        ),
    ],
)
def test_a_failed_parse_blocks_its_own_gate_whatever_its_findings_name(
    named: Sha256 | None, expected: list[tuple[str, str]]
) -> None:
    (checked,) = check_all([failed(Sha256("a" * 64), JUNE, named)], REPO)
    found = [(f.severity, f.code, f.subject) for f in checked.gate.findings]
    assert found == [(Severity.BLOCK, code, f"{sha8}:{TABLE}") for code, sha8 in expected]
    assert not checked.gate.passed


def test_a_checked_edition_refuses_a_parse_of_another_version() -> None:
    (june,) = check_all([failed(Sha256("a" * 64), JUNE)], REPO)
    september = failed(Sha256("b" * 64), SEPTEMBER)
    with pytest.raises(ValueError, match="bbbbbbbb"):
        replace(june, parsed=(*june.parsed, september))
    with pytest.raises(ValueError, match="the parse of aaaaaaaa"):
        replace(june, parsed=(*june.parsed, failed(Sha256("a" * 64), SEPTEMBER)))
    with pytest.raises(ValueError, match="aaaaaaaa"):
        replace(june, version=september.version)


def waiting(sha: Sha256, period: Period, *numbers: int) -> ParsedDocument:
    pages = tuple(OcrPage(sha, number, Turn.QUARTER, OCR_CONFIG) for number in numbers)
    return ParsedDocument(version(sha, period), TABLE, Document(sha, ()), Waiting(pages))


def test_a_scan_that_waits_for_an_envelope_stops_its_own_gate_alone_with_ocr_missing() -> None:
    scan, other = Sha256("a" * 64), Sha256("b" * 64)
    source = WordSourcePlan("ws", scan, (), SourceKind.OCR, None, "a scan")
    pages = TablePages("tp", scan, TABLE, 34, 35, Turn.QUARTER, "a scan")
    note = Withheld((RowKey.of(dept="phl_dept_aviation"),), ("prior_total",), ("qcmr:x",), "r")
    lacked = Withheld(
        (RowKey.of(dept="phl_dept_aviation"),), ("prior_total",), (f"qcmr:{JUNE.end}:none",), "r"
    )
    repo = replace(
        REPO,
        index=ArchiveIndex((version(scan, JUNE), version(other, SEPTEMBER))),
        catalog=SourceCatalog((), (replace(POSITIONS, withheld=(note, lacked)),)),
        records=RepoRecords((RecordsFile("qcmr_2025_06_30", (source,), (pages,)),)),
    )
    june = waiting(scan, JUNE, 35)
    checked = check_all([june, failed(other, SEPTEMBER)], repo)
    own = [(f.code, f.subject) for f in checked[0].gate.findings if f.subject.startswith("aaaa")]
    assert own == [("ocr_missing", "aaaaaaaa:p35")]
    (missing,) = (f for f in checked[0].gate.findings if f.code == "ocr_missing")
    assert OcrPage(scan, 35, Turn.QUARTER, OCR_CONFIG).key in missing.message
    assert [f.code for f in checked[0].gate.findings] == ["ocr_missing", "unused_record"]
    assert not checked[0].gate.passed
    assert "ocr_missing" not in {f.code for f in checked[1].gate.findings}
    assert checked[0].parsed == (june,)


def test_a_scan_s_word_source_counts_as_used_once_its_words_are_parsed() -> None:
    scan = Sha256("a" * 64)
    source = WordSourcePlan("ws", scan, (), SourceKind.OCR, None, "a scan")
    pages = TablePages("tp", scan, TABLE, 34, 35, Turn.QUARTER, "a scan")
    repo = replace(REPO, records=RepoRecords((RecordsFile("x", (source,), (pages,)),)))
    (checked,) = check_all([failed(scan, JUNE)], repo)
    unused = [f.subject for f in checked.gate.findings if f.code == "unused_record"]
    assert unused == ["aaaaaaaa:tp"]


def acknowledged(ack_id: str, sha: Sha256) -> Acknowledgment:
    key = FailureKey(sha, "fund_split_actual", TableId(TABLE), RowKey.of(line="x"), "actual_total")
    expected = ExpectedFailure(key, None, 35, ())
    return Acknowledgment(ack_id, AckKind.SOURCE_ARITHMETIC, (expected,), "r", "s7-g", date.min)


def test_check_all_gives_each_gate_the_acknowledgments_of_its_own_dataset_and_edition() -> None:
    june_sha, september_sha = Sha256("a" * 64), Sha256("b" * 64)
    june, september = version(june_sha, JUNE).edition, version(september_sha, SEPTEMBER).edition
    files = (
        AcksFile(TABLE, june.stem(), (acknowledged("june", june_sha),)),
        AcksFile(TABLE, september.stem(), (acknowledged("september", september_sha),)),
        AcksFile("qcmr_cash", june.stem(), (acknowledged("cash", june_sha),)),
    )
    checked = check_all(
        [failed(june_sha, JUNE), failed(september_sha, SEPTEMBER)], replace(REPO, acks=files)
    )
    assert [[ack_id for ack_id, _ in each.gate.unused] for each in checked] == [
        ["june"],
        ["september"],
    ]


THREE = ("alpha", "beta", "gamma")


def three_tables(monkeypatch: pytest.MonkeyPatch) -> RepoSnapshot:
    positions = entry(TABLE)
    fakes = {
        name: replace(
            positions,
            name=name,
            dataset=f"d_{name}",
            checks_for=lambda _, __, n=name: declare(n, EXACT),
        )
        for name in THREE
    }
    monkeypatch.setattr("datadesk.core.checks.run.entry", fakes.__getitem__)
    specs = tuple(DatasetSpec(f"d_{n}", (n,), VintagePolicy.ALL_VINTAGES, (), ()) for n in THREE)
    return replace(REPO, catalog=SourceCatalog((), specs))


def parsed_of(sha: Sha256, name: str, used: frozenset[str]) -> ParsedDocument:
    (era,) = entry(TABLE).eras
    table = Table(TableId(name), sha, era.name, (34,), (), ())
    binding = Binding(era.name, (), 0.0)
    cut = CutPages(era, binding, (CutPage(34, SourceKind.TEXT_LAYER, (), binding, (), ()),), ())
    return ParsedDocument(
        version(sha, JUNE), name, Document(sha, ()), Parsed((table,), (cut,), (), used)
    )


def records_of_three(sha: Sha256) -> RepoRecords:
    box = Box(1.0, 2.0, 3.0, 4.0)
    pages = tuple(
        TablePages(f"{n}_pages", sha, n, 34 + i, 34 + i, Turn.NONE, "r")
        for i, n in enumerate(THREE)
    )
    notes = tuple(
        EditionNote(f"{n}_blank", NoteKind.BLANK_CELL, sha, n, 34, "Parks", "total", "r")
        for n in THREE
    )
    readings = tuple(
        ReviewedReading(f"{n}_read", sha, n, 34, box, SourceKind.OCR, "1", "1", "r") for n in THREE
    )
    source = WordSourcePlan("ocr", sha, (), SourceKind.OCR, None, "a scan")
    return RepoRecords((RecordsFile("qcmr_2025_06_30", (source,), pages, notes, readings),))


def test_each_gate_counts_the_records_of_its_own_tables_of_a_file_of_three() -> None:
    sha = Sha256("a" * 64)
    with pytest.MonkeyPatch.context() as monkeypatch:
        repo = replace(three_tables(monkeypatch), records=records_of_three(sha))
        own = {n: frozenset({f"{n}_pages", f"{n}_blank", f"{n}_read"}) for n in THREE}
        checked = check_all([parsed_of(sha, n, own[n]) for n in THREE], repo)
        assert [(each.dataset, each.gate.passed, each.gate.findings) for each in checked] == [
            (f"d_{n}", True, ()) for n in THREE
        ]
        left = {**own, "beta": own["beta"] - {"beta_blank"}}
        checked = check_all([parsed_of(sha, n, left[n]) for n in THREE], repo)
        assert [(each.dataset, [f.subject for f in each.gate.findings]) for each in checked] == [
            ("d_alpha", []),
            ("d_beta", ["aaaaaaaa:beta_blank"]),
            ("d_gamma", []),
        ]
        assert [each.gate.passed for each in checked] == [True, False, True]


def test_a_word_source_is_used_when_any_table_of_its_file_read_it() -> None:
    sha = Sha256("a" * 64)
    compared = WordSourcePlan("compared", sha, (34,), SourceKind.OCR, SourceKind.TEXT_LAYER, "r")
    (file,) = records_of_three(sha).files
    records = RepoRecords((replace(file, word_sources=(compared,)),))
    with pytest.MonkeyPatch.context() as monkeypatch:
        repo = replace(three_tables(monkeypatch), records=records)
        own = {n: frozenset({f"{n}_pages", f"{n}_blank", f"{n}_read"}) for n in THREE}
        read = {**own, "alpha": own["alpha"] | {"compared"}}
        checked = check_all([parsed_of(sha, n, read[n]) for n in THREE], repo)
        assert [(each.dataset, each.gate.findings) for each in checked] == [
            (f"d_{n}", ()) for n in THREE
        ]
        unread = check_all([parsed_of(sha, n, own[n]) for n in THREE], repo)
        assert [[f.subject for f in each.gate.findings] for each in unread] == [
            ["aaaaaaaa:compared"]
        ] * 3


ROUNDED = ChildrenSum(
    "children", Kinds((RowKind.TOTAL,)), ("total",), tolerance=PerOperand(Decimal("0.1"))
)


def corrected(printed: str, seen: str) -> Amount:
    return Amount(Decimal(printed), seen, WORDS, SourceKind.OCR, Reading.CORRECTED, "fix")


def unproven_of(*rows: Row) -> list[str]:
    tables = (table(*rows),)
    checks = (declare(T.name, EXACT).add(ROUNDED),)
    found = unproven_corrections(tables, checks, run_checks(tables, checks))
    return [finding.subject for finding in found]


@pytest.mark.parametrize(
    ("printed", "parts", "fixed", "seen", "proven"),
    [
        pytest.param("10.0", ("4.0",), "6.1", "6.0", False, id="a_part_whose_read_passes"),
        pytest.param("10.0", ("4.0",), "6.1", "6.8", True, id="a_part_whose_read_fails"),
        pytest.param("-10.0", ("-4.0",), "-6.1", "(6.0)", False, id="a_negative_part_passes"),
        pytest.param("-10.0", ("-4.0",), "-6.1", "(6.8)", True, id="a_negative_part_fails"),
        pytest.param("-10.0", ("-4.0",), "-6.1", "6.0", False, id="the_cell_s_own_sign"),
        pytest.param("10.0", ("3.0", "3.0"), "4.1", "4.2", True, id="a_residual_on_the_bound"),
    ],
)
def test_a_pass_proves_a_corrected_part_only_when_the_value_ocr_read_fails_it(
    printed: str, parts: tuple[str, ...], fixed: str, seen: str, proven: bool
) -> None:
    others = (row(f"p{index}", n(value)) for index, value in enumerate(parts))
    found = unproven_of(root(n(printed)), *others, row("fixed", corrected(fixed, seen)))
    assert found == ([] if proven else ["aaaaaaaa:correction:fix"])


@pytest.mark.parametrize(
    ("fixed", "seen", "proven"),
    [
        pytest.param("10.0", "10.1", False, id="a_total_whose_read_passes"),
        pytest.param("10.0", "16.0", True, id="a_total_whose_read_fails"),
        pytest.param("-10.0", "(10.1)", False, id="a_negative_total_whose_read_passes"),
        pytest.param("-10.0", "(16.0)", True, id="a_negative_total_whose_read_fails"),
    ],
)
def test_a_pass_proves_a_corrected_total_only_when_the_value_ocr_read_fails_it(
    fixed: str, seen: str, proven: bool
) -> None:
    sign = "-" if fixed.startswith("-") else ""
    parts = (row("a", n(f"{sign}4.0")), row("b", n(f"{sign}6.1")))
    found = unproven_of(root(corrected(fixed, seen)), *parts)
    assert found == ([] if proven else ["aaaaaaaa:correction:fix"])

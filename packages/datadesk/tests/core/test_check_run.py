from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from packages.checkedtables.tests.built import BLANK, WORDS, T, key, n, root, row, table
from packages.datadesk.tests.core import residency
from packages.datadesk.tests.core.editions import checked_of, repo

from checkedtables.cells import Amount, Reading
from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.checks.dsl import (
    EXACT,
    ChildrenSum,
    Keys,
    Kinds,
    PerOperand,
    Ratio,
    RowDifference,
    RowSum,
    Tolerance,
    declare,
)
from checkedtables.checks.engine import FailureKey, Outcome, run_checks
from checkedtables.columns import Binding
from checkedtables.kinds import SourceKind
from checkedtables.pipeline import CutPage, CutPages
from checkedtables.records import ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import Finding, Row, RowKey, RowKind, Severity, Table, TableId
from checkedtables.testing import page_from_text
from checkedtables.words import Document, WordSource
from datadesk.core.catalog import DatasetSpec, SourceCatalog, Withheld
from datadesk.core.checks.run import (
    check_all,
    checks_for_document,
    refused_untested_readings,
    unproven_corrections,
)
from datadesk.core.context import Failed, Parsed, ParsedDocument, RepoSnapshot, Waiting
from datadesk.core.domain import (
    ArchiveIndex,
    DocumentVersion,
    EditionKey,
    Period,
    sort_versions,
)
from datadesk.core.glyphs import named_tool
from datadesk.core.ocr import OCR_CONFIG, OcrPage
from datadesk.core.records import (
    AcksFile,
    EditionNote,
    GlyphNames,
    NoteKind,
    RecordsFile,
    RepoRecords,
    TablePages,
    Turn,
    WordSourcePlan,
)
from datadesk.core.registry.model import Registry
from datadesk.core.tables.bib_fund_summary import TABLE as STATEMENT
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
    source = WordSourcePlan("ws", september, (), SourceKind.OCR, "a scan")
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


def test_two_eras_with_the_same_checks_declare_one_set() -> None:
    first = Table(
        TableId(STATEMENT, (("fund", "a"),)), Sha256("a" * 64), "ruled_scan", (1,), (), ()
    )
    second = replace(
        first, id=TableId(STATEMENT, (("fund", "b"),)), era="ruled_scan_with_no_change_year"
    )
    declared = checks_for_document(entry(STATEMENT), [first, second], JUNE)
    assert declared == (entry(STATEMENT).checks_for("ruled_scan", JUNE),)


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


def no_tables(held: tuple[int, ...], titled: frozenset[int] | None) -> list[tuple[str, int | None]]:
    sha = Sha256("a" * 64)
    parsed = parsed_of(sha, TABLE, frozenset())
    assert isinstance(parsed.result, Parsed)
    (cut,) = parsed.result.cuts
    tables = tuple(
        replace(each, id=TableId(TABLE, (("page", str(page)),)), pages=(page,))
        for each in parsed.result.tables
        for page in held
    )
    result = replace(parsed.result, tables=tables, cuts=tuple(cut for _ in tables))
    with pytest.MonkeyPatch.context() as monkeypatch:
        fake = replace(entry(TABLE), printed_on=None if titled is None else lambda _: titled)
        monkeypatch.setattr("datadesk.core.checks.run.entry", lambda _: fake)
        (checked,) = check_all([replace(parsed, result=result)], REPO)
    return [(f.subject, f.page) for f in checked.gate.findings if f.code == "no_table"]


def test_a_parse_with_no_table_blocks_unless_its_entry_reads_titles_and_no_page_names_it() -> None:
    assert no_tables((), None) == [(f"aaaaaaaa:{TABLE}", None)]
    assert no_tables((), frozenset()) == []
    assert no_tables((), frozenset({2})) == [(f"aaaaaaaa:{TABLE}", 2)]


def test_a_page_whose_title_names_a_table_that_no_parsed_table_holds_blocks() -> None:
    assert no_tables((1, 2), frozenset({1, 2})) == []
    assert no_tables((1,), frozenset({1, 2, 3})) == [
        (f"aaaaaaaa:{TABLE}", 2),
        (f"aaaaaaaa:{TABLE}", 3),
    ]


def test_the_2023_report_of_residency_passes_with_its_summary_alone() -> None:
    summary, detail = residency.parsed(residency.document(2023, 1))
    assert (len(summary.tables), detail.tables) == (1, ())
    (edition,) = checked_of([summary, detail], repo())
    assert edition.gate.passed, edition.gate
    assert edition.gate.covered == ()


def test_the_2022_report_of_residency_blocks_when_its_detail_page_gives_no_table() -> None:
    summary, detail = residency.parsed(residency.document(2022, 2))
    lost = replace(detail, result=Parsed((), (), (), frozenset()))
    for given, pages in ((detail, []), (lost, [2])):
        (edition,) = checked_of([summary, given], repo())
        lacked = [f for f in edition.gate.findings if f.code == "no_table"]
        assert [f.page for f in lacked if f.subject.endswith(residency.DETAIL)] == pages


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
    source = WordSourcePlan("ws", scan, (), SourceKind.OCR, "a scan")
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
    source = WordSourcePlan("ws", scan, (), SourceKind.OCR, "a scan")
    pages = TablePages("tp", scan, TABLE, 34, 35, Turn.QUARTER, "a scan")
    repo = replace(REPO, records=RepoRecords((RecordsFile("x", (source,), (pages,)),)))
    (checked,) = check_all([failed(scan, JUNE)], repo)
    unused = [f.subject for f in checked.gate.findings if f.code == "unused_record"]
    assert unused == ["aaaaaaaa:tp"]


def test_glyph_names_that_the_words_were_not_read_through_are_unused() -> None:
    sha, like = Sha256("a" * 64), Sha256("b" * 64)
    names = tuple(
        GlyphNames(id, sha, font, (like,), ((20, "1"),), "no map")
        for id, font in (("g1", "AAAAAA+Arial"), ("g2", "AAAAAB+Calibri"))
    )
    repo = replace(REPO, records=RepoRecords((RecordsFile("x", (), glyph_names=names),)))

    def unused(*tools: str) -> list[str]:
        pages = tuple(
            replace(
                page_from_text("1", sha, number), source=WordSource(SourceKind.TEXT_LAYER, tool)
            )
            for number, tool in enumerate(tools, 1)
        )
        document = replace(failed(sha, JUNE), doc=Document(sha, pages))
        (checked,) = check_all([document], repo)
        return [f.subject for f in checked.gate.findings if f.code == "unused_record"]

    each = ["aaaaaaaa:g1", "aaaaaaaa:g2"]
    read = named_tool("t", names)
    assert unused(read, read) == []
    assert unused("t", "t") == each
    assert unused(read, "t") == each
    assert unused(named_tool("t", names[:1])) == each
    assert unused() == each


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
    source = WordSourcePlan("ocr", sha, (), SourceKind.OCR, "a scan")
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
    named = WordSourcePlan("named", sha, (34,), SourceKind.OCR, "r")
    (file,) = records_of_three(sha).files
    records = RepoRecords((replace(file, word_sources=(named,)),))
    with pytest.MonkeyPatch.context() as monkeypatch:
        repo = replace(three_tables(monkeypatch), records=records)
        own = {n: frozenset({f"{n}_pages", f"{n}_blank", f"{n}_read"}) for n in THREE}
        read = {**own, "alpha": own["alpha"] | {"named"}}
        checked = check_all([parsed_of(sha, n, read[n]) for n in THREE], repo)
        assert [(each.dataset, each.gate.findings) for each in checked] == [
            (f"d_{n}", ()) for n in THREE
        ]
        unread = check_all([parsed_of(sha, n, own[n]) for n in THREE], repo)
        assert [[f.subject for f in each.gate.findings] for each in unread] == [
            ["aaaaaaaa:named"]
        ] * 3


ROUNDED = ChildrenSum(
    "children", Kinds((RowKind.TOTAL,)), ("total",), tolerance=PerOperand(Decimal("0.1"))
)


def corrected(printed: str, seen: str) -> Amount:
    return Amount(Decimal(printed), seen, WORDS, SourceKind.OCR, Reading.CORRECTED, "fix")


def unproven_of(*rows: Row, declared: frozenset[tuple[TableId, str]] = frozenset()) -> list[str]:
    tables = (table(*rows),)
    checks = (declare(T.name, EXACT).add(ROUNDED),)
    found = unproven_corrections(tables, checks, run_checks(tables, checks), declared)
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


def outcomes_of(*rows: Row) -> set[Outcome]:
    tables = (table(*rows),)
    return {r.outcome for r in run_checks(tables, (declare(T.name, EXACT).add(ROUNDED),)).results}


FIX = "aaaaaaaa:correction:fix"


def test_a_correction_that_keeps_its_digits_needs_no_passing_check() -> None:
    alone = root(n("10"), corrected("4920", "4.920"))
    assert outcomes_of(alone) == set()
    assert unproven_of(alone) == [FIX]
    assert unproven_of(alone, declared=frozenset({(T, "general")})) == []
    unread = (root(n("10")), row("a", corrected("4920", "4.920")), row("b", BLANK))
    assert outcomes_of(*unread) == {Outcome.MISSING_OPERAND}
    assert unproven_of(*unread) == [FIX]
    assert unproven_of(*unread, declared=frozenset({(T, "total")})) == []


def test_a_correction_that_keeps_its_digits_is_stopped_as_the_total_of_a_fail_and_by_a_missing_total() -> (  # noqa: E501
    None
):
    total = (root(corrected("4920", "4.920")), row("a", n("4000")), row("b", n("1")))
    assert outcomes_of(*total) == {Outcome.FAIL}
    assert unproven_of(*total, declared=frozenset({(T, "total")})) == [FIX]
    part = (root(BLANK), row("a", corrected("4920", "4.920")), row("b", n("1")))
    assert outcomes_of(*part) == {Outcome.MISSING_TOTAL}
    assert unproven_of(*part, declared=frozenset({(T, "total")})) == [FIX]


def test_a_correction_that_keeps_its_digits_needs_a_pass_where_the_column_declares_no_decimals() -> (  # noqa: E501
    None
):
    alone = root(n("10"), corrected("291.8", "29.18"))
    assert unproven_of(alone, declared=frozenset({(T, "total"), (T, "other")})) == [FIX]
    assert unproven_of(alone, declared=frozenset({(T, "general")})) == []


def test_a_correction_of_a_lone_glyph_that_is_no_confusable_needs_a_pass() -> None:
    declared = frozenset({(T, "general")})
    assert unproven_of(root(n("10"), corrected("0", "t")), declared=declared) == [FIX]
    assert unproven_of(root(n("10"), corrected("0", "D")), declared=declared) == []


@pytest.mark.parametrize(
    ("printed", "tolerance", "proven"),
    [
        pytest.param("7.0", EXACT, True, id="the_read_fails"),
        pytest.param("7.0", PerOperand(Decimal("30")), False, id="the_read_passes_too"),
    ],
)
def test_a_pass_proves_a_dropped_minus_only_when_the_value_ocr_read_fails_it(
    printed: str, tolerance: Tolerance, proven: bool
) -> None:
    rows = (root(n(printed)), row("a", corrected("11.0", "-11.0")), row("b", n("-4.0")))
    tables = (table(*rows),)
    adds = ChildrenSum("children", Kinds((RowKind.TOTAL,)), ("total",), tolerance=tolerance)
    checks = (declare(T.name, EXACT).add(adds),)
    report = run_checks(tables, checks)
    assert {r.outcome for r in report.results} == {Outcome.PASS}
    declared = frozenset({(T, "total")})
    found = unproven_corrections(tables, checks, report, declared)
    assert [f.subject for f in found] == ([] if proven else [FIX])


def test_a_dropped_minus_needs_a_sum_though_it_keeps_every_digit() -> None:
    alone = root(n("10"), corrected("11.0", "-11.0"))
    assert unproven_of(alone, declared=frozenset({(T, "general")})) == [FIX]


@pytest.mark.parametrize(
    ("tolerance", "part", "proven"),
    [
        pytest.param(PerOperand(Decimal("10")), "-5683", False, id="the_read_passes_too"),
        pytest.param(EXACT, "-5688", True, id="the_read_fails"),
    ],
)
def test_a_pass_proves_a_corrected_cell_with_a_mark_only_when_the_value_ocr_read_fails_it(
    tolerance: Tolerance, part: str, proven: bool
) -> None:
    marked = replace(corrected("-5688", "(5,678)‡"), marks=("‡",))
    tables = (table(root(marked), row("a", n(part))),)
    adds = ChildrenSum("children", Kinds((RowKind.TOTAL,)), ("total",), tolerance=tolerance)
    checks = (declare(T.name, EXACT).add(adds),)
    report = run_checks(tables, checks)
    assert {r.outcome for r in report.results} == {Outcome.PASS}
    found = unproven_corrections(tables, checks, report, frozenset({(T, "total")}))
    assert [f.subject for f in found] == ([] if proven else [FIX])


WARNED = ChildrenSum("warned", Kinds((RowKind.TOTAL,)), ("general",), severity=Severity.WARN)
CHANGES_A_DIGIT = (n("60"), corrected("53", "63"), n("7"))
KEEPS_ITS_DIGITS = (n("95930"), corrected("95923", "95.923"), n("7"))
each_kind = pytest.mark.parametrize(
    "cells",
    [
        pytest.param(CHANGES_A_DIGIT, id="changes_a_digit"),
        pytest.param(KEEPS_ITS_DIGITS, id="keeps_its_digits"),
    ],
)


def stops_of(found: tuple[Finding, ...]) -> list[str]:
    assert {(f.severity, f.code) for f in found} <= {(Severity.BLOCK, "unproven_correction")}
    return [f"{f.subject} {f.message}" for f in found]


def warned_part(
    cells: tuple[Amount, ...], *row_checks: RowSum
) -> tuple[list[tuple[str, Outcome, Severity]], list[str]]:
    rows = (
        root(BLANK, n("100")),
        row("a", *cells),
        row("b", BLANK, n("1")),
    )
    tables = (table(*rows),)
    check_set = declare(T.name, EXACT).add(WARNED)
    for check in row_checks:
        check_set = check_set.add(check)
    checks = (check_set,)
    report = run_checks(tables, checks)
    outcomes = sorted((r.key.check_id, r.outcome, r.severity) for r in report.results)
    found = unproven_corrections(tables, checks, report, frozenset({(T, "general")}))
    return outcomes, stops_of(found)


def row_adds(tolerance: Tolerance | None = None, severity: Severity = Severity.BLOCK) -> RowSum:
    parts = ("general", "other")
    return RowSum("row_adds", "total", parts, Keys((key("a"),)), tolerance, severity)


@each_kind
@pytest.mark.parametrize(
    ("row_checks", "passed"),
    [
        pytest.param((), [], id="no_pass"),
        pytest.param(
            (row_adds(tolerance=PerOperand(Decimal("0.1"))),),
            [("row_adds", Outcome.PASS, Severity.BLOCK)],
            id="a_pass_under_a_tolerance",
        ),
        pytest.param(
            (row_adds(severity=Severity.WARN),),
            [("row_adds", Outcome.PASS, Severity.WARN)],
            id="a_warn_pass",
        ),
    ],
)
def test_a_warn_fail_stops_a_corrected_part_that_no_exact_pass_proves(
    row_checks: tuple[RowSum, ...],
    passed: list[tuple[str, Outcome, Severity]],
    cells: tuple[Amount, ...],
) -> None:
    outcomes, found = warned_part(cells, *row_checks)
    assert outcomes == [*passed, ("warned", Outcome.FAIL, Severity.WARN)]
    assert found == [f"{FIX} a failing check reads the corrected cell general of line=a"]


@each_kind
def test_a_warn_fail_does_not_stop_a_corrected_part_that_an_exact_pass_proves(
    cells: tuple[Amount, ...],
) -> None:
    outcomes, found = warned_part(cells, row_adds())
    assert outcomes == [
        ("row_adds", Outcome.PASS, Severity.BLOCK),
        ("warned", Outcome.FAIL, Severity.WARN),
    ]
    assert found == []


SECOND = "aaaaaaaa:correction:second"
BESIDE = "each check that proves it reads another corrected cell beside the corrected cell"
CENTS = PerOperand(Decimal("0.1"))


def second(printed: str, seen: str) -> Amount:
    return replace(corrected(printed, seen), review_id="second")


def column_adds(column: str, tolerance: Tolerance = EXACT) -> ChildrenSum:
    return ChildrenSum(f"{column}_adds", Kinds((RowKind.TOTAL,)), (column,), tolerance=tolerance)


def cells_adds(name: str, tolerance: Tolerance = EXACT) -> RowSum:
    return RowSum(f"{name}_adds", "total", ("general", "other"), Keys((key(name),)), tolerance)


def proofs_of(
    rows: tuple[Row, ...],
    *added: ChildrenSum | RowSum,
    declared: frozenset[tuple[TableId, str]] = frozenset(),
) -> tuple[dict[str, tuple[Outcome, Decimal]], list[str]]:
    tables = (table(*rows),)
    check_set = declare(T.name, EXACT)
    for check in added:
        check_set = check_set.add(check)
    report = run_checks(tables, (check_set,))
    outcomes = {r.key.check_id: (r.outcome, r.bound) for r in report.results}
    found = unproven_corrections(tables, (check_set,), report, declared)
    return outcomes, stops_of(found)


@pytest.mark.parametrize(
    ("rows", "tolerance", "outcome", "expected"),
    [
        pytest.param(
            (root(n("3874.1")), row("a", corrected("3870.1", "3.810.1")), row("b", n("4.0"))),
            CENTS,
            (Outcome.PASS, Decimal("0.15")),
            [f"{FIX} no exact passing check reads the corrected cell total of line=a"],
            id="a_changed_digit_under_a_tolerance",
        ),
        pytest.param(
            (root(n("3814.1")), row("a", corrected("3810.1", "3.810.1")), row("b", n("4.0"))),
            CENTS,
            (Outcome.PASS, Decimal("0.15")),
            [],
            id="kept_digits_under_a_tolerance",
        ),
        pytest.param(
            (root(n("4.0")), row("a", corrected("0", ",")), row("b", n("4.0"))),
            EXACT,
            (Outcome.PASS, Decimal(0)),
            [],
            id="a_comma_under_an_exact_sum",
        ),
        pytest.param(
            (root(n("4.0")), row("a", corrected("0", ",")), row("b", n("4.0"))),
            CENTS,
            (Outcome.PASS, Decimal("0.15")),
            [f"{FIX} no exact passing check reads the corrected cell total of line=a"],
            id="a_comma_under_a_tolerance",
        ),
    ],
)
def test_a_text_that_reads_as_no_number_needs_an_exact_pass_or_its_digits(
    rows: tuple[Row, ...],
    tolerance: Tolerance,
    outcome: tuple[Outcome, Decimal],
    expected: list[str],
) -> None:
    outcomes, found = proofs_of(rows, column_adds("total", tolerance))
    assert outcomes == {"total_adds": outcome}
    assert found == expected


def test_a_percent_sign_and_a_mark_hide_no_value_from_the_gate() -> None:
    parts = tuple(row(f"p{index}", n("1.0")) for index in range(12))
    for value in ("6.1", "6.7"):
        sums = (root(n("18.4")), row("a", n(value)), *parts)
        assert proofs_of(sums, column_adds("total", CENTS))[0] == {
            "total_adds": (Outcome.PASS, Decimal("0.70"))
        }, value
    rows = (root(n("18.4")), row("a", corrected("6.7", "6.1%‡")), *parts)
    _, found = proofs_of(rows, column_adds("total", CENTS))
    assert found == [f"{FIX} no exact passing check reads the corrected cell total of line=a"]


@pytest.mark.parametrize(
    ("row_checks", "expected"),
    [
        pytest.param(
            (),
            [f"{FIX} {BESIDE} general of line=a", f"{SECOND} {BESIDE} general of line=b"],
            id="the_shared_sum_alone",
        ),
        pytest.param(
            (cells_adds("a"),),
            [f"{SECOND} {BESIDE} general of line=b"],
            id="a_row_sum_for_the_first",
        ),
        pytest.param((cells_adds("a"), cells_adds("b")), [], id="a_row_sum_for_each"),
    ],
)
def test_two_corrections_in_one_sum_do_not_prove_each_other(
    row_checks: tuple[RowSum, ...], expected: list[str]
) -> None:
    rows = (
        root(BLANK, n("73")),
        row("a", n("60"), corrected("53", "63"), n("7")),
        row("b", n("21"), second("20", "10"), n("1")),
    )
    outcomes, found = proofs_of(rows, column_adds("general"), *row_checks)
    assert set(outcomes.values()) == {(Outcome.PASS, Decimal(0))}
    assert found == expected


def test_a_correction_that_needs_no_sum_stands_beside_one_that_does() -> None:
    rows = (
        root(BLANK, n("4973")),
        row("a", BLANK, corrected("53", "63")),
        row("b", BLANK, second("4920", "4.920")),
    )
    declared = frozenset({(T, "general")})
    assert proofs_of(rows, column_adds("general"), declared=declared)[1] == []


def test_a_proof_refutes_and_stands_alone_in_one_result() -> None:
    rows = (
        root(BLANK, n("10.1")),
        row("a", n("10.2"), corrected("6.3", "6.1"), n("4.0")),
        row("b", BLANK, second("3.8", "4.0")),
    )
    outcomes, found = proofs_of(rows, column_adds("general", CENTS), cells_adds("a", CENTS))
    assert outcomes == {
        "general_adds": (Outcome.PASS, Decimal("0.15")),
        "a_adds": (Outcome.PASS, Decimal("0.15")),
    }
    assert found == [f"{FIX} {BESIDE} general of line=a", f"{SECOND} {BESIDE} general of line=b"]


def test_an_exact_pass_over_two_corrections_lets_no_part_of_a_failing_warn_sum_stand() -> None:
    assert warned_part((n("60"), corrected("53", "63"), n("7")), row_adds())[1] == []
    outcomes, found = warned_part((n("60"), corrected("53", "63"), second("7", "1")), row_adds())
    assert outcomes == [
        ("row_adds", Outcome.PASS, Severity.BLOCK),
        ("warned", Outcome.FAIL, Severity.WARN),
    ]
    assert found == [
        f"{FIX} a failing check reads the corrected cell general of line=a",
        f"{SECOND} {BESIDE} other of line=a",
    ]


OWN, OTHER_ONE, THIRD = (f"aaaaaaaa:untested:{name}" for name in ("own", "other", "third"))
CELL = "the untested cell general of line=a"


def untested(printed: str, seen: str, record: str = "own") -> Amount:
    return Amount(Decimal(printed), seen, WORDS, SourceKind.OCR, Reading.UNTESTED, record)


def refused_of(
    rows: tuple[Row, ...], *added: ChildrenSum | RowSum | RowDifference | Ratio
) -> tuple[dict[str, tuple[Outcome, Severity, Decimal]], list[str]]:
    tables = (table(*rows),)
    check_set = declare(T.name, EXACT)
    for check in added:
        check_set = check_set.add(check)
    report = run_checks(tables, (check_set,))
    outcomes = {r.key.check_id: (r.outcome, r.severity, r.bound) for r in report.results}
    found = refused_untested_readings(tables, (check_set,), report)
    assert {(f.severity, f.code, f.page) for f in found} <= {
        (Severity.BLOCK, "refused_untested_reading", 1)
    }
    return outcomes, [f"{f.subject} {f.message}" for f in found]


PASSES = (Outcome.PASS, Severity.BLOCK, Decimal("0.15"))
A_ROW = row("a", n("10.0"), untested("5.8", "5.7"), n("4.2"))
B_ROW = row("b", BLANK, n("3.0"))


@pytest.mark.parametrize(
    "rows",
    [
        pytest.param((root(BLANK, n("8.8")), A_ROW, B_ROW), id="a_part_of_each"),
        pytest.param(
            (
                root(BLANK, n("8.8")),
                row("a", untested("10.0", "10.1"), n("5.8"), n("4.2")),
                B_ROW,
            ),
            id="a_total",
        ),
        pytest.param(
            (
                root(BLANK, n("-8.8")),
                row("a", n("-10.0"), untested("-5.8", "(5.7)"), n("-4.2")),
                row("b", BLANK, n("-3.0")),
            ),
            id="a_negative",
        ),
    ],
)
def test_an_untested_cell_stands_where_each_sum_passes_with_both_values(
    rows: tuple[Row, ...],
) -> None:
    outcomes, found = refused_of(rows, cells_adds("a", CENTS), column_adds("general", CENTS))
    assert outcomes == {"a_adds": PASSES, "general_adds": PASSES}
    assert found == []


def test_two_untested_cells_of_one_sum_stand_where_it_passes_with_every_mix() -> None:
    rows = (
        root(BLANK, n("10.0")),
        row("a", BLANK, untested("6.0", "6.1")),
        row("b", BLANK, untested("4.0", "3.9", "other")),
    )
    outcomes, found = refused_of(rows, column_adds("general", CENTS))
    assert outcomes == {"general_adds": PASSES}
    assert found == []


@pytest.mark.parametrize("severity", list(Severity))
@pytest.mark.parametrize(
    ("total", "part"), [pytest.param("other", "general", id="part"), ("general", "other")]
)
def test_a_failing_sum_stops_an_untested_cell(total: str, part: str, severity: Severity) -> None:
    fails = RowSum("fails", total, (part,), Keys((key("a"),)), CENTS, severity)
    outcomes, found = refused_of((A_ROW,), cells_adds("a", CENTS), fails)
    assert outcomes == {"a_adds": PASSES, "fails": (Outcome.FAIL, severity, Decimal("0.10"))}
    assert found == [f"{OWN} a check that fails or lacks a value reads {CELL}"]


def test_an_acknowledged_failure_still_stops_an_untested_cell() -> None:
    sha = Sha256("a" * 64)
    (era,) = entry(TABLE).eras
    columns = tuple(spec.name for spec in era.columns[:3])
    total, own, part = columns
    checks = (
        declare("alpha", CENTS)
        .add(RowSum("adds", total, (own, part)))
        .add(RowSum("fails", part, (own,)))
    )
    alpha = replace(
        table(A_ROW, columns=columns, table_id=TableId("alpha")), doc_sha256=sha, era=era.name
    )
    (failure,) = run_checks((alpha,), (checks,)).failures()
    ack = Acknowledgment(
        "ack", AckKind.SOURCE_ARITHMETIC, (ExpectedFailure.of(failure),), "r", "s", date.min
    )
    with pytest.MonkeyPatch.context() as monkeypatch:
        repo = three_tables(monkeypatch)
        monkeypatch.setattr(
            "datadesk.core.checks.run.entry",
            lambda name: replace(
                entry(TABLE), name=name, dataset=f"d_{name}", checks_for=lambda _, __: checks
            ),
        )
        document = parsed_of(sha, "alpha", frozenset())
        assert isinstance(document.result, Parsed)
        document = replace(document, result=replace(document.result, tables=(alpha,)))
        stem = document.version.edition.stem()
        (checked,) = check_all([document], replace(repo, acks=(AcksFile("d_alpha", stem, (ack,)),)))
    assert checked.gate.covered == ((failure, "ack"),)
    assert checked.gate.blocking == ()
    assert not checked.gate.passed
    assert [f.subject for f in checked.gate.findings if f.code == "refused_untested_reading"] == [
        OWN
    ]


def test_a_sum_with_no_total_stops_an_untested_cell() -> None:
    rows = (root(BLANK, BLANK), A_ROW, B_ROW)
    outcomes, found = refused_of(rows, cells_adds("a", CENTS), column_adds("general", CENTS))
    assert outcomes == {
        "a_adds": PASSES,
        "general_adds": (Outcome.MISSING_TOTAL, Severity.BLOCK, Decimal("0.15")),
    }
    assert found == [f"{OWN} a check that fails or lacks a value reads {CELL}"]


def test_a_sum_that_misses_an_operand_stops_an_untested_cell() -> None:
    rows = (root(BLANK, n("8.8")), A_ROW, row("b"))
    outcomes, found = refused_of(rows, cells_adds("a", CENTS), column_adds("general", CENTS))
    assert outcomes == {
        "a_adds": PASSES,
        "general_adds": (Outcome.MISSING_OPERAND, Severity.BLOCK, Decimal("0.15")),
    }
    assert found == [f"{OWN} a check that fails or lacks a value reads {CELL}"]


def test_an_untested_cell_that_no_sum_reads_stops() -> None:
    rows = (A_ROW, row("c", n("10.0"), n("5.8"), n("4.2")))
    outcomes, found = refused_of(rows, cells_adds("c", CENTS))
    assert outcomes == {"c_adds": PASSES}
    assert found == [f"{OWN} no check reads {CELL}"]


@pytest.mark.parametrize(
    ("other", "exact"),
    [
        pytest.param("4.2", cells_adds("a"), id="fails_with_the_scan_s_value"),
        pytest.param(
            "0.0",
            RowDifference("a_adds", "general", "general", "other", Keys((key("a"),))),
            id="passes_with_any_value",
        ),
    ],
)
def test_an_exact_sum_stops_an_untested_cell(other: str, exact: RowSum | RowDifference) -> None:
    rows = (
        root(BLANK, n("8.8")),
        row("a", n("10.0"), untested("5.8", "5.7"), n(other)),
        B_ROW,
    )
    outcomes, found = refused_of(rows, exact, column_adds("general", CENTS))
    assert outcomes == {
        "a_adds": (Outcome.PASS, Severity.BLOCK, Decimal(0)),
        "general_adds": PASSES,
    }
    assert found == [f"{OWN} an exact check reads {CELL}"]


def test_an_untested_cell_that_a_sum_tells_from_the_scan_s_value_stops() -> None:
    rows = (
        root(BLANK, n("8.7")),
        row("a", n("10.0"), untested("5.8", "5.6"), n("4.2")),
        B_ROW,
    )
    outcomes, found = refused_of(rows, cells_adds("a", CENTS), column_adds("general", CENTS))
    assert outcomes == {"a_adds": PASSES, "general_adds": PASSES}
    assert found == [f"{OWN} a check does not pass with the value OCR read for {CELL}"]


def test_a_sum_the_scan_s_value_leaves_unevaluated_stops_an_untested_cell() -> None:
    rows = (
        root(BLANK, n("3.1")),
        row("a", n("1.0"), untested("0.1", "0.0"), n("10.0")),
        B_ROW,
    )
    ratio = Ratio("ratio", "total", "general", "other", Decimal(1), Keys((key("a"),)))
    outcomes, found = refused_of(rows, ratio, column_adds("general", CENTS))
    assert outcomes == {
        "ratio": (Outcome.PASS, Severity.BLOCK, Decimal("0.05")),
        "general_adds": PASSES,
    }
    assert found == [f"{OWN} a check does not pass with the value OCR read for {CELL}"]


def test_two_untested_cells_that_one_sum_tells_apart_only_together_stop() -> None:
    first, second_cell = untested("6.0", "6.1"), untested("4.0", "4.1", "other")
    for cells, stops in (
        ((first, n("4.0")), False),
        ((n("6.0"), second_cell), False),
        ((first, second_cell), True),
    ):
        rows = (
            root(BLANK, n("10.0")),
            row("a", BLANK, cells[0]),
            row("b", BLANK, cells[1]),
        )
        outcomes, found = refused_of(rows, column_adds("general", CENTS))
        assert outcomes == {"general_adds": PASSES}
        why = "a check does not pass with the values OCR read for two cells, one of them"
        assert found == (
            [f"{OWN} {why} {CELL}", f"{OTHER_ONE} {why} the untested cell general of line=b"]
            if stops
            else []
        )


def test_three_untested_cells_of_one_sum_stop() -> None:
    cells = (
        untested("6.0", "6.01"),
        untested("3.0", "3.01", "other"),
        untested("1.0", "1.01", "third"),
    )
    rows = tuple(row(name, BLANK, cell) for name, cell in zip("abc", cells, strict=True))
    outcomes, found = refused_of((root(BLANK, n("10.0")), *rows), column_adds("general", CENTS))
    assert outcomes == {"general_adds": (Outcome.PASS, Severity.BLOCK, Decimal("0.20"))}
    why = "a check reads two or more other untested cells beside the untested cell general of"
    assert found == [
        f"{OWN} {why} line=a",
        f"{OTHER_ONE} {why} line=b",
        f"{THIRD} {why} line=c",
    ]


def test_a_sum_that_reads_an_untested_cell_proves_no_correction() -> None:
    rows = (
        root(BLANK, n("73.0")),
        row("a", n("60.0"), corrected("53.0", "63.0"), n("7.0")),
        row("b", BLANK, untested("20.0", "20.1")),
    )
    outcomes, found = proofs_of(rows, column_adds("general", CENTS))
    assert outcomes == {"general_adds": (Outcome.PASS, Decimal("0.15"))}
    assert found == [
        f"{FIX} each check that proves it reads an untested cell or another corrected cell beside"
        " the corrected cell general of line=a"
    ]
    assert proofs_of(rows, column_adds("general", CENTS), cells_adds("a", CENTS))[1] == []


def test_an_untested_cell_whose_text_is_no_number_is_a_bug() -> None:
    rows = (row("a", n("10.0"), untested("5.8", "t"), n("4.2")),)
    with pytest.raises(ValueError, match="the untested cell of own reads 't', no number"):
        refused_of(rows, cells_adds("a", CENTS))

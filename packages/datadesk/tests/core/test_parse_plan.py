from dataclasses import replace
from datetime import date
from hashlib import sha256
from re import escape
from typing import Any

import pytest
from packages.datadesk.tests.core.editions import checked_of, parsed_document, repo

from checkedtables.cells import Amount, Cell, Dash
from checkedtables.checks.engine import Outcome
from checkedtables.kinds import DashMeaning, SourceKind
from checkedtables.records import CellRecords, CorrectedReading, ReviewedReading
from checkedtables.refs import Box, Sha256
from checkedtables.table import RowKey, RowKind, Severity
from checkedtables.words import Document
from datadesk.core import parse_plan
from datadesk.core.catalog import SourceCatalog
from datadesk.core.context import Failed, ParsedDocument, RepoSnapshot, Waiting
from datadesk.core.domain import (
    ArchiveIndex,
    DocumentVersion,
    EditionKey,
    Period,
    sort_versions,
)
from datadesk.core.glyphs import named_tool
from datadesk.core.ocr import OCR_CONFIG, OcrPage
from datadesk.core.parse_plan import (
    CONFIDENCE_FLOOR,
    ParseJob,
    ParsePlan,
    ParseSnapshot,
    WordJob,
    WordKey,
    ocr_word_key,
    parse_context,
    plan_parse,
    run_parse_job,
    text_layer_job,
    word_key,
)
from datadesk.core.records import (
    EditionNote,
    GlyphNames,
    NoteKind,
    RecordsFile,
    Renderer,
    RepoRecords,
    TablePages,
    Turn,
    WordSourcePlan,
)
from datadesk.core.registry.model import Registry
from datadesk.core.rowschemas import RowSchemaSource, RowSource, SchemaLabels, schema_for
from datadesk.core.tables.catalog import entry
from datadesk.shell.loaders.records import load_records

SHA = Sha256("5f238d579d4c1d7e2b3a4f5e6d7c8b9a0f1e2d3c4b5a69788796a5b4c3d2e1f0")
OTHER_SHA = Sha256("cbddaf2f9d4c1d7e2b3a4f5e6d7c8b9a0f1e2d3c4b5a69788796a5b4c3d2e1f0")
TOOL = "pdfplumber==0.11.10;pdfminer.six==20260107;words=1"
KEY = word_key(SHA, (35, 36), TOOL)
QUARTER = Period(date(2025, 7, 1), date(2025, 9, 30))
VERSION = DocumentVersion(
    sha256=SHA,
    edition=EditionKey("qcmr", QUARTER),
    listed_at="20251101000000",
    urls=(),
    title="Quarterly City Managers Report",
    printed_period=QUARTER,
    supersedes=None,
)
ROOT = RowKey.of(line="total_all_funds")
TOTAL = RowSource(ROOT, RowKind.TOTAL, SchemaLabels(("TOTAL ALL FUNDS",)))
GONE = RowSource(
    RowKey.of(line="gone"),
    RowKind.ITEM,
    SchemaLabels(("Gone",)),
    parent=ROOT,
    periods=(Period(date(2021, 7, 1), date(2025, 6, 30)),),
)
POSITIONS = RowSchemaSource("qcmr_positions", (TOTAL, GONE), root=ROOT)
REPO = RepoSnapshot(
    catalog=SourceCatalog(()),
    index=ArchiveIndex((VERSION,)),
    registry=Registry((), (), ()),
    rows=(POSITIONS, RowSchemaSource("qcmr_cash", (TOTAL,))),
    records=RepoRecords(()),
)
JOB = ParseJob(SHA, "qcmr_positions", ())
NONE = RepoRecords(())
SCAN_SHA = Sha256("dd05f1236aeb94dd0abd5eec080efee193daf95b175103213da8c1b73ca51d7b")
SCAN_EDITION = EditionKey("qcmr", Period(date(2009, 4, 1), date(2009, 6, 30)))
SCAN_SOURCE = WordSourcePlan("ws", SCAN_SHA, (), SourceKind.OCR, "a scan")
SCAN_PAGES = TablePages("tp", SCAN_SHA, "qcmr_positions", 34, 35, Turn.QUARTER, "a scan")
SCAN_RECORDS = RepoRecords((RecordsFile(SCAN_EDITION.stem(), (SCAN_SOURCE,), (SCAN_PAGES,)),))
FIRST = OcrPage(SCAN_SHA, 34, Turn.QUARTER, OCR_CONFIG)
SECOND = replace(FIRST, number=35)
CASH_TABLES = (
    "qcmr_cash_revenue",
    "qcmr_cash_expense",
    "qcmr_cash_lifecycle",
    "qcmr_cash_balances",
)


def test_a_word_key_is_the_sha256_of_the_format_the_sha_the_pages_and_the_tool() -> None:
    text = f'[1,"{SHA}",[35,36],"{TOOL}"]'
    assert sha256(text.encode()).hexdigest() == KEY
    assert type(KEY) is WordKey


@pytest.mark.parametrize(
    ("doc_sha256", "pages", "tool"),
    [
        pytest.param(OTHER_SHA, (35, 36), TOOL, id="another_sha"),
        pytest.param(SHA, (35,), TOOL, id="fewer_pages"),
        pytest.param(SHA, (34, 35), TOOL, id="other_pages"),
        pytest.param(SHA, (), TOOL, id="every_page"),
        pytest.param(SHA, (35, 36), TOOL.replace("words=1", "words=2"), id="another_tool"),
    ],
)
def test_a_word_key_changes_with_each_input(
    doc_sha256: Sha256, pages: tuple[int, ...], tool: str
) -> None:
    assert word_key(doc_sha256, pages, tool) != KEY


NAMES = GlyphNames("g", SHA, "BBBPJE+Arial-BoldMT", (OTHER_SHA,), ((19, "0"), (20, "1")), "r")


def test_a_file_with_no_names_keeps_its_word_key() -> None:
    job = text_layer_job(SHA, (35, 36), (), TOOL)
    assert job == WordJob(SHA, (35, 36), SourceKind.TEXT_LAYER, KEY)
    text = f'[1,"{SHA}",[35,36],"{TOOL}"]'
    assert job.cache_key == sha256(text.encode()).hexdigest()


def test_changed_names_give_another_word_key() -> None:
    other = replace(NAMES, id="h", font="BBBPJF+ArialMT")
    held = [
        (),
        (NAMES,),
        (replace(NAMES, names=((19, "0"), (20, "7"))),),
        (replace(NAMES, names=((19, "0"),)),),
        (replace(NAMES, names=((20, "0"), (21, "1"))),),
        (replace(NAMES, font=other.font),),
        (NAMES, other),
    ]
    keys = [text_layer_job(SHA, (), names, TOOL).cache_key for names in held]
    assert len(set(keys)) == len(held)
    assert keys[1] == word_key(SHA, (), named_tool(TOOL, (NAMES,)))
    again = (other, replace(NAMES, reason="another"))
    assert text_layer_job(SHA, (), again, TOOL).cache_key == keys[-1]


def test_a_word_key_changes_with_the_format_number(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(parse_plan, "FORMAT", parse_plan.FORMAT + 1)
    assert word_key(SHA, (35, 36), TOOL) != KEY


def test_a_word_key_equals_its_text_and_shows_its_type() -> None:
    text = "ab" * 32
    assert WordKey(text) == text
    assert repr(WordKey(text)) == f"WordKey('{text}')"


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("AB" * 32, id="upper_case"),
        pytest.param("a" * 63, id="63_characters"),
        pytest.param("a" * 65, id="65_characters"),
        pytest.param("g" * 64, id="not_hex"),
        pytest.param(f"{'a' * 64}\n", id="a_trailing_newline"),
        pytest.param(b"a" * 64, id="bytes"),
        pytest.param(None, id="none"),
    ],
)
def test_a_word_key_refuses_what_is_not_64_lowercase_hex_characters(text: Any) -> None:
    with pytest.raises(ValueError, match="not 64 lowercase hex"):
        WordKey(text)


def test_a_word_job_takes_ascending_pages_and_an_empty_tuple_for_every_page() -> None:
    assert WordJob(SHA, (1, 35, 36), SourceKind.TEXT_LAYER, KEY).pages == (1, 35, 36)
    assert WordJob(SHA, (), SourceKind.OCR, KEY).pages == ()


@pytest.mark.parametrize(
    "pages",
    [
        pytest.param((35, 35), id="a_page_twice"),
        pytest.param((36, 35), id="pages_out_of_order"),
        pytest.param((0, 35), id="a_page_below_1"),
        pytest.param((-2,), id="a_negative_page"),
    ],
)
def test_a_word_job_refuses_pages_that_are_not_strictly_ascending_from_1(
    pages: tuple[int, ...],
) -> None:
    with pytest.raises(ValueError, match=escape(str(pages))):
        WordJob(SHA, pages, SourceKind.TEXT_LAYER, KEY)


def test_a_parse_context_narrows_the_job_s_schema_to_its_file_and_gives_no_record() -> None:
    context = parse_context(JOB, REPO)
    assert context.version == VERSION
    assert context.schemas == (schema_for(POSITIONS, VERSION, REPO.registry),)
    assert [row.key for row in context.schema("qcmr_positions").rows] == [ROOT]
    assert context.registry == REPO.registry
    assert context.cell_records == CellRecords((), (), CONFIDENCE_FLOOR)
    assert (context.notes, context.table_pages) == ((), ())
    assert CONFIDENCE_FLOOR == 95.0


def test_a_parse_context_refuses_a_file_the_index_lacks() -> None:
    with pytest.raises(KeyError, match=OTHER_SHA):
        parse_context(ParseJob(OTHER_SHA, "qcmr_positions", ()), REPO)


def test_run_parse_job_parses_the_job_s_table_from_the_document() -> None:
    parsed = run_parse_job(JOB, Document(SHA, ()), parse_context(JOB, REPO))
    assert isinstance(parsed, ParsedDocument)
    assert (parsed.version, parsed.table, parsed.doc) == (
        VERSION,
        "qcmr_positions",
        Document(SHA, ()),
    )
    assert isinstance(parsed.result, Failed)
    assert {finding.severity for finding in parsed.result.findings} == {Severity.BLOCK}


def test_run_parse_job_refuses_a_document_of_another_file() -> None:
    with pytest.raises(ValueError, match=OTHER_SHA[:8]):
        run_parse_job(JOB, Document(OTHER_SHA, ()), parse_context(JOB, REPO))


def version(edition: EditionKey, sha: Sha256, supersedes: Sha256 | None = None) -> DocumentVersion:
    return DocumentVersion(sha, edition, sha[:14], (), "", edition.period, supersedes)


def test_plan_parse_gives_a_word_job_only_for_a_version_whose_key_the_cache_lacks() -> None:
    held, lacked = Sha256("1" * 64), Sha256("2" * 64)
    older = EditionKey("qcmr", Period(date(2025, 4, 1), date(2025, 6, 30)))
    index = ArchiveIndex((version(older, held), version(EditionKey("qcmr", QUARTER), lacked)))
    snapshot = ParseSnapshot(index, NONE, frozenset({word_key(held, (), TOOL)}), TOOL, frozenset())
    lacked_key = word_key(lacked, (), TOOL)
    assert plan_parse(snapshot).extract == (WordJob(lacked, (), SourceKind.TEXT_LAYER, lacked_key),)
    keys = frozenset({word_key(held, (), TOOL), lacked_key})
    every = ParseSnapshot(index, NONE, keys, TOOL, frozenset())
    assert plan_parse(every).extract == ()


def test_plan_parse_gives_one_parse_job_for_each_current_version_and_table_of_its_series() -> None:
    first, second, other = Sha256("1" * 64), Sha256("2" * 64), Sha256("3" * 64)
    quarter = EditionKey("qcmr", QUARTER)
    versions = (
        version(EditionKey("qcmr", Period(date(2025, 4, 1), date(2025, 6, 30))), other),
        version(quarter, first),
        replace(version(quarter, second, supersedes=first), listed_at="9" * 14),
        version(EditionKey("qsmr", QUARTER), Sha256("4" * 64)),
    )
    index = ArchiveIndex(sort_versions(versions))
    plan = plan_parse(ParseSnapshot(index, NONE, frozenset(), TOOL, frozenset()))
    assert plan.parse == (
        ParseJob(other, "qcmr_positions", (word_key(other, (), TOOL),)),
        ParseJob(other, "qcmr_obligations", (word_key(other, (), TOOL),)),
        ParseJob(other, "qcmr_personal_services", (word_key(other, (), TOOL),)),
        *(ParseJob(other, table, (word_key(other, (), TOOL),)) for table in CASH_TABLES),
        ParseJob(second, "qcmr_positions", (word_key(second, (), TOOL),)),
        ParseJob(second, "qcmr_obligations", (word_key(second, (), TOOL),)),
        ParseJob(second, "qcmr_personal_services", (word_key(second, (), TOOL),)),
        *(ParseJob(second, table, (word_key(second, (), TOOL),)) for table in CASH_TABLES),
    )
    assert [job.doc_sha256 for job in plan.extract] == [other, second]
    assert plan == ParsePlan(plan.extract, (), plan.parse, (), ())


def test_each_word_job_holds_the_names_of_its_own_file() -> None:
    first, second, plain = Sha256("1" * 64), Sha256("2" * 64), Sha256("3" * 64)
    quarters = [(date(2025, 1, 1), date(2025, 3, 31)), (date(2025, 4, 1), date(2025, 6, 30))]
    editions = [EditionKey("qcmr", Period(*quarter)) for quarter in quarters]
    index = ArchiveIndex(
        sort_versions(
            (
                version(editions[0], first),
                version(editions[1], second),
                version(EditionKey("qcmr", QUARTER), plain),
            )
        )
    )
    named = {sha: replace(NAMES, id=sha[:1], doc_sha256=sha) for sha in (first, second)}
    records = RepoRecords(
        tuple(
            RecordsFile(edition.stem(), (), glyph_names=(named[sha],))
            for edition, sha in zip(editions, (first, second), strict=True)
        )
    )
    plan = plan_parse(ParseSnapshot(index, records, frozenset(), TOOL, frozenset()))
    assert [(job.doc_sha256, job.names) for job in plan.extract] == [
        (first, (named[first],)),
        (second, (named[second],)),
        (plain, ()),
    ]
    keys = {job.doc_sha256: job.cache_key for job in plan.extract}
    assert keys[first] == word_key(first, (), named_tool(TOOL, (named[first],)))
    assert keys[plain] == word_key(plain, (), TOOL)
    assert {(job.doc_sha256, job.word_keys) for job in plan.parse} == {
        (sha, (key,)) for sha, key in keys.items()
    }
    unnamed = plan_parse(ParseSnapshot(index, NONE, frozenset(), TOOL, frozenset()))
    assert unnamed.extract[2] == plan.extract[2]
    assert not {job.cache_key for job in unnamed.extract[:2]} & set(keys.values())


def scan_index() -> ArchiveIndex:
    text = version(EditionKey("qcmr", QUARTER), SHA)
    return ArchiveIndex(sort_versions((version(SCAN_EDITION, SCAN_SHA), text)))


@pytest.mark.parametrize(
    ("turn", "degrees"),
    [
        pytest.param(Turn.NONE, 0, id="upright_as_fy2008_q1"),
        pytest.param(Turn.QUARTER, 90, id="a_quarter_turn"),
    ],
)
def test_a_scan_is_read_from_its_archived_responses_alone(turn: Turn, degrees: int) -> None:
    index = scan_index()
    records = RepoRecords(
        (RecordsFile(SCAN_EDITION.stem(), (SCAN_SOURCE,), (replace(SCAN_PAGES, turn=turn),)),)
    )
    first, second = (replace(page, turn=turn) for page in (FIRST, SECOND))
    archived = frozenset({first.key, second.key})
    plan = plan_parse(ParseSnapshot(index, records, frozenset(), TOOL, archived))
    text_key = word_key(SHA, (), TOOL)
    assert plan.extract == (WordJob(SHA, (), SourceKind.TEXT_LAYER, text_key),)
    assert plan.decode == (first, second)
    assert plan.parse == (
        ParseJob(SCAN_SHA, "qcmr_positions", (ocr_word_key(first), ocr_word_key(second))),
        ParseJob(SHA, "qcmr_positions", (text_key,)),
        ParseJob(SHA, "qcmr_obligations", (text_key,)),
        ParseJob(SHA, "qcmr_personal_services", (text_key,)),
        *(ParseJob(SHA, table, (text_key,)) for table in CASH_TABLES),
    )
    assert (plan.waiting, plan.ocr_missing) == ((), ())
    tool = f"{OCR_CONFIG};turn={degrees};words=1"
    assert ocr_word_key(first) == word_key(SCAN_SHA, (34,), tool)
    cached = frozenset({ocr_word_key(first), ocr_word_key(second), text_key})
    again = plan_parse(ParseSnapshot(index, records, cached, TOOL, archived))
    assert (again.extract, again.decode, again.parse) == ((), (), plan.parse)


def test_a_table_is_parsed_from_the_envelope_of_each_page_at_the_page_s_own_turn() -> None:
    turned = replace(SCAN_PAGES, other_turns=((35, Turn.HALF),))
    records = RepoRecords((RecordsFile(SCAN_EDITION.stem(), (SCAN_SOURCE,), (turned,)),))
    second = replace(SECOND, turn=Turn.HALF)
    archived = frozenset({FIRST.key, SECOND.key})
    lacking = plan_parse(ParseSnapshot(scan_index(), records, frozenset(), TOOL, archived))
    assert lacking.ocr_missing == (second,)
    plan = plan_parse(
        ParseSnapshot(scan_index(), records, frozenset(), TOOL, archived | {second.key})
    )
    assert (plan.decode, plan.ocr_missing) == ((FIRST, second), ())
    assert plan.parse[0] == ParseJob(
        SCAN_SHA, "qcmr_positions", (ocr_word_key(FIRST), ocr_word_key(second))
    )


def test_a_scan_with_a_page_that_has_no_envelope_waits_and_every_other_file_is_parsed() -> None:
    index = scan_index()
    plan = plan_parse(ParseSnapshot(index, SCAN_RECORDS, frozenset(), TOOL, frozenset({FIRST.key})))
    scan = index.by_sha(SCAN_SHA)
    assert scan is not None
    assert plan.waiting == (
        ParsedDocument(scan, "qcmr_positions", Document(SCAN_SHA, ()), Waiting((SECOND,))),
    )
    assert plan.ocr_missing == (SECOND,)
    assert [(job.doc_sha256, job.table) for job in plan.parse] == [
        (SHA, "qcmr_positions"),
        (SHA, "qcmr_obligations"),
        (SHA, "qcmr_personal_services"),
        *((SHA, table) for table in CASH_TABLES),
    ]
    assert [job.doc_sha256 for job in plan.extract] == [SHA]
    assert plan.decode == ()
    none = plan_parse(ParseSnapshot(index, SCAN_RECORDS, frozenset(), TOOL, frozenset()))
    assert none.ocr_missing == (FIRST, SECOND)


def test_a_page_whose_response_is_saved_is_imported_and_never_asked_for() -> None:
    saved = replace(
        SCAN_PAGES, id="tp2", table="qcmr_obligations", last=36, pages=(34, 36), turn=Turn.NONE,
        render=Renderer.PYMUPDF,
    )  # fmt: skip
    records = RepoRecords((RecordsFile(SCAN_EDITION.stem(), (SCAN_SOURCE,), (SCAN_PAGES, saved)),))
    plan = plan_parse(ParseSnapshot(scan_index(), records, frozenset(), TOOL, frozenset()))
    drawn = OcrPage(SCAN_SHA, 34, Turn.NONE, f"{OCR_CONFIG};render=pymupdf")
    assert plan.to_ask == (FIRST, SECOND)
    assert plan.to_import == (drawn, replace(drawn, number=36))
    assert plan.ocr_missing == (*plan.to_ask, *plan.to_import)


def test_a_word_source_that_sends_no_page_to_ocr_leaves_the_file_on_its_text_layer() -> None:
    named = replace(SCAN_SOURCE, pages=(34, 35))
    records = RepoRecords((RecordsFile(SCAN_EDITION.stem(), (named,), (SCAN_PAGES,)),))
    plan = plan_parse(ParseSnapshot(scan_index(), records, frozenset(), TOOL, frozenset()))
    assert [job.doc_sha256 for job in plan.extract] == [SCAN_SHA, SHA]
    assert (plan.decode, plan.waiting, plan.ocr_missing) == ((), (), ())


def test_a_parse_context_holds_the_table_pages_records_of_its_file_alone() -> None:
    index = scan_index()
    other = replace(SCAN_PAGES, id="tp2", doc_sha256=SHA)
    records = RepoRecords(
        (
            *SCAN_RECORDS.files,
            RecordsFile(EditionKey("qcmr", QUARTER).stem(), (), (other,)),
        )
    )
    repo = replace(REPO, index=index, records=records)
    scan = parse_context(ParseJob(SCAN_SHA, "qcmr_positions", ()), repo)
    assert scan.table_pages == (SCAN_PAGES,)
    assert parse_context(JOB, repo).table_pages == (other,)


def test_a_parse_context_holds_the_notes_readings_and_pages_of_its_own_table_alone() -> None:
    box = Box(1.0, 2.0, 3.0, 4.0)

    def records_of(table: str) -> tuple[TablePages, EditionNote, ReviewedReading, CorrectedReading]:
        return (
            replace(SCAN_PAGES, id=f"{table}_pages", table=table),
            EditionNote(f"{table}_note", NoteKind.BLANK_CELL, SCAN_SHA, table, 34, "X", "y", "r"),
            ReviewedReading(
                f"{table}_read", SCAN_SHA, table, 34, box, SourceKind.OCR, "1", "1", "r"
            ),
            CorrectedReading(
                f"{table}_fix", SCAN_SHA, table, 34, box, "63", "53", "ink", "owner", date.min
            ),
        )

    p1_pages, p1_note, p1_read, p1_fix = records_of("qcmr_positions")
    cash_pages, cash_note, cash_read, cash_fix = records_of("qcmr_cash")
    file = RecordsFile(
        SCAN_EDITION.stem(),
        (SCAN_SOURCE,),
        (p1_pages, cash_pages),
        (p1_note, cash_note),
        (p1_read, cash_fix, cash_read, p1_fix),
    )
    repo = replace(REPO, index=scan_index(), records=RepoRecords((file,)))
    p1 = parse_context(ParseJob(SCAN_SHA, "qcmr_positions", ()), repo)
    cash = parse_context(ParseJob(SCAN_SHA, "qcmr_cash", ()), repo)
    assert (p1.table_pages, p1.notes, p1.cell_records.readings) == (
        (p1_pages,),
        (p1_note,),
        (p1_read, p1_fix),
    )
    assert (cash.table_pages, cash.notes, cash.cell_records.readings) == (
        (cash_pages,),
        (cash_note,),
        (cash_fix, cash_read),
    )


def test_each_table_of_a_scan_waits_for_its_own_pages_alone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    positions = entry("qcmr_positions")
    tables = (positions, replace(positions, name="qcmr_cash"), replace(positions, name="o3"))
    monkeypatch.setattr(parse_plan, "TABLES", tables)
    cash = replace(SCAN_PAGES, id="cash", table="qcmr_cash", first=36, last=36)
    records = RepoRecords((RecordsFile(SCAN_EDITION.stem(), (SCAN_SOURCE,), (SCAN_PAGES, cash)),))
    third = OcrPage(SCAN_SHA, 36, Turn.QUARTER, OCR_CONFIG)
    index = scan_index()
    plan = plan_parse(
        ParseSnapshot(index, records, frozenset(), TOOL, frozenset({FIRST.key, SECOND.key}))
    )
    scan = index.by_sha(SCAN_SHA)
    assert scan is not None
    assert plan.decode == (FIRST, SECOND)
    assert [(job.doc_sha256, job.table) for job in plan.parse] == [
        (SCAN_SHA, "qcmr_positions"),
        (SHA, "qcmr_positions"),
        (SHA, "qcmr_cash"),
        (SHA, "o3"),
    ]
    assert plan.parse[0].word_keys == (ocr_word_key(FIRST), ocr_word_key(SECOND))
    assert plan.waiting == (
        ParsedDocument(scan, "qcmr_cash", Document(SCAN_SHA, ()), Waiting((third,))),
    )
    assert plan.ocr_missing == (third,)


def test_a_dash_rule_of_a_records_file_reaches_the_cell_the_check_and_the_provenance() -> None:
    edition = "qcmr:2025-09-30:none"
    printed = parsed_document(edition)
    aviation = RowKey.of(dept="phl_dept_aviation")
    (table,) = printed.tables
    (zero,) = [row.cells[0] for row in table.rows if row.key == aviation]
    assert isinstance(zero, Amount)
    assert (table.columns[0].name, zero.printed) == ("prior_general", 0)
    (dash,) = zero.words
    pages = tuple(
        replace(page, words=tuple(replace(w, text="-") if w.ref == dash else w for w in page.words))
        for page in printed.doc.pages
    )
    doc = replace(printed.doc, pages=pages)

    def checked_under(columns: str) -> tuple[Cell, set[Outcome], bool, set[str]]:
        text = f"""
[[dash_rule]]
id = "aviation"
doc_sha256 = "{doc.sha256}"
table = "qcmr_positions"
columns = [{columns}]
rows = ["{aviation}"]
meaning = "zero"
evidence = "The page prints 0 there."
"""
        records = load_records(
            [("records/qcmr/qcmr_2025_09_30.toml", text)],
            repo().index,
            frozenset({"qcmr_positions"}),
        )
        assert isinstance(records, RepoRecords), records
        snapshot = replace(repo(), records=records)
        job = ParseJob(doc.sha256, "qcmr_positions", ())
        parsed = run_parse_job(job, doc, parse_context(job, snapshot))
        (built,) = parsed.tables
        (cell,) = [row.cells[0] for row in built.rows if row.key == aviation]
        (checked,) = checked_of([parsed], snapshot)
        outcomes = {
            result.outcome
            for result in checked.report.results
            if any((each.row, each.column) == (aviation, "prior_general") for each in result.parts)
        }
        found = {f.code for f in checked.gate.findings if f.severity is Severity.BLOCK}
        return cell, outcomes, checked.gate.passed, found

    ruled = Dash("-", (dash,), DashMeaning.ZERO, "aviation")
    assert checked_under('"prior_general"') == (ruled, {Outcome.PASS}, True, set())
    unruled = Dash("-", (dash,), DashMeaning.NO_VALUE)
    assert checked_under('"actual_general"') == (
        unruled,
        {Outcome.MISSING_OPERAND},
        False,
        {"unused_record"},
    )

from dataclasses import replace
from datetime import date
from hashlib import sha256
from re import escape
from typing import Any

import pytest

from checkedtables.kinds import SourceKind
from checkedtables.records import CellRecords
from checkedtables.refs import Sha256
from checkedtables.table import RowKey, RowKind, Severity
from checkedtables.words import Document
from datadesk.core import parse_plan
from datadesk.core.catalog import SourceCatalog
from datadesk.core.context import Failed, ParsedDocument, RepoSnapshot
from datadesk.core.domain import (
    ArchiveIndex,
    DocumentVersion,
    EditionKey,
    Period,
    sort_versions,
)
from datadesk.core.parse_plan import (
    CONFIDENCE_FLOOR,
    ParseJob,
    ParsePlan,
    ParseSnapshot,
    WordJob,
    WordKey,
    parse_context,
    plan_parse,
    run_parse_job,
    word_key,
)
from datadesk.core.records import RepoRecords
from datadesk.core.registry.model import Registry
from datadesk.core.rowschemas import RowSchemaSource, RowSource, SchemaLabels, schema_for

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
    assert WordJob(SHA, (1, 35, 36), SourceKind.TEXT_LAYER, None, KEY).pages == (1, 35, 36)
    assert WordJob(SHA, (), SourceKind.OCR, SourceKind.TEXT_LAYER, KEY).pages == ()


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
        WordJob(SHA, pages, SourceKind.TEXT_LAYER, None, KEY)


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
    snapshot = ParseSnapshot(index, frozenset({word_key(held, (), TOOL)}), TOOL)
    lacked_key = word_key(lacked, (), TOOL)
    assert plan_parse(snapshot).extract == (
        WordJob(lacked, (), SourceKind.TEXT_LAYER, None, lacked_key),
    )
    every = ParseSnapshot(index, frozenset({word_key(held, (), TOOL), lacked_key}), TOOL)
    assert plan_parse(every).extract == ()


def test_plan_parse_gives_one_parse_job_for_each_current_version_and_table_of_its_series() -> None:
    first, second, other = Sha256("1" * 64), Sha256("2" * 64), Sha256("3" * 64)
    quarter = EditionKey("qcmr", QUARTER)
    versions = (
        version(EditionKey("qcmr", Period(date(2025, 4, 1), date(2025, 6, 30))), other),
        version(quarter, first),
        replace(version(quarter, second, supersedes=first), listed_at="9" * 14),
        version(EditionKey("collections_city", QUARTER), Sha256("4" * 64)),
    )
    index = ArchiveIndex(sort_versions(versions))
    plan = plan_parse(ParseSnapshot(index, frozenset(), TOOL))
    assert plan.parse == (
        ParseJob(other, "qcmr_positions", (word_key(other, (), TOOL),)),
        ParseJob(second, "qcmr_positions", (word_key(second, (), TOOL),)),
    )
    assert [job.doc_sha256 for job in plan.extract] == [other, second]
    assert plan == ParsePlan(plan.extract, plan.parse)

from collections import Counter
from datetime import date
from pathlib import Path

from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from datadesk.core.context import RepoSnapshot
from datadesk.core.domain import DocumentVersion, EditionKey, Period, Via
from datadesk.core.fetch import INDEX_PATH
from datadesk.core.index import parse_index, render_index
from datadesk.core.parse_plan import ParseSnapshot, plan_parse
from datadesk.core.records import Turn
from datadesk.shell.gather import gather_repo

REPO = Path(__file__).parents[1]
INVENTORY = REPO / "docs" / "evidence" / "inventory" / "qcmr.tsv"
INDEX = REPO / INDEX_PATH

QUARTER_ENDS = ((3, 31), (6, 30), (9, 30), (12, 31))
FIRST, LAST = date(2007, 9, 30), date(2026, 6, 30)
EDITIONS = {
    edition.id(): edition
    for edition in (
        EditionKey("qcmr", Period(date(year, month - 2, 1), date(year, month, day)))
        for year in range(FIRST.year, LAST.year + 1)
        for month, day in QUARTER_ENDS
        if FIRST <= date(year, month, day) <= LAST
    )
}
CAPTURE = "qcmr:2009-06-30:none"


def inventory() -> list[dict[str, str]]:
    header, *lines = INVENTORY.read_text(encoding="utf-8").splitlines()
    names = header.split("\t")
    return [dict(zip(names, line.split("\t"), strict=True)) for line in lines]


def indexed() -> tuple[DocumentVersion, ...]:
    return parse_index(INDEX.read_text(encoding="utf-8")).versions


def is_iso_date(text: str) -> bool:
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def test_each_expected_edition_has_a_row_and_an_indexed_version() -> None:
    assert sorted(row["edition"] for row in inventory()) == sorted(EDITIONS)
    editions = {version.edition for version in indexed()}
    assert [name for name, edition in EDITIONS.items() if edition not in editions] == []


def test_each_inventory_pair_is_indexed_once() -> None:
    pairs = [(EDITIONS[row["edition"]], Sha256(row["sha256"])) for row in inventory()]
    lines = Counter((version.edition, version.sha256) for version in indexed())
    assert len(pairs) == len(EDITIONS) == 76
    assert {pair: lines[pair] for pair in pairs} == dict.fromkeys(pairs, 1)


def test_each_edition_is_indexed_under_its_inventory_sha() -> None:
    rows = inventory()
    filed = {version.sha256: version.edition for version in indexed()}
    assert len(rows) == len(EDITIONS) == 76
    assert [(row["sha256"], filed.get(row["sha256"])) for row in rows] == [
        (row["sha256"], EDITIONS[row["edition"]]) for row in rows
    ]


def test_every_inventory_row_is_checked() -> None:
    rows = inventory()
    assert len(rows) == len(EDITIONS)
    assert [row["edition"] for row in rows if not is_iso_date(row["checked"])] == []


def test_render_index_gives_back_the_committed_index_byte_for_byte() -> None:
    committed = INDEX.read_bytes()
    assert render_index(parse_index(committed.decode("utf-8"))).encode("utf-8") == committed


def test_each_line_holds_its_inventory_url_and_only_the_capture_came_from_the_wayback() -> None:
    by_sha = {version.sha256: version for version in indexed()}
    rows = inventory()
    assert [
        row["edition"] for row in rows if row["url"] not in by_sha[Sha256(row["sha256"])].urls
    ] == []
    assert [v.edition.id() for v in by_sha.values() if v.via is Via.WAYBACK] == [CAPTURE]


def test_each_edition_whose_cover_prints_no_period_has_one_word_source_of_ocr_on_every_page() -> (
    None
):
    repo = gather_repo(REPO)
    assert isinstance(repo, RepoSnapshot), repo
    unread = {
        Sha256(row["sha256"]): row["edition"] for row in inventory() if not row["page1_period"]
    }
    files = [file for file in repo.records.files if file.stem.startswith("qcmr_")]
    sources = [plan for file in files for plan in file.word_sources]
    assert len(unread) == len(sources) == 26
    assert {plan.doc_sha256: (plan.source, plan.pages, plan.compare) for plan in sources} == (
        dict.fromkeys(unread, (SourceKind.OCR, (), None))
    )
    filed = {plan.doc_sha256: file.stem for file in files for plan in file.word_sources}
    assert {sha: EDITIONS[edition].stem() for sha, edition in unread.items()} == filed
    lines = {version.sha256: version for version in indexed()}
    assert [lines[sha].printed_period for sha in unread] == [None] * 26


def test_with_no_envelope_the_26_scans_wait_on_their_52_pages_and_none_reads_its_text_layer() -> (
    None
):
    repo = gather_repo(REPO)
    assert isinstance(repo, RepoSnapshot), repo
    scans = {Sha256(row["sha256"]) for row in inventory() if not row["page1_period"]}
    plan = plan_parse(ParseSnapshot(repo.index, repo.records, frozenset(), "tool", frozenset()))
    assert len(scans) == 26
    edition = {v.sha256: v.edition.id() for v in indexed() if v.edition.series == "qcmr"}
    assert {each.version.sha256 for each in plan.waiting if each.version.sha256 in edition} == scans
    declared = {
        (record.doc_sha256, number, record.turn)
        for file in repo.records.files
        if file.stem.startswith("qcmr_")
        for record in file.table_pages
        for number in range(record.first, record.last + 1)
    }
    missing = [
        (page.doc_sha256, page.number, page.turn)
        for page in plan.ocr_missing
        if page.doc_sha256 in edition
    ]
    assert (len(missing), set(missing)) == (52, declared)
    assert [(edition[sha], number) for sha, number, turn in missing if turn is Turn.NONE] == [
        ("qcmr:2007-09-30:none", 40),
        ("qcmr:2007-09-30:none", 41),
        ("qcmr:2007-12-31:none", 39),
        ("qcmr:2007-12-31:none", 40),
    ]
    extracted = {job.doc_sha256 for job in plan.extract}
    assert extracted & set(edition) == set(edition) - scans
    assert [job.doc_sha256 for job in plan.parse if job.doc_sha256 in scans] == []

from calendar import monthrange
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from datadesk.core.context import ParsedDocument, RepoSnapshot, Waiting
from datadesk.core.domain import DocumentVersion, EditionKey, Period, Via
from datadesk.core.fetch import INDEX_PATH
from datadesk.core.index import parse_index, render_index
from datadesk.core.ocr import OcrPage, ocr_pages
from datadesk.core.parse_plan import ParseSnapshot, ocr_word_key, plan_parse
from datadesk.core.periods import month_ending
from datadesk.core.records import TablePages, Turn, records_for
from datadesk.shell.gather import gather_repo

REPO = Path(__file__).parents[1]
INVENTORY = REPO / "docs" / "evidence" / "inventory" / "qcmr.tsv"
INDEX = REPO / INDEX_PATH

QUARTER_ENDS = ((3, 31), (6, 30), (9, 30), (12, 31))
FIRST, LAST = date(2006, 9, 30), date(2026, 9, 30)
EDITIONS = {
    edition.id(): edition
    for edition in (
        EditionKey("qcmr", Period(date(year, month - 2, 1), date(year, month, day)))
        for year in range(FIRST.year, LAST.year + 1)
        for month, day in QUARTER_ENDS
        if FIRST <= date(year, month, day) <= LAST
    )
}
MONTHS = [
    month_ending(date(year, month, monthrange(year, month)[1]))
    for year in range(2014, 2027)
    for month in range(1, 13)
    if (2014, 7) <= (year, month) <= (2026, 5)
]
CAPTURES = {
    "qcmr:2006-09-30:none",
    "qcmr:2009-06-30:none",
    "wage_industry:2022-12-31:none",
    "wage_industry:2024-03-31:none",
}
TAX_SERIES = {
    "birt_sector": 6,
    "rtt": 60,
    "sales_sector": 7,
    "wage_industry": 108,
    "wage_residency": 4,
}
P1 = "qcmr_positions"
O3 = "qcmr_personal_services"


@dataclass(frozen=True, slots=True)
class ScanPages:
    cash: int
    o3: int
    o3_last: int
    o2_turn: Turn
    cash_turn: Turn
    o3_turn: Turn
    other_turns: tuple[tuple[int, Turn], ...] = ()

    def at(self, number: int, turn: Turn) -> tuple[int, Turn]:
        return number, dict(self.other_turns).get(number, turn)


N, Q, H = Turn.NONE, Turn.QUARTER, Turn.HALF
SCAN_PAGES = {
    "qcmr:2006-09-30:none": ScanPages(70, 23, 34, Q, Q, Q),
    "qcmr:2006-12-31:none": ScanPages(86, 27, 38, Q, Q, Q),
    "qcmr:2007-03-31:none": ScanPages(71, 24, 35, N, N, N, ((24, Q), (31, Q), (34, Q), (71, H))),
    "qcmr:2007-06-30:none": ScanPages(71, 25, 36, N, N, N, ((35, Q), (36, Q))),
    "qcmr:2007-09-30:none": ScanPages(71, 25, 35, N, N, N),
    "qcmr:2007-12-31:none": ScanPages(68, 22, 32, N, N, N),
    "qcmr:2008-03-31:none": ScanPages(68, 22, 32, Q, Q, Q),
    "qcmr:2008-06-30:none": ScanPages(69, 23, 33, Q, Q, Q),
    "qcmr:2008-09-30:none": ScanPages(59, 20, 31, Q, Q, Q),
    "qcmr:2008-12-31:none": ScanPages(61, 20, 31, Q, Q, Q),
    "qcmr:2009-03-31:none": ScanPages(58, 19, 30, Q, Q, Q),
    "qcmr:2009-06-30:none": ScanPages(58, 20, 31, Q, Q, Q),
    "qcmr:2009-09-30:none": ScanPages(69, 23, 34, Q, Q, Q),
    "qcmr:2009-12-31:none": ScanPages(68, 21, 32, Q, Q, Q),
    "qcmr:2010-03-31:none": ScanPages(68, 21, 32, Q, Q, Q),
    "qcmr:2010-06-30:none": ScanPages(70, 21, 32, Q, Q, Q),
    "qcmr:2010-09-30:none": ScanPages(72, 23, 34, Q, Q, Q),
    "qcmr:2010-12-31:none": ScanPages(60, 20, 31, Q, Q, Q),
    "qcmr:2011-03-31:none": ScanPages(59, 20, 31, Q, Q, Q),
    "qcmr:2011-06-30:none": ScanPages(58, 20, 31, N, Q, Q),
    "qcmr:2011-09-30:none": ScanPages(58, 20, 31, Q, Q, Q),
    "qcmr:2011-12-31:none": ScanPages(72, 23, 34, Q, Q, Q),
    "qcmr:2012-03-31:none": ScanPages(72, 23, 34, Q, Q, Q),
    "qcmr:2012-06-30:none": ScanPages(62, 20, 36, N, Q, Q),
    "qcmr:2012-09-30:none": ScanPages(74, 23, 36, Q, Q, Q),
    "qcmr:2012-12-31:none": ScanPages(66, 21, 34, Q, Q, Q),
    "qcmr:2013-03-31:none": ScanPages(65, 21, 34, Q, Q, Q),
    "qcmr:2013-06-30:none": ScanPages(80, 25, 40, N, Q, Q),
    "qcmr:2013-09-30:none": ScanPages(59, 21, 32, Q, Q, Q),
    "qcmr:2013-12-31:none": ScanPages(78, 27, 38, Q, Q, Q),
}
SUFFIXES = {
    "qcmr_obligations": "o2",
    "qcmr_cash_revenue": "cash_revenue",
    "qcmr_cash_expense": "cash_expense",
    "qcmr_cash_lifecycle": "cash_lifecycle",
    "qcmr_cash_balances": "cash_balances",
}


def inventory(path: Path = INVENTORY) -> list[dict[str, str]]:
    header, *lines = path.read_text(encoding="utf-8").splitlines()
    names = header.split("\t")
    return [dict(zip(names, line.split("\t"), strict=True)) for line in lines]


def indexed() -> tuple[DocumentVersion, ...]:
    return parse_index(INDEX.read_text(encoding="utf-8")).versions


def new_pages(scan: ScanPages) -> dict[str, tuple[tuple[int, Turn], ...]]:
    page_1 = (scan.at(scan.cash, scan.cash_turn),)
    return {
        "qcmr_obligations": tuple(scan.at(scan.o3 - n, scan.o2_turn) for n in (2, 1)),
        "qcmr_cash_revenue": page_1,
        "qcmr_cash_expense": page_1,
        "qcmr_cash_lifecycle": page_1,
        "qcmr_cash_balances": (*page_1, scan.at(scan.cash + 1, scan.cash_turn)),
    }


def expected_waits() -> dict[tuple[str, str], tuple[tuple[int, Turn], ...]]:
    return {
        (edition, table): pages
        for edition, scan in SCAN_PAGES.items()
        for table, pages in new_pages(scan).items()
    }


def scan_editions() -> dict[Sha256, str]:
    return {Sha256(row["sha256"]): row["edition"] for row in inventory() if not row["page1_period"]}


def o3_waits() -> dict[tuple[str, str], tuple[tuple[int, Turn], ...]]:
    return {
        (edition, O3): tuple(
            scan.at(number, scan.o3_turn) for number in range(scan.o3, scan.o3_last + 1)
        )
        for edition, scan in SCAN_PAGES.items()
    }


def pages_in(
    waits: dict[tuple[str, str], tuple[tuple[int, Turn], ...]], scans: dict[Sha256, str]
) -> set[tuple[Sha256, int, Turn]]:
    sha = {edition: sha for sha, edition in scans.items()}
    return {
        (sha[edition], number, turn)
        for (edition, _), pages in waits.items()
        for number, turn in pages
    }


def unpaid_pages(scans: dict[Sha256, str]) -> set[tuple[Sha256, int, Turn]]:
    return pages_in(expected_waits(), scans)


def o3_pages(scans: dict[Sha256, str]) -> set[tuple[Sha256, int, Turn]]:
    return pages_in(o3_waits(), scans)


def scan_repo() -> RepoSnapshot:
    repo = gather_repo(REPO)
    assert isinstance(repo, RepoSnapshot), repo
    return repo


def wage_scan_keys(repo: RepoSnapshot) -> frozenset[str]:
    (scan,) = [v for v in repo.index.versions if v.edition.id() == "wage_industry:2023-12-31:none"]
    pages = ocr_pages(records_for(repo.records, scan.sha256, scan.edition.period))
    assert [page.number for page in pages] == [1, 2]
    return frozenset(page.key for page in pages)


def p1_pages(repo: RepoSnapshot) -> dict[Sha256, tuple[OcrPage, ...]]:
    scans = scan_editions()
    return {
        version.sha256: ocr_pages(
            records_for(repo.records, version.sha256, version.edition.period).of_tables(
                frozenset({P1})
            )
        )
        for version in repo.index.versions
        if version.sha256 in scans
    }


def waits_of(
    waiting: tuple[ParsedDocument, ...], scans: dict[Sha256, str]
) -> dict[tuple[str, str], tuple[tuple[int, Turn], ...]]:
    waits: dict[tuple[str, str], tuple[tuple[int, Turn], ...]] = {}
    for each in waiting:
        if each.version.sha256 in scans:
            assert isinstance(each.result, Waiting), each
            key = (scans[each.version.sha256], each.table)
            assert key not in waits, key
            waits[key] = tuple((page.number, page.turn) for page in each.result.pages)
    return waits


def pages_of(record: TablePages) -> tuple[tuple[int, Turn], ...]:
    return tuple((number, record.turn_of(number)) for number in record.numbers)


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
    assert len(pairs) == len(EDITIONS) == 81
    assert {pair: lines[pair] for pair in pairs} == dict.fromkeys(pairs, 1)


def assert_each_month_is_indexed_once(series: str, months: list[Period]) -> None:
    editions = [EditionKey(series, month) for month in months]
    rows = inventory(INVENTORY.with_name(f"{series}.tsv"))
    assert [row["edition"] for row in rows] == [edition.id() for edition in editions]
    pairs = [(edition, Sha256(row["sha256"])) for edition, row in zip(editions, rows, strict=True)]
    lines = Counter((version.edition, version.sha256) for version in indexed())
    assert {pair: lines[pair] for pair in pairs} == dict.fromkeys(pairs, 1)


def test_the_city_inventory_holds_143_months_each_indexed_once() -> None:
    assert len(MONTHS) == 143
    assert_each_month_is_indexed_once("collections_city", MONTHS)


def test_the_school_inventory_holds_142_months_each_indexed_once() -> None:
    months = [month for month in MONTHS if month.end != date(2015, 12, 31)]
    assert len(months) == 142
    assert_each_month_is_indexed_once("collections_school", months)


def test_each_tax_series_is_indexed_once_for_each_listed_file() -> None:
    rows = inventory(REPO / "docs" / "evidence" / "step-10" / "inventory.tsv")
    assert Counter(row["edition"].split(":")[0] for row in rows) == TAX_SERIES
    lines = [version for version in indexed() if version.edition.series in TAX_SERIES]
    assert sorted((v.edition.id(), v.sha256, v.title, " ".join(v.urls)) for v in lines) == sorted(
        (row["edition"], row["sha256"], row["title"], row["url"]) for row in rows
    )
    assert [v.edition.id() for v in lines if v.via is Via.MANUAL] == [
        "wage_industry:2024-06-30:none"
    ]


def test_each_edition_is_indexed_under_its_inventory_sha() -> None:
    rows = inventory()
    filed = {version.sha256: version.edition for version in indexed()}
    assert len(rows) == len(EDITIONS) == 81
    assert [(row["sha256"], filed.get(row["sha256"])) for row in rows] == [
        (row["sha256"], EDITIONS[row["edition"]]) for row in rows
    ]


def test_index_holds_the_report_of_september_2026() -> None:
    (row,) = [row for row in inventory() if row["edition"] == "qcmr:2026-09-30:none"]
    (version,) = [v for v in indexed() if v.edition == EDITIONS[row["edition"]]]
    quarter = Period(date(2026, 7, 1), date(2026, 9, 30))
    assert (version.edition.period, version.printed_period) == (quarter, quarter)
    assert row["page1_period"] == "PERIOD ENDING SEPTEMBER 30, 2026"
    sha = "640068cb7a8a5d6c621f0ac6a0b2e16df6c290fc1036ea95f2260057be58f365"
    assert version.sha256 == row["sha256"] == sha
    (url,) = version.urls
    folder = "https://www.phila.gov/media/20261116163840"
    assert url == row["url"] == f"{folder}/Quarterly-City-Managers-Report-Sept-30-2026.pdf"
    assert (version.via, version.supersedes) == (Via.PUBLISHER, None)


def test_every_inventory_row_is_checked() -> None:
    rows = inventory()
    assert len(rows) == len(EDITIONS)
    assert [row["edition"] for row in rows if not is_iso_date(row["checked"])] == []


def test_render_index_gives_back_the_committed_index_byte_for_byte() -> None:
    committed = INDEX.read_bytes()
    assert render_index(parse_index(committed.decode("utf-8"))).encode("utf-8") == committed


def test_each_line_holds_its_inventory_url_and_only_the_four_captures_came_from_the_wayback() -> (
    None
):
    by_sha = {version.sha256: version for version in indexed()}
    rows = inventory()
    assert [
        row["edition"] for row in rows if row["url"] not in by_sha[Sha256(row["sha256"])].urls
    ] == []
    assert {v.edition.id() for v in by_sha.values() if v.via is Via.WAYBACK} == CAPTURES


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
    assert len(unread) == len(sources) == 30
    assert {plan.doc_sha256: (plan.source, plan.pages) for plan in sources} == (
        dict.fromkeys(unread, (SourceKind.OCR, ()))
    )
    filed = {plan.doc_sha256: file.stem for file in files for plan in file.word_sources}
    assert {sha: EDITIONS[edition].stem() for sha, edition in unread.items()} == filed
    lines = {version.sha256: version for version in indexed()}
    assert [lines[sha].printed_period for sha in unread] == [None] * 30


def test_with_no_envelope_the_30_scans_wait_on_their_60_pages_and_none_reads_its_text_layer() -> (
    None
):
    repo = gather_repo(REPO)
    assert isinstance(repo, RepoSnapshot), repo
    scans = scan_editions().keys()
    plan = plan_parse(ParseSnapshot(repo.index, repo.records, frozenset(), "tool", frozenset()))
    assert len(scans) == 30
    edition = {v.sha256: v.edition.id() for v in indexed() if v.edition.series == "qcmr"}
    assert {each.version.sha256 for each in plan.waiting if each.version.sha256 in edition} == scans
    declared = {
        (record.doc_sha256, number, turn)
        for file in repo.records.files
        if file.stem.startswith("qcmr_")
        for record in file.table_pages
        if record.table == P1
        for number, turn in pages_of(record)
    }
    p1 = [
        each.result for each in plan.waiting if each.version.sha256 in edition and each.table == P1
    ]
    missing = [
        (page.doc_sha256, page.number, page.turn)
        for result in p1
        if isinstance(result, Waiting)
        for page in result.pages
    ]
    assert len(p1) == 30
    assert (len(missing), set(missing)) == (60, declared)
    assert [(edition[sha], number) for sha, number, turn in missing if turn is Turn.NONE] == [
        ("qcmr:2007-03-31:none", 42),
        ("qcmr:2007-03-31:none", 43),
        ("qcmr:2007-06-30:none", 43),
        ("qcmr:2007-06-30:none", 44),
        ("qcmr:2007-09-30:none", 40),
        ("qcmr:2007-09-30:none", 41),
        ("qcmr:2007-12-31:none", 39),
        ("qcmr:2007-12-31:none", 40),
    ]
    extracted = {job.doc_sha256 for job in plan.extract}
    assert extracted & set(edition) == set(edition) - scans
    assert [job.doc_sha256 for job in plan.parse if job.doc_sha256 in scans] == []


def test_the_30_scans_declare_the_cash_and_o2_pages_of_the_plan_with_the_turns_read() -> None:
    repo = scan_repo()
    scans = scan_editions()
    assert sorted(scans.values()) == sorted(SCAN_PAGES)
    declared = [
        (file.stem, record.id, scans.get(record.doc_sha256), record.table, pages_of(record))
        for file in repo.records.files
        if file.stem.startswith("qcmr_")
        for record in file.table_pages
        if record.table in SUFFIXES
    ]
    stems = {edition: EDITIONS[edition].stem() for edition in SCAN_PAGES}
    assert sorted(declared) == sorted(
        (stems[edition], f"{stems[edition]}_{SUFFIXES[table]}", edition, table, pages)
        for (edition, table), pages in expected_waits().items()
    )
    assert len(declared) == 150
    assert len(unpaid_pages(scans)) == 120


def test_with_no_envelope_the_cash_and_o2_tables_of_the_30_scans_wait_on_their_210_pages() -> None:
    repo = scan_repo()
    scans = scan_editions()
    plan = plan_parse(ParseSnapshot(repo.index, repo.records, frozenset(), "tool", frozenset()))
    waits = waits_of(plan.waiting, scans)
    new = {key: pages for key, pages in waits.items() if key[1] in SUFFIXES}
    assert new == expected_waits()
    assert sum(len(pages) for pages in new.values()) == 210
    assert len([key for key in waits if key[1] == O3]) == 30
    missing = {page for page in plan.ocr_missing if page.doc_sha256 in scans}
    assert len(missing) == 60 + 120 + 371


def test_with_p1_and_the_bib_responses_archived_p1_parses_and_the_491_new_pages_are_missing() -> (
    None
):
    repo = scan_repo()
    scans = scan_editions()
    p1 = p1_pages(repo)
    bib = {
        page
        for version in repo.index.versions
        if version.edition.series == "bib"
        for page in ocr_pages(records_for(repo.records, version.sha256, version.edition.period))
    }
    archived = frozenset(page.key for pages in p1.values() for page in pages) | {
        page.key for page in bib
    }
    assert (sum(len(pages) for pages in p1.values()), len(bib), len(archived)) == (
        60,
        39 + 267,
        99 + 267,
    )
    held = archived | wage_scan_keys(repo)
    plan = plan_parse(ParseSnapshot(repo.index, repo.records, frozenset(), "tool", held))
    jobs = {
        (scans[job.doc_sha256], job.table): job.word_keys
        for job in plan.parse
        if job.doc_sha256 in scans
    }
    assert jobs == {
        (scans[sha], P1): tuple(ocr_word_key(page) for page in pages) for sha, pages in p1.items()
    }
    assert all(len(keys) == 2 for keys in jobs.values())
    assert waits_of(plan.waiting, scans) == expected_waits() | o3_waits()
    missing = [(page.doc_sha256, page.number, page.turn) for page in plan.ocr_missing]
    assert len(missing) == len(set(missing)) == 120 + 371
    assert set(missing) == unpaid_pages(scans) | o3_pages(scans)
    assert {page.key for page in plan.ocr_missing} & archived == set()
    assert [page for page in plan.decode if page.doc_sha256 in scans] == [
        page for pages in p1.values() for page in pages
    ]


def test_the_30_scans_declare_the_o3_pages_of_the_plan_with_the_turns_read() -> None:
    repo = scan_repo()
    scans = scan_editions()
    declared = [
        (file.stem, record.id, scans.get(record.doc_sha256), pages_of(record))
        for file in repo.records.files
        if file.stem.startswith("qcmr_")
        for record in file.table_pages
        if record.table == O3
    ]
    stems = {edition: EDITIONS[edition].stem() for edition in SCAN_PAGES}
    assert sorted(declared) == sorted(
        (stems[edition], f"{stems[edition]}_o3", edition, pages)
        for (edition, _), pages in o3_waits().items()
    )
    assert sum(len(pages) for *_, pages in declared) == 371


def test_with_no_envelope_the_o3_table_of_each_scan_waits_on_its_own_371_pages() -> None:
    repo = scan_repo()
    scans = scan_editions()
    plan = plan_parse(ParseSnapshot(repo.index, repo.records, frozenset(), "tool", frozenset()))
    waits = waits_of(plan.waiting, scans)
    o3 = {key: pages for key, pages in waits.items() if key[1] == O3}
    assert o3 == o3_waits()
    assert sum(len(pages) for pages in o3.values()) == 371


def test_with_the_486_paid_responses_archived_only_the_371_o3_pages_are_missing() -> None:
    repo = scan_repo()
    scans = scan_editions()
    paid = {
        page
        for version in repo.index.versions
        if version.sha256 in scans
        for page in ocr_pages(
            records_for(repo.records, version.sha256, version.edition.period).of_tables(
                frozenset({P1, *SUFFIXES})
            )
        )
    }
    bib = {
        page
        for version in repo.index.versions
        if version.edition.series == "bib"
        for page in ocr_pages(records_for(repo.records, version.sha256, version.edition.period))
    }
    archived = frozenset(page.key for page in paid | bib)
    assert (len(paid), len(bib), len(archived)) == (
        60 + 120,
        39 + 267,
        219 + 267,
    )
    held = archived | wage_scan_keys(repo)
    plan = plan_parse(ParseSnapshot(repo.index, repo.records, frozenset(), "tool", held))
    missing = [(page.doc_sha256, page.number, page.turn) for page in plan.ocr_missing]
    assert len(missing) == len(set(missing)) == 371
    assert set(missing) == o3_pages(scans)
    assert {page.key for page in plan.ocr_missing} & archived == set()
    assert waits_of(plan.waiting, scans) == o3_waits()

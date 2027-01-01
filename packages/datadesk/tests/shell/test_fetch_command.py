import os
import shutil
import tomllib
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import date, datetime
from hashlib import sha256
from json import dumps, loads
from pathlib import Path
from typing import Any

import pytest
from packages.datadesk.tests.core.fixtures.collections_captions import CAPTIONS
from packages.datadesk.tests.core.fixtures.collections_pages import MEDIA, page, row
from packages.datadesk.tests.core.fixtures.qcmr_feed import FEED
from packages.datadesk.tests.core.fixtures.supplemental_feed import CATEGORY as SUPPLEMENTAL
from packages.datadesk.tests.core.fixtures.supplemental_feed import FEED as SUPPLEMENTAL_FEED
from packages.datadesk.tests.core.test_titles import month, supplemental
from packages.datadesk.tests.shell.fakes import (
    DictCache,
    DictStore,
    FakeHttp,
    FakePdf,
    FlakyHttp,
    FlakyStore,
    LostReplyStore,
    answer,
)
from packages.datadesk.tests.shell.pdfs import text_pdf

from checkedtables.refs import Sha256
from datadesk.core.domain import (
    ArchiveIndex,
    DocumentVersion,
    EditionKey,
    Holding,
    Period,
    Stage,
    Via,
)
from datadesk.core.fetch import HttpFailure, PeriodRefusal, Refusal, Rejection
from datadesk.core.index import parse_index, render_index
from datadesk.core.watch import FetchRequest
from datadesk.shell import cli
from datadesk.shell.adapters.http_saved import SavedHttp
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.adapters.s3 import S3Store, s3_store
from datadesk.shell.cli import FetchRun, FetchStopped, fetch_command, main
from datadesk.shell.gather import ACKS_PATH, RECORDS_PATH, REGISTRY_PATH, ROWS_PATH
from datadesk.shell.ports import Deps, EffectError, Http, ObjectStore, PreconditionFailed
from datadesk.shell.settings import Settings

REPO = Path(__file__).parents[4]
CATALOG_FILE = "packages/datadesk/src/datadesk/data/catalog.toml"
INDEX_FILE = "packages/datadesk/src/datadesk/data/index.jsonl"
LISTING_URL = "https://api.phila.gov/phila/document-finder/v1/151831"
CATEGORY = "Quarterly City Managers Report"
FLOOR = date(2021, 9, 30)
TODAY = date(2026, 11, 24)
FY2026_Q4_URL = (
    "https://admin.phila.gov/media/20260817162758/Quarterly-City-Managers-Report-June-30-2026.pdf"
)
NAMED_SHA = "640068cb7a8a5d6c621f0ac6a0b2e16df6c290fc1036ea95f2260057be58f365"
FY2027_Q1_URL = "https://admin.phila.gov/media/20261117093015/Quarterly-City-Managers-Report-September-30-2026.pdf"
HELD_PDFS = "DATADESK_HELD_PDFS"
HELD_BIB_PDFS = "DATADESK_HELD_BIB_PDFS"
BIB_INVENTORY = REPO / "docs" / "evidence" / "inventory" / "bib.tsv"
SOURCE = """[[source]]
id = "qcmr"
series = "qcmr"
shape = "document_finder"
listing_url = "https://api.phila.gov/phila/document-finder/v1/151831"
category = "Quarterly City Managers Report"
first_period_end = 2021-09-30
"""
CAPTURE_URL = (
    "https://web.archive.org/web/20101001204248id_/http://www.phila.gov/pdfs/qcmr_081809.pdf"
)
CAPTURE_2006_URL = (
    "https://web.archive.org/web/20101001204541id_/"
    "http://www.phila.gov/finance/pdfs/Quarterly_City_Manag2.pdf"
)
CAPTURE = f"""
[[source.capture]]
period_end = 2009-06-30
url = "{CAPTURE_URL}"
title = "Quarterly City Managers Report - June 30, 2009"
found_on = "https://web.archive.org/web/20101223203003/http://www.phila.gov/finance/reports-Quarterly.html"
"""
ENVIRON = {
    "DATADESK_R2_ENDPOINT_URL": "http://store.invalid:9000",
    "DATADESK_R2_ACCESS_KEY_ID": "access-key-PLANTED",
    "DATADESK_R2_SECRET_ACCESS_KEY": "secret-key-PLANTED",
    "DATADESK_R2_ARCHIVE_BUCKET": "archive",
}


@dataclass(frozen=True)
class Report:
    edition: EditionKey
    url: str
    title: str
    listed_at: str
    body: bytes
    cover: str

    @property
    def sha(self) -> Sha256:
        return Sha256(sha256(self.body).hexdigest())

    @property
    def key(self) -> str:
        return f"pdf/{self.sha[:2]}/{self.sha}.pdf"


def reports(feed: list[dict[str, Any]]) -> list[Report]:
    (category,) = (category for category in feed if category["title"] == CATEGORY)
    found = []
    for document in category["documents"]:
        title = document["title"]
        end = datetime.strptime(title.rpartition(" - ")[2], "%B %d, %Y").date()
        if "Infographic" in title or end < FLOOR:
            continue
        url = document["url"].replace("https://admin.phila.gov/", "https://www.phila.gov/")
        found.append(
            Report(
                edition=EditionKey("qcmr", Period(date(end.year, end.month - 2, 1), end)),
                url=url,
                title=title,
                listed_at=url.split("/")[4],
                body=f"%PDF-1.4 the report at {url}\n".encode(),
                cover=f"FOR THE PERIOD ENDING {end:%B} {end.day}, {end.year}".upper(),
            )
        )
    return found


def with_report(feed: list[dict[str, Any]], url: str, title: str) -> list[dict[str, Any]]:
    grown = deepcopy(feed)
    (category,) = (category for category in grown if category["title"] == CATEGORY)
    newest = category["documents"][0]
    category["documents"].insert(0, {**newest, "url": url, "title": title})
    return grown


def with_fy2026_q4(feed: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return with_report(feed, FY2026_Q4_URL, "Quarterly City Managers Report - June 30, 2026")


def only(feed: list[dict[str, Any]], *titles: str) -> list[dict[str, Any]]:
    cut = deepcopy(feed)
    for category in cut:
        if category["title"] == CATEGORY:
            category["documents"] = [d for d in category["documents"] if d["title"] in titles]
    return cut


def feed_bytes(feed: list[dict[str, Any]]) -> bytes:
    return dumps(feed).encode()


def fake_http(feed: list[dict[str, Any]], listed: list[Report]) -> FakeHttp:
    return FakeHttp({LISTING_URL: feed_bytes(feed), **{r.url: r.body for r in listed}})


def fake_pdf(listed: list[Report]) -> FakePdf:
    return FakePdf({report.body: report.cover for report in listed})


def checkout(root: Path, index: str = "", catalog: str = SOURCE) -> Path:
    (root / INDEX_FILE).parent.mkdir(parents=True)
    (root / CATALOG_FILE).write_text(catalog, encoding="utf-8")
    (root / INDEX_FILE).write_text(index, encoding="utf-8")
    faked = {report.edition for report in reports(FEED)}
    faked |= {month("collections_city", *each) for each in CITY_MONTHS}
    left_out = {f"{edition.stem()}.toml" for edition in faked}
    for folder in (REGISTRY_PATH, ROWS_PATH, RECORDS_PATH, ACKS_PATH):
        shutil.copytree(
            REPO / folder, root / folder, ignore=lambda _, names: sorted(left_out & set(names))
        )
    return root


def index_lines(root: Path) -> list[tuple[str, str, str, str, str]]:
    lines = [loads(line) for line in (root / INDEX_FILE).read_text().splitlines()]
    return [
        (
            line["edition"]["series"],
            line["edition"]["period"]["start"],
            line["edition"]["period"]["end"],
            line["edition"]["stage"],
            line["sha256"],
        )
        for line in lines
    ]


def expected_lines(listed: list[Report]) -> list[tuple[str, str, str, str, str]]:
    return sorted(
        (
            "qcmr",
            report.edition.period.start.isoformat(),
            report.edition.period.end.isoformat(),
            "none",
            report.sha,
        )
        for report in listed
    )


def stored(listed: list[Report]) -> dict[str, bytes]:
    return {report.key: report.body for report in listed}


def run(http: Http, store: ObjectStore, listed: list[Report], root: Path) -> FetchRun:
    return fetch_command(
        Deps(http, store, fake_pdf(listed), DictCache(), None, None), root, "qcmr", TODAY
    )


def test_the_fixture_lists_19_reports_from_fy2022_q1_to_fy2026_q3() -> None:
    ends = [report.edition.period.end for report in reports(FEED)]
    assert (len(ends), min(ends), max(ends)) == (19, date(2021, 9, 30), date(2026, 3, 31))


def test_fetching_the_same_listing_again_adds_nothing(tmp_path: Path) -> None:
    root = checkout(tmp_path)
    listed = reports(FEED)
    http, store = fake_http(FEED, listed), DictStore()

    first = run(http, store, listed, root)
    assert store.objects == stored(listed)
    assert index_lines(root) == expected_lines(listed)
    assert sorted(http.calls) == sorted([LISTING_URL, *(report.url for report in listed)])
    assert first.listing_sha256s == (sha256(feed_bytes(FEED)).hexdigest(),)
    assert (first.findings, first.plan.rejections) == ((), ())
    index_after_first = (root / INDEX_FILE).read_bytes()
    puts_after_first = list(store.puts)
    calls_after_first = len(http.calls)

    second = run(http, store, listed, root)
    assert store.puts == puts_after_first
    assert (root / INDEX_FILE).read_bytes() == index_after_first
    assert second.plan.pull_request.files == ()
    assert http.calls[calls_after_first:] == [LISTING_URL]
    assert second.listing_sha256s == first.listing_sha256s
    assert (second.findings, second.plan.rejections) == ((), ())

    grown = with_fy2026_q4(FEED)
    (new,) = [report for report in reports(grown) if report not in listed]
    assert new.edition.period.end == date(2026, 6, 30)
    http.bodies.update({LISTING_URL: feed_bytes(grown), new.url: new.body})
    third = run(http, store, [*listed, new], root)
    assert store.puts == [*puts_after_first, new.key]
    assert store.objects == stored([*listed, new])
    assert index_lines(root) == expected_lines([*listed, new])
    assert (third.findings, third.plan.rejections) == ((), ())
    index_after_third = (root / INDEX_FILE).read_bytes()
    puts_after_third = list(store.puts)

    title = "Quarterly City Managers Report - September 30, 2026"
    regrown = with_report(grown, FY2027_Q1_URL, title)
    (unread,) = [report for report in reports(regrown) if report not in [*listed, new]]
    unread = replace(unread, cover="QUARTERLY CITY MANAGERS REPORT")
    request = FetchRequest(unread.edition, unread.url, unread.title, unread.listed_at, "new")
    rejected = (Rejection(request, PeriodRefusal.UNREADABLE),)
    http.bodies.update({LISTING_URL: feed_bytes(regrown), unread.url: unread.body})
    fourth = run(http, store, [*listed, new, unread], root)
    assert store.puts == puts_after_third
    assert (root / INDEX_FILE).read_bytes() == index_after_third
    assert fourth.plan.rejections == rejected

    fifth = run(http, store, [*listed, new, unread], root)
    assert store.puts == puts_after_third
    assert (root / INDEX_FILE).read_bytes() == index_after_third
    assert fifth.plan.pull_request.files == ()
    assert fifth.plan.rejections == rejected


@pytest.mark.parametrize("failing", ["listing", "report"])
def test_a_get_that_fails_once_is_tried_again_and_stores_once(failing: str, tmp_path: Path) -> None:
    root = checkout(tmp_path)
    listed = reports(FEED)
    url = LISTING_URL if failing == "listing" else listed[3].url
    store = DictStore()
    run(FlakyHttp(fake_http(FEED, listed), url, 1), store, listed, root)
    assert sorted(store.puts) == sorted(stored(listed))
    assert store.objects == stored(listed)
    assert index_lines(root) == expected_lines(listed)


def test_a_put_that_fails_once_is_tried_again_and_stores_once(tmp_path: Path) -> None:
    root = checkout(tmp_path)
    listed = reports(FEED)
    store = DictStore()
    run(fake_http(FEED, listed), FlakyStore(store, 1), listed, root)
    assert sorted(store.puts) == sorted(stored(listed))
    assert store.objects == stored(listed)
    assert index_lines(root) == expected_lines(listed)


def test_a_put_whose_reply_was_lost_completes_on_the_next_try(tmp_path: Path) -> None:
    root = checkout(tmp_path)
    listed = reports(FEED)
    store = DictStore()
    run(fake_http(FEED, listed), LostReplyStore(store, 1), listed, root)
    assert store.objects == stored(listed)
    assert index_lines(root) == expected_lines(listed)


def test_other_bytes_under_a_report_s_key_stop_the_command_after_one_put(tmp_path: Path) -> None:
    root = checkout(tmp_path)
    listed = reports(FEED)
    store = DictStore({listed[0].key: b"other bytes"})
    with pytest.raises(PreconditionFailed):
        run(fake_http(FEED, listed), store, listed, root)
    assert store.puts.count(listed[0].key) == 1
    assert store.objects[listed[0].key] == b"other bytes"
    assert (root / INDEX_FILE).read_text() == ""


@pytest.mark.parametrize("failing", ["listing", "report", "put"])
@pytest.mark.parametrize("failures", [2, 3])
def test_three_failures_stop_the_command_with_the_index_unchanged(
    failing: str, failures: int, tmp_path: Path
) -> None:
    root = checkout(tmp_path)
    listed = reports(FEED)
    store = DictStore()
    run(fake_http(FEED, listed), store, listed, root)
    index_before = (root / INDEX_FILE).read_bytes()
    grown = with_fy2026_q4(FEED)
    (new,) = [report for report in reports(grown) if report not in listed]
    http: Http = fake_http(grown, [*listed, new])
    flaky: ObjectStore = store
    match failing:
        case "listing":
            http = FlakyHttp(http, LISTING_URL, failures)
        case "report":
            http = FlakyHttp(http, new.url, failures)
        case "put":
            flaky = FlakyStore(store, failures)
    if failures == 3:
        with pytest.raises(EffectError):
            run(http, flaky, [*listed, new], root)
        assert (root / INDEX_FILE).read_bytes() == index_before
        assert store.objects == stored(listed)
    else:
        run(http, flaky, [*listed, new], root)
        assert index_lines(root) == expected_lines([*listed, new])
        assert store.objects == stored([*listed, new])


@pytest.mark.parametrize(
    ("catalog", "index", "source"),
    [
        pytest.param("[[source]\n", "", "qcmr", id="a_catalog_that_is_not_toml"),
        pytest.param(None, "not json\n", "qcmr", id="an_index_that_is_not_json"),
        pytest.param(None, '{"sha256": "x"}\n', "qcmr", id="an_index_line_with_missing_keys"),
        pytest.param(None, "[]\n", "qcmr", id="an_index_line_that_is_not_an_object"),
        pytest.param(None, "", "qsmr", id="a_source_the_catalog_lacks"),
    ],
)
def test_a_checkout_the_command_cannot_read_stops_it_before_any_request(
    catalog: str | None, index: str, source: str, tmp_path: Path
) -> None:
    root = checkout(tmp_path, index)
    if catalog is not None:
        (root / CATALOG_FILE).write_text(catalog)
    listed = reports(FEED)
    http, store = fake_http(FEED, listed), DictStore()
    with pytest.raises(FetchStopped):
        fetch_command(
            Deps(http, store, fake_pdf(listed), DictCache(), None, None), root, source, TODAY
        )
    assert (http.calls, store.puts) == ([], [])
    assert (root / INDEX_FILE).read_text() == index


@pytest.mark.parametrize(
    "path", [pytest.param(CATALOG_FILE, id="catalog"), pytest.param(INDEX_FILE, id="index")]
)
@pytest.mark.parametrize(
    "body", [pytest.param(None, id="absent"), pytest.param(b"\xff\n", id="not_utf_8")]
)
def test_a_checkout_file_the_command_cannot_read_or_decode_stops_it_before_any_request(
    path: str, body: bytes | None, tmp_path: Path
) -> None:
    root = checkout(tmp_path)
    if body is None:
        (root / path).unlink()
    else:
        (root / path).write_bytes(body)
    listed = reports(FEED)
    http, store = fake_http(FEED, listed), DictStore()
    with pytest.raises(FetchStopped, match=path):
        run(http, store, listed, root)
    assert (http.calls, store.puts) == ([], [])


def test_an_index_that_breaks_its_own_rules_stops_the_command(tmp_path: Path) -> None:
    listed = reports(FEED)
    one, other = listed[0], listed[1]
    line = DocumentVersion(
        one.sha, one.edition, one.listed_at, (one.url,), one.title, one.edition.period, None
    )
    alias = replace(line, edition=other.edition, printed_period=other.edition.period)
    index = render_index(ArchiveIndex((line,))) + render_index(ArchiveIndex((alias,)))
    root = checkout(tmp_path, index)
    http, store = fake_http(FEED, listed), DictStore()
    with pytest.raises(FetchStopped):
        run(http, store, listed, root)
    assert (http.calls, store.puts) == ([], [])


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(b"not json", id="a_listing_that_is_not_json"),
        pytest.param(b"\xff[]", id="a_listing_that_is_not_utf_8"),
        pytest.param(
            feed_bytes([c for c in FEED if c["title"] != CATEGORY]),
            id="a_listing_without_the_category",
        ),
    ],
)
def test_a_listing_the_command_cannot_read_stops_it_before_any_put(
    body: bytes, tmp_path: Path
) -> None:
    root = checkout(tmp_path)
    listed = reports(FEED)
    http, store = fake_http(FEED, listed), DictStore()
    http.bodies[LISTING_URL] = body
    with pytest.raises(FetchStopped):
        run(http, store, listed, root)
    assert (http.calls, store.puts) == ([LISTING_URL], [])
    assert (root / INDEX_FILE).read_text() == ""


def saved_folder(folder: Path, feed: list[dict[str, Any]] | None, listed: list[Report]) -> Path:
    folder.mkdir()
    rows = []
    if feed is not None:
        (folder / "feed.json").write_bytes(feed_bytes(feed))
        rows.append(f"{LISTING_URL}\tfeed.json")
    for report in listed:
        name = f"qcmr-{report.edition.period.end}.pdf"
        (folder / name).write_bytes(report.body)
        rows.append(f"{report.url}\t{name}")
    (folder / "responses.tsv").write_text("".join(f"{row}\n" for row in ["url\tfile", *rows]))
    return folder


def test_the_command_stores_and_indexes_what_a_saved_folder_lists(tmp_path: Path) -> None:
    root = checkout(tmp_path / "checkout")
    listed = reports(FEED)
    store = DictStore()
    run(SavedHttp(saved_folder(tmp_path / "saved", FEED, listed)), store, listed, root)
    assert store.objects == stored(listed)
    assert index_lines(root) == expected_lines(listed)


def test_a_saved_folder_without_the_feed_s_row_stops_the_command_before_any_put(
    tmp_path: Path,
) -> None:
    root = checkout(tmp_path / "checkout")
    listed = reports(FEED)
    store = DictStore()
    with pytest.raises(FetchStopped, match="404"):
        run(SavedHttp(saved_folder(tmp_path / "saved", None, listed)), store, listed, root)
    assert store.puts == []
    assert (root / INDEX_FILE).read_text() == ""


@pytest.mark.parametrize("serves", ["the_indexed_bytes", "other_bytes"])
def test_an_edition_listed_at_a_url_another_edition_holds_is_fetched_and_judged_by_its_sha(
    serves: str, tmp_path: Path
) -> None:
    listed = reports(FEED)
    march = next(report for report in listed if report.edition.period.end == date(2026, 3, 31))
    december = next(r for r in listed if r.edition.period.end == date(2025, 12, 31))
    held = DocumentVersion(
        december.sha,
        december.edition,
        december.listed_at,
        (december.url, march.url),
        december.title,
        december.edition.period,
        None,
    )
    index = render_index(ArchiveIndex((held,)))
    root = checkout(tmp_path / "checkout", index)
    feed = only(FEED, march.title)
    body = december.body if serves == "the_indexed_bytes" else march.body
    folder = saved_folder(tmp_path / "saved", feed, [])
    (folder / "march.pdf").write_bytes(body)
    with (folder / "responses.tsv").open("a") as responses:
        responses.write(f"{march.url}\tmarch.pdf\n")
    store = DictStore()
    result = run(SavedHttp(folder), store, [march, december], root)
    request = FetchRequest(march.edition, march.url, march.title, march.listed_at, "new")
    if serves == "the_indexed_bytes":
        assert result.plan.rejections == (Rejection(request, Refusal.CONTENT_ALIAS),)
        assert store.puts == []
        assert (root / INDEX_FILE).read_text() == index
    else:
        assert result.plan.rejections == ()
        assert store.objects == stored([march])
        assert index_lines(root) == expected_lines([december, march])


CITY_SOURCE = """[[source]]
id = "collections_city"
series = "collections_city"
shape = "phila_documents"
listing_url = "https://www.phila.gov/documents/fy-{fiscal_year}-city-monthly-revenue-collections/"
category = ""
first_period_end = 2016-03-31
"""
CITY_MONTHS = {(2016, 3): 2016, (2016, 9): 2017}


def city_http(root: Path) -> tuple[SavedHttp, FakePdf, dict[int, bytes]]:
    root.mkdir()
    pages, covers, responses = {}, {}, ["url\tfile"]
    for (year, number), fiscal_year in CITY_MONTHS.items():
        url = f"{MEDIA}/{year}{number:02}01000000/report.pdf"
        name = f"{year}_{number:02}.pdf"
        body = f"%PDF-1.4 {name}".encode()
        covers[body] = CAPTIONS["collections_city", year, number]
        title = f"{date(year, number, 1):%B %Y} City monthly revenue collections"
        pages[fiscal_year] = page(row(url, title)).encode()
        (root / name).write_bytes(body)
        (root / f"fy-{fiscal_year}.html").write_bytes(pages[fiscal_year])
        listing = (
            f"https://www.phila.gov/documents/fy-{fiscal_year}-city-monthly-revenue-collections/"
        )
        responses += [f"{listing}\tfy-{fiscal_year}.html", f"{url}\t{name}"]
    (root / "responses.tsv").write_text("".join(f"{line}\n" for line in responses))
    return SavedHttp(root), FakePdf(covers), pages


def test_a_source_with_a_page_for_each_fiscal_year_indexes_the_files_of_every_page(
    tmp_path: Path,
) -> None:
    root = checkout(tmp_path / "checkout", catalog=CITY_SOURCE)
    http, pdf, pages = city_http(tmp_path / "saved")
    deps = Deps(http, DictStore(), pdf, DictCache(), None, None)
    done = fetch_command(deps, root, "collections_city", date(2017, 6, 30))
    assert done.listing_sha256s == tuple(sha256(pages[year]).hexdigest() for year in (2016, 2017))
    assert (done.findings, done.plan.rejections) == ((), ())
    index = parse_index((root / INDEX_FILE).read_text())
    assert [(version.edition, version.printed_period) for version in index.versions] == [
        (edition, edition.period)
        for edition in (month("collections_city", *each) for each in CITY_MONTHS)
    ]
    again = fetch_command(deps, root, "collections_city", date(2017, 6, 30))
    assert again.plan.pull_request.files == ()


def test_a_page_that_does_not_answer_stops_the_command_before_any_put(tmp_path: Path) -> None:
    root = checkout(tmp_path / "checkout", catalog=CITY_SOURCE)
    http, pdf, _ = city_http(tmp_path / "saved")
    store = DictStore()
    deps = Deps(http, store, pdf, DictCache(), None, None)
    with pytest.raises(
        FetchStopped, match="fy-2018-city-monthly-revenue-collections/ answered 404"
    ):
        fetch_command(deps, root, "collections_city", date(2017, 7, 1))
    assert (store.puts, (root / INDEX_FILE).read_text()) == ([], "")


def test_main_runs_the_fetch_from_the_working_directory_and_prints_the_plan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = checkout(tmp_path / "checkout")
    feed = only(FEED, *(report.title for report in reports(FEED)[:2]))
    pdfs = [replace(report, body=text_pdf(report.cover)) for report in reports(feed)]
    folder = saved_folder(tmp_path / "saved", feed, pdfs)
    store = DictStore()
    monkeypatch.setattr(cli, "s3_store", lambda settings: store)
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)
    assert main(["fetch", "qcmr", "--saved", str(folder)]) == 0
    assert store.objects == stored(pdfs)
    assert index_lines(root) == expected_lines(pdfs)
    out, err = capsys.readouterr()
    assert sha256(feed_bytes(feed)).hexdigest() in out
    assert "feat(datadesk): index fetched reports" in out
    assert all(report.sha in out for report in pdfs)
    assert INDEX_FILE in out
    assert err == ""


def test_main_with_a_missing_variable_names_it_and_prints_no_value(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = checkout(tmp_path / "checkout")
    folder = saved_folder(tmp_path / "saved", FEED, [])
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("DATADESK_R2_SECRET_ACCESS_KEY")
    monkeypatch.chdir(root)
    assert main(["fetch", "qcmr", "--saved", str(folder)]) != 0
    out, err = capsys.readouterr()
    assert out == ""
    assert "DATADESK_R2_SECRET_ACCESS_KEY" in err
    assert len(err.splitlines()) == 1
    assert not [value for value in ENVIRON.values() if value in out + err]
    assert (root / INDEX_FILE).read_text() == ""


def test_main_prints_neither_r2_key_when_the_store_echoes_both(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = checkout(tmp_path / "checkout")
    feed = only(FEED, reports(FEED)[0].title)
    pdfs = [replace(report, body=text_pdf(report.cover)) for report in reports(feed)]
    folder = saved_folder(tmp_path / "saved", feed, pdfs)
    keys = (ENVIRON["DATADESK_R2_ACCESS_KEY_ID"], ENVIRON["DATADESK_R2_SECRET_ACCESS_KEY"])
    echo = (
        "<Error><Code>InvalidAccessKeyId</Code><Message>no key {} with secret {}</Message></Error>"
    )

    def refusing_store(settings: Settings) -> S3Store:
        store = s3_store(settings)
        answer(store, 403, {}, echo.format(*keys).encode())
        return store

    monkeypatch.setattr(cli, "s3_store", refusing_store)
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)
    assert main(["fetch", "qcmr", "--saved", str(folder)]) == 1
    out, err = capsys.readouterr()
    assert "InvalidAccessKeyId" in err
    assert not [key for key in keys if key in out + err]


def test_main_prints_neither_r2_key_when_the_plan_it_prints_holds_both(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = checkout(tmp_path / "checkout")
    keys = (ENVIRON["DATADESK_R2_ACCESS_KEY_ID"], ENVIRON["DATADESK_R2_SECRET_ACCESS_KEY"])
    feed = only(FEED, reports(FEED)[0].title)
    (category,) = (category for category in feed if category["title"] == CATEGORY)
    (document,) = category["documents"]
    document["url"] = document["url"].replace(".pdf", f"-{keys[0]}-{keys[1]}.pdf")
    pdfs = [replace(report, body=text_pdf(report.cover)) for report in reports(feed)]
    folder = saved_folder(tmp_path / "saved", feed, pdfs)
    monkeypatch.setattr(cli, "s3_store", lambda settings: DictStore())
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)
    assert main(["fetch", "qcmr", "--saved", str(folder)]) == 0
    out, err = capsys.readouterr()
    assert "-$DATADESK_R2_ACCESS_KEY_ID-$DATADESK_R2_SECRET_ACCESS_KEY.pdf" in out
    assert not [key for key in keys if key in out + err]
    assert all(key in (root / INDEX_FILE).read_text() for key in keys)


@pytest.mark.parametrize("read_back", ["other_bytes", "no_such_key"])
def test_main_prints_neither_r2_key_when_a_refused_put_ends_the_run(
    read_back: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = checkout(tmp_path / "checkout")
    feed = only(FEED, reports(FEED)[0].title)
    pdfs = [replace(report, body=text_pdf(report.cover)) for report in reports(feed)]
    folder = saved_folder(tmp_path / "saved", feed, pdfs)
    keys = (ENVIRON["DATADESK_R2_ACCESS_KEY_ID"], ENVIRON["DATADESK_R2_SECRET_ACCESS_KEY"])
    echo = "<Error><Code>{}</Code><Message>key {} with secret {}</Message></Error>"

    def refusing_store(settings: Settings) -> S3Store:
        store = s3_store(settings)
        answer(store, 412, {}, echo.format("PreconditionFailed", *keys).encode(), method="PUT")
        if read_back == "other_bytes":
            answer(store, 200, {"ETag": '"etag-0"'}, b"other bytes", method="GET")
        else:
            answer(store, 404, {}, echo.format("NoSuchKey", *keys).encode(), method="GET")
        return store

    monkeypatch.setattr(cli, "s3_store", refusing_store)
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)
    assert main(["fetch", "qcmr", "--saved", str(folder)]) == 1
    out, err = capsys.readouterr()
    assert not [key for key in keys if key in out + err]
    assert pdfs[0].key in err
    if read_back == "other_bytes":
        assert len(err.splitlines()) == 1
    else:
        assert "Traceback" in err
        assert "$DATADESK_R2_ACCESS_KEY_ID with secret $DATADESK_R2_SECRET_ACCESS_KEY" in err
    assert (root / INDEX_FILE).read_text() == ""


def test_main_with_a_saved_row_that_names_a_missing_file_stops_before_any_put(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = checkout(tmp_path / "checkout")
    listed = reports(FEED)
    folder = saved_folder(tmp_path / "saved", FEED, listed)
    (folder / f"qcmr-{listed[0].edition.period.end}.pdf").unlink()
    store = DictStore()
    monkeypatch.setattr(cli, "s3_store", lambda settings: store)
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)
    assert main(["fetch", "qcmr", "--saved", str(folder)]) != 0
    out, err = capsys.readouterr()
    assert out == ""
    assert f"qcmr-{listed[0].edition.period.end}.pdf" in err
    assert len(err.splitlines()) == 1
    assert store.puts == []
    assert (root / INDEX_FILE).read_text() == ""


@pytest.mark.parametrize(
    "broken",
    [
        "a_responses_file_that_is_not_utf_8",
        "a_listing_that_is_not_utf_8",
        "a_working_directory_that_is_not_a_checkout",
    ],
)
def test_main_prints_one_line_for_an_input_it_cannot_read(
    broken: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = checkout(tmp_path / "checkout")
    folder = saved_folder(tmp_path / "saved", FEED, [])
    match broken:
        case "a_responses_file_that_is_not_utf_8":
            (folder / "responses.tsv").write_bytes(b"url\tfile\n\xff\tfeed.json\n")
        case "a_listing_that_is_not_utf_8":
            (folder / "feed.json").write_bytes(b"\xff[]")
        case "a_working_directory_that_is_not_a_checkout":
            root = tmp_path / "elsewhere"
            root.mkdir()
    store = DictStore()
    monkeypatch.setattr(cli, "s3_store", lambda settings: store)
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    monkeypatch.chdir(root)
    assert main(["fetch", "qcmr", "--saved", str(folder)]) == 1
    out, err = capsys.readouterr()
    assert (out, len(err.splitlines()), store.puts) == ("", 1, [])


def test_main_requires_a_saved_folder(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["fetch", "qcmr"]) == 2
    assert "--saved" in capsys.readouterr().err


def test_fetch_prints_exact_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    feed = only(FEED, "Quarterly City Managers Report - September 30, 2021")
    (report,) = reports(feed)
    store = DictStore()
    monkeypatch.setattr(cli, "s3_store", lambda settings: store)
    for name, value in ENVIRON.items():
        monkeypatch.setenv(name, value)
    pdf = replace(report, body=text_pdf(report.cover))
    folder = saved_folder(tmp_path / "saved", feed, [pdf])
    monkeypatch.chdir(checkout(tmp_path / "checkout"))
    assert main(["fetch", "qcmr", "--saved", str(folder)]) == 0
    added = capsys.readouterr()
    assert main(["fetch", "qcmr", "--saved", str(folder)]) == 0
    unchanged = capsys.readouterr()
    skipped = with_report(
        feed,
        "https://admin.phila.gov/media/20260515154446/Quarterly-City-Managers-Report-March-30-2026.pdf",
        "Quarterly City Managers Report - March 30, 2026",
    )
    blank = replace(report, body=text_pdf("QUARTERLY CITY MANAGERS REPORT"))
    other = saved_folder(tmp_path / "other_saved", skipped, [blank])
    monkeypatch.chdir(checkout(tmp_path / "other_checkout"))
    assert main(["fetch", "qcmr", "--saved", str(other)]) == 0
    refused = capsys.readouterr()

    assert list(store.objects) == [
        "pdf/40/402039f30108899e0dd8664ebfb42f483ace8319c09929a70743c2b767dab42d.pdf"
    ]
    assert (added.err, unchanged.err, refused.err) == ("", "", "")
    assert added.out == (
        "listing sha256 17803f848ad777e61c97a17566f04164d4d5bd84456534f653122f14d3e04f3d\n"
        "\n"
        "feat(datadesk): index fetched reports\n"
        "\n"
        "Index lines added:\n"
        "- qcmr:2021-09-30:none "
        "402039f30108899e0dd8664ebfb42f483ace8319c09929a70743c2b767dab42d "
        "https://www.phila.gov/media/20211116102946/"
        "Quarterly-City-Managers-Report-September-30-2021.pdf\n"
        "\n"
        "Rejected:\n"
        "- none\n"
        "\n"
        "wrote packages/datadesk/src/datadesk/data/index.jsonl\n"
    )
    assert unchanged.out == (
        "listing sha256 17803f848ad777e61c97a17566f04164d4d5bd84456534f653122f14d3e04f3d\n"
        "\n"
        "feat(datadesk): index fetched reports\n"
        "\n"
        "Index lines added:\n"
        "- none\n"
        "\n"
        "Rejected:\n"
        "- none\n"
        "\n"
    )
    assert refused.out == (
        "listing sha256 ed32c215ba93bf69ec53f96b823db194306b19161f9e8632e83e18bb7d01cbb8\n"
        "warn not_a_quarter_end https://www.phila.gov/media/20260515154446/"
        "Quarterly-City-Managers-Report-March-30-2026.pdf: "
        "'Quarterly City Managers Report - March 30, 2026' reads as a report whose date is not "
        "a quarter end, so it is not fetched\n"
        "\n"
        "feat(datadesk): index fetched reports\n"
        "\n"
        "Index lines added:\n"
        "- none\n"
        "\n"
        "Rejected:\n"
        "- qcmr:2021-09-30:none https://www.phila.gov/media/20211116102946/"
        "Quarterly-City-Managers-Report-September-30-2021.pdf period_unreadable\n"
        "\n"
    )


def test_a_capture_the_catalog_names_is_fetched_from_the_saved_folder_and_indexed_as_wayback(
    tmp_path: Path,
) -> None:
    catalog = SOURCE.replace("2021-09-30", "2007-09-30") + CAPTURE
    root = checkout(tmp_path / "checkout", catalog=catalog)
    feed = only(FEED, *(report.title for report in reports(FEED)[:2]))
    listed = reports(feed)
    scan = b"%PDF-1.4 a scan with no word on its cover\n"
    sha = Sha256(sha256(scan).hexdigest())
    (root / RECORDS_PATH / "qcmr" / "qcmr_2009_06_30.toml").write_text(
        f'[[word_source]]\nid = "scan"\ndoc_sha256 = "{sha}"\npages = []\nsource = "ocr"\n'
        'reason = "a scan"\n',
        encoding="utf-8",
    )
    for faked in (root / ACKS_PATH).glob("*/qcmr_2009_06_30.toml"):
        faked.unlink()
    folder = saved_folder(tmp_path / "saved", feed, listed)
    (folder / "qcmr-2009-06-30.pdf").write_bytes(scan)
    with (folder / "responses.tsv").open("a") as responses:
        responses.write(f"{CAPTURE_URL}\tqcmr-2009-06-30.pdf\n")
    store = DictStore()
    reader = FakePdf({**fake_pdf(listed).texts, scan: ""})
    deps = Deps(SavedHttp(folder), store, reader, DictCache(), None, None)
    first = fetch_command(deps, root, "qcmr", TODAY)
    june = EditionKey("qcmr", Period(date(2009, 4, 1), date(2009, 6, 30)))
    line = DocumentVersion(
        sha,
        june,
        "20101001204248",
        (CAPTURE_URL,),
        "Quarterly City Managers Report - June 30, 2009",
        None,
        None,
        Via.WAYBACK,
    )
    assert first.plan.rejections == ()
    assert first.plan.index_add[0] == line
    assert parse_index((root / INDEX_FILE).read_text()).by_sha(sha) == line
    assert store.objects == {f"pdf/{sha[:2]}/{sha}.pdf": scan, **stored(listed)}
    assert index_lines(root) == sorted(
        [*expected_lines(listed), ("qcmr", "2009-04-01", "2009-06-30", "none", sha)]
    )
    index_after_first = (root / INDEX_FILE).read_bytes()
    second = fetch_command(deps, root, "qcmr", TODAY)
    assert (second.plan.index_add, second.plan.rejections) == ((), ())
    assert (root / INDEX_FILE).read_bytes() == index_after_first


def test_the_saved_folder_gives_the_60_older_reports_once(tmp_path: Path) -> None:
    folder = os.environ.get(HELD_PDFS)
    if not folder:
        pytest.skip(f"set {HELD_PDFS} to the saved folder of the City's QCMR reports")
    committed = parse_index((REPO / INDEX_FILE).read_text(encoding="utf-8"))
    newer = tuple(
        v
        for v in committed.versions
        if v.edition.series == "qcmr"
        and date(2021, 9, 30) <= v.edition.period.end <= date(2026, 6, 30)
    )
    assert len(newer) == 20
    catalog = (REPO / CATALOG_FILE).read_text(encoding="utf-8")
    root = checkout(tmp_path / "checkout", render_index(ArchiveIndex(newer)), catalog)
    records = sorted((root / RECORDS_PATH / "qcmr").glob("*.toml"))
    scans = [path for path in records if "word_source" in tomllib.loads(path.read_text())]
    assert len(scans) == 30
    store = DictStore()
    deps = Deps(SavedHttp(Path(folder)), store, PdfPlumberReader(), DictCache(), None, None)

    first = fetch_command(deps, root, "qcmr", date(2026, 12, 5))
    quarter = Period(date(2026, 7, 1), date(2026, 9, 30))
    (named,) = [v for v in first.plan.index_add if v.edition.period == quarter]
    assert (named.sha256, named.printed_period, named.supersedes) == (NAMED_SHA, quarter, None)
    assert committed.by_sha(named.sha256) == named
    added = tuple(v for v in first.plan.index_add if v != named)
    assert len(added) == 60
    assert sorted(v.edition.period.end for v in added) == [
        date(year, month, day)
        for year in range(2006, 2022)
        for month, day in ((3, 31), (6, 30), (9, 30), (12, 31))
        if date(2006, 9, 30) <= date(year, month, day) <= date(2021, 6, 30)
    ]
    assert [committed.by_sha(v.sha256) for v in added] == list(added)
    assert len(store.objects) == len(store.puts) == 61
    unread = sorted(v.edition.stem() for v in added if v.printed_period is None)
    assert unread == [path.stem for path in scans]
    assert {v.edition.id(): v.urls for v in added if v.via is Via.WAYBACK} == {
        "qcmr:2006-09-30:none": (CAPTURE_2006_URL,),
        "qcmr:2009-06-30:none": (CAPTURE_URL,),
    }
    index_after_first = (root / INDEX_FILE).read_bytes()
    assert len(parse_index(index_after_first.decode()).versions) == 81

    puts = list(store.puts)
    second = fetch_command(deps, root, "qcmr", date(2026, 12, 5))
    assert second.plan.index_add == ()
    assert store.puts == puts
    assert (root / INDEX_FILE).read_bytes() == index_after_first


def test_a_saved_folder_gives_the_23_supplemental_reports_once(tmp_path: Path) -> None:
    links = [
        {"title": title, "url": url, "timestamp": "", "file": {}}
        for title, url in SUPPLEMENTAL_FEED
    ]
    folder = tmp_path / "supplemental-city"
    folder.mkdir()
    feed = dumps([{"title": SUPPLEMENTAL, "slug": "s", "documents": links}])
    (folder / "feed.json").write_text(feed, encoding="utf-8")
    years = range(2003, 2026)
    urls = [
        url.replace("https://admin.phila.gov/", "https://www.phila.gov/")
        for _, url in reversed(SUPPLEMENTAL_FEED)
    ]
    bodies = [f"%PDF- the report of {year}".encode() for year in years]
    rows = [f"{LISTING_URL}\tfeed.json"]
    for year, url, body in zip(years, urls, bodies, strict=True):
        (folder / f"supplemental-{year}.pdf").write_bytes(body)
        rows.append(f"{url}\tsupplemental-{year}.pdf")
    (folder / "responses.tsv").write_text("\n".join(["url\tfile", *rows]), encoding="utf-8")
    covers = {
        body: f"Supplemental Report\nFiscal Year Ended June 30, {year}"
        for year, body in zip(years, bodies, strict=True)
    }
    committed = parse_index((REPO / INDEX_FILE).read_text(encoding="utf-8"))
    others = tuple(v for v in committed.versions if v.edition.series != "supplemental")
    catalog = (REPO / CATALOG_FILE).read_text(encoding="utf-8")
    root = checkout(tmp_path / "checkout", render_index(ArchiveIndex(others)), catalog)
    shutil.rmtree(root / RECORDS_PATH / "supplemental")
    shutil.rmtree(root / ACKS_PATH / "supplemental_operating")
    store = DictStore()
    deps = Deps(SavedHttp(folder), store, FakePdf(covers), DictCache(), None, None)

    first = fetch_command(deps, root, "supplemental", date(2027, 1, 1))
    added = first.plan.index_add
    shas = [sha256(body).hexdigest() for body in bodies]
    assert [(v.edition, v.printed_period, v.sha256, v.urls, v.via) for v in added] == [
        (supplemental(year), supplemental(year).period, sha, (url,), Via.PUBLISHER)
        for year, sha, url in zip(years, shas, urls, strict=True)
    ]
    assert store.objects == {
        f"pdf/{sha[:2]}/{sha}.pdf": body for sha, body in zip(shas, bodies, strict=True)
    }
    assert (first.plan.rejections, first.findings) == ((), ())

    puts = list(store.puts)
    assert fetch_command(deps, root, "supplemental", date(2027, 1, 1)).plan.index_add == ()
    assert store.puts == puts


def test_the_saved_folder_gives_the_19_adopted_books_once(tmp_path: Path) -> None:
    folder = os.environ.get(HELD_BIB_PDFS)
    if not folder:
        pytest.skip(f"set {HELD_BIB_PDFS} to the saved folder of the City's Budget in Brief books")
    header, *lines = BIB_INVENTORY.read_text(encoding="utf-8").splitlines()
    rows = [dict(zip(header.split("\t"), line.split("\t"), strict=True)) for line in lines]
    committed = parse_index((REPO / INDEX_FILE).read_text(encoding="utf-8"))
    others = tuple(v for v in committed.versions if v.edition.series != "bib")
    catalog = (REPO / CATALOG_FILE).read_text(encoding="utf-8")
    root = checkout(tmp_path / "checkout", render_index(ArchiveIndex(others)), catalog)
    store = DictStore()
    deps = Deps(SavedHttp(Path(folder)), store, PdfPlumberReader(), DictCache(), None, None)

    first = fetch_command(deps, root, "bib", date(2026, 12, 12))
    added = first.plan.index_add
    adopted = [
        EditionKey("bib", Period(date(year - 1, 7, 1), date(year, 6, 30)), Stage.ADOPTED)
        for year in range(2009, 2028)
    ]
    assert [(v.edition, v.sha256, v.urls) for v in added] == [
        (edition, row["sha256"], (row["url"],)) for edition, row in zip(adopted, rows, strict=True)
    ]
    assert [committed.by_sha(v.sha256) for v in added] == list(added)
    assert {(v.edition.stage, v.holding, v.via) for v in added} == {
        (Stage.ADOPTED, Holding.WHOLE, Via.PUBLISHER)
    }
    assert [v.edition.id() for v in added if v.printed_period is None] == [
        row["edition"] for row in rows if not row["page1_period"]
    ]
    assert [v.edition.id() for v in added if v.printed_period not in (None, v.edition.period)] == []
    _, *responses = (Path(folder) / "responses.tsv").read_text(encoding="utf-8").splitlines()
    saved = dict(line.split("\t") for line in responses)
    books = {row["sha256"]: Path(folder, saved[row["url"]]).read_bytes() for row in rows}
    assert store.objects == {f"pdf/{sha[:2]}/{sha}.pdf": book for sha, book in books.items()}
    refused = [(r.request.edition.stage, r.reason) for r in first.plan.rejections]
    assert refused == [(Stage.PROPOSED, HttpFailure(404))] * 16
    assert first.findings == ()
    index_after_first = (root / INDEX_FILE).read_bytes()
    assert parse_index(index_after_first.decode()) == ArchiveIndex(
        tuple(sorted((*others, *added), key=lambda v: (v.edition, v.listed_at, v.sha256)))
    )

    puts = list(store.puts)
    second = fetch_command(deps, root, "bib", date(2026, 12, 12))
    assert second.plan.index_add == ()
    assert second.plan.rejections == first.plan.rejections
    assert store.puts == puts
    assert (root / INDEX_FILE).read_bytes() == index_after_first

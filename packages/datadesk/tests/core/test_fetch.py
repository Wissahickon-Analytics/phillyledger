from dataclasses import replace
from datetime import date
from importlib.resources import files

import pytest
from packages.datadesk.tests.core.fixtures.bib_covers import COVERS
from packages.datadesk.tests.core.fixtures.collections_captions import CAPTIONS
from packages.datadesk.tests.core.fixtures.supplemental_covers import COVERS as SUPPLEMENTAL_COVERS
from packages.datadesk.tests.core.fixtures.tax_captions import CAPTIONS as TAX_CAPTIONS
from packages.datadesk.tests.core.test_catalog import HELD
from packages.datadesk.tests.core.test_titles import month, supplemental, tax_edition

from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256
from checkedtables.table import Finding, Severity
from datadesk.core.domain import ArchiveIndex, DocumentVersion, EditionKey, Period, Stage, Via
from datadesk.core.fetch import (
    PERIOD_READERS,
    Fetched,
    FetchPlan,
    HttpFailure,
    PeriodRefusal,
    Refusal,
    Rejection,
    StoreKey,
    StoreObject,
    bib_period,
    collections_period,
    confirm_period,
    plan_fetch,
    qcmr_period,
)
from datadesk.core.index import render_index
from datadesk.core.records import EditionNote, NoteKind, RecordsFile, RepoRecords, WordSourcePlan
from datadesk.core.watch import FetchRequest
from datadesk.shell.loaders.records import load_records

Q1_PERIOD = Period(date(2021, 7, 1), date(2021, 9, 30))
Q2_PERIOD = Period(date(2021, 10, 1), date(2021, 12, 31))
FY2022_Q1 = EditionKey("qcmr", Q1_PERIOD)
FY2022_Q2 = EditionKey("qcmr", Q2_PERIOD)
FY2022_Q3 = EditionKey("qcmr", Period(date(2022, 1, 1), date(2022, 3, 31)))
FY2022_Q4 = EditionKey("qcmr", Period(date(2022, 4, 1), date(2022, 6, 30)))
Q1_SHA = Sha256("7c4a2e5abb00a5084cdb24fb35325cd1f2cdee42cfd9b30cf7c62c46c2f22918")
Q2_SHA = Sha256("401136b9ca279d46ab11e25a6d3da0980b30cbf147fc23976cc467519aa7aed7")
NEW_Q1_SHA = Sha256("f040b053395e239682f951df810d15eab029d43d92006312b23181d36ae0a1f1")
INDEX_FILE = "packages/datadesk/src/datadesk/data/index.jsonl"
EMPTY = ArchiveIndex(())
MEDIA = "https://www.phila.gov/media"
Q1_TITLE = "Quarterly City Managers Report - September 30, 2021"
Q1_URL = f"{MEDIA}/20211116102946/Quarterly-City-Managers-Report-September-30-2021.pdf"
Q1_REPOST_URL = f"{MEDIA}/20220301090000/Quarterly-City-Managers-Report-September-30-2021-1.pdf"
Q1_THIRD_URL = f"{MEDIA}/20220601090000/Quarterly-City-Managers-Report-September-30-2021-2.pdf"
Q1_EARLY_URL = f"{MEDIA}/20211101090000/Quarterly-City-Managers-Report-September-30-2021-0.pdf"
Q2_URL = f"{MEDIA}/20220217152839/Quarterly-City-Managers-Report-December-31-2021.pdf"
Q1_REQUEST = FetchRequest(FY2022_Q1, Q1_URL, Q1_TITLE, "20211116102946", "new")
Q1_REPOST = FetchRequest(FY2022_Q1, Q1_REPOST_URL, Q1_TITLE, "20220301090000", "revision")
Q1_THIRD = FetchRequest(FY2022_Q1, Q1_THIRD_URL, Q1_TITLE, "20220601090000", "revision")
Q1_EARLY = FetchRequest(FY2022_Q1, Q1_EARLY_URL, Q1_TITLE, "20211101090000", "revision")
Q2_REQUEST = FetchRequest(
    FY2022_Q2, Q2_URL, "Quarterly City Managers Report - December 31, 2021", "20220217152839", "new"
)
Q1 = DocumentVersion(Q1_SHA, FY2022_Q1, "20211116102946", (Q1_URL,), Q1_TITLE, Q1_PERIOD, None)
NO_RECORDS = RepoRecords(())
WAGE_RECORDS = files("datadesk") / "data" / "records" / "wage_industry"
SCAN_SHA = Sha256("27abb15278d16ba05605d62eb6b14f8e38646d6039382f6b9b9b8382938f1182")
FY2008_Q2 = EditionKey("qcmr", Period(date(2007, 10, 1), date(2007, 12, 31)))
SCAN_URL = f"{MEDIA}/20210305120000/qcmr-200712.pdf"
SCAN_TITLE = "Quarterly City Managers Report – December 31, 2007"
SCAN_REQUEST = FetchRequest(FY2008_Q2, SCAN_URL, SCAN_TITLE, "20210305120000", "new")
SCAN_PLAN = WordSourcePlan("qcmr_2007_12_31_ocr", SCAN_SHA, (), SourceKind.OCR, "a scan")
SCANS = RepoRecords((RecordsFile("qcmr_2007_12_31", (SCAN_PLAN,)),))
Q1_COVER = "QUARTERLY CITY MANAGERS REPORT\nFOR THE PERIOD ENDING SEPTEMBER 30, 2021\n"
Q2_COVER = "QUARTERLY CITY MANAGERS REPORT\nFOR THE PERIOD ENDING DECEMBER 31, 2021\n"
NOTE = EditionNote(
    id="qcmr-fy2022-q1-cover",
    kind=NoteKind.PRINTED_PERIOD,
    doc_sha256=Q1_SHA,
    table="qcmr_positions",
    page=1,
    printed="FOR THE PERIOD ENDING DECEMBER 31, 2021",
    value="2021-12-31",
    reason="the cover prints the next quarter",
)


def finding_code(result: Period | Finding, edition: EditionKey = FY2022_Q1) -> str:
    assert isinstance(result, Finding), result
    assert (result.severity, result.subject) == (Severity.BLOCK, edition.id())
    return result.code


@pytest.mark.parametrize(
    ("page1", "expected", "period"),
    [
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2021",
            FY2022_Q1,
            Period(date(2021, 7, 1), date(2021, 9, 30)),
            id="september_opens_the_next_fiscal_year",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING DECEMBER 31, 2021",
            FY2022_Q2,
            Period(date(2021, 10, 1), date(2021, 12, 31)),
            id="december_is_in_the_next_fiscal_year",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING MARCH 31, 2022",
            FY2022_Q3,
            Period(date(2022, 1, 1), date(2022, 3, 31)),
            id="march",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING JUNE 30, 2022",
            FY2022_Q4,
            Period(date(2022, 4, 1), date(2022, 6, 30)),
            id="june_closes_the_fiscal_year",
        ),
        pytest.param(
            "FOR THE PERIOD\nENDING SEPTEMBER\n30, 2021",
            FY2022_Q1,
            Period(date(2021, 7, 1), date(2021, 9, 30)),
            id="a_phrase_broken_across_lines",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2021",
            FY2022_Q1,
            Period(date(2021, 7, 1), date(2021, 9, 30)),
            id="a_phrase_spaced_with_no_break_spaces",
        ),
        pytest.param(
            "for the period ending September 30 2021",
            FY2022_Q1,
            Period(date(2021, 7, 1), date(2021, 9, 30)),
            id="lower_case_and_no_comma",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2021\nPERIOD ENDING SEPTEMBER 30, 2021",
            FY2022_Q1,
            Period(date(2021, 7, 1), date(2021, 9, 30)),
            id="the_phrase_twice_with_one_date",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2021\nDECEMBER 31, 2021",
            FY2022_Q1,
            Period(date(2021, 7, 1), date(2021, 9, 30)),
            id="a_bare_date_beside_the_phrase_is_not_read",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2021\nPERIOD ENDINGS",
            FY2022_Q1,
            Period(date(2021, 7, 1), date(2021, 9, 30)),
            id="a_longer_word_after_period_is_not_a_caption",
        ),
    ],
)
def test_confirm_period_returns_the_quarter_the_cover_prints(
    page1: str, expected: EditionKey, period: Period
) -> None:
    assert confirm_period("qcmr", page1, expected, ()) == period


@pytest.mark.parametrize(
    ("page1", "code"),
    [
        pytest.param(
            "QUARTERLY CITY MANAGERS REPORT\nSEPTEMBER 30, 2021",
            "period_unreadable",
            id="a_bare_date_and_no_phrase",
        ),
        pytest.param("(cid:38)(cid:51)(cid:52)(cid:3)", "period_unreadable", id="no_readable_text"),
        pytest.param("", "period_unreadable", id="an_empty_page"),
        pytest.param(
            "FOR THE PERIOD ENDING SMARCH 31, 2022",
            "period_unreadable",
            id="a_month_word_that_names_no_month",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 31, 2021",
            "period_unreadable",
            id="a_day_the_month_lacks",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 20211",
            "period_unreadable",
            id="a_year_run_on_into_another_digit",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2021\nFOR THE PERIOD ENDING SMARCH 31, 2022",
            "period_unreadable",
            id="an_unreadable_phrase_beside_a_readable_one",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2021\nFOR THE PERIOD ENDING Märch 31, 2022",
            "period_unreadable",
            id="a_month_word_of_other_letters_beside_a_readable_phrase",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2021\nFOR THE PERIOD ENDING",
            "period_unreadable",
            id="a_caption_with_no_date_beside_a_readable_phrase",
        ),
        pytest.param(
            "SUBPERIOD ENDING SEPTEMBER 30, 2021",
            "period_unreadable",
            id="a_longer_word_in_place_of_the_caption",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2021\nFOR THE PERIOD ENDING DECEMBER 31, 2021",
            "period_ambiguous",
            id="two_phrases_with_two_dates",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 29, 2021",
            "period_not_a_quarter_end",
            id="a_date_that_is_not_a_quarter_end",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING JUNE 30, 2021",
            "period_mismatch",
            id="the_quarter_before",
        ),
        pytest.param(
            "FOR THE PERIOD ENDING SEPTEMBER 30, 2022",
            "period_mismatch",
            id="the_same_quarter_a_year_later",
        ),
    ],
)
def test_confirm_period_returns_a_finding_for_a_cover_it_cannot_confirm(
    page1: str, code: str
) -> None:
    assert finding_code(confirm_period("qcmr", page1, FY2022_Q1, ())) == code


@pytest.mark.parametrize(
    ("page1", "note"),
    [
        pytest.param(Q2_COVER, NOTE, id="a_note_on_page_1"),
        pytest.param(Q2_COVER, replace(NOTE, page=None), id="a_note_with_no_page"),
        pytest.param(
            "FOR THE PERIOD ENDING DECEMBER\n31, 2021",
            NOTE,
            id="a_page_that_spaces_the_text_another_way",
        ),
    ],
)
def test_a_printed_period_note_clears_a_mismatch(page1: str, note: EditionNote) -> None:
    assert confirm_period("qcmr", page1, FY2022_Q1, (note,)) == Period(
        date(2021, 10, 1), date(2021, 12, 31)
    )


@pytest.mark.parametrize(
    "note",
    [
        pytest.param(
            replace(NOTE, printed="FOR THE PERIOD ENDING DECEMBER 31, 2012"),
            id="a_note_whose_text_page_1_lacks",
        ),
        pytest.param(
            replace(NOTE, kind=NoteKind.CUTOFF, value="2021-12"), id="a_note_of_another_kind"
        ),
        pytest.param(replace(NOTE, value="2021-09-30"), id="a_note_whose_value_is_not_printed"),
        pytest.param(replace(NOTE, page=2), id="a_note_on_another_page"),
        pytest.param(replace(NOTE, printed=""), id="a_blank_note"),
        pytest.param(
            replace(NOTE, printed="QUARTERLY CITY MANAGERS REPORT"),
            id="a_note_that_quotes_other_words",
        ),
        pytest.param(
            replace(NOTE, printed="FOR THE PERIOD ENDING DECEMBER 31 2021"),
            id="a_note_that_reads_as_the_period_in_words_page_1_lacks",
        ),
    ],
)
def test_a_note_that_does_not_fit_the_cover_leaves_the_mismatch(note: EditionNote) -> None:
    assert finding_code(confirm_period("qcmr", Q2_COVER, FY2022_Q1, (note,))) == "period_mismatch"


@pytest.mark.parametrize(
    "page1",
    [
        pytest.param(
            f"{Q2_COVER}SUBPERIOD ENDING DECEMBER 31 2021", id="a_word_character_before_the_quote"
        ),
        pytest.param(
            f"{Q2_COVER}PERIOD ENDING DECEMBER 31 2021S", id="a_word_character_after_the_quote"
        ),
    ],
)
def test_a_note_quoted_from_inside_a_longer_word_leaves_the_mismatch(page1: str) -> None:
    note = replace(NOTE, printed="PERIOD ENDING DECEMBER 31 2021")
    assert finding_code(confirm_period("qcmr", page1, FY2022_Q1, (note,))) == "period_mismatch"


def test_a_note_does_not_clear_a_date_that_is_not_a_quarter_end() -> None:
    page1 = "FOR THE PERIOD ENDING DECEMBER 30, 2021"
    note = replace(NOTE, printed=page1, value="2021-12-30")
    result = confirm_period("qcmr", page1, FY2022_Q1, (note,))
    assert finding_code(result) == "period_not_a_quarter_end"


REFUSED_COVERS = [
    pytest.param("", "period_unreadable", id="an_empty_page"),
    pytest.param(
        "FOR THE PERIOD ENDING SEPTEMBER 30, 2021\nFOR THE PERIOD ENDING DECEMBER 31, 2021",
        "period_ambiguous",
        id="two_phrases_with_two_dates",
    ),
    pytest.param(
        "FOR THE PERIOD ENDING SEPTEMBER 29, 2021",
        "period_not_a_quarter_end",
        id="a_date_that_is_not_a_quarter_end",
    ),
]


@pytest.mark.parametrize(("page1", "code"), REFUSED_COVERS)
def test_qcmr_period_refuses_with_a_member_of_period_refusal(page1: str, code: str) -> None:
    assert qcmr_period(page1) is PeriodRefusal(code)


@pytest.mark.parametrize(("page1", "code"), REFUSED_COVERS)
def test_confirm_period_puts_the_refusal_in_the_finding_code_as_plain_text(
    page1: str, code: str
) -> None:
    finding = confirm_period("qcmr", page1, FY2022_Q1, ())
    assert isinstance(finding, Finding)
    assert (type(finding.code), finding.code) == (str, code)


def test_a_series_with_no_period_reader_is_unsupported() -> None:
    supplement = month("qsmr", 2021, 9)
    result = confirm_period("qsmr", "MONTH OF SEPTEMBER\nFY 2022", supplement, ())
    assert finding_code(result, supplement) == "period_unsupported"


@pytest.mark.parametrize(("series", "year", "number"), CAPTIONS)
def test_confirm_period_returns_the_month_that_a_collections_page_prints(
    series: str, year: int, number: int
) -> None:
    edition = month(series, year, number)
    page1 = CAPTIONS[series, year, number]
    assert confirm_period(series, page1, edition, ()) == edition.period
    later = month(series, year + 1, number)
    assert finding_code(confirm_period(series, page1, later, ()), later) == "period_mismatch"


@pytest.mark.parametrize(
    "sentence",
    [
        pytest.param("Receipts for the month of December 2018 will be restated.", id="a_month"),
        pytest.param("Receipts will be restated for the month of December 2018", id="a_line_end"),
        pytest.param("December 31, 2018 receipts will be restated.", id="a_date"),
    ],
)
@pytest.mark.parametrize(("series", "year", "number"), CAPTIONS)
def test_a_sentence_above_the_caption_does_not_name_the_month(
    series: str, year: int, number: int, sentence: str
) -> None:
    page1 = f"{sentence}\n{CAPTIONS[series, year, number]}"
    assert collections_period(page1) == month(series, year, number).period


@pytest.mark.parametrize(
    ("page1", "code"),
    [
        pytest.param("", "period_unreadable", id="an_empty_page"),
        pytest.param("FY2015 BUDGET ESTIMATE", "period_unreadable", id="no_month_caption"),
        pytest.param(
            "FY2015 MONTH OF SMARCH FISCAL YEAR TO DATE",
            "period_unreadable",
            id="a_word_that_is_no_month",
        ),
        pytest.param(
            "MONTH OF MARCH FISCAL YEAR TO DATE\nJUNE, 2015",
            "period_unreadable",
            id="no_year_of_the_month",
        ),
        pytest.param(
            "FY2015 FY2016 MONTH OF MARCH FISCAL YEAR TO DATE",
            "period_ambiguous",
            id="two_fiscal_years",
        ),
        pytest.param(
            "MONTH OF MARCH FISCAL YEAR TO DATE\nMarch 2015 March 2016",
            "period_ambiguous",
            id="two_years_of_the_month",
        ),
    ],
)
def test_collections_period_refuses_a_page_whose_month_it_cannot_read(
    page1: str, code: str
) -> None:
    assert collections_period(page1) is PeriodRefusal(code)


@pytest.mark.parametrize(("series", "end"), TAX_CAPTIONS)
def test_confirm_period_returns_the_period_that_a_tax_page_prints(series: str, end: str) -> None:
    edition = tax_edition(series, end)
    page1 = TAX_CAPTIONS[series, end]
    assert confirm_period(series, page1, edition, ()) == edition.period
    later = tax_edition(series, f"{int(end[:4]) + 1}{end[4:]}")
    assert finding_code(confirm_period(series, page1, later, ()), later) == "period_mismatch"


@pytest.mark.parametrize(
    ("series", "page1"),
    [
        *(
            pytest.param(series, "", id=f"{series}_empty")
            for series in sorted({key[0] for key in TAX_CAPTIONS})
        ),
        pytest.param("wage_industry", "Wage Tax by Industry FYTD 2024", id="a_year_and_no_month"),
        pytest.param("rtt", "Realty Transfer Tax Table 2025", id="a_word_that_is_no_month"),
        pytest.param("birt_sector", "Tax Year 2022", id="a_caption_that_is_no_period"),
        pytest.param("wage_residency", "Collections of 2020 and 2019", id="years_alone"),
    ],
)
def test_a_tax_page_that_prints_no_period_is_unreadable(series: str, page1: str) -> None:
    edition = tax_edition(series, "2025-06-30")
    result = confirm_period(series, page1, edition, ())
    assert finding_code(result, edition) == "period_unreadable"


def ok(request: FetchRequest, sha: Sha256, page1: str | None = Q1_COVER) -> Fetched:
    return Fetched(request, 200, sha, 1_781_180, page1)


def pdf_key(sha: str) -> StoreKey:
    return StoreKey(f"pdf/{sha[:2]}/{sha}.pdf")


def written(plan: FetchPlan) -> tuple[object, ...]:
    return (plan.store, plan.index_add, plan.pull_request.files)


def listed(body: str, *words: str) -> list[str]:
    return [line for line in body.splitlines() if all(word in line for word in words)]


def test_a_confirmed_report_is_stored_once_and_indexed() -> None:
    plan = plan_fetch([ok(Q1_REQUEST, Q1_SHA)], EMPTY, (), NO_RECORDS)
    assert plan.store == (StoreObject(Q1_SHA, StoreKey(f"pdf/7c/{Q1_SHA}.pdf")),)
    assert plan.index_add == (Q1,)
    assert plan.rejections == ()
    assert plan.pull_request.files == ((INDEX_FILE, render_index(ArchiveIndex((Q1,)))),)
    assert len(listed(plan.pull_request.body, "qcmr:2021-09-30:none", Q1_SHA, Q1_URL)) == 1


def test_a_sha_indexed_under_another_edition_is_a_content_alias() -> None:
    plan = plan_fetch([ok(Q2_REQUEST, Q1_SHA)], ArchiveIndex((Q1,)), (), NO_RECORDS)
    assert plan.rejections == (Rejection(Q2_REQUEST, Refusal.CONTENT_ALIAS),)
    assert written(plan) == ((), (), ())
    assert len(listed(plan.pull_request.body, "qcmr:2021-12-31:none", Q2_URL, "content_alias")) == 1


def test_one_sha_fetched_for_two_editions_in_one_batch_is_a_content_alias() -> None:
    plan = plan_fetch([ok(Q1_REQUEST, Q1_SHA), ok(Q2_REQUEST, Q1_SHA)], EMPTY, (), NO_RECORDS)
    assert plan.store == (StoreObject(Q1_SHA, pdf_key(Q1_SHA)),)
    assert plan.index_add == (Q1,)
    assert plan.rejections == (Rejection(Q2_REQUEST, Refusal.CONTENT_ALIAS),)


@pytest.mark.parametrize("status", [404, 503])
def test_a_status_other_than_200_is_a_rejection(status: int) -> None:
    plan = plan_fetch([Fetched(Q1_REQUEST, status, None, 0, None)], EMPTY, (), NO_RECORDS)
    assert plan.rejections == (Rejection(Q1_REQUEST, HttpFailure(status)),)
    assert written(plan) == ((), (), ())


@pytest.mark.parametrize(
    ("revision", "listed_at", "url"),
    [
        pytest.param(Q1_REPOST, "20220301090000", Q1_REPOST_URL, id="a_later_listing"),
        pytest.param(
            replace(Q1_REQUEST, reason="revision"),
            "20211116102946",
            Q1_URL,
            id="new_bytes_behind_the_same_listing",
        ),
    ],
)
def test_new_bytes_of_an_indexed_edition_supersede_its_current_version(
    revision: FetchRequest, listed_at: str, url: str
) -> None:
    plan = plan_fetch([ok(revision, NEW_Q1_SHA)], ArchiveIndex((Q1,)), (), NO_RECORDS)
    new = DocumentVersion(NEW_Q1_SHA, FY2022_Q1, listed_at, (url,), Q1_TITLE, Q1_PERIOD, Q1_SHA)
    assert plan.store == (StoreObject(NEW_Q1_SHA, pdf_key(NEW_Q1_SHA)),)
    assert plan.index_add == (new,)
    assert plan.rejections == ()
    assert plan.pull_request.files == ((INDEX_FILE, render_index(ArchiveIndex((Q1, new)))),)


def test_plan_fetch_adds_nothing_for_an_indexed_sha() -> None:
    plan = plan_fetch([ok(Q1_REQUEST, Q1_SHA)], ArchiveIndex((Q1,)), (), NO_RECORDS)
    assert plan.rejections == ()
    assert written(plan) == ((), (), ())


def test_the_current_sha_at_a_new_url_adds_the_url_and_stores_nothing() -> None:
    plan = plan_fetch([ok(Q1_REPOST, Q1_SHA)], ArchiveIndex((Q1,)), (), NO_RECORDS)
    assert plan.store == ()
    assert plan.index_add == (replace(Q1, urls=(Q1_REPOST_URL,), listed_at="20220301090000"),)
    assert plan.rejections == ()
    merged = replace(Q1, urls=(Q1_URL, Q1_REPOST_URL), listed_at="20220301090000")
    assert plan.pull_request.files == ((INDEX_FILE, render_index(ArchiveIndex((merged,)))),)


def test_the_current_sha_at_a_new_url_listed_earlier_keeps_the_later_stamp() -> None:
    plan = plan_fetch([ok(Q1_EARLY, Q1_SHA)], ArchiveIndex((Q1,)), (), NO_RECORDS)
    assert plan.index_add == (replace(Q1, urls=(Q1_EARLY_URL,), listed_at="20211101090000"),)
    merged = replace(Q1, urls=(Q1_URL, Q1_EARLY_URL))
    assert plan.pull_request.files == ((INDEX_FILE, render_index(ArchiveIndex((merged,)))),)


def test_older_bytes_after_a_repost_of_the_current_sha_are_listed_before_current() -> None:
    plan = plan_fetch(
        [ok(Q1_THIRD, Q1_SHA), ok(Q1_REPOST, NEW_Q1_SHA)], ArchiveIndex((Q1,)), (), NO_RECORDS
    )
    assert plan.rejections == (Rejection(Q1_REPOST, Refusal.LISTED_BEFORE_CURRENT),)
    assert plan.store == ()
    assert plan.index_add == (replace(Q1, urls=(Q1_THIRD_URL,), listed_at="20220601090000"),)
    june = replace(Q1, urls=(Q1_URL, Q1_THIRD_URL), listed_at="20220601090000")
    assert plan.pull_request.files == ((INDEX_FILE, render_index(ArchiveIndex((june,)))),)


def test_a_superseded_sha_listed_again_is_rejected_and_the_newer_bytes_stay_current() -> None:
    plan = plan_fetch(
        [ok(Q1_REQUEST, Q1_SHA), ok(Q1_REPOST, NEW_Q1_SHA), ok(Q1_THIRD, Q1_SHA)],
        EMPTY,
        (),
        NO_RECORDS,
    )
    new = DocumentVersion(
        NEW_Q1_SHA, FY2022_Q1, "20220301090000", (Q1_REPOST_URL,), Q1_TITLE, Q1_PERIOD, Q1_SHA
    )
    assert plan.rejections == (Rejection(Q1_THIRD, Refusal.SUPERSEDED_SHA_RELISTED),)
    assert plan.index_add == (Q1, new)
    assert plan.store == (
        StoreObject(Q1_SHA, pdf_key(Q1_SHA)),
        StoreObject(NEW_Q1_SHA, pdf_key(NEW_Q1_SHA)),
    )
    assert plan.pull_request.files == ((INDEX_FILE, render_index(ArchiveIndex((Q1, new)))),)


def test_new_bytes_listed_before_the_current_version_are_rejected() -> None:
    plan = plan_fetch([ok(Q1_EARLY, NEW_Q1_SHA)], ArchiveIndex((Q1,)), (), NO_RECORDS)
    assert plan.rejections == (Rejection(Q1_EARLY, Refusal.LISTED_BEFORE_CURRENT),)
    assert written(plan) == ((), (), ())


@pytest.mark.parametrize(
    ("page1", "reason"),
    [
        pytest.param(Q2_COVER, Refusal.PERIOD_MISMATCH, id="a_cover_of_another_quarter"),
        pytest.param(
            "(cid:38)(cid:51)(cid:52)(cid:3)", PeriodRefusal.UNREADABLE, id="no_readable_text"
        ),
        pytest.param(None, PeriodRefusal.UNREADABLE, id="no_page_1_text"),
    ],
)
def test_a_cover_that_confirm_period_refuses_stores_nothing(
    page1: str | None, reason: PeriodRefusal | Refusal
) -> None:
    plan = plan_fetch([ok(Q1_REQUEST, Q1_SHA, page1)], EMPTY, (), NO_RECORDS)
    assert plan.rejections == (Rejection(Q1_REQUEST, reason),)
    assert written(plan) == ((), (), ())


def test_plan_fetch_clears_a_mismatch_only_with_a_note_for_the_fetched_sha() -> None:
    cleared = plan_fetch([ok(Q1_REQUEST, Q1_SHA, Q2_COVER)], EMPTY, (NOTE,), NO_RECORDS)
    assert cleared.index_add == (replace(Q1, printed_period=Q2_PERIOD),)
    other = plan_fetch(
        [ok(Q1_REQUEST, Q1_SHA, Q2_COVER)], EMPTY, (replace(NOTE, doc_sha256=Q2_SHA),), NO_RECORDS
    )
    assert other.rejections == (Rejection(Q1_REQUEST, Refusal.PERIOD_MISMATCH),)
    assert written(other) == ((), (), ())


def test_the_body_of_the_fetch_pull_request_is_exact() -> None:
    added = plan_fetch([ok(Q1_REQUEST, Q1_SHA)], EMPTY, (), NO_RECORDS)
    refused = plan_fetch([ok(Q1_REQUEST, Q1_SHA, "")], EMPTY, (), NO_RECORDS)
    unchanged = plan_fetch([ok(Q1_REQUEST, Q1_SHA)], ArchiveIndex((Q1,)), (), NO_RECORDS)
    assert added.pull_request.body == (
        "Index lines added:\n"
        "- qcmr:2021-09-30:none "
        "7c4a2e5abb00a5084cdb24fb35325cd1f2cdee42cfd9b30cf7c62c46c2f22918 "
        "https://www.phila.gov/media/20211116102946/"
        "Quarterly-City-Managers-Report-September-30-2021.pdf\n"
        "\n"
        "Rejected:\n"
        "- none\n"
    )
    assert [(type(item.dest_key), item.dest_key) for item in added.store] == [
        (
            StoreKey,
            "pdf/7c/7c4a2e5abb00a5084cdb24fb35325cd1f2cdee42cfd9b30cf7c62c46c2f22918.pdf",
        )
    ]
    assert refused.pull_request.body == (
        "Index lines added:\n"
        "- none\n"
        "\n"
        "Rejected:\n"
        "- qcmr:2021-09-30:none "
        "https://www.phila.gov/media/20211116102946/"
        "Quarterly-City-Managers-Report-September-30-2021.pdf period_unreadable\n"
    )
    assert unchanged.pull_request.body == "Index lines added:\n- none\n\nRejected:\n- none\n"
    bodies = (added, refused, unchanged)
    assert [type(plan.pull_request.body) for plan in bodies] == [str, str, str]


def test_a_scan_that_a_word_source_gives_to_ocr_whole_is_indexed_with_no_printed_period() -> None:
    plan = plan_fetch([ok(SCAN_REQUEST, SCAN_SHA, "")], EMPTY, (), SCANS)
    scan = DocumentVersion(
        SCAN_SHA, FY2008_Q2, "20210305120000", (SCAN_URL,), SCAN_TITLE, None, None
    )
    assert plan.store == (StoreObject(SCAN_SHA, pdf_key(SCAN_SHA)),)
    assert plan.index_add == (scan,)
    assert plan.rejections == ()
    assert plan.pull_request.files == ((INDEX_FILE, render_index(ArchiveIndex((scan,)))),)
    assert '"printed_period": null' in plan.pull_request.files[0][1]


def test_the_same_scan_with_no_word_source_is_refused_as_period_unreadable() -> None:
    plan = plan_fetch([ok(SCAN_REQUEST, SCAN_SHA, "")], EMPTY, (), NO_RECORDS)
    assert plan.rejections == (Rejection(SCAN_REQUEST, PeriodRefusal.UNREADABLE),)
    assert written(plan) == ((), (), ())


@pytest.mark.parametrize(
    "records",
    [
        pytest.param(
            RepoRecords((RecordsFile("qcmr_2007_12_31", (replace(SCAN_PLAN, pages=(39, 40)),)),)),
            id="a_word_source_of_named_pages",
        ),
        pytest.param(
            RepoRecords(
                (
                    RecordsFile(
                        "qcmr_2007_12_31", (replace(SCAN_PLAN, source=SourceKind.TEXT_LAYER),)
                    ),
                )
            ),
            id="a_word_source_of_the_text_layer",
        ),
        pytest.param(
            RepoRecords((RecordsFile("qcmr_2007_09_30", (SCAN_PLAN,)),)),
            id="a_word_source_in_the_file_of_another_edition",
        ),
        pytest.param(
            RepoRecords(
                (RecordsFile("qcmr_2007_12_31", (replace(SCAN_PLAN, doc_sha256=Q1_SHA),)),)
            ),
            id="a_word_source_of_another_file",
        ),
    ],
)
def test_a_sha_that_no_word_source_gives_to_ocr_whole_still_needs_its_cover(
    records: RepoRecords,
) -> None:
    plan = plan_fetch([ok(SCAN_REQUEST, SCAN_SHA, "")], EMPTY, (), records)
    assert plan.rejections == (Rejection(SCAN_REQUEST, PeriodRefusal.UNREADABLE),)
    assert written(plan) == ((), (), ())


def test_the_scanned_wage_report_needs_the_record_that_gives_it_to_ocr() -> None:
    scan = Sha256("6dc2cb07ff082ad9aa91615a9688f150c804dbd63728671916e69aba0773bad0")
    december = tax_edition("wage_industry", "2023-12-31")
    url = f"{MEDIA}/20230616104707/Wage-Tax-industry-report-July-to-December.pdf"
    title = "July to December FY2024 Wage Taxes"
    request = FetchRequest(december, url, title, "20230616104707", "new")
    refused = plan_fetch([ok(request, scan, "")], EMPTY, (), NO_RECORDS)
    assert refused.rejections == (Rejection(request, PeriodRefusal.UNREADABLE),)
    text = (WAGE_RECORDS / f"{december.stem()}.toml").read_text(encoding="utf-8")
    tables = frozenset({"wage_industry"})
    records = load_records([(f"wage_industry/{december.stem()}.toml", text)], EMPTY, tables)
    assert isinstance(records, RepoRecords), records
    plan = plan_fetch([ok(request, scan, "")], EMPTY, (), records)
    line = DocumentVersion(scan, december, "20230616104707", (url,), title, None, None)
    assert (plan.index_add, plan.rejections) == ((line,), ())


def test_the_line_of_a_capture_says_it_came_from_the_wayback() -> None:
    capture = replace(SCAN_REQUEST, via=Via.WAYBACK)
    (added,) = plan_fetch([ok(capture, SCAN_SHA, "")], EMPTY, (), SCANS).index_add
    assert added.via is Via.WAYBACK
    (listed,) = plan_fetch([ok(Q1_REQUEST, Q1_SHA)], EMPTY, (), NO_RECORDS).index_add
    assert listed.via is Via.PUBLISHER


QSMR_REQUEST = FetchRequest(
    month("qsmr", 2021, 9), Q1_URL, "School report", "20211116102946", "new"
)
JUNE_2024 = tax_edition("wage_industry", "2024-06-30")
HELD_REQUEST = FetchRequest(JUNE_2024, HELD.address, HELD.title, HELD.listed_at, "new", Via.MANUAL)
JULY_TO_JUNE = TAX_CAPTIONS["wage_industry", "2024-06-30"]


def test_a_held_copy_is_indexed_as_manual_with_no_address() -> None:
    plan = plan_fetch([ok(HELD_REQUEST, HELD.sha256, JULY_TO_JUNE)], EMPTY, (), NO_RECORDS)
    line = DocumentVersion(
        HELD.sha256,
        JUNE_2024,
        "20250211140116",
        (),
        "July to June FY2024 Wage Taxes",
        JUNE_2024.period,
        None,
        Via.MANUAL,
    )
    assert (plan.index_add, plan.rejections) == ((line,), ())
    assert plan.store == (StoreObject(HELD.sha256, pdf_key(HELD.sha256)),)
    assert f"- wage_industry:2024-06-30:none {HELD.sha256}\n" in plan.pull_request.body
    again = plan_fetch([ok(HELD_REQUEST, HELD.sha256)], ArchiveIndex((line,)), (), NO_RECORDS)
    assert (again.rejections, written(again)) == ((), ((), (), ()))


def test_held_bytes_of_another_sha_are_refused_whatever_their_page_prints() -> None:
    plan = plan_fetch([ok(HELD_REQUEST, Q1_SHA, JULY_TO_JUNE)], EMPTY, (), NO_RECORDS)
    assert plan.rejections == (Rejection(HELD_REQUEST, Refusal.HELD_SHA_DIFFERS),)
    assert written(plan) == ((), (), ())


def test_a_held_copy_still_has_to_print_its_period() -> None:
    other = TAX_CAPTIONS["wage_industry", "2021-12-31"]
    plan = plan_fetch([ok(HELD_REQUEST, HELD.sha256, other)], EMPTY, (), NO_RECORDS)
    assert plan.rejections == (Rejection(HELD_REQUEST, Refusal.PERIOD_MISMATCH),)


REASONS = [
    ([Fetched(Q1_REQUEST, 404, None, 0, None)], EMPTY, HttpFailure(404), "http_404"),
    ([ok(Q2_REQUEST, Q1_SHA)], ArchiveIndex((Q1,)), Refusal.CONTENT_ALIAS, "content_alias"),
    (
        [ok(Q1_REQUEST, Q1_SHA), ok(Q1_REPOST, NEW_Q1_SHA), ok(Q1_THIRD, Q1_SHA)],
        EMPTY,
        Refusal.SUPERSEDED_SHA_RELISTED,
        "superseded_sha_relisted",
    ),
    (
        [ok(Q1_EARLY, NEW_Q1_SHA)],
        ArchiveIndex((Q1,)),
        Refusal.LISTED_BEFORE_CURRENT,
        "listed_before_current",
    ),
    ([ok(Q1_REQUEST, Q1_SHA, Q2_COVER)], EMPTY, Refusal.PERIOD_MISMATCH, "period_mismatch"),
    ([ok(QSMR_REQUEST, Q1_SHA)], EMPTY, Refusal.PERIOD_UNSUPPORTED, "period_unsupported"),
    ([ok(HELD_REQUEST, Q1_SHA)], EMPTY, Refusal.HELD_SHA_DIFFERS, "held_sha_differs"),
    ([ok(Q1_REQUEST, Q1_SHA, "")], EMPTY, PeriodRefusal.UNREADABLE, "period_unreadable"),
]


@pytest.mark.parametrize(
    ("fetched", "index", "reason", "code"), [pytest.param(*case, id=case[3]) for case in REASONS]
)
def test_each_rejection_holds_its_typed_reason_and_the_body_prints_its_code(
    fetched: list[Fetched],
    index: ArchiveIndex,
    reason: HttpFailure | PeriodRefusal | Refusal,
    code: str,
) -> None:
    plan = plan_fetch(fetched, index, (), NO_RECORDS)
    (rejection,) = plan.rejections
    assert (type(rejection.reason), rejection.reason) == (type(reason), reason)
    request = rejection.request
    line = f"- {request.edition.id()} {request.url} {code}"
    assert listed(plan.pull_request.body, request.url) == [line]


def test_a_store_key_is_the_key_pdf_key_gives_its_sha() -> None:
    assert pdf_key(Q1_SHA) == f"pdf/7c/{Q1_SHA}.pdf"
    assert repr(pdf_key(Q1_SHA)) == f"StoreKey('pdf/7c/{Q1_SHA}.pdf')"


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(f"pdf/40/{Q1_SHA}.pdf", id="two_characters_that_are_not_the_sha_s_first_two"),
        pytest.param(f"pdf/7C/{Q1_SHA.upper()}.pdf", id="upper_case_hex"),
        pytest.param(f"pdf/7c/{Q1_SHA}", id="no_pdf_suffix"),
        pytest.param(f"ocr/7c/{Q1_SHA}.pdf", id="another_folder"),
        pytest.param(f"pdf/7c/{Q1_SHA[:-1]}.pdf", id="a_sha_of_63_characters"),
        pytest.param(f"pdf/7c/{Q1_SHA}.pdf\n", id="a_trailing_line_break"),
        pytest.param(Q1_SHA, id="the_sha_alone"),
    ],
)
def test_a_store_key_of_another_form_raises(text: str) -> None:
    with pytest.raises(ValueError, match="store key"):
        StoreKey(text)


def test_period_readers_hold_the_bib_reader() -> None:
    assert PERIOD_READERS["bib"] is bib_period


def bib_book(year: int) -> EditionKey:
    return EditionKey("bib", Period(date(year - 1, 7, 1), date(year, 6, 30)), Stage.ADOPTED)


def test_the_covers_are_the_14_books_with_words() -> None:
    assert sorted(COVERS) == [2009, 2010, *range(2016, 2028)]


@pytest.mark.parametrize(("year", "page1"), list(COVERS.items()), ids=lambda value: str(value)[:4])
def test_a_budget_in_brief_cover_gives_its_fiscal_year(year: int, page1: str) -> None:
    book = bib_book(year)
    assert bib_period(page1) == book.period
    assert confirm_period("bib", page1, book, ()) == book.period


@pytest.mark.parametrize(
    "page1",
    [
        pytest.param("FOR\nFISCAL YEAR 2026\nFISCAL YEAR 2027", id="two_covers"),
        pytest.param("Fiscal 2010 Operating Budget\nFiscal 2009 Adopted", id="two_contents_lines"),
        pytest.param("fiscal year 2027\nFISCAL 2026", id="the_two_forms_in_two_cases"),
    ],
)
def test_a_cover_with_two_fiscal_years_is_ambiguous(page1: str) -> None:
    assert bib_period(page1) is PeriodRefusal.AMBIGUOUS
    finding = confirm_period("bib", page1, bib_book(2027), ())
    assert finding_code(finding, bib_book(2027)) == "period_ambiguous"


@pytest.mark.parametrize(
    "page1",
    [
        pytest.param("", id="a_scan_s_page_1"),
        pytest.param("THE MAYOR'S\nOPERATING BUDGET\nIN BRIEF", id="no_year"),
        pytest.param("General Fund\nFISCAL YEARS 2025 - 2027", id="a_table_page_s_banner"),
        pytest.param("Budget in Brief for FY2027", id="a_listing_title_s_year"),
        pytest.param("SUBFISCAL YEAR 2027", id="a_longer_word_before_the_phrase"),
    ],
)
def test_a_cover_with_no_fiscal_year_is_unreadable(page1: str) -> None:
    assert bib_period(page1) is PeriodRefusal.UNREADABLE
    finding = confirm_period("bib", page1, bib_book(2027), ())
    assert finding_code(finding, bib_book(2027)) == "period_unreadable"


@pytest.mark.parametrize(
    ("printed", "sha", "listed"),
    [
        pytest.param(
            2026,
            Sha256("cd108e297a5fb149feb62679e07bc2ce016df6b2455fadb05a7945e484a713bf"),
            2027,
            id="the_fy2026_book_listed_as_fy2027",
        ),
        pytest.param(
            2027,
            Sha256("d04593e96bb2c09337ff7967db0a1a22ee5756424deecfdc9a4e1230ad457f32"),
            2026,
            id="the_fy2027_book_listed_as_fy2026",
        ),
    ],
)
def test_a_budget_in_brief_cover_of_another_fiscal_year_is_a_period_mismatch(
    printed: int, sha: Sha256, listed: int
) -> None:
    book = bib_book(listed)
    assert finding_code(confirm_period("bib", COVERS[printed], book, ()), book) == "period_mismatch"
    title = f"Mayor's Operating Budget in Brief for FY{listed} as Approved by Council"
    request = FetchRequest(
        book, f"{MEDIA}/20260715095721/fy{listed}.pdf", title, "20260715095721", "new"
    )
    plan = plan_fetch([ok(request, sha, COVERS[printed])], EMPTY, (), NO_RECORDS)
    assert plan.rejections == (Rejection(request, Refusal.PERIOD_MISMATCH),)
    assert written(plan) == ((), (), ())


def test_supplemental_period_reads_the_cover() -> None:
    assert list(SUPPLEMENTAL_COVERS) == [2003, 2004, 2005, 2010, 2015, *range(2020, 2026)]
    for year, page1 in SUPPLEMENTAL_COVERS.items():
        report, next_report = supplemental(year), supplemental(year + 1)
        assert confirm_period("supplemental", page1, report, ()) == report.period
        refused = confirm_period("supplemental", page1, next_report, ())
        assert finding_code(refused, next_report) == "period_mismatch"


def test_supplemental_period_reads_the_cover_in_any_capitals() -> None:
    report = supplemental(2015)
    page1 = SUPPLEMENTAL_COVERS[2015]
    for cover in (page1.upper(), page1.lower()):
        assert cover != page1
        assert confirm_period("supplemental", cover, report, ()) == report.period


@pytest.mark.parametrize(
    ("page1", "code"),
    [
        pytest.param("", "period_unreadable", id="a_scan_s_page_1"),
        pytest.param("Supplemental Report\nof\nRevenues", "period_unreadable", id="no_year"),
        pytest.param("Fiscal Year Ended June 30, 201 5", "period_unreadable", id="a_split_year"),
        pytest.param("Fiscal Year Ended May 31, 2015", "period_unreadable", id="another_day"),
        pytest.param(
            "Fiscal Year Ended June 30, 2015\nFiscal Year Ended June 30, 2014",
            "period_ambiguous",
            id="two_years",
        ),
    ],
)
def test_a_supplemental_cover_with_no_one_fiscal_year_is_refused(page1: str, code: str) -> None:
    report = supplemental(2015)
    assert finding_code(confirm_period("supplemental", page1, report, ()), report) == code

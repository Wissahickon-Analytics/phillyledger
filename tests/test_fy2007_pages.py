import re
from collections.abc import Iterable
from dataclasses import replace
from functools import cache

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.test_p1_pages import fixture_page, stem
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Reading
from checkedtables.lines import page_lines
from checkedtables.table import RowKey, Severity
from checkedtables.words import Document
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import Failed, Parsed, ParsedDocument, ParseResult
from datadesk.core.ocr import ocr_pages
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.records import Turn, records_for
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_cash import BALANCES, EXPENSE, LIFECYCLE, REVENUE
from datadesk.core.tables.qcmr_obligations import TABLE as O2
from datadesk.core.tables.qcmr_personal_services import TABLE as O3
from datadesk.core.tables.qcmr_positions import TABLE as P1
from phillyledger.manifest import BlockedEdition

SEPTEMBER = "qcmr:2006-09-30:none"
DECEMBER = "qcmr:2006-12-31:none"
MARCH = "qcmr:2007-03-31:none"
JUNE = "qcmr:2007-06-30:none"
FY2007 = (SEPTEMBER, DECEMBER, MARCH, JUNE)
PAGE_ONE = (REVENUE, EXPENSE, LIFECYCLE)
CASH = (*PAGE_ONE, BALANCES)
TABLES = (O2, O3, P1, *CASH)
PAGES = {
    SEPTEMBER: {O2: (21, 22), O3: tuple(range(23, 35)), P1: (39, 40), BALANCES: (70, 71)},
    DECEMBER: {O2: (25, 26), O3: tuple(range(27, 39)), P1: (46, 47), BALANCES: (86, 87)},
}
FY2007_BLOCKED = tuple(BlockedEdition(P1, edition) for edition in PAGES)
TABLE_PAGES = PAGES | {
    MARCH: {O2: (22, 23), O3: tuple(range(24, 36)), P1: (42, 43), BALANCES: (71, 72)},
    JUNE: {O2: (23, 24), O3: tuple(range(25, 37)), P1: (43, 44), BALANCES: (71, 72)},
}
MOST = {SEPTEMBER: Turn.QUARTER, DECEMBER: Turn.QUARTER, MARCH: Turn.NONE, JUNE: Turn.NONE}
OTHER_TURNS = {
    (MARCH, 24): Turn.QUARTER,
    (MARCH, 31): Turn.QUARTER,
    (MARCH, 34): Turn.QUARTER,
    (MARCH, 71): Turn.HALF,
    (JUNE, 35): Turn.QUARTER,
    (JUNE, 36): Turn.QUARTER,
}
WORD_FIXTURES = {
    stem(edition, page)
    for edition, tables in TABLE_PAGES.items()
    for pages in tables.values()
    for page in pages
}
TITLES = {
    O2: (
        "TABLE O-2",
        "QUARTERLY CITY MANAGER'S REPORT",
        "DEPARTMENTAL OBLIGATIONS SUMMARY",
        "GENERAL FUND",
    ),
    O3: (
        "TABLE O-3",
        "QUARTERLY CITY MANAGERS REPORT",
        "PERSONAL SERVICES SUMMARY",
        "GENERAL FUND",
    ),
    P1: (
        "TABLE P-1",
        "QUARTERLY CITY MANAGERS REPORT",
        "DEPARTMENTAL FULL TIME POSITIONS SUMMARY",
        "ALL FUNDS",
    ),
}
P1_OF_2006 = (*TITLES[P1][:-1], "GENERAL FUND")
OCR_READS_THE_BAND_AS = {
    (SEPTEMBER, 39): "TABLE P - 1",
    (DECEMBER, 47): "TABLE P 1",
    (MARCH, 23): "TABLE 0-2",
    (MARCH, 24): "TABLE 0-3",
    (MARCH, 27): "TABLE 0.3",
    (MARCH, 28): "TABLE 0-3",
    (MARCH, 31): "TABLE 0-3",
    (MARCH, 33): "TABLE 0-3",
    (JUNE, 23): "TABLE 0-2",
    (JUNE, 24): "TABLE 0-2",
    (JUNE, 26): "TABLE \u062f\u0647",
    (JUNE, 29): "TABLE 0-3",
    (JUNE, 31): "TABLE 0.3",
    (JUNE, 32): "TABLE 0-3",
    (JUNE, 36): "TABLE 0.3",
}
ENDING = {
    SEPTEMBER: "SEPTEMBER 30, 2006",
    DECEMBER: "DECEMBER 31, 2006",
    MARCH: "MARCH 31, 2007",
    JUNE: "JUNE 30, 2007",
}
OCR_READS_THE_COMMA_AS_A_POINT = {(JUNE, 24), (JUNE, 32)}
CUTOFFS = {
    SEPTEMBER: "Actuals through September 30",
    DECEMBER: "Actuals through December 31",
    MARCH: "Actuals through March 31",
    JUNE: "Actuals through May 31",
}
ERAS = {
    O2: "nine",
    O3: "in_year",
    REVENUE: "legacy",
    EXPENSE: "with_mergers",
    LIFECYCLE: "with_year",
    BALANCES: "fund_balances",
}
ERAS_OF_2007 = {**ERAS, P1: "p1_ten_columns"}


def document(edition: str, table: str) -> Document:
    numbers = TABLE_PAGES[edition][BALANCES if table in CASH else table]
    pages = tuple(fixture_page(stem(edition, number)) for number in numbers)
    return Document(versions()[edition].sha256, pages)


def parse(table: str, doc: Document) -> ParseResult:
    return entry(table).parse(doc, parse_context(ParseJob(doc.sha256, table, ()), repo()))


@cache
def parsed(edition: str, table: str) -> ParseResult:
    return parse(table, document(edition, table))


def read_as_the_run_does(edition: str, table: str) -> ParsedDocument:
    job = ParseJob(versions()[edition].sha256, table, ())
    return run_parse_job(job, document(edition, table), parse_context(job, repo()))


@cache
def checked_fy2007() -> tuple[CheckedEdition, ...]:
    documents = [read_as_the_run_does(edition, table) for edition in FY2007 for table in TABLES]
    every = check_all(documents, repo())
    return tuple(each for each in every if each.version.edition.id() in FY2007)


def without(doc: Document, *texts: str) -> Document:
    pages = tuple(
        replace(page, words=tuple(word for word in page.words if word.text not in texts))
        for page in doc.pages
    )
    return replace(doc, pages=pages)


def printed_lines(edition: str, number: int) -> list[str]:
    return [line.text for line in page_lines(fixture_page(stem(edition, number))).lines]


def upright(edition: str, numbers: Iterable[int]) -> list[tuple[int, Turn]]:
    return [(number, OTHER_TURNS.get((edition, number), MOST[edition])) for number in numbers]


def test_fy2007_records_declare_their_pages() -> None:
    editions = {versions()[edition].sha256: edition for edition in FY2007}
    declared = {
        (editions[record.doc_sha256], record.table): [
            (number, record.turn_of(number)) for number in range(record.first, record.last + 1)
        ]
        for file in repo().records.files
        for record in file.table_pages
        if record.doc_sha256 in editions
    }
    runs = {
        edition: tables | dict.fromkeys(PAGE_ONE, tables[BALANCES][:1])
        for edition, tables in TABLE_PAGES.items()
    }
    assert declared == {
        (edition, table): upright(edition, numbers)
        for edition, tables in runs.items()
        for table, numbers in tables.items()
    }


@pytest.mark.parametrize("edition", FY2007)
def test_each_fy2007_page_has_one_ocr_job(edition: str) -> None:
    version = versions()[edition]
    pages = ocr_pages(records_for(repo().records, version.sha256, version.edition.period))
    numbers = sorted(number for own in TABLE_PAGES[edition].values() for number in own)
    assert len(numbers) == 18
    assert [(page.number, page.turn) for page in pages] == upright(edition, numbers)
    assert {page.doc_sha256 for page in pages} == {version.sha256}


def test_fy2007_pages_print_their_titles() -> None:
    for edition in FY2007:
        titles = {**TITLES, P1: P1_OF_2006} if edition in PAGES else TITLES
        for table, (band, *lines) in titles.items():
            for number in TABLE_PAGES[edition][table]:
                at = (edition, number)
                ending = ENDING[edition]
                if at in OCR_READS_THE_COMMA_AS_A_POINT:
                    ending = ending.replace(",", ".")
                assert printed_lines(edition, number)[:5] == [
                    OCR_READS_THE_BAND_AS.get(at, band),
                    *lines,
                    f"FOR THE PERIOD ENDING {ending}",
                ], at
        one, two = TABLE_PAGES[edition][BALANCES]
        assert printed_lines(edition, one)[:3] == [
            "CASH FLOW PROJECTIONS OFFICE OF THE DIRECTOR OF FINANCE",
            "EQUITY IN CON CASH GENERAL FUND 2007",
            CUTOFFS[edition],
        ]
        assert printed_lines(edition, two)[:3] == [
            "OFFICE OF THE DIRECTOR OF FINANCE",
            "CASHFLOW PROJECTIONS",
            "Consolidated Cash-All Funds-FY2007",
        ]


@pytest.mark.parametrize("edition", FY2007)
def test_fy2007_eras_are_chosen_by_captions(edition: str) -> None:
    eras = ERAS if edition in PAGES else ERAS_OF_2007
    for table, era in eras.items():
        result = parsed(edition, table)
        assert isinstance(result, Parsed), (table, result)
        assert [built.era for built in result.tables] == [era], table
    # A page without its captions takes the era of what it still prints, or none, whatever its date.
    # "July" is the one word of the balances' signature that finding their page does not need.
    # It leaves the second cash page, which prints the balances, and the first page stays whole.
    damaged = {
        O2: (("TO", "DATE"), "era_out_of_range", "era year_end covers 2011-04-01 to now"),
        O3: (("TO", "DATE"), "era_out_of_range", "era year_end covers 2011-04-01 to now"),
        REVENUE: (("(Over)",), "era_out_of_range", "era middle covers 2010-07-01 to 2016-06-30"),
        EXPENSE: (("Mergers",), "era_not_found", "the header prints no era's whole signature"),
        LIFECYCLE: (("Mergers",), "lane_unclaimed", "no column's caption is over"),
        BALANCES: (("July",), "era_not_found", "the header prints no era's whole signature"),
        P1: (("(OVER)",), "era_not_found", "the header prints no era's whole signature"),
    }
    for table in eras:
        captions, code, told = damaged[table]
        whole = document(edition, table)
        doc = without(whole, *captions)
        if table == BALANCES:
            doc = replace(doc, pages=(whole.pages[0], doc.pages[1]))
        result = parse(table, doc)
        assert isinstance(result, Failed), table
        assert {(f.severity, f.code) for f in result.findings} == {(Severity.BLOCK, code)}, table
        assert all(f.message.startswith(told) for f in result.findings), table


@pytest.mark.parametrize("edition", PAGES)
def test_p1_of_2006_matches_no_era(edition: str) -> None:
    result = parsed(edition, P1)
    assert isinstance(result, Failed)
    assert [(f.severity, f.code) for f in result.findings] == [(Severity.BLOCK, "no_grid_page")]


@pytest.mark.parametrize("edition", PAGES)
@pytest.mark.parametrize(
    ("printed", "told"),
    [
        ("2007", []),
        ("FY2007", []),
        ("2008", ["the title prints FY [2008]"]),
        ("FY2008", ["the title prints FY [2008]"]),
        (None, ["the title prints FY []"]),
    ],
)
def test_cash_title_year_reads_both_forms(
    edition: str, printed: str | None, told: list[str]
) -> None:
    doc = document(edition, REVENUE)
    one, two = doc.pages
    (year,) = (w for line in page_lines(one).lines[:3] for w in line.words if w.text == "2007")
    words = tuple(
        word if word is not year else replace(year, text=printed)
        for word in one.words
        if word is not year or printed is not None
    )
    titled = replace(doc, pages=(replace(one, words=words), two))
    for table in PAGE_ONE:
        result = parse(table, titled)
        assert isinstance(result, Parsed), table
        found = [f for f in result.findings if f.code == "heading_mismatch"]
        assert [(f.severity, f.message) for f in found] == [
            (Severity.BLOCK, message) for message in told
        ], table


def prior_actuals(edition: str) -> dict[RowKey, Amount]:
    result = parsed(edition, O2)
    assert isinstance(result, Parsed), result
    (table,) = result.tables
    at = [column.name for column in table.columns].index("prior_actual")
    return {
        row.key: cell for row in table.rows for cell in (row.cells[at],) if isinstance(cell, Amount)
    }


def test_june_2007_prints_the_o2_actuals_of_fy2006_under_a_year_that_ocr_reads_as_letters() -> None:
    captions = [
        re.findall(r"FY \S+", line)
        for number in TABLE_PAGES[JUNE][O2]
        for line in printed_lines(JUNE, number)
        if line.startswith("DEPARTMENT ")
    ]
    assert captions == [["FY os"], ["FY as"]]
    march, june = prior_actuals(MARCH), prior_actuals(JUNE)
    assert (len(march), march.keys()) == (102, june.keys())
    apart = {key for key in march if march[key].printed != june[key].printed}
    assert {str(key): june[key].reading for key in apart} == {
        "dept=phl_finance_indemnities": Reading.PANEL_UNCERTAIN
    }


def other_funds_at_april(edition: str) -> Amount:
    (table,) = read_as_the_run_does(edition, BALANCES).tables
    at = [column.name for column in table.columns].index("m10")
    (cell,) = (
        row.cells[at] for row in table.rows if str(row.key) == "grid=balances|line=other_funds"
    )
    assert isinstance(cell, Amount)
    return cell


def test_the_owner_reads_the_speck_of_march_2007_as_no_minus() -> None:  # QCASH-Q53, decision 69
    cell = other_funds_at_april(MARCH)
    assert (str(cell.printed), cell.text, cell.reading) == ("11.0", "-11.0", Reading.CORRECTED)
    others = [other_funds_at_april(edition) for edition in (DECEMBER, JUNE)]
    assert [(str(each.printed), each.reading) for each in others] == [("11.0", Reading.DIRECT)] * 2


def test_every_gate_of_fy2007_passes_but_the_two_of_table_p1_of_2006() -> None:
    gates = {(each.dataset, each.version.edition.id()): each.gate for each in checked_fy2007()}
    assert len(gates) == 16
    held = [BlockedEdition(*at) for at, gate in gates.items() if not gate.passed]
    assert tuple(held) == FY2007_BLOCKED
    assert [f for gate in gates.values() if gate.passed for f in gate.findings] == []

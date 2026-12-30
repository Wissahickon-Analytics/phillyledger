from collections.abc import Mapping
from csv import DictReader
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.tax_reports import (
    FY2016,
    FY2017,
    FY2020,
    ONE_YEAR,
    REPORTS,
    TITLES,
    TWO_YEARS,
    Report,
    checked,
    checked_as,
    document,
    parsed_as,
    table,
)
from tests.test_registry_data import REPO

from checkedtables.table import RowKey, RowKind, Severity
from checkedtables.words import Document, Page
from datadesk.core.context import Failed, Parsed
from datadesk.core.release.plan import edition_rows
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.vocab import ALL, How

HALF = ("accounts", "net_income", "gross_receipts", "total")
THREE = ("entities", "local_tax", "share")
ELEVEN = (
    *THREE,
    "local_tax_prior1",
    "local_tax_prior2",
    "local_tax_prior3",
    "pct_current",
    "pct_prior1",
    "pct_prior2",
    "annualized",
    "change",
)
COLUMNS = {
    TWO_YEARS: (*HALF, *(f"{name}_prior" for name in HALF)),
    ONE_YEAR: HALF,
    FY2016: THREE,
    FY2017: ELEVEN,
    FY2020: ELEVEN,
}

PUBLISHING = "sector=information|sub_sector=publishing"


def ids(value: object) -> str | None:
    return value.stem() if isinstance(value, Report) else None


def labeled(report: Report) -> list[dict[str, str]]:
    path = REPO / f"docs/evidence/labeled/{report.series}.tsv"
    with path.open(encoding="utf-8", newline="") as file:
        page = str(report.page)
        return [
            line
            for line in DictReader(file, delimiter="\t")
            if (line["edition"], line["page"]) == (report.edition(), page)
        ]


def released(report: Report) -> dict[tuple[str, str], ReleaseRow]:
    spec = repo().catalog.dataset(report.series)
    rows = edition_rows(checked(report), spec, ())
    return {(row.row_key, row.column): row for row in rows}


@pytest.mark.parametrize("report", REPORTS, ids=ids)
def test_each_fixture_page_cuts_the_cells_of_its_labeled_file(report: Report) -> None:
    captions, years, *lines = labeled(report)
    built, rows = table(report), released(report)
    assert built.id == report.table
    printed = [column for column in built.columns if column.printed]
    assert tuple(column.name for column in printed) == COLUMNS[report]
    first = str(built.rows[0].key)
    for place, column in enumerate(printed, 1):
        assert captions[str(place)].endswith(column.caption), column
        assert int(years[str(place)]) == rows[first, column.name].value_year, column
    assert [line["row_label"] for line in lines] == [row.label.printed for row in built.rows]
    for line, row in zip(lines, built.rows, strict=True):
        for place, column in enumerate(printed, 1):
            cell = rows[str(row.key), column.name]
            assert (cell.printed or "").removeprefix("$").strip() == line[str(place)], cell


@pytest.mark.parametrize("report", REPORTS, ids=ids)
def test_each_fixture_page_passes_its_sums_with_no_finding(report: Report) -> None:
    edition = checked(report)
    (document,) = edition.parsed
    assert isinstance(document.result, Parsed)
    assert document.result.findings == ()
    assert edition.gate.passed, edition.gate
    assert edition.gate.covered == ()


def test_the_two_lines_other_services_take_two_keys() -> None:
    lines = [row for row in table(TWO_YEARS).rows if row.label.text == "Other Services"]
    within = RowKey.of(sector="professional_services", sub_sector="other_services")
    assert [(row.key, row.kind, row.parent) for row in lines] == [
        (within, RowKind.BREAKDOWN, RowKey.of(sector="professional_services")),
        (RowKey.of(sector="other_services"), RowKind.ITEM, RowKey.of(line="total")),
    ]


def places(report: Report, *texts: str) -> list[int]:
    words = document(report).pages[0].words
    runs = (words[at : at + len(texts)] for at in range(len(words)))
    return [at for at, run in enumerate(runs) if tuple(word.text for word in run) == texts]


def page_with(report: Report, changes: Mapping[int, str]) -> Page:
    """Return a report's page with the words at `changes` printed otherwise, or gone where ""."""
    (page,) = document(report).pages
    words = tuple(
        replace(word, text=changes.get(at, word.text))
        for at, word in enumerate(page.words)
        if changes.get(at) != ""
    )
    return replace(page, words=words)


def with_text(report: Report, changes: Mapping[int, str]) -> Document:
    return replace(document(report), pages=(page_with(report, changes),))


def page_twice(report: Report) -> Document:
    (page,) = document(report).pages
    words = tuple(replace(word, ref=replace(word.ref, page=page.number + 1)) for word in page.words)
    again = replace(page, number=page.number + 1, words=words)
    return replace(document(report), pages=(page, again))


@pytest.mark.parametrize(
    ("report", "years", "messages"),
    [
        (TWO_YEARS, "2020-2022", ["no page names 2020 of the title"]),
        (TWO_YEARS, "2022", ["the page names 2021, and the title is {title!r}"]),
        (FY2016, "2016-2017", ["no page names 2017 of the title"]),
        (
            FY2016,
            "2017",
            ["no page names 2017 of the title", "the page names 2016, and the title is {title!r}"],
        ),
    ],
    ids=ids,
)
def test_a_file_whose_pages_and_title_name_other_years_blocks(
    report: Report, years: str, messages: list[str]
) -> None:
    result = parsed_as(report, document(report), years).result
    assert isinstance(result, Failed)
    title = TITLES[report.series].format(years)
    assert [(found.severity, found.code, found.message) for found in result.findings] == [
        (Severity.BLOCK, "page_years", message.format(title=title)) for message in messages
    ]


def test_a_year_printed_on_two_pages_and_a_page_of_no_year_block() -> None:
    twice = parsed_as(FY2016, page_twice(FY2016), "2016").result
    (title,) = places(FY2016, "Fiscal", "Year", "2016")
    none = parsed_as(FY2016, with_text(FY2016, {title: "Calendar"}), "2016").result
    found = [
        [(each.severity, each.code, each.message, each.page) for each in result.findings]
        for result in (twice, none)
        if isinstance(result, Failed)
    ]
    assert found == [
        [(Severity.BLOCK, "page_years", "the pages name 2016 2 times", None)],
        [
            (Severity.BLOCK, "page_years", "no page names 2016 of the title", None),
            (Severity.BLOCK, "page_years", "the page names no year", 1),
        ],
    ]


def test_a_page_whose_columns_are_of_other_years_blocks() -> None:
    (left,), (right,) = (places(TWO_YEARS, "Period:", f"12/31/{year}") for year in ("2022", "2021"))
    (tax,) = places(FY2017, "FY", "16", "Tax")
    pages = (
        (TWO_YEARS, {left + 1: "12/31/2021", right + 1: "12/31/2022"}),
        (FY2017, {tax + 1: "13"}),
    )
    for report, changes in pages:
        result = parsed_as(report, with_text(report, changes), report.years).result
        assert isinstance(result, Parsed)
        assert [(found.severity, found.code) for found in result.findings] == [
            (Severity.BLOCK, "heading_mismatch")
        ], report


@pytest.mark.parametrize(
    ("report", "printed", "changed", "failures"),
    [
        (
            TWO_YEARS,
            "3,191,807",
            "3,191,817",
            {
                ("parts_add_up", "sector=information", "net_income"),
                ("taxes_add_to_total", PUBLISHING, "total"),
            },
        ),
        (
            TWO_YEARS,
            "13,450,766",
            "13,451,766",
            {
                ("sectors_add_up", "line=total", "gross_receipts_prior"),
                ("taxes_add_to_total_prior", "sector=wholesale_trade", "total_prior"),
            },
        ),
        (
            TWO_YEARS,
            "1,579",
            "1,578",
            {("sectors_add_up_accounts", "line=total", "accounts")},
        ),
        (
            ONE_YEAR,
            "112",
            "113",
            {("parts_add_up_accounts", "sector=information", "accounts")},
        ),
        (
            FY2016,
            "4,273,710",
            "4,273,810",
            {("lines_add_up", "sector=retail", "local_tax")},
        ),
        (
            FY2017,
            "24,290,939",
            "24,290,839",
            {
                ("lines_add_up", "line=subtotal", "local_tax_prior1"),
                ("change", "sector=wholesale", "change"),
            },
        ),
        (
            FY2020,
            "41,000,000",
            "41,000,100",
            {
                ("lines_add_up", "line=total", "local_tax_prior1"),
                ("change", "line=motor_vehicle_sales_tax", "change"),
            },
        ),
    ],
    ids=ids,
)
def test_a_changed_cell_fails_each_sum_it_stands_in(
    report: Report, printed: str, changed: str, failures: set[tuple[str, str, str]]
) -> None:
    (at,) = places(report, printed)
    gate = checked_as(report, with_text(report, {at: changed})).gate
    keys = [result.key for result in gate.blocking]
    assert {(key.check_id, str(key.row), key.column) for key in keys} == failures
    assert gate.findings == ()


def test_a_page_that_loses_a_count_blocks() -> None:
    (at,) = places(FY2017, "811")
    result = parsed_as(FY2017, with_text(FY2017, {at: ""}), FY2017.years).result
    assert isinstance(result, Parsed)
    assert [(found.severity, found.code) for found in result.findings] == [
        (Severity.BLOCK, "blank_cell")
    ]


def test_the_measures_of_a_page_are_of_its_own_years() -> None:
    rows = {report: released(report) for report in (TWO_YEARS, ONE_YEAR, FY2020)}
    year = date(2018, 1, 1), date(2018, 12, 31)
    accounts = rows[ONE_YEAR]["line=total", "accounts"]
    assert (accounts.period_start, accounts.period_end) == year
    assert (accounts.kind, accounts.quantity, accounts.unit) == ("actual", "accounts", "accounts")
    total = rows[TWO_YEARS]["line=total", "total_prior"]
    assert (total.value, total.value_year, total.unit) == (Decimal(568_863_158), 2021, "USD")
    assert total.dims == f"tax_base={ALL}"
    famis = rows[FY2020]["line=famis", "local_tax_prior1"]
    assert (famis.value, famis.row_kind) == (Decimal(345_053_859), RowKind.MEMO)
    assert (famis.period_start, famis.period_end) == (date(2018, 7, 1), date(2019, 6, 30))
    hows = {column: rows[FY2020]["line=total", column].how for column in ELEVEN[6:]}
    assert hows == {
        "pct_current": How.PERCENT_CHANGE,
        "pct_prior1": How.PERCENT_CHANGE,
        "pct_prior2": How.PERCENT_CHANGE,
        "annualized": How.ANNUAL_GROWTH,
        "change": How.DIFFERENCE,
    }

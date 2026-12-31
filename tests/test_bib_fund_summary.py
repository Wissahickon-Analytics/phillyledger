from collections.abc import Callable
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.bib_statements import (
    SUMMARY,
    SUMMARY_FIXTURES,
    VALUES,
    checked,
    codes_of,
    edition,
    evidence,
    lines_of,
    parsed,
    statement_page,
    tables_of,
)

from checkedtables.cells import Amount, Blank, Dash, NotApplicable, Text
from checkedtables.checks.engine import Outcome, run_checks
from checkedtables.kinds import DashMeaning
from checkedtables.table import Table
from checkedtables.words import Page
from datadesk.core.context import Parsed
from datadesk.core.measures import Basis
from datadesk.core.release.plan import edition_rows
from datadesk.core.tables.bib_fund_summary import checks_for

GENERAL = "phl_fund_general"
HEADINGS = ("section=revenues", "section=obligations")
OPENING, ADJUSTED, CLOSING = (
    "line=fund_balance_prior_june_30",
    "line=adjusted_fund_balance_prior_june_30",
    "line=fund_balance_june_30",
)


def table(year: int, *pages: Page) -> Table:
    book = checked(
        parsed(SUMMARY, year, *(pages or (statement_page(year, SUMMARY_FIXTURES[year]),)))
    )
    (only,) = tables_of(book, SUMMARY)
    return only


def text(cell: object) -> str:
    match cell:
        case Blank():
            return ""
        case Amount() | Dash() | NotApplicable() | Text():
            return cell.text
        case _:
            raise AssertionError(cell)


def keys(of: Table) -> list[str]:
    return [str(row.key).removeprefix("line=") for row in lines_of(of)]


def word_changed(page: Page, old: str, new: str, nth: int = 0) -> Page:
    at = [index for index, word in enumerate(page.words) if word.text == old][nth]
    words = list(page.words)
    words[at] = replace(words[at], text=new)
    return replace(page, words=tuple(words))


def test_the_general_fund_of_fy2018_is_read_as_the_page_prints_it() -> None:
    of = table(2018)
    assert (str(of.id), {row.page for row in of.rows}) == (f"{SUMMARY}|fund={GENERAL}", {21})
    labeled = evidence("labeled/bib_fund_summary.tsv")
    assert {(line["edition"], line["page"], line["fund"]) for line in labeled} == {
        (edition(2018), "21", "General 010")
    }
    assert [(row.label.line_no, row.label.text, *map(text, row.cells)) for row in lines_of(of)] == [
        tuple(line[field] for field in ("line_no", "label", "schedule", *VALUES))
        for line in labeled
    ]
    assert [column.caption for column in of.columns] == [
        "SUPP. SCHED. NO.",
        "FY 2016 ACTUAL",
        "FISCAL 2017 ORIGINAL BUDGET",
        "FISCAL 2017 CURRENT ESTIMATE",
        "FY 2018 BUDGET",
        "OVER / (UNDER) FY 2017 ``",
        "OVER / (UNDER) FY 2017 %",
    ]


# BIB-Q38, BIB-Q39, BIB-Q41: the lines that some books print and others do not.
@pytest.mark.parametrize(
    ("year", "fund", "lines", "changing"),
    [
        (
            2009,
            "all",
            32,
            "subtotal_before_other_funds personal_services_pensions capital_budget_financing "
            "subtotal_before_payments_to_other_funds "
            "funding_for_future_obligations residual_equity_transfer",
        ),
        (
            2017,
            "all",
            30,
            "subtotal_before_other_funds personal_services_pensions "
            "personal_services_pensions_sales_tax "
            "subtotal_before_payments_to_other_funds",
        ),
        (
            2018,
            GENERAL,
            29,
            "personal_services_pensions personal_services_pensions_sales_tax "
            "advances_federal_grants",
        ),
        (
            2024,
            GENERAL,
            29,
            "personal_services_pensions personal_services_pensions_sales_tax "
            "advances_labor_reserve",
        ),
        (
            2027,
            GENERAL,
            30,
            "personal_services_pension_obligations personal_services_pension_obligation_bonds "
            "personal_services_pensions_sales_tax advances_labor_reserve",
        ),
    ],
)
def test_each_line_set_gives_its_keys(year: int, fund: str, lines: int, changing: str) -> None:
    of = table(year)
    always = set(keys(table(2009))) & set(keys(table(2018))) & set(keys(table(2027)))
    assert (of.id.instance, len(keys(of)), len(set(keys(of)))) == ((("fund", fund),), lines, lines)
    assert [key for key in keys(of) if key not in always] == changing.split()


def test_a_dash_is_zero_in_either_spelling_and_keeps_its_print() -> None:
    (line,) = [row for row in lines_of(table(2025)) if row.label.line_no == "26"]
    assert [text(cell) for cell in line.cells[1:]] == ["-", "-", "-", "-", "--", "n/a"]
    assert {cell.meaning for cell in line.cells if isinstance(cell, Dash)} == {DashMeaning.ZERO}


def test_a_caption_that_no_note_explains_blocks() -> None:
    page = statement_page(2018, 21)
    noted = parsed(SUMMARY, 2018, page)
    (note,) = [
        each.id
        for file in repo().records.files
        for each in file.notes
        if each.page == 21 and each.table == SUMMARY
    ]
    assert isinstance(noted.result, Parsed)
    assert (codes_of(noted), noted.result.used) == ([], {note})
    bare = parsed(SUMMARY, 2018, page, change=lambda ctx: replace(ctx, notes=()))
    assert codes_of(bare) == ["heading_mismatch"]
    dated = parsed(SUMMARY, 2018, word_changed(page, "2016", "2015", nth=-1))
    assert codes_of(dated) == ["heading_mismatch"]


@pytest.mark.parametrize(
    ("change", "code"),
    [
        (lambda page: word_changed(page, "010", "020"), "fund_banner_conflict"),
        (lambda page: word_changed(page, "General", "Generic"), "unknown_fund"),
        (lambda page: word_changed(page, "TABLE", "TABLES"), "unknown_fund"),
    ],
)
def test_a_banner_that_names_no_one_fund_blocks(change: Callable[[Page], Page], code: str) -> None:
    assert codes_of(parsed(SUMMARY, 2018, change(statement_page(2018, 21)))) == [code]


def test_a_second_statement_of_a_fund_blocks() -> None:
    page = statement_page(2018, 21)
    again = replace(
        page,
        number=22,
        words=tuple(replace(word, ref=replace(word.ref, page=22)) for word in page.words),
    )
    assert codes_of(parsed(SUMMARY, 2018, page, again)) == ["several_runs"]


@pytest.mark.parametrize("year", SUMMARY_FIXTURES)
def test_each_amount_is_held_by_a_sum(year: int) -> None:
    of = table(year)
    period = checked(parsed(SUMMARY, year, statement_page(year, SUMMARY_FIXTURES[year]))).version
    checks = checks_for("", period.edition.period)
    results = run_checks((of,), (checks,)).results
    assert {result.outcome for result in results} <= {Outcome.PASS}
    unheld = []
    for at, row in enumerate(of.rows):
        for place, cell in enumerate(row.cells):
            if not isinstance(cell, Amount) or of.columns[place].name == "percent":
                continue
            cells = list(row.cells)
            cells[place] = replace(cell, printed=cell.printed + 1)
            rows = (*of.rows[:at], replace(row, cells=tuple(cells)), *of.rows[at + 1 :])
            again = run_checks((replace(of, rows=rows),), (checks,)).results
            failed = {each.key.check_id for each in again if each.outcome is Outcome.FAIL}
            if not failed or failed == {"increase"}:
                unheld.append((str(row.key), of.columns[place].name))
    assert unheld == []


def test_a_balance_is_a_level_and_every_other_line_a_flow() -> None:
    book = checked(parsed(SUMMARY, 2018, statement_page(2018, 21)))
    rows = edition_rows(book, repo().catalog.dataset("bib_fund_statements"), ())
    dated = {(row.row_key, row.column): (row.basis, row.period_end) for row in rows}
    assert {column for _, column in dated} == set(VALUES)
    ends = dict(zip(VALUES, (2016, 2017, 2017, 2018, 2018, 2018), strict=True))
    for (key, column), (basis, end) in dated.items():
        back = {OPENING: 1, ADJUSTED: 1}.get(key, 0)
        level = key in (OPENING, ADJUSTED, CLOSING)
        assert (basis, end) == (
            Basis.POINT if level else Basis.FLOW,
            date(ends[column] - back, 6, 30),
        ), (key, column)


def test_the_statement_prints_thousands_of_dollars() -> None:
    book = checked(parsed(SUMMARY, 2018, statement_page(2018, 21)))
    rows = edition_rows(book, repo().catalog.dataset("bib_fund_statements"), ())
    taxes = {row.column: (row.value, row.unit) for row in rows if row.row_key == "line=taxes"}
    assert taxes == {
        "actual": (Decimal(2_966_648_000), "USD"),
        "original_budget": (Decimal(3_071_895_000), "USD"),
        "current_estimate": (Decimal(3_048_694_000), "USD"),
        "budget": (Decimal(3_298_332_000), "USD"),
        "increase": (Decimal(249_638_000), "USD"),
        "percent": (Decimal("8.2"), "percent"),
    }

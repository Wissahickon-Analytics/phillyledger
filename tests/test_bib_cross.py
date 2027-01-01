from collections import Counter
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import replace

import pytest
from packages.checkedtables.tests.built import BLANK, key, n, row, table
from packages.datadesk.tests.core.editions import checked_of, repo
from tests.bib_statements import (
    DATASET,
    SCHEDULE,
    SUMMARY,
    VALUES,
    every_book,
    evidence,
    lines_of,
    parsed,
    statement_page,
)

from checkedtables.cells import Cell
from checkedtables.checks.engine import CheckReport, Outcome, Result, run_checks
from checkedtables.table import RowKind, Table, TableId
from datadesk.core.checks.run import CheckedEdition, cross_checks_for
from datadesk.core.release.plan import edition_rows
from datadesk.core.release.proof import Proof
from datadesk.core.tables.bib_cross import cross_checks

FEEDS, FUNDS = "schedule_feeds_summary", "funds_sum_to_all_funds"
MONEY = VALUES[:-1]
GENERAL, GRANTS = "phl_fund_general", "phl_fund_grants_revenue"
LABOR, MISC = "advances_labor_reserve", "advances_misc_payments"


def summary_id(fund: str) -> TableId:
    return TableId(SUMMARY, (("fund", fund),))


def schedule_id(fund: str, category: str) -> TableId:
    return TableId(SCHEDULE, (("fund", fund), ("category", category)))


def statement(fund: str, **lines: str | Cell) -> Table:
    heading = row("obligations", kind=RowKind.HEADING)
    printed = (row(name, *six(cell)) for name, cell in lines.items())
    return table(heading, *printed, columns=VALUES, table_id=summary_id(fund))


def schedule(fund: str, category: str, total: str) -> Table:
    source = row("source", *six(total), parent=key("total"))
    whole = row("total", *six(total), kind=RowKind.TOTAL, parent=None)
    return table(source, whole, columns=VALUES, table_id=schedule_id(fund, category))


def six(cell: str | Cell) -> tuple[Cell, ...]:
    return (n(cell) if isinstance(cell, str) else cell,) * len(VALUES)


# The two advances lines of FY2024 as pages 19, 46, 55 and 77 budget them. The General Fund and all
# funds print both, and every other fund prints the second alone (BIB-Q41).
FY2024 = (
    statement("all", taxes="110", **{LABOR: "13360", MISC: "1074000"}),
    statement(GENERAL, taxes="100", **{LABOR: "13360", MISC: "54000"}),
    statement(GRANTS, taxes=BLANK, **{MISC: "1000000"}),
    statement("phl_fund_community_development", taxes="10", **{MISC: "20000"}),
    schedule(GENERAL, "taxes", "100"),
)


def report(tables: Sequence[Table]) -> CheckReport:
    return run_checks(tables, (cross_checks(tables),))


def outcomes(results: Iterable[Result]) -> dict[tuple[str, str, str], tuple[Outcome, int]]:
    return {
        (each.key.check_id, str(each.key.row), str(each.key.column)): (
            each.outcome,
            int(each.residual or 0),
        )
        for each in results
    }


def without(of: Table, name: str) -> Table:
    left = (each for each in of.rows if each.key != key(name))
    return replace(of, rows=tuple(replace(each, parent=None) for each in left))


def unevaluated(tables: Sequence[Table]) -> set[tuple[str, str]]:
    findings = report(tables).findings
    assert {each.code for each in findings} <= {"check_not_evaluated"}
    subjects = (each.subject.split(":") for each in findings)
    return {(table, check) for _, table, check in subjects}


def test_cross_checks_follow_keys() -> None:
    lines = [f"line={name}" for name in ("taxes", LABOR, MISC)]
    assert report(FY2024).findings == ()
    assert outcomes(report(FY2024).results) == {
        **{(FEEDS, "line=taxes", column): (Outcome.PASS, 0) for column in MONEY},
        **{(FUNDS, line, column): (Outcome.PASS, 0) for line in lines for column in MONEY},
    }
    total, general, _, development, taxes = FY2024
    other = statement(GRANTS, taxes=BLANK, **{MISC: "7"})
    assert cross_checks((total, general, other, development, taxes)) == cross_checks(FY2024)


def test_an_amount_moved_between_the_advances_lines_of_fy2024_fails_both() -> None:
    moved = statement("all", taxes="110", **{LABOR: "14360", MISC: "1073000"})
    failed = outcomes(report((moved, *FY2024[1:])).failures())
    assert failed == {
        **{(FUNDS, f"line={LABOR}", column): (Outcome.FAIL, 1000) for column in MONEY},
        **{(FUNDS, f"line={MISC}", column): (Outcome.FAIL, -1000) for column in MONEY},
    }


def test_a_residual_is_the_summary_less_its_schedule_and_all_funds_less_the_funds() -> None:
    total, general, grants, development, _ = FY2024
    changed = (total, general, grants, development, schedule(GENERAL, "taxes", "97"))
    assert set(outcomes(report(changed).failures()).values()) == {(Outcome.FAIL, 3)}
    more = statement("all", taxes="108", **{LABOR: "13360", MISC: "1074000"})
    failed = outcomes(report((more, *FY2024[1:])).failures())
    assert failed == {(FUNDS, "line=taxes", column): (Outcome.FAIL, -2) for column in MONEY}


def test_a_cell_that_no_table_holds_stops_the_gate() -> None:
    total, general, grants, development, taxes = FY2024
    fund, own = str(general.id), str(taxes.id)
    no_total = without(taxes, "total")
    assert unevaluated((total, general, grants, development, no_total)) == {
        (fund, FEEDS),
        (own, FEEDS),
    }
    no_summary = schedule("phl_fund_water", "taxes", "5")
    assert unevaluated((*FY2024, no_summary)) == {(str(no_summary.id), FEEDS)}
    no_line = schedule(GENERAL, "revenue_from_other_funds", "5")
    assert unevaluated((*FY2024, no_line)) == {(fund, FEEDS), (str(no_line.id), FEEDS)}
    lacks_the_reserve = without(total, LABOR)
    assert unevaluated((lacks_the_reserve, *FY2024[1:])) == {
        (str(total.id), FUNDS),
        (fund, FUNDS),
    }
    assert {check for _, check in unevaluated(FY2024[1:])} == {FUNDS}


def test_the_catalog_runs_both_checks_across_the_pages_of_the_general_fund() -> None:
    general, *others = (statement_page(2027, page) for page in (17, 26, 27))
    documents = parsed(SUMMARY, 2027, general), parsed(SCHEDULE, 2027, *others)
    tables = [each for document in documents for each in document.tables]
    ran = outcomes(run_checks(tables, cross_checks_for(documents)).results)
    governments, funds = (f"line=revenue_from_other_{each}" for each in ("governments", "funds"))
    assert ran == {
        **{("recap_adds_up", "line=total", column): (Outcome.PASS, 0) for column in MONEY},
        **{(FEEDS, governments, column): (Outcome.PASS, 0) for column in MONEY},
        **{(FEEDS, funds, column): (Outcome.PASS, 0) for column in MONEY},
    }


# BIB-Q14: the banner of a statement prints its fund's number, and that of all funds prints none.
FUND_IDS = {
    "all": "all",
    "010": GENERAL,
    "050": "phl_fund_special_gasoline_tax",
    "060": "phl_fund_healthchoices_behavioral_health",
    "100": "phl_fund_community_development",
    "140": "phl_fund_acute_care_hospital",
}


def cross_results(book: CheckedEdition) -> Iterator[Result]:
    return (each for each in book.report.results if each.key.check_id in (FEEDS, FUNDS))


def as_listed(book: CheckedEdition, failure: Result) -> tuple[str, ...]:
    tables = {table.id: table for document in book.parsed for table in document.tables}
    (line,) = [row for row in lines_of(tables[failure.key.table]) if row.key == failure.key.row]
    pages = [failure.total.page]
    if failure.key.check_id == FEEDS:
        pages += [part.page for part in failure.parts]
    return (
        book.version.edition.id(),
        failure.key.check_id,
        failure.key.table.part("fund"),
        str(line.label.line_no),
        str(failure.key.column),
        str(failure.residual),
        ",".join(map(str, pages)),
    )


@pytest.mark.enable_socket
def test_the_26_failing_cells_are_the_acknowledged_ones() -> None:
    books = every_book()
    counted = Counter(each.key.check_id for book in books.values() for each in cross_results(book))
    assert counted == {FEEDS: 2825, FUNDS: 2880}
    failed = [
        (book, each)
        for book in books.values()
        for each in cross_results(book)
        if each.outcome in (Outcome.FAIL, Outcome.MISSING_TOTAL)
    ]
    listed = evidence("step-11/cross_failures.tsv")
    assert len(failed) == len(listed) == 26
    fields = ("line_no", "measure", "residual", "pages")
    assert {as_listed(book, each) for book, each in failed} == {
        (line["edition"], line["check"], FUND_IDS[line["fund"]], *(line[field] for field in fields))
        for line in listed
    }
    covered = [each for book in books.values() for each, _ in book.gate.covered]
    assert [each.key for _, each in failed if each not in covered] == []
    assert {year: book.gate.unused for year, book in books.items() if book.gate.unused} == {}
    assert [year for year, book in books.items() if not book.gate.passed] == []


@pytest.mark.enable_socket
@pytest.mark.parametrize(("year", "check"), [(2019, FEEDS), (2027, FUNDS)])
def test_a_cell_fails_without_its_acknowledgment(year: int, check: str) -> None:
    book = every_book()[year]
    own = {each: ack for each, ack in book.gate.covered if each.key.check_id == check}
    (ack,) = set(own.values())
    others = tuple(
        replace(file, acknowledgments=tuple(a for a in file.acknowledgments if a.id != ack))
        for file in repo().acks
    )
    (again,) = [
        each for each in checked_of(book.parsed, replace(repo(), acks=others)) if each.parsed
    ]
    assert not again.gate.passed
    assert again.gate.blocking == tuple(own)


@pytest.mark.enable_socket
def test_an_acknowledged_cross_cell_is_published_as_acknowledged() -> None:
    book = every_book()[2019]
    ((failure, ack),) = [
        (each, ack) for each, ack in book.gate.covered if each.key.check_id == FEEDS
    ]
    rows = {
        (f"{each.table}|{each.table_instance}", each.row_key, each.column): (
            each.proof,
            each.ack_ids,
        )
        for each in edition_rows(book, repo().catalog.dataset(DATASET), ())
    }
    for cell in (failure.total, *failure.parts):
        assert rows[str(cell.table), str(cell.row), cell.column] == (Proof.ACKNOWLEDGED, ack)

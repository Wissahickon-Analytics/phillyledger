from calendar import monthrange
from collections import Counter
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from functools import cache
from re import search

import pytest
from packages.checkedtables.tests.ink import misplaced, row_refs
from packages.datadesk.tests.fixtures.cash import RUNS, CashRun
from tests.test_p1_pages import fixture_page
from tests.test_positions_release import rows_of
from tests.test_qcmr_obligations import edition_of, repo, stem
from tests.test_registry_data import versions
from tests.test_table_catalog import declared_rows

from checkedtables.cells import Amount, Blank, Cell
from checkedtables.lines import Line, group_lines
from checkedtables.pipeline import CutPages
from checkedtables.refs import WordRef
from checkedtables.table import RowKey, Severity, Table
from checkedtables.text import normalize_space
from checkedtables.words import Document, Page, Word
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import (
    Failed,
    ParseContext,
    Parsed,
    ParsedDocument,
    ParseResult,
    RepoSnapshot,
)
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.records import EditionNote, NoteKind, RecordsFile, RepoRecords
from datadesk.core.release.encode import decode_parquet
from datadesk.core.release.plan import ReleaseInputs, ReleasePlanned, plan_release
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_cash import BALANCES, EXPENSE, LIFECYCLE, REVENUE
from datadesk.core.vocab import Kind
from phillyledger.manifest import ReleaseId

DATASET = "qcmr_cash"
TABLES = (REVENUE, EXPENSE, LIFECYCLE, BALANCES)
PAGE_ONE = (REVENUE, EXPENSE, LIFECYCLE)
BY_EDITION = {run.edition: run for run in RUNS}
MONTHS = tuple(f"m{month:02d}" for month in range(1, 13))
# The revenue and expense eras of each text edition, as its captions print them: the revenue
# grid prints "Not Accrued" from FY2017 Q1 on, and no expense grid prints "Mergers".
ERAS = """
2014-03-31 middle no_mergers
2014-06-30 middle no_mergers
2014-09-30 middle no_mergers
2014-12-31 middle no_mergers
2015-03-31 middle no_mergers
2015-06-30 middle no_mergers
2015-09-30 middle no_mergers
2015-12-31 middle no_mergers
2016-03-31 middle no_mergers
2016-06-30 middle no_mergers
2016-09-30 modern no_mergers
2016-12-31 modern no_mergers
2017-03-31 modern no_mergers
2017-06-30 modern no_mergers
2017-09-30 modern no_mergers
2017-12-31 modern no_mergers
2018-03-31 modern no_mergers
2018-06-30 modern no_mergers
2018-09-30 modern no_mergers
2018-12-31 modern no_mergers
2019-03-31 modern no_mergers
2019-06-30 modern no_mergers
2019-09-30 modern no_mergers
2019-12-31 modern no_mergers
2020-03-31 modern no_mergers
2020-06-30 modern no_mergers
2020-09-30 modern no_mergers
2020-12-31 modern no_mergers
2021-03-31 modern no_mergers
2021-06-30 modern no_mergers
2021-09-30 modern no_mergers
2021-12-31 modern no_mergers
2022-03-31 modern no_mergers
2022-06-30 modern no_mergers
2022-09-30 modern no_mergers
2022-12-31 modern no_mergers
2023-03-31 modern no_mergers
2023-06-30 modern no_mergers
2023-09-30 modern no_mergers
2023-12-31 modern no_mergers
2024-03-31 modern no_mergers
2024-06-30 modern no_mergers
2024-09-30 modern no_mergers
2024-12-31 modern no_mergers
2025-03-31 modern no_mergers
2025-06-30 modern no_mergers
2025-09-30 modern no_mergers
2025-12-31 modern no_mergers
2026-03-31 modern no_mergers
2026-06-30 modern no_mergers
"""
COLUMNS = {
    "middle": (*MONTHS, "total", "accrued", "estimate"),
    "modern": (*MONTHS, "total", "accrued", "not_accrued", "estimate"),
    "no_mergers": (*MONTHS, "total", "vouchers_payable", "encumbrances", "estimate"),
    "monthly": MONTHS,
    "fund_balances": MONTHS,
}
# The cutoff that page 1 of each text edition prints, as "Projection as of March 31, 2014", and
# page 2 prints the same. FY2022 Q1 prints "Projection as September 30, 2021".
CUTOFFS = {
    "2014-03-31": "March 31, 2014",
    "2014-06-30": "June 30, 2014",
    "2014-09-30": "September 30, 2014",
    "2014-12-31": "December 31, 2014",
    "2015-03-31": "March 31, 2015",
    "2015-06-30": "June 30, 2015",
    "2015-09-30": "September 30, 2015",
    "2015-12-31": "December 31, 2015",
    "2016-03-31": "March 31, 2016",
    "2016-06-30": "June 30, 2016",
    "2016-09-30": "September 30, 2016",
    "2016-12-31": "December 31, 2016",
    "2017-03-31": "March 31, 2017",
    "2017-06-30": "June 30, 2017",
    "2017-09-30": "September 30, 2017",
    "2017-12-31": "December 31, 2017",
    "2018-03-31": "March 31, 2018",
    "2018-06-30": "June 30, 2018",
    "2018-09-30": "September 30, 2018",
    "2018-12-31": "December 31, 2018",
    "2019-03-31": "March 31, 2019",
    "2019-06-30": "June 30, 2019",
    "2019-09-30": "September 30, 2019",
    "2019-12-31": "December 31, 2019",
    "2020-03-31": "March 31, 2020",
    "2020-06-30": "June 30, 2020",
    "2020-09-30": "September 30, 2020",
    "2020-12-31": "December 31, 2020",
    "2021-03-31": "March 31, 2021",
    "2021-06-30": "June 30, 2021",
    "2021-09-30": "September 30, 2021",
    "2021-12-31": "December 31, 2021",
    "2022-03-31": "March 31, 2022",
    "2022-06-30": "June 30, 2022",
    "2022-09-30": "September 30, 2022",
    "2022-12-31": "December 31, 2022",
    "2023-03-31": "March 31, 2023",
    "2023-06-30": "June 30, 2023",
    "2023-09-30": "September 30, 2023",
    "2023-12-31": "December 31, 2023",
    "2024-03-31": "March 31, 2024",
    "2024-06-30": "June 30, 2024",
    "2024-09-30": "September 30, 2024",
    "2024-12-31": "December 31, 2024",
    "2025-03-31": "March 31, 2025",
    "2025-06-30": "June 30, 2025",
    "2025-09-30": "September 30, 2025",
    "2025-12-31": "December 31, 2025",
    "2026-03-31": "March 31, 2026",
    "2026-06-30": "June 30, 2026",
}
CALENDAR = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
OPENING = RowKey.of(grid="lifecycle", line="opening_balance")
SALES_TAX = RowKey.of(grid="revenue", line="sales_tax")
# The two memo lines of the revenue grid, by the editions that print them (QCASH-Q31).
GROSS_WAGE = RowKey.of(grid="revenue", memo="city_pica_wage_earnings_net_profits")
TAX_TO_PICA = RowKey.of(grid="revenue", memo="tax_to_pica")
MEMOS = {
    GROSS_WAGE: {
        "2014-09-30",
        "2016-03-31",
        "2018-06-30",
        "2019-06-30",
        "2022-12-31",
        "2023-03-31",
        "2024-12-31",
    },
    TAX_TO_PICA: {"2016-03-31", "2018-06-30", "2019-06-30", "2022-12-31", "2023-03-31"},
}
# Fact 9: the Sales Tax line prints a backtick right of its accrual, which reads as printed here.
# In FY2025 Q3 the line prints no accrual, so the backtick falls alone in the Not Accrued lane,
# which then holds no cell, and the backtick is a stray mark.
BACKTICKS = {
    "2023-09-30": ("1.8 `", Decimal("1.8")),
    "2023-12-31": ("2.8 `", Decimal("2.8")),
    "2024-03-31": ("2.8 `", Decimal("2.8")),
    "2024-06-30": ("0.1 `", Decimal("0.1")),
    "2024-09-30": ("1.8 `", Decimal("1.8")),
    "2024-12-31": ("1.8 `", Decimal("1.8")),
    "2025-06-30": ("(0.1)`", Decimal("-0.1")),
    "2025-09-30": ("1.9 `", Decimal("1.9")),
    "2025-12-31": ("1.9 `", Decimal("1.9")),
    "2026-03-31": ("2.8 `", Decimal("2.8")),
    "2026-06-30": ("(1.7)`", Decimal("-1.7")),
}
CREATED = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)


LONE_TICK = "qcmr:2025-03-31:none"


def stray_tick(edition: str, table: str) -> list[tuple[Severity, str, int | None]]:
    if (edition, table) != (LONE_TICK, REVENUE):
        return []
    return [(Severity.WARN, "stray_word", BY_EDITION[edition].pages[0])]


def pages_of(run: CashRun) -> tuple[Page, ...]:
    return tuple(fixture_page(stem(run.edition, number)) for number in run.pages)


def document(run: CashRun) -> Document:
    return Document(versions()[run.edition].sha256, pages_of(run))


def job(edition: str, table: str) -> ParseJob:
    return ParseJob(versions()[edition].sha256, table, ())


def context(edition: str, table: str, snapshot: RepoSnapshot | None = None) -> ParseContext:
    return parse_context(job(edition, table), snapshot or repo())


def parse(table: str, doc: Document, ctx: ParseContext) -> ParseResult:
    return entry(table).parse(doc, ctx)


@cache
def parsed(edition: str, table: str) -> ParseResult:
    return parse(table, document(BY_EDITION[edition]), context(edition, table))


def table_of(edition: str, table: str) -> Table:
    result = parsed(edition, table)
    assert isinstance(result, Parsed), f"{edition} {table}: {result}"
    (built,) = result.tables
    return built


def cut_of(edition: str, table: str) -> CutPages:
    result = parsed(edition, table)
    assert isinstance(result, Parsed), f"{edition} {table}: {result}"
    (cut,) = result.cuts
    return cut


@cache
def parsed_document(edition: str, table: str) -> ParsedDocument:
    doc = document(BY_EDITION[edition])
    return run_parse_job(job(edition, table), doc, context(edition, table))


def checked_of(
    documents: list[ParsedDocument], snapshot: RepoSnapshot | None = None
) -> dict[str, CheckedEdition]:
    given = {document.version.edition.id() for document in documents}
    return {
        each.version.edition.id(): each
        for each in check_all(documents, snapshot or repo())
        if each.dataset == DATASET and each.version.edition.id() in given
    }


@cache
def checked_50() -> dict[str, CheckedEdition]:
    return checked_of([parsed_document(run.edition, table) for run in RUNS for table in TABLES])


def end_of(edition: str) -> str:
    return edition.split(":")[1]


def values(table: Table) -> dict[tuple[RowKey, str], Decimal | None]:
    return {
        (row.key, column.name): cell.printed if isinstance(cell, Amount) else None
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
    }


def without(page: Page, drop: Callable[[Word], bool]) -> Page:
    return replace(page, words=tuple(word for word in page.words if not drop(word)))


def lines_of(page: Page) -> tuple[Line, ...]:
    return tuple(group_lines(page))


def words_of(lines: tuple[Line, ...]) -> frozenset[Word]:
    return frozenset(word for line in lines for word in line.words)


def test_each_text_edition_parses_its_four_cash_tables_with_no_finding() -> None:
    assert len(RUNS) == 50
    rows = dict.fromkeys(TABLES, 0)
    for run in RUNS:
        for table in TABLES:
            result = parsed(run.edition, table)
            assert isinstance(result, Parsed), (run.edition, table, result)
            found = [(f.severity, f.code, f.page) for f in result.findings]
            assert found == stray_tick(run.edition, table), (run.edition, table)
            built = table_of(run.edition, table)
            page = run.pages[1] if table == BALANCES else run.pages[0]
            assert built.pages == (page,), (run.edition, table)
            declared = declared_rows(table, run.edition)
            assert declared is not None
            optional = {key for key, printed in MEMOS.items() if end_of(run.edition) not in printed}
            expected = {(key, kind) for key, kind in declared if key not in optional}
            assert {(row.key, row.kind) for row in built.rows} == expected, (run.edition, table)
            rows[table] += len(built.rows)
    assert rows == {REVENUE: 701, EXPENSE: 700, LIFECYCLE: 200, BALANCES: 642}


def eras_read() -> list[tuple[str, ...]]:
    return [tuple(line.split()) for line in ERAS.strip().splitlines()]


def eras_of(edition: str) -> dict[str, str]:
    ((revenue, expense),) = (
        (revenue, expense) for end, revenue, expense in eras_read() if end == end_of(edition)
    )
    return {REVENUE: revenue, EXPENSE: expense, LIFECYCLE: "monthly", BALANCES: "fund_balances"}


def test_each_text_edition_takes_its_cash_eras_from_its_captions() -> None:
    assert [end for end, _, _ in eras_read()] == [end_of(run.edition) for run in RUNS]
    for run in RUNS:
        for table, era in eras_of(run.edition).items():
            built, cut = table_of(run.edition, table), cut_of(run.edition, table)
            assert built.era == era, (run.edition, table)
            assert tuple(column.name for column in built.columns) == COLUMNS[era], run.edition
            (page,) = cut.pages
            assert page.binding.era == era, (run.edition, table)
            bound = tuple(spec.name for spec, lane in page.binding.columns if lane is not None)
            assert bound == COLUMNS[era], (run.edition, table)


def revenue_captions(page: Page) -> frozenset[Word]:
    lines = lines_of(page)
    first = next(at for at, line in enumerate(lines) if line.text.startswith("Projection as"))
    last = next(at for at, line in enumerate(lines) if line.text == "REVENUES")
    return words_of(lines[first + 1 : last])


def with_revenue_captions_of(edition: str, other: str) -> Document:
    sha = versions()[edition].sha256
    page, page_two = pages_of(BY_EDITION[edition])
    donor = pages_of(BY_EDITION[other])[0]
    start = len(page.words)
    given = tuple(
        replace(word, ref=replace(word.ref, doc_sha256=sha, page=page.number, index=start + at))
        for at, word in enumerate(sorted(revenue_captions(donor), key=lambda w: w.ref.index))
    )
    own = revenue_captions(page)
    words = (*(word for word in page.words if word not in own), *given)
    return Document(sha, (replace(page, words=words), page_two))


def test_each_grid_follows_its_own_captions_when_another_edition_prints_them() -> None:
    june, september = edition_of("2016-06-30"), edition_of("2016-09-30")
    for edition, donor, era, span in (
        (june, september, "modern", "2016-07-01 to now, not 2016-06-30"),
        (september, june, "middle", "2010-07-01 to 2016-06-30, not 2016-09-30"),
    ):
        doc = with_revenue_captions_of(edition, donor)
        result = parse(REVENUE, doc, context(edition, REVENUE))
        assert isinstance(result, Failed), (edition, result)
        assert [(f.severity, f.code, f.message) for f in result.findings] == [
            (Severity.BLOCK, "era_out_of_range", f"era {era} covers {span}")
        ], edition
        for table in (EXPENSE, LIFECYCLE, BALANCES):
            other = parse(table, doc, context(edition, table))
            assert isinstance(other, Parsed), (edition, table, other)
            assert other.findings == (), (edition, table)
            assert other.tables == (table_of(edition, table),), (edition, table)


def expense_captions(page: Page) -> frozenset[Word]:
    lines = lines_of(page)
    receipts = next(at for at, line in enumerate(lines) if "TOTAL CASH RECEIPTS" in line.text)
    expenses = next(at for at, line in enumerate(lines) if line.text == "EXPENSES AND OBLIGATIONS")
    return words_of(lines[receipts + 1 : expenses])


def with_expense_captions_changed(page: Page, change: str) -> Page:
    captions = expense_captions(page)
    (vouchers,) = (word for word in captions if word.text == "Vouchers")
    match change:
        case "prints_mergers":
            right = max(word.box.x1 for word in captions) + 4
            mergers = replace(
                vouchers,
                text="Mergers",
                ref=replace(vouchers.ref, index=len(page.words)),
                box=replace(vouchers.box, x0=right, x1=right + vouchers.box.x1 - vouchers.box.x0),
            )
            return replace(page, words=(*page.words, mergers))
        case _:
            return without(page, lambda word: word == vouchers)


LEGACY_SPAN = "2007-07-01 to 2010-06-30"


@pytest.mark.parametrize("change", ["prints_mergers", "no_vouchers"])
def test_the_expense_grid_follows_its_own_captions_alone(change: str) -> None:
    for end in ("2014-03-31", "2016-09-30", "2020-09-30", "2026-06-30"):
        edition = edition_of(end)
        page, page_two = pages_of(BY_EDITION[edition])
        changed = with_expense_captions_changed(page, change)
        doc = Document(versions()[edition].sha256, (changed, page_two))
        # The balance lines print under the expense captions, and their era of FY2008 to
        # FY2010 is told by Mergers there too (shape 11).
        moved = (EXPENSE, LIFECYCLE) if change == "prints_mergers" else (EXPENSE,)
        for table in moved:
            result = parse(table, doc, context(edition, table))
            assert isinstance(result, Failed), (end, table, result)
            era = "with_mergers" if table == EXPENSE else "with_year"
            expected = (
                (Severity.BLOCK, "era_out_of_range", f"era {era} covers {LEGACY_SPAN}, not {end}")
                if change == "prints_mergers"
                else (Severity.BLOCK, "era_not_found", "the header prints no era's whole signature")
            )
            assert [(f.severity, f.code, f.message) for f in result.findings] == [expected], end
        for table in (REVENUE, LIFECYCLE, BALANCES):
            if table in moved:
                continue
            other = parse(table, doc, context(edition, table))
            assert isinstance(other, Parsed), (end, table, other)
            assert other.findings == (), (end, table)
            assert other.tables == (table_of(edition, table),), (end, table)


def page_two_title(page: Page) -> frozenset[Word]:
    lines = lines_of(page)
    last = next(at for at, line in enumerate(lines) if line.text.startswith("Projection as"))
    return words_of(lines[:last])


GARBLED = {"CONSOLIDATED": "C0NSOL1DATED", "CASH-ALL": "CA5H-ALL", "PROJECTIONS": "PR0JECTI0NS"}


def garbled(word: Word) -> Word:
    text = GARBLED.get(word.text, word.text)
    return replace(word, text=text.replace("FUNDS", "FUNOS").replace("FY20", "FY2O"))


def with_title(page: Page, damage: str) -> Page:
    title = page_two_title(page)
    match damage:
        case "kept":
            return page
        case "no_title":
            damaged = without(page, lambda word: word in title)
        case _:
            damaged = replace(
                page, words=tuple(garbled(w) if w in title else w for w in page.words)
            )
    assert "CONSOLIDATED" not in " ".join(w.text for w in damaged.words)
    return damaged


@pytest.mark.parametrize("damage", ["no_title", "garbled_title"])
def test_page_2_is_found_by_its_rows_when_its_caption_is_damaged(damage: str) -> None:
    for end in ("2014-09-30", "2020-09-30", "2026-06-30"):
        edition = edition_of(end)
        page, page_two = pages_of(BY_EDITION[edition])
        assert {line.text for line in lines_of(page_two)} >= {
            "CASH FLOW PROJECTIONS OFFICE OF THE DIRECTOR OF FINANCE"
        }
        damaged = with_title(page_two, damage)
        doc = Document(versions()[edition].sha256, (page, damaged))
        result = parse(BALANCES, doc, context(edition, BALANCES))
        assert isinstance(result, Parsed), (end, result)
        assert result.findings == (), end
        assert values(result.tables[0]) == values(table_of(edition, BALANCES)), end
    for end in ("2022-09-30", "2022-12-31"):
        page_two = pages_of(BY_EDITION[edition_of(end)])[1]
        assert [line.text for line in lines_of(page_two)[:2]] == [
            "CASH FLOW PROJECTIONS CONSOLIDATED OFFICE OF THE DIRECTOR OF FINANCE",
            "CASH-ALL FUNDS-FY2023",
        ]
        assert parsed(edition_of(end), BALANCES).findings == (), end


@pytest.mark.parametrize(
    "lost",
    [
        pytest.param(("General",), id="no_general_line"),
        pytest.param(("TOTAL FUND EQUITY",), id="no_total_fund_equity_line"),
        pytest.param(("General", "TOTAL FUND EQUITY"), id="neither_line"),
    ],
)
@pytest.mark.parametrize("damage", ["kept", "no_title", "garbled_title"])
def test_a_page_without_the_balance_rows_is_not_page_2(lost: tuple[str, ...], damage: str) -> None:
    edition = edition_of("2020-09-30")
    page, page_two = pages_of(BY_EDITION[edition])
    rows = words_of(
        tuple(
            line
            for line in lines_of(page_two)
            if any(line.text.lstrip("0123456789 ").startswith(label + " ") for label in lost)
        )
    )
    assert rows
    rest = with_title(without(page_two, lambda word: word in rows), damage)
    titled = "CONSOLIDATED" in " ".join(w.text for w in rest.words)
    assert titled == (damage == "kept")
    doc = Document(versions()[edition].sha256, (page, rest))
    result = parse(BALANCES, doc, context(edition, BALANCES))
    assert isinstance(result, Failed), result
    assert [(f.severity, f.code, f.page) for f in result.findings] == [
        (Severity.BLOCK, "balance_page_not_found", None)
    ]
    for table in PAGE_ONE:
        assert isinstance(parse(table, doc, context(edition, table)), Parsed), table


def month_end(fiscal_year: int, month: int) -> date:
    number = (month + 5) % 12 + 1
    year = fiscal_year - 1 if month <= 6 else fiscal_year
    return date(year, number, monthrange(year, number)[1])


def cutoff_of(printed: str) -> date:
    month, day, year = printed.replace(",", "").split()
    return date(int(year), CALENDAR.index(month) + 1, int(day))


def expected_kind_and_end(row: ReleaseRow, fiscal_year: int, cutoff: date) -> tuple[Kind, date]:
    if row.column in MONTHS:
        month = MONTHS.index(row.column) + 1
        opening = row.table == LIFECYCLE and row.row_key == str(OPENING)
        end = month_end(fiscal_year, month - 1 if opening else month)
        if opening and month == 1:
            end = date(fiscal_year - 1, 6, 30)
    else:
        end = date(fiscal_year, 6, 30)
    actual = end <= cutoff and row.column != "estimate"
    return (Kind.ACTUAL if actual else Kind.PROJECTION), end


def published_cells(edition: str) -> Counter[tuple[str, str, str]]:
    eras = eras_of(edition)
    return Counter(
        (table, str(row.key), column)
        for table in TABLES
        for row in table_of(edition, table).rows
        for column in COLUMNS[eras[table]]
    )


def held_to_cutoff(
    edition: str, rows: tuple[ReleaseRow, ...], fiscal_year: int, cutoff: date
) -> None:
    cells = Counter((row.table, row.row_key, row.column) for row in rows)
    assert cells == published_cells(edition), edition
    for row in rows:
        expected = expected_kind_and_end(row, fiscal_year, cutoff)
        assert (row.kind, row.period_end) == expected, (row.edition_id, row.table, row.row_key)


def fiscal_year_of(edition: str) -> int:
    return context(edition, REVENUE).fiscal_year


def test_every_cash_month_is_actual_only_up_to_the_printed_cutoff() -> None:
    assert list(CUTOFFS) == [end_of(run.edition) for run in RUNS]
    kinds: dict[str, set[Kind]] = {}
    for edition, checked in checked_50().items():
        assert checked.gate.passed, edition
        rows = rows_of(checked)
        cutoff = cutoff_of(CUTOFFS[end_of(edition)])
        held_to_cutoff(edition, rows, fiscal_year_of(edition), cutoff)
        kinds[edition] = {Kind(row.kind) for row in rows if row.column == "m12"}
    for edition, found in kinds.items():
        june = end_of(edition)[5:] == "06-30"
        assert found == ({Kind.ACTUAL} if june else {Kind.PROJECTION}), edition


def moved_cutoff(page: Page) -> Page:
    (line,) = (line for line in lines_of(page) if line.text.startswith("Projection as of June 30"))
    refs = {word.ref for word in line.words}
    swaps = {"June": "May", "30,": "31,"}
    return replace(
        page,
        words=tuple(
            replace(word, text=swaps.get(word.text, word.text)) if word.ref in refs else word
            for word in page.words
        ),
    )


MAY_CUT = edition_of("2014-06-30")


def may_cut_document() -> Document:
    sha = versions()[MAY_CUT].sha256
    return Document(sha, tuple(moved_cutoff(page) for page in pages_of(BY_EDITION[MAY_CUT])))


def may_cut_notes() -> tuple[EditionNote, ...]:
    sha = versions()[MAY_CUT].sha256
    page = BY_EDITION[MAY_CUT].pages[0]
    printed = "Projection as of May 31, 2014"
    reason = "Page 1 prints the cutoff May 31, 2014 (a planted copy)."
    return tuple(
        EditionNote(
            f"cutoff_{table}", NoteKind.CUTOFF, sha, table, page, printed, "2014-05", reason
        )
        for table in TABLES
    )


def with_notes(notes: tuple[EditionNote, ...]) -> RepoSnapshot:
    records = RecordsFile("qcmr_2014_06_30", (), (), notes)
    return replace(repo(), records=RepoRecords((*repo().records.files, records)))


def planned(checked: dict[str, CheckedEdition], notes: tuple[EditionNote, ...]) -> ReleasePlanned:
    outcome = plan_release(
        ReleaseInputs(
            checked=tuple(checked.values()),
            notes=notes,
            datasets=(repo().catalog.dataset(DATASET),),
            previous=None,
            release_id=ReleaseId("2026.12.16"),
            created_at=CREATED,
            accepted_diff=None,
        )
    )
    assert isinstance(outcome, ReleasePlanned), outcome
    return outcome


def released(release: ReleasePlanned) -> tuple[ReleaseRow, ...]:
    (sha,) = [file.sha256 for file in release.plan.files if file.path == f"{DATASET}.parquet"]
    return decode_parquet(release.blobs[sha])


def test_the_release_rows_keep_the_printed_cutoff() -> None:
    notes = tuple(note for file in repo().records.files for note in file.notes)
    rows = released(planned(checked_50(), notes))
    by_edition: dict[str, list[ReleaseRow]] = {}
    for row in rows:
        by_edition.setdefault(row.edition_id, []).append(row)
    assert list(by_edition) == [run.edition for run in RUNS]
    for edition, found in by_edition.items():
        cutoff = cutoff_of(CUTOFFS[end_of(edition)])
        held_to_cutoff(edition, tuple(found), fiscal_year_of(edition), cutoff)
    notes = may_cut_notes()
    snapshot = with_notes(notes)
    doc = may_cut_document()
    documents = [
        run_parse_job(job(MAY_CUT, table), doc, context(MAY_CUT, table, snapshot))
        for table in TABLES
    ]
    checked = checked_of(documents, snapshot)
    assert checked[MAY_CUT].gate.passed, checked[MAY_CUT].gate.findings
    planted = released(planned(checked, notes))
    held_to_cutoff(MAY_CUT, planted, 2014, date(2014, 5, 31))
    june = {(row.table, row.row_key, Kind(row.kind)) for row in planted if row.column == "m12"}
    assert (LIFECYCLE, str(OPENING), Kind.ACTUAL) in june
    assert {kind for table, key, kind in june if key != str(OPENING)} == {Kind.PROJECTION}


def test_a_printed_cutoff_that_no_record_explains_stops_its_edition() -> None:
    doc = may_cut_document()
    page = BY_EDITION[MAY_CUT].pages[0]
    documents = []
    for table in TABLES:
        result = parse(table, doc, context(MAY_CUT, table))
        assert isinstance(result, Parsed), (table, result)
        assert [(f.severity, f.code, f.page) for f in result.findings] == [
            (Severity.BLOCK, "heading_mismatch", page)
        ], table
        assert "2014-05-31" in result.findings[0].message, table
        documents.append(run_parse_job(job(MAY_CUT, table), doc, context(MAY_CUT, table)))
    checked = checked_of(documents)
    assert not checked[MAY_CUT].gate.passed
    codes = {f.code for f in checked[MAY_CUT].gate.findings}
    assert "heading_mismatch" in codes


def lanes_of(table: Table, page: Page) -> dict[str, tuple[float, float]]:
    """Return each column's lane: from the right edge of the lane before it to its own cells'.

    The first lane starts at the left edge of its leftmost cell, so lanes meet.
    """
    boxes = {word.ref: word.box for word in page.words}
    lanes = {}
    left = None
    for index, column in enumerate(table.columns):
        refs = [ref for row in table.rows for ref in cell_refs(row.cells[index])]
        right = max(boxes[ref].x1 for ref in refs)
        lanes[column.name] = (min(boxes[ref].x0 for ref in refs) if left is None else left, right)
        left = right
    return lanes


def captions_over(table: Table, cut: CutPages, page: Page) -> dict[str, str]:
    """Give each caption word to the lane it overlaps most, under the line of units.

    The cutoff line of page 1 and page 2 ends in "Amounts in Millions", and 14 expense grids
    print that line again over their captions. FY2021 Q1 prints a line of numbers over its
    expense captions, which no lane takes.
    """
    lanes = lanes_of(table, page)
    (cut_page,) = cut.pages
    header = cut_page.header
    units = [at for at, line in enumerate(header) if line.text.endswith("Amounts in Millions")]
    captions = [
        line for line in header[units[-1] + 1 if units else 0 :] if search("[A-Za-z]", line.text)
    ]
    words: dict[str, list[str]] = {name: [] for name in lanes}
    for line in captions:
        for word in line.words:
            overlaps = {
                name: min(word.box.x1, right) - max(word.box.x0, left)
                for name, (left, right) in lanes.items()
            }
            name = max(overlaps, key=lambda each: overlaps[each])
            if overlaps[name] > 0:
                words[name].append(word.text)
    return {name: normalize_space(" ".join(texts)) for name, texts in words.items()}


def cell_refs(cell: Cell) -> tuple[WordRef, ...]:
    return () if isinstance(cell, Blank) else cell.words


def test_each_column_of_the_cash_tables_publishes_the_words_printed_over_it() -> None:
    july = {"31": 0, "July 31": 0}
    for edition, checked in checked_50().items():
        run = BY_EDITION[edition]
        published = {(row.table, row.column, row.caption_printed) for row in rows_of(checked)}
        expected = set()
        for table in TABLES:
            page = pages_of(run)[1 if table == BALANCES else 0]
            built, cut = table_of(edition, table), cut_of(edition, table)
            for name, caption in captions_over(built, cut, page).items():
                expected.add((table, name, caption))
                if name == "m01":
                    july[caption] += 1
        assert published == expected, edition
    assert july == {"31": 136, "July 31": 64}


def test_no_ink_is_lost_on_the_100_pages() -> None:
    words = 0
    shared = 0
    for run in RUNS:
        page, page_two = pages_of(run)
        lines = lines_of(page)
        receipts = next(at for at, line in enumerate(lines) if "TOTAL CASH RECEIPTS" in line.text)
        expenses = next(
            at for at, line in enumerate(lines) if line.text == "EXPENSES AND OBLIGATIONS"
        )
        captions = {word.ref for word in words_of(lines[receipts + 1 : expenses + 1])}
        placed: dict[WordRef, int] = {}
        for table in PAGE_ONE:
            result = parsed(run.edition, table)
            assert isinstance(result, Parsed), run.edition
            cut = cut_of(run.edition, table)
            (cut_page,) = cut.pages
            grid = {
                *(word.ref for word in words_of((*cut_page.header, *cut_page.furniture))),
                *(ref for raw in cut_page.raws for ref in row_refs(raw)),
                *(word.ref for raw in cut_page.raws for word in raw.stray),
            }
            own = replace(page, words=tuple(word for word in page.words if word.ref in grid))
            built = table_of(run.edition, table)
            assert misplaced((own,), cut, built, result.findings) == {}, (run.edition, table)
            for word in grid:
                placed[word] = placed.get(word, 0) + 1
        assert set(placed) == {word.ref for word in page.words}, run.edition
        twice = {word for word, count in placed.items() if count == 2}
        assert twice == captions, run.edition
        assert set(placed.values()) == {1, 2}, run.edition
        shared += len(twice)
        result = parsed(run.edition, BALANCES)
        assert isinstance(result, Parsed), run.edition
        built, cut = table_of(run.edition, BALANCES), cut_of(run.edition, BALANCES)
        assert misplaced((page_two,), cut, built, result.findings) == {}, run.edition
        words += len(page.words) + len(page_two.words)
    assert (words, shared) == (44_585, 1_759)


def test_the_backtick_beside_sales_tax_is_a_mark_and_never_a_digit() -> None:
    for run in RUNS:
        end = end_of(run.edition)
        built = table_of(run.edition, REVENUE)
        (row,) = (row for row in built.rows if row.key == SALES_TAX)
        cells = dict(zip((c.name for c in built.columns), row.cells, strict=True))
        marked = {name: cell for name, cell in cells.items() if "`" in getattr(cell, "text", "")}
        if end in BACKTICKS:
            text, value = BACKTICKS[end]
            accrued = cells["accrued"]
            assert isinstance(accrued, Amount), end
            assert (accrued.text, accrued.marks, accrued.printed) == (text, ("`",), value), end
            assert list(marked) == ["accrued"], end
        elif run.edition == LONE_TICK:
            assert marked == {}, end
            assert isinstance(cells["accrued"], Blank), end
            assert isinstance(cells["not_accrued"], Blank), end
            result = parsed(run.edition, REVENUE)
            assert [(f.code, f.message) for f in result.findings] == [
                ("stray_word", "'`' is in no cell")
            ]
        else:
            assert marked == {}, end
        page, page_two = pages_of(run)
        bare = replace(
            page,
            words=tuple(
                replace(word, text=word.text.rstrip("`")) for word in page.words if word.text != "`"
            ),
        )
        result = parse(
            REVENUE, Document(page.doc_sha256, (bare, page_two)), context(run.edition, REVENUE)
        )
        assert isinstance(result, Parsed), end
        assert values(result.tables[0]) == values(built), end
    assert len(BACKTICKS) + 1 == 12


def margin_digits(page: Page) -> frozenset[Word]:
    return frozenset(word for word in page.words if word.box.x0 < 35 and word.text.isdigit())


def test_a_margin_digit_changes_no_number() -> None:
    printed = []
    for run in RUNS:
        pages = pages_of(run)
        digits = [margin_digits(page) for page in pages]
        if not any(digits):
            continue
        printed.append(end_of(run.edition))
        assert [len(each) for each in digits] == [2, 2], run.edition
        bare = tuple(
            replace(page, words=tuple(word for word in page.words if word not in d))
            for page, d in zip(pages, digits, strict=True)
        )
        doc = Document(pages[0].doc_sha256, bare)
        for table in TABLES:
            result = parse(table, doc, context(run.edition, table))
            assert isinstance(result, Parsed), (run.edition, table)
            assert result.findings == (), (run.edition, table)
            (built,) = result.tables
            original = table_of(run.edition, table)
            assert values(built) == values(original), (run.edition, table)
            labels = [row.label.text for row in built.rows]
            assert labels == [row.label.text for row in original.rows], (run.edition, table)
    assert printed == [end_of(run.edition) for run in RUNS[:37]]

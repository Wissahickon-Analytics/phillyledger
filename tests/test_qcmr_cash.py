from calendar import monthrange
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from functools import cache
from re import findall, fullmatch, search

import pytest
from packages.checkedtables.tests.ink import misplaced, row_refs
from packages.datadesk.tests.fixtures.cash import RUNS, CashRun
from packages.datadesk.tests.fixtures.scans import RUNS as SCANS
from packages.datadesk.tests.fixtures.scans import ScanRun
from tests.test_fy2007_pages import JUNE as JUNE_2007
from tests.test_fy2007_pages import document as document_of_fy2007
from tests.test_fy2007_pages import parsed as parsed_of_fy2007
from tests.test_p1_pages import fixture_page
from tests.test_positions_release import measures_of, rows_of
from tests.test_qcmr_obligations import as_ocr, edition_of, repo, stem, swaps_of
from tests.test_registry_data import REPO, versions
from tests.test_table_catalog import declared_rows

from checkedtables.cells import Amount, Blank, Cell
from checkedtables.checks.engine import Outcome
from checkedtables.kinds import SourceKind
from checkedtables.lines import Line, group_lines, page_lines
from checkedtables.pipeline import CutPages
from checkedtables.refs import WordRef
from checkedtables.table import RowKey, Severity, Table, TableId
from checkedtables.text import normalize_space
from checkedtables.words import Document, Page, Word
from datadesk.core.catalog import Withheld
from datadesk.core.checks.run import CheckedEdition, check_all
from datadesk.core.context import (
    Failed,
    ParseContext,
    Parsed,
    ParsedDocument,
    ParseResult,
    RepoSnapshot,
)
from datadesk.core.measures import Stated, measure_for, period_of, scope_for
from datadesk.core.parse_plan import ParseJob, parse_context, run_parse_job
from datadesk.core.records import EditionNote, NoteKind, RecordsFile, RepoRecords
from datadesk.core.release.encode import decode_parquet
from datadesk.core.release.plan import (
    PreviousRelease,
    ReleaseInputs,
    ReleasePlanned,
    plan_release,
)
from datadesk.core.release.rows import DERIVED, ReleaseRow
from datadesk.core.tables.catalog import entry
from datadesk.core.tables.qcmr_cash import (
    BALANCES,
    CLOSING_IS_GENERAL,
    EXPENSE,
    LIFECYCLE,
    REVENUE,
    printed_cutoff,
)
from datadesk.core.vocab import Kind
from datadesk.shell.run_panel import PANEL_PATH, panel_notes
from phillyledger.manifest import ReleaseId, WithheldCells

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
2026-09-30 modern no_mergers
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
    "2026-09-30": "September 30, 2026",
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
CLOSING = RowKey.of(grid="lifecycle", line="closing_balance")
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
    "2026-09-30": ("2.1 `", Decimal("2.1")),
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
def checked_51() -> dict[str, CheckedEdition]:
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
    assert len(RUNS) == 51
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
    assert rows == {REVENUE: 715, EXPENSE: 714, LIFECYCLE: 204, BALANCES: 656}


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
    expenses = next(
        at for at, line in enumerate(lines) if line.text.endswith("EXPENSES AND OBLIGATIONS")
    )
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


LEGACY_SPAN = "2006-07-01 to 2010-06-30"


@pytest.mark.parametrize("change", ["prints_mergers", "no_vouchers"])
def test_the_expense_grid_follows_its_own_captions_alone(change: str) -> None:
    for end in ("2014-03-31", "2016-09-30", "2020-09-30", "2026-06-30"):
        edition = edition_of(end)
        page, page_two = pages_of(BY_EDITION[edition])
        changed = with_expense_captions_changed(page, change)
        doc = Document(versions()[edition].sha256, (changed, page_two))
        # The balance lines print under the expense captions, and their era of FY2007 to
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
    for edition, checked in checked_51().items():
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
            panel=panel_notes(REPO / PANEL_PATH, repo().records),
        )
    )
    assert isinstance(outcome, ReleasePlanned), outcome
    return outcome


def released(release: ReleasePlanned) -> tuple[ReleaseRow, ...]:
    (sha,) = [file.sha256 for file in release.plan.files if file.path == f"{DATASET}.parquet"]
    return decode_parquet(release.blobs[sha])


def cells_of(rows: tuple[ReleaseRow, ...]) -> Counter[tuple[str, str, str]]:
    return Counter((row.table, row.row_key, row.column) for row in rows)


def test_the_release_rows_keep_the_printed_cutoff() -> None:
    notes = tuple(note for file in repo().records.files for note in file.notes)
    rows = released(planned(checked_51(), notes))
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
    expense captions, which no lane takes. A word that ends left of the first lane, right
    before a word of that lane on its line, is that lane's: most grids print "July" left of the
    first month's values.
    """
    lanes = lanes_of(table, page)
    first, (left_edge, _) = next(iter(lanes.items()))
    (cut_page,) = cut.pages
    header = cut_page.header
    units = [at for at, line in enumerate(header) if line.text.endswith("Amounts in Millions")]
    captions = [
        line for line in header[units[-1] + 1 if units else 0 :] if search("[A-Za-z]", line.text)
    ]
    words: dict[str, list[str]] = {name: [] for name in lanes}
    for line in captions:
        for word, after in zip(line.words, (*line.words[1:], None), strict=True):
            overlaps = {
                name: min(word.box.x1, right) - max(word.box.x0, left)
                for name, (left, right) in lanes.items()
            }
            name = max(overlaps, key=lambda each: overlaps[each])
            if overlaps[name] > 0:
                words[name].append(word.text)
            elif after is not None and word.box.x1 <= left_edge < after.box.x1:
                words[first].append(word.text)
    return {name: normalize_space(" ".join(texts)) for name, texts in words.items()}


def cell_refs(cell: Cell) -> tuple[WordRef, ...]:
    return () if isinstance(cell, Blank) else cell.words


def test_each_column_of_the_cash_tables_publishes_the_words_printed_over_it() -> None:
    july = {"31": 0, "July 31": 0}
    for edition, checked in checked_51().items():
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
    assert july == {"31": 0, "July 31": 204}


def caption_of(table: Table, name: str) -> str:
    (caption,) = [column.caption for column in table.columns if column.name == name]
    return caption


def header_words(cut: CutPages, text: str) -> list[Word]:
    return [word for line in cut.pages[0].header for word in line.words if word.text == text]


def built(result: ParseResult) -> Table:
    assert isinstance(result, Parsed), result
    (table,) = result.tables
    return table


JULY_LEFT_OF_ITS_VALUES = (
    (edition_of("2012-03-31"), REVENUE),
    (edition_of("2015-03-31"), EXPENSE),
    (edition_of("2021-09-30"), EXPENSE),
)


def test_the_first_month_publishes_the_july_printed_left_of_its_values_and_no_other() -> None:
    for edition, table in JULY_LEFT_OF_ITS_VALUES:
        scan = SCAN_BY_EDITION.get(edition)
        result = parsed(edition, table) if scan is None else scan_parsed(edition, table)
        assert isinstance(result, Parsed)
        assert caption_of(built(result), "m01") == "July 31", edition
        (july,) = header_words(result.cuts[0], "July")
        pages = list(pages_of(BY_EDITION[edition]) if scan is None else scan_pages(scan))
        at = 1 if table == BALANCES else 0
        pages[at] = without(pages[at], lambda word, july=july: word == july)
        lost = Document(versions()[edition].sha256, tuple(pages))
        assert caption_of(built(parse(table, lost, context(edition, table))), "m01") == "31"


REVISED_BUDGET = tuple(
    edition_of(end) for end in ("2008-09-30", "2008-12-31", "2009-03-31", "2009-06-30")
)


def test_the_fy2009_budget_publishes_the_revised_printed_over_it_and_no_other() -> None:
    for edition in REVISED_BUDGET:
        caption = caption_of(scan_table(edition, REVENUE), "budget")
        assert caption == "Revised Budget Revenues", edition
    assert caption_of(scan_table(LEGACY_Q4, REVENUE), "budget") == "Budget Revenues"
    edition = edition_of("2008-12-31")
    result = scan_parsed(edition, REVENUE)
    assert isinstance(result, Parsed)
    (revised,) = header_words(result.cuts[0], "Revised")
    pages = list(scan_pages(SCAN_BY_EDITION[edition]))
    pages[0] = without(pages[0], lambda word: word == revised)
    lost = Document(versions()[edition].sha256, tuple(pages))
    caption = caption_of(built(parse(REVENUE, lost, context(edition, REVENUE))), "budget")
    assert caption == "Budget Revenues"


def test_no_ink_is_lost_on_the_102_pages() -> None:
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
    assert (words, shared) == (45_489, 1_793)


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
    assert len(BACKTICKS) + 1 == 13


def test_a_cash_value_under_the_floor_that_only_rounded_and_warn_checks_read_is_unpinned() -> None:
    edition = edition_of("2026-06-30")
    general = RowKey.of(grid="balances", line="general")
    faint = swaps_of(table_of(edition, BALANCES), {(general, "m01"): ("2,026.5", 80.0)})
    doc = Document(versions()[edition].sha256, as_ocr(pages_of(BY_EDITION[edition]), faint))
    documents = [run_parse_job(job(edition, t), doc, context(edition, t)) for t in TABLES]
    checked = checked_of(documents)[edition]
    at = (TableId(BALANCES), general, "m01")
    reading = [
        result
        for result in checked.report.results
        if at in {(o.table, o.row, o.column) for o in (result.total, *result.parts)}
    ]
    assert {(r.key.check_id, r.outcome, r.severity) for r in reading} == {
        ("funds_add_up", Outcome.PASS, Severity.BLOCK),
        ("closing_is_general", Outcome.PASS, Severity.WARN),
    }
    assert {r.bound for r in reading} == {Decimal("0.5"), Decimal("0.1")}
    (balances,) = [d for d in checked.parsed if d.table == BALANCES]
    (table,) = balances.tables
    (row,) = [row for row in table.rows if row.key == general]
    (ref,) = faint
    assert row.cells[0] == Amount(Decimal("2026.5"), "2,026.5", (ref,), SourceKind.OCR)
    assert [(f.code, f.page, f.message.split(":")[0]) for f in checked.gate.findings] == [
        ("unpinned_value", row.page, "m01")
    ]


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


SCAN_BY_EDITION = {run.edition: run for run in SCANS}
SCAN_COLUMNS = {
    "legacy": (*MONTHS, "total", "accrued", "under_over", "budget"),
    "with_mergers": (*MONTHS, "total", "vouchers_payable", "encumbrances", "mergers", "budget"),
    "with_year": (*MONTHS, "total"),
    "middle": COLUMNS["middle"],
    "no_mergers": COLUMNS["no_mergers"],
    "monthly": MONTHS,
    "fund_balances": MONTHS,
}
# QCASH-Q16, risk 6: the sideways page number prints in the margin, alone on a line or before
# a row's label, as "-40-", "41 Payroll" and the "49" beside Interfund Charges in FY2008 Q4.
PAGE_NUMBER = r"-?\d{1,2}-?"
PAGE_NUMBERS_OF_THE_SCANS = 45


def scan_pages(run: ScanRun) -> tuple[Page, ...]:
    return tuple(fixture_page(stem(run.edition, number)) for number in run.cash_pages)


def scan_document(run: ScanRun) -> Document:
    return Document(versions()[run.edition].sha256, scan_pages(run))


@cache
def scan_parsed(edition: str, table: str) -> ParseResult:
    return parse(table, scan_document(SCAN_BY_EDITION[edition]), context(edition, table))


def scan_eras(run: ScanRun) -> dict[str, str]:
    return {**dict(zip(PAGE_ONE, run.cash_eras, strict=True)), BALANCES: "fund_balances"}


def scan_table(edition: str, table: str) -> Table:
    result = scan_parsed(edition, table)
    assert isinstance(result, Parsed), (edition, table, result)
    (built,) = result.tables
    return built


def revenue_caption_words(page: Page) -> tuple[Word, frozenset[Word]]:
    """Return the Total caption of the revenue grid and the caption words right of it."""
    lines = lines_of(page)
    last = next(at for at, line in enumerate(lines) if line.text == "REVENUES")
    first = next(
        at
        for at, line in enumerate(lines)
        if search(r"(?:Actual|Projection)s? (?:as|thru|through)", line.text)
    )
    captions = words_of(lines[first + 1 : last])
    (total,) = (word for word in captions if word.text == "Total")
    return total, frozenset(word for word in captions if word.box.x0 > total.box.x1)


def with_scan_revenue_captions_of(edition: str, other: str) -> Document:
    """Swap the year captions of the revenue grid, moved so that the two Totals meet."""
    page = scan_pages(SCAN_BY_EDITION[edition])[0]
    total, own = revenue_caption_words(page)
    donor_total, donor = revenue_caption_words(scan_pages(SCAN_BY_EDITION[other])[0])
    dx, dy = total.box.x0 - donor_total.box.x0, total.box.top - donor_total.box.top
    return with_page_one_words(edition, own, donor, dx, dy)


def with_scan_expense_captions_of(edition: str, other: str) -> Document:
    """Swap the expense captions, moved so that the revenue Totals and the last captions meet."""
    page = scan_pages(SCAN_BY_EDITION[edition])[0]
    donor_page = scan_pages(SCAN_BY_EDITION[other])[0]
    own, donor = expense_captions(page), expense_captions(donor_page)
    dx = revenue_caption_words(page)[0].box.x0 - revenue_caption_words(donor_page)[0].box.x0
    dy = max(word.box.bottom for word in own) - max(word.box.bottom for word in donor)
    return with_page_one_words(edition, own, donor, dx, dy)


def with_page_one_words(
    edition: str, own: frozenset[Word], donor: frozenset[Word], dx: float, dy: float
) -> Document:
    """Put another page's words, moved by dx and dy, in place of `own` on a scan's cash page 1."""
    sha = versions()[edition].sha256
    page, page_two = scan_pages(SCAN_BY_EDITION[edition])
    start = len(page.words)
    given = tuple(
        replace(
            word,
            ref=replace(word.ref, doc_sha256=sha, page=page.number, index=start + at),
            box=replace(
                word.box,
                x0=word.box.x0 + dx,
                x1=word.box.x1 + dx,
                top=word.box.top + dy,
                bottom=word.box.bottom + dy,
            ),
        )
        for at, word in enumerate(sorted(donor, key=lambda w: w.ref.index))
    )
    words = (*(word for word in page.words if word not in own), *given)
    return Document(sha, (replace(page, words=words), page_two))


def test_each_scan_takes_its_cash_eras_from_its_captions() -> None:
    assert len(SCANS) == 26
    for run in SCANS:
        for table, era in scan_eras(run).items():
            result = scan_parsed(run.edition, table)
            assert isinstance(result, Parsed), (run.edition, table, result)
            built, (cut,) = scan_table(run.edition, table), result.cuts
            assert built.era == era, (run.edition, table)
            assert tuple(column.name for column in built.columns) == SCAN_COLUMNS[era]
            page = run.cash_pages[1] if table == BALANCES else run.cash_pages[0]
            assert built.pages == (page,), (run.edition, table)
            (bound_page,) = cut.pages
            assert bound_page.binding.era == era, (run.edition, table)
            bound = tuple(spec.name for spec, lane in bound_page.binding.columns if lane)
            assert bound == SCAN_COLUMNS[era], (run.edition, table)
    june, september = edition_of("2010-06-30"), edition_of("2010-09-30")
    for edition, donor, era, span in (
        (june, september, "middle", "2010-07-01 to 2016-06-30, not 2010-06-30"),
        (september, june, "legacy", f"{LEGACY_SPAN}, not 2010-09-30"),
    ):
        doc = with_scan_revenue_captions_of(edition, donor)
        result = parse(REVENUE, doc, context(edition, REVENUE))
        assert isinstance(result, Failed), (edition, result)
        assert [(f.severity, f.code, f.message) for f in result.findings] == [
            (Severity.BLOCK, "era_out_of_range", f"era {era} covers {span}")
        ], edition
        for table in (EXPENSE, LIFECYCLE, BALANCES):
            assert parse(table, doc, context(edition, table)) == scan_parsed(edition, table)
    # The balance lines print under the expense captions, so their era follows those captions
    # too (shape 11): `monthly`, which has no Total, under FY2011 Q1's, and `with_year` under
    # FY2010 Q4's.
    for edition, donor, era, span, balance_lines in (
        (
            june,
            september,
            "no_mergers",
            "2010-07-01 to now, not 2010-06-30",
            ("lane_unclaimed", "no column's caption is over 'Total'"),
        ),
        (
            september,
            june,
            "with_mergers",
            f"{LEGACY_SPAN}, not 2010-09-30",
            ("era_out_of_range", f"era with_year covers {LEGACY_SPAN}, not 2010-09-30"),
        ),
    ):
        doc = with_scan_expense_captions_of(edition, donor)
        result = parse(EXPENSE, doc, context(edition, EXPENSE))
        assert isinstance(result, Failed), (edition, result)
        assert [(f.severity, f.code, f.message) for f in result.findings] == [
            (Severity.BLOCK, "era_out_of_range", f"era {era} covers {span}")
        ], edition
        lifecycle = parse(LIFECYCLE, doc, context(edition, LIFECYCLE))
        assert isinstance(lifecycle, Failed), (edition, lifecycle)
        assert [(f.severity, f.code, f.message) for f in lifecycle.findings] == [
            (Severity.BLOCK, *balance_lines)
        ], edition
        for table in (REVENUE, BALANCES):
            assert parse(table, doc, context(edition, table)) == scan_parsed(edition, table)


def dated_cells(
    edition: str, parses: Mapping[str, Table]
) -> list[tuple[str, str, str, Kind, date]]:
    """Return the kind and period end that each stated cell of a scan's four tables takes.

    The cells are dated as `to_release_rows` dates them, by the scope that the edition's CUTOFF
    notes give, so the scans whose gates stop are dated too.
    """
    notes = tuple(note for file in repo().records.files for note in file.notes)
    found = []
    for table, built in parses.items():
        printed = frozenset(column.name for column in built.columns if column.printed)
        scope, _ = scope_for(versions()[edition], built.id, printed, notes)
        measures = measures_of(built, scope)
        for row in built.rows:
            for column in built.columns:
                meaning = measure_for(measures, row.key, column.name).meaning
                if isinstance(meaning, Stated):
                    end = period_of(meaning, scope).end
                    found.append((table, str(row.key), column.name, meaning.kind, end))
    return found


def scan_cells(edition: str) -> list[tuple[str, str, str, Kind, date]]:
    return dated_cells(edition, {table: scan_table(edition, table) for table in TABLES})


def scan_kind_and_end(
    table: str, key: str, column: str, fiscal_year: int, cutoff: date
) -> tuple[Kind, date]:
    if column in MONTHS:
        month = MONTHS.index(column) + 1
        opening = table == LIFECYCLE and key == str(OPENING)
        end = month_end(fiscal_year, month - 1 if opening else month)
        if opening and month == 1:
            end = date(fiscal_year - 1, 6, 30)
    elif table == LIFECYCLE and key == str(OPENING):
        end = date(fiscal_year - 1, 6, 30)
    else:
        end = date(fiscal_year, 6, 30)
    return (Kind.ACTUAL if end <= cutoff else Kind.PROJECTION), end


def scan_cell_kind_and_end(
    table: str, key: str, column: str, fiscal_year: int, cutoff: date
) -> tuple[str, date]:
    year_end = date(fiscal_year, 6, 30)
    match column:
        case "budget":
            return Kind.BUDGET, year_end
        case "estimate":
            return Kind.PROJECTION, year_end
        case "under_over":
            return DERIVED, year_end
        case _:
            return scan_kind_and_end(table, key, column, fiscal_year, cutoff)


def scan_printed_cells(edition: str) -> Counter[tuple[str, str, str]]:
    eras = scan_eras(SCAN_BY_EDITION[edition])
    return Counter(
        (table, str(row.key), column)
        for table in TABLES
        for row in scan_table(edition, table).rows
        for column in SCAN_COLUMNS[eras[table]]
    )


def test_every_scan_cash_month_is_actual_only_up_to_the_printed_cutoff() -> None:
    for run in SCANS:
        page = page_lines(scan_pages(run)[0])
        fiscal_year = fiscal_year_of(run.edition)
        assert printed_cutoff(page.lines, fiscal_year) == run.actual_through, run.edition
        assert run.printed_cutoff in " ".join(line.text for line in page.lines), run.edition
        cells = scan_cells(run.edition)
        assert {table for table, *_ in cells} == set(TABLES), run.edition
        stated = Counter((table, key, column) for table, key, column, _, _ in cells)
        printed = scan_printed_cells(run.edition)
        derived = Counter(cell for cell in printed.elements() if cell[2] == "under_over")
        assert stated + derived == printed, run.edition
        for table, key, column, kind, end in cells:
            expected = scan_cell_kind_and_end(table, key, column, fiscal_year, run.actual_through)
            assert (kind, end) == expected, (run.edition, table, key, column)
    june = {
        (table, key, kind)
        for table, key, column, kind, _ in scan_cells(edition_of("2008-06-30"))
        if column == "m12"
    }
    assert (LIFECYCLE, str(OPENING), Kind.ACTUAL) in june
    assert {kind for table, key, kind in june if key != str(OPENING)} == {Kind.PROJECTION}
    may = edition_of("2013-06-30")
    page_two = SCAN_BY_EDITION[may].cash_pages[1]
    found = [(f.severity, f.code, f.page) for f in scan_parsed(may, BALANCES).findings]
    assert (Severity.WARN, "cutoff_differs", page_two) in found
    balances = {kind for table, *_, kind, _ in scan_cells(may) if table == BALANCES}
    assert balances == {Kind.ACTUAL}


def without_cutoffs() -> RepoSnapshot:
    files = tuple(
        replace(file, notes=tuple(n for n in file.notes if n.kind is not NoteKind.CUTOFF))
        for file in repo().records.files
    )
    return replace(repo(), records=RepoRecords(files))


def test_a_scan_cutoff_that_no_record_explains_stops_its_edition() -> None:
    notes = [
        note
        for file in repo().records.files
        for note in file.notes
        if note.kind is NoteKind.CUTOFF and note.table in TABLES
    ]
    moved = {
        run.edition
        for run in SCANS
        if run.actual_through != date.fromisoformat(end_of(run.edition))
    }
    assert len(moved) == 8
    assert sorted((versions_by_sha()[n.doc_sha256], n.table) for n in notes) == sorted(
        (edition, table) for edition in (*moved, JUNE_2007) for table in TABLES
    )
    snapshot = without_cutoffs()
    for run in SCANS:
        doc = scan_document(run)
        heading = []
        for table in TABLES:
            result = parse(table, doc, context(run.edition, table, snapshot))
            found = [f for f in result.findings if f.code == "heading_mismatch"]
            heading.extend(
                (f.severity, f.page, run.actual_through.isoformat() in f.message) for f in found
            )
            assert [f.code for f in scan_parsed(run.edition, table).findings].count(
                "heading_mismatch"
            ) == 0
        expected = [(Severity.BLOCK, run.cash_pages[0], True)] * 4 if run.edition in moved else []
        assert heading == expected, run.edition


def test_june_2007_cash_is_actual_through_may() -> None:
    built = {}
    for table in TABLES:
        result = parsed_of_fy2007(JUNE_2007, table)
        assert isinstance(result, Parsed), (table, result)
        assert "heading_mismatch" not in {f.code for f in result.findings}, table
        (built[table],) = result.tables
    cells = dated_cells(JUNE_2007, built)
    assert {table for table, *_ in cells} == set(TABLES)
    may = date(2007, 5, 31)
    for table, key, column, kind, end in cells:
        expected = scan_cell_kind_and_end(table, key, column, 2007, may)
        assert (kind, end) == expected, (table, key, column)
    june = [(table, key, kind, end) for table, key, column, kind, end in cells if column == "m12"]
    actual = [(table, key, end) for table, key, kind, end in june if kind is Kind.ACTUAL]
    assert actual == [(LIFECYCLE, str(OPENING), may)]
    # Page 71 prints 16 lines of receipts, 15 of disbursements and 4 of the balance, and page 72
    # prints 10 of equity.
    year_end = date(2007, 6, 30)
    assert Counter((table, kind, end) for table, _, kind, end in june) == {
        (REVENUE, Kind.PROJECTION, year_end): 16,
        (EXPENSE, Kind.PROJECTION, year_end): 15,
        (LIFECYCLE, Kind.ACTUAL, may): 1,
        (LIFECYCLE, Kind.PROJECTION, year_end): 3,
        (BALANCES, Kind.PROJECTION, year_end): 10,
    }
    stated = {
        month: {(table, key) for table, key, column, *_ in cells if column == month}
        for month in MONTHS
    }
    assert all(rows == stated["m12"] for rows in stated.values())
    unexplained = without_cutoffs()
    for table in TABLES:
        doc = document_of_fy2007(JUNE_2007, table)
        found = parse(table, doc, context(JUNE_2007, table, unexplained)).findings
        assert [(f.severity, f.page, f.message) for f in found if f.code == "heading_mismatch"] == [
            (Severity.BLOCK, 71, "page 1 prints the cutoff 2007-05-31, and the scope is 2007-06-30")
        ], table


def test_the_release_rows_of_the_scans_keep_the_printed_cutoff() -> None:
    documents = [
        run_parse_job(job(run.edition, table), scan_document(run), context(run.edition, table))
        for run in SCANS
        for table in TABLES
    ]
    passed = {edition: each for edition, each in checked_of(documents).items() if each.gate.passed}
    assert len(passed) == 26
    notes = tuple(note for file in repo().records.files for note in file.notes)
    by_edition: dict[str, list[ReleaseRow]] = {}
    for row in released(planned(passed, notes)):
        by_edition.setdefault(row.edition_id, []).append(row)
    assert sorted(by_edition) == sorted(passed)
    spec = repo().catalog.dataset(DATASET)
    for edition, found in by_edition.items():
        cutoff, fiscal_year = SCAN_BY_EDITION[edition].actual_through, fiscal_year_of(edition)
        withheld = spec.withheld_in(passed[edition].version.edition)
        held = {(str(row), column) for row, column in withheld}
        printed = scan_printed_cells(edition)
        kept = Counter(cell for cell in printed.elements() if cell[1:] not in held)
        assert cells_of(tuple(found)) == kept, edition
        for row in found:
            expected = scan_cell_kind_and_end(
                row.table, row.row_key, row.column, fiscal_year, cutoff
            )
            assert (row.kind, row.period_end) == expected, (edition, row.table, row.row_key)


LEGACY_Q3, LEGACY_Q4 = "qcmr:2008-03-31:none", "qcmr:2008-06-30:none"
# Shape 11: a legacy scan prints the year's opening and closing under Total, July's opening and
# June's closing again, and each annual cell's measure names the month it repeats.
YEAR_BALANCES = {
    (str(OPENING), "m01"): True,
    (str(OPENING), "total"): False,
    (str(CLOSING), "m12"): True,
    (str(CLOSING), "total"): False,
}


def scan_checked(edition: str, snapshot: RepoSnapshot | None = None) -> CheckedEdition:
    doc = scan_document(SCAN_BY_EDITION[edition])
    documents = [
        run_parse_job(job(edition, table), doc, context(edition, table, snapshot))
        for table in TABLES
    ]
    return checked_of(documents, snapshot)[edition]


FY2010_Q4 = edition_of("2010-06-30")
# Page 70 of FY2010 Q4, top to bottom: the 11 revenue lines from Property Taxes to Total Current
# Revenue print a value under Under (Over), and the 5 lines below them print none.
UNDER_OVER_ROWS = tuple(
    RowKey.of(grid="revenue", line=line)
    for line in (
        "real_estate_tax",
        "wage_earnings_net_profits",
        "realty_transfer_tax",
        "sales_tax",
        "business_income_receipts_tax",
        "other_taxes",
        "locally_generated_non_tax",
        "other_governments",
        "pica_other_governments",
        "interfund_transfers",
        "total_current_revenue",
        "collection_of_prior_year_revenue",
        "other_fund_balance_adjustments",
        "non_revenue_receipts",
        "non_budget_items",
        "total_cash_receipts",
    )
)
UNDER_OVER_REASON = (
    "On page 70, the revenue grid's Under (Over) column does not follow its caption, which makes "
    "it Current Revenues less Total and Accrued. Seven lines print that figure with the opposite "
    "sign, Sales Tax prints (1.1) where it gives 0.6, Business Privilege Tax prints (12.5) where "
    "it gives 18.0, and Total Current Revenue prints (35.1), the sum of the column, where it "
    "gives 40.1. The owner left the column out on December 19, 2026 (decision 47)."
)
UNDER_OVER_WITHHELD = Withheld(UNDER_OVER_ROWS, ("under_over",), (FY2010_Q4,), UNDER_OVER_REASON)


def test_fy2010_q4_releases_every_cash_cell_but_its_under_over_column() -> None:
    checked = scan_checked(FY2010_Q4)
    assert checked.gate.passed, checked.gate.findings
    notes = tuple(note for file in repo().records.files for note in file.notes)
    release = planned({FY2010_Q4: checked}, notes)
    rows = released(release)
    printed = scan_printed_cells(FY2010_Q4)
    withheld = Counter((REVENUE, str(row), "under_over") for row in UNDER_OVER_ROWS)
    assert withheld <= printed
    assert cells_of(rows) == printed - withheld
    assert [row for row in rows if row.column == "under_over"] == []
    assert release.plan.manifest.withheld.cells == (
        WithheldCells(
            DATASET,
            tuple(str(row) for row in UNDER_OVER_ROWS),
            ("under_over",),
            (FY2010_Q4,),
            UNDER_OVER_REASON,
        ),
    )
    outcome = plan_release(
        ReleaseInputs(
            checked=(checked,),
            notes=notes,
            datasets=(replace(repo().catalog.dataset(DATASET), withheld=()),),
            previous=None,
            release_id=ReleaseId("2026.12.16"),
            created_at=CREATED,
            accepted_diff=None,
        )
    )
    assert isinstance(outcome, ReleasePlanned), outcome
    every = released(outcome)
    assert cells_of(every) == printed
    valued = {row.row_key: row.value is not None for row in every if row.column == "under_over"}
    assert [valued[str(row)] for row in UNDER_OVER_ROWS] == [True] * 11 + [False] * 5
    assert tuple(row for row in every if row.column != "under_over") == rows


def year_balances(rows: tuple[ReleaseRow, ...]) -> dict[tuple[str, str], bool]:
    return {
        (row.row_key, row.column): row.is_canonical
        for row in rows
        if row.edition_id == LEGACY_Q4
        and row.table == LIFECYCLE
        and (row.row_key, row.column) in YEAR_BALANCES
    }


def test_a_legacy_year_publishes_both_balances_and_marks_the_month_fresh_or_kept() -> None:
    notes = tuple(note for file in repo().records.files for note in file.notes)
    q3, q4 = scan_checked(LEGACY_Q3), scan_checked(LEGACY_Q4)
    first = planned({LEGACY_Q3: q3, LEGACY_Q4: q4}, notes)
    assert year_balances(released(first)) == YEAR_BALANCES
    failing = scan_checked(LEGACY_Q4, without_cutoffs())
    assert not failing.gate.passed
    previous = PreviousRelease(first.plan.manifest, released(first), "etag")
    for checked in ((q3,), (failing,)):
        outcome = plan_release(
            ReleaseInputs(
                checked=checked,
                notes=notes,
                datasets=(repo().catalog.dataset(DATASET),),
                previous=previous,
                release_id=ReleaseId("2026.12.17"),
                created_at=CREATED,
                accepted_diff=None,
            )
        )
        assert isinstance(outcome, ReleasePlanned), outcome
        assert year_balances(released(outcome)) == YEAR_BALANCES


# The last day of each edition's February, and the caption each cash page prints over it, which
# is "Feb 28" in a leap year but on page 1 of FY2008 Q3 and Q4 (design section 6.1).
LEAP_FEBRUARIES = {
    LEGACY_Q4: (date(2008, 2, 29), {69: "Feb 29", 70: "Feb 28"}),
    edition_of("2012-06-30"): (date(2012, 2, 29), {62: "Feb 28", 63: "Feb 28"}),
}


def test_a_february_caption_of_a_leap_year_dates_its_month_at_the_month_end() -> None:
    notes = tuple(note for file in repo().records.files for note in file.notes)
    checked = {edition: scan_checked(edition) for edition in LEAP_FEBRUARIES}
    assert all(each.gate.passed for each in checked.values())
    rows = released(planned(checked, notes))
    for edition, (end, captions) in LEAP_FEBRUARIES.items():
        run = SCAN_BY_EDITION[edition]
        printed = {
            page.number: set(findall(r"Feb\s+\d+", " ".join(line.text for line in lines_of(page))))
            for page in scan_pages(run)
        }
        assert printed == {page: {caption} for page, caption in captions.items()}, edition
        february = [row for row in rows if row.edition_id == edition and row.column == "m08"]
        assert {row.table for row in february} == set(TABLES), edition
        for row in february:
            assert row.page == run.cash_pages[1 if row.table == BALANCES else 0], row.table
            opening = (row.table, row.row_key) == (LIFECYCLE, str(OPENING))
            expected = (captions[row.page], date(end.year, 1, 31) if opening else end)
            assert (row.caption_printed, row.period_end) == expected, (edition, row.row_key)
    (closing,) = [
        result
        for result in checked[LEGACY_Q4].report.results
        if result.key.check_id == CLOSING_IS_GENERAL
        and {cell.column for cell in (result.total, *result.parts)} == {"m08"}
    ]
    assert closing.outcome is Outcome.PASS


def versions_by_sha() -> dict[str, str]:
    return {version.sha256: edition for edition, version in versions().items()}


@pytest.mark.parametrize(("printed", "damaged"), [("December", "Decemher"), ("31,", "32,")])
def test_a_damaged_printed_cutoff_is_a_finding(printed: str, damaged: str) -> None:
    run = SCAN_BY_EDITION[edition_of("2012-12-31")]
    page, page_two = scan_pages(run)
    (line,) = (line for line in lines_of(page) if line.text.startswith("Projection as of"))
    refs = {word.ref for word in line.words if word.text == printed}
    assert len(refs) == 1
    words = tuple(replace(w, text=damaged) if w.ref in refs else w for w in page.words)
    doc = Document(versions()[run.edition].sha256, (replace(page, words=words), page_two))
    for table in TABLES:
        result = parse(table, doc, context(run.edition, table))
        found = [
            (f.severity, f.code, f.page) for f in result.findings if f.code == "heading_mismatch"
        ]
        assert found == [(Severity.BLOCK, "heading_mismatch", page.number)], table
        (message,) = [f.message for f in result.findings if f.code == "heading_mismatch"]
        assert "names no day" in message and damaged in message, table


def test_page_2_must_print_the_captions_of_all_twelve_months() -> None:
    for end in ("2008-12-31", "2013-12-31"):
        run = SCAN_BY_EDITION[edition_of(end)]
        page, page_two = scan_pages(run)
        march = [w for w in page_two.words if w.text in ("Mar", "March") and w.box.top < 200]
        assert len(march) == 1, end
        bare = replace(page_two, words=tuple(w for w in page_two.words if w not in march))
        doc = Document(versions()[run.edition].sha256, (page, bare))
        result = parse(BALANCES, doc, context(run.edition, BALANCES))
        assert isinstance(result, Failed), (end, result)
        assert [f.code for f in result.findings] == ["balance_page_not_found"], end


def page_numbers(page: Page) -> frozenset[Word]:
    return frozenset(
        line.words[0] for line in lines_of(page) if fullmatch(PAGE_NUMBER, line.words[0].text)
    )


def test_no_page_number_of_a_scan_joins_a_cash_row() -> None:
    joined = []
    for run in SCANS:
        pages = scan_pages(run)
        numbers = [page_numbers(page) for page in pages]
        bare = tuple(
            replace(page, words=tuple(word for word in page.words if word not in found))
            for page, found in zip(pages, numbers, strict=True)
        )
        doc = Document(versions()[run.edition].sha256, bare)
        for table in TABLES:
            result = parse(table, doc, context(run.edition, table))
            assert isinstance(result, Parsed), (run.edition, table)
            original = scan_parsed(run.edition, table)
            assert [f.code for f in result.findings] == [f.code for f in original.findings]
            (built,) = result.tables
            original_table = scan_table(run.edition, table)
            assert values(built) == values(original_table), (run.edition, table)
            labels = [row.label.text for row in built.rows]
            assert labels == [row.label.text for row in original_table.rows], (run.edition, table)
        joined.append(sum(map(len, numbers)))
    assert sum(joined) == PAGE_NUMBERS_OF_THE_SCANS
    fy2008_q4 = scan_pages(SCAN_BY_EDITION[edition_of("2008-06-30")])[0]
    (margin,) = (word for word in page_numbers(fy2008_q4) if word.text == "49")
    (line,) = (line for line in lines_of(fy2008_q4) if margin in line.words)
    assert line.text.startswith("49 Interfund Charges")
    interfund = next(
        row
        for row in scan_table(edition_of("2008-06-30"), EXPENSE).rows
        if "Interfund" in row.label.text
    )
    assert margin.ref not in {ref for cell in interfund.cells for ref in cell_refs(cell)}


APPROPRIATION = RowKey.of(grid="expense", line="current_year_appropriation")
LABOR_PROVISION = RowKey.of(grid="expense", line="provision_for_labor_obligations")
TOTAL_DISBURSEMENTS = RowKey.of(grid="expense", line="total_disbursements")
PRIOR_YEAR_LINES = (
    RowKey.of(grid="expense", line="prior_year_encumbrances"),
    RowKey.of(grid="expense", line="prior_year_vouchers_payable"),
)


def test_the_provision_for_labor_obligations_of_fy2013_adds_into_total_disbursements() -> None:
    # Pages 65 and 80 print "Other Adj. - Provision for Labor Obligations" under Current Year
    # Appropriation, outside its classes, and TOTAL DISBURSEMENTS adds it. FY2013 Q3's June
    # prints 214.8 + 43.0 + 3.5 + 27.5 = 288.8, and its Total 3,441.3 + 43.0 + 69.6 + 99.5,
    # which is 3,653.5 within the 0.05 a printed number may round.
    for end in ("2013-03-31", "2013-06-30"):
        table = scan_table(edition_of(end), EXPENSE)
        (row,) = (row for row in table.rows if "Labor Obligations" in row.label.text)
        assert (row.key, row.parent) == (LABOR_PROVISION, TOTAL_DISBURSEMENTS), end
    got = values(scan_table(edition_of("2013-03-31"), EXPENSE))
    classes = [
        row.key
        for row in scan_table(edition_of("2013-03-31"), EXPENSE).rows
        if row.parent == APPROPRIATION
    ]
    for column, (appropriation, provision, total) in {
        "m12": ("214.8", "43.0", "288.8"),
        "total": ("3441.3", "43.0", "3653.5"),
    }.items():
        assert got[(APPROPRIATION, column)] == Decimal(appropriation)
        assert got[(LABOR_PROVISION, column)] == Decimal(provision)
        assert got[(TOTAL_DISBURSEMENTS, column)] == Decimal(total)
        by_class = sum(got[(key, column)] or Decimal(0) for key in classes)
        assert abs(by_class - Decimal(appropriation)) <= Decimal("0.05") * (len(classes) + 1)
        lines = sum(got[(key, column)] or Decimal(0) for key in PRIOR_YEAR_LINES)
        by_line = Decimal(appropriation) + Decimal(provision) + lines
        assert abs(by_line - Decimal(total)) <= Decimal("0.05") * 5


def test_fy2013_q3_asks_no_estimate_of_the_provision_for_labor_obligations() -> None:
    # Page 65 prints nothing past the provision's Total, as it prints nothing past the Total of
    # the two prior-year lines, so the estimate's sum holds only in the lines that print one.
    edition = edition_of("2013-03-31")
    doc = scan_document(SCAN_BY_EDITION[edition])
    documents = [run_parse_job(job(edition, t), doc, context(edition, t)) for t in TABLES]
    (checked,) = checked_of(documents).values()
    estimated = {
        result.key.row
        for result in checked.report.results
        if result.key.check_id == "estimate_adds_total_and_accruals"
    }
    assert APPROPRIATION in estimated
    assert LABOR_PROVISION not in estimated
    assert [r.key.row for r in checked.gate.blocking if r.key.row == LABOR_PROVISION] == []

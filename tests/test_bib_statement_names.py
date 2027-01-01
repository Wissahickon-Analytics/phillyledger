import os
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
from json import loads
from pathlib import Path
from typing import Any, NamedTuple

import pyarrow.parquet as pq
import pytest
from packages.datadesk.tests.core.editions import repo
from pyarrow import BufferReader
from tests.bib_statements import (
    BOOKS,
    DATASET,
    SCHEDULE,
    SUMMARY,
    SUMMARY_FIXTURES,
    TABLES,
    VALUES,
    books,
    checked,
    edition,
    every_book,
    evidence,
    lines_of,
    parsed,
    statement_page,
    tables_of,
)
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique
from tests.test_registry_data import REPO, registry
from tests.test_tax_names import listed_differences, number_in, pages_cited, settled

from checkedtables.cells import Amount, Blank, Cell, Dash
from checkedtables.table import RowKey, Table, TableId
from datadesk.core.context import Parsed
from datadesk.core.records import NoteKind
from datadesk.core.registry.model import Resolved
from datadesk.core.registry.resolve import resolve_fund
from datadesk.core.release.plan import edition_rows
from datadesk.core.release.rows import ReleaseRow
from datadesk.core.vintage import select_canonical

OLD_KINDS = {SUMMARY: "operating_fund_summary", SCHEDULE: "operating_revenue_schedule"}
OLD_CELLS_AND_ROWS = {SUMMARY: (34_875, 6_309), SCHEDULE: (36_261, 6_178)}
OLD_COLUMNS = dict(
    zip(
        (
            "Actual",
            "Original Budget",
            "Current Estimate",
            "Budget",
            "Increase (Decrease)",
            "Percent Change",
        ),
        VALUES,
        strict=True,
    )
)
FIELDS = ("edition", "page", "fund", "category", "top", "label", *VALUES)
STATEMENTS = {SUMMARY: 215, SCHEDULE: 546}


# The captions of the six columns, with the fiscal year each names less the book's own.
CAPTIONS = {
    "actual": ("FY {} ACTUAL", -2),
    "original_budget": ("FISCAL {} ORIGINAL BUDGET", -1),
    "current_estimate": ("FISCAL {} CURRENT ESTIMATE", -1),
    "budget": ("FY {} BUDGET", 0),
    "increase": ("OVER / (UNDER) FY {} AMOUNT", -1),
    "percent": ("OVER / (UNDER) FY {} %", -1),
}
# Fact 2 of docs/plans/step-11.md: the pages whose captions print something else.
MISPRINTS = {
    SUMMARY: {(2018, 21): {"increase": "OVER / (UNDER) FY 2017 ``"}},
    SCHEDULE: {
        (2023, 70): {
            "increase": "OVER / (UNDER) FY 2021 AMOUNT",
            "percent": "OVER / (UNDER) FY 2021 %",
        }
    },
}


class Shown(NamedTuple):
    page: int
    printed: str
    value: Decimal


Line = tuple[str, str]
RESTATED_FIELDS = (
    "edition",
    "table",
    "row",
    "page",
    "original_budget",
    "budget_page",
    "budget",
)
# The lines whose original budget is the budget that the book before prints for them.
UNCHANGED = {SUMMARY: 5_254, SCHEDULE: 5_023}
OPENING = {"line=fund_balance_prior_june_30", "line=adjusted_fund_balance_prior_june_30"}


def baseline_path(table: str) -> Path:
    return REPO / f"docs/evidence/baseline/{table}_2026.08.02.tsv"


def scale_of(column: str) -> int:
    """Return what the old release multiplies a printed number of the column by."""
    return 1 if column == "percent" else 1000


def baseline_lines(book: str, cells: Iterable[dict[str, Any]]) -> Iterator[str]:
    """Yield each old row with the height of its line on the page, then the year of each column."""
    rows: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    years: set[tuple[str, int]] = set()
    for cell in cells:
        rows[cell["source_page"], cell["row_index"]].append(cell)
        column = OLD_COLUMNS[cell["column_tag"]]
        years.add((column, cell["value_year"]))
        unit = None if column == "percent" else "USD"
        printed = None if cell["value"] is None else Decimal(str(cell["value"])) / scale_of(column)
        assert (number_in(cell["value_text"]), cell["value_unit"]) == (printed, unit), cell
    for (page, _), row in sorted(rows.items()):
        ((fund, category, label),) = {
            (cell["ctx_fund"], cell.get("ctx_revenue_category") or "", cell["label"])
            for cell in row
        }
        texts = unique((OLD_COLUMNS[cell["column_tag"]], cell["value_text"]) for cell in row)
        assert all(texts.values()), row
        top = min(cell["bbox_y0"] for cell in row)
        printed = (texts.get(column, "") for column in VALUES)
        yield "\t".join((book, str(page), fund, category, f"{top:.0f}", label, *printed))
    dated = unique((column, str(year)) for column, year in years)
    yield "\t".join((book, "", "", "", "", "value_year", *(dated[column] for column in VALUES)))


def baseline_bytes(folder: Path, table: str) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    shas = {each["path"]: each["sha256"] for each in loads(manifest)["artifacts"]}
    lines: list[str] = ["\t".join(FIELDS)]
    held = 0
    for year in BOOKS:
        path = f"resolved/budget_in_brief_adopted_fy{year % 100:02d}/geometric.parquet"
        content = (data / path).read_bytes()
        assert sha256(content).hexdigest() == shas[path], path
        old = pq.read_table(BufferReader(content)).to_pylist()
        cells = [cell for cell in old if cell["table_type"] == OLD_KINDS[table]]
        held += len(cells)
        lines += baseline_lines(edition(year), cells)
    assert (held, len(lines) - 1 - len(BOOKS)) == OLD_CELLS_AND_ROWS[table]
    return "".join(f"{line}\n" for line in lines).encode()


@pytest.mark.parametrize("table", TABLES)
def test_the_baseline_is_the_pinned_old_release(table: str) -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder), table) == baseline_path(table).read_bytes()


def instance_of(row: dict[str, str]) -> str:
    """Return the table instance that an old row's fund and category name."""
    name, year = row["fund"], int(row["edition"][4:8])
    if name in ("All", "All Funds"):
        return "fund=all"
    found = resolve_fund(registry(), name, None, year)
    assert isinstance(found, Resolved), row
    category = f"|category={row['category'].lower().replace(' ', '_').replace('-', '_')}"
    return f"fund={found.entity_id}" + (category if row["category"] else "")


def old_rows(table: str) -> tuple[dict[str, list[dict[str, str]]], dict[str, dict[str, str]]]:
    header, *lines = (
        line.split("\t") for line in baseline_path(table).read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == FIELDS
    rows: dict[str, list[dict[str, str]]] = defaultdict(list)
    years: dict[str, dict[str, str]] = {}
    for line in lines:
        row = dict(zip(FIELDS, line, strict=True))
        if row["page"]:
            rows[row["edition"]].append(row)
        else:
            years[row["edition"]] = row
    return rows, years


def released(year: int, table: str) -> dict[tuple[int, str, str], dict[str, ReleaseRow]]:
    """Return the release rows of a table of a book by page, instance and row key."""
    rows: dict[tuple[int, str, str], dict[str, ReleaseRow]] = defaultdict(dict)
    for row in edition_rows(books()[year], repo().catalog.dataset(DATASET), ()):
        if row.table == table:
            rows[row.page, row.table_instance, row.row_key][row.column] = row
    return rows


def top_of(row: ReleaseRow) -> float:
    return float(row.box.split(",")[1])


def compared(table: str) -> tuple[int, Counter[str], dict[str, set[tuple[str, str]]]]:
    """Hold each cell to the old release both ways, and count each listed difference.

    An old row and a new one are one line of a page when each cell that both hold stands at one
    height on the page and they have one fund and category. With the counts comes each edition
    and page that shows a difference.
    """
    old, years = old_rows(table)
    cells = 0
    differences: Counter[str] = Counter()
    shown_on: dict[str, set[tuple[str, str]]] = defaultdict(set)

    def differ(own: ReleaseRow, column: str, field: str, prints: str, held: str) -> None:
        at = own.edition_id, f"{own.table}|{own.table_instance}", own.row_key, column
        found = settled(table, at, field, prints, held)
        differences[found] += 1
        shown_on[found].add((own.edition_id, str(own.page)))

    def left_out(theirs: dict[str, str], printed: list[str]) -> None:
        for column in printed:
            at = theirs["edition"], f"{table}|{instance_of(theirs)}", theirs["label"], column
            found = settled(table, at, "old_row", "", theirs[column])
            differences[found] += 1
            shown_on[found].add((theirs["edition"], theirs["page"]))

    for year in BOOKS:
        new = released(year, table)
        met = set()
        for theirs in old[edition(year)]:
            printed = [column for column in VALUES if theirs[column]]
            found = [
                key
                for key, line in new.items()
                if key[0] == int(theirs["page"])
                and all(abs(top_of(line[each]) - int(theirs["top"])) < 2 for each in printed)
            ]
            if not found:
                left_out(theirs, printed)
                cells += len(printed)
                continue
            (key,) = found
            assert (key[1], key in met) == (instance_of(theirs), False), theirs
            met.add(key)
            first = new[key]["actual"]
            if first.label_printed != theirs["label"]:
                differ(first, "label", "label", first.label_printed, theirs["label"])
            for column, own in new[key].items():
                prints, held = own.printed or "", theirs[column]
                if not held:
                    differ(own, column, "cell", prints, "")
                    continue
                cells += 1
                assert prints == held, (own, held)
                number = number_in(held)
                if number is None:
                    assert own.value in (0, None), own
                    if own.value is not None:
                        differ(own, column, "value", "-", "")
                else:
                    assert own.value == number * scale_of(column), (own, held)
                if column == "percent":
                    assert own.unit == "percent", own
                    differ(own, column, "unit", prints, "")
                else:
                    assert own.unit == "USD", own
                if own.value_year != (dated := int(years[own.edition_id][column])):
                    assert dated - own.value_year == 1, own
                    differ(own, column, "value_year", prints, "a year later")
        for key in new.keys() - met:
            for column, own in new[key].items():
                differ(own, column, "row", own.printed or "", "")
    return cells, differences, shown_on


@pytest.mark.enable_socket
@pytest.mark.parametrize("table", TABLES)
def test_every_cell_matches_the_old_release(table: str) -> None:
    cells, differences, shown_on = compared(table)
    assert cells == OLD_CELLS_AND_ROWS[table][0]
    assert differences == {line["id"]: int(line["cells"]) for line in listed_differences(table)}
    assert [each for each, page in pages_cited(table).items() if page not in shown_on[each]] == []


@pytest.mark.enable_socket
def test_every_text_book_passes_its_gate_and_each_scan_waits_for_its_pages() -> None:
    assert sorted(every_book()) == list(range(2009, 2028))
    codes = {
        year: ({finding.code for finding in book.gate.findings}, book.gate.passed)
        for year, book in every_book().items()
    }
    assert codes == {
        year: (set(), True) if year in BOOKS else ({"not_parsed"}, False) for year in codes
    }


@pytest.mark.enable_socket
def test_the_failing_sums_are_the_ones_that_their_pages_print() -> None:
    failed = Counter()
    for year, book in books().items():
        assert book.gate.blocking == ()
        for result, _ in book.gate.covered:
            pages = sorted({each.page for each in (result.total, *result.parts)})
            shown = (
                result.key.check_id,
                "|".join(f"{name}={value}" for name, value in result.key.table.instance),
                str(result.key.row),
                result.key.column,
                str(result.residual),
                ",".join(map(str, pages)),
            )
            failed[edition(year), *shown] += 1
    fields = ("edition", "check", "instance", "row", "column", "residual", "pages")
    assert failed == Counter(
        tuple(line[field] for field in fields) for line in evidence("step-11/failing-sums.tsv")
    )


def money(cell: Cell) -> Decimal:
    """Return an amount, or zero for a dash or a blank cell, which every sum reads as nothing."""
    match cell:
        case Amount():
            return cell.printed
        case Dash() | Blank():
            return Decimal(0)
        case _:
            raise AssertionError(cell)


def printed_of(cell: Cell) -> str:
    return cell.text if isinstance(cell, Amount | Dash) else ""


def column_shown(tables: Iterable[Table], column: str) -> dict[Line, Shown]:
    shown = {}
    for table in tables:
        at = [each.name for each in table.columns].index(column)
        for row in lines_of(table):
            cell = row.cells[at]
            line = f"{table.id}", str(row.key)
            assert line not in shown, line
            shown[line] = Shown(row.page, printed_of(cell), money(cell))
    return shown


def restated(
    before: dict[Line, Shown], after: dict[Line, Shown]
) -> tuple[dict[Line, tuple[Shown, Shown]], dict[Line, tuple[str, Shown]]]:
    """Return each line whose two amounts differ, and each that one of the two books lacks."""
    differ = {
        line: (after[line], before[line])
        for line in before.keys() & after.keys()
        if before[line].value != after[line].value
    }
    alone = {line: ("gone", before[line]) for line in before.keys() - after.keys()}
    alone |= {line: ("new", after[line]) for line in after.keys() - before.keys()}
    return differ, alone


def listed_line(change: dict[str, str], line: Line, statements: set[str]) -> bool:
    """Whether a listed change is of a line, whose statement one or both of two books print."""
    instance, key = line
    name, _, parts = instance.partition("|")
    if instance not in statements:
        return (change["table"], change["instance"], change["rows"]) == (name, parts, "*")
    return (
        change["table"] == name
        and change["instance"] in ("*", parts)
        and key in change["rows"].split(",")
    )


@pytest.mark.enable_socket
@pytest.mark.parametrize("table", TABLES)
def test_the_original_budget_is_the_budget_of_the_book_before(table: str) -> None:
    found: set[tuple[str, ...]] = set()
    shown_on: dict[int, list[str]] = defaultdict(list)
    listed = evidence("step-11/new-lines.tsv")
    equal = 0
    for year in BOOKS:
        if year - 1 not in BOOKS:
            continue
        before = column_shown(tables_of(books()[year - 1], table), "budget")
        after = column_shown(tables_of(books()[year], table), "original_budget")
        differ, alone = restated(before, after)
        equal += len(before.keys() & after.keys()) - len(differ)
        both = {name for name, _ in before} & {name for name, _ in after}
        for (instance, key), (mine, theirs) in differ.items():
            place = edition(year), instance, key
            found.add((*place, str(mine.page), mine.printed, str(theirs.page), theirs.printed))
        for line, (change, shown) in alone.items():
            (at,) = [
                at
                for at, each in enumerate(listed)
                if (each["edition"], each["change"]) == (edition(year), change)
                and listed_line(each, line, both)
            ]
            shown_on[at].append(str(shown.page))
    assert found == {
        tuple(line[field] for field in RESTATED_FIELDS)
        for line in evidence("step-11/restated.tsv")
        if line["table"].startswith(table)
    }
    assert equal == UNCHANGED[table]
    for at, each in enumerate(listed):
        if each["table"] == table:
            assert len(shown_on[at]) == int(each["lines"]), each
            assert each["page"] in shown_on[at], each


# The lines that hold one amount of one budget year and are two: the total that FY2018 prints a
# second time (BIB-Q71), the aid of two acts, a source that FY2024 joins to another, and the PICA
# City Account, which FY2027 prints as two sources with a Subtotal. new-lines.tsv has each.
_GRANTS = "fund=phl_fund_grants_revenue|category=revenue_from_other_governments"
_AVIATION = "fund=phl_fund_aviation|category=revenue_from_other_governments"
_ARPA = "agency=phl_dept_aviation|label=crrsa and arpa grants|refine=federal"
_ARPA_AND_SECURITY = (
    "agency=phl_dept_aviation|label=crrsa arpa grants and airport security projects|refine=federal"
)
TWO_LINES = {
    (2017, _GRANTS, "line=subtotal", "line=summary_total"),
    (2018, _GRANTS, "line=summary_total", "line=subtotal"),
    (2022, _AVIATION, "agency=phl_dept_aviation|label=cares act|refine=federal", _ARPA),
    (2023, _AVIATION, _ARPA, _ARPA_AND_SECURITY),
    (2023, _AVIATION, "agency=phl_dept_aviation|line=subtotal", _ARPA_AND_SECURITY),
    (
        2026,
        "fund=phl_fund_general|category=revenue_from_other_governments",
        "label=pica city account",
        "agency=phl_pennsylvania_intergovernmental_cooperation_authority|line=subtotal",
    ),
}


def two_keys(rows: Iterable[ReleaseRow]) -> set[tuple[int, str, str, str]]:
    """Return each two keys that one amount of a budget year stands under in a schedule.

    One is a line of the year's own book that the next book does not print, and the other a line
    of the next book that the year's own does not print, whose original budget is that budget.
    """
    printed: dict[str, dict[tuple[int, str, str], Decimal | None]] = {
        "budget": {},
        "original_budget": {},
    }
    for row in rows:
        if row.table == SCHEDULE and row.column in printed:
            printed[row.column][row.value_year, row.table_instance, row.row_key] = row.value
    own, following = printed["budget"], printed["original_budget"]
    return {
        (year, schedule, key, other)
        for year, schedule, key in own.keys() - following.keys()
        for its_year, its_schedule, other in following.keys() - own.keys()
        if (its_year, its_schedule) == (year, schedule)
        and own[year, schedule, key]
        and own[year, schedule, key] == following[year, schedule, other]
    }


@pytest.mark.enable_socket
def test_no_source_has_two_keys_for_one_budget_year() -> None:
    catalog = repo().catalog.dataset(DATASET)
    rows = [row for book in books().values() for row in edition_rows(book, catalog, ())]
    assert two_keys(rows) == TWO_LINES


def test_a_source_whose_owner_is_renamed_is_one_row_of_its_budget_year() -> None:
    catalog = repo().catalog.dataset(DATASET)
    rows = [
        row
        for year in (2025, 2026)
        for row in edition_rows(
            checked(parsed(SCHEDULE, year, statement_page(year, 34))), catalog, ()
        )
    ]
    assert two_keys(rows) == set()
    grant = "agency=phl_dept_streets|label=county liquid fuels tax grant|refine=state"
    assert {(row.edition_id, row.row_key, row.entity_id) for row in rows} == {
        (edition(2025), grant, "phl_group_streets_sanitation"),
        (edition(2026), grant, "phl_dept_streets"),
        (edition(2025), "line=total", None),
        (edition(2026), "line=total", None),
    }
    assert [
        (row.edition_id, row.row_key, row.value)
        for row in select_canonical(catalog.vintage, rows, {})
        if row.is_canonical
        and (row.value_year, row.column) in ((2025, "budget"), (2025, "original_budget"))
    ] == [
        (edition(2026), grant, Decimal(10_524_000)),
        (edition(2026), "line=total", Decimal(10_524_000)),
    ]


def test_one_label_under_two_funds_is_two_lines() -> None:
    of = parsed(SUMMARY, 2018, statement_page(2018, SUMMARY_FIXTURES[2018]))
    (general,) = tables_of(checked(of), SUMMARY)
    water = replace(general, id=TableId(SUMMARY, (("fund", "phl_fund_water"),)))
    (at,) = [at for at, row in enumerate(general.rows) if row.key == RowKey.of(line="taxes")]
    taxes = general.rows[at]
    assert taxes.label.text == "Taxes"

    def with_taxes(table: Table, amount: int) -> Table:
        cells = tuple(
            replace(cell, printed=Decimal(amount)) if isinstance(cell, Amount) else cell
            for cell in taxes.cells
        )
        rows = (*table.rows[:at], replace(taxes, cells=cells), *table.rows[at + 1 :])
        return replace(table, rows=rows)

    before = column_shown((with_taxes(general, 1), with_taxes(water, 2)), "budget")
    after = column_shown((with_taxes(general, 1), with_taxes(water, 3)), "budget")
    differ, alone = restated(before, after)
    assert {line: (new.value, old.value) for line, (new, old) in differ.items()} == {
        (f"{SUMMARY}|fund=phl_fund_water", "line=taxes"): (3, 2)
    }
    assert alone == {}
    _, gone = restated(before, column_shown((with_taxes(general, 1),), "budget"))
    assert {line[0] for line in gone} == {f"{SUMMARY}|fund=phl_fund_water"}


@pytest.mark.enable_socket
@pytest.mark.parametrize("table", TABLES)
def test_every_caption_names_its_period(table: str) -> None:
    misprinted: dict[tuple[int, int], dict[str, str]] = defaultdict(dict)
    pages = 0
    for year, book in books().items():
        for document in book.parsed:
            if document.table != table:
                continue
            assert isinstance(document.result, Parsed)
            for page in (page for cut in document.result.cuts for page in cut.pages):
                printed = {name: text for name, text in page.binding.captions if name in VALUES}
                assert set(printed) == set(VALUES), (year, page.number)
                pages += 1
                for name, (caption, back) in CAPTIONS.items():
                    if printed[name] != caption.format(year + back):
                        misprinted[year, page.number][name] = printed[name]
        for line in released(year, table).values():
            for name, row in line.items():
                own = CAPTIONS["budget" if name in ("increase", "percent") else name][1]
                assert row.value_year == year + own - (row.row_key in OPENING), row
    assert pages == STATEMENTS[table]
    assert misprinted == MISPRINTS[table]
    noted = {
        (note.table, note.page)
        for file in repo().records.files
        for note in file.notes
        if note.kind is NoteKind.HEADER_MISPRINT and note.table == table
    }
    assert noted == {(table, page) for _, page in MISPRINTS[table]}


@pytest.mark.enable_socket
@pytest.mark.parametrize("table", TABLES)
def test_every_statement_is_on_its_pages(table: str) -> None:
    listed = [line for line in evidence("step-11/pages.tsv") if line["table"] == table]
    assert len(listed) == STATEMENTS[table]
    found = Counter(
        (edition(year), str(row.page), *(value for _, value in each.id.instance))
        for year, book in books().items()
        for each in tables_of(book, table)
        for row in lines_of(each)
    )
    assert found == {
        tuple(line[field] for field in ("edition", "page", "fund", "category") if line[field]): int(
            line["rows"]
        )
        for line in listed
    }
    for line in listed:
        document = books()[int(line["edition"][4:8])].parsed[0].doc
        (page,) = [page for page in document.pages if page.number == int(line["page"])]
        assert line["printed"] in {word.text for word in page.words}, line

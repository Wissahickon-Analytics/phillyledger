import os
import re
from collections import Counter
from decimal import Decimal
from functools import cache
from hashlib import sha256
from json import loads
from pathlib import Path
from typing import Any, NamedTuple

import pyarrow.parquet as pq
import pytest
from packages.datadesk.tests.core.editions import checked_of
from pyarrow import BufferReader
from tests.test_bib_history_checks import CHANGES, books_of, parsed_document
from tests.test_bib_history_rows import (
    BOOKS,
    GRAND_TOTAL,
    SEAMS,
    edition,
    filed_headings,
    repo,
    table,
)
from tests.test_positions_names import (
    ARCHIVE,
    MANIFEST_SHA256,
    OLD_RELEASE,
    as_number,
    spaced,
    unique,
)
from tests.test_positions_release import cuts_in, measures_of, scope_of
from tests.test_registry_data import versions

from checkedtables.cells import Amount, Blank, Unreadable
from checkedtables.table import RowKind
from checkedtables.text import normalize_label
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.records import label_printed
from datadesk.core.release.proof import proof_of
from datadesk.core.release.rows import ReleaseRow, to_release_rows
from datadesk.core.tables.bib_history import ERAS

REPO = Path(__file__).parents[1]
BASELINE = REPO / "docs" / "evidence" / "baseline" / "bib_history_2026.08.02.tsv"
RESOLVED = REPO / "docs" / "evidence" / "resolved" / "bib_history.tsv"
TABLE_TYPE = "general_fund_obligation_history"
COLUMNS = {
    ("prior2_year_final", "Prior Actual Obligations"): "prior_actual",
    ("increase_decrease", "Prior Increase"): "prior_increase",
    ("prior_year_budget", "Prior Adopted Budget"): "prior_adopted",
    ("increase_decrease", "Estimate Increase"): "estimate_increase",
    ("prior_year_estimate", "Estimated Obligations"): "estimate",
    ("increase_decrease", "Budget Increase"): "budget_increase",
    ("budget_estimate", "Budget"): "budget",
}
HEADER = ("edition", "entity_id", "entity_qualifier", "page", "label", *COLUMNS.values())
GENERAL_FUND = "phl_general_fund"
CLASSES = {
    "personal services": "phl_class_personal_services",
    "pers svcs emp benefits": "phl_class_employee_benefits",
    "purchase of services": "phl_class_purchase_of_services",
    "materials supplies and equip": "phl_class_materials_supplies_equipment",
    "contrib indemnities and taxes": "phl_class_contributions_indemnities_taxes",
    "payments to other funds": "phl_class_payments_to_other_funds",
    "advances and other misc payments": "phl_class_advances_miscellaneous_payments",
    "advances and miscellaneous payments": "phl_class_advances_miscellaneous_payments",
    "debt service": "phl_class_debt_service",
}
CPOC = "phl_dept_citizens_police_oversight_commission"
CPOC_UNDER_MANAGING_DIRECTOR = "phl_managing_director_citizens_police_oversight_commission"
# Fact 12: the old ids that name another entity than the new key's, by book.
STREETS = "phl_dept_streets"
RENAMED = {
    (edition(2009), "phl_dept_commerce"): "phl_group_city_representative_commerce",
    **{(edition(year), "phl_dept_streets_transportation"): STREETS for year in (2015, 2016, 2017)},
    **{(edition(year), STREETS): "phl_group_streets_sanitation" for year in range(2018, 2026)},
    **{(edition(year), CPOC): CPOC_UNDER_MANAGING_DIRECTOR for year in range(2023, 2026)},
}
# The FY2026 and FY2027 books print Citizens Police Oversight Commission twice, once on its own
# and once under the Managing Director, and the old release files both blocks under one id.
PAGED = {
    (edition(2026), CPOC, 81): CPOC_UNDER_MANAGING_DIRECTOR,
    (edition(2027), CPOC, 84): CPOC_UNDER_MANAGING_DIRECTOR,
}
RESOLVED_HEADER = (
    "clause",
    "edition",
    "row",
    "column",
    "page",
    "other",
    "other_column",
    "other_page",
    "printed",
    "other_printed",
    "kind",
    "note",
    "read_by",
)
KINDS = {"zero_line", "renamed", "restated", "blank", "missed", "unread", "corrected"}
OLD = "release 2026.08.02"
Cell = tuple[str, str, str]
PAIRED = {
    (year, absent): present
    for _, *sides in SEAMS
    for (year, _, _, present), (_, _, _, absent) in (sides, sides[::-1])
}


# The rows of the obligation history that release 2026.08.02 holds of each book (fact 13).
OLD_ROWS = {
    **dict(
        zip(
            BOOKS,
            (276, 275, 276, 289, 287, 294, 273, 273, 274, 270, 272, 273, 299, 298),
            strict=True,
        )
    ),
    **{2011: 263, 2012: 262, 2013: 261, 2014: 259, 2015: 252},
}
# The old release read the five scans through Textract, into a file of their own.
SCANNED = (2011, 2012, 2013, 2014, 2015)
# Fact 13: the one cell of the old release with a text and no value, by book, id, qualifier
# and column.
OLD_NULLS = {(edition(2014), "phl_dept_board_of_ethics", "total", "estimate"): ". 908,942"}


LABELED = REPO / "docs" / "evidence" / "labeled" / "bib_history.tsv"
LABELED_HEADER = (
    "edition",
    "sha256",
    "page",
    "heading",
    "row_label",
    "place",
    "fiscal_year",
    "caption",
    "value",
    "read_by",
)
FIVE = ("prior_actual", "estimate_increase", "estimate", "budget_increase", "budget")
# Fact 5: the columns of each labeled book, left to right as its caption line prints them.
PLACES = {
    2009: FIVE,
    2013: FIVE,
    2026: (
        "prior_actual",
        "prior_adopted",
        "estimate_increase",
        "estimate",
        "budget_increase",
        "budget",
    ),
    2027: (
        "prior_actual",
        "prior_increase",
        "prior_adopted",
        "estimate_increase",
        "estimate",
        "budget_increase",
        "budget",
    ),
}
# H15: the first and the last table page of each labeled book.
LABELED_PAGES = {2009: (73, 80), 2013: (78, 85), 2026: (78, 85), 2027: (81, 88)}
LABELED_CELLS = 517
YEAR_LINE = re.compile(r"Fiscal Year (?P<year>\d{4})")


class Shown(NamedTuple):
    page: int
    text: str
    value: Decimal | None


def baseline_lines(book: str, cells: list[dict[str, Any]]) -> list[str]:
    rows: dict[int, list[dict[str, Any]]] = {}
    for cell in cells:
        rows.setdefault(cell["row_index"], []).append(cell)
    lines = []
    for _, row in sorted(rows.items()):
        ((entity, qualifier, page, label),) = {
            (cell["entity_id"], cell["entity_qualifier"] or "", cell["source_page"], cell["label"])
            for cell in row
        }
        texts = unique(
            (COLUMNS[(cell["column_role"], cell["column_tag"])], cell["value_text"]) for cell in row
        )
        for cell in row:
            column = COLUMNS[(cell["column_role"], cell["column_tag"])]
            if cell["value"] is None:
                null = (book, entity, qualifier, column)
                assert OLD_NULLS.get(null) == cell["value_text"], cell
            else:
                assert Decimal(cell["value"]) == as_number(cell["value_text"]), cell
        fields = (
            book,
            entity,
            qualifier,
            str(page),
            label,
            *(texts.get(c, "") for c in COLUMNS.values()),
        )
        assert not any(re.search(r"[\t\r\n]", field) for field in fields), fields
        lines.append("\t".join(fields))
    return lines


def baseline_bytes(folder: Path) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    shas = unique(
        (artifact["path"], artifact["sha256"]) for artifact in loads(manifest)["artifacts"]
    )
    lines = ["\t".join(HEADER)]
    for year in sorted(OLD_ROWS):
        words = "textract_geometric" if year in SCANNED else "geometric"
        path = f"resolved/budget_in_brief_adopted_fy{year % 100:02d}/{words}.parquet"
        content = (data / path).read_bytes()
        assert sha256(content).hexdigest() == shas[path], path
        cells = pq.read_table(BufferReader(content)).to_pylist()
        lines += baseline_lines(edition(year), [c for c in cells if c["table_type"] == TABLE_TYPE])
    return "".join(f"{line}\n" for line in lines).encode()


def new_key(book: str, entity: str, qualifier: str, page: int) -> str:
    if entity == GENERAL_FUND:
        assert qualifier == "", (book, page)
        return "line=total_general_fund"
    department = PAGED.get((book, entity, page), RENAMED.get((book, entity), entity))
    if qualifier == "total":
        return f"dept={department}|line=total"
    return f"class={CLASSES[qualifier]}|dept={department}"


@cache
def old_cells(years: tuple[int, ...]) -> dict[Cell, Shown]:
    header, *lines = (
        line.split("\t") for line in BASELINE.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == HEADER
    chosen = [line for line in lines if line[0] in {edition(year) for year in years}]
    assert Counter(line[0] for line in chosen) == {edition(year): OLD_ROWS[year] for year in years}
    return unique(
        (
            (book, new_key(book, entity, qualifier, int(page)), column),
            Shown(
                int(page),
                text,
                None if (book, entity, qualifier, column) in OLD_NULLS else as_number(text),
            ),
        )
        for book, entity, qualifier, page, _, *texts in chosen
        for column, text in zip(COLUMNS.values(), texts, strict=True)
        if text
    )


@cache
def new_cells(years: tuple[int, ...]) -> dict[Cell, Shown]:
    found = {}
    for year in years:
        built = table(year)
        for row in built.rows:
            if row.kind is RowKind.HEADING:
                continue
            for column, cell in zip(built.columns, row.cells, strict=True):
                match cell:
                    case Amount():
                        shown = Shown(row.page, cell.text, cell.printed)
                    case Unreadable(accepted_by=str()):
                        shown = Shown(row.page, cell.text, None)
                    case Blank():
                        shown = Shown(row.page, "", None)
                    case _:
                        raise AssertionError((year, row.key, column.name, cell))
                found[(edition(year), str(row.key), column.name)] = shown
    return found


def resolved(clause: str) -> dict[Cell, dict[str, str]]:
    header, *lines = (
        line.split("\t") for line in RESOLVED.read_text(encoding="utf-8").splitlines()
    )
    assert tuple(header) == RESOLVED_HEADER
    parsed = [dict(zip(RESOLVED_HEADER, line, strict=True)) for line in lines]
    assert {line["kind"] for line in parsed} <= KINDS
    assert all(line["note"] and line["read_by"] for line in parsed)
    return unique(
        ((line["edition"], line["row"], line["column"]), line)
        for line in parsed
        if line["clause"] == clause
    )


def page_of(shown: Shown | None) -> str:
    return "" if shown is None else str(shown.page)


def printed_of(shown: Shown | None) -> str:
    return "" if shown is None else shown.text


def test_the_baseline_is_the_pinned_old_release() -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder)) == BASELINE.read_bytes()


def assert_each_difference_is_resolved(
    old: dict[Cell, Shown], new: dict[Cell, Shown], lines: dict[Cell, dict[str, str]]
) -> None:
    for cell in old.keys() & new.keys():
        assert old[cell].page == new[cell].page, cell
    differ = {
        cell: (new.get(cell), old.get(cell))
        for cell in old.keys() | new.keys()
        if cell not in old or cell not in new or old[cell] != new[cell]
    }
    assert set(differ) == set(lines)
    for cell, (mine, theirs) in differ.items():
        line = lines[cell]
        assert (line["other"], line["other_column"]) == (OLD, cell[2])
        assert (line["page"], line["other_page"]) == (page_of(mine), page_of(theirs))
        assert (line["printed"], line["other_printed"]) == (printed_of(mine), printed_of(theirs))


def test_every_cell_of_the_text_books_is_the_old_release_s_or_is_resolved() -> None:
    old, new = old_cells(BOOKS), new_cells(BOOKS)
    assert (len(old), len(new)) == (20_532, 20_540)
    lines = resolved("H13")
    assert_each_difference_is_resolved(old, new, lines)
    assert Counter(line["kind"] for line in lines.values()) == {"blank": 8}
    assert all(line["printed"] == line["other_printed"] == "" for line in lines.values())


def budgets(year: int, column: str) -> dict[str, Shown]:
    return {
        row: shown
        for (book, row, name), shown in new_cells(BOOKS).items()
        if book == edition(year) and name == column
    }


def block_pages(year: int) -> dict[str, set[int]]:
    found: dict[str, set[int]] = {}
    for row in table(year).rows:
        if row.entity is not None:
            found.setdefault(row.entity, set()).add(row.page)
    return found


def absent_on(year: int, row: str, printed_in: int) -> tuple[int, str]:
    (department,) = {each.entity for each in table(printed_in).rows if str(each.key) == row}
    assert department is not None, row
    on = block_pages(year)
    if department in on:
        (page,) = on[department]
        return page, "block"
    if (year, department) in PAIRED:
        (page,) = on[PAIRED[(year, department)]]
        return page, "seam"
    order = list(block_pages(printed_in))
    at = order.index(department)
    before = next(entity for entity in reversed(order[:at]) if entity in on)
    after = next(entity for entity in order[at + 1 :] if entity in on)
    (page,) = on[before] | on[after]
    return page, "order"


def page_where(shown: Shown | None, year: int, row: str, other: int) -> tuple[str, str]:
    if shown is not None:
        return str(shown.page), "printed"
    page, how = absent_on(year, row, other)
    return str(page), how


def test_the_prior_adopted_column_is_the_earlier_book_s_budget() -> None:
    assert [era.name for era in ERAS if "prior_adopted" in {c.name for c in era.columns}] == [
        "six",
        "seven",
    ]
    lines = resolved("H12")
    named: set[Cell] = set()
    for later, earlier in ((2026, 2025), (2027, 2026)):
        restated, printed = budgets(later, "prior_adopted"), budgets(earlier, "budget")
        for row in restated.keys() | printed.keys():
            mine, theirs = restated.get(row), printed.get(row)
            if (
                mine is not None
                and theirs is not None
                and (mine.text, mine.value) == (theirs.text, theirs.value)
            ):
                continue
            cell = (edition(later), row, "prior_adopted")
            named.add(cell)
            line = lines[cell]
            assert (line["other"], line["other_column"]) == (edition(earlier), "budget")
            page, how = page_where(mine, later, row, earlier)
            other_page, other_how = page_where(theirs, earlier, row, later)
            assert (line["page"], line["other_page"]) == (page, other_page), cell
            if "order" in (how, other_how):
                assert "either side of it" in line["note"], cell
            assert (line["printed"], line["other_printed"]) == (
                printed_of(mine),
                printed_of(theirs),
            )
            if line["kind"] == "zero_line":
                assert {line["printed"], line["other_printed"]} == {"0", ""}, cell
            if line["kind"] == "renamed":
                assert "" in (line["printed"], line["other_printed"]), cell
    assert named == set(lines)
    assert Counter(line["kind"] for line in lines.values()) == {
        "zero_line": 45,
        "renamed": 16,
        "restated": 8,
    }


def labeled() -> list[dict[str, str]]:
    header, *lines = (line.split("\t") for line in LABELED.read_text(encoding="utf-8").splitlines())
    assert tuple(header) == LABELED_HEADER
    return [dict(zip(LABELED_HEADER, line, strict=True)) for line in lines]


# The last labeled pages of FY2026 and FY2027 print Sanitation, whose cells the release
# withholds (decision 23), so the labels are held to every parsed cell.
def parsed_rows(book: CheckedEdition) -> tuple[ReleaseRow, ...]:
    tables = tuple(table for document in book.parsed for table in document.tables)
    proof = proof_of(book.report, book.gate, tables)
    return tuple(
        row
        for document in book.parsed
        for table, cut in zip(document.tables, cuts_in(document), strict=True)
        for row in to_release_rows(
            book.dataset,
            scope_of(book, table),
            table,
            cut,
            document.doc,
            measures_of(table, scope_of(book, table)),
            proof,
            frozenset(),
        )
    )


@cache
def labeled_books() -> dict[int, tuple[ReleaseRow, ...]]:
    parsed = [parsed_document(year) for year in PLACES]
    return {year: parsed_rows(each) for year, each in books_of(checked_of(parsed, repo())).items()}


def year_of(book: str) -> int:
    return int(book.split(":")[1][:4])


def department_of(heading: str, year: int) -> str:
    return filed_headings()[(normalize_label(heading), year)]


def labeled_key(record: dict[str, str], year: int) -> str:
    label = spaced(record["row_label"])
    if label == "Total, General Fund":
        return str(GRAND_TOTAL)
    department = department_of(record["heading"], year)
    if label == "Total":
        return f"dept={department}|line=total"
    return f"class={CLASSES[normalize_label(label)]}|dept={department}"


def headings(year: int) -> dict[tuple[int, str | None], str]:
    return unique(
        ((row.page, row.entity), label_printed(row.label))
        for row in table(year).rows
        if row.kind is RowKind.HEADING
    )


def test_each_labeled_cell_is_the_parsed_cell() -> None:
    records = labeled()
    found: dict[Cell, dict[str, str]] = {}
    for record in records:
        book, page = record["edition"], int(record["page"])
        year = year_of(book)
        assert record["sha256"] == versions()[book].sha256, record
        key = labeled_key(record, year)
        column = PLACES[year][int(record["place"]) - 1]
        rows = [
            row
            for row in labeled_books()[year]
            if (row.page, row.row_key, row.column) == (page, key, column)
        ]
        assert len(rows) == 1, f"{record}: {len(rows)} rows of {key} in {column}"
        (row,) = rows
        heading = "" if key == str(GRAND_TOTAL) else headings(year)[(page, row.entity_id)]
        assert (spaced(heading), spaced(row.label_printed)) == (
            spaced(record["heading"]),
            spaced(record["row_label"]),
        ), record
        assert spaced(row.caption_printed) == spaced(record["caption"]), (record, row)
        assert row.value == as_number(record["value"]), (record, row.value)
        if column in CHANGES:
            assert record["fiscal_year"] == "", record
        else:
            printed = YEAR_LINE.fullmatch(spaced(record["fiscal_year"]))
            assert printed and row.value_year == int(printed["year"]), (record, row.value_year)
        assert (book, key, column) not in found, record
        found[(book, key, column)] = record
    assert len(found) == LABELED_CELLS
    lines: dict[tuple[str, int, str], set[str]] = {}
    blocks: dict[tuple[str, int], dict[str, set[str]]] = {}
    for (book, key, column), record in found.items():
        page, heading = int(record["page"]), spaced(record["heading"])
        lines.setdefault((book, page, key), set()).add(column)
        blocks.setdefault((book, page), {}).setdefault(heading, set()).add(key)
    for (book, page, key), columns in lines.items():
        assert columns == set(PLACES[year_of(book)]), (book, page, key)
    assert set(blocks) == {
        (edition(year), page) for year, pages in LABELED_PAGES.items() for page in pages
    }
    sizes = []
    for year, pages in LABELED_PAGES.items():
        for page in pages:
            on_page = blocks[(edition(year), page)]
            grand = {str(GRAND_TOTAL)} if page == pages[-1] else set()
            assert on_page.get("", set()) == grand, (year, page)
            departments = {heading: keys for heading, keys in on_page.items() if heading}
            assert len(departments) == 3, (year, page)
            for heading, keys in departments.items():
                entity = department_of(heading, year)
                printed = {
                    row.row_key
                    for row in labeled_books()[year]
                    if (row.page, row.entity_id) == (page, entity)
                }
                assert keys == printed, (year, page, heading)
                sizes.append(len(keys) - 1)
    assert max(sizes) >= 5
    six = {column for book, _, column in found if book == edition(2026)}
    assert {"prior_adopted", "estimate", "estimate_increase", "budget_increase"} <= six

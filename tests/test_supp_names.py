import os
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator, Sequence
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
from tests.bib_statements import evidence
from tests.supp_labels import columns_of
from tests.supp_names import COLUMNS, printed_names
from tests.supp_reports import FUNDS
from tests.supp_tables import (
    ACTIVITY_SUMMARY,
    AGENCY_CLASSES,
    FUND_CLASSES,
    FY2010,
    REVENUE_SUMMARY,
    REVENUES,
    SOURCES,
    archived_words,
    checked,
    fiscal,
    report,
)
from tests.supp_tables import REPORTS as ALL_REPORTS
from tests.test_p1_pages import fixture_page
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique
from tests.test_registry_data import REPO

from checkedtables.lines import page_lines
from checkedtables.text import normalize_label
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.domain import EditionKey
from datadesk.core.release.plan import edition_rows
from datadesk.core.release.rows import ReleaseRow

DATASET = "supplemental_operating"
REPORTS = tuple(map(fiscal, (2003, 2004, 2005, 2010, 2015, 2020, 2021, 2022, 2023, 2024)))
OLD_CELLS_AND_ROWS = {
    REVENUES: (26_862, 4_541),
    SOURCES: (2_081, 347),
    REVENUE_SUMMARY: (960, 160),
    ACTIVITY_SUMMARY: (1_034, 163),
    FUND_CLASSES: (6_003, 873),
    AGENCY_CLASSES: (40_762, 5_981),
}
# The old release puts the General Fund of FY2003 in the table of the revenues by source.
OLD_TABLE = {(fiscal(2003), page): REVENUES for page in range(13, 22)}
_REVENUE: dict[str | None, str] = {
    "Original Budget Estimate": "original",
    "Final Budget Estimate": "final",
    "Actual": "actual",
    "Percent Collected": "percent",
    "Prior Year Actual": "prior_actual",
    "Increase (Decrease)": "increase",
}
# The old release names the percent of two layouts and no other, and "FAMIS" and the adjustments,
# which are not published (SUPOP-Q15).
_ACTIVITY: dict[str | None, str] = {
    "Original Appropriations": "original",
    "Final Appropriations": "final",
    "Encumbrances": "encumbrances",
    "FAMIS": "famis",
    "Fd BAL/AP Adjs": "adjustments",
    "Expenditures": "expenditures",
    "Total Obligations": "obligations",
    "Unencumbered Balance": "unencumbered",
    "Percent of Obligations": "percent",
    None: "percent",
}
OLD_COLUMNS: dict[str, dict[str | None, str]] = {
    **dict.fromkeys((REVENUES, SOURCES, REVENUE_SUMMARY), _REVENUE),
    **dict.fromkeys((ACTIVITY_SUMMARY, FUND_CLASSES, AGENCY_CLASSES), _ACTIVITY),
}
# "59,136,000.00 -" is a number and a stray dash (SUPOP-Q96), "86,569.00***" one and its mark
# (SUPOP-Q101), and "1 ,737,957,000.00" one printed as two words (SUPOP-Q80).
NUMBER = re.compile(r"\$?\(?-?\d[\d, ]*(?:\.\d+)?\)?%?(?: -|\*+| #)?")
# The differences that one rule gives every cell of a kind, each a column, the field and its two
# values, where "*" is any. A rule has one line for a report, with the count of its cells and a hash
# of their list. A dash is zero in a money column, and the old release gives a percent no unit. In
# FY2015 and FY2021 it leaves out a percent that is a dash, and in FY2021 a row that is all dashes.
# It has no cell where a column prints nothing, and none for the first amount of most totals that
# print no label. FAMIS and its adjustments are not published (SUPOP-Q15).
BY_RULE = (
    ("*", "value", "None", "0"),
    ("*", "unit", "", "percent"),
    ("percent", "cell", "", "\u2010"),
    ("*", "row", "", "\u2010"),
    ("*", "row", "", "blank"),
    ("*", "cell", "", "blank"),
    ("original", "no_label", "", "*"),
    ("famis", "cell", "*", ""),
    ("adjustments", "cell", "*", ""),
)


class Difference(NamedTuple):
    """One field of one cell that the old release and the new one do not share.

    `row` is the key of the new row, or the label of an old row that stands on no line of the new
    release. `field` is "row" for a cell of such a row, "page" where the other release has no row
    of the page, and "cell" for a cell that one of the two lacks on a row of both, or "no_label"
    where the old one lacks it on a row with no label.
    """

    edition: str
    table: str
    page: str
    row: str
    column: str
    field: str
    old: str
    new: str


COMPARED = (*Difference._fields, "cells", "sha256")


def number(text: str) -> Decimal | None:
    if not NUMBER.fullmatch(text):
        return None
    digits = Decimal(re.sub(r"[^\d.]", "", text))
    return -digits if text.startswith(("-", "(")) else digits


def baseline_path(table: str) -> Path:
    return REPO / f"docs/evidence/baseline/{table}_2026.08.02.tsv"


def baseline_lines(table: str, of: EditionKey, cells: list[dict[str, Any]]) -> Iterator[str]:
    """Yield each old row with the height of its line on the page, then the year of each column."""
    names = OLD_COLUMNS[table]
    rows: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    for cell in cells:
        rows[cell["source_page"], cell["row_index"]].append(cell)
        value = None if cell["value"] is None else Decimal(str(cell["value"]))
        assert value == number(cell["value_text"]), cell
        assert cell["value_unit"] == (None if names[cell["column_tag"]] == "percent" else "USD")
    for (page, _), row in sorted(rows.items()):
        ((fund, label),) = {(cell["ctx_fund"] or "", cell["label"]) for cell in row}
        texts = unique((names[cell["column_tag"]], cell["value_text"]) for cell in row)
        assert all(texts.values()), row
        top = min(cell["bbox_y0"] for cell in row)
        printed = (texts.get(column, "") for column in columns_of(table))
        yield "\t".join((of.id(), str(page), fund, f"{top:.0f}", label, *printed))
    years = unique({(names[cell["column_tag"]], str(cell["value_year"])) for cell in cells})
    dated = (years.get(column, "") for column in columns_of(table))
    yield "\t".join((of.id(), "", "", "", "value_year", *dated))


def baseline_bytes(folder: Path, table: str) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    shas = {each["path"]: each["sha256"] for each in loads(manifest)["artifacts"]}
    lines = ["\t".join(("edition", "page", "fund", "top", "label", *columns_of(table)))]
    held = 0
    for of in REPORTS:
        year = of.period.end.year
        path = f"resolved/phila_supplemental_report_fy{year % 100:02d}/geometric.parquet"
        content = (data / path).read_bytes()
        assert sha256(content).hexdigest() == shas[path], path
        old = pq.read_table(BufferReader(content)).to_pylist()
        cells = [
            cell
            for cell in old
            if OLD_TABLE.get((of, cell["source_page"]), cell["table_type"]) == table
        ]
        held += len(cells)
        lines += baseline_lines(table, of, cells)
    assert (held, len(lines) - 1 - len(REPORTS)) == OLD_CELLS_AND_ROWS[table]
    return "".join(f"{line}\n" for line in lines).encode()


@pytest.mark.parametrize("table", OLD_COLUMNS)
def test_the_baseline_is_the_pinned_old_release(table: str) -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder), table) == baseline_path(table).read_bytes()


# SUPOP-Q34 and the names that one table of a report spells wrong, each with the reports that do.
MISSPELLED = {
    "City Controller's": {2009},
    "City Commisssioners": {2007, 2008, 2010, 2011, 2012},
    "Communtiy Development": {*range(2019, 2026)},
    "Mayor's Office of Transporatation": {*range(2010, 2020)},
    "Mayor-Office of Chief Adminstrative Officer": {2018, 2019, 2020, 2021, 2025},
    "Office of Emergency Support and Services": {2006},
}


def test_a_misspelled_name_holds_in_the_reports_that_print_it_alone() -> None:
    years = {version.sha256: version.edition.period.end.year for version in repo().index.versions}
    held = {
        alias.label: {years[sha] for sha in alias.editions}
        for alias in repo().registry.aliases
        if alias.editions and {*alias.tables} & {*OLD_CELLS_AND_ROWS}
    }
    assert held == MISSPELLED


@pytest.mark.enable_socket
def test_the_reports_that_print_a_misspelled_name_are_the_ones_listed() -> None:
    printing: dict[str, set[int]] = {label: set() for label in MISSPELLED}
    for of in ALL_REPORTS:
        for page in archived_words(of).pages:
            lines = {normalize_label(line.text) for line in page_lines(page).lines}
            for label, years in printing.items():
                if any(line.startswith(normalize_label(label)) for line in lines):
                    years.add(of.period.end.year)
    assert printing == MISSPELLED


@pytest.mark.enable_socket
def test_every_printed_name_is_the_entity_that_the_list_gives_it() -> None:
    listed = evidence("step-12/names.tsv")
    assert printed_names() == [tuple(line[name] for name in COLUMNS) for line in listed]


def released(edition: CheckedEdition) -> tuple[ReleaseRow, ...]:
    return edition_rows(edition, repo().catalog.dataset(DATASET), ())


def old_rows(table: str, of: EditionKey) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Return the old rows of a report, and the old year of each column."""
    rows = [
        row for row in evidence(f"baseline/{table}_2026.08.02.tsv") if row["edition"] == of.id()
    ]
    (years,) = (row for row in rows if row["label"] == "value_year")
    return [row for row in rows if row is not years], years


def differences(
    table: str, of: EditionKey, release: Sequence[ReleaseRow]
) -> tuple[int, list[Difference]]:
    """Hold each cell of a report to the old release both ways, by page, height and column.

    With the differences comes the count of the old cells.
    """
    rows, years = old_rows(table, of)
    new: dict[tuple[int, str, str], dict[str, ReleaseRow]] = defaultdict(dict)
    for row in release:
        if row.table == table:
            new[row.page, row.table_instance, row.row_key][row.column] = row
    # SUPOP-Q115: a class on two lines can print its percent on the lower one, and a blank cell of
    # it has the height of both.
    tops = {
        key: {float(own.box.split(",")[1]) for own in line.values() if own.printed}
        for key, line in new.items()
    }
    shared = {row.page for row in release if row.table == table} & {
        int(row["page"]) for row in rows
    }
    cells = 0
    found: list[Difference] = []

    def lacked(page: int) -> str:
        return "row" if page in shared else "page"

    def named(instance: str) -> str:
        return f"{table}|{instance}".rstrip("|")

    def differ(own: ReleaseRow, field: str, old: str, prints: str) -> None:
        if old != prints:
            at = of.id(), named(own.table_instance), str(own.page), own.row_key, own.column
            found.append(Difference(*at, field, old, prints))

    for theirs in rows:
        printed = {name: theirs[name] for name in columns_of(table) if theirs[name]}
        cells += len(printed)
        page, top = int(theirs["page"]), int(theirs["top"])
        match [
            key for key in new if key[0] == page and any(abs(each - top) < 2 for each in tops[key])
        ]:
            case []:
                at = of.id(), table, theirs["page"], theirs["label"]
                found += (
                    Difference(*at, name, lacked(page), text, "") for name, text in printed.items()
                )
            case [key]:
                line = new.pop(key)
                at = of.id(), named(key[1]), str(page), key[2]
                banner = theirs["fund"].upper().replace(" - ", "-")
                fund = f"fund={FUNDS[banner]}" if banner else ""
                if fund != key[1]:
                    found.append(Difference(*at, "*", "fund", fund, key[1]))
                found += (
                    Difference(*at, name, "cell", text, "")
                    for name, text in printed.items()
                    if name not in line
                )
                for name, own in line.items():
                    if name not in printed:
                        field = "cell" if own.label_printed or not own.printed else "no_label"
                        differ(own, field, "", own.printed or "blank")
                        continue
                    differ(own, "printed", printed[name], own.printed or "blank")
                    value = None if own.value is None else own.value + 0
                    differ(own, "value", str(number(printed[name])), str(value))
                    differ(own, "unit", "" if name == "percent" else "USD", own.unit)
                    differ(own, "value_year", years[name], str(own.value_year))
            case keys:
                raise AssertionError((theirs, keys))
    for line in new.values():
        for own in line.values():
            differ(own, lacked(own.page), "", own.printed or "blank")
    return cells, found


def test_a_cell_that_one_of_the_two_releases_lacks_is_a_difference() -> None:
    rows = released(checked(fixture_page("supplemental_2010_06_30_p77")))
    _, whole = differences(REVENUES, FY2010, rows)
    at = f"{REVENUES}|fund=phl_fund_water", "77", "line=total_net_revenue", "original"
    less = [row for row in rows if (row.row_key, row.column) != at[-2:]]
    assert len(less) == len(rows) - 1
    _, found = differences(REVENUES, FY2010, less)
    assert set(found) - set(whole) == {Difference(FY2010.id(), *at, "cell", "613,610,000.00", "")}


def test_a_published_blank_is_not_a_cell_that_is_not_there(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = released(checked(fixture_page("supplemental_2010_06_30_p77")))
    at = f"{REVENUES}|fund=phl_fund_water", "77", "line=total_net_revenue", "original"
    blank = [
        replace(row, printed=None, value=None) if (row.row_key, row.column) == at[-2:] else row
        for row in rows
    ]
    _, whole = differences(REVENUES, FY2010, rows)
    _, found = differences(REVENUES, FY2010, blank)
    assert Difference(FY2010.id(), *at, "printed", "613,610,000.00", "blank") in found

    theirs, years = old_rows(REVENUES, FY2010)
    less = [
        row | {"original": ""} if row["original"] == "613,610,000.00" else row for row in theirs
    ]
    monkeypatch.setattr("tests.test_supp_names.old_rows", lambda *_: (less, years))
    _, found = differences(REVENUES, FY2010, blank)
    assert set(found) - set(whole) == {Difference(FY2010.id(), *at, "cell", "", "blank")}


def rule_of(each: Difference) -> tuple[str, ...] | None:
    return next(
        (
            rule
            for rule in BY_RULE
            if all(one in ("*", own) for one, own in zip(rule, each[-4:], strict=True))
        ),
        None,
    )


def hash_of(lines: Iterable[Iterable[str]]) -> str:
    return sha256("\n".join(sorted("|".join(each) for each in lines)).encode()).hexdigest()


def as_listed(table: str, found: list[Difference]) -> list[tuple[str, ...]]:
    """Return the lines of ``old_release.tsv`` but their causes, those of a rule or page first."""
    lines: list[tuple[str, ...]] = []
    for rule in BY_RULE:
        own = [each for each in found if rule_of(each) == rule]
        if own:
            page = min((each.page for each in own), key=int)
            at = own[0].edition, table, page, "*"
            # A rule of any value pins each cell with its values, and one of two values its place.
            held = (each[1:] if "*" in rule[1:] else each[1:5] for each in own)
            lines.append((*at, *rule, str(len(own)), hash_of(held)))
    pages: dict[tuple[str, str], list[Difference]] = defaultdict(list)
    for each in found:
        if each.field == "page":
            pages[each.table, each.page].append(each)
    for (of, page), own in pages.items():
        sides = ("*", "") if own[0].old else ("", "*")
        at = own[0].edition, of, page, "*", "*", "page"
        lines.append((*at, *sides, str(len(own)), hash_of(each[1:] for each in own)))
    return lines + [
        (*each, "1", "") for each in found if each.field != "page" and rule_of(each) is None
    ]


@pytest.mark.enable_socket
def test_every_cell_matches_the_old_release() -> None:
    listed = evidence("step-12/old_release.tsv")
    found: dict[str, list[tuple[str, ...]]] = {table: [] for table in OLD_COLUMNS}
    cells = dict.fromkeys(OLD_COLUMNS, 0)
    for of in REPORTS:
        rows = released(report(of))
        for table, lines in found.items():
            held, differ = differences(table, of, rows)
            cells[table] += held
            lines += as_listed(table, differ)
    assert cells == {table: held for table, (held, _) in OLD_CELLS_AND_ROWS.items()}
    assert [line for lines in found.values() for line in lines] == [
        tuple(line[name] for name in COMPARED) for line in listed
    ]
    assert all(line["cause"] for line in listed)

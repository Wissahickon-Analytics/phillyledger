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
from tests.supp_names import COLUMNS, printed_names
from tests.supp_reports import FUNDS
from tests.supp_tables import FY2010, REVENUES, checked, fiscal, report
from tests.test_p1_pages import fixture_page
from tests.test_positions_names import ARCHIVE, MANIFEST_SHA256, OLD_RELEASE, unique
from tests.test_registry_data import REPO

from datadesk.core.checks.run import CheckedEdition
from datadesk.core.domain import EditionKey
from datadesk.core.release.plan import edition_rows
from datadesk.core.release.rows import ReleaseRow

DATASET = "supplemental_operating"
REPORTS = tuple(map(fiscal, (2003, 2004, 2005, 2010, 2015, 2020, 2021, 2022, 2023, 2024)))
OLD_CELLS_AND_ROWS = {REVENUES: (26_862, 4_541)}
# The old release puts the General Fund of FY2003 in the table of the revenues by source.
OLD_TABLE = {
    (REVENUES, fiscal(2003), page): "supplemental_revenues_by_source" for page in range(13, 22)
}
OLD_COLUMNS = {
    REVENUES: {
        "Original Budget Estimate": "original",
        "Final Budget Estimate": "final",
        "Actual": "actual",
        "Percent Collected": "percent",
        "Prior Year Actual": "prior_actual",
        "Increase (Decrease)": "increase",
    }
}
# "59,136,000.00 -" is a number and a stray dash (SUPOP-Q96).
NUMBER = re.compile(r"\(?-?[\d,]+(?:\.\d+)?\)?%?(?: -)?")
# The differences that one rule gives every cell of a kind, each a column or every one, then the
# field and its two values. A rule has one line for a report, with the count of its cells and a hash
# of their list. A dash is zero in a money column, and the old release gives a percent no unit. In
# FY2015 and FY2021 it leaves out a percent that is a dash, and in FY2021 a row that is all dashes.
# It has no cell where a column prints nothing.
BY_RULE = (
    ("*", "value", "None", "0"),
    ("*", "unit", "", "percent"),
    ("percent", "cell", "", "\u2010"),
    ("*", "row", "", "\u2010"),
    ("*", "row", "", "blank"),
    ("*", "cell", "", "blank"),
)


class Difference(NamedTuple):
    """One field of one cell that the old release and the new one do not share.

    `row` is the key of the new row, or the label of an old row that stands on no line of the new
    release. `field` is "row" for a cell of such a row, "page" where the other release has no row
    of the page, and "cell" for a cell that one of the two lacks on a row of both.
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
        printed = (texts.get(column, "") for column in names.values())
        yield "\t".join((of.id(), str(page), fund, f"{top:.0f}", label, *printed))
    years = unique({(names[cell["column_tag"]], str(cell["value_year"])) for cell in cells})
    dated = (years[column] for column in names.values())
    yield "\t".join((of.id(), "", "", "", "value_year", *dated))


def baseline_bytes(folder: Path, table: str) -> bytes:
    data = folder / ARCHIVE / "data"
    manifest = (data / "manifest.json").read_bytes()
    assert sha256(manifest).hexdigest() == MANIFEST_SHA256
    shas = {each["path"]: each["sha256"] for each in loads(manifest)["artifacts"]}
    lines = ["\t".join(("edition", "page", "fund", "top", "label", *OLD_COLUMNS[table].values()))]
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
            if cell["table_type"] == OLD_TABLE.get((table, of, cell["source_page"]), table)
        ]
        held += len(cells)
        lines += baseline_lines(table, of, cells)
    assert (held, len(lines) - 1 - len(REPORTS)) == OLD_CELLS_AND_ROWS[table]
    return "".join(f"{line}\n" for line in lines).encode()


def test_the_baseline_is_the_pinned_old_release() -> None:
    folder = os.environ.get(OLD_RELEASE)
    if not folder:
        pytest.skip(f"set {OLD_RELEASE} to the folder of the gov-budget-data release 2026.08.02")
    assert baseline_bytes(Path(folder), REVENUES) == baseline_path(REVENUES).read_bytes()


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
    tops = {key: float(next(iter(line.values())).box.split(",")[1]) for key, line in new.items()}
    shared = {row.page for row in release if row.table == table} & {
        int(row["page"]) for row in rows
    }
    cells = 0
    found: list[Difference] = []

    def lacked(page: int) -> str:
        return "row" if page in shared else "page"

    def differ(own: ReleaseRow, field: str, old: str, prints: str) -> None:
        if old != prints:
            at = of.id(), f"{table}|{own.table_instance}", str(own.page), own.row_key, own.column
            found.append(Difference(*at, field, old, prints))

    for theirs in rows:
        printed = {name: theirs[name] for name in OLD_COLUMNS[table].values() if theirs[name]}
        cells += len(printed)
        page, top = int(theirs["page"]), int(theirs["top"])
        match [key for key in new if key[0] == page and abs(tops[key] - top) < 2]:
            case []:
                at = of.id(), table, theirs["page"], theirs["label"]
                found += (
                    Difference(*at, name, lacked(page), text, "") for name, text in printed.items()
                )
            case [key]:
                line = new.pop(key)
                if not theirs["fund"]:
                    at = of.id(), f"{table}|{key[1]}", str(page), key[2]
                    found.append(Difference(*at, "*", "fund", "", key[1].removeprefix("fund=")))
                else:
                    assert key[1] == f"fund={FUNDS[theirs['fund'].upper()]}", theirs
                found += (
                    Difference(
                        of.id(), f"{table}|{key[1]}", str(page), key[2], name, "cell", text, ""
                    )
                    for name, text in printed.items()
                    if name not in line
                )
                for name, own in line.items():
                    if name not in printed:
                        differ(own, "cell", "", own.printed or "blank")
                        continue
                    differ(own, "printed", printed[name], own.printed or "blank")
                    differ(own, "value", str(number(printed[name])), str(own.value))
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
        (rule for rule in BY_RULE if each[-3:] == rule[1:] and rule[0] in ("*", each.column)), None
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
            lines.append((*at, *rule, str(len(own)), hash_of(each[1:5] for each in own)))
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
    found: list[tuple[str, ...]] = []
    cells = 0
    for of in REPORTS:
        held, differ = differences(REVENUES, of, released(report(of)))
        cells += held
        found += as_listed(REVENUES, differ)
    assert cells == OLD_CELLS_AND_ROWS[REVENUES][0]
    assert found == [tuple(line[name] for name in COMPARED) for line in listed]
    assert all(line["cause"] for line in listed)

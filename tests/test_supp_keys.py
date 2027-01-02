"""The row keys that change from one supplemental report to the next, and those that repeat."""

import re
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping, Sequence
from hashlib import sha256
from itertools import pairwise
from operator import itemgetter
from typing import NamedTuple

import pytest
from tests.bib_statements import evidence
from tests.supp_tables import (
    ACTIVITY_SUMMARY,
    AGENCY_CLASSES,
    FUND_CLASSES,
    REPORTS,
    report,
)

from datadesk.core.domain import EditionKey

NO_PRIOR_COLUMN = (ACTIVITY_SUMMARY, FUND_CLASSES, AGENCY_CLASSES)
IN_BOTH = "agency=*|class=*"


class Changed(NamedTuple):
    """A key that only one of two reports that follow each other prints, and the page that does.

    `line` is the row of its line of ``key_changes.tsv``: ``*`` for a whole statement, an agency
    with a star for all its keys, ``IN_BOTH`` for the lines of the agencies that both reports print,
    or the key itself.
    """

    edition: str
    table: str
    fund: str
    change: str
    line: str
    row: str
    page: str


class Line(NamedTuple):
    """One line of ``key_changes.tsv`` but its cause and the keys that take its place."""

    edition: str
    table: str
    fund: str
    change: str
    row: str
    page: str
    keys: str
    sha256: str


def parts(row: str, *left_out: str) -> str:
    return "|".join(each for each in row.split("|") if each.partition("=")[0] not in left_out)


def block(row: str, rows: Collection[str]) -> str:
    """Return the agency and unit that a key stands under, and the group that its classes name."""
    inside = re.search(r"\b(?:class|line)=", row)
    own = parts(row, "class", "line", "occurrence")
    if "class_group=" in own and not inside:
        named = any(own == parts(each, "class", "occurrence") for each in rows if "class=" in each)
        return own if named else parts(own, "class_group")
    return own


def changed(
    edition: str, table: str, fund: str, two: tuple[Mapping[str, str], ...]
) -> list[Changed]:
    """Return the keys that only one report prints, each with the line that it belongs to."""
    found = []
    for change, here, there in (("ends", *two), ("appears", *reversed(two))):
        blocks = {block(row, there) for row in there}
        twice = {block(row, each) for each in two for row in each if "occurrence=" in row}
        for row, page in here.items():
            if row in there:
                continue
            own = block(row, here)
            line = row
            if not there:
                line = "*"
            elif table == AGENCY_CLASSES:
                if own not in blocks or own in twice:
                    line = f"{own}|*"
                elif own != row:
                    line = IN_BOTH
            found.append(Changed(edition, table, fund, change, line, row, page))
    return found


def as_listed(found: Iterable[Changed], alone: Collection[tuple[str, ...]] = ()) -> list[Line]:
    """Return the lines of ``key_changes.tsv``, where a key in `alone` has a line of its own."""
    lines: dict[tuple[str, ...], list[Changed]] = defaultdict(list)
    for each in found:
        at = each.edition, each.table, each.fund, each.change
        line = each.row if (*at, each.row) in alone else each.line
        lines[(*at[:2], "*" if line == IN_BOTH else each.fund, each.change, line)].append(each)
    return sorted(
        Line(
            *at,
            page="" if at[-1] == IN_BOTH else min((each.page for each in own), key=int),
            keys=str(len(own)),
            sha256=sha256(
                "\n".join(sorted(f"{each.fund}\t{each.row}" for each in own)).encode()
            ).hexdigest()
            if "*" in at[-1]
            else "",
        )
        for at, own in lines.items()
    )


FINANCE, WATER = "agency=finance", "agency=water"


@pytest.mark.parametrize(
    ("before", "after", "lines"),
    [
        pytest.param([FINANCE], [FINANCE], [], id="nothing"),
        pytest.param([], [WATER, f"{WATER}|class=pay"], [("appears", "*", "2")], id="a_statement"),
        pytest.param(
            [FINANCE, WATER, f"{WATER}|class=pay"],
            [FINANCE],
            [("ends", f"{WATER}|*", "2")],
            id="an_agency",
        ),
        pytest.param(
            [FINANCE, f"{FINANCE}|unit=office", f"{FINANCE}|class=pay|unit=office"],
            [FINANCE],
            [("ends", f"{FINANCE}|unit=office|*", "2")],
            id="a_unit",
        ),
        pytest.param(
            [WATER, f"{WATER}|class=pay"],
            [WATER, f"{WATER}|class=pay", f"{WATER}|class=debt", f"{WATER}|line=subtotal"],
            [("appears", IN_BOTH, "2")],
            id="a_class_and_its_total",
        ),
        pytest.param(
            [WATER, f"{WATER}|class=pay"],
            [f"{WATER}|class=pay"],
            [("ends", WATER, "1")],
            id="a_heading",
        ),
        pytest.param(
            [WATER, f"{WATER}|class=pay"],
            [f"{WATER}|occurrence=1", f"{WATER}|occurrence=2", f"{WATER}|class=pay"],
            [("appears", f"{WATER}|*", "2"), ("ends", f"{WATER}|*", "1")],
            id="an_agency_printed_twice",
        ),
        pytest.param(
            [FINANCE],
            [FINANCE, f"{FINANCE}|class_group=debt", f"{FINANCE}|class=loan|class_group=debt"],
            [("appears", f"{FINANCE}|class_group=debt|*", "2")],
            id="a_second_block",
        ),
        pytest.param(
            [FINANCE],
            [FINANCE, f"{FINANCE}|class_group=pay", f"{FINANCE}|class=wages"],
            [("appears", IN_BOTH, "2")],
            id="a_heading_over_classes",
        ),
    ],
)
def test_a_key_that_one_of_two_reports_prints_has_a_line(
    before: list[str], after: list[str], lines: list[tuple[str, ...]]
) -> None:
    two = tuple(dict.fromkeys(rows, "1") for rows in (before, after))
    found = as_listed(changed("", AGENCY_CLASSES, "", two))
    assert [(each.change, each.row, each.keys) for each in found] == lines


def test_a_key_with_a_line_of_its_own_is_left_out_of_its_group() -> None:
    two = {WATER: "1"}, {WATER: "1", f"{WATER}|class=a": "2", f"{WATER}|class=b": "3"}
    found = changed("", AGENCY_CLASSES, "water", two)
    at = "", AGENCY_CLASSES, "water", "appears", f"{WATER}|class=b"
    (group,) = as_listed(found[:1])
    assert as_listed(found, {at}) == [group, Line(*at, "3", "1", "")]


def how(line: Mapping[str, str], listed: Sequence[Mapping[str, str]], kept: bool) -> str:
    """Return what becomes of a key, from the keys that its line says the other report has for it.

    `kept` says that both reports print the other key.
    """
    others = set(filter(None, line["other"].split(", ")))
    at = itemgetter("edition", "table", "fund", "change")
    beside = [
        each for each in listed if at(each) == at(line) and others & set(each["other"].split(", "))
    ]
    ends = line["change"] == "ends"
    if not others:
        return ""
    if len(others) > 1:
        return "splits" if ends else "merges"
    if len(beside) > 1 or kept:
        return "merges" if ends else "splits"
    return "moves"


@pytest.mark.parametrize(
    ("change", "others", "kept", "expected"),
    [
        pytest.param("ends", [""], False, "", id="ends"),
        pytest.param("ends", ["agency=b"], False, "moves", id="moves"),
        pytest.param("ends", ["agency=b", "agency=b"], False, "merges", id="two_into_one"),
        pytest.param("ends", ["agency=b"], True, "merges", id="into_one_that_was_there"),
        pytest.param("ends", ["agency=b, agency=c"], False, "splits", id="one_into_two"),
        pytest.param("appears", ["agency=b, agency=c"], False, "merges", id="one_from_two"),
        pytest.param("appears", ["agency=b"], True, "splits", id="from_one_that_stays"),
    ],
)
def test_the_other_keys_say_how_a_key_changes(
    change: str, others: list[str], kept: bool, expected: str
) -> None:
    at = {"edition": "", "table": "", "fund": "", "change": change}
    lines = [{**at, "other": other} for other in others]
    assert [how(line, lines, kept) for line in lines] == [expected] * len(lines)


def statements(of: EditionKey) -> dict[tuple[str, str], dict[str, str]]:
    """Return the page of each key of a report, by the table and the fund of its statement."""
    return {
        (each.id.name, dict(each.id.instance).get("fund", "")): {
            str(row.key): str(row.page) for row in each.rows
        }
        for document in report(of).parsed
        for each in document.tables
    }


@pytest.mark.enable_socket
def test_the_keys_that_change_are_the_ones_listed() -> None:
    listed = evidence("step-12/key_changes.tsv")
    alone = {tuple(line[name] for name in Line._fields[:5]) for line in listed}
    found = []
    for before, after in pairwise(REPORTS):
        two = statements(before), statements(after)
        for table, fund in sorted({*two[0], *two[1]}):
            if table in NO_PRIOR_COLUMN:
                both = tuple(each.get((table, fund), {}) for each in two)
                found += changed(after.id(), table, fund, both)
    assert as_listed(found, alone) == [
        Line(*(line[name] for name in Line._fields)) for line in listed
    ]
    assert all(line["cause"].strip() for line in listed)


@pytest.mark.enable_socket
def test_each_key_that_moves_names_the_key_that_the_other_report_has() -> None:
    listed = evidence("step-12/key_changes.tsv")
    for before, after in pairwise(REPORTS):
        for line in (each for each in listed if each["edition"] == after.id()):
            here, there = before, after
            if line["change"] == "appears":
                here, there = there, here
            own, theirs = (
                statements(each).get((line["table"], line["fund"]), {}) for each in (here, there)
            )
            others = list(filter(None, line["other"].split(", ")))
            assert set(others) <= set(theirs), line
            assert line["how"] == how(line, listed, any(other in own for other in others)), line
            row = line["row"].removesuffix("|*")
            for other in set(others) - set(own):
                back = [
                    each["other"].split(", ")
                    for each in listed
                    if (each["edition"], each["table"], each["fund"])
                    == tuple(line[name] for name in ("edition", "table", "fund"))
                    and each["change"] != line["change"]
                    and each["row"].removesuffix("|*") == other
                ]
                assert [row in each for each in back] == [True], line


@pytest.mark.enable_socket
def test_no_key_repeats_but_the_ones_listed() -> None:
    repeats = {
        (of.period.end.year, table, fund, parts(row, "occurrence"))
        for of in REPORTS
        for (table, fund), own in statements(of).items()
        for row in own
        if "occurrence=" in row
    }
    health, zoning = "agency=phl_dept_public_health", "agency=phl_dept_zoning_code_commission"
    people, services = "class=phl_class_personal_services", "class=phl_class_purchase_of_services"
    assert repeats == {
        *(
            (2009, AGENCY_CLASSES, "phl_fund_acute_care_hospital", f"{health}{rest}")
            for rest in (
                "",
                f"|{people}",
                f"|{services}",
                "|class=phl_class_materials_supplies",
                "|line=subtotal",
            )
        ),
        *(
            (2010, AGENCY_CLASSES, "phl_fund_general", f"{zoning}{rest}")
            for rest in ("", f"|{people}", f"|{services}", "|line=subtotal")
        ),
    }

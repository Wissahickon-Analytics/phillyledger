import pytest
from tests.bib_statements import evidence
from tests.supp_tables import FY2010, REVENUES, checked, fiscal, page, report

from checkedtables.checks.engine import Outcome, Result
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.tables.catalog import TABLES

LINES = evidence("step-12/old_records.tsv")
# The acknowledge_totals records of the old repo's supplemental layout file, counted from 1, by the
# report that prints each. One with two differences stands twice.
RECORDS = {
    fiscal(2003): ["30", "30"],
    FY2010: ["14", "15", "16", "17", "18", "19"],
    fiscal(2015): ["11"],
    fiscal(2020): ["6", "6", "12", "13", "13", "20", "21", "22", "29", "29", "29"],
    fiscal(2021): ["3", "3", "23", "24", "28"],
    fiscal(2022): ["4", "10", "25"],
    fiscal(2023): ["5", "7", "7", "9", "9"],
    fiscal(2024): ["8", "8", "26", "27"],
}


def difference(result: Result) -> str:
    """Return a result's residual as an old record gives it, which counts a dash as zero."""
    if result.outcome is Outcome.MISSING_TOTAL:
        return str(-sum(part.value or 0 for part in result.parts))
    return str(result.residual)


def settled(line: dict[str, str], edition: CheckedEdition) -> tuple[str, str]:
    """Return what a run shows of an old difference, and the acknowledgment that covers it.

    The difference is ``acknowledged`` when its check fails by its residual on its page and the gate
    covers it, ``passes`` when its check does, ``no_relation`` when its cell is printed and no check
    reads it so, and ``not_published`` when the catalog has no such table.
    """
    if line["table"].partition("|")[0] not in {each.name for each in TABLES}:
        return "not_published", ""
    at = tuple(line[name] for name in ("check", "table", "row", "column"))
    acknowledged = {
        result.key: id
        for result, id in edition.gate.covered
        if (difference(result), str(result.total.page)) == (line["residual"], line["page"])
    }
    for result in edition.report.results:
        key = result.key
        if (key.check_id, str(key.table), str(key.row), key.column) == at:
            if key in acknowledged:
                return "acknowledged", acknowledged[key]
            return "passes" if result.outcome is Outcome.PASS else "open", ""
    printed = {
        (str(table.id), str(row.key), column.name)
        for document in edition.parsed
        for table in document.tables
        for row in table.rows
        for column in table.columns
    }
    return "no_relation" if at[1:] in printed else "not_printed", ""


@pytest.mark.enable_socket
def test_each_old_difference_is_settled() -> None:
    for of in RECORDS:
        lines = [line for line in LINES if line["edition"] == of.id()]
        assert [settled(line, report(of)) for line in lines] == [
            (line["outcome"], line["acknowledgment"]) for line in lines
        ]


def test_the_file_has_a_line_for_each_old_record() -> None:
    assert [(line["edition"], line["record"]) for line in LINES] == [
        (of.id(), record) for of, records in RECORDS.items() for record in records
    ]


def test_each_line_of_the_file_names_another_cell() -> None:
    cells = [tuple(line[name] for name in ("edition", "table", "row", "column")) for line in LINES]
    assert len(set(cells)) == len(LINES)


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, ("acknowledged", "supplemental-fy2010-water-witness-and-jury-fees")),
        ({"residual": "1427.00"}, ("open", "")),
        ({"column": "actual", "check": "sections_add_up"}, ("passes", "")),
        ({"column": "actual"}, ("no_relation", "")),
        ({"column": "encumbrances"}, ("not_printed", "")),
        ({"row": "line=total"}, ("not_printed", "")),
        ({"table": "supplemental_encumbrances"}, ("not_published", "")),
    ],
)
def test_an_old_difference_is_settled_as_the_run_shows_it(
    changes: dict[str, str], expected: tuple[str, str]
) -> None:
    (line,) = (line for line in LINES if line["record"] == "15")
    assert line["table"] == f"{REVENUES}|fund=phl_fund_water"
    assert settled(line | changes, checked(page(77))) == expected

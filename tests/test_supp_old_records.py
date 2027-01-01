import pytest
from tests.bib_statements import evidence
from tests.supp_tables import FY2010, REVENUES, checked, page, report

from checkedtables.checks.engine import Outcome
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.tables.catalog import TABLES

LINES = evidence("step-12/old_records.tsv")
# The acknowledge_totals records of the old repo's supplemental layout file, counted from 1, whose
# report is FY2010.
RECORDS_OF_FY2010 = ["14", "15", "16", "17", "18", "19"]


def settled(line: dict[str, str], edition: CheckedEdition) -> tuple[str, str]:
    """Return what a run shows of an old difference, and the acknowledgment that covers it.

    The difference is ``acknowledged`` when its check fails by its residual on its page and the gate
    covers it, ``passes`` when its check does, ``no_relation`` when no check reads the cell so, and
    ``not_published`` when the catalog has no such table.
    """
    if line["table"].partition("|")[0] not in {each.name for each in TABLES}:
        return "not_published", ""
    at = tuple(line[name] for name in ("check", "table", "row", "column"))
    acknowledged = {
        result.key: id
        for result, id in edition.gate.covered
        if (str(result.residual), str(result.total.page)) == (line["residual"], line["page"])
    }
    for result in edition.report.results:
        key = result.key
        if (key.check_id, str(key.table), str(key.row), key.column) == at:
            if key in acknowledged:
                return "acknowledged", acknowledged[key]
            return "passes" if result.outcome is Outcome.PASS else "open", ""
    return "no_relation", ""


@pytest.mark.enable_socket
def test_each_old_difference_is_settled() -> None:
    edition = report()
    assert {line["edition"] for line in LINES} == {FY2010.id()}
    assert [settled(line, edition) for line in LINES] == [
        (line["outcome"], line["acknowledgment"]) for line in LINES
    ]


def test_the_file_has_a_line_for_each_difference_of_fy2010() -> None:
    assert [line["record"] for line in LINES] == RECORDS_OF_FY2010


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, ("acknowledged", "supplemental-fy2010-water-witness-and-jury-fees")),
        ({"residual": "1427.00"}, ("open", "")),
        ({"column": "actual", "check": "sections_add_up"}, ("passes", "")),
        ({"column": "actual"}, ("no_relation", "")),
        ({"table": "supplemental_encumbrances"}, ("not_published", "")),
    ],
)
def test_an_old_difference_is_settled_as_the_run_shows_it(
    changes: dict[str, str], expected: tuple[str, str]
) -> None:
    (line,) = (line for line in LINES if line["record"] == "15")
    assert line["table"] == f"{REVENUES}|fund=phl_fund_water"
    assert settled(line | changes, checked(page(77))) == expected

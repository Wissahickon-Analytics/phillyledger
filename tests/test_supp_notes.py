"""What the notes of the operating tables say, held to the lists and the pages they rest on."""

from collections import Counter
from decimal import Decimal

import pytest
from packages.datadesk.tests.core.editions import repo
from tests.bib_statements import evidence
from tests.supp_tables import AGENCY_CLASSES, REPORTS, fiscal, report, statements
from tests.test_bib_fund_summary import text

from checkedtables.cells import Amount, Dash
from checkedtables.kinds import DashMeaning

SPEC = repo().catalog.dataset("supplemental_operating")
NOTES = SPEC.notes


def note(starts: str) -> str:
    (only,) = (each for each in NOTES if each.startswith(starts))
    return only


def decimals(printed: Decimal) -> int:
    exponent = printed.as_tuple().exponent
    assert isinstance(exponent, int)
    return -exponent


def test_the_note_of_the_percents_counts_what_the_two_lists_hold() -> None:
    # SUPOP-Q100, SUPOP-Q118
    kinds = [
        Counter(line["kind"] for line in evidence(f"step-12/{name}.tsv"))
        for name in ("percents", "other_percents")
    ]
    beside = [each.total() - each["no_budget"] - each["no_amounts"] for each in kinds]
    told = note("A percent is published as printed.")
    assert f"{beside[0]} percents of the net revenues" in told
    assert f"{beside[1]} of the other five tables" in told
    assert f"{kinds[0]['zero'] + kinds[1]['zero']} of them print 0.00" in told


def test_the_note_of_the_fund_totals_counts_what_the_list_holds() -> None:
    # SUPOP-Q117
    count = len(evidence("step-12/fund_totals.tsv"))
    assert f"they differ in {count} places" in note("Two statements of one report")


def test_the_note_of_the_grants_of_fy2024_counts_what_the_list_holds() -> None:
    # SUPOP-Q98
    (line,) = (
        line
        for line in evidence("step-12/restated.tsv")
        if (line["edition"], line["fund"], line["kind"])
        == (fiscal(2024).id(), "phl_fund_grants_revenue", "year_before")
    )
    assert f"{line['cells']} of the 94 amounts" in note("In the report of FY2024")


def test_the_value_field_holds_the_seven_digits_that_the_note_names() -> None:
    # SUPOP-Q120
    assert SPEC.value_places == 7
    told = note("The value field of this dataset's Parquet file")
    for printed in ("118.9588109", "161.2443492"):
        assert printed in told
        assert decimals(Decimal(printed)) == SPEC.value_places


@pytest.mark.enable_socket
def test_two_cells_alone_need_more_digits_than_the_other_datasets_hold() -> None:
    # SUPOP-Q120
    needed = {
        (of.period.end.year, row.page, column.name): str(cell.printed)
        for of in REPORTS
        for document in report(of).parsed
        for table in document.tables
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if isinstance(cell, Amount) and decimals(cell.printed) > 2
    }
    assert needed == {
        (2023, 39, "percent_collected"): "118.9588109",
        (2024, 39, "percent_collected"): "161.2443492",
    }


@pytest.mark.enable_socket
def test_a_dash_of_dollars_is_zero_but_for_the_two_that_the_note_names() -> None:
    found = [
        (of.period.end.year, table.id.name, row.page, str(row.key), column.name)
        for of in REPORTS
        for document in report(of).parsed
        for table in document.tables
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if isinstance(cell, Dash)
        and column.name != "percent"
        and cell.meaning is not DashMeaning.ZERO
    ]
    agency = "phl_dept_mayors_office_of_community_empowerment_and_oppo"
    assert found == [
        (year, AGENCY_CLASSES, 25, f"agency={agency}|line=subtotal", "encumbrances")
        for year in (2022, 2023)
    ]
    assert "but for two" in note("A dash in a money column")


@pytest.mark.enable_socket
def test_the_prior_column_of_the_grants_of_fy2024_holds_94_amounts() -> None:
    table = statements(report(fiscal(2024)))["phl_fund_grants_revenue"]
    at = [column.name for column in table.columns].index("prior_actual")
    amounts = [row.page for row in table.rows if text(row.cells[at]) not in ("", "-")]
    assert (len(amounts), set(amounts)) == (94, {51, 52, 53})

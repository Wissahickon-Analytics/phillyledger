from collections import Counter
from collections.abc import Iterable
from csv import DictReader
from dataclasses import replace
from decimal import Decimal
from functools import cache

from packages.datadesk.tests.fixtures.p1 import SCAN_RUNS
from tests.test_p1_pages import fixture_page, stem
from tests.test_positions_checks import parsed_document, repo, table_in
from tests.test_registry_data import REPO, versions

from checkedtables.cells import Amount
from checkedtables.lines import page_lines
from datadesk.core.catalog import DatasetSpec, Withheld

P1 = "qcmr_positions"
FY2013 = tuple(
    f"qcmr:{end}:none" for end in ("2012-09-30", "2012-12-31", "2013-03-31", "2013-06-30")
)
JUNE_2012, JUNE_2011 = "qcmr:2012-06-30:none", "qcmr:2011-06-30:none"
JUNE_COLUMN = {"prior_other": "actual_other", "prior_total": "actual_total"}
LISTED = REPO / "docs" / "evidence" / "fy2013-counts" / "removed.tsv"
HEADER = [
    "edition",
    "row_key",
    "column",
    "page",
    "before",
    "after",
    "june_30_2012",
    "june_30_2011",
    "is_canonical",
]
NOTE_1 = (
    "(1) Positions have been transferred to the Grants Revenue Fund. Non-reimbursed expenditures "
    "will be transferred to the General Fund during the fiscal year."
)
NOTE = (
    "NOTE: The material in this report is preliminary and subject to revision and does not "
    "represent an official statement of the City of Philadelphia."
)
Counts = dict[tuple[str, str], Decimal]


def before_decision_64(datasets: Iterable[DatasetSpec]) -> tuple[DatasetSpec, ...]:
    return tuple(
        replace(spec, withheld=tuple(each for each in spec.withheld if each.editions != FY2013))
        for spec in datasets
    )


def record_of_fy2013() -> Withheld:
    (record,) = [each for each in repo().catalog.dataset(P1).withheld if each.editions == FY2013]
    return record


def listed() -> list[dict[str, str]]:
    with LISTED.open(encoding="utf-8", newline="") as file:
        reader = DictReader(file, delimiter="\t")
        assert reader.fieldnames == HEADER
        return list(reader)


@cache
def cells(edition: str) -> dict[tuple[str, str], tuple[int, Amount]]:
    table = table_in(parsed_document(edition))
    return {
        (str(row.key), column.name): (row.page, cell)
        for row in table.rows
        for column, cell in zip(table.columns, row.cells, strict=True)
        if isinstance(cell, Amount)
    }


def counts(edition: str) -> Counts:
    return {key: cell.printed for key, (_, cell) in cells(edition).items()}


def test_the_withheld_counts_of_fy2013_are_the_ones_listed() -> None:
    lines = listed()
    assert Counter(line["edition"] for line in lines) == dict.fromkeys(FY2013, 60)
    keys = {(line["edition"], line["row_key"], line["column"]) for line in lines}
    assert len(keys) == len(lines) == 240
    spec = repo().catalog.dataset(P1)
    assert keys == {
        (edition, str(row), column)
        for edition in FY2013
        for row, column in spec.withheld_in(versions()[edition].edition)
    }
    for line in lines:
        page, cell = cells(line["edition"])[line["row_key"], line["column"]]
        june = line["row_key"], JUNE_COLUMN[line["column"]]
        assert {**line, "is_canonical": ""} == {
            "edition": line["edition"],
            "row_key": line["row_key"],
            "column": line["column"],
            "page": str(page),
            "before": f"{cell.printed:,}",
            "after": "",
            "june_30_2012": cells(JUNE_2012)[june][1].text,
            "june_30_2011": cells(JUNE_2011)[june][1].text,
            "is_canonical": "",
        }


def notes_under_the_rows(edition: str) -> list[list[str]]:
    in_rows = {ref for _, cell in cells(edition).values() for ref in cell.words}
    (run,) = [run for run in SCAN_RUNS if run.edition == edition]
    found = []
    for number in run.grid:
        lines = page_lines(fixture_page(stem(edition, number))).lines
        last = max(
            at for at, line in enumerate(lines) if in_rows & {word.ref for word in line.words}
        )
        found.append([" ".join(word.text for word in line.words) for line in lines[last + 1 :]])
    return found


def test_the_reason_of_the_withheld_counts_of_fy2013_is_true_of_each_row() -> None:
    june_2012, june_2011 = counts(JUNE_2012), counts(JUNE_2011)
    rows = {row for row, _ in june_2012}
    left_out = {str(row) for row in record_of_fy2013().rows}
    assert record_of_fy2013().columns == ("prior_other", "prior_total")
    services = "dept=phl_dept_human_services"
    for edition in FY2013:
        ours = counts(edition)
        assert {row for row, _ in ours} == rows
        for row in rows:
            general, other, total = (
                ours[row, f"prior_{fund}"] for fund in ("general", "other", "total")
            )
            june = tuple(june_2012[row, f"actual_{fund}"] for fund in ("general", "other", "total"))
            assert general == june[0], (edition, row)
            assert other == june_2011[row, "actual_other"], (edition, row)
            assert total == general + other, (edition, row)
            apart = (other != june[1], total != june[2])
            assert apart == (row in left_out, row in left_out), (edition, row)
        assert notes_under_the_rows(edition) == [[NOTE_1, NOTE], [NOTE]]
    ours = counts(FY2013[0])
    assert record_of_fy2013().reason == (
        "These four reports print these counts under Fiscal Year 2012 Year End Actual, and each "
        "differs from the count of June 30, 2012 that the 2012-06-30 edition prints. The Other "
        f"column is a year old. In all {len(rows)} rows of the table it holds the count that the "
        f"2011-06-30 edition prints for June 30, 2011, and in the {len(left_out)} rows withheld "
        "here that count is not the one of June 30, 2012. Each Total adds its row's Other count "
        "to the General Fund count of June 30, 2012. No page of the table prints a note about it. "
        "The counts of June 30, 2012 are in the 2012-06-30 edition, such as "
        f"{june_2012[services, 'actual_other']} in Other and "
        f"{june_2012[services, 'actual_total']:,} in Total for Human Services, where these "
        f"reports print {ours[services, 'prior_other']} and {ours[services, 'prior_total']}."
    )

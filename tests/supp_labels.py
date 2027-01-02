"""The labeled pages of the operating statements, held to what the parser reads, field by field."""

from tests.bib_statements import evidence
from tests.supp_tables import fiscal
from tests.test_bib_fund_summary import text

from checkedtables.table import Row, Table

MONEY_COLUMNS = ("original", "final", "actual", "percent", "prior_actual", "increase")
ACTIVITY_COLUMNS = (
    "original",
    "final",
    "encumbrances",
    "famis",
    "adjustments",
    "expenditures",
    "obligations",
    "unencumbered",
    "percent",
)


def columns_of(table: str) -> tuple[str, ...]:
    return MONEY_COLUMNS if "revenues" in table else ACTIVITY_COLUMNS


def as_read(of: Table) -> list[dict[str, str]]:
    """Return each row of a table as a labeled line gives it.

    A column that the page does not print is "", as a cell that prints nothing is. A parent that
    stands on a page not read here is left out.
    """
    names = [column.name for column in of.columns]
    here = {row.key for row in of.rows}

    def line(row: Row) -> dict[str, str]:
        cells = dict(zip(names, map(text, row.cells), strict=True))
        return {
            "page": str(row.page),
            "label": row.label.printed,
            **{column: cells.get(column, "") for column in columns_of(of.id.name)},
            "kind": row.kind.value,
            "key": str(row.key),
            "parent": str(row.parent) if row.parent in here else "",
        }

    return [line(row) for row in of.rows]


def labeled(table: str, year: int, fund: str, numbers: tuple[int, ...]) -> list[dict[str, str]]:
    """Return the labeled lines of a statement's pages, less the fields that name the statement."""
    named = ("edition", "sha256", "fund", "read_by")
    return [
        {name: value for name, value in line.items() if name not in named}
        for line in evidence(f"labeled/{table}.tsv")
        if (line["edition"], line["fund"]) == (fiscal(year).id(), fund)
        and int(line["page"]) in numbers
    ]

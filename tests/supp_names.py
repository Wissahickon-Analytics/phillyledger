"""The names that the supplemental reports print over their statements and the rows of them."""

from collections import defaultdict
from collections.abc import Sequence

from tests.supp_tables import REPORTS, report

from checkedtables.table import Row
from datadesk.core.context import Parsed

COLUMNS = ("name", "entity", "over", "reports", "first")


def spans(years: Sequence[int]) -> str:
    """Write years as their runs: "2003-2005 2009"."""
    runs: list[list[int]] = []
    for year in years:
        if runs and runs[-1][-1] == year - 1:
            runs[-1].append(year)
        else:
            runs.append([year])
    return " ".join(f"{run[0]}-{run[-1]}" if len(run) > 1 else str(run[0]) for run in runs)


def named(row: Row) -> str | None:
    """Return the fund, department or class that a row's label names, and None where it names none.

    The name of a department stands over its rows, or beside the one line of it. A total and the
    parts of a department name no entity of their own.
    """
    parts = {name: value for name, value in row.key.parts if name != "occurrence"}
    match sorted(parts):
        case ["department"] | ["category", "department"]:
            return parts["department"]
        case ["agency"] | ["fund"]:
            return parts[next(iter(parts))]
        case ["fund", "fund_group"]:
            return parts["fund"]
        case [*_, "class"] | [*_, "class", "unit" | "class_group"]:
            return parts["class"]
        case _:
            return None


def printed_names() -> list[tuple[str, ...]]:
    """Return each name of a fund, department or class, what it names, and the reports with it.

    `over` is "statement" for a name over a statement and "rows" for one over or beside its rows.
    `first` is the first page that prints it.
    """
    found: dict[tuple[str, str, str], list[tuple[int, int]]] = defaultdict(list)
    for of in REPORTS:
        year = of.period.end.year
        for document in report(of).parsed:
            assert isinstance(document.result, Parsed)
            for table, cut in zip(document.tables, document.result.cuts, strict=True):
                for fund in dict(table.id.instance).values():
                    lines = (line.text.partition(" Schedule ")[0] for line in cut.pages[0].header)
                    banner = next(line for line in lines if line.lower().endswith(" fund"))
                    found[fund, banner, "statement"].append((year, table.pages[0]))
                for row in table.rows:
                    if (entity := named(row)) is not None:
                        name = row.label.text.rstrip(": ")
                        found[entity, name, "rows"].append((year, row.page))
    return [
        (name, entity, over, spans(sorted({year for year, _ in at})), "{} p{}".format(*min(at)))
        for (entity, name, over), at in sorted(found.items())
    ]

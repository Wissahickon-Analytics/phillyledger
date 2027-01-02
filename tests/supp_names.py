"""The names that the supplemental reports print over their statements and the rows of them."""

from collections import defaultdict
from collections.abc import Sequence

from tests.supp_tables import REPORTS, report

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


def printed_names() -> list[tuple[str, ...]]:
    """Return each name of a fund or department, what it names, and the reports that print it so.

    A name stands over a statement or over its rows, and a department with one line stands beside
    it. `first` is the first page that prints it.
    """
    found: dict[tuple[str, str, str], list[tuple[int, int]]] = defaultdict(list)
    for of in REPORTS:
        year = of.period.end.year
        for document in report(of).parsed:
            assert isinstance(document.result, Parsed)
            for table, cut in zip(document.tables, document.result.cuts, strict=True):
                lines = (line.text for line in cut.pages[0].header)
                banner = next(line for line in lines if line.lower().endswith(" fund"))
                fund = dict(table.id.instance)["fund"]
                found[fund, banner, "statement"].append((year, table.pages[0]))
                for row in table.rows:
                    parts = dict(row.key.parts)
                    if {*parts} | {"category"} == {"category", "department"}:
                        name = row.label.text.rstrip(": ")
                        found[parts["department"], name, "rows"].append((year, row.page))
    return [
        (name, entity, over, spans(sorted({year for year, _ in at})), "{} p{}".format(*min(at)))
        for (entity, name, over), at in sorted(found.items())
    ]

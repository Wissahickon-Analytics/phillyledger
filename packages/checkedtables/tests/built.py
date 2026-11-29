from dataclasses import replace
from decimal import Decimal

from checkedtables.cells import Amount, Blank, Cell, Dash, NotApplicable
from checkedtables.kinds import DashMeaning, SourceKind, ValueKind
from checkedtables.labels import Label
from checkedtables.refs import Sha256, WordRef
from checkedtables.table import Column, Row, RowKey, RowKind, Table, TableId

SHA = Sha256("a" * 64)
WORDS = (WordRef(SHA, 1, 0),)
T = TableId("t")
COLUMNS = ("total", "general", "other")
ROOT = RowKey.of(line="root")
BLANK = Blank()
DASH = Dash("-", WORDS, DashMeaning.NO_VALUE)
ZERO = Dash("-", WORDS, DashMeaning.ZERO, rule_id="dash-zero")
NA = NotApplicable("N/A", WORDS)


def n(text: str, source: SourceKind = SourceKind.TEXT_LAYER) -> Amount:
    return Amount(Decimal(text), text, WORDS, source)


def key(name: str) -> RowKey:
    return RowKey.of(line=name)


def row(
    name: str,
    *cells: Cell,
    kind: RowKind = RowKind.ITEM,
    parent: RowKey | None = ROOT,
    page: int = 1,
) -> Row:
    label = Label(name, name, name, name, (), None)
    return Row(key(name), kind, label, parent, page, WORDS, cells, None, None)


def root(*cells: Cell) -> Row:
    return row("root", *cells, kind=RowKind.TOTAL, parent=None)


def table(*rows: Row, columns: tuple[str, ...] = COLUMNS, table_id: TableId = T) -> Table:
    printed = tuple(Column(name, ValueKind.COUNT, name, True) for name in columns)
    keys = {r.key for r in rows}
    built = tuple(
        replace(
            r,
            cells=r.cells + (BLANK,) * (len(columns) - len(r.cells)),
            parent=r.parent if r.parent in keys else None,
        )
        for r in rows
    )
    return Table(table_id, SHA, "e1", (1,), printed, built)

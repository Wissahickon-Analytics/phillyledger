"""A closed table's row schema, narrowed to the rows of one edition.

A row that names a registry entity carries no labels, so each department spelling has one home,
the registry (design section 7.2, change 11). `schema_for` fills such a row's labels from
`labels_for` and the row's `forms`. The shell's loader, `datadesk.shell.loaders.rows`, reads
``datadesk/data/rows/<table>.toml`` and returns these values, so nothing here reads TOML.
"""

from dataclasses import dataclass
from typing import assert_never

from checkedtables.kinds import Presence
from checkedtables.refs import Sha256
from checkedtables.rows import RowDef, RowSchema, Truncation
from checkedtables.table import RowKey, RowKind
from datadesk.core.domain import DocumentVersion, Period
from datadesk.core.periods import fiscal_year_of
from datadesk.core.registry.model import LookupScope, Registry
from datadesk.core.registry.resolve import labels_for

_NAME = "{name}"


@dataclass(frozen=True, slots=True)
class RegistryLabels:
    """The labels of a row that names an entity, which only the registry spells.

    Attributes
    ----------
    entity : str
        The entity's id.
    forms : tuple[str, ...]
        Templates of the printed label, each with ``{name}`` once and no other field, such as
        "{name} - Total" for the parent of Civilian and Uniform rows (QPOS-Q37). A row with no
        `forms` in its file has ``("{name}",)``, the name alone.
    """

    entity: str
    forms: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class EditionLabel:
    """A spelling of a table's own line that holds in some files alone, as OCR damage does.

    Attributes
    ----------
    label : str
        The spelling as the words of those files give it, such as Textract's "Women's Hith."
        where the scans print "Women's Hlth." (ENT-Q06).
    editions : tuple[Sha256, ...]
        The files it holds in. Never empty, so an edition label never holds everywhere.

    Raises
    ------
    ValueError
        When `editions` is empty.
    """

    label: str
    editions: tuple[Sha256, ...]

    def __post_init__(self) -> None:
        """Refuse a spelling that names no file."""
        if not self.editions:
            raise ValueError(f"the edition label {self.label!r} names no file")


@dataclass(frozen=True, slots=True)
class SchemaLabels:
    """The labels of a row that belongs to one table, such as Civilian or TOTAL ALL FUNDS.

    Attributes
    ----------
    labels : tuple[str, ...]
        The labels as the table prints them. ``("",)`` is a row that prints no label.
    edition_labels : tuple[EditionLabel, ...]
        The spellings that hold only in the files each names. An entity's spelling of that kind
        is an alias of the registry with `editions`, so a row that names an entity has none.
    """

    labels: tuple[str, ...]
    edition_labels: tuple[EditionLabel, ...] = ()


@dataclass(frozen=True, slots=True)
class RowSource:
    """One ``[[row]]`` of a row schema file, before it is narrowed to an edition.

    The other fields are those of `RowDef`.

    Attributes
    ----------
    labels : RegistryLabels or SchemaLabels
        Where the row's labels come from: the registry or the schema, never both.
    periods : tuple[Period, ...]
        The spans whose editions print the row. An edition is in a span when the span holds
        the edition's period end. Empty for a row that every edition prints. An open end is
        `date.min` or `date.max`.
    absent_editions : tuple[Sha256, ...]
        The files that do not print the row although a period holds them (MSCH-Q23).
    """

    key: RowKey
    kind: RowKind
    labels: RegistryLabels | SchemaLabels
    parent: RowKey | None = None
    within: RowKey | None = None
    follows: RowKey | None = None
    presence: Presence = Presence.REQUIRED
    unit: str | None = None
    periods: tuple[Period, ...] = ()
    absent_editions: tuple[Sha256, ...] = ()


@dataclass(frozen=True, slots=True)
class RowSchemaSource:
    """A table's row schema file: every row of every edition, with the fields of `RowSchema`."""

    table: str
    rows: tuple[RowSource, ...]
    root: RowKey | None = None
    drop: tuple[str, ...] = ()
    truncation: Truncation = Truncation.NONE


def schema_for(source: RowSchemaSource, version: DocumentVersion, reg: Registry) -> RowSchema:
    """Narrow a row schema to the rows and labels of one edition.

    Parameters
    ----------
    source : RowSchemaSource
        The table's row schema file.
    version : DocumentVersion
        The edition's file. Its period end chooses the rows and the fiscal year of the
        labels, and its sha is the file that an alias or `absent_editions` names.
    reg : Registry
        The registry, which spells every row that names an entity.

    Returns
    -------
    RowSchema
        The rows that have no periods or a period that holds the period end, and whose
        `absent_editions` do not name the sha, in file order. A row that names an entity takes
        each spelling of `labels_for` in the table, year and file, put through each of its
        forms, each label once. An entity with no spelling there gives a row with no label,
        which `match_rows` reports as missing_row when the row is required. A row of the
        table's own labels takes them, then each of its edition labels that names the sha.
    """
    day = version.edition.period.end
    scope = LookupScope(source.table, fiscal_year_of(day), version.sha256)
    rows = tuple(
        _row_def(row, reg, scope)
        for row in source.rows
        if (not row.periods or any(period.holds(day) for period in row.periods))
        and version.sha256 not in row.absent_editions
    )
    return RowSchema(source.table, rows, source.root, source.drop, source.truncation)


def _row_def(row: RowSource, reg: Registry, scope: LookupScope) -> RowDef:
    match row.labels:
        case RegistryLabels(entity=entity, forms=forms):
            names = labels_for(reg, entity, scope)
            labels = tuple(dict.fromkeys(form.replace(_NAME, n) for n in names for form in forms))
        case SchemaLabels(labels=printed, edition_labels=bound):
            read = tuple(each.label for each in bound if scope.edition in each.editions)
            labels = (*printed, *read)
            entity = None
        case _:
            assert_never(row.labels)
    return RowDef(
        key=row.key,
        kind=row.kind,
        labels=labels,
        parent=row.parent,
        within=row.within,
        follows=row.follows,
        presence=row.presence,
        entity=entity,
        unit=row.unit,
    )

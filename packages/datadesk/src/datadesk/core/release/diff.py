"""What changed between the rows of two releases, keyed by the release key (design section 3.2).

The diff compares the editions that both releases hold, `(dataset, edition_id)`, key by key: a
key on one side only is a key change, and a key on both sides is a value change, an entity
change or both. The keys of an edition that one release alone holds are added or removed. A key
or entity change needs the owner's acceptance by the diff's sha before it releases.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from json import dumps

from datadesk.core.release.rows import ReleaseRow
from phillyledger.manifest import Sha256


@dataclass(frozen=True, slots=True, order=True)
class ReleaseKey:
    """The key of a release row, which no two rows of one release share.

    Its fields are those of `ReleaseRow`, and keys sort in this order of fields, as the rows of a
    release file do.
    """

    dataset: str
    edition_id: str
    table: str
    table_instance: str
    row_key: str
    column: str


@dataclass(frozen=True, slots=True)
class RowState:
    """What one release holds at a key that the diff compares: the row's value and entity."""

    value: Decimal | None
    entity_id: str | None


@dataclass(frozen=True, slots=True)
class RowChange:
    """One key that the diff lists, with what each release holds there.

    Attributes
    ----------
    before, after : RowState or None
        What the previous and the current release hold at the key. None where that release has
        no row of the key.

    Raises
    ------
    ValueError
        When neither release has a row of the key.
    """

    key: ReleaseKey
    before: RowState | None
    after: RowState | None

    def __post_init__(self) -> None:
        """Refuse a change that neither release holds."""
        if self.before is None and self.after is None:
            raise ValueError(f"neither release has a row of {self.key}")


@dataclass(frozen=True, slots=True)
class RowDiff:
    """The changes from the previous release's rows to the current ones, by release key.

    The five lists partition the keys that changed, except that a key whose value and entity
    both changed is in both of those lists.

    Attributes
    ----------
    added, removed : tuple[RowChange, ...]
        The keys of the editions that only the current, or only the previous, release holds.
    value_changed, entity_changed : tuple[RowChange, ...]
        The keys that both releases hold, whose `value` or `entity_id` differs. Equal numbers
        written with other exponents, such as 29261 and 29261.000000, are one value.
    key_changed : tuple[RowChange, ...]
        The keys that one release alone holds in an edition that both hold.
    """

    added: tuple[RowChange, ...]
    removed: tuple[RowChange, ...]
    value_changed: tuple[RowChange, ...]
    entity_changed: tuple[RowChange, ...]
    key_changed: tuple[RowChange, ...]

    @property
    def sha(self) -> Sha256:
        """The sha256 of the diff's one text, the name an owner accepts it by.

        The text is JSON with no spaces: each list under its name, each change by its key as
        the key sorts, then what each release holds there. A value is written as plain digits
        with no trailing zero after the point, so the text depends on the changes alone and
        not on their order, a value's exponent or the caller's decimal context.
        """
        lists = {
            "added": self.added,
            "removed": self.removed,
            "value_changed": self.value_changed,
            "entity_changed": self.entity_changed,
            "key_changed": self.key_changed,
        }
        text = dumps(
            {
                name: [_written(change) for change in sorted(changes, key=lambda each: each.key)]
                for name, changes in lists.items()
            },
            separators=(",", ":"),
            sort_keys=True,
        )
        return Sha256(sha256(text.encode()).hexdigest())


def diff_rows(previous: Sequence[ReleaseRow], current: Sequence[ReleaseRow]) -> RowDiff:
    """Diff the rows of the previous release against those of the current one.

    An edition is ``(dataset, edition_id)``, since one edition has one file. The keys of an
    edition only the current rows hold are added, and those of an edition only the previous rows
    hold are removed. In an edition both hold, a key on one side alone is a key change, and a
    key on both sides is a value change, an entity change, or both. Each list is sorted by key.

    Raises
    ------
    ValueError
        When two rows of one side have one key.
    """
    before, after = _by_key(previous), _by_key(current)
    editions_before = {(key.dataset, key.edition_id) for key in before}
    editions_after = {(key.dataset, key.edition_id) for key in after}
    added: list[RowChange] = []
    removed: list[RowChange] = []
    value_changed: list[RowChange] = []
    entity_changed: list[RowChange] = []
    key_changed: list[RowChange] = []
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key), after.get(key)
        change = RowChange(key, old, new)
        if (key.dataset, key.edition_id) not in editions_before:
            added.append(change)
        elif (key.dataset, key.edition_id) not in editions_after:
            removed.append(change)
        elif old is None or new is None:
            key_changed.append(change)
        else:
            if old.value != new.value:
                value_changed.append(change)
            if old.entity_id != new.entity_id:
                entity_changed.append(change)
    return RowDiff(
        tuple(added),
        tuple(removed),
        tuple(value_changed),
        tuple(entity_changed),
        tuple(key_changed),
    )


def key_of(row: ReleaseRow) -> ReleaseKey:
    """Return the release key of a row."""
    return ReleaseKey(
        row.dataset, row.edition_id, row.table, row.table_instance, row.row_key, row.column
    )


def _by_key(rows: Sequence[ReleaseRow]) -> dict[ReleaseKey, RowState]:
    """Return what the rows hold at each key, or raise `ValueError` for a key given twice."""
    states: dict[ReleaseKey, RowState] = {}
    for row in rows:
        if (key := key_of(row)) in states:
            raise ValueError(f"two rows have the key {key}")
        states[key] = RowState(row.value, row.entity_id)
    return states


def _written(change: RowChange) -> list[object]:
    """Return a change as the diff's text writes it: the key's fields, then before and after."""
    key = change.key
    fields = [key.dataset, key.edition_id, key.table, key.table_instance, key.row_key, key.column]
    return [*fields, _state(change.before), _state(change.after)]


def _state(state: RowState | None) -> list[str | None] | None:
    if state is None:
        return None
    return [None if state.value is None else _plain(state.value), state.entity_id]


def _plain(value: Decimal) -> str:
    """Write a value in plain digits, with no trailing zero after the point, "0" for zero.

    `format` with "f" and no precision reads no decimal context, so 29261 and 29261.000000
    give "29261" whatever the caller's context.

    Raises
    ------
    ValueError
        For a value that is not finite, which no release file can hold.
    """
    if not value.is_finite():
        raise ValueError(f"{value!r} is not a finite value")
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").removesuffix(".")
    return "0" if text == "-0" else text

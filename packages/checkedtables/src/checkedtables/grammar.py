"""Read rows by rules on their labels, values and style, for tables with no fixed list of rows.

An open table, such as a list of departments that changes from year to year, declares a
`RowGrammar` where a closed table declares a `RowSchema`. `read_grammar` walks its rows in print
order with an implicit ``root`` level and the grammar's slots below it. A row's key comes from
the slots open around it, and its parent is the row that closes its level (design section 3.1.1).
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from re import compile
from typing import assert_never

from checkedtables.labels import Label
from checkedtables.refs import Sha256
from checkedtables.rows import KeyedRow, RawRow, RowMatch, _block, _doc, _head
from checkedtables.table import Finding, RowKey, RowKind, Severity
from checkedtables.text import normalize_label, parse_label


class Values(StrEnum):
    """Whether a rule needs its row to print a value.

    Attributes
    ----------
    ANY
        The rule holds whatever the row prints.
    PRESENT
        The rule holds when a lane holds a word of the row, as `RawRow.has_values` reads it.
    ABSENT
        The rule holds when no lane does, as for a heading.
    """

    ANY = "any"
    PRESENT = "present"
    ABSENT = "absent"


class Style(StrEnum):
    """Whether a rule needs its row's label to be bold.

    A row whose style is unknown, as on an OCR page, gets a BLOCK ``style_unavailable`` from
    the first rule that its label and values match when that rule reads a style, so a bold rule
    never matches nothing in silence on a scan (design change 5).

    Attributes
    ----------
    ANY
        The rule reads no style.
    BOLD
        The rule holds when every label word is bold.
    NOT_BOLD
        The rule holds when a label word is not bold.
    """

    ANY = "any"
    BOLD = "bold"
    NOT_BOLD = "not_bold"


@dataclass(frozen=True, slots=True)
class AllSlots:
    """The `closes` of a grand total, which closes every open level, ``root`` included."""


@dataclass(frozen=True, slots=True)
class RowRule:
    """One kind of row that an open table prints, told by its label, its values and its style.

    Attributes
    ----------
    name : str
        The rule's name, which a finding quotes.
    kind : RowKind
        What a row of the rule is in the table.
    pattern : str
        A regex matched at the start of the row's `Label.text`, ignoring case.
    values : Values
        Whether the row must print a value.
    style : Style
        Whether the row's label must be bold.
    within : str or None
        The slot that must be open for the rule to hold, as `RowDef.within` names a block. So a
        table may key a line one way under a refining heading and another way under none.
    opens : str or None
        The slot the row opens, with its normalized label as the slot's value. An ITEM is the
        first row of the slot it opens. Any other valued row owns the slot.
    closes : tuple[str, ...] or AllSlots
        The slots the row closes, each with every deeper slot. The rows that wait in them take
        the row as their parent. `AllSlots` closes ``root`` too.
    key : tuple[str, ...]
        The names of the row's key parts. A slot's part is the slot's value, and the part
        ``"label"`` is the row's normalized label. With no `key` and no `fixed`, the key is
        the value of every open slot, as for a heading.
    fixed : tuple[tuple[str, str], ...]
        Key parts that every row of the rule has, such as ``(("line", "total"),)``.
    """

    name: str
    kind: RowKind
    pattern: str
    values: Values = Values.ANY
    style: Style = Style.ANY
    within: str | None = None
    opens: str | None = None
    closes: tuple[str, ...] | AllSlots = ()
    key: tuple[str, ...] = ()
    fixed: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class Unique:
    """Keys that never repeat. Two rows of one key are a BLOCK ``duplicate_row``."""


@dataclass(frozen=True, slots=True)
class Occurrences:
    """Keys that may repeat inside one value of a slot, as the names of a list do (change 6).

    A key that two or more rows of one value of the block get gains the part
    ``("occurrence", n)``, numbered from 1 in print order. A key that does not repeat gains
    none. A row keyed while the block is closed is numbered alone, so its key still repeats.

    Attributes
    ----------
    block : str
        The slot whose values the keys are numbered in, or ``"root"`` for the whole table.
    """

    block: str


Repeats = Unique | Occurrences


@dataclass(frozen=True, slots=True)
class RowGrammar:
    """The rules of an open table.

    Attributes
    ----------
    table : str
        The table's name, which the findings of `read_grammar` name.
    slots : tuple[str, ...]
        The levels that a row can open, outer to inner. ``root`` is implicit and always open.
    rules : tuple[RowRule, ...]
        The rules, tried in order. A row takes the first that matches.
    drop : tuple[str, ...]
        Regexes for the body lines that are furniture, for the table's ``BodyRule.drop``.
        `read_grammar` does not read them.
    repeats : Repeats
        Whether a key may repeat.

    Raises
    ------
    ValueError
        When a slot repeats or is named ``root``, ``label`` or ``occurrence``, when
        `Occurrences` numbers in a block that is neither ``root`` nor a slot, or when a rule
        names a slot the grammar lacks, both opens and closes, or gives two key parts one name.
    """

    table: str
    slots: tuple[str, ...]
    rules: tuple[RowRule, ...]
    drop: tuple[str, ...] = ()
    repeats: Repeats = Unique()

    def __post_init__(self) -> None:
        """Refuse a grammar whose rules name a slot it lacks or give a key two parts of a name."""
        levels = ("root", *self.slots)
        if len(set(levels)) != len(levels) or {"label", "occurrence"} & set(self.slots):
            raise ValueError(f"{self.table}: a slot repeats or takes a reserved name: {levels}")
        if isinstance(self.repeats, Occurrences) and self.repeats.block not in levels:
            raise ValueError(f"{self.table}: occurrences are numbered in no slot: {self.repeats}")
        for rule in self.rules:
            closes = () if isinstance(rule.closes, AllSlots) else rule.closes
            unknown = [k for k in rule.key if k != "label" and k not in self.slots]
            named = closes if rule.within is None else (*closes, rule.within)
            unknown += [slot for slot in named if slot not in self.slots]
            if unknown or (rule.opens is not None and rule.opens not in self.slots):
                raise ValueError(f"{self.table}.{rule.name}: unknown slot {unknown or rule.opens}")
            if rule.opens is not None and rule.closes != ():
                raise ValueError(f"{self.table}.{rule.name}: a rule both opens and closes")
            names = [*rule.key, *(name for name, _ in rule.fixed), "occurrence"]
            if len(set(names)) != len(names):
                raise ValueError(f"{self.table}.{rule.name}: key parts share a name: {names}")


@dataclass(frozen=True, slots=True)
class _Level:
    """An open level of the walk.

    `depth` is 0 for ``root`` and counts the grammar's slots from 1, outer to inner. `owner` is
    the index of the valued row that opened the level, which keeps its rows when it closes.
    `pending` holds the indices of the rows that wait in it for a parent.
    """

    slot: str
    depth: int
    value: str
    owner: int | None = None
    pending: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class _Placed:
    """A keyed row before the walk ends, with its key parts sorted by name and its group."""

    raw: RawRow
    label: Label
    kind: RowKind
    parts: tuple[tuple[str, str], ...]
    group: str | int


def read_grammar(
    raws: Sequence[RawRow], grammar: RowGrammar, initial: tuple[tuple[str, str], ...] = ()
) -> RowMatch:
    """Key each raw row of an open table by its grammar, and hang it under the row that closes it.

    The walk follows the nine rules of design section 3.1.1. A row takes the first rule whose
    pattern, values and style match. A row that opens a slot already open with its normalized
    label continues it. Otherwise the slot and every deeper slot close, and their rows move up a
    level. A closing row is the parent of the rows of the slots it closes, and joins the level
    above them. A valued opener owns its slot, and its rows take it as parent whatever closes
    the slot, but an ITEM adds nothing up, so one that opens a slot joins it as its first row. A
    heading joins no level. Any other row joins the innermost open level. Keys are built after the
    walk, so a parent's key is the key its row ends with.

    Parameters
    ----------
    raws : Sequence[RawRow]
        The table's raw rows, in print order across pages.
    grammar : RowGrammar
        The table's rules.
    initial : tuple[tuple[str, str], ...]
        ``(slot, label)`` pairs that open slots before the first row, in the grammar's slot
        order, each with its label normalized, as a single-agency fund banner seeds the agency
        slot (ENT-Q32, SUPOP-Q07).

    Returns
    -------
    RowMatch
        The keyed rows in print order. A row's key is the value of each slot that its rule's
        `key` names, read before the row closes anything, its normalized label for ``"label"``,
        then its `fixed` parts. An opener reads the slots open after it opens, its own included.
        A rule with no `key` and no `fixed` keys by every such slot. A row whose closer never
        came has no parent. The findings, each on the row's page with the subject
        ``"<doc sha8>:<table>:<printed label>"``: BLOCK ``unknown_row`` for a row that no rule
        matches, BLOCK ``style_unavailable`` for a row with no style whose first rule reads one,
        BLOCK ``unkeyed_row`` for a row whose key names a slot that is not open, which opens and
        closes nothing, and WARN ``continued_heading`` for a value-less row that continues its
        slot, or opens one that an earlier heading of its key opened, and makes no row. Then
        BLOCK ``duplicate_row`` for each key that two or more rows
        got, named by the key, on the page of the second. The first row keeps the key, and each
        later row makes no row, so no two rows share a key.

    Raises
    ------
    ValueError
        When `initial` names a slot twice or a slot that the grammar lacks.
    """
    seeds = dict(initial)
    if len(seeds) != len(initial) or not seeds.keys() <= set(grammar.slots):
        raise ValueError(f"{grammar.table}: initial names a slot twice or no slot: {initial}")
    doc = _doc(raws)
    subject = f"{_head(doc)}:{grammar.table}"
    depths = {slot: depth for depth, slot in enumerate(("root", *grammar.slots))}
    root = _Level("root", 0, "")
    seeded = (_Level(s, depths[s], normalize_label(seeds[s])) for s in grammar.slots if s in seeds)
    levels = [root, *seeded]
    placed: list[_Placed] = []
    parents: dict[int, int] = {}
    findings: list[Finding] = []
    for raw in raws:
        label = parse_label(raw.prefix, raw.label_words)
        named = f"{subject}:{label.printed}"
        opened = {level.slot for level in levels}
        rules = [rule for rule in grammar.rules if rule.within is None or rule.within in opened]
        match _rule_for(raw, label, rules, named, doc):
            case Finding() as finding:
                findings.append(finding)
            case RowRule() as rule:
                home = len(depths) if rule.opens is None else depths[rule.opens]
                own = next((level for level in levels if level.slot == rule.opens), None)
                continues = own is not None and own.value == label.norm
                if continues and not raw.has_values():
                    message = f"{label.text!r} continues the open {rule.opens} and makes no row"
                    findings.append(
                        Finding(Severity.WARN, "continued_heading", named, message, raw.page, doc)
                    )
                    continue
                visible = (level for level in levels[1:] if continues or level.depth < home)
                view = {level.slot: level.value for level in visible}
                if rule.opens is not None:
                    view[rule.opens] = label.norm
                parts = _parts(rule, label, view)
                if not parts:
                    message = f"rule {rule.name!r} keys {label.text!r} by a slot that is not open"
                    findings.append(_block("unkeyed_row", named, message, raw, doc))
                    continue
                index = len(placed)
                group = _group(grammar.repeats, view, index)
                placed.append(_Placed(raw, label, rule.kind, parts, group))
                closing = _closing_depth(rule.closes, depths)
                if rule.opens is not None and not continues:
                    levels, moved = _close(levels, home, None)
                    if rule.kind is RowKind.ITEM:
                        levels.append(_Level(rule.opens, home, label.norm, pending=(index,)))
                    else:
                        owner = index if raw.has_values() else None
                        levels.append(_Level(rule.opens, home, label.norm, owner))
                    parents |= moved
                elif closing is not None:
                    levels, moved = _close(levels, closing, index)
                    levels = levels or [root]
                    parents |= moved
                if rule.kind is not RowKind.HEADING and index not in levels[-1].pending:
                    at = max(n for n, level in enumerate(levels) if level.depth < home)
                    levels[at] = replace(levels[at], pending=(*levels[at].pending, index))
            case unreachable:
                assert_never(unreachable)
    keys = _keys(placed)
    by_key: dict[RowKey, list[KeyedRow]] = {}
    for n, row in enumerate(placed):
        parent = keys[parents[n]] if n in parents else None
        by_key.setdefault(keys[n], []).append(
            KeyedRow(row.raw, row.label, keys[n], row.kind, parent)
        )
    for key, repeats in by_key.items():
        if len(repeats) > 1 and all(row.kind is RowKind.HEADING for row in repeats):
            for row in repeats[1:]:
                message = f"{row.label.text!r} is an earlier heading's and makes no row"
                named = f"{subject}:{row.label.printed}"
                findings.append(
                    Finding(Severity.WARN, "continued_heading", named, message, row.raw.page, doc)
                )
        elif len(repeats) > 1:
            pages = ", ".join(str(row.raw.page) for row in repeats)
            message = f"{len(repeats)} rows get this key, on pages {pages}, and the first is kept"
            duplicate = _block("duplicate_row", f"{subject}:{key}", message, repeats[1].raw, doc)
            findings.append(duplicate)
    return RowMatch(tuple(repeats[0] for repeats in by_key.values()), tuple(findings))


def _rule_for(
    raw: RawRow, label: Label, rules: Sequence[RowRule], named: str, doc: Sha256 | None
) -> RowRule | Finding:
    """Return the first rule that matches the row, or the finding of why none can."""
    for rule in rules:
        if not (compile(f"(?i){rule.pattern}").match(label.text) and _holds(rule.values, raw)):
            continue
        match rule.style:
            case Style.ANY:
                return rule
            case Style.BOLD | Style.NOT_BOLD:
                if raw.bold is None:
                    message = f"rule {rule.name!r} reads {rule.style} on a row with no style"
                    return _block("style_unavailable", named, message, raw, doc)
                if raw.bold is (rule.style is Style.BOLD):
                    return rule
            case _:
                assert_never(rule.style)
    message = f"no rule of the grammar matches {label.text!r}"
    return _block("unknown_row", named, message, raw, doc)


def _holds(values: Values, raw: RawRow) -> bool:
    match values:
        case Values.ANY:
            return True
        case Values.PRESENT:
            return raw.has_values()
        case Values.ABSENT:
            return not raw.has_values()
        case _:
            assert_never(values)


def _parts(rule: RowRule, label: Label, view: dict[str, str]) -> tuple[tuple[str, str], ...]:
    """Return a row's key parts sorted by name, or none when its key names a closed slot."""
    if not rule.key and not rule.fixed:
        return tuple(sorted(view.items()))
    if any(name != "label" and name not in view for name in rule.key):
        return ()
    named = ((name, label.norm if name == "label" else view[name]) for name in rule.key)
    return tuple(sorted((*named, *rule.fixed)))


def _group(repeats: Repeats, view: dict[str, str], index: int) -> str | int:
    """Return the group a row's key is numbered in, where the row's own index is a group alone."""
    match repeats:
        case Unique():
            return index
        case Occurrences(block="root"):
            return "root"
        case Occurrences(block=block):
            return view.get(block, index)
        case _:
            assert_never(repeats)


def _closing_depth(closes: tuple[str, ...] | AllSlots, depths: dict[str, int]) -> int | None:
    """Return the depth from which a row closes every level, or None when it closes nothing."""
    match closes:
        case AllSlots():
            return 0
        case tuple():
            return min((depths[slot] for slot in closes), default=None)
        case _:
            assert_never(closes)


def _close(
    levels: Sequence[_Level], depth: int, closer: int | None
) -> tuple[list[_Level], dict[int, int]]:
    """Close every level at `depth` or deeper, deepest first.

    A closed level's rows take its owner as parent, else the closer. With no closer, as when a
    slot opens with another label, the rows of a level with no owner move up to the level
    above. Returns the levels still open and the parent of each row that found one.
    """
    kept = [level for level in levels if level.depth < depth]
    parents: dict[int, int] = {}
    carried: tuple[int, ...] = ()
    for level in reversed([level for level in levels if level.depth >= depth]):
        rows = (*level.pending, *carried)
        parent = closer if level.owner is None else level.owner
        carried = rows if parent is None else ()
        if parent is not None:
            parents |= dict.fromkeys(rows, parent)
    if carried:
        kept[-1] = replace(kept[-1], pending=(*kept[-1].pending, *carried))
    return kept, parents


def _keys(placed: Sequence[_Placed]) -> list[RowKey]:
    """Return each row's key, numbered by occurrence where its parts repeat in its group."""
    counts: dict[tuple[str | int, tuple[tuple[str, str], ...]], int] = {}
    for row in placed:
        counts[row.group, row.parts] = counts.get((row.group, row.parts), 0) + 1
    seen: dict[tuple[str | int, tuple[tuple[str, str], ...]], int] = {}
    keys: list[RowKey] = []
    for row in placed:
        shared = (row.group, row.parts)
        seen[shared] = seen.get(shared, 0) + 1
        number = (("occurrence", str(seen[shared])),) if counts[shared] > 1 else ()
        keys.append(RowKey(tuple(sorted((*row.parts, *number)))))
    return keys

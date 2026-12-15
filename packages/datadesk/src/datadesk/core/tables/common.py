"""What the table modules of several families share: the link from a section to its department."""

from collections.abc import Sequence
from dataclasses import replace
from typing import assert_never

from checkedtables.rows import KeyedRow
from checkedtables.table import Finding, RowKey, Severity
from datadesk.core.context import ParseContext
from datadesk.core.registry.model import Ambiguous, EntityKind, LookupScope, Resolved, Unknown
from datadesk.core.registry.resolve import resolve


def link_departments(
    rows: Sequence[KeyedRow], ctx: ParseContext, slot: str, table: str
) -> tuple[tuple[KeyedRow, ...], tuple[Finding, ...]]:
    """Put the registry's department in place of each printed section that a grammar keyed.

    `read_grammar` keys a row by the normalized label of the section it is under. Each distinct
    value of `slot` resolves once, as the label of the row that opened it, in the edition's
    table, fiscal year and file. A row whose key holds a value that resolved takes the
    department's id in place of the value, in its key and in its parent's, and the id as its
    entity. So a heading that the City respells keeps its rows' keys (shape 7 of
    ``docs/plans/bib-obligation-history.md``).

    Parameters
    ----------
    rows : Sequence[KeyedRow]
        The rows of `read_grammar`, in print order, with the row that opened each value of
        `slot`.
    slot : str
        The grammar's slot that a department opens, such as ``"dept"``.

    Returns
    -------
    tuple[tuple[KeyedRow, ...], tuple[Finding, ...]]
        The rows, in order, and a finding for each value that did not link, on the page of the
        row that opened it, with the subject ``"<sha8>:<table>:<printed label>"``: WARN
        ``unknown_department`` when no department answers to it and BLOCK
        ``ambiguous_department`` when two or more do. Their rows keep the value. A value whose
        department an earlier value took is BLOCK ``duplicate_row``, with the subject
        ``"<sha8>:<table>:<key>"``, and its rows make no row, as in `read_grammar`.

    Raises
    ------
    KeyError
        When no row opened a value, as one that `read_grammar`'s `initial` seeds.
    """
    scope = LookupScope(table, ctx.fiscal_year, ctx.version.sha256)
    openers = {
        row.label.norm: row for row in reversed(rows) if _value(row.key, slot) == row.label.norm
    }
    sha = ctx.version.sha256
    ids: dict[str, str] = {}
    dropped: set[str] = set()
    findings: list[Finding] = []
    for value in dict.fromkeys(_value(row.key, slot) for row in rows):
        if value is None:
            continue
        opener = openers[value]
        label, page = opener.label, opener.raw.page
        named = f"{sha[:8]}:{table}:{label.printed}"
        match resolve(ctx.registry, EntityKind.DEPARTMENT, label, scope):
            case Resolved(entity_id=entity) if entity in ids.values():
                key = f"{sha[:8]}:{table}:{RowKey.of(**{slot: entity})}"
                message = f"{label.text!r} names the department of an earlier heading"
                findings.append(Finding(Severity.BLOCK, "duplicate_row", key, message, page, sha))
                dropped.add(value)
            case Resolved(entity_id=entity):
                ids[value] = entity
            case Unknown():
                message = f"no department answers to {label.text!r}"
                findings.append(
                    Finding(Severity.WARN, "unknown_department", named, message, page, sha)
                )
            case Ambiguous(candidates=candidates):
                message = f"{label.text!r} names each of {', '.join(candidates)}"
                finding = Finding(Severity.BLOCK, "ambiguous_department", named, message, page, sha)
                findings.append(finding)
            case unreachable:
                assert_never(unreachable)
    linked = tuple(_linked(row, slot, ids) for row in rows if _value(row.key, slot) not in dropped)
    return linked, tuple(findings)


def _value(key: RowKey, slot: str) -> str | None:
    return dict(key.parts).get(slot)


def _linked(row: KeyedRow, slot: str, ids: dict[str, str]) -> KeyedRow:
    value = _value(row.key, slot)
    return replace(
        row,
        key=_relinked(row.key, slot, ids),
        parent=None if row.parent is None else _relinked(row.parent, slot, ids),
        entity=ids[value] if value is not None and value in ids else row.entity,
    )


def _relinked(key: RowKey, slot: str, ids: dict[str, str]) -> RowKey:
    parts = dict(key.parts)
    value = parts.get(slot)
    if value is not None and value in ids:
        parts[slot] = ids[value]
    return RowKey.of(**parts)

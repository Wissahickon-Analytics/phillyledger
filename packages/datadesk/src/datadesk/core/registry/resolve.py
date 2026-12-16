"""Find the entity a printed label names, and the spellings of an entity, where a table reads it.

`resolve_fund` and `normalize_printed_code` join with the first table that reads a fund banner
or a printed code (design section 15).
"""

from checkedtables.labels import Label
from checkedtables.text import normalize_label, squash
from datadesk.core.registry.model import (
    Alias,
    Ambiguous,
    Dated,
    EntityKind,
    LookupScope,
    MatchedBy,
    Registry,
    Resolution,
    Resolved,
    Unknown,
)


def resolve(reg: Registry, kind: EntityKind, label: Label, scope: LookupScope) -> Resolution:
    """Return the entity of a kind that a printed label names where `scope` reads it.

    The candidates are the official names of the kind's entities that hold where `scope` reads,
    by their fiscal years and their tables, and each alias of such an entity that holds there,
    as `labels_for` says.
    A department's label may name a group, as Streets names Streets with Sanitation in FY2018
    to FY2025 (design section 7.2), so DEPARTMENT takes the groups' spellings too. A label
    matches a spelling exact on its normalized form, and only when none does, on its squashed
    form. No prefix and no fuzzy match counts.

    Parameters
    ----------
    label : Label
        The label as `parse_label` read it, whose `norm` and `squash` are matched.

    Returns
    -------
    Resolution
        `Resolved` when the matches of the first form that has any name one entity, by its name
        when the label is one, else by its alias. `Ambiguous` when they name two or more.
        `Unknown` when no spelling matches.
    """
    kinds = {kind, EntityKind.GROUP} if kind is EntityKind.DEPARTMENT else {kind}
    of_kind = {entity.id for entity in reg.entities if entity.kind in kinds}
    names = (
        (entity.id, name.value, MatchedBy.NAME)
        for entity in reg.entities
        if entity.id in of_kind
        for name in entity.names
        if _name_holds(name, scope)
    )
    aliases = (
        (alias.entity, alias.label, MatchedBy.ALIAS)
        for alias in reg.aliases
        if alias.entity in of_kind and _alias_holds(alias, scope)
    )
    spellings = [(entity, normalize_label(text), via) for entity, text, via in (*names, *aliases)]
    exact = [(entity, via) for entity, norm, via in spellings if norm == label.norm]
    squashed = [(entity, via) for entity, norm, via in spellings if squash(norm) == label.squash]
    for matched in (exact, squashed):
        match sorted({entity for entity, _ in matched}):
            case []:
                continue
            case [entity]:
                vias = {via for _, via in matched}
                return Resolved(
                    entity, MatchedBy.NAME if MatchedBy.NAME in vias else MatchedBy.ALIAS
                )
            case candidates:
                return Ambiguous(label.text, tuple(candidates))
    return Unknown(label.text)


def labels_for(reg: Registry, entity: str, scope: LookupScope) -> tuple[str, ...]:
    """Return every spelling that the registry allows for an entity where `scope` reads it.

    Parameters
    ----------
    reg : Registry
        The registry.
    entity : str
        The entity's id.
    scope : LookupScope
        The table, the fiscal year and the file.

    Returns
    -------
    tuple[str, ...]
        The entity's official names whose fiscal years hold the year and whose tables, when it
        names any, hold the table, in registry order, then
        each alias of the entity whose tables hold the table, whose fiscal years hold the year
        and whose editions, when it names any, hold the file. Each spelling once. Empty for an
        id that the registry lacks.
    """
    names = (
        name.value
        for found in reg.entities
        if found.id == entity
        for name in found.names
        if _name_holds(name, scope)
    )
    aliases = (
        alias.label
        for alias in reg.aliases
        if alias.entity == entity and _alias_holds(alias, scope)
    )
    return tuple(dict.fromkeys((*names, *aliases)))


def _name_holds(name: Dated, scope: LookupScope) -> bool:
    """Return whether an official name holds in the scope's fiscal year and its table."""
    return (not name.tables or scope.table in name.tables) and _holds(
        name.first_fy, name.last_fy, scope.fiscal_year
    )


def _alias_holds(alias: Alias, scope: LookupScope) -> bool:
    """Return whether an alias holds in the scope's table, its fiscal year and its file."""
    return (
        scope.table in alias.tables
        and _holds(alias.first_fy, alias.last_fy, scope.fiscal_year)
        and (not alias.editions or scope.edition in alias.editions)
    )


def _holds(first_fy: int | None, last_fy: int | None, fiscal_year: int) -> bool:
    """Return whether a span of fiscal years, with None for an open end, holds the year."""
    return (first_fy is None or first_fy <= fiscal_year) and (
        last_fy is None or fiscal_year <= last_fy
    )

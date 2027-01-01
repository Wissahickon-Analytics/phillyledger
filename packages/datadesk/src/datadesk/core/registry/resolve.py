"""Find the entity a printed label or fund banner names, and an entity's spellings."""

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


def resolve_fund(reg: Registry, banner: str, code: str | None, fiscal_year: int) -> Resolution:
    """Return the fund that a statement's banner names, by its name and then by its code.

    A code may pass from one fund to another, as 150 passed from Budget Stabilization to
    Philadelphia County Demolition (BIB-Q45), so names and codes hold only in their fiscal years.

    Parameters
    ----------
    banner : str
        The fund's name as the page prints it, such as "Hotel Room Rental Tax", matched to an
        official name on its normalized form. No alias counts.
    code : str or None
        The fund's number as printed, such as "010" or "01-011", or None where none prints.
    fiscal_year : int
        The fiscal year of the edition.

    Returns
    -------
    Resolution
        `Resolved` by NAME when one fund has the name, with a `conflict` when the printed code is
        not a code of that fund. `Resolved` by CODE when no fund has the name and one has the
        code. `Ambiguous` when two or more funds have the name, or else the code. `Unknown` when
        no fund has either.
    """
    funds = [entity for entity in reg.entities if entity.kind is EntityKind.FUND]
    norm = normalize_label(banner)
    named = sorted(
        {
            fund.id
            for fund in funds
            for name in fund.names
            if normalize_label(name.value) == norm
            and _holds(name.first_fy, name.last_fy, fiscal_year)
        }
    )
    printed = None if code is None else normalize_printed_code(code)
    coded = sorted(
        {
            fund.id
            for fund in funds
            for each in fund.codes
            if each.value == printed and _holds(each.first_fy, each.last_fy, fiscal_year)
        }
    )
    match named, coded:
        case [fund], _:
            conflict = None
            if code is not None and fund not in coded:
                others = " and ".join(coded) or "no fund"
                conflict = f"{banner!r} prints the code {code!r}, which is of {others}"
            return Resolved(fund, MatchedBy.NAME, conflict)
        case [], [fund]:
            return Resolved(fund, MatchedBy.CODE)
        case [], []:
            return Unknown(banner)
        case _:
            return Ambiguous(banner, tuple(named or coded))


def normalize_printed_code(code: str) -> str:
    """Return a printed fund number in the form the registry's `codes` hold.

    The part after a hyphen is the fund's number, and the last zero of its three digits goes, as
    the City's own two-digit fund numbers have it. So "010" is "01" and "02-150" is "15". The
    Budget Stabilization Fund prints as "011" and as "01-011" in one book (FY2021 pages 68 and
    69), and both are "011".
    """
    number = code.rpartition("-")[2]
    return number.removesuffix("0") if len(number) == 3 else number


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

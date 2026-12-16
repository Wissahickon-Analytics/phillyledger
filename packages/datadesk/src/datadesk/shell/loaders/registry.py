"""Read the registry's TOML files with strict pydantic models.

A file holds arrays of tables: one array for each `EntityKind`, named by its value, such as
``[[department]]``, then ``[[alias]]`` and ``[[relation]]``. A name, code or parent is an inline
table, as ``{ value = "Fleet Services", first_fy = 2022 }``, and a name may add its ``tables``.
Each record is read on its own, and its reader builds the core's value, so a value that breaks
the rule of its dataclass is a finding of the record.
"""

from collections import Counter
from collections.abc import Sequence
from functools import partial
from tomllib import TOMLDecodeError, loads
from types import MappingProxyType
from typing import Annotated

from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

from checkedtables.refs import Sha256
from checkedtables.table import Finding, Severity
from datadesk.core.context import Refused
from datadesk.core.registry.model import (
    Alias,
    Dated,
    Entity,
    EntityKind,
    Registry,
    Relation,
    RelationKind,
    Residual,
)
from datadesk.shell.loaders.findings import built_by, finding


class _Dated(BaseModel):
    """A name, code or parent, as its inline table writes it."""

    model_config = ConfigDict(strict=True, extra="forbid")

    value: str
    first_fy: int | None = None
    last_fy: int | None = None

    def dated(self) -> Dated:
        """Return the value as the core holds it."""
        return Dated(self.value, self.first_fy, self.last_fy)


class _Name(_Dated):
    """An official name, with the tables it holds in when it names any."""

    tables: list[str] = []

    def dated(self) -> Dated:
        """Return the name as the core holds it."""
        return Dated(self.value, self.first_fy, self.last_fy, tuple(self.tables))


_DatedList = list[Annotated[Dated, built_by(_Dated.dated, _Dated)]]
_NameList = list[Annotated[Dated, built_by(_Name.dated, _Name)]]


class _Entity(BaseModel):
    """One record of an array that an `EntityKind` names, such as ``[[department]]``."""

    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    names: _NameList = []
    codes: _DatedList = []
    parents: _DatedList = []
    members: list[str] = []
    residual: Annotated[Residual, built_by(Residual)] = Residual.NO

    def entity(self, kind: EntityKind) -> Entity:
        """Return the entity of the kind its array names, as the core holds it."""
        return Entity(
            self.id,
            kind,
            tuple(self.names),
            tuple(self.codes),
            tuple(self.parents),
            tuple(self.members),
            self.residual,
        )


class _Alias(BaseModel):
    """One ``[[alias]]``."""

    model_config = ConfigDict(strict=True, extra="forbid")

    entity: str
    label: str
    tables: list[str] = []
    first_fy: int | None = None
    last_fy: int | None = None
    editions: list[Annotated[Sha256, built_by(Sha256)]] = []

    def alias(self) -> Alias:
        """Return the alias as the core holds it, which refuses an alias with no table."""
        return Alias(
            self.entity,
            self.label,
            tuple(self.tables),
            self.first_fy,
            self.last_fy,
            tuple(self.editions),
        )


class _Relation(BaseModel):
    """One ``[[relation]]``."""

    model_config = ConfigDict(strict=True, extra="forbid")

    kind: Annotated[RelationKind, built_by(RelationKind)]
    source: str
    target: str
    first_fy: int
    last_fy: int | None = None
    fund: str | None = None
    evidence: str

    def relation(self) -> Relation:
        """Return the relation as the core holds it."""
        return Relation(
            self.kind,
            self.source,
            self.target,
            self.first_fy,
            self.last_fy,
            self.fund,
            self.evidence,
        )


_ENTITIES = MappingProxyType(
    {
        kind: TypeAdapter(Annotated[Entity, built_by(partial(_Entity.entity, kind=kind), _Entity)])
        for kind in EntityKind
    }
)
_ALIAS = TypeAdapter(Annotated[Alias, built_by(_Alias.alias, _Alias)])
_RELATION = TypeAdapter(Annotated[Relation, built_by(_Relation.relation, _Relation)])


def load_registry(texts: Sequence[tuple[str, str]]) -> Registry | Refused:
    """Read the registry from the text of each of its files.

    Each value must have its type exactly: a bool is not an integer, and an integer is not a
    string.

    Parameters
    ----------
    texts : Sequence[tuple[str, str]]
        Each file's path, which the findings name, and its text, in the order to read them.

    Returns
    -------
    Registry or Refused
        The entities, relations and aliases in file order. Or every problem as a BLOCK finding,
        and no exception: for a file, with the path as subject, registry_not_toml,
        registry_bad_value for TOML that `tomllib` cannot read for another reason, such as an
        integer too long to convert or an array nested too deep, and registry_unknown_field for
        an array that names no kind; registry_wrong_type, with ``"<path>:<array>"``, for an
        array that is not an array of tables; for a record, with the subject
        ``"<path>:<array> <n>"``, the record's first problem as pydantic reports it, which is
        registry_unknown_field, registry_missing_field, registry_wrong_type or
        registry_bad_value, such as a sha that is not one, an alias with no table or a kind
        that is not a member; and registry_duplicate_id, with the id as subject.
    """
    entities: list[Entity] = []
    aliases: list[Alias] = []
    relations: list[Relation] = []
    findings: list[Finding] = []
    for path, text in texts:
        try:
            arrays = loads(text)
        except TOMLDecodeError as error:
            findings.append(Finding(Severity.BLOCK, "registry_not_toml", path, str(error)))
            continue
        except (ValueError, RecursionError) as error:
            findings.append(Finding(Severity.BLOCK, "registry_bad_value", path, str(error)))
            continue
        for name, records in arrays.items():
            if name not in (*EntityKind, "alias", "relation"):
                message = f"unknown array {name}"
                findings.append(Finding(Severity.BLOCK, "registry_unknown_field", path, message))
                continue
            if not isinstance(records, list):
                subject = f"{path}:{name}"
                findings.append(
                    Finding(Severity.BLOCK, "registry_wrong_type", subject, "not an array")
                )
                continue
            for number, record in enumerate(records, 1):
                try:
                    match name:
                        case "alias":
                            aliases.append(_ALIAS.validate_python(record))
                        case "relation":
                            relations.append(_RELATION.validate_python(record))
                        case _:
                            entities.append(_ENTITIES[EntityKind(name)].validate_python(record))
                except ValidationError as error:
                    findings.append(finding("registry", f"{path}:{name} {number}", error))
    findings += [
        Finding(Severity.BLOCK, "registry_duplicate_id", id, f"{count} entities have the id {id}")
        for id, count in Counter(entity.id for entity in entities).items()
        if count > 1
    ]
    if findings:
        return Refused(tuple(findings))
    return Registry(tuple(entities), tuple(relations), tuple(aliases))

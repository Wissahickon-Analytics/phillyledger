"""What the three TOML loaders share: a field built by a rule, and a problem as a finding.

Each loader names its findings with its own prefix, ``rowschema``, ``registry`` or ``catalog``,
and gives the subject of the record it validated.
"""

from collections.abc import Callable
from types import MappingProxyType

from pydantic import GetPydanticSchema, ValidationError
from pydantic_core import ErrorDetails, core_schema

from checkedtables.table import Finding, Severity

_CODES = MappingProxyType(
    {
        "missing": "missing_field",
        "missing_field": "missing_field",
        "extra_forbidden": "unknown_field",
        "value_error": "bad_value",
        "entity_with_labels": "entity_with_labels",
        "wrong_table": "wrong_table",
        "unknown_shape": "unknown_shape",
        "string_type": "wrong_type",
        "int_type": "wrong_type",
        "date_type": "wrong_type",
        "list_type": "wrong_type",
        "model_type": "wrong_type",
        "too_short": "wrong_type",
        "too_long": "wrong_type",
    }
)


def built_by(build: Callable[..., object], given: object = str) -> GetPydanticSchema:
    """Read a value of the type `given`, strictly, and build a field's value from it.

    A `ValueError` of `build` is pydantic's ``value_error``, so a value that breaks the rule of
    the type it builds is the loader's bad_value, and one that is not of the type `given` is its
    wrong_type. `given` may be a private model, whose fields are then read first.
    """
    return GetPydanticSchema(
        lambda _type, handler: core_schema.no_info_after_validator_function(build, handler(given))
    )


def findings(prefix: str, subject: str, error: ValidationError) -> tuple[Finding, ...]:
    """Return a BLOCK finding for each problem of one record, in the order pydantic reports them.

    Pydantic reports each field's problem in field order and an unknown field after them. The
    code is `prefix`, ``_`` and what `_CODES` maps the error's type to, and a type that `_CODES`
    does not name is wrong_type. The message is pydantic's ``msg`` after the field's place.
    """
    problems = error.errors(include_url=False, include_input=False, include_context=False)
    return tuple(
        Finding(
            Severity.BLOCK,
            f"{prefix}_{_CODES.get(problem['type'], 'wrong_type')}",
            subject,
            _message(problem),
        )
        for problem in problems
    )


def finding(prefix: str, subject: str, error: ValidationError) -> Finding:
    """Return the BLOCK finding of a record's first problem, as `findings` gives it."""
    return findings(prefix, subject, error)[0]


def _message(problem: ErrorDetails) -> str:
    place = ".".join(map(str, problem["loc"]))
    return f"{place}: {problem['msg']}" if place else problem["msg"]

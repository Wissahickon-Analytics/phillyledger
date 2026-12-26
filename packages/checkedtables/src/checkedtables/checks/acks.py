"""Acknowledgments of check failures, and the gate that decides whether an edition passes.

When a person reads a failure on the page and finds that the source prints it, they record an
`Acknowledgment`. One of the kind `UNCERTAIN_READING` says only that nobody knows whether the source
prints the failure. Each expectation of a record names one failure by its key, residual, page and
operands. `match_acknowledgments` matches them to a report's failures and gives the `Gate`
(design section 8.4).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from checkedtables.checks.engine import CheckReport, FailureKey, Operand, Result
from checkedtables.refs import Sha256
from checkedtables.table import Finding, RowKey, Severity, TableId


class AckKind(StrEnum):
    """Why a record covers a failure.

    The first four say that the failure comes from the source and not from the parser. None of them
    covers an extraction error, which a word source or a reviewed reading fixes (MSCH-Q27,
    MSCH-Q28). The last covers a failure that may come from either, and its record says so.

    Attributes
    ----------
    SOURCE_ARITHMETIC
        The printed parts do not add to the printed total.
    SOURCE_TYPO
        One printed cell is blank, repeated or misplaced.
    SOURCE_OMISSION
        The total leaves out a printed row.
    LAYOUT_EXCEPTION
        The relation does not hold by design in this edition.
    UNCERTAIN_READING
        The failure reads a number whose reading is uncertain, so a misreading or the source's own
        numbers may be the reason.
    """

    SOURCE_ARITHMETIC = "source_arithmetic"
    SOURCE_TYPO = "source_typo"
    SOURCE_OMISSION = "source_omission"
    LAYOUT_EXCEPTION = "layout_exception"
    UNCERTAIN_READING = "uncertain_reading"


@dataclass(frozen=True, slots=True)
class ExpectedFailure:
    """One failure that an acknowledgment covers, as it was read from the page.

    It claims a failure only when the residual, the page and the `operands` tuple agree.

    Attributes
    ----------
    key : FailureKey
        The key of the failure.
    residual : Decimal or None
        The failure's residual. None only for a MISSING_TOTAL.
    page : int
        The 1-based page of the total.
    operands : tuple[tuple[str, str, str, str], ...]
        Each operand as its table, its row key, its column and its value, the total first and
        then the parts sorted. The table is its `TableId` as text, so a swap of two values
        between tables at one row and column reopens the failure (67-1). A value is the printed
        number with its sign, in fixed point, such as "-134" or "1.50". A dash that a rule reads
        as zero is "0", since the engine gives it the value 0 (67-12). An operand with no number
        gives the kind of its cell, such as "blank" or "dash". No coordinates, so a moved line
        still matches.
    """

    key: FailureKey
    residual: Decimal | None
    page: int
    operands: tuple[tuple[str, str, str, str], ...]

    @staticmethod
    def of(failure: Result) -> "ExpectedFailure":
        """Return the expectation that claims exactly this failure, as a person writes it."""
        return ExpectedFailure(
            failure.key, failure.residual, failure.total.page, _operands(failure)
        )


@dataclass(frozen=True, slots=True)
class Acknowledgment:
    """A record that some failures come from the source, or may, with the reason.

    Attributes
    ----------
    id : str
        The record's stable id.
    kind : AckKind
        Why the record covers the failures.
    expects : tuple[ExpectedFailure, ...]
        The failures it covers, at least one.
    reason : str
        What the page shows, in words.
    reviewed_by : str
        Who read the page, or the command that wrote the record from what others read.
    reviewed_on : date
        The day of that reading.
    root : str or None
        An id that groups one defect repeated across editions.

    Raises
    ------
    ValueError
        When its id is blank, since the checks file names a covered failure by it (67-5), or
        when it names no failure.
    """

    id: str
    kind: AckKind
    expects: tuple[ExpectedFailure, ...]
    reason: str
    reviewed_by: str
    reviewed_on: date
    root: str | None = None

    def __post_init__(self) -> None:
        """Refuse a blank id and an acknowledgment that names no failure."""
        if not self.id.strip():
            raise ValueError("an acknowledgment needs an id")
        if not self.expects:
            raise ValueError(f"{self.id}: an acknowledgment must name what it covers")


@dataclass(frozen=True, slots=True)
class Gate:
    """Whether the documents of one edition pass, and each item that stops them.

    Failures sort by key, where a None row or column sorts before any other. Expectations sort
    by the id of their acknowledgment, then by key, residual, page and operands.

    Attributes
    ----------
    covered : tuple[tuple[Result, str], ...]
        Each failure that exactly one expectation claims, with the id of its acknowledgment.
    blocking : tuple[Result, ...]
        Each BLOCK failure that no expectation claims.
    findings : tuple[Finding, ...]
        The report's BLOCK findings in scope, sorted.
    unused : tuple[tuple[str, ExpectedFailure], ...]
        Each expectation whose key no failure has, with the id of its acknowledgment.
    mismatched : tuple[tuple[str, ExpectedFailure, Result], ...]
        Each expectation whose failure differs from it in residual, page or `operands`, with
        the id of its acknowledgment and the failure.
    double_covered : tuple[Result, ...]
        Each failure that two or more expectations claim.
    refused : tuple[tuple[str, ExpectedFailure], ...]
        Each expectation whose row key has an occurrence part, which print order gives, so it
        is never matched (change 6).
    """

    covered: tuple[tuple[Result, str], ...]
    blocking: tuple[Result, ...]
    findings: tuple[Finding, ...]
    unused: tuple[tuple[str, ExpectedFailure], ...]
    mismatched: tuple[tuple[str, ExpectedFailure, Result], ...]
    double_covered: tuple[Result, ...]
    refused: tuple[tuple[str, ExpectedFailure], ...]

    @property
    def passed(self) -> bool:
        """Whether the edition passes: every list but `covered` is empty."""
        return not (
            self.blocking
            or self.findings
            or self.unused
            or self.mismatched
            or self.double_covered
            or self.refused
        )


def match_acknowledgments(
    report: CheckReport, acks: Sequence[Acknowledgment], scope: frozenset[Sha256]
) -> Gate:
    """Match the expectations of `acks` to the failures of `report`, and decide the gate.

    `scope` holds the shas of the documents the gate decides, those of one edition. A failure or
    an expectation of another document is in no list. A finding is out of scope only when the
    whole sha of the document it names, its `doc_sha256`, is not in scope, so two files whose
    shas open with the same eight characters never block each other's gates (67-3). A BLOCK
    finding that names no document blocks every gate.

    Each expectation in scope is refused when its row key has an occurrence part, else unused
    when no failure has its key, else mismatched when the failure differs from it in residual,
    page or `operands`, and else it claims the failure. A failure that one expectation claims is
    covered, one that two or more claim is double covered, and a BLOCK failure that none claims
    blocks.

    Raises
    ------
    ValueError
        When two failures in scope share a key, since an expectation could not tell them apart.
        The engine gives each instance its own key, so this is a bug (design section 9).
    """
    failures = _failures(report, scope)
    expectations = sorted(
        ((ack.id, each) for ack in acks for each in ack.expects if each.key.doc_sha256 in scope),
        key=_expectation_order,
    )
    claims: dict[FailureKey, list[str]] = {key: [] for key in failures}
    unused: list[tuple[str, ExpectedFailure]] = []
    mismatched: list[tuple[str, ExpectedFailure, Result]] = []
    refused: list[tuple[str, ExpectedFailure]] = []
    for ack_id, each in expectations:
        failure = failures.get(each.key)
        if each.key.row is not None and each.key.row.has_occurrence:
            refused.append((ack_id, each))
        elif failure is None:
            unused.append((ack_id, each))
        elif _differences(each, failure):
            mismatched.append((ack_id, each, failure))
        else:
            claims[failure.key].append(ack_id)
    keys = sorted(failures, key=_key_order)
    return Gate(
        covered=tuple((failures[key], claims[key][0]) for key in keys if len(claims[key]) == 1),
        blocking=tuple(
            failures[key]
            for key in keys
            if not claims[key] and failures[key].severity is Severity.BLOCK
        ),
        findings=tuple(
            sorted(
                finding
                for finding in report.findings
                if finding.severity is Severity.BLOCK and _in_scope(finding, scope)
            )
        ),
        unused=tuple(unused),
        mismatched=tuple(mismatched),
        double_covered=tuple(failures[key] for key in keys if len(claims[key]) > 1),
        refused=tuple(refused),
    )


_KeyOrder = tuple[str, str, TableId, tuple[RowKey, ...], tuple[str, ...]]


def _failures(report: CheckReport, scope: frozenset[Sha256]) -> dict[FailureKey, Result]:
    """Index the report's failures in scope by key, refusing two of one key."""
    own = [failure for failure in report.failures() if failure.key.doc_sha256 in scope]
    index = {failure.key: failure for failure in own}
    if len(index) != len(own):
        raise ValueError("two failures in scope share a key")
    return index


def _differences(expected: ExpectedFailure, failure: Result) -> tuple[str, ...]:
    """Return the names of the fields in which an expectation differs from its failure."""
    found = (
        ("residual", expected.residual != failure.residual),
        ("page", expected.page != failure.total.page),
        ("operands", expected.operands != _operands(failure)),
    )
    return tuple(name for name, differs in found if differs)


def _operands(failure: Result) -> tuple[tuple[str, str, str, str], ...]:
    """Return a failure's operands as `ExpectedFailure.operands` holds them."""
    return (_printed(failure.total), *sorted(_printed(part) for part in failure.parts))


def _printed(operand: Operand) -> tuple[str, str, str, str]:
    """Return an operand's table, row key, column and value, or its cell's kind for no value."""
    value = operand.cell.value if operand.value is None else _fixed_point(operand.value)
    return (str(operand.table), str(operand.row), operand.column, value)


def _fixed_point(value: Decimal) -> str:
    """Return a number as text with no exponent, such as "-134" or "0.000000002".

    ``str`` and an f-string read the thread's decimal context, whose ``capitals`` turns "2E-9"
    into "2e-9". The "f" format gives the same text under any context.
    """
    return format(value, "f")


def _in_scope(finding: Finding, scope: frozenset[Sha256]) -> bool:
    """Return whether a finding names a document in scope, or names none."""
    return finding.doc_sha256 is None or finding.doc_sha256 in scope


def _key_order(key: FailureKey) -> _KeyOrder:
    """Return a sort key for a failure key, where no row or column sorts first.

    `FailureKey` orders its fields as they are, and a None row against a `RowKey` raises
    `TypeError`. An expectation may hold either None.
    """
    row = () if key.row is None else (key.row,)
    column = () if key.column is None else (key.column,)
    return (key.doc_sha256, key.check_id, key.table, row, column)


def _expectation_order(
    entry: tuple[str, ExpectedFailure],
) -> tuple[str, _KeyOrder, tuple[Decimal, ...], int, tuple[tuple[str, str, str, str], ...]]:
    """Return a sort key that orders an acknowledgment's expectations by every field."""
    ack_id, expected = entry
    residual = () if expected.residual is None else (expected.residual,)
    return (ack_id, _key_order(expected.key), residual, expected.page, expected.operands)

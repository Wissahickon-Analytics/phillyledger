"""The rows of a release's checks file, and the text a person reads, from a report and its gate.

`report_rows` writes no cell's value, so a checks file names a withheld cell and never shows it
(decision 23, design section 8.3).
"""

from checkedtables.checks.acks import ExpectedFailure, Gate, _differences, _fixed_point
from checkedtables.checks.engine import CheckReport, FailureKey, Result
from checkedtables.table import Finding, Severity

_HEADER = (
    "doc_sha256",
    "check_id",
    "table",
    "row",
    "column",
    "outcome",
    "severity",
    "residual",
    "bound",
    "page",
    "n_parts",
    "acknowledgment",
)

_Item = tuple[str, str, str]


def report_rows(report: CheckReport, gate: Gate) -> tuple[tuple[str, ...], ...]:
    """Return the header, then one row of text for each result of the report, in its order.

    A row holds the file's sha, the check's id, the table, the total's row key and column, the
    outcome, the severity, the residual, the bound, the total's page, the count of parts and the
    id of the acknowledgment that covers the result. A `Decimal` is written in fixed point, any
    other value as ``str`` writes it, and None gives "". A result that no acknowledgment covers,
    a double-covered one included, gives "" as its acknowledgment. No field holds an operand's
    value.
    """
    covered = dict(gate.covered)
    return (_HEADER, *(_row(result, covered.get(result, "")) for result in report.results))


def render_text(report: CheckReport, gate: Gate) -> str:
    """Return the gate's verdict, then its open items grouped by document and check.

    A document is the first eight characters of its sha, and a finding is grouped under the
    document it names, or under "no document", in a group called "findings". The open
    items are the gate's blocking and double-covered failures, its mismatched, unused and
    refused expectations and its findings, and each WARN failure of the report that no
    acknowledgment covers. Pass the report the gate was matched on, since those WARN failures
    come from the whole report.
    """
    settled = {result for result, _ in gate.covered} | set(gate.double_covered)
    warned = (r for r in report.failures() if r.severity is Severity.WARN and r not in settled)
    items = (
        *(_failure_item("blocking", result) for result in gate.blocking),
        *(_failure_item("double covered", result) for result in gate.double_covered),
        *(_failure_item("warning", result) for result in warned),
        *(
            _expected_item(f"mismatched {ack}", e, "differs in " + ", ".join(_differences(e, r)))
            for ack, e, r in gate.mismatched
        ),
        *(_expected_item(f"unused {ack}", e, "no failure has this key") for ack, e in gate.unused),
        *(
            _expected_item(f"refused {ack}", expected, "its row key has an occurrence part")
            for ack, expected in gate.refused
        ),
        *(_finding_item(finding) for finding in gate.findings),
    )
    verdict = "passed" if gate.passed else "blocked"
    counts = f"results {len(report.results)}, failures {len(report.failures())}"
    lines = [f"gate {verdict}: {counts}, covered {len(gate.covered)}"]
    shown: tuple[str, str] | None = None
    for document, group, text in sorted(items, key=lambda item: item[:2]):
        if shown is None or document != shown[0]:
            lines.append(document)
        if (document, group) != shown:
            lines.append(f"  {group}")
        shown = (document, group)
        lines.append(f"    {text}")
    return "\n".join(lines) + "\n"


def _row(result: Result, acknowledgment: str) -> tuple[str, ...]:
    key = result.key
    return (
        str(key.doc_sha256),
        key.check_id,
        str(key.table),
        _text(key.row),
        _text(key.column),
        str(result.outcome),
        str(result.severity),
        "" if result.residual is None else _fixed_point(result.residual),
        _fixed_point(result.bound),
        str(result.total.page),
        str(len(result.parts)),
        acknowledgment,
    )


def _text(value: object) -> str:
    return "" if value is None else str(value)


def _where(key: FailureKey) -> str:
    """Return the table, row key and column of a key, leaving out a None."""
    return " ".join(_text(part) for part in (key.table, key.row, key.column) if part is not None)


def _failure_item(label: str, result: Result) -> _Item:
    """Return a failure's document, check and line, with its residual, bound and page."""
    residual = "none" if result.residual is None else _fixed_point(result.residual)
    bound = _fixed_point(result.bound)
    shown = f"{result.outcome}, residual {residual}, bound {bound}, page {result.total.page}"
    key = result.key
    return (key.doc_sha256[:8], key.check_id, f"{label} {_where(key)}: {shown}")


def _expected_item(label: str, expected: ExpectedFailure, note: str) -> _Item:
    """Return an expectation's document, check and line, with what it expects."""
    residual = "none" if expected.residual is None else _fixed_point(expected.residual)
    key = expected.key
    shown = f"expects residual {residual}, page {expected.page}; {note}"
    return (key.doc_sha256[:8], key.check_id, f"{label} {_where(key)}: {shown}")


def _finding_item(finding: Finding) -> _Item:
    """Return a finding under the document its subject names, in the group "findings"."""
    page = "" if finding.page is None else f", page {finding.page}"
    text = f"{finding.code} {finding.subject}: {finding.message}{page}"
    document = "no document" if finding.doc_sha256 is None else finding.doc_sha256[:8]
    return (document, "findings", text)

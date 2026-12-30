"""Move the old repo's acknowledgment records onto the failures of the new checks.

gov-budget-data acknowledged a printed total that its parts contradict with an
``acknowledge_totals`` record: a label pattern, the residuals it expects and the pages of a cut
file that held the table's pages alone. `propose_rekey` finds the failures of the new checks that
each old residual names, and gives one `Acknowledgment` with an expectation for every failure
its cell causes, or names the residuals no failure has. `datadesk acks migrate` prints the
proposals, and a person reviews them against the page before they become ``data/acks`` files
(design section 8.4).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from json import dumps
from re import compile, escape
from typing import assert_never

from checkedtables.checks.acks import AckKind, Acknowledgment, ExpectedFailure
from checkedtables.checks.engine import Result
from checkedtables.text import normalize_label
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.periods import fiscal_quarter, month_ending


@dataclass(frozen=True, slots=True)
class LegacyAck:
    """One ``acknowledge_totals`` record of the old repo, as the shell read it.

    Attributes
    ----------
    layout : str
        The id of the old layout that holds it, such as "qcmr_positions_fy08_q2_source_acks".
    dataset : str
        The release dataset of its document, such as "qcmr_positions".
    period_end : date
        The last day of its edition's period, such as 2007-12-31 for the document
        "qcmr_positions_fy08_q2".
    label_pattern : str
        A pattern over the printed label of the total's row, where ``*`` stands for any text,
        such as "District Attorney - Total". A label that prints on two lines may be its first
        line alone, such as "LESS: TOTAL PICA WAGE, EARNINGS AND".
    residuals : tuple[Decimal, ...]
        The residuals it expects, each the printed total less the sum of its printed parts.
    reason : str
        Why the source prints the residuals, as the old record gives it.
    pages : tuple[int, ...]
        The 1-based pages of the old cut file that it names. The cut file held the table's pages
        alone, in order, so its page n is the table's nth page in the whole report. The table of
        a collections report fills the report, so there page n is page n.
    """

    layout: str
    dataset: str
    period_end: date
    label_pattern: str
    residuals: tuple[Decimal, ...]
    reason: str
    pages: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Rekeyed:
    """An old record whose residuals name failures of the new checks, as one acknowledgment.

    Attributes
    ----------
    stem : str
        The stem of the edition's file, which names the acknowledgments file to write.
    unmatched : tuple[Decimal, ...]
        The old residuals that no failure has, in the old record's order.
    """

    old: LegacyAck
    stem: str
    acknowledgment: Acknowledgment
    unmatched: tuple[Decimal, ...]


@dataclass(frozen=True, slots=True)
class Unmatched:
    """An old record none of whose residuals a failure of the new checks has."""

    old: LegacyAck


@dataclass(frozen=True, slots=True)
class Unchecked:
    """An old record of an edition that no checked edition is, so nothing can match it."""

    old: LegacyAck


def propose_rekey(
    old: LegacyAck, checked: Sequence[CheckedEdition], reviewed_by: str, reviewed_on: date
) -> Rekeyed | Unmatched | Unchecked:
    """Find the failures that an old record's residuals name, and propose their acknowledgment.

    A failure is named by a residual when it is the record's edition's, its residual equals the
    residual, its total's page is one of the record's pages in the whole report, and the label of
    its total's row matches the pattern, both read as ``normalize_label`` reads a label. A pattern
    that no row's label matches whole names each row whose label starts with it. One
    wrong cell fails each check that reads it, so a residual can name several failures, and the
    acknowledgment expects each (`docs/plans/step-07.md`, fact 21). Old fingerprints, column
    indices and row indices are not read.

    The acknowledgment's id is the dataset, the month or the fiscal quarter, and the label, as
    "qcmr-positions-fy2008-q1-total-all-funds" or "collections-city-2024-07-total-tax-revenue".
    Its kind is SOURCE_OMISSION when the old reason
    says "omission", and SOURCE_ARITHMETIC otherwise. Its reason is the old reason when each old
    residual names a failure. When one names none, the old reason says what the source prints
    for it and no failure bears that out, so the reason quotes the old reason as the old
    record's words, then says that no failure on the pattern's row, on the record's pages, has
    that residual.

    Raises
    ------
    ValueError
        When two checked editions of the record's dataset end on its day.
    """
    editions = [
        each
        for each in checked
        if (each.dataset, each.version.edition.period.end) == (old.dataset, old.period_end)
    ]
    if not editions:
        return Unchecked(old)
    if len(editions) > 1:
        raise ValueError(f"{len(editions)} checked editions of {old.dataset} end {old.period_end}")
    (edition,) = editions
    named = [(residual, _named(old, edition, residual)) for residual in old.residuals]
    failures = sorted({f for _, found in named for f in found}, key=lambda failure: failure.key)
    if not failures:
        return Unmatched(old)
    unmatched = tuple(residual for residual, found in named if not found)
    fiscal_year, quarter = fiscal_quarter(old.period_end)
    monthly = edition.version.edition.period == month_ending(old.period_end)
    period = f"{old.period_end:%Y-%m}" if monthly else f"fy{fiscal_year}-q{quarter}"
    label = "-".join(normalize_label(old.label_pattern.replace("*", " ")).split())
    ack_id = f"{old.dataset.replace('_', '-')}-{period}-{label}"
    omission = "omission" in old.reason.casefold()
    kind = AckKind.SOURCE_OMISSION if omission else AckKind.SOURCE_ARITHMETIC
    reason = old.reason
    if unmatched:
        listed = " or ".join(_signed(residual) for residual in unmatched)
        pages = " or ".join(str(page) for page in _pages(old, edition))
        reason = (
            f'The old record said "{old.reason}" No failure of the new checks on the row'
            f" {old.label_pattern} of page {pages} has the residual {listed}."
        )
    expects = tuple(ExpectedFailure.of(failure) for failure in failures)
    acknowledgment = Acknowledgment(ack_id, kind, expects, reason, reviewed_by, reviewed_on)
    return Rekeyed(old, edition.version.edition.stem(), acknowledgment, unmatched)


def render_acks(acks: Sequence[Acknowledgment]) -> str:
    """Write acknowledgments as the TOML of one ``data/acks/<dataset>/<stem>.toml`` file.

    Each operand goes on its own line, the total first and then the parts sorted, as
    `load_acks` reads them back. TOML has no null, so a None root or residual is left out.
    """
    blocks: list[str] = []
    for ack in acks:
        lines = [
            "[[acknowledgment]]",
            f"id = {dumps(ack.id)}",
            f"kind = {dumps(ack.kind.value)}",
            *(() if ack.root is None else (f"root = {dumps(ack.root)}",)),
            f"reason = {dumps(ack.reason)}",
            f"reviewed_by = {dumps(ack.reviewed_by)}",
            f"reviewed_on = {ack.reviewed_on.isoformat()}",
        ]
        for expected in ack.expects:
            key = expected.key
            lines += [
                "",
                "  [[acknowledgment.expects]]",
                f"  doc_sha256 = {dumps(key.doc_sha256)}",
                f"  check = {dumps(key.check_id)}",
                f"  table = {dumps(str(key.table))}",
                f"  row = {dumps(str(key.row))}",
                f"  column = {dumps(key.column)}",
                *(
                    ()
                    if expected.residual is None
                    else (f"  residual = {dumps(format(expected.residual, 'f'))}",)
                ),
                f"  page = {expected.page}",
                "  operands = [",
                *(f"    {dumps(list(operand))}," for operand in expected.operands),
                "  ]",
            ]
        blocks.append("\n".join(lines) + "\n")
    return "\n".join(blocks)


def render_migration(proposals: Sequence[Rekeyed | Unmatched | Unchecked]) -> str:
    """Write what `datadesk acks migrate` prints: each proposed file, then each old residual left.

    Each file opens with a comment line that names its path under ``data/acks``, and holds the
    acknowledgments of its edition in the order of the proposals. Then one line names each old
    residual that no failure has, and each old record of an edition that was not checked.
    """
    files: dict[tuple[str, str], list[Acknowledgment]] = {}
    left: list[str] = []
    for proposal in proposals:
        match proposal:
            case Rekeyed(old=old, stem=stem, acknowledgment=ack, unmatched=unmatched):
                files.setdefault((old.dataset, stem), []).append(ack)
                left += [_left(old, residual) for residual in unmatched]
            case Unmatched(old=old):
                left += [_left(old, residual) for residual in old.residuals]
            case Unchecked(old=old):
                left.append(f"unchecked {old.layout} {old.label_pattern!r}: no checked edition")
            case unhandled:
                assert_never(unhandled)
    written = [
        f"# {dataset}/{stem}.toml\n{render_acks(acks)}" for (dataset, stem), acks in files.items()
    ]
    return "\n".join([*written, "".join(f"{line}\n" for line in left)] if left else written)


def _named(old: LegacyAck, edition: CheckedEdition, residual: Decimal) -> tuple[Result, ...]:
    """Return the failures of the edition that one old residual names, as `propose_rekey` says."""
    tables = [table for document in edition.parsed for table in document.tables]
    pages = _pages(old, edition)
    labels = {(table.id, row.key): row.label.norm for table in tables for row in table.rows}
    pattern = compile(
        ".*".join(escape(normalize_label(part)) for part in old.label_pattern.split("*"))
    )
    whole = any(pattern.fullmatch(label) for label in labels.values())
    matches = pattern.fullmatch if whole else pattern.match
    return tuple(
        failure
        for failure in edition.report.failures()
        if failure.residual == residual
        and failure.total.page in pages
        and matches(labels.get((failure.total.table, failure.total.row), ""))
    )


def _pages(old: LegacyAck, edition: CheckedEdition) -> tuple[int, ...]:
    """Return the pages of the whole report that the old record's pages of the cut file are."""
    tables = [table for document in edition.parsed for table in document.tables]
    return tuple(
        sorted({table.pages[n - 1] for table in tables for n in old.pages if n <= len(table.pages)})
    )


def _signed(residual: Decimal) -> str:
    """Write an old residual as a person reads it, with its sign, as "+10" or "-9".

    The zeros after the point go from the text of the "f" format, which reads no decimal
    context, so the caller's context neither rounds "-134.0" nor gains a flag.
    """
    written = format(residual, "f")
    if "." in written:
        written = written.rstrip("0").removesuffix(".")
    return written if residual < 0 else f"+{written}"


def _left(old: LegacyAck, residual: Decimal) -> str:
    """Write the line that names an old residual that no failure of the new checks has."""
    return f"unmatched {old.layout} {old.label_pattern!r} {_signed(residual)}: no failure has it"

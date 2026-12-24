"""Read the panel's files under ``docs/evidence/panel``, and write their lines.

Each file is a header line and one record on each line, tab separated with no quoting, and every
line ends in a newline. A loader returns the core's records, or `Refused` with a BLOCK finding for
each line that is none.
"""

from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import astuple
from datetime import date
from decimal import Decimal, InvalidOperation
from types import MappingProxyType

from checkedtables.refs import Box, Sha256
from checkedtables.table import Finding, Severity
from datadesk.core.context import Refused
from datadesk.core.panel.cells import BatchCell, BatchKind, Half, ScoreCell, Stratum
from datadesk.core.panel.ink import InkRead, parse_votes, render_votes
from datadesk.core.panel.page import OtherFigure
from datadesk.core.panel.reads import Call, CellName, PanelCell, PanelRead, Reader
from datadesk.core.panel.sums import SumCheck
from datadesk.core.release.plan import Approval
from phillyledger.manifest import Sha256 as ManifestSha256

SCORE_CELLS = "score_cells.tsv"
BATCH_CELLS = "batch_cells.tsv"
CALLS = "runs.tsv"
INK_READS = "reads/ink.tsv"
SCORES = "scores.md"
APPROVAL = "approval.tsv"
SUM_CHECKS = "sum_checks.tsv"
OTHER_FIGURES = "other_figures.tsv"
READS = MappingProxyType({reader: f"reads/{reader}.tsv" for reader in Reader})

_NAME = "doc_sha256\ttable\trow_key\tcolumn"
_SCORE_HEADER = f"stratum\thalf\tedition\t{_NAME}\tpage\tbox\tseen\tvalue\tother_reports\torder"
_BATCH_HEADER = f"batch\tkind\t{_NAME}\tpage\tbox\tseen\tbefore\tother_reports"
_READ_HEADER = f"{_NAME}\trun\tread"
_INK_HEADER = f"{_NAME}\tvotes"
_CALL_HEADER = "reader\trun\tmodel\tbatch\tread_on\tprompt_sha256"
_SUM_HEADER = f"{_NAME}\theld\tsums\tread\tcall\tread_on\tprompt_sha256"
_FIGURE_HEADER = f"{_NAME}\tvalue\tother_reports"
_APPROVAL_HEADER = "approved_on\tpage_sha256\twords"
_BETWEEN_SUMS = "; "


def load_score_cells(text: str) -> tuple[ScoreCell, ...] | Refused:
    """Read ``score_cells.tsv``, whose lines each name one cell once.

    A line whose ``order`` is not the first 12 characters of its cell's `CellName.order` is
    refused, since the split and the batches rest on it.
    """
    return _records(SCORE_CELLS, text, _SCORE_HEADER, _score_cell, lambda each: each.cell.name)


def load_batch_cells(text: str) -> tuple[BatchCell, ...] | Refused:
    """Read ``batch_cells.tsv``, whose lines each name one cell once, in whichever batch."""
    return _records(BATCH_CELLS, text, _BATCH_HEADER, _batch_cell, lambda each: each.cell.name)


def load_reads(
    reader: Reader, text: str, cells: Collection[CellName] | None
) -> tuple[PanelRead, ...] | Refused:
    """Read one reader's file, whose lines each hold one read of one of `cells` in one run.

    With no `cells` a line may name any cell.
    """

    def build(fields: Sequence[str]) -> PanelRead:
        *name, run, read = fields
        return PanelRead(_known(name, cells), _whole(run), read)

    return _records(READS[reader], text, _READ_HEADER, build, lambda each: (each.cell, each.run))


def load_ink_reads(text: str, cells: Collection[CellName] | None) -> tuple[InkRead, ...] | Refused:
    """Read the classifier's file, whose lines each hold its votes on one of `cells`.

    With no `cells` a line may name any cell.
    """

    def build(fields: Sequence[str]) -> InkRead:
        *name, votes = fields
        return InkRead(_known(name, cells), parse_votes(votes))

    return _records(INK_READS, text, _INK_HEADER, build, lambda each: each.cell)


def load_calls(text: str) -> tuple[Call, ...] | Refused:
    """Read ``runs.tsv``, whose lines each name one call of one reader."""
    return _records(
        CALLS, text, _CALL_HEADER, _call, lambda each: (each.reader, each.run, each.batch)
    )


def load_sum_checks(text: str) -> tuple[SumCheck, ...] | Refused:
    """Read ``sum_checks.tsv``, whose lines each hold what the check said of one operand."""
    return _records(SUM_CHECKS, text, _SUM_HEADER, _sum_check, lambda each: each.cell)


def load_other_figures(text: str) -> tuple[OtherFigure, ...] | Refused:
    """Read ``other_figures.tsv``, whose lines each hold one figure that another report prints."""

    def build(fields: Sequence[str]) -> OtherFigure:
        *name, value, others = fields
        return OtherFigure(_name(name), Decimal(value), _reports(others))

    return _records(OTHER_FIGURES, text, _FIGURE_HEADER, build, lambda each: each.cell)


def load_approval(text: str) -> Approval | Refused:
    """Read ``approval.tsv``, whose one line is the owner's yes to the score page.

    A file with no line or with two is refused, so it never says which page he approved in two ways.
    """
    found = _records(APPROVAL, text, _APPROVAL_HEADER, _approval, lambda each: each.page_sha256)
    if isinstance(found, Refused):
        return found
    if len(found) != 1:
        message = f"the file holds {len(found)} approvals and not one"
        return Refused((Finding(Severity.BLOCK, "panel_bad_line", APPROVAL, message),))
    return found[0]


def render_reads(reads: Iterable[PanelRead]) -> str:
    """Return a reader's file, its reads by cell and then by run."""
    ordered = sorted(reads, key=lambda each: (each.cell, each.run))
    return _file(_READ_HEADER, ((*_parts(r.cell), str(r.run), r.text) for r in ordered))


def render_ink_reads(reads: Iterable[InkRead]) -> str:
    """Return the classifier's file, its reads by cell."""
    ordered = sorted(reads, key=lambda each: each.cell)
    return _file(_INK_HEADER, ((*_parts(r.cell), render_votes(r.glyphs)) for r in ordered))


def render_calls(calls: Iterable[Call]) -> str:
    """Return ``runs.tsv``, its calls by reader, run and batch."""
    ordered = sorted(calls, key=lambda each: (each.reader, each.run, each.batch))
    return _file(
        _CALL_HEADER,
        (
            (c.reader, str(c.run), c.model, str(c.batch), c.read_on.isoformat(), c.prompt_sha256)
            for c in ordered
        ),
    )


def render_batch_cells(cells: Iterable[BatchCell]) -> str:
    """Return ``batch_cells.tsv``, its cells in the order given."""
    return _file(
        _BATCH_HEADER,
        (
            (
                str(each.batch),
                each.kind,
                *_parts(each.cell.name),
                str(each.cell.page),
                ",".join(f"{side:.2f}" for side in astuple(each.cell.box)),
                each.cell.seen,
                each.before or "",
                _told(each.other_reports),
            )
            for each in cells
        ),
    )


def render_other_figures(figures: Iterable[OtherFigure]) -> str:
    """Return ``other_figures.tsv``, its lines by cell."""
    ordered = sorted(figures, key=lambda each: each.cell)
    return _file(
        _FIGURE_HEADER, ((*_parts(f.cell), str(f.value), _told(f.others)) for f in ordered)
    )


def render_sum_checks(checks: Iterable[SumCheck]) -> str:
    """Return ``sum_checks.tsv``, its lines by cell."""
    ordered = sorted(checks, key=lambda each: each.cell)
    return _file(
        _SUM_HEADER,
        (
            (
                *_parts(c.cell),
                str(c.held),
                _BETWEEN_SUMS.join(c.sums),
                c.read,
                str(c.call),
                c.read_on.isoformat(),
                c.prompt_sha256,
            )
            for c in ordered
        ),
    )


def _score_cell(fields: Sequence[str]) -> ScoreCell:
    stratum, half, edition, *name, page, box, seen, value, others, order = fields
    cell = PanelCell(_name(name), _whole(page), _box(box), seen)
    if cell.name.order[:12] != order:
        raise ValueError(f"the order is {order!r}, not {cell.name.order[:12]!r}")
    return ScoreCell(Stratum(stratum), Half(half), edition, cell, Decimal(value), _reports(others))


def _batch_cell(fields: Sequence[str]) -> BatchCell:
    batch, kind, *name, page, box, seen, before, others = fields
    cell = PanelCell(_name(name), _whole(page), _box(box), seen)
    return BatchCell(_whole(batch), BatchKind(kind), cell, before or None, _reports(others))


def _reports(text: str) -> tuple[tuple[str, Decimal], ...]:
    """Read the other editions of a cell, as ``qcmr:2008-06-30:none=128`` joined by ``|``."""
    each = (one.rpartition("=") for one in text.split("|") if one)
    return tuple((report, Decimal(printed)) for report, _, printed in each)


def _told(reports: Iterable[tuple[str, Decimal]]) -> str:
    """Write the other editions of a cell as `_reports` reads them."""
    return "|".join(f"{report}={value}" for report, value in reports)


def _call(fields: Sequence[str]) -> Call:
    reader, run, model, batch, read_on, prompt = fields
    day = date.fromisoformat(read_on)
    return Call(Reader(reader), _whole(run), model, _whole(batch), day, Sha256(prompt))


def _sum_check(fields: Sequence[str]) -> SumCheck:
    *name, held, sums, read, call, read_on, prompt = fields
    day = date.fromisoformat(read_on)
    own = tuple(sums.split(_BETWEEN_SUMS))
    return SumCheck(_name(name), Decimal(held), own, read, _whole(call), day, Sha256(prompt))


def _approval(fields: Sequence[str]) -> Approval:
    approved_on, page, words = fields
    return Approval(date.fromisoformat(approved_on), ManifestSha256(page), words)


def _name(fields: Sequence[str]) -> CellName:
    sha, table, row_key, column = fields
    return CellName(Sha256(sha), table, row_key, column)


def _known(fields: Sequence[str], cells: Collection[CellName] | None) -> CellName:
    name = _name(fields)
    if cells is not None and name not in cells:
        raise ValueError(f"the panel reads no cell {'|'.join(fields)}")
    return name


def _parts(name: CellName) -> tuple[str, str, str, str]:
    return name.doc_sha256, name.table, name.row_key, name.column


def _whole(text: str) -> int:
    """Read a positive integer in ASCII digits with no leading zero."""
    number = int(text)
    if str(number) != text or number < 1:
        raise ValueError(f"{text!r} is no positive integer")
    return number


def _box(text: str) -> Box:
    x0, top, x1, bottom = map(float, text.split(","))
    return Box(x0, top, x1, bottom)


def _file(header: str, lines: Iterable[tuple[str, ...]]) -> str:
    return "".join(f"{line}\n" for line in (header, *("\t".join(line) for line in lines)))


def _records[T](
    path: str,
    text: str,
    header: str,
    build: Callable[[Sequence[str]], T],
    key: Callable[[T], object],
) -> tuple[T, ...] | Refused:
    """Build a record from each line of a file, and refuse two records of one `key`."""
    if not text.endswith("\n") or text.partition("\n")[0] != header:
        message = f"the file does not open with the header {header!r} or end in a newline"
        return Refused((Finding(Severity.BLOCK, "panel_bad_header", path, message),))
    found: list[T] = []
    problems: list[Finding] = []
    seen: set[object] = set()
    for number, line in enumerate(text[:-1].split("\n")[1:], 2):
        fields = line.split("\t")
        try:
            if len(fields) != header.count("\t") + 1:
                raise ValueError(f"the line has {len(fields)} fields")
            record = build(fields)
            if key(record) in seen:
                raise ValueError("an earlier line holds the same record")
        except (ValueError, InvalidOperation) as error:
            subject, message = f"{path}:{number}", str(error)
            problems.append(Finding(Severity.BLOCK, "panel_bad_line", subject, message))
            continue
        seen.add(key(record))
        found.append(record)
    return Refused(tuple(problems)) if problems else tuple(found)

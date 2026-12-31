"""What the table modules of several families share.

`link_departments` links a section to its department, `read_annual` reads a file that prints one
table on each page, for the year or two years the page names, and `lanes_from_labels` gives a
page's first column room for its caption.
"""

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from re import compile
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.columns import Era, Lane, lanes_from_values
from checkedtables.lines import Line, PageLines, page_lines
from checkedtables.pages import BodyRule
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import KeyedRow, match_rows, starts_known_row, stray_findings
from checkedtables.table import Finding, RowKey, Severity, Table, TableId
from checkedtables.words import Document
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import DocumentVersion
from datadesk.core.records import blank_cells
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


@dataclass(frozen=True, slots=True)
class AnnualTable:
    """A table that each page of a file prints once, for the year or two years the page names.

    Attributes
    ----------
    name : str
        The table's name.
    part : str
        The name of the instance part that holds a page's year, such as ``"tax_year"``.
    eras : tuple[Era, ...]
        The table's printed formats.
    stop : Callable[[Line], bool]
        True for the last line of a page's body.
    years_on : Callable[[PageLines], tuple[int, ...]]
        Reads the years a page names, the later first. Empty for a page that names none.
    fits : Callable[[CutPages, tuple[int, ...]], bool]
        True when a cut page's columns are of the years it names.
    unprinted : frozenset[tuple[RowKey, str]]
        The cells that no page prints, as `blank_cells` takes them.
    lanes : Callable[[Sequence[Line]], tuple[Lane, ...]]
        Finds the lanes of a page's body, as `Layout.lanes` does. `read_annual` starts the first
        of them where the labels end (`lanes_from_labels`).
    """

    name: str
    part: str
    eras: tuple[Era, ...]
    stop: Callable[[Line], bool]
    years_on: Callable[[PageLines], tuple[int, ...]]
    fits: Callable[[CutPages, tuple[int, ...]], bool]
    unprinted: frozenset[tuple[RowKey, str]] = frozenset()
    lanes: Callable[[Sequence[Line]], tuple[Lane, ...]] = lanes_from_values


def lanes_from_labels(body: Sequence[Line], lanes: Sequence[Lane]) -> tuple[Lane, ...]:
    """Return a page's lanes, the first of them from where the widest label ends.

    A yearly tax page prints the caption of its first column wider than the numbers under it. The
    "#" of "# Entities" ends 41 points left of the widest count in the sales reports of FY2012 to
    FY2014, so a lane of the counts' own width leaves it out of the caption. The first lane starts
    at the rightmost edge that a word of the body has left of it, so each word stays in the label or
    in the cell that held it. A page with no lane gives none.
    """
    if not lanes:
        return ()
    first, *others = lanes
    ends = (word.box.x1 for line in body for word in line.words if word.box.x1 <= first.x0)
    return (replace(first, x0=max(ends, default=first.x0)), *others)


_TITLE_YEARS = compile(r"\b(20\d\d)(?:\s*[-\u2013\u2014]\s*(20\d\d))?\b")


def read_annual(annual: AnnualTable, doc: Document, ctx: ParseContext) -> ParseResult:
    """Read one table from each page of a file, whose instance is the first year the page names.

    The pages must name each year of the file's title once (BSALES-Q08, Q11). A page's body starts
    at the first line that opens with a label of the schema.

    Returns
    -------
    ParseResult
        `Parsed` with the tables and their cuts in page order, every finding, sorted, and the ids
        of the records used. Its findings hold a BLOCK ``heading_mismatch`` for each page whose
        columns are not those of its years. `Failed` with a BLOCK ``page_years`` for each page that
        names no year and each year that the title does not name, that two pages name or that no
        page names, or when a page's cut stops or its assembly builds no table.
    """
    schema = ctx.schema(annual.name)
    pages = tuple(page_lines(page) for page in doc.pages)
    years = {page.number: annual.years_on(page) for page in pages}
    if wrong := _year_findings(annual.name, years, ctx.version):
        return Failed(wrong)
    layout = Layout(
        annual.name,
        annual.eras,
        BodyRule(starts_known_row(schema), annual.stop, schema.drop),
        lanes=lambda body: lanes_from_labels(body, annual.lanes(body)),
    )
    tables: list[Table] = []
    cuts: list[CutPages] = []
    findings: list[Finding] = []
    used: set[str] = set()
    for page in pages:
        cut = cut_pages(layout, (page,), ctx.period.end)
        if isinstance(cut, Finding):
            return Failed((cut,))
        named = years[page.number]
        table = TableId(annual.name, ((annual.part, str(named[0])),))
        matched = match_rows(cut.raws, schema)
        built = assemble(table, cut, matched.rows, ctx.cell_records)
        findings += (*cut.findings, *matched.findings, *built.findings, *stray_findings(cut.raws))
        if not annual.fits(cut, named):
            findings.append(
                Finding(
                    Severity.BLOCK,
                    "heading_mismatch",
                    f"{doc.sha256[:8]}:{table}",
                    f"the columns are not of the years that the page names, {named}",
                    page.number,
                    doc.sha256,
                )
            )
        if built.table is None:
            return Failed(tuple(sorted(findings)))
        blanks, noted = blank_cells(built.table, ctx.notes, annual.unprinted)
        findings += blanks
        used |= built.used | noted
        tables.append(built.table)
        cuts.append(cut)
    return Parsed(tuple(tables), tuple(cuts), tuple(sorted(findings)), frozenset(used))


def _year_findings(
    table: str, years: Mapping[int, tuple[int, ...]], version: DocumentVersion
) -> tuple[Finding, ...]:
    """Hold the years that a file's pages name to the years of its title, each once."""
    match = _TITLE_YEARS.search(version.title)
    titled = range(int(match[1]), int(match[2] or match[1]) + 1) if match else range(0)
    counts = Counter(year for named in years.values() for year in named)
    problems = [
        *((page, "the page names no year") for page, named in years.items() if not named),
        *(
            (page, f"the page names {year}, and the title is {version.title!r}")
            for page, named in years.items()
            for year in named
            if year not in titled
        ),
        *((None, f"the pages name {year} {n} times") for year, n in counts.items() if n > 1),
        *((None, f"no page names {year} of the title") for year in titled if year not in counts),
    ]
    subject = f"{version.sha256[:8]}:{table}"
    return tuple(
        sorted(
            Finding(Severity.BLOCK, "page_years", subject, message, page, version.sha256)
            for page, message in problems
        )
    )

"""The supplemental report's appropriations by major class: of each fund, and of its agencies.

Both statements print what may be spent, what was committed and what was spent, by class of
spending: "100 Personal Services", "200 Purchase of Services" and so on. The fund's adds its
classes up. The other prints the same classes under each agency that spends from the fund, with a
total of the agency, and under the Office of the Director of Finance and its like where an agency's
money is split again.
"""

from collections.abc import Sequence
from dataclasses import replace
from itertools import pairwise, takewhile
from re import compile
from types import MappingProxyType

from checkedtables.checks.dsl import CheckSet
from checkedtables.columns import Lane
from checkedtables.grammar import (
    AllSlots,
    Occurrences,
    RowGrammar,
    RowRule,
    Values,
    read_grammar,
)
from checkedtables.kinds import Uncaptioned
from checkedtables.labels import Label
from checkedtables.lines import Line, has_values
from checkedtables.pages import BodyRule
from checkedtables.rows import KeyedRow, RawRow, RowMatch, join_rows
from checkedtables.table import Finding, RowKey, RowKind, Severity
from checkedtables.text import parse_label
from checkedtables.words import Box, Document, Word
from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.registry.model import EntityKind, LookupScope, Resolution
from datadesk.core.registry.resolve import resolve
from datadesk.core.tables.common import link_sections
from datadesk.core.tables.supp_columns import activity_checks, activity_eras, activity_measures
from datadesk.core.tables.supp_common import (
    ReadStatement,
    Statement,
    StatementLayout,
    StatementTable,
    cut_statement,
    join_labels,
    named_rows,
    read_statements,
    rekeyed,
    statement_body,
    statement_id,
    statement_lanes,
    statement_table,
    with_ids,
    without_folio,
    year_findings,
)

FUND_CLASSES = "supplemental_fund_by_class"
AGENCY_CLASSES = "supplemental_agency_by_class"
ERAS = activity_eras()
TOTAL = RowKey.of(line="total")
measures = activity_measures

_HEADING, _ITEM, _SUBTOTAL, _TOTAL = (
    RowKind.HEADING,
    RowKind.ITEM,
    RowKind.SUBTOTAL,
    RowKind.TOTAL,
)
_ABSENT, _PRESENT = Values.ABSENT, Values.PRESENT
_LINE_SUBTOTAL = (("line", "subtotal"),)
# What `_FUND_GRAMMAR` makes of "700 Debt Service:", which heads classes on FY2003 page 22.
_DEBT_SERVICE = "700 debt service"
_CODE = r"\d00\b"
# The classes that stand under "100 Personal Services:" and "700 Debt Service:", with no number.
_PARTS = (
    r"(?:Personal Services|Pensions? Contributions?|Other Employee Benefi(?:ts?)?|Principal"
    r"|Interest|Short ?-?Term ?Interest)$"
)
_CLASS = rf"(?:{_CODE}|{_PARTS})"
_UPPER_CLASS = compile(r"(?i)(?:500 Contributions,? Indemnities|900 Advances and Other)$")
_LOWER_CLASS = compile(r"(?i)(?:& Taxes|Miscellaneous Payments)$")
_OFFICE = r"Office of (?:the )?Director of Finance"
_FRINGE = r"Director of Finance ?[-\u2010] ?Fringe Benefits"
# SUPOP-Q112: a heading is told by its words, since the indents differ from report to report.
_UNITS = (
    (_OFFICE, "office_of_the_director_of_finance"),
    (r"Office of the Mayor", "office_of_the_mayor"),
    (_FRINGE, "fringe_benefits"),
    (
        r"Director of Finance ?[-\u2010] ?Community Development Block Grant",
        "community_development_block_grant",
    ),
    (r"Mayor ?[-\u2010] ?Scholarships", "scholarships"),
    (r"Provision for Other Grants", "provision_for_other_grants"),
    (r"Provision for Pension Payments", "provision_for_pension_payments"),
    (r"Employees'? Welfare Plan", "employees_welfare_plan"),
    (
        r"Employees' Disability Benefits and Workers' Compensation Payments",
        "employees_disability_benefits_and_workers_compensation_payments",
    ),
    (r"Social Security Payments", "social_security_payments"),
    (r"Unemployment Compensation", "unemployment_compensation"),
    (r"Community College of Philadelphia", "community_college_of_philadelphia"),
    (r"(?:Managing Director )?Legal Services", "legal_services"),
    (r"Risk Management", "risk_management"),
    (r"Hero Awards", "hero_awards"),
    (r"Refunds", "refunds"),
    (r"Witness Fees", "witness_fees"),
    (r"Indemnities", "indemnities"),
    (r"PGW Rental Reimbursement", "pgw_rental_reimbursement"),
    (r"Contribution to School District", "contribution_to_school_district"),
)
_BLOCKS = rf"(?:{_OFFICE}|Office of the Mayor|{_FRINGE}|Risk Management):?$"
# The one agency of each fund whose statement prints no agency in some reports, and its id.
_UNPRINTED = MappingProxyType(
    {
        "phl_fund_healthchoices_behavioral_health": (
            "office of behavioral health",
            "phl_dept_office_of_behavioral_health_and_intellectual_dis",
        ),
        "phl_fund_residual": ("water", "phl_dept_water"),
    }
)


def _class_rules(*slots: str) -> tuple[RowRule, RowRule]:
    """Return the rules of a class and of a heading over classes, under the slots that are open."""
    within = slots[-1] if slots else None
    return (
        RowRule(
            "class_group",
            _HEADING,
            rf"{_CODE}.+:$",
            _ABSENT,
            within=within,
            opens="class_group",
            key=(*slots, "class_group"),
        ),
        RowRule(
            "class",
            _ITEM,
            rf"{_CLASS}.*",
            _PRESENT,
            within=within,
            key=(*slots, "label"),
        ),
    )


_SLOTS = ("agency", "block", "unit", "class_group")
_FUND_GRAMMAR = RowGrammar(
    FUND_CLASSES,
    _SLOTS,
    (
        # The total of 22 funds prints no label, as the one of FY2003 page 62 does.
        RowRule("total", _TOTAL, r"(?:Totals)?$", _PRESENT, closes=AllSlots(), fixed=TOTAL.parts),
        *_class_rules(),
    ),
)
# SUPOP-Q108: most agencies' totals print no label, and some print "x".
_SUBTOTALS = (
    r"(?:|x|Dept Totals|(?:Non-fringe )?Department Total|Dept?artmental Total"
    r"|Fringe Benefit (?:Sub)?total)$"
)
_UNIT = rf"(?:{'|'.join(pattern for pattern, _ in _UNITS)}):?$"
_AGENCY_GRAMMAR = RowGrammar(
    AGENCY_CLASSES,
    _SLOTS,
    (
        RowRule("total", _TOTAL, r"Totals$", _PRESENT, closes=AllSlots(), fixed=TOTAL.parts),
        RowRule(
            "block_total",
            _SUBTOTAL,
            _SUBTOTALS,
            _PRESENT,
            within="block",
            closes=("block",),
            key=("agency", "block"),
            fixed=_LINE_SUBTOTAL,
        ),
        RowRule(
            "agency_total",
            _SUBTOTAL,
            _SUBTOTALS,
            _PRESENT,
            within="agency",
            closes=("agency",),
            key=("agency",),
            fixed=_LINE_SUBTOTAL,
        ),
        *_class_rules("agency", "unit"),
        *_class_rules("agency", "block"),
        *_class_rules("agency"),
        RowRule("block", _HEADING, _BLOCKS, _ABSENT, within="agency", opens="block"),
        RowRule(
            "unit",
            _HEADING,
            _UNIT,
            _ABSENT,
            within="agency",
            opens="unit",
            key=("agency", "unit"),
        ),
        RowRule("agency", _HEADING, rf"(?!{_CLASS}).+", _ABSENT, opens="agency"),
        RowRule("agency_line", _ITEM, rf"(?!{_CLASS}).+:$", _PRESENT, opens="agency"),
    ),
    # SUPOP-Q114: two agencies of FY2010 page 32 are both "Zoning Code Commission".
    repeats=Occurrences("agency"),
)


def _label(raw: RawRow) -> Label:
    return parse_label(raw.prefix, raw.label_words)


def _is(pattern: str, raw: RawRow) -> bool:
    return compile(f"(?i){pattern}").match(_label(raw).text) is not None


def _amounts(raw: RawRow) -> bool:
    """Whether a line prints a number that is not zero."""
    return any(compile("[1-9]").search(word.text) for _, words in raw.cells for word in words)


def _without_values(raw: RawRow) -> RawRow:
    return replace(raw, cells=tuple((column, ()) for column, _ in raw.cells))


def _whole_classes(
    raws: Sequence[RawRow], statement: Statement
) -> tuple[list[RawRow], tuple[Finding, ...]]:
    """Join the two lines of "500 Contributions, Indemnities & Taxes" and of "900 Advances".

    SUPOP-Q115: either line may print the amounts, and the other may print dashes. The lower one has
    the amounts on FY2012 page 91 and the upper one on FY2021 page 75. A column that the line of the
    amounts leaves blank takes the other's words, as the percent of page 75 takes its "0.00". A
    class whose two lines both print an amount stays two lines, and the second has no rule.

    Returns
    -------
    tuple[list[RawRow], tuple[Finding, ...]]
        The lines, and a WARN ``joined_label`` for each join and ``stray_word`` for the marks of a
        line that gives way.
    """
    lines: list[RawRow] = []
    findings: list[Finding] = []
    for raw in raws:
        above = lines[-1] if lines else None
        if (
            above is None
            or above.page != raw.page
            or not _UPPER_CLASS.fullmatch(_label(above).text)
            or not _LOWER_CLASS.fullmatch(_label(raw).text)
            or (_amounts(above) and _amounts(raw))
        ):
            lines.append(raw)
            continue
        message = f"{_label(above).text!r} wraps onto {_label(raw).text!r}"
        findings.append(statement.finding("joined_label", message, raw.page, Severity.WARN))
        if above.has_values() and raw.has_values():
            kept, other = (above, raw) if _amounts(above) else (raw, above)
            message = f"marks stand beside {_label(other).text!r}, half of a class"
            findings.append(statement.finding("stray_word", message, raw.page, Severity.WARN))
            marks = dict(other.cells)
            cells = tuple((column, words or marks[column]) for column, words in kept.cells)
            above, raw = _without_values(above), replace(raw, cells=cells)
        lines[-1] = join_rows(above, raw)
    return lines, tuple(findings)


def _without_marks(
    raws: Sequence[RawRow], statement: Statement
) -> tuple[list[RawRow], tuple[Finding, ...]]:
    """Leave out the dashes that are no value of their line.

    SUPOP-Q107: a dash stands beside an agency's name over its classes, as "Fire:" on FY2010 page
    87, and a line of dashes with no label stands over the total of "Camp William Penn:" on page 27.
    FY2017 page 77 prints one dash between each two classes, and FY2024 page 28 four under the
    amounts of the Community College. SUPOP-Q76: the totals of "Philadelphia Prisons:" on FY2016
    page 55 print a dash beside each amount.

    Returns
    -------
    tuple[list[RawRow], tuple[Finding, ...]]
        The lines, and a WARN ``stray_word`` for each that gives up its dashes.
    """
    lines: list[RawRow] = []
    findings: list[Finding] = []
    amounts = False
    for raw, below in zip(raws, (*raws[1:], None), strict=True):
        amounts = (amounts and (raw.has_values() or _is(_CODE, raw))) or _amounts(raw)
        whole = replace(raw, cells=_own_cells(raw.cells))
        dashes = raw.has_values() and all(
            word.text in ("-", "\u2010") for _, words in raw.cells for word in words
        )
        text = _label(raw).text
        if dashes and below is not None and not text and (amounts or not _label(below).text):
            message = "a line of dashes has no label"
        elif whole != raw:
            message = f"dashes stand beside the amounts of {text!r}"
            lines.append(whole)
        elif dashes and text.endswith(":") and below is not None and _is(_CLASS, below):
            message = f"dashes stand beside {text!r}"
            lines.append(_without_values(raw))
        else:
            lines.append(raw)
            continue
        findings.append(statement.finding("stray_word", message, raw.page, Severity.WARN))
    return lines, tuple(findings)


def _own_cells(
    cells: Sequence[tuple[str, tuple[Word, ...]]],
) -> tuple[tuple[str, tuple[Word, ...]], ...]:
    """Return the cells of a line without the dashes that stand beside an amount.

    SUPOP-Q107: a dash after an amount is the next column's where that column prints nothing else,
    as the encumbrances of Procurement are on FY2009 page 82 and FY2010 page 80.
    """
    own: list[tuple[str, tuple[Word, ...]]] = []
    after: tuple[Word, ...] = ()
    for column, words in cells:
        values = tuple(word for word in words if word.text != "-")
        own.append((column, values or words[:1] or after))
        after = words[-1:] if values and words[-1].text == "-" else ()
    return tuple(own)


def _headed_offices(
    raws: Sequence[RawRow], statement: Statement
) -> tuple[list[RawRow], tuple[Finding, ...]]:
    """Name the agency over an Office of Director of Finance that prints none.

    SUPOP-Q110: the Water and Aviation funds print "Director of Finance:" over their office. The
    Grants fund prints none, as on FY2003 page 45: its "Office of Director of Finance:" has a total,
    and the next total, under "Provision for Other Grants:", is of both. So the agency takes the
    last words of the office's line. FY2012 page 58 prints the office and no provision, and so does
    the Wage Tax Reduction fund on FY2009 page 75. FY2008 page 56 prints the office again over the
    provision, and FY2016 page 56 prints it there alone. It opens nothing where a heading follows
    it.

    Returns
    -------
    tuple[list[RawRow], tuple[Finding, ...]]
        The lines, and a WARN ``unprinted_heading`` for an agency put over its office and
        ``continued_heading`` for an office left out.
    """
    if any(_is(r"Director of Finance:?$", raw) for raw in raws):
        return list(raws), ()
    lines: list[RawRow] = []
    findings: list[Finding] = []
    headed = False
    for raw, below in zip(raws, (*raws[1:], None), strict=True):
        if not _is(rf"{_OFFICE}:?$", raw):
            headed = headed and (raw.has_values() or _is(rf"{_CODE}|{_UNIT}", raw))
            lines.append(raw)
            continue
        text = _label(raw).text
        if not headed:
            words = raw.label_words[2:]
            lines.append(replace(raw, label_words=words, x0=words[0].box.x0))
            message = f"the agency over {text!r} prints no heading"
            findings.append(
                statement.finding("unprinted_heading", message, raw.page, Severity.WARN)
            )
            headed = True
        if below is not None and _is(_UNIT, below):
            message = f"{text!r} opens nothing over {_label(below).text!r}"
            findings.append(
                statement.finding("continued_heading", message, raw.page, Severity.WARN)
            )
        else:
            lines.append(raw)
    return lines, tuple(findings)


def _misnamed_totals(raws: Sequence[RawRow]) -> dict[RawRow, RawRow]:
    """Return each total that prints the name of a class, with no label, and as its page prints it.

    SUPOP-Q111: the last line of "Mayor's Office of Transportation" on FY2015 page 79 prints "100
    Personal Services" a second time. It is the agency's total, since the fund's "Totals" is the sum
    without it.
    """
    found: dict[RawRow, RawRow] = {}
    printed: set[str] = set()
    for raw, below in zip(raws, (*raws[1:], None), strict=True):
        name = _label(raw).norm
        if not _is(_CLASS, raw):
            printed = set()
        elif name in printed and (below is None or not _is(_CLASS, below)):
            found[replace(raw, label_words=())] = raw
        else:
            printed.add(name)
    return found


def _unlabeled_class(raws: Sequence[RawRow], rows: Sequence[KeyedRow]) -> RawRow | None:
    """Return the class that prints no label, over an agency's total that prints none either.

    SUPOP-Q105: the line over the total of "First Judicial District of PA:" on FY2021 page 56 holds
    5,622,507.00 and no label, and the total adds it. The grammar reads it as the total, and then
    has no rule for the total.
    """
    read = {row.raw for row in rows}
    return next(
        (
            above
            for above, raw in pairwise(raws)
            if raw not in read and not _label(raw).text and not _label(above).text
        ),
        None,
    )


def _units(rows: Sequence[KeyedRow]) -> tuple[KeyedRow, ...]:
    """Key each row by the unit it stands under, and a block of units as a unit too.

    The rows of a unit inside "Director of Finance-Fringe Benefits:" are keyed by the unit alone,
    which no other agency prints.
    """
    ids = {
        value: unit
        for row in rows
        for name, value in row.key.parts
        for pattern, unit in _UNITS
        if name in ("block", "unit") and value == row.label.norm and _is(f"{pattern}:?$", row.raw)
    }
    named = with_ids(with_ids(rows, "block", ids), "unit", ids)

    def key(of: RowKey) -> RowKey:
        parts = dict(of.parts)
        block = parts.pop("block", None)
        return RowKey.of(**({} if block is None else {"unit": block}) | parts)

    return rekeyed(named, key)


def _debt_service(rows: Sequence[KeyedRow]) -> tuple[KeyedRow, ...]:
    """Key the second block of an agency by its debt service, where it holds nothing else.

    SUPOP-Q114: the Aviation fund of FY2015 to FY2017 prints "Director of Finance:" twice, the
    second time over "700 Debt Service - Principal", "700 Debt Service - Interest" and "700
    Short-Term Interest" alone. The reports around them print those three under "Sinking Fund
    Commission:". Each row of that block takes the group of its classes, so the first block needs no
    number and keeps the keys that it has in every other report. Two blocks of other classes stay
    numbered, as on FY2009 page 78 and FY2010 page 32.
    """
    blocks: dict[str, list[list[KeyedRow]]] = {}
    for row in rows:
        parts = dict(row.key.parts)
        if "agency" in parts:
            own = blocks.setdefault(parts["agency"], [])
            if not own or parts.keys() <= {"agency", "occurrence"}:
                own.append([])
            own[-1].append(row)
    keys: dict[RowKey, RowKey] = {}
    for own in blocks.values():
        classes = [row for row in own[-1] if row.kind is _ITEM]
        if len(own) == 2 and classes and all(_is(r"700\b", row.raw) for row in classes):
            for block, group in zip(own, ({}, {"class_group": _DEBT_SERVICE}), strict=True):
                for row in block:
                    parts = {name: each for name, each in row.key.parts if name != "occurrence"}
                    keys[row.key] = RowKey.of(**parts, **group)
    return rekeyed(rows, lambda key: keys.get(key, key))


def _last_totals(rows: Sequence[KeyedRow]) -> tuple[KeyedRow, ...]:
    """Give the one total under an agency to the agency, and the one of a fund to the fund.

    An agency whose only block has a total prints no other, as "Mayor's Office:" on FY2010 page 26.
    A fund of one agency may print the agency's classes and one total with no label, as FY2003 page
    38 does, which is the fund's.
    """
    keys = {row.key for row in rows}
    agencies = {agency for key in keys if (agency := dict(key.parts).get("agency"))}
    blocks: dict[str, list[RowKey]] = {}
    for row in rows:
        parts = dict(row.key.parts)
        if row.kind is _SUBTOTAL and "unit" in parts:
            blocks.setdefault(parts["agency"], []).append(row.key)
    renamed = {
        own[0]: whole
        for agency, own in blocks.items()
        if len(own) == 1 and (whole := RowKey.of(agency=agency, line="subtotal")) not in keys
    }
    if TOTAL not in keys and len(agencies) == 1:
        (agency,) = agencies
        whole = RowKey.of(agency=agency, line="subtotal")
        renamed = {**dict.fromkeys(renamed, TOTAL), whole: TOTAL}
    return tuple(
        replace(row, kind=_TOTAL, parent=None) if row.key == TOTAL else row
        for row in rekeyed(rows, lambda key: renamed.get(key, key))
    )


def _agency_rows(raws: Sequence[RawRow], fund: str) -> tuple[RowMatch, tuple[KeyedRow, ...]]:
    """Read the lines of an agency statement, and key its units and totals.

    SUPOP-Q07: a fund of one agency can print its classes under no name, as the HealthChoices fund
    does in FY2020, FY2021, FY2022 and FY2024 and the Water Residual fund in FY2012 and FY2013. The
    reports beside them print "Office of Behavioral Health:" and "Water:", so those rows take its
    id.
    """
    misnamed = _misnamed_totals(raws)
    blank = {printed: unnamed for unnamed, printed in misnamed.items()}
    lines = [blank.get(raw, raw) for raw in raws]
    unprinted = _UNPRINTED.get(fund) if _is(_CODE, lines[0]) else None
    seeds = () if unprinted is None else (("agency", unprinted[0]),)
    matched = read_grammar(lines, _AGENCY_GRAMMAR, seeds)
    unlabeled = _unlabeled_class(lines, matched.rows)
    if unlabeled is not None:
        at = lines.index(unlabeled)
        above = lines[at - 1]
        matched = read_grammar([*lines[:at], *lines[at + 1 :]], _AGENCY_GRAMMAR, seeds)
    rows: list[KeyedRow] = []
    for row in matched.rows:
        if row.raw in misnamed:
            row = replace(row, raw=misnamed[row.raw], label=_label(misnamed[row.raw]))
        rows.append(row)
        if unlabeled is not None and row.raw == above:
            key = RowKey.of(agency=dict(row.key.parts)["agency"], line="unlabeled")
            rows.append(replace(row, key=key, raw=unlabeled, label=_label(unlabeled)))
    named = with_ids(rows, "agency", {} if unprinted is None else dict((unprinted,)))
    return matched, _last_totals(_debt_service(_units(named)))


def _agencies(
    rows: Sequence[KeyedRow], ctx: ParseContext
) -> tuple[tuple[KeyedRow, ...], tuple[Finding, ...]]:
    """Put the id of a department in place of each agency's name.

    A name that no department has is a BLOCK ``unknown_department``, since the keys of its rows
    need the id. The agency that `_agency_rows` seeds has its id already.
    """
    seeded = {entity for _, entity in _UNPRINTED.values()}
    if any(dict(row.key.parts).get("agency") in seeded for row in rows):
        return tuple(rows), ()
    scope = LookupScope(AGENCY_CLASSES, ctx.fiscal_year, ctx.version.sha256)

    def find(label: Label) -> Resolution:
        return resolve(ctx.registry, EntityKind.DEPARTMENT, label, scope)

    linked, findings = link_sections(rows, "agency", scope, find)
    return linked, tuple(
        replace(each, severity=Severity.BLOCK) if each.code == "unknown_department" else each
        for each in findings
    )


def _class_name(row: KeyedRow) -> Label:
    """Return the name of a class without its number, or the number where it is the whole label."""
    words = row.raw.label_words
    return parse_label(
        (), words[1:] if len(words) > 1 and compile(_CODE).match(words[0].text) else words
    )


def _lanes(body: Sequence[Line], columns: int) -> tuple[Lane, ...]:
    """Return the lanes of a page's amounts, as `statement_lanes` finds them.

    The labels of no value are left out, since "Employees' Disability Benefits and Workers'
    Compensation Payments:" stands over the first column of FY2005 page 50. So are the number of a
    class, which is the whole label of two classes of FY2020 page 44 (SUPOP-Q104), and "#DIV/0!",
    which starts left of the percents on page 77. The first lane is as wide as the step to the next
    at most, since "Appropriation Class" over short labels would otherwise be part of it.
    """
    lines = []
    for line in body:
        if has_values(line):
            words = line.words[1:] if compile(_CODE).match(line.words[0].text) else line.words
            kept = tuple(word for word in words if word.text != "#DIV/0!")
            lines.append(replace(line, words=kept))
    lanes = statement_lanes(lines, columns)
    if len(lanes) < 2:
        return lanes
    first, second, *others = lanes
    step = second.x1 - first.x1
    return (replace(first, x0=max(first.x0, first.x1 - step)), second, *others)


def _whole_label(raw: RawRow) -> RawRow:
    """Put the words of a label of no value that reach into a lane back in the label."""
    words = (*raw.label_words, *(word for _, cell in raw.cells for word in cell))
    if not words or has_values(Line(raw.page, words, Box.around(word.box for word in words))):
        return raw
    return _without_values(replace(raw, label_words=words))


def _body(statement: Statement) -> BodyRule:
    """Return the body of a statement's pages, which starts under the captions or the unit line.

    FY2019 page 82 goes on with the Aviation fund's agencies under "(Amounts in USD)" and prints no
    captions. The last line of numbers ends a statement whose grand total prints no label.
    """
    captions = r"Obligations Appropriations Appropriations$"
    # SUPOP-Q103: pages 53 to 57 of FY2016 and of FY2017 print three captions a second time.
    body = statement_body(statement, captions, r"Totals\b", (r"^Original Final Encumbrances$",))
    under_captions = body.start
    bare = {
        page.number: line.box.bottom
        for page in statement.pages
        if not any(compile(captions).search(line.text) for line in page.lines)
        for line in page.lines
        if line.text.endswith("(Amounts in USD)")
    }
    body = replace(
        body,
        start=lambda line: (
            under_captions(line) or (line.page in bare and line.box.top >= bare[line.page])
        ),
        prefix=r"\d",
    )
    lines = [line for page in statement.pages for line in page.lines]
    if any(line.text.startswith("Totals") for line in lines):
        return body
    table = takewhile(lambda line: not line.text.startswith("NOTE"), lines)
    ends = [line for line in table if compile(r"[-\d,.() ]+\.\d\d\b").match(line.text)]
    return replace(body, stop=lambda line: line in ends[-1:])


def _read(statement: Statement) -> Parsed | Failed:
    """Read the table of one statement, of either table."""
    table = statement_id(statement)
    if isinstance(table, Finding):
        return Failed((table,))
    of_agencies = statement.table == AGENCY_CLASSES
    layout = StatementLayout(ERAS, year_findings, _lanes, Uncaptioned.CONTINUE)
    cut = cut_statement(statement, layout, _body(statement))
    if isinstance(cut, Finding):
        return Failed((cut,))
    lines = [_whole_label(without_folio(raw)) for raw in cut.pages.raws]
    raws, classes = _whole_classes(lines, statement)
    raws, joined = join_labels(raws, statement, r"x|Employees' Disability Benefits and")
    raws, marks = _without_marks(raws, statement)
    findings = [*classes, *joined, *marks]
    if of_agencies:
        raws, offices = _headed_offices(raws, statement)
        matched, rows = _agency_rows(raws, dict(table.instance)["fund"])
        rows, agencies = _agencies(rows, statement.ctx)
        findings += (*offices, *agencies)
    else:
        matched = read_grammar(raws, _FUND_GRAMMAR)
        rows = matched.rows
    rows, unnamed = named_rows(rows, statement, EntityKind.CLASS, _class_name)
    findings += (*matched.findings, *unnamed)
    return statement_table(statement, table, cut, ReadStatement(rows, raws, findings, TOTAL))


def fund_checks(era: str, period: Period) -> CheckSet:
    """Declare what `activity_checks` does for the era, for every year."""
    return activity_checks(FUND_CLASSES, era)


def agency_checks(era: str, period: Period) -> CheckSet:
    """Declare what `activity_checks` does for the era, for every year."""
    return activity_checks(AGENCY_CLASSES, era)


def parse_funds(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the appropriations of each fund by major class.

    Returns
    -------
    ParseResult
        As `read_statements` gives it.
    """
    return read_statements(doc, ctx, StatementTable(FUND_CLASSES, r"I-(?:D-3|[E-Z]-2)", _read))


def parse_agencies(doc: Document, ctx: ParseContext) -> ParseResult:
    """Read the appropriations of each fund's agencies by major class.

    Returns
    -------
    ParseResult
        As `read_statements` gives it.
    """
    return read_statements(doc, ctx, StatementTable(AGENCY_CLASSES, r"I-(?:D-4|[E-Z]-3)", _read))

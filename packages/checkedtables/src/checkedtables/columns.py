"""The columns a table declares, how each one prints its numbers, and the lanes that hold them."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import date
from itertools import pairwise
from re import compile
from statistics import median

from checkedtables.kinds import DashMeaning, Density, PercentSign, Pieces, Presence, ValueKind
from checkedtables.lines import (
    _DOLLAR,
    _MARK_WORD,
    Line,
    _are_pieces,
    _is_minus_of,
    _is_raised_digit,
    _value_words,
)
from checkedtables.refs import Box
from checkedtables.rows import RawRow
from checkedtables.table import Finding, Severity
from checkedtables.text import normalize_space
from checkedtables.words import Rule, Word

_VERTICAL = 1.0
_COLUMN_SHARE = 0.3
_PAREN_MARK = compile(r"\(\d{1,2}\)")


@dataclass(frozen=True, slots=True)
class NumberFormat:
    """How a column prints its numbers.

    Attributes
    ----------
    decimals : int or None
        The printed decimals. None means as printed.
    percent : PercentSign
        Whether a cell prints a ``%`` sign.
    pieces : Pieces
        Whether a number that a text layer prints as several words is read.
    """

    decimals: int | None = 0
    percent: PercentSign = PercentSign.ABSENT
    pieces: Pieces = Pieces.REFUSE


@dataclass(frozen=True, slots=True)
class ColumnSpec:
    """One column that a table declares.

    Attributes
    ----------
    name : str
        The stable name that checks and keys use. Never empty.
    caption : str
        A regex searched in the lane's stacked caption. Never empty, since the empty regex
        matches every caption.
    kind : ValueKind
        What the column holds.
    fmt : NumberFormat
        How the column prints its numbers.
    presence : Presence
        Whether the column must be printed.
    dash : DashMeaning
        What a dash in the column means.
    group : str or None
        A regex for the caption that a page prints once over a group of columns, between two
        vertical rules, such as "YEAR END ACTUAL" over three fund columns. The column binds only
        to a lane whose band prints it (`bind_columns`). None for a column with no group.
        Never empty.
    density : Density
        Whether a cell of the column that prints no word is a finding or holds nothing.
    ocr_dashes : tuple[str, ...]
        The words that OCR gives a dash of the column, such as ``--`` and ``:``, for a scan whose
        dashes were looked at on the page (decision 71). On an OCR page a cell that holds one of
        them and no other word is a `Dash`, however sure OCR was. A dash word that the list lacks
        keeps the floor. Empty for every other column.

    Raises
    ------
    ValueError
        When `name`, `caption` or `group` is empty, or when `ocr_dashes` lists what is not one
        whole word or holds a digit, since no list may take a number for a dash.
    """

    name: str
    caption: str
    kind: ValueKind
    fmt: NumberFormat = NumberFormat()
    presence: Presence = Presence.REQUIRED
    dash: DashMeaning = DashMeaning.NO_VALUE
    group: str | None = None
    density: Density = Density.DENSE
    ocr_dashes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Refuse an empty name, caption or group, and a listed dash that is no word or a number."""
        if not self.name:
            raise ValueError(f"a column has an empty name: {self}")
        if not self.caption:
            raise ValueError(f"column {self.name} has an empty caption")
        if self.group == "":
            raise ValueError(f"column {self.name} has an empty group")
        for word in self.ocr_dashes:
            if not word or any(glyph.isspace() or glyph.isdigit() for glyph in word):
                raise ValueError(f"column {self.name} lists {word!r} as a dash")


@dataclass(frozen=True, slots=True)
class Era:
    """One printed format of a table: the captions that name it and the columns it prints.

    Attributes
    ----------
    name : str
        The era's name, which each `Binding` repeats.
    signature : tuple[str, ...]
        Caption regexes that a page's header must print, all of them. A page that prints none
        of any era's signature is commentary (`cut_pages`), so it is never empty.
    columns : tuple[ColumnSpec, ...]
        The columns, left to right as the page prints them.
    expected : tuple[date, date | None]
        The first and the last date that the era covers, both included, or None for no last
        date. A cross-check only: `choose_era` gives a finding for a date outside it.
    excludes : tuple[str, ...]
        Caption regexes that the header must not print.

    Raises
    ------
    ValueError
        When the signature is empty, two columns share a name, or no column is required.
    """

    name: str
    signature: tuple[str, ...]
    columns: tuple[ColumnSpec, ...]
    expected: tuple[date, date | None]
    excludes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Refuse an era with no signature, two columns of one name, or no required column."""
        if not self.signature:
            raise ValueError(f"era {self.name} has no signature")
        names = [column.name for column in self.columns]
        if len(names) != len(set(names)):
            raise ValueError(f"duplicate column names in era {self.name}")
        if all(column.presence is Presence.OPTIONAL for column in self.columns):
            raise ValueError(f"era {self.name} has no required column")


@dataclass(frozen=True, slots=True)
class Lane:
    """A strip of a page between two x positions, which holds one column or one band of them.

    Attributes
    ----------
    x0, x1 : float
        The left and right edges. A word is in the lane when its right edge is after `x0` and
        at or before `x1`, since numbers print right-aligned, or past `x1` by no more than one
        of its glyphs (`cut_line`).
    caption : str
        The header words over the lane, top to bottom. Empty until `bind_columns` reads them.
    """

    x0: float
    x1: float
    caption: str


@dataclass(frozen=True, slots=True)
class Binding:
    """Which lane of a page holds each column of an era.

    Attributes
    ----------
    era : str
        The era's name.
    columns : tuple[tuple[ColumnSpec, Lane | None], ...]
        Each column of the era, in its declared order, with its lane. None for an optional
        column that the page does not print.
    label_right : float
        The x where the label area ends: the left edge of the first lane.
    captions : tuple[tuple[str, str], ...]
        Each column that `bind_columns` bound by caption, in declared order, with the caption
        it prints: its band's words on the header lines that its group regex matches, then its
        lane's words from the first header line that its caption regex matches to the last, a
        word over two lanes in the one it overlaps most. Empty from `bind_by_position`.
    """

    era: str
    columns: tuple[tuple[ColumnSpec, Lane | None], ...]
    label_right: float
    captions: tuple[tuple[str, str], ...] = ()


def choose_era(eras: Sequence[Era], header_text: str, on: date) -> Era | Finding:
    """Return the one era whose signature a page's header prints, for a table dated `on`.

    Parameters
    ----------
    eras : Sequence[Era]
        The table's eras.
    header_text : str
        The text of the page's header lines.
    on : date
        The date the table is for, such as the end of its period.

    Returns
    -------
    Era | Finding
        The era whose signature regexes are all found in the header and whose excludes are not.
        Otherwise a BLOCK finding: ``era_not_found`` when no era is, ``several_eras`` when two
        or more are, and ``era_out_of_range`` when `on` is outside the era's `expected` dates.
        A finding's subject is the eras' names.
    """
    found = [
        era
        for era in eras
        if all(compile(caption).search(header_text) for caption in era.signature)
        and not any(compile(caption).search(header_text) for caption in era.excludes)
    ]
    subject = "|".join(era.name for era in eras)
    match found:
        case []:
            return _block("era_not_found", subject, "the header prints no era's whole signature")
        case [era]:
            first, last = era.expected
            if first <= on and (last is None or on <= last):
                return era
            message = f"era {era.name} covers {first} to {last or 'now'}, not {on}"
            return _block("era_out_of_range", subject, message)
        case _:
            names = ", ".join(era.name for era in found)
            return _block("several_eras", subject, f"the header prints the signatures of {names}")


def lanes_from_values(body: Sequence[Line]) -> tuple[Lane, ...]:
    """Return the lanes that the right edges of the cells of a page's value words make.

    A value word is a number, a dash placeholder or N/A with no word right of it on its line
    but other value words, mark words and a "$" that opens one, so "Class 100 Total" seeds no
    lane. A cell is a run of words, each closer than its line's median word height to the word
    on its left, that holds a value word and no other word with a letter. A value word opens a
    new run when the open run holds one, unless it is a raised digit after the word before it,
    which `lex_cell` reads as a mark. A "$" always opens a new run, and the value word after it
    joins that run however far it stands, so "75 $ 3,035,468" is two cells (F015). So two
    amounts that stand close are two cells, and "$ 2.8 1" with a raised mark is one (VAL-Q28).
    A mark beside a label, such as the "(1)" about 2 points after "Human Services", is in the
    label's run and seeds no lane (QPOS-Q11). A lone "(1)" set smaller than the lettered word
    before it is a mark too and seeds no lane, though it prints nearly 7 points after its label
    (QOBL-Q48). Sorted, a right edge joins the open lane when it is within the median height of
    the cells of the lane's last edge and within twice that height of its first edge. So a
    column whose edges drift down a skewed scan stays one lane, as the edges of one column of
    Table O-2 of FY2013 Q2 run 6.4 points from 628.2 to 634.6 against a height of 5.86, and a
    lane never chains wider than twice the height.

    Parameters
    ----------
    body : Sequence[Line]
        The body lines, with their line number prefixes split off.

    Returns
    -------
    tuple[Lane, ...]
        The lanes, left to right, each with an empty caption. A lane runs from the right edge
        of the lane before it to the rightmost edge of its own cells, so the lanes meet. The
        first lane starts at the leftmost left edge of its cells, so a "$" that opens a cell is
        in it. Empty when no cell seeds one.
    """
    seeds = [Box.around(word.box for word in run) for line in body for run in _seeds(line)]
    if not seeds:
        return ()
    tolerance = median(box.bottom - box.top for box in seeds)
    clusters: list[list[float]] = []
    for edge in sorted(box.x1 for box in seeds):
        if (
            clusters
            and edge - clusters[-1][-1] <= tolerance
            and edge - clusters[-1][0] <= 2 * tolerance
        ):
            clusters[-1].append(edge)
        else:
            clusters.append([edge])
    left = min(box.x0 for box in seeds if box.x1 <= clusters[0][-1])
    lanes: list[Lane] = []
    for cluster in clusters:
        lanes.append(Lane(left, cluster[-1], ""))
        left = cluster[-1]
    return tuple(lanes)


def lanes_from_extents(body: Sequence[Line]) -> tuple[Lane, ...]:
    """Return the lanes that the spans of the numbers of a page make, whatever their right edges.

    For a page whose placeholders do not end where the numbers of their column do, where
    `lanes_from_values` makes a lane of each such edge. A dash or an ``N/A`` of the monthly
    collections ends anywhere in its column, and up to 5 points right of it (MCITY-Q60). The
    cells are those of `lanes_from_values`, and the pieces of one number are one cell. A cell
    that holds a digit joins a span where the two share more than 0.3 of the narrower one's
    width. The widest numbers of two columns may touch, and share up to 0.257 of it (MSCH-Q49),
    and a lone ``0`` shares as little as 0.361 with its own column. Any other cell widens the
    leftmost span it comes within one of its glyphs of, and makes no lane, so a column of dashes
    alone has none.

    Parameters
    ----------
    body : Sequence[Line]
        The body lines, with their line number prefixes split off.

    Returns
    -------
    tuple[Lane, ...]
        The lanes, left to right, as `lanes_from_values` gives them: each runs from the right
        edge of the lane before it to the right edge of its own span. Empty when no cell holds a
        digit.
    """
    numbers: list[Box] = []
    placeholders: list[tuple[Box, float]] = []
    for run in (run for line in body for run in _whole_numbers(_seeds(line))):
        box = Box.around(word.box for word in run)
        if any(glyph.isdigit() for word in run for glyph in word.text):
            numbers.append(box)
        else:
            placeholders.append((box, median(map(_glyph, run))))
    spans: list[Box] = []
    for box in sorted(numbers, key=lambda box: box.x0):
        if spans and _shares_a_column(spans[-1], box):
            spans[-1] = Box.around((spans[-1], box))
        else:
            spans.append(box)
    rights = [span.x1 for span in spans]
    for box, glyph in placeholders:
        near = (
            index
            for index, span in enumerate(spans)
            if box.x0 <= span.x1 + glyph and box.x1 >= span.x0 - glyph
        )
        if (index := next(near, None)) is not None:
            rights[index] = max(rights[index], box.x1)
    edges = [*(span.x0 for span in spans[:1]), *rights]
    return tuple(Lane(left, right, "") for left, right in pairwise(edges))


def lanes_from_rules(rules: Sequence[Rule], region: Box) -> tuple[Lane, ...]:
    """Return the lanes between the vertical rules that cross a region from top to bottom.

    A rule is vertical when its box is under 1 point wide, and it sits at the middle of its
    box. Pieces of one rule join first: two pieces under 1 point apart across, whose spans meet
    or come under 1 point apart, are one rule, as a page may draw one rule in several pieces.

    Parameters
    ----------
    rules : Sequence[Rule]
        The page's rules.
    region : Box
        The rows that a rule must cross: it counts when it runs from the region's top or above
        to its bottom or below. The region's `x0` and `x1` are not read.

    Returns
    -------
    tuple[Lane, ...]
        One lane between each two neighbouring rules that cross the region, left to right, each
        with an empty caption.
    """
    xs = sorted(
        x for x, top, bottom in _joined(rules) if top <= region.top <= region.bottom <= bottom
    )
    return tuple(Lane(xs[index], xs[index + 1], "") for index in range(len(xs) - 1))


def bind_columns(
    era: Era, header: Sequence[Line], lanes: Sequence[Lane], bands: Sequence[Lane]
) -> Binding | Finding:
    """Bind each lane of a page to the column of an era whose caption it prints.

    A lane's caption is the header words that overlap it, top to bottom. A column is a
    candidate for a lane when its caption regex is found in the lane's caption and its group,
    when it has one, is the lane's. Lanes take their columns left to right. Each takes the
    candidate not yet bound with the longest match, so "Prior Year Actual" never binds to
    "Actual". Binding three equal fund captions in the era's order would pass a page that
    swaps two groups (QPOS-Q02), so the page's own print decides a lane's group.

    On a page with bands, the lane's group is the caption of the band that holds its right
    edge: the header words whose horizontal middle is in the band, top to bottom, so a group
    caption centered over three lanes, and over none of them whole, is whole in its band. Of
    candidates with the same caption and group the first declared binds.

    A page with no band draws no rule, as a scan does. There each group must print its regex
    once, on one header line, or else stacked over two lines that follow each other, as
    `_group_places` reads them. The groups take the order they print in, left to right. The
    k-th lane, from the left, that a caption several groups share binds to the group whose
    caption prints k-th from the left among them. So a page that prints two groups the other
    way round binds each fund column under the group printed over it, and the era's order then
    gives ``columns_out_of_order``. A group that prints on no header line, or more than once,
    binds no column.

    Parameters
    ----------
    era : Era
        The era that the page's header names.
    header : Sequence[Line]
        The page's header lines, top to bottom.
    lanes : Sequence[Lane]
        The lanes of the page's values, left to right, as `lanes_from_values` gives them.
    bands : Sequence[Lane]
        The bands of the page's group captions, as `lanes_from_rules` gives them. Empty when
        the page draws no rules, and then the groups bind in their printed order.

    Returns
    -------
    Binding | Finding
        The binding, whose lanes hold their captions and whose `captions` hold the caption that
        each bound column prints. Otherwise a BLOCK finding whose subject is the era's name, the
        first of: ``columns_tie`` when two candidates of different captions or groups match a
        lane equally long, ``column_unbound`` when a required column has no lane,
        ``lane_unclaimed`` when a lane has no candidate, and ``columns_out_of_order`` when the
        bound columns are not in their declared order left to right.
    """
    named = [replace(lane, caption=_caption(header, _over(lane))) for lane in lanes]
    groups = [replace(band, caption=_caption(header, _centered(band))) for band in bands]
    places = {} if bands else _group_places(era, header)
    bound: dict[str, Lane] = {}
    bound_by: dict[str, str] = {}
    unclaimed: list[Lane] = []
    ties: list[str] = []
    for lane in named:
        band = next((band for band in groups if band.x0 < lane.x1 <= band.x1), None)
        scored = [
            (len(found.group()), column)
            for column in era.columns
            if column.name not in bound
            and (found := compile(column.caption).search(lane.caption))
            and (_in_group(column, band) if bands else _placed(column, places))
        ]
        if not scored:
            unclaimed.append(lane)
            continue
        best = max(length for length, _ in scored)
        top = [column for length, column in scored if length == best]
        decides = {(column.caption, column.group if bands else None) for column in top}
        if len(decides) > 1:
            ties.append(f"{', '.join(column.name for column in top)} over {lane.caption!r}")
            continue
        chosen = top[0] if bands else _in_printed_order(era, top, bound, places)
        if chosen is None:
            unclaimed.append(lane)
            continue
        bound[chosen.name] = lane
        bound_by[chosen.name] = _printed_caption(
            chosen,
            header,
            lane,
            named,
            _band_caption(chosen, header, band) if bands else _text(chosen, places),
        )
    missing = [
        column.name
        for column in era.columns
        if column.presence is Presence.REQUIRED and column.name not in bound
    ]
    order = [bound[column.name].x1 for column in era.columns if column.name in bound]
    if ties:
        return _block("columns_tie", era.name, f"columns match one lane equally: {ties}")
    if missing:
        return _block("column_unbound", era.name, f"no lane prints {', '.join(missing)}")
    if unclaimed:
        captions = ", ".join(repr(lane.caption) for lane in unclaimed)
        return _block("lane_unclaimed", era.name, f"no column's caption is over {captions}")
    if order != sorted(order):
        printed = sorted(bound, key=lambda name: bound[name].x1)
        message = f"the page prints {', '.join(printed)} left to right"
        return _block("columns_out_of_order", era.name, message)
    columns = tuple((column, bound.get(column.name)) for column in era.columns)
    captioned = tuple((column.name, bound_by[column.name]) for column, lane in columns if lane)
    return Binding(era.name, columns, min(lane.x0 for lane in bound.values()), captioned)


def bind_by_position(era: Era, lanes: Sequence[Lane]) -> Binding | Finding:
    """Bind an era's columns to a page's lanes in order, reading no caption.

    Only for a page whose header a person found illegible and recorded so, since nothing on the
    page then shows which column a lane holds.

    Parameters
    ----------
    era : Era
        The era of the table's other pages.
    lanes : Sequence[Lane]
        The lanes of the page's values, left to right.

    Returns
    -------
    Binding | Finding
        Each column with the lane in its place, the lanes' captions left empty. Otherwise a
        BLOCK finding ``lane_count_differs``, whose subject is the era's name, when the page has
        not one lane for each column.
    """
    if len(lanes) != len(era.columns):
        message = f"{len(lanes)} lanes for the {len(era.columns)} columns of the era"
        return _block("lane_count_differs", era.name, message)
    return Binding(era.name, tuple(zip(era.columns, lanes, strict=True)), lanes[0].x0)


def _is_mark(word: Word) -> bool:
    """Return whether a word holds only footnote marks, such as ``*`` or a backtick."""
    return bool(_MARK_WORD.fullmatch(word.text))


def cut_line(line: Line, binding: Binding, prefix: tuple[Word, ...]) -> RawRow:
    """Cut one body line into its label, the words of each column's lane, and stray words.

    Parameters
    ----------
    line : Line
        The body line, with its line number prefix split off.
    binding : Binding
        The page's binding.
    prefix : tuple[Word, ...]
        The words that `split_line_prefix` took off the line.

    Returns
    -------
    RawRow
        The row. A word whose right edge is at or left of ``binding.label_right`` is a label
        word. Any other word goes to the first bound lane whose `x0` its right edge is after
        and whose `x1` it is at or before, or past by no more than one glyph of the word, its
        width over its count of characters. Otherwise it is stray. A lane ends at the
        rightmost edge of the cells that seed it, and a row whose last word holds a letter
        seeds none, so such a row's cells may end a little past their lanes. The Pension row
        of Table O-2 on page 18 of the scan of FY2012 Q1 ends in an OCR "o", and its year to
        date target ends 0.38 points past its lane. A lane whose words are all mark words
        holds no cell, and its words are stray too, as the lone backtick of Sales Tax in the
        Not Accrued lane of a cash page (QCASH fact 9 of step 8), which ends 3.64 points past
        the lane before it, more than its own width of 1.71. So every word of the line is in
        exactly one place.
    """
    label: list[Word] = []
    stray: list[Word] = []
    cells: dict[str, list[Word]] = {column.name: [] for column, _ in binding.columns}
    for word in line.words:
        if word.box.x1 <= binding.label_right:
            label.append(word)
            continue
        name = next(
            (
                column.name
                for column, lane in binding.columns
                if lane is not None and lane.x0 < word.box.x1 <= lane.x1 + _glyph(word)
            ),
            None,
        )
        if name is None:
            stray.append(word)
        else:
            cells[name].append(word)
    marks = [name for name, words in cells.items() if words and all(map(_is_mark, words))]
    out = {word.ref for word in stray} | {word.ref for name in marks for word in cells[name]}
    stray = [word for word in line.words if word.ref in out]
    cells = {name: [] if name in marks else words for name, words in cells.items()}
    styles = [word.bold for word in label]
    bold = None if not styles or None in styles else all(styles)
    return RawRow(
        page=line.page,
        prefix=prefix,
        label_words=tuple(label),
        cells=tuple((name, tuple(words)) for name, words in cells.items()),
        stray=tuple(stray),
        bold=bold,
        x0=min((word.box.x0 for word in line.words), default=line.box.x0),
    )


def _block(code: str, subject: str, message: str) -> Finding:
    return Finding(Severity.BLOCK, code, subject, message)


def _height(word: Word) -> float:
    return word.box.bottom - word.box.top


def _glyph(word: Word) -> float:
    """Return the width of one glyph of a word, its box's width over its count of characters.

    A word with no text, which a page may hold, counts as one glyph.
    """
    return (word.box.x1 - word.box.x0) / max(len(word.text), 1)


def _seeds(line: Line) -> list[list[Word]]:
    """Return the words of each cell of a line that seeds a lane, leaving out a label's mark."""
    values = _value_words(line.words)
    if not values:
        return []
    height = median(_height(word) for word in line.words)
    runs: list[list[Word]] = []
    for word, after in zip(line.words, (*line.words[1:], None), strict=True):
        joins = (
            bool(runs)
            and word.text != _DOLLAR
            and not (after is not None and _is_minus_of(word, after))
            and (
                word.box.x0 - runs[-1][-1].box.x1 < height
                or (runs[-1][-1].text == _DOLLAR and word in values)
            )
        )
        if joins and word in values and any(other in values for other in runs[-1]):
            joins = _is_raised_digit((runs[-1][-1], word))
        if joins:
            runs[-1].append(word)
        else:
            runs.append([word])
    return [
        run
        for before, run in zip((None, *runs), runs, strict=False)
        if any(word in values for word in run)
        and not any(
            word not in values and any(glyph.isalpha() for glyph in word.text) for word in run
        )
        and not (before is not None and _is_small_mark(before[-1], run, height))
    ]


def _whole_numbers(runs: Sequence[list[Word]]) -> list[list[Word]]:
    """Join the runs of a line that are the pieces of one number, the most that read as one."""
    whole: list[list[Word]] = []
    start = 0
    while start < len(runs):
        words, after = runs[start], start + 1
        for end in range(start + 2, len(runs) + 1):
            joined = [word for run in runs[start:end] for word in run]
            if _are_pieces([word.text for word in joined]):
                words, after = joined, end
        whole.append(words)
        start = after
    return whole


def _shares_a_column(span: Box, box: Box) -> bool:
    """Return whether a number that starts right of a span's left edge is of the span's column."""
    narrower = min(span.x1 - span.x0, box.x1 - box.x0)
    return min(span.x1, box.x1) - box.x0 > _COLUMN_SHARE * narrower


def _is_small_mark(before: Word, run: Sequence[Word], height: float) -> bool:
    """Return whether a run is a label's mark, such as "(1)", and not a value.

    The run is one word, a number of one or two digits in parentheses, and the word before it
    holds a letter. Where the source gives sizes, the mark prints in a smaller size than that
    word, and a value prints in the size of its row's label, so a value "(1)" after a label
    keeps its lane (QOBL-Q48). An OCR word has no size, and there the mark starts less than
    twice the line's median word height after that word, as "Full-Time Positions (1)" in Table
    O-3 of the scans of FY2008 and FY2009 (QOBL-Q24), where a value sits far to the right.
    """
    match run:
        case [mark] if _PAREN_MARK.fullmatch(mark.text) and any(
            glyph.isalpha() for glyph in before.text
        ):
            if mark.size is None and before.size is None:
                return mark.box.x0 - before.box.x1 < 2 * height
            return mark.size is not None and before.size is not None and mark.size < before.size
        case _:
            return False


def _joined(rules: Sequence[Rule]) -> list[tuple[float, float, float]]:
    """Return each vertical rule as its x, top and bottom, with touching pieces joined."""
    pieces = sorted(
        ((rule.box.x0 + rule.box.x1) / 2, rule.box.top, rule.box.bottom)
        for rule in rules
        if rule.box.x1 - rule.box.x0 < _VERTICAL
    )
    columns: list[list[tuple[float, float, float]]] = []
    for piece in pieces:
        if columns and piece[0] - columns[-1][0][0] < _VERTICAL:
            columns[-1].append(piece)
        else:
            columns.append([piece])
    joined: list[tuple[float, float, float]] = []
    for column in columns:
        x = column[0][0]
        for _, top, bottom in sorted(column, key=lambda piece: piece[1]):
            if joined and joined[-1][0] == x and top - joined[-1][2] < _VERTICAL:
                joined[-1] = (x, joined[-1][1], max(joined[-1][2], bottom))
            else:
                joined.append((x, top, bottom))
    return joined


def _over(lane: Lane) -> Callable[[Word], bool]:
    return lambda word: word.box.x0 < lane.x1 and word.box.x1 > lane.x0


def _centered(band: Lane) -> Callable[[Word], bool]:
    return lambda word: band.x0 <= (word.box.x0 + word.box.x1) / 2 < band.x1


def _caption(header: Sequence[Line], holds: Callable[[Word], bool]) -> str:
    """Return the header words that `holds` takes, top to bottom and left to right."""
    return normalize_space(
        " ".join(word.text for line in header for word in line.words if holds(word))
    )


def _most(lane: Lane, lanes: Sequence[Lane]) -> Callable[[Word], bool]:
    """Return the test that a word overlaps `lane` most of all `lanes`, the leftmost on a tie."""

    def overlap(word: Word, other: Lane) -> float:
        return min(word.box.x1, other.x1) - max(word.box.x0, other.x0)

    return lambda word: (
        overlap(word, lane) > 0 and lane == max(lanes, key=lambda other: overlap(word, other))
    )


def _printed_caption(
    column: ColumnSpec,
    header: Sequence[Line],
    lane: Lane,
    lanes: Sequence[Lane],
    group: str | None,
) -> str:
    """Return the caption a bound column prints, from the header lines that its regexes match.

    The words of the column's group come first, then the lane's words from the first line that
    the caption regex matches to the last header line. So a fiscal year printed across several
    groups is left out, and the month and year printed under "MONTH OF" stay in (MCITY-Q11,
    MCITY-Q12). A word that overlaps two lanes is in the one it overlaps most, so a caption word
    that runs 1.4 points into the next lane stays out of it, as in Table O-2 of FY2014 Q3.
    """
    first, _ = _matched_lines(column.caption, header, _over(lane))
    own = _caption(header[first:], _most(lane, lanes))
    return own if group is None else f"{group} {own}"


def _band_caption(column: ColumnSpec, header: Sequence[Line], band: Lane | None) -> str | None:
    """Return the words of a band on the header lines that a column's group regex matches."""
    if column.group is None or band is None:
        return None
    first, last = _matched_lines(column.group, header, _centered(band))
    return _caption(header[first : last + 1], _centered(band))


@dataclass(frozen=True, slots=True)
class _Place:
    """Where a group caption prints across the page, and its words.

    Attributes
    ----------
    x : float
        The middle of the words that print the caption.
    text : str
        The words, as the page prints them.
    """

    x: float
    text: str


def _group_places(era: Era, header: Sequence[Line]) -> dict[str, _Place]:
    """Return where each group of an era prints, for a group that prints once on the header.

    A group's regex is searched in each header line's words, joined by spaces. A group found on
    no line is then matched whole against the stacks of two lines that follow each other, as
    `_stacked_in` cuts them: the scans of Table O-2 print "CURRENT PROJECTION" over "(OVER)
    UNDER" (follow-up 3 of pull request 106). A group found nowhere, or found more than once,
    has no place, since its order across the page is then not printed.
    """
    places: dict[str, _Place] = {}
    for group in dict.fromkeys(column.group for column in era.columns if column.group):
        found = [place for line in header for place in _found_in(group, line)]
        if not found:
            found = [
                place
                for upper, lower in pairwise(header)
                for place in _stacked_in(group, upper)(lower)
            ]
        if len(found) == 1:
            places[group] = found[0]
    return places


def _stacked_in(regex: str, upper: Line) -> Callable[[Line], list[_Place]]:
    """Return the places where a regex prints whole over `upper` and the line under it.

    A stack is a run of `upper`'s words, left to right, then the words of the line under it
    whose horizontal middle is within the run's span, left to right. The regex must match the
    whole stack, joined by spaces, so a run that holds a word more than the caption, or none of
    the line under it, is no place. Each place is the middle of the run's span.
    """
    pattern = compile(regex)
    words = upper.words

    def places(lower: Line) -> list[_Place]:
        found: list[_Place] = []
        for start in range(len(words)):
            for end in range(start, len(words)):
                x0, x1 = words[start].box.x0, words[end].box.x1
                under = [w for w in lower.words if x0 <= (w.box.x0 + w.box.x1) / 2 <= x1]
                text = normalize_space(" ".join(w.text for w in (*words[start : end + 1], *under)))
                if under and pattern.fullmatch(text):
                    found.append(_Place((x0 + x1) / 2, text))
        return found

    return places


def _found_in(regex: str, line: Line) -> list[_Place]:
    """Return the place of each match of a regex in a line's words, joined by spaces."""
    starts: list[int] = []
    text = ""
    for word in line.words:
        starts.append(len(text))
        text += f"{word.text} "
    places: list[_Place] = []
    for match in compile(regex).finditer(text):
        words = [
            word
            for word, start in zip(line.words, starts, strict=True)
            if start < match.end() and start + len(word.text) > match.start()
        ]
        if words:
            middle = (words[0].box.x0 + words[-1].box.x1) / 2
            places.append(_Place(middle, " ".join(word.text for word in words)))
    return places


def _text(column: ColumnSpec, places: dict[str, _Place]) -> str | None:
    """Return the printed words of a column's group on a page with no band."""
    return None if column.group is None else places[column.group].text


def _placed(column: ColumnSpec, places: dict[str, _Place]) -> bool:
    """Return whether a column may bind on a page with no band: its group, if any, prints once."""
    return column.group is None or column.group in places


def _in_printed_order(
    era: Era, top: Sequence[ColumnSpec], bound: dict[str, Lane], places: dict[str, _Place]
) -> ColumnSpec | None:
    """Return the column a lane takes on a page with no band, by its groups' printed order.

    `top` holds the candidates of one caption. The lane is the k-th that this caption binds,
    from the left, where k counts the lanes it has bound so far. The lane takes the column of
    the group that prints k-th from the left among the groups that share the caption, or the
    first declared candidate when no candidate has a group. None when that group's column is
    not a candidate, as when the page prints more lanes of the caption than groups.
    """
    caption = top[0].caption
    if all(column.group is None for column in top):
        return top[0]
    sharing = [column for column in era.columns if column.caption == caption and column.group]
    order = sorted(
        dict.fromkeys(column.group for column in sharing if column.group in places),
        key=lambda group: places[group].x,
    )
    k = sum(column.name in bound for column in sharing)
    if k >= len(order):
        return None
    return next((column for column in top if column.group == order[k]), None)


def _matched_lines(
    regex: str, header: Sequence[Line], holds: Callable[[Word], bool]
) -> tuple[int, int]:
    """Return the first and last index of the topmost header lines whose words a regex matches.

    The last is the first line by which the words from the top match. The first is the lowest
    line from which the words down to the last still match. The caller has found the regex in
    the words of the whole header.
    """
    pattern = compile(regex)
    last = next(
        end for end in range(len(header)) if pattern.search(_caption(header[: end + 1], holds))
    )
    first = max(
        start
        for start in range(last + 1)
        if pattern.search(_caption(header[start : last + 1], holds))
    )
    return first, last


def _in_group(column: ColumnSpec, band: Lane | None) -> bool:
    """Return whether a column may bind under a band whose caption is `band`'s, or under none."""
    if column.group is None:
        return True
    return band is not None and compile(column.group).search(band.caption) is not None

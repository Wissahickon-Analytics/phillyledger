"""What the shell prints and draws for a person to look at.

Design section 12.3 gives this module the printing of findings, plans and gates: the gate of
each checked edition, which `datadesk check` prints, a release plan, which `datadesk release`
prints, and the pages that `datadesk ocr` would pay for. Step 4 put the crop check here first
(step 4 plan, shape 13): the crop file, which holds what fresh readers typed from images alone,
the one rule that finds the line a typed label names, and the images that `datadesk crops`
writes. Step 7 adds the reading sheets that `datadesk readings` writes (shape 11).
"""

from collections.abc import Sequence
from dataclasses import dataclass, fields
from enum import StrEnum
from io import BytesIO
from math import ceil, floor
from re import compile
from typing import assert_never

from PIL import Image, ImageDraw, ImageFont

from checkedtables.checks.engine import Outcome
from checkedtables.checks.report import render_text
from checkedtables.lines import Line, group_lines
from checkedtables.records import (
    CellReading,
    CorrectedReading,
    PanelReading,
    ReviewedReading,
    UntestedReading,
)
from checkedtables.refs import Box, Sha256
from checkedtables.table import Finding
from checkedtables.words import Page, Word
from datadesk.core.checks.run import CheckedEdition
from datadesk.core.checks.series import Comparison, SeriesReport
from datadesk.core.ocr import OcrPage
from datadesk.core.parse_plan import ParsePlan
from datadesk.core.release.diff import RowChange, RowDiff, RowState
from datadesk.core.release.plan import (
    PointerAbsent,
    PointerAt,
    PointerMove,
    ReleaseBlocked,
    ReleasePlanned,
)

ROW_PAD = 1.0
READING_PAD = 4.0
PANEL_ZOOM = 3

_PAGE = compile(r"[1-9][0-9]*")
_CAPTION_SIZE = 28
_CAPTION_MARGIN = 6
_PANEL_TYPE = 40
_PANEL_GAP = 40
_PANEL_ACROSS = 3
_DIMMED = 4


class RowEnd(StrEnum):
    """Which department row of a page a crop shows, the first or the last."""

    FIRST = "first"
    LAST = "last"


@dataclass(frozen=True, slots=True)
class CropRow:
    """One row of a crop file, such as ``docs/evidence/crops/qcmr_positions.tsv``.

    A row names one department row of one printed page. An empty string is a field that no
    reader has typed yet. Each reading comes from a fresh reader who sees images alone (step 4
    plan, answer 2 and risk 5).

    Attributes
    ----------
    edition : str
        The edition id as the index prints it, such as ``qcmr:2022-09-30:none``.
    sha256 : Sha256
        The indexed sha of the file that holds the page.
    page : int
        The 1-based page number in that file.
    row : RowEnd
        The first or the last row on the page that names a department and is not a total.
    page_label : str
        The row's label, typed from the image of the whole page before any crop existed. It
        picks the line that the crop shows, so the extracted words never choose the row.
    crop_label : str
        The row's label, typed from the crop alone.
    values : str
        The values typed from the crop, left to right, joined by single spaces.
    read_by : str
        Who typed the crop's reading.
    """

    edition: str
    sha256: Sha256
    page: int
    row: RowEnd
    page_label: str
    crop_label: str
    values: str
    read_by: str


_HEADER = "\t".join(field.name for field in fields(CropRow))


@dataclass(frozen=True, slots=True)
class NoLine:
    """No line of the page begins with the words of `label`."""

    label: str


@dataclass(frozen=True, slots=True)
class TwoLines:
    """Two or more lines of the page begin with the words of `label`, so no one is the row.

    A department's own row and a row under it can begin with the same words (step 4 plan, risk
    6). The caller reports `lines`, top to bottom, and never picks one.
    """

    label: str
    lines: tuple[Line, ...]


def render_gates(checked: Sequence[CheckedEdition]) -> str:
    """Return each edition's dataset and id, then the text of its gate that `render_text` gives."""
    return "".join(
        f"{each.dataset} {each.version.edition.id()} {render_text(each.report, each.gate)}"
        for each in checked
    )


def render_series(reports: Sequence[SeriesReport]) -> str:
    """Return the comparisons across editions, every line at WARN, for a person to read.

    For each dataset, table and relation it gives how many cells were compared and how many differ,
    then each difference: the later edition, the row, its column and value, the earlier edition's
    column and value, the later month that a year to date adds to it, and the subject's kind and
    end. A difference decides nothing.
    """
    lines: list[str] = []
    for report in reports:
        tables: dict[tuple[str, str], list[Comparison]] = {}
        for each in report.comparisons:
            key = each.result.key
            tables.setdefault((str(key.table), key.check_id), []).append(each)
        for (name, relation), comparisons in sorted(tables.items()):
            differ = [each for each in comparisons if each.result.outcome is Outcome.FAIL]
            lines.append(
                f"{report.dataset} {name} WARN {relation}: {len(comparisons)} cells compared, "
                f"{len(differ)} differ"
            )
            lines.extend(_difference(each) for each in differ)
    return "".join(f"{line}\n" for line in lines)


def _difference(each: Comparison) -> str:
    """Return one difference between two editions as a line under its table's counts."""
    result, (part, *added) = each.result, each.result.parts
    kind = " ".join(
        str(word) for word in (each.subject.kind, each.subject.version) if word != "none"
    )
    month = "".join(f" and {cell.column} {cell.value}" for cell in added)
    return (
        f"  WARN {each.later.edition.id()} {result.key.row} {result.total.column} "
        f"{result.total.value} against {each.earlier.edition.id()} {part.column} {part.value}"
        f"{month} ({kind} through {each.subject.end})"
    )


def render_ocr_plan(plan: ParsePlan) -> str:
    """Return the pages that ``datadesk ocr --spend`` would ask Textract for, and their count.

    Each page of `plan.to_ask` gets a line with its edition, its file's first eight characters,
    its number, its turn and the key its envelope would take. The line after them counts the pages
    and their files, at one AnalyzeDocument call a page. The pages of `plan.to_import`, when there
    are any, follow as lines that begin with ``saved``, with a count of their own, so the first
    count is that of the calls alone.
    """
    editions = {doc.version.sha256: doc.version.edition.id() for doc in plan.waiting}

    def listed(word: str, pages: Sequence[OcrPage], waits: str) -> list[str]:
        files = len({page.doc_sha256 for page in pages})
        return [
            *(
                f"{word} {editions[page.doc_sha256]} {page.doc_sha256[:8]} page {page.number} "
                f"turn {int(page.turn)}: {page.key}"
                for page in pages
            ),
            f"{len(pages)} pages of {files} files {waits}",
        ]

    lines = listed("ocr", plan.to_ask, "lack an envelope, at one call a page")
    if plan.to_import:
        lines += listed("saved", plan.to_import, "wait for --saved, which calls no service")
    return "\n".join(lines) + "\n"


def render_plan(outcome: ReleasePlanned | ReleaseBlocked) -> str:
    """Return a release plan as lines a person reads before publishing it or accepting its diff.

    A plan gives its release id and previous release, each file with its size and sha, each
    dataset with its counts and notes, each blocked edition and withheld record, the diff, and
    the pointer's move. A blocked plan gives each finding that stops it, and its diff. The diff
    is its sha and the count of each list, and then each key and entity change, which the owner
    reads before he accepts the sha.
    """
    match outcome:
        case ReleasePlanned(plan=plan):
            manifest = plan.manifest
            lines = [
                f"release {plan.release_id}, previous {manifest.previous or 'none'}",
                *(f"file {f.path}: {f.size} bytes, sha256 {f.sha256}" for f in plan.files),
                *(
                    f"dataset {d.id}: {len(d.editions)} editions, {d.rows} rows, "
                    f"{len(d.checks)} checks"
                    for d in manifest.datasets
                ),
                *(f"note {d.id}: {note}" for d in manifest.datasets for note in d.notes),
                *(f"blocked {e.dataset} {e.edition}" for e in plan.withheld.editions),
                *(
                    f"withheld {c.dataset} {', '.join(c.rows)} in {', '.join(c.columns)} of "
                    f"{len(c.editions)} editions: {c.reason}"
                    for c in plan.withheld.cells
                ),
                *_diff_lines(plan.diff),
                _pointer_line(plan.pointer),
            ]
        case ReleaseBlocked(findings=findings, diff=diff):
            lines = [
                "release blocked",
                *map(finding_line, findings),
                *_diff_lines(diff),
            ]
        case _:
            assert_never(outcome)
    return "\n".join(lines) + "\n"


def finding_line(finding: Finding) -> str:
    """Return a finding that stops a release as its severity, code, subject and message."""
    return f"{finding.severity} {finding.code} {finding.subject}: {finding.message}"


def _diff_lines(diff: RowDiff) -> list[str]:
    """Return the diff's sha and counts, then one line for each key or entity change."""
    counts = (
        f"added {len(diff.added)}, removed {len(diff.removed)}, "
        f"value changed {len(diff.value_changed)}, entity changed {len(diff.entity_changed)}, "
        f"key changed {len(diff.key_changed)}"
    )
    return [
        f"diff {diff.sha}: {counts}",
        *(_change_line("key changed", change) for change in diff.key_changed),
        *(_change_line("entity changed", change) for change in diff.entity_changed),
    ]


def _change_line(label: str, change: RowChange) -> str:
    """Return one change as its key's fields and what each release holds there."""
    key = change.key
    where = " ".join(
        (key.dataset, key.edition_id, key.table, key.table_instance, key.row_key, key.column)
    )
    return f"{label} {where}: {_state(change.before)} -> {_state(change.after)}"


def _state(state: RowState | None) -> str:
    """Return what one release holds at a key: no row, or the value and the entity."""
    if state is None:
        return "no row"
    value = "no value" if state.value is None else format(state.value, "f")
    return f"{value} entity {state.entity_id or 'none'}"


def _pointer_line(pointer: PointerMove) -> str:
    """Return the pointer's move with the condition it is written under."""
    match pointer.precondition:
        case PointerAbsent():
            condition = "which must not exist"
        case PointerAt(etag=etag):
            condition = f"whose etag must still be {etag}"
        case unhandled:
            assert_never(unhandled)
    return f"pointer {pointer.key} to sha256 {pointer.new_sha256}, {condition}"


def read_crop_rows(text: str) -> tuple[CropRow, ...]:
    """Read a crop file: a header line, then one `CropRow` on each line, tab separated.

    The header names the fields of `CropRow` in order, and every line, the last included, ends
    in a newline.

    Raises
    ------
    ValueError
        Naming the line, for another header, a last line with no newline, a row with another
        number of fields, a sha that is not 64 lowercase hex characters, a page that is not a
        positive integer in ASCII digits, and a row end other than ``first`` or ``last``.
    """
    if not text.endswith("\n"):
        raise ValueError(f"line {text.count('\n') + 1} has no newline after it")
    header, *lines = text[:-1].split("\n")
    if header != _HEADER:
        raise ValueError(f"line 1 is {header!r}, not the header {_HEADER!r}")
    return tuple(_crop_row(number, line) for number, line in enumerate(lines, 2))


def row_line(page: Page, label: str) -> Line | NoLine | TwoLines:
    """Find the one line of `page` that begins with the words of `label`.

    The lines are those of the kit's `group_lines`. A line begins with the label when its first
    words, left to right, have the texts that splitting `label` on whitespace gives, exactly. A
    label of no words begins no line.
    """
    wanted = label.split()
    found = tuple(
        line
        for line in group_lines(page)
        if wanted and [word.text for word in line.words[: len(wanted)]] == wanted
    )
    match found:
        case ():
            return NoLine(label)
        case (line,):
            return line
        case _:
            return TwoLines(label, found)


def row_band(page_png: bytes, line: Line, dpi: int) -> bytes:
    """Cut the band that holds `line` out of a page image, across the whole width of the page.

    `page_png` is the page as `PdfReader.render` draws it at `dpi`, in the frame of the words,
    so a point is `dpi` / 72 pixels. The band runs from `ROW_PAD` points above the line's box
    to `ROW_PAD` points below it, out to whole pixels and inside the image. `ROW_PAD` is one
    point. A P-1 row is set in 7.44 point type, and on the 20 grid pages most lines stand 2.16
    points apart from box to box, so the pad keeps ink that reaches just past the box and stops
    more than a point short of the next line's box.

    Returns
    -------
    bytes
        The band as a PNG.
    """
    scale = dpi / 72
    image = Image.open(BytesIO(page_png))
    top = max(0, floor((line.box.top - ROW_PAD) * scale))
    bottom = min(image.height, ceil((line.box.bottom + ROW_PAD) * scale))
    return _png(image.crop((0, top, image.width, bottom)))


def contact_sheet(crops: Sequence[tuple[CropRow, bytes]]) -> bytes:
    """Stack row crops top to bottom, each followed by one printed line of its reading.

    The line gives the row's edition, page and end, then the crop label and values typed for
    it, so a person checks each reading against the crop above it. The sheet is as wide as the
    widest crop, on white. Since it prints the readings, it is drawn only after both readings
    (step 4 plan, risk 5).

    Returns
    -------
    bytes
        The sheet as a PNG.
    """
    font = ImageFont.load_default(size=_CAPTION_SIZE)
    texts = [
        f"{row.edition} page {row.page} {row.row}: {row.crop_label} | {row.values}"
        for row, _ in crops
    ]
    caption = ceil(max(font.getbbox(text)[3] for text in texts)) + 2 * _CAPTION_MARGIN
    images = [Image.open(BytesIO(png)) for _, png in crops]
    width = max(image.width for image in images)
    sheet = Image.new("RGB", (width, sum(image.height + caption for image in images)), "white")
    draw = ImageDraw.Draw(sheet)
    top = 0
    for text, image in zip(texts, images, strict=True):
        sheet.paste(image, (0, top))
        top += image.height
        draw.text((_CAPTION_MARGIN, top + _CAPTION_MARGIN), text, fill="black", font=font)
        top += caption
    return _png(sheet)


def reading_crop(page_png: bytes, box: Box, dpi: int) -> bytes:
    """Cut a reading's box out of a page image, with `READING_PAD` points round it.

    `page_png` is the page as `PdfReader.render` draws it at `dpi` in its upright frame, the
    frame of its words and of the reading's box, so a point is `dpi` / 72 pixels. The pad of
    four points shows a little of the cell's neighbours, so a person sees which cell it is.
    The crop rounds out to whole pixels and stays inside the image.

    Returns
    -------
    bytes
        The crop as a PNG.
    """
    scale = dpi / 72
    image = Image.open(BytesIO(page_png))
    left = max(0, floor((box.x0 - READING_PAD) * scale))
    top = max(0, floor((box.top - READING_PAD) * scale))
    right = min(image.width, ceil((box.x1 + READING_PAD) * scale))
    bottom = min(image.height, ceil((box.bottom + READING_PAD) * scale))
    return _png(image.crop((left, top, right, bottom)))


def reading_caption(reading: CellReading) -> str:
    """Return the line printed under a record's crop: its id and page, what was seen and read.

    A null reading prints ``null``, so a person sees that the cell publishes with no value. A
    correction prints ``corrected`` before its reading, then who read the page and on what day
    (decision 36), and an untested reading the same with ``untested`` (decision 51). A panel reading
    prints its value and its grade.
    """
    head = f"{reading.id} page {reading.page}: seen {reading.seen!r}"
    match reading:
        case ReviewedReading(reading=None):
            return f"{head} | reading null"
        case ReviewedReading(reading=read):
            return f"{head} | reading {read}"
        case CorrectedReading():
            return f"{head} | corrected {reading.reading} | {_reader(reading)}"
        case UntestedReading():
            return f"{head} | untested {reading.reading} | {_reader(reading)}"
        case PanelReading():
            return f"{head} | the panel reads {reading.reading} | {reading.grade}"
        case _:
            assert_never(reading)


def _reader(reading: CorrectedReading | UntestedReading) -> str:
    return f"read by {reading.read_by} on {reading.read_on.isoformat()}"


def reading_sheet(crops: Sequence[tuple[CellReading, bytes]]) -> bytes:
    """Stack the crops of one edition's records of cells, each over its `reading_caption`.

    The owner checks each reading that is not the panel's against the crop above it (decisions
    30 and 52), before the release or, in a run under the standing go, from its digest
    (decision 53).
    The sheet is as wide as the widest crop and its caption, on white.

    Returns
    -------
    bytes
        The sheet as a PNG.
    """
    font = ImageFont.load_default(size=_CAPTION_SIZE)
    texts = [reading_caption(reading) for reading, _ in crops]
    caption = ceil(max(font.getbbox(text)[3] for text in texts)) + 2 * _CAPTION_MARGIN
    images = [Image.open(BytesIO(png)) for _, png in crops]
    width = max(
        max(image.width for image in images),
        max(ceil(font.getbbox(text)[2]) + 2 * _CAPTION_MARGIN for text in texts),
    )
    sheet = Image.new("RGB", (width, sum(image.height + caption for image in images)), "white")
    draw = ImageDraw.Draw(sheet)
    top = 0
    for text, image in zip(texts, images, strict=True):
        sheet.paste(image, (0, top))
        top += image.height
        draw.text((_CAPTION_MARGIN, top + _CAPTION_MARGIN), text, fill="black", font=font)
        top += caption
    return _png(sheet)


def panel_image(number: str, page: Image.Image, box: Box, shown: Sequence[Word], dpi: int) -> bytes:
    """Draw what a reader of the panel sees of one cell, under its number.

    `page` is the cell's page in gray at `dpi`, in the frame of its words. The cell's box comes
    first, with `READING_PAD` points round it, where the ink is dimmed so that no neighbour reads
    as the cell's. Under it is each word of `shown`, cut at its own box, with its text over it.
    Every cut is enlarged `PANEL_ZOOM` times with no smoothing. The image says nothing else of the
    page, so a reader learns no row, no caption and no total (docs/plans/panel-readings.md, shape
    3).

    Returns
    -------
    bytes
        The image as a PNG.
    """
    font = ImageFont.load_default(size=_PANEL_TYPE)
    pad = ceil(READING_PAD * dpi / 72)
    left, top, right, bottom = panel_pixels(box, dpi)
    cell = page.crop((left - pad, top - pad, right + pad, bottom + pad))
    dimmed = cell.point(lambda value: 255 - (255 - value) // _DIMMED)
    dimmed.paste(page.crop((left, top, right, bottom)), (pad, pad))
    cuts = [_enlarged(page.crop(panel_pixels(word.box, dpi))) for word in shown]
    cell = _enlarged(dimmed)
    line = _PANEL_TYPE + _CAPTION_MARGIN
    step = max(cut.width for cut in cuts) + _PANEL_GAP
    deep = max(cut.height for cut in cuts) + line + _PANEL_GAP
    rows = ceil(len(cuts) / _PANEL_ACROSS)
    width = max(cell.width + 2 * _PANEL_GAP, _PANEL_ACROSS * step + _PANEL_GAP)
    under = line + cell.height + 2 * _PANEL_GAP
    sheet = Image.new("L", (width, under + rows * deep), 255)
    draw = ImageDraw.Draw(sheet)
    draw.text((_PANEL_GAP, _CAPTION_MARGIN), number, fill=0, font=font)
    sheet.paste(cell, (_PANEL_GAP, line + _PANEL_GAP // 2))
    for index, (word, cut) in enumerate(zip(shown, cuts, strict=True)):
        x = _PANEL_GAP + index % _PANEL_ACROSS * step
        y = under + index // _PANEL_ACROSS * deep
        draw.text((x, y), word.text, fill=0, font=font)
        sheet.paste(cut, (x, y + line))
    return _png(sheet)


def panel_pixels(box: Box, dpi: int) -> tuple[int, int, int, int]:
    """Return a box in whole pixels of a page drawn at `dpi`, rounded out."""
    scale = dpi / 72
    return (
        floor(box.x0 * scale),
        floor(box.top * scale),
        ceil(box.x1 * scale),
        ceil(box.bottom * scale),
    )


def _enlarged(image: Image.Image) -> Image.Image:
    size = (image.width * PANEL_ZOOM, image.height * PANEL_ZOOM)
    return image.resize(size, Image.Resampling.NEAREST)


def _crop_row(number: int, line: str) -> CropRow:
    """Read line `number` of a crop file, the header being line 1."""
    values = line.split("\t")
    if len(values) != len(fields(CropRow)):
        raise ValueError(f"line {number} has {len(values)} fields, not {len(fields(CropRow))}")
    edition, sha, page, end, page_label, crop_label, typed, read_by = values
    if _PAGE.fullmatch(page) is None:
        raise ValueError(f"line {number}: the page {page!r} is not a positive integer")
    try:
        return CropRow(
            edition, Sha256(sha), int(page), RowEnd(end), page_label, crop_label, typed, read_by
        )
    except ValueError as error:
        raise ValueError(f"line {number}: {error}") from None


def _png(image: Image.Image) -> bytes:
    data = BytesIO()
    image.save(data, format="PNG")
    return data.getvalue()

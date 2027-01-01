"""The OCR pages of a scan, the archived envelope of one Textract response, and its words.

Each declared page of a scan is read once by Amazon Textract's AnalyzeDocument, and the response
is archived at `OcrPage.key` in the envelope that `ocr_envelope` writes. A response names no
file, page or page size (docs/plans/step-07.md, fact 19), so the envelope binds it to them, and
`textract_to_document` refuses an envelope that its page does not name (VAL-Q07).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from hashlib import sha256
from json import dumps, loads
from typing import Any, Never

from checkedtables.kinds import SourceKind
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.words import Document, Page, Word, WordSource
from datadesk.core.records import EditionRecords, Renderer, TablePages, Turn, ocr_source

OCR_DPI = 300
OCR_CONFIG = f"textract:AnalyzeDocument;FeatureTypes=TABLES;image=png;dpi={OCR_DPI}"
OCR_PREFIX = "ocr/"
OCR_WORDS = 1
ENVELOPE = 1

_EDGES = ("Left", "Top", "Width", "Height")
_KEYS = frozenset(
    (
        "config",
        "doc_sha256",
        "format",
        "height",
        "page",
        "response",
        "response_sha256",
        "rotation",
        "turn",
        "width",
    )
)


@dataclass(frozen=True, slots=True)
class OcrPage:
    """One declared page of a scan, drawn in the frame its record's turn gives and read by OCR.

    Attributes
    ----------
    doc_sha256 : Sha256
        The scan's file.
    number : int
        The 1-based page in the whole report.
    turn : Turn
        The clockwise turn from the page as drawn with its ``/Rotate`` to the page upright.
    config : str
        What Textract is asked and how the page is drawn for it. `OCR_CONFIG` is the one call
        this repo makes. A page whose saved response is imported adds its `Renderer`, as
        ``;render=pymupdf``, so its envelope is never taken for the answer to that call.
    """

    doc_sha256: Sha256
    number: int
    turn: Turn
    config: str

    @property
    def key(self) -> str:
        """The archive key of the page's envelope, ``ocr/<sha>/<page>/<config hash>.json``.

        The hash is the sha256 of the JSON list of the config and the turn, written with no
        spaces. So a new config or a corrected turn gives a new key, and the response to an
        image drawn in another frame is never read for this one.
        """
        text = dumps([self.config, int(self.turn)], separators=(",", ":"))
        digest = sha256(text.encode("utf-8")).hexdigest()
        return f"{OCR_PREFIX}{self.doc_sha256}/{self.number}/{digest}.json"

    @property
    def tool(self) -> str:
        """The tool string of the page's words: the config, the turn and `OCR_WORDS`."""
        return f"{self.config};turn={int(self.turn)};words={OCR_WORDS}"


def ocr_pages(records: EditionRecords) -> tuple[OcrPage, ...]:
    """Return the pages of a scan that OCR reads, by number: every page a `TablePages` names.

    A file whose records hold no `ocr_source` has none, and its words come from its text layer.
    """
    if ocr_source(records) is None:
        return ()
    pages = {
        OcrPage(record.doc_sha256, number, record.turn_of(number), _config(record))
        for record in records.table_pages
        for number in record.numbers
    }
    return tuple(sorted(pages, key=lambda page: (page.number, page.turn, page.config)))


def _config(record: TablePages) -> str:
    if record.render is Renderer.PDFIUM:
        return OCR_CONFIG
    return f"{OCR_CONFIG};render={record.render}"


def ocr_envelope(
    page: OcrPage, width: float, height: float, rotation: int, response: bytes
) -> bytes:
    """Write the envelope that archives one Textract response to one page.

    It is one JSON object, keys sorted and no space between them, in ASCII: the page's file,
    number, config and turn, the page's `width` and `height` in points and its `rotation` in
    the frame it was drawn in, `ENVELOPE` as ``format``, the response as text and the sha256 of
    its bytes. One response to one page always gives the same bytes.

    Raises
    ------
    ValueError
        When the response is not UTF-8, or the width or height is NaN or infinite.
    """
    fields = {
        "config": page.config,
        "doc_sha256": str(page.doc_sha256),
        "format": ENVELOPE,
        "height": float(height),
        "page": page.number,
        "response": response.decode("utf-8"),
        "response_sha256": sha256(response).hexdigest(),
        "rotation": rotation,
        "turn": int(page.turn),
        "width": float(width),
    }
    return dumps(fields, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def textract_to_document(sha: Sha256, envelopes: Sequence[tuple[OcrPage, bytes]]) -> Document:
    """Read the words of each page of a scan from the envelope archived for it.

    Each WORD block of a response gives one word: its text verbatim, its confidence, and its
    box in points in the frame the page was drawn in, which is each `BoundingBox` fraction of
    the image times the envelope's width or height. Its index counts the response's WORD
    blocks from 0, in the response's order. No word has a style or a size, and the page has no
    rule.

    Raises
    ------
    ValueError
        For an envelope that is not the JSON `ocr_envelope` writes, of another format, whose
        sha, page, config or turn is not its page's, or whose response has another sha256; a
        response whose blocks are not Textract's as read here; a page of another file than
        `sha`; and two envelopes of one page.
    """
    ordered = sorted(envelopes, key=lambda each: each[0].number)
    return Document(sha, tuple(_page(page, data) for page, data in ordered))


def _page(page: OcrPage, data: bytes) -> Page:
    fields = _typed(loads(data.decode("utf-8"), parse_constant=_refuse), dict, "the envelope")
    if set(fields) != _KEYS:
        raise ValueError(f"{page.key}: the envelope holds the keys {sorted(fields)}")
    bound = {
        "config": page.config,
        "doc_sha256": str(page.doc_sha256),
        "format": ENVELOPE,
        "page": page.number,
        "turn": int(page.turn),
    }
    for name, value in bound.items():
        if type(fields[name]) is not type(value) or fields[name] != value:
            raise ValueError(
                f"{page.key}: the envelope's {name} is {fields[name]!r}, not {value!r}"
            )
    response = _typed(fields["response"], str, "the response")
    if sha256(response.encode("utf-8")).hexdigest() != fields["response_sha256"]:
        raise ValueError(f"{page.key}: the response's sha256 is not the envelope's")
    width, height = _number(fields["width"], "the width"), _number(fields["height"], "the height")
    blocks = _typed(_typed(loads(response), dict, "the response").get("Blocks"), list, "Blocks")
    found = [block for block in blocks if _typed(block, dict, "a block").get("BlockType") == "WORD"]
    words = tuple(_word(page, index, block, width, height) for index, block in enumerate(found))
    rotation = _typed(fields["rotation"], int, "the rotation")
    source = WordSource(SourceKind.OCR, page.tool)
    return Page(page.doc_sha256, page.number, width, height, rotation, source, words)


def _word(page: OcrPage, index: int, block: dict[str, Any], width: float, height: float) -> Word:
    geometry = _typed(block.get("Geometry"), dict, "a word's Geometry")
    box = _typed(geometry.get("BoundingBox"), dict, "a word's BoundingBox")
    left, top, across, down = (_number(box.get(edge), edge) for edge in _EDGES)
    return Word(
        WordRef(page.doc_sha256, page.number, index),
        _typed(block.get("Text"), str, "a word's Text"),
        Box(left * width, top * height, (left + across) * width, (top + down) * height),
        None,
        None,
        _number(block.get("Confidence"), "a word's Confidence"),
    )


def _typed[T](value: object, kind: type[T], where: str) -> T:
    """Return `value` when its type is exactly `kind`, so a JSON ``true`` is not an `int`."""
    if isinstance(value, kind) and type(value) is kind:
        return value
    raise ValueError(f"{where} is a {type(value).__name__}, not a {kind.__name__}")


def _number(value: object, where: str) -> float:
    """Return a JSON number as a float, refusing a ``true`` that Python calls an int."""
    if isinstance(value, int | float) and not isinstance(value, bool):
        return float(value)
    raise ValueError(f"{where} is a {type(value).__name__}, not a number")


def _refuse(constant: str) -> Never:
    """Refuse the NaN and infinities that `json.loads` reads by default and JSON lacks."""
    raise ValueError(f"{constant} is not a number JSON can hold")

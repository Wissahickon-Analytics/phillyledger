"""A `PdfReader` adapter on pdfplumber.

`WORDS` numbers what the adapter makes of pdfplumber's output: the frame each page is read in,
each word's size and style, the rules and the order. A pull request that changes any of them
raises it. `OPTIONS` holds the options that `extract_words` runs with, those of the old backend.
The tool string names `WORDS` and each option, so a change to either gives every page new word
keys.
"""

from collections import Counter, defaultdict
from collections.abc import Callable, Iterator, Mapping, Sequence
from functools import partial
from hashlib import sha256 as digest_of
from io import BytesIO
from itertools import count
from json import dumps
from re import IGNORECASE, compile
from statistics import median
from types import MappingProxyType
from typing import Any

import pdfminer
import pdfplumber
from pdfminer.cmapdb import UnicodeMap
from pdfminer.pdfdevice import PDFTextDevice
from pdfminer.pdffont import PDFCIDFont, PDFFont, PDFUnicodeNotDefined
from pdfminer.pdfinterp import PDFPageInterpreter, PDFResourceManager
from pdfminer.pdfpage import PDFPage
from pdfminer.pdftypes import dict_value, list_value, resolve1, stream_value
from pdfminer.psparser import literal_name
from pdfplumber.page import Page as PlumberPage

from checkedtables.kinds import SourceKind
from checkedtables.refs import Box, Sha256, WordRef
from checkedtables.words import Document, Page, Rule, Word, WordSource
from datadesk.core.glyphs import CodedFont, named_tool
from datadesk.core.records import GlyphNames, Turn
from datadesk.shell.ports import EffectError, Rendered

WORDS = 2
OPTIONS = MappingProxyType(
    {"x_tolerance": 2, "y_tolerance": 2, "use_text_flow": True, "extra_attrs": ("fontname",)}
)

_BOLD = compile(r"bold|semibold|demibold|demi|black|heavy", IGNORECASE)
_THICKEST = 3
_SHORTEST = 8


class PdfPlumberReader:
    """Read PDFs with pdfplumber, which reads a page's text layer and no image on it.

    Each method walks pdfminer's pages from page 1 and builds no page after the last one it
    needs, so a broken box on a later page does not stop it. It never reads pdfplumber's page
    list and never calls `close`, since both build every page (design section 4). Any error
    the libraries raise becomes EffectError, chained, and its message names the page, or the
    file when it cannot be opened.
    """

    def page1_text(self, pdf: bytes, names: Sequence[GlyphNames] = ()) -> str:
        """Return the text that pdfplumber extracts from page 1, read through `names`.

        Raises
        ------
        ValueError
            When `names` holds the names of another file than `pdf`.
        EffectError
            For any error the libraries raise, and for a file with no page.
        """
        return _guarded("page 1", _page_at(pdf, 1, _own(pdf, names)).extract_text)

    def words(
        self,
        pdf: bytes,
        sha256: Sha256,
        pages: Sequence[int],
        names: Sequence[GlyphNames] = (),
    ) -> Document:
        """Return the words and rules of `pages`, or of every page when `pages` is empty.

        A word's text is what pdfplumber returns, a font code such as ``(cid:1)`` included, and
        `names` give a coded font's glyphs their text before pdfplumber forms a word. Its
        index counts the words of its page from 0 in pdfplumber's order. It is bold when its
        font's name holds bold, semibold, demibold, demi, black or heavy in any case, the old
        classifier's rule. Its size is the median size of its glyphs. The pages come back
        ascending, each read in its upright frame, with pdfplumber's width, height and rotation
        in that frame. A page with ``/Rotate 90`` reads upright, and so does a page whose glyphs
        mostly run sideways (`_frame`).

        Raises
        ------
        ValueError
            When `names` holds the names of another file than `pdf`.
        EffectError
            When the file lacks a page in `pages`, and for any error the libraries raise on a
            page at or before the last page in `pages`. pdfminer builds the pages in turn, so a
            page it cannot build, such as one with a crop box that is one number, stops the
            read of every later page (step 4 plan, fact 10).
        """
        wanted = frozenset(pages)
        source = WordSource(SourceKind.TEXT_LAYER, named_tool(self.tool(), names))
        read = tuple(
            _guarded(f"page {page.page_number}", partial(_page, page, sha256, source))
            for page in _pages(pdf, wanted, _own(pdf, names))
        )
        if missing := wanted - {page.number for page in read}:
            raise EffectError(f"the file has no page {min(missing)}")
        return Document(sha256, read)

    def fonts(self, pdf: bytes) -> tuple[CodedFont, ...]:
        """Return each coded font of the file, and each other font that prints a nameless code.

        pdfminer reads every page, the forms that a page draws among them, and this keeps the
        codes each font prints and forms no word. A coded font is a Type0 font with the encoding
        ``Identity-H``, an identity ``CIDToGIDMap`` and an embedded TrueType program (`_is_coded`).
        Any other font comes with no program, and only when a page prints a code of it that
        pdfminer cannot name.

        Raises
        ------
        EffectError
            For any error the libraries raise, on any page.
        """
        document = _guarded("the file", partial(pdfplumber.open, BytesIO(pdf)))
        fonts = _Fonts(())
        codes = _Codes(fonts)
        pages = PDFPage.create_pages(document.doc)
        for number in count(1):
            page = _guarded(f"page {number}", partial(next, pages, None))
            if page is None:
                break
            codes.page = number
            interpreter = PDFPageInterpreter(fonts, codes)
            _guarded(f"page {number}", partial(interpreter.process_page, page))
        return _guarded("the fonts", partial(_coded_fonts, fonts, codes))

    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered:
        """Draw the whole page as a PNG at `dpi` with pdfplumber's `to_image`, in its frame.

        The frame is `_frame`'s: the one `words` uses for a page with glyphs, and the page's
        ``/Rotate`` turned on by `turn` for a page with none. The image has `dpi` / 72 pixels
        to the point and keeps every color pdfium draws. The width, the height and the rotation
        are pdfplumber's, in that frame.

        Raises
        ------
        EffectError
            When the file lacks the page, the page's rotation is not an integer, or `turn` is
            not `Turn.NONE` on a page with glyphs, and for any error the libraries raise.
        """
        return _guarded(f"page {page}", partial(_drawn, _page_at(pdf, page), dpi, turn))

    def tool(self) -> str:
        """Return the tool string of every page that `words` reads with no names.

        It names the versions of pdfplumber and pdfminer.six, `WORDS`, and each of `OPTIONS`
        with its value in JSON. It leaves out ``return_chars``, which adds each word's glyphs
        to what pdfplumber returns and changes no word. The size the adapter reads from those
        glyphs counts in `WORDS`.
        """
        options = ";".join(
            f"{name}={dumps(value, separators=(',', ':'))}" for name, value in OPTIONS.items()
        )
        return (
            f"pdfplumber=={pdfplumber.__version__};pdfminer.six=={pdfminer.__version__};"
            f"words={WORDS};{options}"
        )


class _Fonts(PDFResourceManager):
    """pdfminer's store of a file's fonts, which keeps each one's dictionary and names its codes.

    pdfminer takes every font of a page from its store, whatever frame the page is built in and
    whatever form draws the text, so a name given here reaches each glyph.
    """

    def __init__(self, names: Sequence[GlyphNames]) -> None:
        super().__init__()
        self.held: dict[PDFFont, Mapping[Any, Any]] = {}
        self._names = {each.font: dict(each.names) for each in names}

    def get_font(self, objid: object, spec: Mapping[str, object]) -> PDFFont:
        """Return pdfminer's font, a coded one with no map holding its names.

        A code that pdfminer gives a text without them, from the ``cmap`` of the font's program,
        keeps that text.
        """
        font = super().get_font(objid, spec)
        if font in self.held and self.held[font] is spec:
            return font
        self.held[font] = spec
        names = self._names.get(_font_name(spec))
        if names and "ToUnicode" not in spec and _is_coded(spec) and isinstance(font, PDFCIDFont):
            named = UnicodeMap()
            named.cid2unichr = {**names, **(font.unicode_map or UnicodeMap()).cid2unichr}
            font.unicode_map = named
        return font


class _Codes(PDFTextDevice):
    """A pdfminer device that draws nothing and keeps the pages on which each font prints a code."""

    def __init__(self, fonts: _Fonts) -> None:
        super().__init__(fonts)
        self.page = 0
        self.printed: dict[PDFFont, dict[int, set[int]]] = defaultdict(lambda: defaultdict(set))

    def render_char(
        self,
        matrix: Any,
        font: PDFFont,
        fontsize: float,
        scaling: float,
        rise: float,
        cid: int,
        ncs: Any,
        graphicstate: Any,
    ) -> float:
        """Keep the code, and return no advance, since no glyph's place is read."""
        self.printed[font][cid].add(self.page)
        return 0.0


def _coded_fonts(fonts: _Fonts, codes: _Codes) -> tuple[CodedFont, ...]:
    """Return what `PdfPlumberReader.fonts` lists, once the device has read every page."""
    found: list[CodedFont] = []
    for font, spec in fonts.held.items():
        printed = tuple(
            (code, tuple(sorted(on))) for code, on in sorted(codes.printed[font].items())
        )
        if _is_coded(spec) and isinstance(font, PDFCIDFont):
            program = stream_value(_descriptor(spec)["FontFile2"]).get_data()
            held = font.unicode_map if "ToUnicode" in spec else None
            names = None if held is None else tuple(sorted(held.cid2unichr.items()))
            found.append(CodedFont(_font_name(spec), program, names, printed))
        elif nameless := tuple((code, on) for code, on in printed if _is_nameless(font, code)):
            found.append(CodedFont(_font_name(spec), b"", None, nameless))
    return tuple(found)


def _descendant(spec: Mapping[Any, Any]) -> Mapping[Any, Any]:
    """Return the one font that a Type0 font draws its glyphs from."""
    return dict_value(list_value(spec["DescendantFonts"])[0])


def _descriptor(spec: Mapping[Any, Any]) -> Mapping[Any, Any]:
    return dict_value(_descendant(spec).get("FontDescriptor", {}))


def _is_coded(spec: Mapping[Any, Any]) -> bool:
    """Return whether a font's codes are the glyph numbers of an embedded TrueType program."""
    if literal_name(spec.get("Subtype")) != "Type0":
        return False
    if literal_name(resolve1(spec.get("Encoding"))) != "Identity-H":
        return False
    glyphs = literal_name(resolve1(_descendant(spec).get("CIDToGIDMap")))
    return glyphs == "Identity" and "FontFile2" in _descriptor(spec)


def _is_nameless(font: PDFFont, code: int) -> bool:
    try:
        font.to_unichr(code)
    except PDFUnicodeNotDefined:
        return True
    return False


def _font_name(spec: Mapping[Any, Any]) -> str:
    return literal_name(resolve1(spec.get("BaseFont")))


def _own(pdf: bytes, names: Sequence[GlyphNames]) -> Sequence[GlyphNames]:
    """Return `names`, or raise ValueError when one of them names another file than `pdf`."""
    if names:
        sha = digest_of(pdf).hexdigest()
        if other := [each for each in names if each.doc_sha256 != sha]:
            raise ValueError(f"{other[0].id} names the glyphs of {other[0].doc_sha256}, not {sha}")
    return names


def _pages(
    pdf: bytes, wanted: frozenset[int], names: Sequence[GlyphNames] = ()
) -> Iterator[PlumberPage]:
    """Yield pdfplumber's page for each page in `wanted`, or for every page when it is empty.

    It stops after the last page in `wanted` and passes over a page the file lacks, which the
    caller reports. It builds pdfplumber's page only for a page in `wanted`, so a box that
    pdfplumber alone reads, such as an art box, can stop the walk only on such a page. The page
    keeps the file's store of fonts, so its glyphs take their `names` in each frame it is built in.
    """
    document = _guarded("the file", partial(pdfplumber.open, BytesIO(pdf)))
    if names:
        document.rsrcmgr = _Fonts(names)
    objects = PDFPage.create_pages(document.doc)
    last = max(wanted, default=0)
    for number in count(1):
        built = _guarded(f"page {number}", partial(next, objects, None))
        if built is None:
            return
        if not wanted or number in wanted:
            yield _guarded(
                f"page {number}", partial(PlumberPage, document, built, page_number=number)
            )
        if number == last:
            return


def _page_at(pdf: bytes, number: int, names: Sequence[GlyphNames] = ()) -> PlumberPage:
    page = next(_pages(pdf, frozenset((number,)), names), None)
    if page is None:
        raise EffectError(f"the file has no page {number}")
    return page


def _frame(page: PlumberPage, turn: Turn) -> int:
    """Return the rotation that sets the page upright, its upright frame.

    pdfminer gives each glyph's matrix in the frame of the page as shown. A glyph drawn a
    quarter turn has a matrix ``(a, b, c, d)`` whose ``b`` and ``c`` outweigh ``a`` and ``d``
    and differ in sign. It runs up the page when ``b`` is above 0, as every glyph but two of the
    sideways P-1 pages does with ``(0, 1, -1, 0)``, and down the page when ``b`` is below 0.
    When more than half of the page's glyphs run one of those ways, the frame is a quarter turn
    on from ``/Rotate``, clockwise for glyphs that run up and counterclockwise for glyphs that
    run down (step 7 plan, fact 7). Any other page with glyphs keeps its ``/Rotate``. A page
    with no glyph, such as a scan, has nothing to read its frame from, so its frame is its
    ``/Rotate`` turned on by `turn`, which a person read from the drawn page (fact 18). A
    `turn` other than `Turn.NONE` on a page with glyphs raises ValueError, since the glyphs
    give the frame and the turn would go unread.

    pdfplumber gives the number the page's ``/Rotate`` holds, while pdfminer lays the page out
    by that number read as an integer, and as 0 when it is not one. So a rotation that is not
    an `int`, such as ``90.0``, would put the words in another frame than the page's width and
    height, and it raises ValueError.
    """
    if not isinstance(page.rotation, int):
        raise ValueError(f"the page's rotation {page.rotation!r} is not an integer")
    if not page.chars:
        return (page.rotation + turn) % 360
    if turn is not Turn.NONE:
        raise ValueError(
            f"a turn of {turn} on a page whose {len(page.chars)} glyphs give its frame"
        )
    turns = Counter(each for char in page.chars if (each := _turn(char["matrix"])))
    glyphs = next((each for each, count in turns.items() if 2 * count > len(page.chars)), 0)
    return (page.rotation + glyphs) % 360


def _turn(matrix: tuple[float, ...]) -> int:
    """Return the clockwise turn that sets a glyph upright when it is drawn a quarter turn, or 0."""
    a, b, c, d = matrix[:4]
    if abs(b) > abs(a) and abs(c) > abs(d) and b * c < 0:
        return 90 if b > 0 else 270
    return 0


def _upright(page: PlumberPage, turn: Turn) -> PlumberPage:
    """Return pdfplumber's page in its upright frame.

    A page whose frame is not its ``/Rotate`` is built again from pdfminer's page with
    ``/Rotate`` set to the frame, which both pdfplumber and pdfminer read, so the words, the
    rules, the width and the height all come in that frame.
    """
    frame = _frame(page, turn)
    if frame == page.rotation:
        return page
    built = page.page_obj
    turned = PDFPage(built.doc, built.pageid, {**built.attrs, "Rotate": frame}, built.label)
    return PlumberPage(page.pdf, turned, page_number=page.page_number)


def _page(page: PlumberPage, sha256: Sha256, source: WordSource) -> Page:
    """Build the kit's page from pdfplumber's, in its upright frame.

    Each value has the type the kit declares. pdfplumber gives a whole-number width or height,
    such as 792, as an `int`, and the page holds it as a `float`.
    """
    page = _upright(page, Turn.NONE)
    number = page.page_number
    words = tuple(
        Word(
            ref=WordRef(sha256, number, index),
            text=word["text"],
            box=_box(word),
            bold=_BOLD.search(word["fontname"]) is not None,
            size=float(median(char["size"] for char in word["chars"])),
            confidence=None,
        )
        for index, word in enumerate(page.extract_words(**OPTIONS, return_chars=True))
    )
    rules = tuple(
        rule for shape in (*page.lines, *page.rects) if (rule := _rule(_box(shape))) is not None
    )
    return Page(
        sha256, number, float(page.width), float(page.height), page.rotation, source, words, rules
    )


def _box(shape: dict[str, Any]) -> Box:
    return Box(float(shape["x0"]), float(shape["top"]), float(shape["x1"]), float(shape["bottom"]))


def _rule(box: Box) -> Rule | None:
    """Return the rule that a drawn line or rect with this box makes, or None when it makes none.

    A shape at most `_THICKEST` points across and at least `_SHORTEST` long is a rule, as in the
    old `rule_from_box`. Thicker is shading and shorter is a tick. The rule lies on the shape's
    centerline: an upright one is a box of no width at its middle x, so the kit reads it as
    vertical whatever the stroke's width, and a level one a box of no height at its middle y.
    A line object takes the same test as a rect, as in the old code, so a slanted line makes a
    rule only when its box is that thin one way and that long the other.
    """
    width, height = box.x1 - box.x0, box.bottom - box.top
    if width <= _THICKEST and height >= _SHORTEST:
        middle = (box.x0 + box.x1) / 2
        return Rule(Box(middle, box.top, middle, box.bottom))
    if height <= _THICKEST and width >= _SHORTEST:
        middle = (box.top + box.bottom) / 2
        return Rule(Box(box.x0, middle, box.x1, middle))
    return None


def _drawn(page: PlumberPage, dpi: int, turn: Turn) -> Rendered:
    """Draw the page in its upright frame, with its size and rotation in that frame.

    pdfium draws the page by the ``/Rotate`` of the file's bytes. ``/Rotate`` counts clockwise
    and PIL's `rotate` counterclockwise, so the image turns by the page's rotation less its
    frame.
    """
    upright = _upright(page, turn)
    shown = page.to_image(resolution=dpi)
    shown.original = shown.original.rotate(page.rotation - upright.rotation, expand=True)
    image = BytesIO()
    shown.reset().save(image, format="PNG", quantize=False)
    width, height = float(upright.width), float(upright.height)
    return Rendered(image.getvalue(), width, height, upright.rotation)


def _guarded[T](what: str, read: Callable[[], T]) -> T:
    """Run `read`, and turn any error it raises into EffectError, chained, naming `what`."""
    try:
        return read()
    except Exception as error:
        raise EffectError(f"pdfplumber cannot read {what}: {error!r}") from error

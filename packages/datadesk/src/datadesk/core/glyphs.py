"""Name the glyphs of a font that does not say which characters it draws.

A Type0 font with the encoding ``Identity-H`` and no ``ToUnicode`` map gives each glyph by its
number in the font's TrueType program, a code, and nothing in the file says which character the
glyph draws. Eight fonts of the report of September 30, 2026 are of this kind (QPOS-Q38).
`propose_names` takes the name of a code from a like file, another archived report of the City whose
own font draws the same glyph under the same code and has a map that names it. It reads no
vocabulary, no sum and no offset, so each name is one that the publisher gave the same drawing
(``docs/plans/fy2027-q1.md``, "The names").

The programs come from files that this repo did not write. A program or a glyph that cannot be read
whole gives no name, and nothing raises.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
from json import dumps
from re import compile

from checkedtables.refs import Sha256
from datadesk.core.records import GlyphNames

_TAG = compile(r"^[A-Z]{6}\+")
_NOT_A_WORD = compile(r"[^0-9A-Za-z]+")
_TABLES = (b"head", b"maxp", b"loca", b"glyf", b"hhea", b"hmtx")
_REASON = (
    "The file gives this font no map from its codes to characters. Each name is the text that the "
    "maps of the like files give the same code, in fonts of the same name whose programs hold the "
    "same glyph there (QPOS-Q38; docs/plans/fy2027-q1.md, The names)."
)


@dataclass(frozen=True, slots=True)
class CodedFont:
    """One font whose codes are glyph numbers of its own TrueType program, or that needs names.

    Attributes
    ----------
    name : str
        The font's name as the file writes it, subset tag included, such as "BBBPJE+Arial-BoldMT".
    program : bytes
        The embedded TrueType program. Empty for a font of any other form, which takes no name and
        gives none.
    names : tuple[tuple[int, str], ...] or None
        Each code of the font's ``ToUnicode`` map with its text, or None when it has no map.
    printed : tuple[tuple[int, tuple[int, ...]], ...]
        Each code that a page prints, ascending, with its 1-based pages. Of a font of another form,
        the codes that the reader cannot name.
    """

    name: str
    program: bytes
    names: tuple[tuple[int, str], ...] | None
    printed: tuple[tuple[int, tuple[int, ...]], ...]


class WhyUnnamed(StrEnum):
    """Why the rule gives a printed code no name.

    Attributes
    ----------
    NO_LIKE_GLYPH
        No font of a like file has the font's name and names the same glyph under the code. So it
        is for a font with no readable program, for one whose tagged name another font of the file
        has too, with another program or map, and for a code that the font's own map lacks, since
        a font with a map takes no name.
    NAMED_APART
        Two such fonts give the code different texts.
    """

    NO_LIKE_GLYPH = "no_like_glyph"
    NAMED_APART = "named_apart"


@dataclass(frozen=True, slots=True)
class Unnamed:
    """A printed code that has no name, neither in its font's map nor from `propose_names`."""

    font: str
    code: int
    pages: tuple[int, ...]
    why: WhyUnnamed


class _Unreadable(Exception):
    """A program ends before what a table of it points to, or a glyph is part of itself."""


@dataclass(frozen=True, slots=True)
class _Program:
    """The tables of one TrueType program that say what each glyph draws and how far it advances."""

    loca: bytes
    glyf: bytes
    hmtx: bytes
    offset_size: int
    glyphs: int
    advances: int


def propose_names(
    doc_sha256: Sha256, fonts: Sequence[CodedFont], like: Mapping[Sha256, Sequence[CodedFont]]
) -> tuple[tuple[GlyphNames, ...], tuple[Unnamed, ...]]:
    """Return the names that like files give the codes of a file's fonts with no map.

    A code takes a text when a font of a like file has the font's name, less the subset tag, and a
    map that gives the code that text, when the glyph of that number is the same in both programs,
    and when no other such font gives the code another text. A glyph is the same when its ``glyf``
    record and its advance width are, and the record of each of its parts, however deep. A record of
    no bytes, such as a space's, is compared like any other.

    Parameters
    ----------
    doc_sha256 : Sha256
        The file whose fonts need names.
    fonts : Sequence[CodedFont]
        Every font of the file that its reader lists, those with a map too.
    like : Mapping[Sha256, Sequence[CodedFont]]
        The fonts of each like file, by the file's sha256.

    Returns
    -------
    tuple[tuple[GlyphNames, ...], tuple[Unnamed, ...]]
        One record for each font that takes a name, by the font's name, each with an id of its own,
        and each code that a page prints and that neither its font's map nor a record names, by
        font and code. A record also names a code that no page prints, when the rule gives it a
        name.
    """
    lenders = [
        (_base(font.name), _program(font.program), font.names or ())
        for each in like.values()
        for font in each
    ]
    records: list[GlyphNames] = []
    unnamed: list[Unnamed] = []
    for name in sorted({font.name for font in fonts}):
        same = [font for font in fonts if font.name == name]
        texts: dict[int, set[str]] = {}
        if same[0].names is None and len({(font.program, font.names) for font in same}) == 1:
            program = _program(same[0].program)
            for base, lender, names in lenders:
                for code, text in names if base == _base(name) else ():
                    if text and "(cid:" not in text and _same_glyph(program, lender, code):
                        texts.setdefault(code, set()).add(text)
        given = tuple(
            (code, text) for code, held in sorted(texts.items()) if len(held) == 1 for text in held
        )
        if given:
            id = f"glyphs_{doc_sha256[:8]}_{_NOT_A_WORD.sub('_', name).lower()}"
            while id in {record.id for record in records}:
                id += "_2"
            records.append(GlyphNames(id, doc_sha256, name, tuple(like), given, _REASON))
        printed = {
            (code, on)
            for font in same
            for code, on in font.printed
            if code not in dict(font.names or ())
        }
        for code in sorted({code for code, _ in printed} - {code for code, _ in given}):
            pages = {page for each, on in printed if each == code for page in on}
            why = WhyUnnamed.NAMED_APART if code in texts else WhyUnnamed.NO_LIKE_GLYPH
            unnamed.append(Unnamed(name, code, tuple(sorted(pages)), why))
    return tuple(records), tuple(unnamed)


def named_tool(tool: str, names: Sequence[GlyphNames]) -> str:
    """Return the tool string of words that `tool` read through a file's names.

    It is `tool` itself for a file with no names, so such a file keeps its word keys. Otherwise it
    adds the sha256 of each font with its codes and texts, whatever the order of the records, so
    words read through other names, or through none, never share a key with these.
    """
    if not names:
        return tool
    held = dumps(sorted((each.font, each.names) for each in names), separators=(",", ":"))
    return f"{tool};glyph_names={sha256(held.encode('utf-8')).hexdigest()}"


def _base(name: str) -> str:
    """Return a font's name less its subset tag, six capitals and a plus sign at its start."""
    return _TAG.sub("", name)


def _same_glyph(ours: _Program | None, theirs: _Program | None, code: int) -> bool:
    """Return whether two programs draw one glyph at `code`, which neither does when unreadable."""
    if ours is None or theirs is None:
        return False
    try:
        return _drawing(ours, code) == _drawing(theirs, code)
    except _Unreadable:
        return False


def _drawing(program: _Program, code: int) -> tuple[int, dict[int, bytes]]:
    """Return a glyph's advance width, and its ``glyf`` record and that of each of its parts.

    Each part is read once, so a composite whose parts share their parts takes no longer than its
    records are long. A composite that is a part of itself raises `_Unreadable`.
    """
    if code >= program.glyphs:
        raise _Unreadable
    advance = _number(program.hmtx, 4 * min(code, program.advances - 1), 2)
    records: dict[int, bytes] = {}
    above: set[int] = set()
    waiting = [(code, False)]
    while waiting:
        glyph, done = waiting.pop()
        if done:
            above.remove(glyph)
        elif glyph in above:
            raise _Unreadable
        elif glyph not in records:
            records[glyph] = _record(program, glyph)
            above.add(glyph)
            waiting.append((glyph, True))
            waiting += ((part, False) for part in _parts(records[glyph]))
    return advance, records


def _record(program: _Program, glyph: int) -> bytes:
    """Return a glyph's bytes in ``glyf``, between two offsets of ``loca``. A space has none."""
    size = program.offset_size
    first, last = (_number(program.loca, size * at, size) for at in (glyph, glyph + 1))
    unit = 2 if size == 2 else 1
    return _bytes(program.glyf, unit * first, unit * (last - first))


def _parts(record: bytes) -> tuple[int, ...]:
    """Return the glyphs that a composite glyph is built from, and none for any other glyph.

    A composite's count of contours is below 0. After its ten-byte header each part gives its
    flags, its glyph, its offset and its scale, and a flag says whether another part follows.
    """
    if not record or _number(record, 0, 2) < 0x8000:
        return ()
    found: list[int] = []
    at, more = 10, True
    while more:
        flags = _number(record, at, 2)
        scale = 2 if flags & 0x08 else 4 if flags & 0x40 else 8 if flags & 0x80 else 0
        part = _bytes(record, at, 4 + (4 if flags & 0x01 else 2) + scale)
        found.append(_number(part, 2, 2))
        at += len(part)
        more = bool(flags & 0x20)
    return tuple(found)


def _program(data: bytes) -> _Program | None:
    """Return the tables of a TrueType program, or None when it lacks one or ends inside one."""
    try:
        held: dict[bytes, bytes] = {}
        for number in range(_number(data, 4, 2)):
            entry = _bytes(data, 12 + 16 * number, 16)
            if entry[:4] in _TABLES:
                held[entry[:4]] = _bytes(data, _number(entry, 8, 4), _number(entry, 12, 4))
        if len(held) != len(_TABLES):
            return None
        head, maxp, loca, glyf, hhea, hmtx = (held[tag] for tag in _TABLES)
        size = {0: 2, 1: 4}.get(_number(head, 50, 2))
        if size is None:
            return None
        return _Program(loca, glyf, hmtx, size, _number(maxp, 4, 2), _number(hhea, 34, 2))
    except _Unreadable:
        return None


def _number(data: bytes, at: int, size: int) -> int:
    return int.from_bytes(_bytes(data, at, size), "big")


def _bytes(data: bytes, at: int, size: int) -> bytes:
    """Return `size` bytes from `at`, or raise `_Unreadable` when `data` does not hold them all."""
    if at < 0 or size < 0 or at + size > len(data):
        raise _Unreadable
    return data[at : at + size]

from collections.abc import Mapping
from dataclasses import dataclass
from io import BytesIO

from packages.datadesk.tests.fixtures.truetype import composite, outline, truetype
from PIL import Image

FONTS = {
    "/F1": "3 0 R",
    "/F2": "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
}


@dataclass(frozen=True)
class Embedded:
    name: str
    program: bytes
    to_unicode: Mapping[int, str] | None = None
    encoding: str = "/Identity-H"
    glyphs: str = "/Identity"

    def objects(self, first: int) -> list[bytes]:
        mapped = "" if self.to_unicode is None else f" /ToUnicode {first + 4} 0 R"
        dictionaries = (
            f"<< /Type /Font /Subtype /Type0 /BaseFont /{self.name} /Encoding {self.encoding} "
            f"/DescendantFonts [{first + 1} 0 R]{mapped} >>",
            f"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /{self.name} /DW 500 "
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
            f"/CIDToGIDMap {self.glyphs} /FontDescriptor {first + 2} 0 R >>",
            f"<< /Type /FontDescriptor /FontName /{self.name} /Flags 4 /Ascent 900 /Descent -200 "
            f"/FontBBox [0 -200 1000 900] /FontFile2 {first + 3} 0 R >>",
        )
        texts = "".join(
            f"<{code:04x}> <{text.encode('utf-16-be').hex()}> "
            for code, text in (self.to_unicode or {}).items()
        )
        count = len(self.to_unicode or {})
        cmap = (
            "begincmap /CMapType 2 def 1 begincodespacerange <0000> <ffff> endcodespacerange "
            f"{count} beginbfchar {texts}endbfchar endcmap"
        )
        return [*(each.encode() for each in dictionaries), stream(self.program), stream(cmap)]


def stream(data: bytes | str, entries: str = "") -> bytes:
    content = data.encode() if isinstance(data, str) else data
    return b"<< %s/Length %d >>\nstream\n%s\nendstream" % (
        entries.encode(),
        len(content),
        content,
    )


def drawn_pdf(
    *contents: str,
    entries: Mapping[int, str] | None = None,
    embedded: Mapping[str, Embedded] | None = None,
    forms: Mapping[str, str] | None = None,
) -> bytes:
    coded = embedded or {}
    starts = {name: 4 + 2 * len(contents) + 5 * number for number, name in enumerate(coded)}
    named = FONTS | {name: f"{first} 0 R" for name, first in starts.items()}
    after = 4 + 2 * len(contents) + 5 * len(coded)
    drawn = {name: f"{after + number} 0 R" for number, name in enumerate(forms or {})}

    def resources(text: str) -> str:
        fonts, shown = (
            " ".join(f"{name} {at}" for name, at in held.items() if f"{name} " in text)
            for held in (named, drawn)
        )
        return f"/Font << {fonts} >>{f' /XObject << {shown} >>' if shown else ''}"

    kids = " ".join(f"{4 + 2 * number} 0 R" for number in range(len(contents)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{kids}] /Count {len(contents)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    for number, text in enumerate(contents):
        entry = (entries or {}).get(number + 1)
        objects += [
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"{'' if entry is None else f'{entry} '}"
                f"/Resources << {resources(text)} >> /Contents {5 + 2 * number} 0 R >>"
            ).encode(),
            stream(text),
        ]
    for name, font in coded.items():
        objects += font.objects(starts[name])
    for text in (forms or {}).values():
        form = (
            f"/Type /XObject /Subtype /Form /BBox [0 0 612 792] /Resources << {resources(text)} >> "
        )
        objects.append(stream(text, form))
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    pdf += b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1,
        xref,
    )
    return bytes(pdf)


def text_pdf(*pages: str, entries: Mapping[int, str] | None = None) -> bytes:
    return drawn_pdf(
        *(f"BT /F1 12 Tf 72 720 Td ({words}) Tj ET" for words in pages), entries=entries
    )


GLYPHS = (
    (b"", 250),
    (outline(b"one"), 500),
    (outline(b"two"), 500),
    (outline(b"dash"), 300),
    (composite(1, 2), 700),
)
NAMES = {0: " ", 1: "1", 2: "2", 3: "-", 4: "ffi"}
CODED = Embedded("BBBPJE+Arial-BoldMT", truetype(GLYPHS))
MAPPED = Embedded("AAAAAB+Arial-BoldMT", truetype(GLYPHS), NAMES)


def codes(*glyphs: int) -> str:
    return f"<{''.join(f'{code:04x}' for code in glyphs)}>"


def names_toml(sha: str) -> str:
    names = "".join(f'{code} = "{text}"\n' for code, text in NAMES.items())
    return (
        f'[[glyph_names]]\nid = "names"\ndoc_sha256 = "{sha}"\nfont = "{CODED.name}"\n'
        f'like = ["{"1" * 64}"]\nreason = "no map"\n\n[glyph_names.names]\n{names}'
    )


def image_pdf() -> bytes:
    page = BytesIO()
    Image.new("RGB", (612, 792), "white").save(page, "PDF")
    return page.getvalue()


STYLED = "BT /F2 12 Tf 72 720 Td (Total) Tj ET BT /F1 9 Tf 200 720 Td (1,234) Tj ET"

RULES = " ".join(
    (
        "100 400 m 300 400 l S",
        "100 300 m 100 350 l S",
        "72 700 400 0.72 re f",
        "72 600 400 0.72 re f",
        "72 600 0.72 100.72 re f",
        "471 600 1.44 100.72 re f",
    )
)

NOT_RULES = "100 100 m 200 200 l S 72 500 400 4 re f 72 450 2 5 re f"

SIDEWAYS = "BT /F1 12 Tf 0 1 -1 0 300 72 Tm (TABLE P-1) Tj ET 400 100 200 1.44 re f"

SIDEWAYS_DOWN = "BT /F1 12 Tf 0 -1 1 0 300 720 Tm (TABLE P-1) Tj ET 100 400 200 1.44 re f"

UPRIGHT = "BT /F1 12 Tf 72 720 Td (TABLE P-1) Tj ET 100 400 200 1.44 re f"


def mixed(upright: str, up: str, down: str) -> str:
    return " ".join(
        (
            f"BT /F1 12 Tf 72 720 Td ({upright}) Tj ET",
            f"BT /F1 12 Tf 0 1 -1 0 500 72 Tm ({up}) Tj ET",
            f"BT /F1 12 Tf 0 -1 1 0 560 720 Tm ({down}) Tj ET",
        )
    )

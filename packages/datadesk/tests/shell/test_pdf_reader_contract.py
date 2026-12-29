from dataclasses import astuple, replace
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
from math import ceil

import pytest
from packages.datadesk.tests.fixtures.truetype import outline, truetype
from packages.datadesk.tests.shell.pdfs import (
    CODED,
    GLYPHS,
    MAPPED,
    NAMES,
    NOT_RULES,
    RULES,
    SIDEWAYS,
    SIDEWAYS_DOWN,
    STYLED,
    UPRIGHT,
    Embedded,
    codes,
    drawn_pdf,
    image_pdf,
    mixed,
    text_pdf,
)
from PIL import Image

from checkedtables.kinds import SourceKind
from checkedtables.refs import Sha256, WordRef
from checkedtables.words import WordSource
from datadesk.core.glyphs import CodedFont, named_tool
from datadesk.core.records import GlyphNames, Turn
from datadesk.shell.adapters import pdf_pdfplumber
from datadesk.shell.adapters.pdf_pdfplumber import PdfPlumberReader
from datadesk.shell.ports import EffectError

COVER = "FOR THE PERIOD ENDING SEPTEMBER 30, 2021"
SECOND_PAGE = "TABLE P-1 FULL-TIME POSITIONS"
SHA = Sha256("7c4a8d09ca3762af61e59520943dc26494f8941b7c4a8d09ca3762af61e59520")
READER = PdfPlumberReader()
TURNED = {1: "/Rotate 90"}
TURNED_BACK = {1: "/Rotate 270"}
SIDEWAYS_PAGES = [
    pytest.param(drawn_pdf(SIDEWAYS), drawn_pdf(SIDEWAYS, entries=TURNED), 90, id="up_on_0"),
    pytest.param(
        drawn_pdf(UPRIGHT, entries=TURNED_BACK), drawn_pdf(UPRIGHT), 0, id="up_on_rotate_270"
    ),
    pytest.param(
        drawn_pdf(SIDEWAYS_DOWN),
        drawn_pdf(SIDEWAYS_DOWN, entries=TURNED_BACK),
        270,
        id="down_on_0",
    ),
]


def test_page1_text_holds_the_words_of_page_1_alone() -> None:
    text = READER.page1_text(text_pdf(COVER, SECOND_PAGE))
    assert COVER in text
    assert SECOND_PAGE not in text


@pytest.mark.parametrize(
    "box",
    [
        pytest.param("/ArtBox [0 0]", id="a_box_with_two_numbers"),
        pytest.param("/ArtBox [0 0 612 /Wide]", id="a_box_with_a_name"),
        pytest.param("/CropBox 42", id="a_crop_box_that_is_one_number"),
    ],
)
def test_page1_text_reads_page_1_when_a_later_page_has_a_broken_box(box: str) -> None:
    text = READER.page1_text(text_pdf(COVER, SECOND_PAGE, entries={2: box}))
    assert COVER in text


def test_page1_text_of_an_image_page_is_empty() -> None:
    assert READER.page1_text(image_pdf()) == ""


@pytest.mark.parametrize(
    "pdf",
    [
        pytest.param(b"<html>Request blocked</html>", id="bytes_that_are_not_a_pdf"),
        pytest.param(text_pdf(), id="a_pdf_with_no_page"),
        pytest.param(
            text_pdf(COVER, entries={1: "/ArtBox [0 0 612 /Wide]"}),
            id="a_page_1_with_a_box_with_a_name",
        ),
        pytest.param(
            text_pdf(COVER, entries={1: "/ArtBox 42"}), id="a_page_1_with_a_box_that_is_one_number"
        ),
    ],
)
def test_page1_text_of_a_file_pdfplumber_cannot_read_is_an_effect_error(pdf: bytes) -> None:
    with pytest.raises(EffectError):
        READER.page1_text(pdf)


def test_a_text_layer_gives_each_words_text_box_style_and_size() -> None:
    page = READER.words(drawn_pdf(STYLED), SHA, (1,)).page(1)
    assert [(w.ref, w.text, w.bold, w.size, w.confidence) for w in page.words] == [
        (WordRef(SHA, 1, 0), "Total", True, 12.0, None),
        (WordRef(SHA, 1, 1), "1,234", False, 9.0, None),
    ]
    assert [astuple(w.box) for w in page.words] == [
        pytest.approx((72, 62.484, 100.668, 74.484)),
        pytest.approx((200, 64.863, 222.518, 73.863)),
    ]
    assert (page.doc_sha256, page.number, page.width, page.height, page.rotation) == (
        SHA,
        1,
        612,
        792,
        0,
    )
    assert page.source == WordSource(SourceKind.TEXT_LAYER, READER.tool())


def test_words_come_in_drawing_order_and_part_at_a_gap_of_two_and_a_half_points() -> None:
    pdf = drawn_pdf(
        "BT /F1 12 Tf 72 300 Td (LAST) Tj ET "
        "BT /F1 12 Tf 72 720 Td (12) Tj ET "
        "BT /F1 12 Tf 87.844 720 Td (34) Tj ET"
    )
    assert [w.text for w in READER.words(pdf, SHA, ()).page(1).words] == ["LAST", "12", "34"]


def test_a_words_size_is_the_median_size_of_its_glyphs() -> None:
    pdf = drawn_pdf("BT /F1 12 Tf 72 720 Td (AB) Tj /F1 11 Tf (C) Tj ET")
    assert [(w.text, w.size) for w in READER.words(pdf, SHA, ()).page(1).words] == [("ABC", 12.0)]


def test_every_value_has_the_type_the_kit_declares() -> None:
    pdf = drawn_pdf(f"{STYLED} {RULES}", SIDEWAYS, SIDEWAYS, entries={2: "/Rotate 90"})
    pages = READER.words(pdf, SHA, ()).pages
    assert len(pages) == 3
    for page in pages:
        assert (type(page.number), type(page.rotation)) == (int, int)
        assert (type(page.width), type(page.height)) == (float, float)
        assert page.words
        assert page.rules
        for word in page.words:
            assert (type(word.ref.index), type(word.size)) == (int, float)
            assert {type(value) for value in astuple(word.box)} == {float}
        assert {type(value) for rule in page.rules for value in astuple(rule.box)} == {float}


def test_a_page_turned_by_rotate_90_reads_upright() -> None:
    page = READER.words(drawn_pdf(SIDEWAYS, entries=TURNED), SHA, ()).page(1)
    assert (page.width, page.height, page.rotation) == (792, 612, 90)
    assert [(w.text, astuple(w.box)) for w in page.words] == [
        ("TABLE", pytest.approx((72, 290.484, 110.016, 302.484))),
        ("P-1", pytest.approx((113.352, 290.484, 132.024, 302.484))),
    ]
    assert [astuple(rule.box) for rule in page.rules] == [pytest.approx((100.72, 400, 100.72, 600))]


@pytest.mark.parametrize(("pdf", "twin", "rotation"), SIDEWAYS_PAGES)
def test_a_page_whose_glyphs_run_sideways_reads_as_the_rotate_that_sets_them_upright(
    pdf: bytes, twin: bytes, rotation: int
) -> None:
    page = READER.words(pdf, SHA, ()).page(1)
    assert ([w.text for w in page.words], page.rotation) == (["TABLE", "P-1"], rotation)
    assert READER.words(pdf, SHA, ()) == READER.words(twin, SHA, ())


@pytest.mark.parametrize(("up", "down"), [("", "36"), ("36", "")])
def test_a_page_with_two_turned_glyphs_reads_as_it_is_shown(up: str, down: str) -> None:
    page = READER.words(drawn_pdf(mixed("TABLE P-1 QUARTERLY", up, down)), SHA, ()).page(1)
    assert (page.width, page.height, page.rotation) == (612, 792, 0)
    assert [w.text for w in page.words[:3]] == ["TABLE", "P-1", "QUARTERLY"]


@pytest.mark.parametrize(
    ("upright", "up", "down", "rotation"),
    [
        pytest.param("AB", "CD", "", 0, id="half_run_up"),
        pytest.param("AB", "CDE", "", 90, id="more_than_half_run_up"),
        pytest.param("AB", "", "CDE", 270, id="more_than_half_run_down"),
        pytest.param("", "ABC", "DEF", 0, id="half_up_and_half_down"),
    ],
)
def test_a_page_turns_only_when_more_than_half_its_glyphs_run_one_way_sideways(
    upright: str, up: str, down: str, rotation: int
) -> None:
    assert READER.words(drawn_pdf(mixed(upright, up, down)), SHA, ()).page(1).rotation == rotation


@pytest.mark.parametrize(("entries", "rotation"), [(None, 0), (TURNED, 90), (TURNED_BACK, 270)])
def test_a_page_with_no_glyph_keeps_its_rotate(
    entries: dict[int, str] | None, rotation: int
) -> None:
    page = READER.words(drawn_pdf(RULES, entries=entries), SHA, ()).page(1)
    assert (page.words, page.rotation) == ((), rotation)


def test_no_pages_asked_for_means_every_page() -> None:
    document = READER.words(text_pdf("ONE", "TWO"), SHA, ())
    assert document.sha256 == SHA
    assert [(p.number, [w.text for w in p.words]) for p in document.pages] == [
        (1, ["ONE"]),
        (2, ["TWO"]),
    ]


@pytest.mark.parametrize("pages", [(1, 3), (3, 1)])
def test_a_subset_of_pages_comes_back_ascending(pages: tuple[int, ...]) -> None:
    document = READER.words(text_pdf("ONE", "TWO", "THREE"), SHA, pages)
    assert [(p.number, [w.text for w in p.words]) for p in document.pages] == [
        (1, ["ONE"]),
        (3, ["THREE"]),
    ]


def test_one_pdf_read_twice_gives_equal_documents() -> None:
    pdf = drawn_pdf(STYLED, RULES, SIDEWAYS, entries={3: "/Rotate 90"})
    assert READER.words(pdf, SHA, ()) == READER.words(pdf, SHA, ())


def test_line_objects_and_thin_rects_give_rules_on_their_centerlines() -> None:
    page = READER.words(drawn_pdf(RULES), SHA, ()).page(1)
    assert [astuple(rule.box) for rule in page.rules] == [
        pytest.approx((100, 392, 300, 392)),
        pytest.approx((100, 442, 100, 492)),
        pytest.approx((72, 91.64, 472, 91.64)),
        pytest.approx((72, 191.64, 472, 191.64)),
        pytest.approx((72.36, 91.28, 72.36, 192)),
        pytest.approx((471.72, 91.28, 471.72, 192)),
    ]


def test_a_thick_rect_a_short_one_and_a_slanted_line_give_no_rule() -> None:
    assert READER.words(drawn_pdf(NOT_RULES), SHA, ()).page(1).rules == ()


def test_a_font_code_comes_back_as_pdfminer_writes_it() -> None:
    page = READER.words(text_pdf(r"1\0012"), SHA, ()).page(1)
    assert [w.text for w in page.words] == ["1(cid:1)2"]


def test_a_broken_box_after_the_last_page_asked_for_does_not_stop_the_read() -> None:
    document = READER.words(text_pdf("WANTED", "BAD", entries={2: "/CropBox 42"}), SHA, (1,))
    assert [w.text for w in document.page(1).words] == ["WANTED"]


@pytest.mark.parametrize("box", ["/ArtBox [0 0]", "/ArtBox [0 0 612 /Wide]", "/ArtBox 42"])
def test_a_box_only_pdfplumber_reads_on_a_page_not_asked_for_does_not_stop_the_read(
    box: str,
) -> None:
    document = READER.words(text_pdf("ONE", "SKIPPED", "THREE", entries={2: box}), SHA, (1, 3))
    assert [p.number for p in document.pages] == [1, 3]


@pytest.mark.parametrize(
    ("pdf", "pages", "named"),
    [
        pytest.param(
            text_pdf("BAD", "WANTED", entries={1: "/CropBox 42"}),
            (2,),
            1,
            id="a_crop_box_that_is_one_number_before_the_page_asked_for",
        ),
        pytest.param(
            text_pdf("ONE", "BAD", entries={2: "/ArtBox [0 0 612 /Wide]"}),
            (2,),
            2,
            id="a_box_with_a_name_on_the_page_asked_for",
        ),
        pytest.param(
            text_pdf("ONE", entries={1: "/Rotate 90.0"}),
            (),
            1,
            id="a_rotation_that_is_not_an_integer",
        ),
        pytest.param(
            text_pdf("ONE", entries={1: "/Rotate /East"}),
            (),
            1,
            id="a_rotation_that_is_a_name",
        ),
    ],
)
def test_a_page_the_libraries_cannot_read_is_an_effect_error_that_names_it(
    pdf: bytes, pages: tuple[int, ...], named: int
) -> None:
    with pytest.raises(EffectError, match=rf"\bpage {named}\b") as raised:
        READER.words(pdf, SHA, pages)
    assert isinstance(raised.value.__cause__, Exception)


def test_a_page_the_file_lacks_is_an_effect_error_that_names_it() -> None:
    with pytest.raises(EffectError, match=r"\bpage 3\b"):
        READER.words(text_pdf("ONE", "TWO"), SHA, (1, 3))


def test_bytes_that_are_not_a_pdf_are_an_effect_error() -> None:
    with pytest.raises(EffectError) as raised:
        READER.words(b"<html>Request blocked</html>", SHA, ())
    assert isinstance(raised.value.__cause__, Exception)


def test_the_tool_string_names_both_libraries_the_adapter_number_and_each_option() -> None:
    assert READER.tool() == (
        f"pdfplumber=={version('pdfplumber')};pdfminer.six=={version('pdfminer.six')};words=2;"
        'x_tolerance=2;y_tolerance=2;use_text_flow=true;extra_attrs=["fontname"]'
    )


def test_the_tool_string_changes_with_the_adapter_number(monkeypatch: pytest.MonkeyPatch) -> None:
    first = READER.tool()
    monkeypatch.setattr(pdf_pdfplumber, "WORDS", 3)
    assert READER.tool() == first.replace(";words=2;", ";words=3;")


@pytest.mark.parametrize(
    ("pdf", "dpi", "size"),
    [
        pytest.param(text_pdf("TOTAL"), 144, (1224, 1584), id="upright"),
        pytest.param(drawn_pdf(SIDEWAYS, entries=TURNED), 72, (792, 612), id="turned"),
        pytest.param(drawn_pdf(SIDEWAYS), 72, (792, 612), id="up_on_0"),
        pytest.param(drawn_pdf(UPRIGHT, entries=TURNED_BACK), 144, (1224, 1584), id="up_on_270"),
        pytest.param(drawn_pdf(SIDEWAYS_DOWN), 72, (792, 612), id="down_on_0"),
    ],
)
def test_render_gives_the_page_at_the_dpi_with_ink_where_a_word_is(
    pdf: bytes, dpi: int, size: tuple[int, int]
) -> None:
    image = Image.open(BytesIO(READER.render(pdf, 1, dpi, Turn.NONE).png))
    assert (image.format, image.size) == ("PNG", size)
    scale = dpi / 72
    box = READER.words(pdf, SHA, ()).page(1).words[0].box
    gray = image.convert("L")
    word = (
        int(box.x0 * scale),
        int(box.top * scale),
        ceil(box.x1 * scale),
        ceil(box.bottom * scale),
    )
    assert gray.crop(word).getextrema() == (0, 255)
    assert gray.crop((0, 0, 40, 40)).getextrema() == (255, 255)


def outside_words(pdf: bytes) -> Image.Image:
    image = Image.open(BytesIO(READER.render(pdf, 1, 72, Turn.NONE).png)).convert("L")
    for word in READER.words(pdf, SHA, ()).page(1).words:
        box = word.box
        image.paste(255, (int(box.x0), int(box.top), ceil(box.x1), ceil(box.bottom)))
    return image


@pytest.mark.parametrize(("pdf", "twin", "rotation"), SIDEWAYS_PAGES)
def test_render_of_a_page_whose_glyphs_run_sideways_is_its_twins_outside_the_words(
    pdf: bytes, twin: bytes, rotation: int
) -> None:
    image, upright = outside_words(pdf), outside_words(twin)
    assert image.size == ((792, 612) if rotation % 180 else (612, 792))
    assert image.getextrema() == (0, 255)
    assert (image.size, image.tobytes()) == (upright.size, upright.tobytes())


@pytest.mark.parametrize(
    ("pdf", "page"),
    [
        pytest.param(text_pdf("ONE"), 2, id="a_page_the_file_lacks"),
        pytest.param(b"<html>Request blocked</html>", 1, id="bytes_that_are_not_a_pdf"),
        pytest.param(text_pdf("ONE", entries={1: "/CropBox 42"}), 1, id="a_broken_box"),
        pytest.param(
            text_pdf("ONE", entries={1: "/Rotate 90.0"}), 1, id="a_rotation_that_is_not_an_integer"
        ),
    ],
)
def test_render_of_a_page_it_cannot_read_is_an_effect_error(pdf: bytes, page: int) -> None:
    with pytest.raises(EffectError):
        READER.render(pdf, page, 72, Turn.NONE)


BOX = "100 700 50 50 re f"


@pytest.mark.parametrize(
    ("rotate", "turn"),
    [
        pytest.param(0, Turn.NONE, id="as_it_lies"),
        pytest.param(0, Turn.QUARTER, id="a_portrait_scan_on_its_side"),
        pytest.param(270, Turn.QUARTER, id="rotate_270_turned_back_upright_as_fy2011_q2"),
        pytest.param(90, Turn.HALF, id="rotate_90_turned_half"),
        pytest.param(0, Turn.THREE_QUARTERS, id="three_quarters"),
    ],
)
def test_render_of_a_page_with_no_glyph_turns_it_on_from_its_rotate(
    rotate: int, turn: Turn
) -> None:
    frame = (rotate + turn) % 360
    drawn = READER.render(drawn_pdf(BOX, entries={1: f"/Rotate {rotate}"}), 1, 72, turn)
    twin = READER.render(drawn_pdf(BOX, entries={1: f"/Rotate {frame}"}), 1, 72, Turn.NONE)
    size = (792.0, 612.0) if frame % 180 else (612.0, 792.0)
    assert (drawn.width, drawn.height, drawn.rotation) == (*size, frame)
    assert (twin.width, twin.height, twin.rotation) == (*size, frame)
    image, upright = Image.open(BytesIO(drawn.png)), Image.open(BytesIO(twin.png))
    assert image.size == tuple(int(edge) for edge in size)
    assert image.convert("L").getextrema() == (0, 255)
    assert image.tobytes() == upright.tobytes()


def test_render_refuses_a_turn_on_a_page_whose_glyphs_give_its_frame() -> None:
    assert READER.render(text_pdf("ONE"), 1, 72, Turn.NONE).rotation == 0
    with pytest.raises(EffectError, match="glyphs give its frame"):
        READER.render(text_pdf("ONE"), 1, 72, Turn.QUARTER)


LIKE = Sha256("1" * 64)
FONTS = {"/F3": CODED, "/F4": MAPPED}
NUMBER = codes(1, 2, 0, 4, 3)


def sha_of(pdf: bytes) -> Sha256:
    return Sha256(sha256(pdf).hexdigest())


def names_of(pdf: bytes, *lost: int, font: str = CODED.name) -> tuple[GlyphNames, ...]:
    held = tuple((code, text) for code, text in NAMES.items() if code not in lost)
    return (GlyphNames("names", sha_of(pdf), font, (LIKE,), held, "no map"),)


def show(font: str, text: str, y: int = 720) -> str:
    return f"BT {font} 12 Tf 72 {y} Td {text} Tj ET"


def test_a_named_code_comes_back_as_its_name() -> None:
    pdf = drawn_pdf(show("/F3", NUMBER), embedded=FONTS)
    twin = drawn_pdf(show("/F4", NUMBER), embedded=FONTS)
    names = names_of(pdf)
    page = READER.words(pdf, sha_of(pdf), (), names).page(1)
    assert [w.text for w in page.words] == ["12", "ffi-"]
    assert page.source == WordSource(SourceKind.TEXT_LAYER, named_tool(READER.tool(), names))
    mapped = READER.words(twin, sha_of(pdf), ()).page(1)
    assert page.words == mapped.words
    assert READER.page1_text(pdf, names) == READER.page1_text(twin) == "12 ffi-"


def test_a_code_with_no_name_comes_back_as_pdfminer_writes_it() -> None:
    pdf = drawn_pdf(show("/F3", codes(1, 2, 9)), embedded=FONTS)
    assert [w.text for w in READER.words(pdf, sha_of(pdf), ()).page(1).words] == [
        "(cid:1)(cid:2)(cid:9)"
    ]
    names = names_of(pdf, 2)
    assert [w.text for w in READER.words(pdf, sha_of(pdf), (), names).page(1).words] == [
        "1(cid:2)(cid:9)"
    ]
    subset = Embedded("ZZZZZZ+Arial-BoldMT", truetype([(b"", 250), (outline(b"seven"), 500)]))
    lines = f"{show('/F3', codes(1))} {show('/F5', codes(1), 700)}"
    two = drawn_pdf(lines, embedded=FONTS | {"/F5": subset})
    page = READER.words(two, sha_of(two), (), names_of(two)).page(1)
    assert [w.text for w in page.words] == ["1", "(cid:1)"]


def test_a_glyph_that_needs_no_name_reads_as_before_beside_named_ones() -> None:
    fonts = FONTS | {
        "/F5": replace(CODED, name="BBBPJF+ArialMT"),
        "/F6": replace(MAPPED, name=CODED.name, to_unicode={1: "7", 2: "8"}),
        "/F7": replace(CODED, glyphs="/Other"),
    }
    others = (("/F1", r"(1\0012)"), *((name, codes(1, 2)) for name in ("/F4", "/F5", "/F6", "/F7")))
    lines = [show(name, text, 700 - 20 * at) for at, (name, text) in enumerate(others)]
    pdf = drawn_pdf(" ".join([show("/F3", NUMBER), *lines]), embedded=fonts)
    before, after = (
        [
            (word.text, word.box, word.bold, word.size)
            for word in READER.words(pdf, sha_of(pdf), (), names).page(1).words
        ]
        for names in ((), names_of(pdf))
    )
    assert [text for text, *_ in after] == [
        "12",
        "ffi-",
        "1(cid:1)2",
        "12",
        "(cid:1)(cid:2)",
        "78",
        "(cid:1)(cid:2)",
    ]
    assert after[2:] == before[-5:]


def test_a_name_never_replaces_a_text_that_the_font_gives() -> None:
    own = Embedded(CODED.name, truetype(GLYPHS, chars={"7": 1}))
    pdf = drawn_pdf(show("/F3", codes(1, 2)), embedded={"/F3": own})
    names = names_of(pdf)
    assert (READER.page1_text(pdf), READER.page1_text(pdf, names)) == ("7(cid:2)", "72")
    assert [w.text for w in READER.words(pdf, sha_of(pdf), (), names).page(1).words] == ["72"]


@pytest.mark.parametrize(
    ("matrix", "rotate", "rotation"),
    [
        pytest.param("0 1 -1 0 300 72", 90, 90, id="turned_by_rotate"),
        pytest.param("0 1 -1 0 300 72", 0, 90, id="built_again_up"),
        pytest.param("0 -1 1 0 300 720", 0, 270, id="built_again_down"),
        pytest.param("1 0 0 1 72 720", 270, 0, id="built_again_from_270"),
    ],
)
def test_a_named_glyph_of_a_turned_page_reads_upright(
    matrix: str, rotate: int, rotation: int
) -> None:
    pages = [f"BT {font} 12 Tf {matrix} Tm {NUMBER} Tj ET" for font in ("/F3", "/F4")]
    pdf, twin = (
        drawn_pdf(page, entries={1: f"/Rotate {rotate}"}, embedded=FONTS) for page in pages
    )
    page = READER.words(pdf, sha_of(pdf), (), names_of(pdf)).page(1)
    assert ([w.text for w in page.words], page.rotation) == (["12", "ffi-"], rotation)
    assert page.words == READER.words(twin, sha_of(pdf), ()).page(1).words


@pytest.mark.parametrize(
    "matrix",
    [
        pytest.param("1 0 0 1 72 720", id="upright"),
        pytest.param("0 1 -1 0 300 72", id="built_again"),
    ],
)
def test_a_named_glyph_that_a_form_draws_reads_as_its_name(matrix: str) -> None:
    form, twin_form = (
        f"q 1 0 0 1 9 5 cm BT {font} 12 Tf {matrix} Tm {NUMBER} Tj ET Q" for font in ("/F3", "/F4")
    )
    pdf, twin = (
        drawn_pdf("q /Fm0 Do Q", embedded=FONTS, forms={"/Fm0": text}) for text in (form, twin_form)
    )
    page = READER.words(pdf, sha_of(pdf), (), names_of(pdf)).page(1)
    assert [w.text for w in page.words] == ["12", "ffi-"]
    assert page.words == READER.words(twin, sha_of(pdf), ()).page(1).words
    listed = [(font.name, font.printed) for font in READER.fonts(pdf)]
    assert listed == [(CODED.name, tuple((code, (1,)) for code in sorted(NAMES)))]


@pytest.mark.parametrize(
    ("matrix", "rotation"),
    [
        pytest.param("1 0 0 1 72 720", 0, id="upright"),
        pytest.param("0 1 -1 0 300 72", 90, id="built_again"),
    ],
)
def test_a_page_drawn_with_no_names_has_the_frame_of_its_named_words(
    matrix: str, rotation: int
) -> None:
    pdf = drawn_pdf(f"BT /F3 12 Tf {matrix} Tm {NUMBER} Tj ET", embedded=FONTS)
    drawn = READER.render(pdf, 1, 72, Turn.NONE)
    page = READER.words(pdf, sha_of(pdf), (), names_of(pdf)).page(1)
    assert (drawn.width, drawn.height, drawn.rotation) == (page.width, page.height, rotation)
    assert page.rotation == rotation


def test_words_refuse_the_names_of_another_file() -> None:
    pdf = drawn_pdf(show("/F3", NUMBER), embedded=FONTS)
    other = tuple(replace(each, doc_sha256=LIKE) for each in names_of(pdf))
    for names in (other, (*names_of(pdf), *other)):
        with pytest.raises(ValueError, match=LIKE[:8]):
            READER.words(pdf, sha_of(pdf), (), names)
        with pytest.raises(ValueError, match=LIKE[:8]):
            READER.page1_text(pdf, names)
    another = drawn_pdf(show("/F3", codes(2)), embedded=FONTS)
    with pytest.raises(ValueError, match=f"{sha_of(pdf)}, not {sha_of(another)}"):
        READER.words(another, sha_of(pdf), (), names_of(pdf))


def test_fonts_lists_each_coded_font_with_its_program_its_map_and_the_codes_of_each_page() -> None:
    fonts = FONTS | {
        "/F5": replace(CODED, name="BBBPJF+Other", glyphs="/Other"),
        "/F6": replace(CODED, name="BBBPJG+Unprinted"),
    }
    pdf = drawn_pdf(
        f"{show('/F3', NUMBER)} {show('/F4', codes(2, 9), 700)} {show('/F2', '(1)', 680)}",
        f"{show('/F1', '(ONE)')} BT /F6 12 Tf ET",
        f"{show('/F3', codes(2))} {show('/F5', codes(8), 700)}",
        embedded=fonts,
    )
    assert sorted(READER.fonts(pdf), key=lambda font: font.name) == [
        CodedFont(MAPPED.name, MAPPED.program, tuple(NAMES.items()), ((2, (1,)), (9, (1,)))),
        CodedFont(
            CODED.name,
            CODED.program,
            None,
            ((0, (1,)), (1, (1,)), (2, (1, 3)), (3, (1,)), (4, (1,))),
        ),
        CodedFont("BBBPJF+Other", b"", None, ((8, (3,)),)),
        CodedFont("BBBPJG+Unprinted", CODED.program, None, ()),
    ]


def test_fonts_names_a_simple_font_that_prints_a_code_with_no_name() -> None:
    assert READER.fonts(text_pdf("ONE", r"1\0012")) == (
        CodedFont("Helvetica", b"", None, ((1, (2,)),)),
    )
    assert READER.fonts(text_pdf("ONE")) == ()


@pytest.mark.parametrize(
    "pdf",
    [
        pytest.param(b"<html>Request blocked</html>", id="bytes_that_are_not_a_pdf"),
        pytest.param(text_pdf("ONE", entries={1: "/CropBox 42"}), id="a_broken_box"),
    ],
)
def test_fonts_of_a_file_it_cannot_read_is_an_effect_error(pdf: bytes) -> None:
    with pytest.raises(EffectError):
        READER.fonts(pdf)

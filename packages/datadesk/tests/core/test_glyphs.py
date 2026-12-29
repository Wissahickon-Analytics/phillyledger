from collections.abc import Sequence
from dataclasses import replace

import pytest
from hypothesis import given
from hypothesis import strategies as st
from packages.datadesk.tests.fixtures.truetype import composite, outline, tables, truetype

from checkedtables.refs import Sha256
from datadesk.core.glyphs import CodedFont, Unnamed, WhyUnnamed, named_tool, propose_names
from datadesk.core.records import GlyphNames

SHA = Sha256("640068cb7a8a5d6c621f0ac6a0b2e16df6c290fc1036ea95f2260057be58f365")
JUNE = Sha256("1" * 64)
MARCH = Sha256("2" * 64)
SPACE, ONE, TWO, BAR, ACCENTED, DEEPER = range(6)
GLYPHS = (
    (b"", 250),
    (outline(b"one"), 500),
    (outline(b"two"), 500),
    (outline(b"bar"), 200),
    (composite(ONE, BAR), 500),
    (composite(TWO, ACCENTED), 700),
)
NAMES = ((SPACE, " "), (ONE, "1"), (TWO, "2"), (BAR, "|"), (ACCENTED, "ffi"), (DEEPER, "é"))
PROGRAM = truetype(GLYPHS)
PRINTED = tuple((code, (1, 20 + code)) for code, _ in NAMES)
CODED = CodedFont("BBBPJE+Arial-BoldMT", PROGRAM, None, PRINTED)
LIKE = CodedFont("AAAAAB+Arial-BoldMT", PROGRAM, NAMES, ())


def named(
    fonts: Sequence[CodedFont], like: Sequence[CodedFont]
) -> tuple[dict[int, str], dict[int, WhyUnnamed]]:
    records, unnamed = propose_names(SHA, fonts, {JUNE: like})
    return (
        {code: text for record in records for code, text in record.names},
        {each.code: each.why for each in unnamed},
    )


def with_glyph(code: int, record: bytes, advance: int) -> bytes:
    return truetype([*GLYPHS[:code], (record, advance), *GLYPHS[code + 1 :]])


@pytest.mark.parametrize(
    "program",
    [
        pytest.param(PROGRAM, id="the_same_program"),
        pytest.param(truetype(GLYPHS, offsets=4), id="long_offsets"),
        pytest.param(truetype([*GLYPHS, (outline(b"three"), 500)]), id="a_glyph_more"),
    ],
)
def test_a_code_takes_the_name_of_the_same_glyph_of_a_like_font(program: bytes) -> None:
    records, unnamed = propose_names(
        SHA, [CODED], {JUNE: [replace(LIKE, program=program)], MARCH: []}
    )
    (record,) = records
    assert (record.doc_sha256, record.font, record.like, record.names) == (
        SHA,
        "BBBPJE+Arial-BoldMT",
        (JUNE, MARCH),
        NAMES,
    )
    assert unnamed == ()


def test_glyphs_past_the_last_advance_share_it() -> None:
    monospaced = tuple((record, 600) for record, _ in GLYPHS)
    short, full = truetype(monospaced, metrics=1), truetype(monospaced)
    assert named([replace(CODED, program=short)], [replace(LIKE, program=full)])[0] == dict(NAMES)


@pytest.mark.parametrize(
    ("program", "lost"),
    [
        pytest.param(
            with_glyph(ONE, outline(b"0ne"), 500), {ONE, ACCENTED, DEEPER}, id="another_record"
        ),
        pytest.param(with_glyph(SPACE, b"", 251), {SPACE}, id="another_advance_of_an_empty_record"),
        pytest.param(with_glyph(DEEPER, GLYPHS[DEEPER][0], 701), {DEEPER}, id="another_advance"),
        pytest.param(
            with_glyph(ACCENTED, composite(ONE, TWO), 500), {ACCENTED, DEEPER}, id="another_part"
        ),
        pytest.param(
            with_glyph(BAR, outline(b"rab"), 200), {BAR, ACCENTED, DEEPER}, id="a_part_of_a_part"
        ),
        pytest.param(with_glyph(ONE, b"", 500), {ONE, ACCENTED, DEEPER}, id="no_outline"),
        pytest.param(truetype(GLYPHS[:DEEPER]), {DEEPER}, id="a_glyph_that_the_like_font_lacks"),
    ],
)
def test_a_glyph_that_differs_in_record_advance_or_part_takes_no_name(
    program: bytes, lost: set[int]
) -> None:
    kept = {code: text for code, text in NAMES if code not in lost}
    why = dict.fromkeys(sorted(lost), WhyUnnamed.NO_LIKE_GLYPH)
    assert named([CODED], [replace(LIKE, program=program)]) == (kept, why)
    assert named([replace(CODED, program=program)], [LIKE]) == (kept, why)


@pytest.mark.parametrize(
    ("form", "sizes"),
    [
        pytest.param(0x01, 4, id="two_words"),
        pytest.param(0x08, 4, id="one_scale"),
        pytest.param(0x40, 6, id="two_scales"),
        pytest.param(0x80, 10, id="a_two_by_two"),
        pytest.param(0x81, 12, id="two_words_and_a_two_by_two"),
    ],
)
def test_a_part_after_one_with_a_scale_or_an_offset_is_compared(form: int, sizes: int) -> None:
    drawn = composite(ONE, BAR, form=form, sizes=sizes)
    ours = with_glyph(ACCENTED, drawn, 500)
    theirs = truetype([*GLYPHS[:BAR], (outline(b"rab"), 200), (drawn, 500), GLYPHS[DEEPER]])
    assert named([replace(CODED, program=ours)], [replace(LIKE, program=ours)])[0] == dict(NAMES)
    kept, _ = named([replace(CODED, program=ours)], [replace(LIKE, program=theirs)])
    assert kept == {SPACE: " ", ONE: "1", TWO: "2"}


def test_like_fonts_that_name_a_code_apart_leave_it_unnamed() -> None:
    other = replace(LIKE, names=((ONE, "l"), (TWO, "2")))
    records, unnamed = propose_names(SHA, [CODED], {JUNE: [LIKE], MARCH: [other]})
    assert [code for record in records for code, _ in record.names] == [
        SPACE,
        TWO,
        BAR,
        ACCENTED,
        DEEPER,
    ]
    assert unnamed == (Unnamed("BBBPJE+Arial-BoldMT", ONE, (1, 21), WhyUnnamed.NAMED_APART),)


def test_a_like_font_whose_glyph_differs_has_no_say_in_a_name() -> None:
    other = replace(LIKE, program=with_glyph(ONE, outline(b"l"), 500), names=((ONE, "l"),))
    assert named([CODED], [LIKE, other]) == (dict(NAMES), {})


@pytest.mark.parametrize(
    "like",
    [
        pytest.param([replace(LIKE, name="AAAAAB+ArialMT")], id="another_name"),
        pytest.param([replace(LIKE, names=None)], id="no_map"),
        pytest.param([replace(LIKE, names=())], id="an_empty_map"),
        pytest.param([replace(LIKE, names=((ONE, ""), (TWO, "(cid:2)")))], id="no_character"),
        pytest.param([], id="no_font"),
    ],
)
def test_a_font_of_another_name_or_with_no_map_names_nothing(like: list[CodedFont]) -> None:
    records, unnamed = propose_names(SHA, [CODED], {JUNE: like})
    assert records == ()
    assert unnamed == tuple(
        Unnamed("BBBPJE+Arial-BoldMT", code, pages, WhyUnnamed.NO_LIKE_GLYPH)
        for code, pages in PRINTED
    )


def test_a_font_with_a_map_takes_no_record_and_lists_each_printed_code_that_it_lacks() -> None:
    partial = replace(CODED, names=((ONE, "7"), (BAR, "|")))
    assert propose_names(SHA, [partial], {JUNE: [LIKE]}) == (
        (),
        tuple(
            Unnamed("BBBPJE+Arial-BoldMT", code, pages, WhyUnnamed.NO_LIKE_GLYPH)
            for code, pages in PRINTED
            if code not in (ONE, BAR)
        ),
    )
    assert propose_names(SHA, [replace(CODED, names=NAMES)], {JUNE: [LIKE]}) == ((), ())


def test_two_fonts_of_one_tagged_name_with_other_programs_take_no_name() -> None:
    other = replace(CODED, program=with_glyph(TWO, outline(b"2"), 500), printed=((ONE, (9,)),))
    records, unnamed = propose_names(SHA, [CODED, other], {JUNE: [LIKE]})
    assert records == ()
    assert Unnamed(CODED.name, ONE, (1, 9, 21), WhyUnnamed.NO_LIKE_GLYPH) in unnamed
    assert len(unnamed) == len(NAMES)
    again = replace(CODED, printed=((ONE, (9,)),))
    (record,), none = propose_names(SHA, [CODED, again], {JUNE: [LIKE]})
    assert (record.names, none) == (NAMES, ())


def test_a_program_that_is_cut_short_names_nothing() -> None:
    for end in range(len(PROGRAM)):
        cut = PROGRAM[:end]
        assert named([replace(CODED, program=cut)], [LIKE])[0] == {}, end
        assert named([CODED], [replace(LIKE, program=cut)])[0] == {}, end
        assert named([replace(CODED, program=cut)], [replace(LIKE, program=cut)])[0] == {}, end


@pytest.mark.parametrize(
    ("records", "kept"),
    [
        pytest.param((composite(0), outline(b"a"), b""), {1, 2}, id="itself"),
        pytest.param((composite(1), composite(2), composite(0)), set(), id="through_two_others"),
        pytest.param((composite(2, 1), composite(1), outline(b"a")), {2}, id="a_part_that_does"),
        pytest.param((composite(9), outline(b"a"), b"\xff\xff"), {1}, id="a_part_past_the_last"),
        pytest.param((b"\xff\xff" + bytes(9), b"\x00", b""), {2}, id="a_record_that_stops"),
        pytest.param((composite(2), composite(2, 2)[:-6], b""), {0, 2}, id="no_last_part"),
        pytest.param((composite(2)[:-2], composite(2), b""), {1, 2}, id="a_part_with_no_offset"),
        pytest.param(
            (composite(2, form=0x08, sizes=4)[:-2], composite(2), b""),
            {1, 2},
            id="a_part_with_no_scale",
        ),
    ],
)
def test_a_composite_that_names_itself_or_stops_short_takes_no_name(
    records: tuple[bytes, ...], kept: set[int]
) -> None:
    program = truetype([(record, 500) for record in records], offsets=4)
    font = CodedFont("BBBPJE+Arial-BoldMT", program, None, ())
    like = CodedFont("AAAAAB+Arial-BoldMT", program, ((0, "a"), (1, "b"), (2, "c")), ())
    assert named([font], [like])[0].keys() == kept


def test_a_composite_whose_parts_share_parts_sixty_deep_is_read_once_each() -> None:
    deep = [(outline(b"a"), 500), *((composite(part, part), 500) for part in range(60))]
    font = CodedFont("BBBPJE+Arial-BoldMT", truetype(deep), None, ())
    assert named([font], [replace(font, names=((60, "a"),))])[0] == {60: "a"}


@given(st.lists(st.tuples(st.integers(0, len(PROGRAM) - 1), st.integers(0, 255)), max_size=6))
def test_no_change_to_a_program_s_bytes_stops_the_rule(changes: list[tuple[int, int]]) -> None:
    changed = bytearray(PROGRAM)
    for at, value in changes:
        changed[at] = value
    kept, _ = named([replace(CODED, program=bytes(changed))], [LIKE])
    assert kept.items() <= dict(NAMES).items()


@given(st.binary(max_size=200))
def test_no_bytes_stop_the_rule(data: bytes) -> None:
    named([replace(CODED, program=data)], [replace(LIKE, program=data)])


def test_a_program_that_lacks_a_table_names_nothing() -> None:
    lacking = tables({b"head": bytes(54), b"maxp": bytes(6), b"glyf": b""})
    font = replace(CODED, program=lacking)
    assert named([font], [replace(LIKE, program=lacking)])[0] == {}


def test_a_glyph_with_no_name_says_one_of_two_reasons() -> None:
    assert [why.value for why in WhyUnnamed] == ["no_like_glyph", "named_apart"]


def names(font: str = "BBBPJE+Arial-BoldMT", text: str = "1", reason: str = "a like") -> GlyphNames:
    return GlyphNames("id", SHA, font, (JUNE,), ((ONE, text),), reason)


def test_a_tool_string_holds_the_sha_of_what_the_names_say() -> None:
    assert named_tool("tool", ()) == "tool"
    tool = named_tool("tool", (names(), names("BBBPJF+ArialMT")))
    head, _, digest = tool.rpartition("=")
    assert (head, len(Sha256(digest))) == ("tool;glyph_names", 64)
    assert named_tool("tool", (names("BBBPJF+ArialMT"), names(reason="other"))) == tool
    assert named_tool("tool", (names("BBBPJF+ArialMT"), names(text="7"))) != tool
    assert named_tool("tool", (names("BBBPJF+ArialMT"),)) != tool

from collections.abc import Mapping, Sequence
from struct import pack

MORE = 0x20


def outline(drawing: bytes) -> bytes:
    record = b"\x00\x01" + bytes(8) + drawing
    return record + bytes(len(record) % 2)


def composite(*parts: int, form: int = 0, sizes: int = 2) -> bytes:
    record = b"\xff\xff" + bytes(8)
    for number, part in enumerate(parts, 1):
        flags = form | (MORE if number < len(parts) else 0)
        record += flags.to_bytes(2) + part.to_bytes(2) + bytes(sizes)
    return record


def truetype(
    glyphs: Sequence[tuple[bytes, int]],
    *,
    offsets: int = 2,
    metrics: int | None = None,
    chars: Mapping[str, int] | None = None,
) -> bytes:
    starts = [0]
    for record, _ in glyphs:
        starts.append(starts[-1] + len(record))
    held = len(glyphs) if metrics is None else metrics
    return tables(
        {
            b"head": bytes(50) + (offsets == 4).to_bytes(2) + bytes(2),
            b"maxp": bytes(4) + len(glyphs).to_bytes(2),
            b"hhea": bytes(34) + held.to_bytes(2),
            b"hmtx": b"".join(advance.to_bytes(2) + bytes(2) for _, advance in glyphs[:held])
            + bytes(2 * (len(glyphs) - held)),
            b"loca": b"".join(
                (start if offsets == 4 else start // 2).to_bytes(offsets) for start in starts
            ),
            b"glyf": b"".join(record for record, _ in glyphs),
        }
        | ({} if chars is None else {b"cmap": cmap(chars)})
    )


def cmap(chars: Mapping[str, int]) -> bytes:
    codes = bytes(chars.get(chr(code), 0) for code in range(256))
    return pack(">HHHHIHHH", 0, 1, 3, 1, 12, 0, 6 + len(codes), 0) + codes


def tables(held: Mapping[bytes, bytes]) -> bytes:
    directory = b"\x00\x01\x00\x00" + len(held).to_bytes(2) + bytes(6)
    start = len(directory) + 16 * len(held)
    for tag, data in held.items():
        directory += tag + bytes(4) + start.to_bytes(4) + len(data).to_bytes(4)
        start += len(data)
    return directory + b"".join(held.values())

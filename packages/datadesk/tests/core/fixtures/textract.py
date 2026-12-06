import json
from collections.abc import Sequence

type Read = tuple[str, float, tuple[float, float, float, float]]

TITLE: tuple[Read, ...] = (
    ("TABLE", 99.6, (0.468, 0.069, 0.05, 0.012)),
    ("P-1", 98.25, (0.522, 0.069, 0.025, 0.012)),
    ("1,184", 91.5, (0.70, 0.5, 0.04, 0.01)),
)


def response(words: Sequence[Read]) -> bytes:
    blocks: list[dict[str, object]] = [
        {"BlockType": "PAGE", "Id": "page", "Geometry": geometry((0.0, 0.0, 1.0, 1.0))},
        {
            "BlockType": "LINE",
            "Id": "line",
            "Text": " ".join(text for text, _, _ in words),
            "Confidence": 90.0,
            "Geometry": geometry((0.0, 0.0, 1.0, 0.1)),
        },
    ]
    blocks += [
        {
            "BlockType": "WORD",
            "Id": f"word-{index}",
            "Text": text,
            "TextType": "PRINTED",
            "Confidence": confidence,
            "Geometry": geometry(box),
        }
        for index, (text, confidence, box) in enumerate(words)
    ]
    return json.dumps({"DocumentMetadata": {"Pages": 1}, "Blocks": blocks}).encode()


def geometry(box: tuple[float, float, float, float]) -> dict[str, object]:
    left, top, width, height = box
    return {"BoundingBox": {"Left": left, "Top": top, "Width": width, "Height": height}}

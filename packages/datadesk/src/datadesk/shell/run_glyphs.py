"""The glyphs command: work out the names of a saved file's coded fonts and write them as TOML."""

from collections.abc import Sequence
from functools import partial
from hashlib import sha256
from json import dumps
from pathlib import Path

from checkedtables.refs import Sha256
from datadesk.core.fetch import pdf_key
from datadesk.core.glyphs import CodedFont, Unnamed, propose_names
from datadesk.core.records import GlyphNames
from datadesk.shell.ports import IntegrityError, ObjectStore, PdfReader
from datadesk.shell.run_fetch import retried


class GlyphsStopped(Exception):
    """A glyphs run stopped before it read any font. The message says why."""


def glyphs_command(
    store: ObjectStore, pdf: PdfReader, saved: Path, like: Sequence[str]
) -> tuple[tuple[GlyphNames, ...], tuple[Unnamed, ...]]:
    """Return the names that archived like files give the fonts of a saved PDF, as `propose_names`.

    `saved` is on disk and not in the archive, since the fetch refuses a report whose cover it
    cannot read until the checkout holds these names (QPOS-Q38). `like` holds the sha256 of each
    like file, which the archive holds. It writes nothing.

    Raises
    ------
    GlyphsStopped
        When no like file is given, one is not a sha256 or is not in the archive, or `saved`
        cannot be read.
    IntegrityError
        When the bytes under a like file's key have another sha.
    EffectError
        When a read of the store fails on its third try, or the reader cannot read a file.
    """
    if not like:
        raise GlyphsStopped("no like file is given")
    held: dict[Sha256, bytes] = {}
    for text in like:
        try:
            sha = Sha256(text)
        except ValueError:
            raise GlyphsStopped(
                f"{text!r} is not a sha256 of 64 lowercase hex characters"
            ) from None
        try:
            held[sha] = retried(partial(store.get, pdf_key(sha)))
        except KeyError:
            raise GlyphsStopped(f"the archive holds no file with sha256 {sha}") from None
        if (read := sha256(held[sha]).hexdigest()) != sha:
            raise IntegrityError(f"{pdf_key(sha)} holds bytes of sha256 {read}")
    try:
        body = saved.read_bytes()
    except OSError as error:
        raise GlyphsStopped(f"{saved} cannot be read: {error}") from None
    lenders: dict[Sha256, Sequence[CodedFont]] = {
        sha: pdf.fonts(data) for sha, data in held.items()
    }
    return propose_names(Sha256(sha256(body).hexdigest()), pdf.fonts(body), lenders)


def render_glyph_names(records: Sequence[GlyphNames], unnamed: Sequence[Unnamed]) -> str:
    """Write the records as the TOML of a records file, then a comment for each code left unnamed.

    The text is the whole file ``data/records/<series>/<stem>.toml`` of an edition with no other
    record, as `load_records` reads it back. Every character outside ASCII is an escape, so a
    no-break space or a curly quote shows which character it is.
    """
    blocks = [
        "\n".join(
            [
                "[[glyph_names]]",
                f"id = {_quoted(each.id)}",
                f"doc_sha256 = {_quoted(each.doc_sha256)}",
                f"font = {_quoted(each.font)}",
                f"like = [{', '.join(_quoted(sha) for sha in each.like)}]",
                f"reason = {_quoted(each.reason)}",
                "",
                "[glyph_names.names]",
                *(f"{code} = {_quoted(text)}" for code, text in each.names),
                "",
            ]
        )
        for each in records
    ]
    left = [
        f"# {_quoted(each.font)} code {each.code} on "
        f"{', '.join(f'p{page}' for page in each.pages)}: {each.why}\n"
        for each in unnamed
    ]
    return "\n".join([*blocks, "".join(left)] if left else blocks)


def _quoted(text: str) -> str:
    """Return a TOML basic string. JSON writes the same, but for U+007F and the astral planes."""
    escaped = (
        f"\\U{ord(char):08x}" if ord(char) > 0xFFFF or char == "\x7f" else dumps(char)[1:-1]
        for char in text
    )
    return f'"{"".join(escaped)}"'

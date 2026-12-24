"""The clauses of the panel reading that its pull requests rewrote, for the owner's page.

He read none of the clauses before the piece was built, so the page on which he approves the rule
shows each one that changed, as it stood and as it stands (item 9 of the page in
docs/plans/panel-readings.md). The text comes from the design itself, so a later edit of such a
clause makes another page, and his approval names a page by its sha256.
"""

from dataclasses import dataclass
from re import compile

SECTION = "16.6"

_HEADING = f"### {SECTION} "
_CLAUSE = compile(r"(\d+)\. ")
_OPEN = ("The clauses leave ", "The clauses left ")


@dataclass(frozen=True, slots=True)
class Rewritten:
    """One part of the section whose words changed.

    Attributes
    ----------
    name : str
        "Clause 5", or "What the clauses leave open" for the list after the clauses.
    before : str
        Its text as it stood, line for line, or an empty string when it did not stand.
    after : str
        Its text as it stands, or an empty string when it was dropped.
    """

    name: str
    before: str
    after: str


def rewritten_clauses(before: str, after: str) -> tuple[Rewritten, ...]:
    """Return each numbered clause, and the list of what they leave open, whose words changed.

    A clause that only breaks its lines elsewhere is as it was. A paragraph between the clauses is
    none.

    Parameters
    ----------
    before : str
        A text that holds section 16.6 as it stood.
    after : str
        The design, which holds the section as it stands.

    Raises
    ------
    ValueError
        When either text has no such section.
    """
    old, new = _parts(before), _parts(after)
    return tuple(
        Rewritten(name, old.get(name, ""), new.get(name, ""))
        for name in dict.fromkeys((*old, *new))
        if old.get(name, "").split() != new.get(name, "").split()
    )


def _parts(text: str) -> dict[str, str]:
    """Return the text of each clause of the section, and of the list after them, by name."""
    _, heading, rest = f"\n{text}".partition(f"\n{_HEADING}")
    if not heading:
        raise ValueError(f"the text has no section {SECTION}")
    open_things = "What the clauses leave open"
    found: dict[str, list[str]] = {}
    own: list[str] = []
    for line in rest.partition("\n### ")[0].partition("\n## ")[0].splitlines()[1:]:
        if line.startswith(_OPEN):
            own = found[open_things] = []
        elif number := _CLAUSE.match(line):
            own = found[f"Clause {number[1]}"] = []
        elif line[:1].strip() and open_things not in found:
            own = []
        own.append(line)
    return {name: "\n".join(lines).strip() for name, lines in found.items()}

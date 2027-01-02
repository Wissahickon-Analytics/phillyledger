# Final design: small typed parsers over a checked-table kit

Written November 22, 2026. This is design C with the 21 required changes in `CHANGES.md` applied.
It also takes the named parts of designs A and B, and answers every finding of the three reviews.
No part of it has been run against a PDF. Every claim about a document comes from a dossier and
carries its quirk id. Section 17 lists what is still open and what is not verified.

## 1. The design on one page

### 1.1 Why this shape

Each table gets a short Python module that calls a small kit of pure functions. The reviewers
compared this with design A, where a table is a specification read by one interpreter. A's
specification language started at 36 types and 88 fields, and the held-out QSMR needed four more
constructs. A specification language grows a field for every odd page, which is how the old
layout language reached 40 options. Plain typed parsers put an odd page's logic in that page's
module, where the type checker and unit tests see it. The kit stays small because a test pins its
shape (section 11.4), so any growth is a reviewed change.

### 1.2 Data flow

```text
publisher listings --watch--> WatchPlan --exec--> pull request (index lines, gaps)
        |                                              | merged
        v                                              v
   fetch: FetchPlan --exec--> object store (PDF by sha256) + pull request (index lines)
        |
        v
   words: WordJob or OcrPage --exec--> pdf adapter or archived Textract envelope --> Document (cached)
        |                     (Textract itself runs only in `datadesk ocr --spend`)
        v
   parse (pure): TABLES[name].parse(Document, ParseContext) --> Parsed | Failed
        |
        v
   check (pure): run_checks(tables, CheckSets) --> CheckReport (results and coverage findings)
                 match_acknowledgments(report, acks, scope) --> Gate, one per (dataset, edition)
        |
        v
   release (pure): plan_release(ReleaseInputs) --> ReleasePlan (files by sha) + blobs by sha
        |
        v
   exec: stage blobs --> verify hashes --> move latest.json
        |
        v
   reader: plan_load(manifest, request, cache keys) --> LoadPlan --exec--> path or Arrow table
```

### 1.3 Core types, by package

| Package | Core types |
|---|---|
| `checkedtables` | `Box`, `Sha256`, `WordRef`, `Word`, `WordSource`, `Page`, `Document`, `Line`, `PageLines`, `PageRun`, `BodyRule`, `ColumnSpec`, `Era`, `Lane`, `Binding`, `Layout`, `CutPage`, `CutPages`, `Cell` (`Amount`, `Dash`, `NotApplicable`, `Blank`, `Unreadable`, `Text`), `Label`, `RawRow`, `RowKey`, `RowDef`, `RowSchema`, `RowRule`, `RowGrammar`, `KeyedRow`, `RowMatch`, `Table`, `Finding`, `ReviewedReading`, `DashRule`, `CellRecords`, the `Check` union, `CheckSet`, `Tolerance`, `RowSel`, `Result`, `CheckReport`, `FailureKey`, `ExpectedFailure`, `Acknowledgment`, `Gate` |
| `datadesk.core` | `EditionKey`, `Period`, `DocumentVersion`, `ArchiveIndex`, `Listing`, `SkipReason`, `WatchPlan`, `FetchPlan`, `PeriodRefusal`, `WordSourcePlan`, `EditionNote`, `GlyphNames`, `CodedFont`, `Kind`, `Version`, `Window`, `How`, `Dim`, `Quantity`, `Stated`, `Derived`, `NotPublished`, `MeasureSpec`, `RowMeasure`, `MeasureSet`, `Scope`, `Subject`, `ParseContext`, `Parsed`, `Failed`, `TableEntry`, `Registry`, `Entity`, `Alias`, `Resolution`, `VintagePolicy`, `ParsePlan`, `OcrPage`, `Waiting`, `ReleaseRow`, `ReleasePlan` |
| `phillyledger` | `Manifest`, `DatasetEntry`, `FileEntry`, `LoadRequest`, `LoadPlan` |

### 1.4 Where every effect lives

| Effect | Port (Protocol) | Adapter | Called from |
|---|---|---|---|
| HTTP to phila.gov, philasd.org and the Wayback CDX | `Http` | `datadesk.shell.adapters.http_saved`, which answers from a folder that a browser saved; `datadesk.shell.adapters.http_httpx` from step 13 | `fetch_command` and the `fetch` executor; the `watch` executor from step 13 |
| Object store (PDFs in the archive bucket, which is private at step 3, and the step that first needs a public read decides whether they get a public copy; private Textract JSON; releases) | `ObjectStore` | `datadesk.shell.adapters.s3` | `fetch`, `ocr`, `words` and `release` executors |
| Textract | `OcrService` | `datadesk.shell.adapters.textract` | the `ocr` executor only, and only with `--spend` |
| PDF words, rules and page-1 text | `PdfReader` | `datadesk.shell.adapters.pdf_pdfplumber` | `fetch` and `words` executors |
| Local content-addressed cache | `LocalCache` | `datadesk.shell.adapters.cache_dir` | executors |
| The reader's local cache of downloads | the reader's cache port (section 4.6) | `phillyledger._shell.cache_dir` | the reader's `load` |
| Git and pull requests | `GitHost`, from step 13 | `datadesk.shell.adapters.github` | the `watch` executor. At step 3, `fetch_command` writes the index file into the checkout and the session opens the pull request |
| Clock | none; `cli.py` reads the time and passes it down, as a `date` to `fetch_command` and `run_watch` and a `datetime` to `release_command` | `datadesk.shell.cli` | CLI entry only |
| Environment | none; `load_settings(environ)` returns a frozen `Settings` once, and `load_textract_settings(environ)` a `TextractSettings` for `ocr --spend` alone | `datadesk.shell.settings` | CLI entry only |
| Repository files (TOML records, index, schemas) | none; `gather_repo` reads each file's text once and passes it to a loader, and the values make a `RepoSnapshot`. The catalog, the registry, the rows files and the records files go to `load_catalog`, `load_registry`, `load_row_schema` and `load_records` in `datadesk.shell.loaders`, which return the core's values or `Refused` of `core/context.py`, and the index to `parse_index` of the core | `datadesk.shell.gather` | CLI entry only |
| Logging and progress | none; findings are values | `datadesk.shell.report` | executors |

## 2. Domain model

All types are frozen dataclasses with `slots=True` unless noted. Collections are tuples, sorted
where order carries no meaning. No frozen type holds a `Mapping` or a `list`. Money and counts are
`Decimal`. Floats appear only in geometry and OCR confidence.

A kit dataclass holds no switch. A field that changes behaviour is an enum or a union case. The
only `bool` fields are facts read from the page: `Word.bold`, `RawRow.bold` and `Column.printed`
(decision 20). The shape test in section 11.4 enforces both rules.

### 2.1 `checkedtables` types

The checks a kit type makes at construction are the ones its block below shows, and no others.
They guard what enters the kit from outside: an adapter's words, pages and documents, a record
file's ids and reasons, and a table module's columns. Each raises `ValueError`. A relation
between two fields that one kit function computes has no check at construction. `parse_label`
keeps `Label.norm`, `Label.squash` and `Label.text`, and `lex_cell` and `apply_reading` keep
`Amount.printed` and each cell's `text`, and their tests prove it. A pull request that adds a
check shows it in the block.

```python
# checkedtables/refs.py: Box, Sha256 and WordRef. Cells and checks import this module, never words.
@dataclass(frozen=True, slots=True)
class Box:
    x0: float
    top: float
    x1: float
    bottom: float

    def __post_init__(self) -> None:
        if not (self.x0 <= self.x1 and self.top <= self.bottom):
            raise ValueError(f"inverted box {self}")

    @staticmethod
    def around(boxes: Iterable["Box"]) -> "Box": ...        # smallest box holding all; ValueError if none

    def contains(self, other: "Box", slack: float) -> bool: ...


class Sha256(str):             # not a dataclass: a str subclass that equals its text
    __slots__ = ()

    def __new__(cls, text: str) -> Self: ...    # ValueError for anything but a str of 64
                                                # lowercase hex characters; builds from the 64
                                                # characters it matched, never from str(text)
    def __repr__(self) -> str: ...              # Sha256('7c4a...'), which rebuilds the value


@dataclass(frozen=True, slots=True)
class WordRef:
    doc_sha256: Sha256
    page: int                  # 1-based page in the publisher file, never a cut file
    index: int                 # extraction order on that page; evidence only, never a record key
    child: int | None = None   # set when split_numeric_runs made this word; its box is approximate

    def __post_init__(self) -> None: ...    # ValueError: a doc_sha256 that is not a Sha256, a
                                            # page below 1, or an index or a child below 0

    # __lt__, __le__, __gt__, __ge__: by the four fields, a None child before every int child.
    # order=True would raise TypeError comparing a word with its child (None against int).


# checkedtables/kinds.py
class SourceKind(StrEnum):
    TEXT_LAYER = "text_layer"
    OCR = "ocr"


class ValueKind(StrEnum):
    MONEY = "money"
    COUNT = "count"
    PERCENT = "percent"
    YEAR = "year"
    CODE = "code"
    TEXT = "text"


class DashMeaning(StrEnum):
    NO_VALUE = "no_value"      # the default everywhere
    ZERO = "zero"              # only from a DashRule or an era column that declares it


class Presence(StrEnum):
    REQUIRED = "required"
    OPTIONAL = "optional"


class Density(StrEnum):            # step 8, S8-A
    DENSE = "dense"                # a cell that prints no word is a blank_cell finding
    SPARSE = "sparse"              # the column prints a value on some rows alone, such as the
                                   # accruals of a cash grid; a blank cell needs no note, and
                                   # RowSum, ColumnSum and ChildrenSum leave it out


class Uncaptioned(StrEnum):        # step 9, S9-C: a page after a grid page with no caption
    STOP = "stop"                  # is commentary, and the table stops with a finding
    CONTINUE = "continue"          # goes on with the columns of the page before it


class Pieces(StrEnum):             # step 9, S9-E: a number that a text layer prints as several
    REFUSE = "refuse"              # words gives no value (decision 12)
    JOIN = "join"                  # is read in a column that declares it (MSCH-Q49)


class PercentSign(StrEnum):
    REQUIRED = "required"
    OPTIONAL = "optional"
    ABSENT = "absent"


class Grade(StrEnum):              # how sure a panel of readers leaves a number (decision 52)
    PROVEN = "proven"
    AGREED = "agreed"
    UNCERTAIN = "uncertain"


class UnreadableReason(StrEnum):   # why a cell's words give no value of its column
    NOT_A_NUMBER = "not_a_number"
    TWO_TOKENS = "two_tokens"
    SIGN = "sign"
    PERCENT_SIGN = "percent_sign"
    GROUPING = "grouping"
    DECIMALS = "decimals"
    FONT_CODE = "font_code"        # a word holds "(cid:", no evidence of any glyph (VAL-Q05)
    REVIEWED_NULL = "reviewed_null"  # only from apply_reading, an Amount read as null
    LOW_CONFIDENCE = "low_confidence"  # only from assemble: an OCR Amount under the floor, unread
```

```python
# checkedtables/words.py
@dataclass(frozen=True, slots=True)
class WordSource:
    kind: SourceKind
    tool: str                  # "textract:AnalyzeDocument;dpi=300", or for the pdfplumber reader
                               # "pdfplumber==0.11.10;pdfminer.six==20260107;words=2;x_tolerance=2;
                               # y_tolerance=2;use_text_flow=true;extra_attrs=["fontname"]"


@dataclass(frozen=True, slots=True)
class Word:
    ref: WordRef
    text: str                  # verbatim, before any cleaning
    box: Box
    bold: bool | None          # None: the source carries no style (every OCR word)
    size: float | None
    confidence: float | None   # OCR only, 0 to 100

    def __post_init__(self) -> None: ...    # ValueError: a confidence outside 0 to 100 or NaN


@dataclass(frozen=True, slots=True)
class Rule:
    box: Box                   # a drawn line; vertical when width < 1 pt


@dataclass(frozen=True, slots=True)
class Page:
    doc_sha256: Sha256
    number: int
    width: float
    height: float
    rotation: int
    source: WordSource
    words: tuple[Word, ...]
    rules: tuple[Rule, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.doc_sha256, Sha256):
            raise ValueError(
                f"page {self.number} names its file by {self.doc_sha256!r}, not a Sha256"
            )
        if self.number < 1:
            raise ValueError(f"a page has a number below 1: {self.number}")
        seen: set[WordRef] = set()
        for w in self.words:
            if w.ref.doc_sha256 != self.doc_sha256 or w.ref.page != self.number:
                raise ValueError(f"word {w.ref} does not belong to page {self.number}")
            if w.ref in seen:
                raise ValueError(f"two words on page {self.number} share the ref {w.ref}")
            seen.add(w.ref)
            match self.source.kind:
                case SourceKind.TEXT_LAYER if w.confidence is not None:
                    raise ValueError(f"word {w.ref} has an OCR confidence on a text layer page")
                case SourceKind.OCR if w.confidence is None:
                    raise ValueError(f"word {w.ref} has no OCR confidence on an OCR page")
                case SourceKind.OCR if w.bold is not None:
                    raise ValueError(f"word {w.ref} has a style on an OCR page")
                case _:
                    pass


@dataclass(frozen=True, slots=True)
class Document:
    sha256: Sha256
    pages: tuple[Page, ...]    # pages extracted, ascending; need not be contiguous

    def __post_init__(self) -> None: ...    # ValueError: a sha256 that is not a Sha256, a page
                                            # whose doc_sha256 is not sha256, or page numbers
                                            # that are not strictly ascending

    def page(self, number: int) -> Page: ...
```

What these make impossible:

- a word without its file hash and page;
- a file hash that is not 64 lowercase hex characters, or plain text that no builder checked;
- a page with two word sources;
- an OCR word with no confidence or with a style, and a text layer word with a confidence
  (step 7, S7-D, the plan note "What an OCR word carries"). OCR reads no font, so a style on an
  OCR page would be invented;
- a page number that refers to a cut file, because no type stands for a cut file;
- "not bold" and "style unknown" as one state.

`Sha256` is the one class in this section that is neither a dataclass nor a `StrEnum`. It is the
sha256 of a file's bytes: a publisher file, a listing's HTML or a release manifest. It is a `str`
subclass, so it equals its text, a dictionary key, a path or JSON takes it as text, and
`render_index` writes the same bytes as before. A slice of one, such as `sha[:8]`, is plain text. A
dataclass would change the index, since `asdict` writes it as an object. Its constructor is its one
builder and checks the rule. It builds from the characters it matched, so a `str` subclass whose
`__str__` gives other text cannot give a `Sha256` of another length. It raises `ValueError` and
returns no finding, because a sha is never the publisher's data. Code computes it from bytes or
reads it from one of the repo's own files, and the shell turns the error into a finding there, as
`gather_repo` gives index_unreadable for the index. Because `Sha256(x) == x` holds, a type checker
does not report a comparison of a sha with text that no builder checked, so each parser builds the
`Sha256` where the text enters. `WordRef`, `Page`, `Document` and `ReviewedReading` refuse a sha
that is not a `Sha256`, so a caller with no type checker gets a `ValueError` at the constructor. A
key computed from several inputs is also a sha256, but of no one file's bytes. A word key is such a
key, so it is a `WordKey` (section 3.2), which holds the same rule as `Sha256` and is kept apart
from it. A word job's `cache_key` and each key in a parse job's `word_keys` are word keys. Two
caches in section 10 are keyed by the sha of a file itself: the PDFs by the doc sha and the
reader's downloads by the file sha. The desk's sha of a PDF is a `Sha256`. Step 13 decides how the
reader types the sha of a download, since `phillyledger` does not import the kit.

```python
# checkedtables/lines.py
@dataclass(frozen=True, slots=True)
class Line:
    page: int
    words: tuple[Word, ...]    # left to right
    box: Box

    @property
    def text(self) -> str: ...  # normalize_space(" ".join(w.text for w in words))


@dataclass(frozen=True, slots=True)
class PageLines:
    number: int
    source: SourceKind
    lines: tuple[Line, ...]
    rules: tuple[Rule, ...] = ()   # the Page's rules; cut_pages finds the group bands in them


# checkedtables/pages.py
@dataclass(frozen=True, slots=True)
class PageRun:
    first: int
    last: int

    @property
    def pages(self) -> range: ...

    def take(self, pages: Sequence[PageLines]) -> tuple[PageLines, ...]: ...


@dataclass(frozen=True, slots=True)
class BodyRule:
    start: Callable[[Line], bool]            # first body line; everything above is header
    stop: Callable[[Line], bool] | None      # last body line, inclusive; None runs to page end
    drop: tuple[str, ...] = ()               # regexes searched in each body line; a hit is furniture
    prefix: str | None = None                # regex for a leading line-number word (QPOS-Q08);
                                             # a body line of only such words is furniture
```

```python
# checkedtables/labels.py: Label alone, so tables and checks never import words
@dataclass(frozen=True, slots=True)
class Label:
    printed: str               # verbatim joined words, line number included
    text: str                  # printed minus marks and line number
    norm: str                  # normalize_label(text)
    squash: str                # norm without spaces: "car and truc k rental" -> "carandtruckrental"
    marks: tuple[str, ...]     # "(1)", "**2", "*", "see note", "(19+20)", ", subtotal"
    line_no: str | None        # "23", "I", "C01234": the words BodyRule.prefix split off
```

```python
# checkedtables/columns.py
@dataclass(frozen=True, slots=True)
class NumberFormat:
    decimals: int | None = 0                 # printed decimals; None means "as printed"
    percent: PercentSign = PercentSign.ABSENT
    pieces: Pieces = Pieces.REFUSE


@dataclass(frozen=True, slots=True)
class ColumnSpec:
    name: str                                # stable name used in checks and keys
    caption: str                             # regex searched in the lane's stacked caption
    kind: ValueKind
    fmt: NumberFormat = NumberFormat()
    presence: Presence = Presence.REQUIRED
    dash: DashMeaning = DashMeaning.NO_VALUE
    group: str | None = None                 # regex for the caption printed once over a group
                                             # of columns, searched in the caption of the rule
                                             # band that holds the lane (bind_columns)
    density: Density = Density.DENSE         # step 8, S8-A
    ocr_dashes: tuple[str, ...] = ()         # the words that OCR gives a dash of the column, such
                                             # as "--" and ":" (step 11, S11-C, decision 71)

    def __post_init__(self) -> None: ...     # ValueError: an empty name, an empty caption or an
                                             # empty group, or a listed dash that is empty or
                                             # holds a space or a digit


@dataclass(frozen=True, slots=True)
class Era:
    name: str
    signature: tuple[str, ...]               # caption regexes that must all appear in the header;
                                             # a page that holds none of any era is commentary
    columns: tuple[ColumnSpec, ...]          # left to right
    expected: tuple[date, date | None]       # cross-check only; a mismatch is a BLOCK finding
    excludes: tuple[str, ...] = ()           # caption regexes that must not appear

    def __post_init__(self) -> None:
        if not self.signature:
            raise ValueError(f"era {self.name} has no signature")
        names = [c.name for c in self.columns]
        if len(names) != len(set(names)):
            raise ValueError(f"duplicate column names in era {self.name}")
        if all(c.presence is Presence.OPTIONAL for c in self.columns):
            raise ValueError(f"era {self.name} has no required column")


@dataclass(frozen=True, slots=True)
class Lane:
    x0: float                  # a word is in the lane when its right edge is after x0
    x1: float                  # and at or before x1, or past it by no more than one of
                               # its glyphs (cut_line, step 8, S8-G)
    caption: str               # header words over the lane, top to bottom; empty until
                               # bind_columns reads them


@dataclass(frozen=True, slots=True)
class Binding:
    era: str
    columns: tuple[tuple[ColumnSpec, Lane | None], ...]   # None: optional column not printed
    label_right: float                                    # x where the label area ends: the
                                                          # first lane's x0
    captions: tuple[tuple[str, str], ...] = ()            # each column bound by caption, with
                                                          # its band's words on the header lines
                                                          # its group regex matches, then its
                                                          # lane's words from the first header
                                                          # line its caption regex matches to the
                                                          # last, a word over two lanes in the
                                                          # one it overlaps most; empty from
                                                          # bind_by_position
```

What these make impossible:

- a column without a name and a caption, or with an empty group;
- an era with duplicate column names, or with no signature, which would make every page
  commentary;
- mapping a column by its count from the right, because no type carries a right-to-left index;
- a silent decimal repair, because no format says "insert a decimal point". The panel rule puts one
  in a cash number, and its record says so when no read shows it (decision 61, section 16.6).

A column's `caption` regex must match on the first printed line of the caption it names, because
`Binding.captions` reads the lane's words from the first header line that the regex matches down
to the last header line. A word that overlaps two lanes is in the one it overlaps most, so the
`BUDGET` that Table O-2 of FY2014 Q3 prints 1.4 points into the adopted budget's lane stays in the
caption of the variance on its left (step 8, S8-B). The monthly collections print one heading over
two columns of years, which no lane's regex can start at, so `whole_captions` reads their captions
again (section 5.3).

```python
# checkedtables/pipeline.py
@dataclass(frozen=True, slots=True)
class Layout:
    table: str                         # the subject "<doc sha8>:<table>" of cut_pages' findings
    eras: tuple[Era, ...]
    body: BodyRule
    lanes: Callable[[Sequence[Line]], tuple[Lane, ...]] = lanes_from_values   # step 9 (S9-C)
    uncaptioned: Uncaptioned = Uncaptioned.STOP       # CONTINUE: a page after a grid page that
                                       # prints no caption goes on with that page's columns


@dataclass(frozen=True, slots=True)
class CutPage:
    number: int
    source: SourceKind
    header: tuple[Line, ...]
    binding: Binding
    raws: tuple["RawRow", ...]
    furniture: tuple[Line, ...]        # lines slice_body made furniture; kept for the ink ledger


@dataclass(frozen=True, slots=True)
class CutPages:
    era: Era
    binding: Binding                   # the first page's binding; every page binds the same columns
    pages: tuple[CutPage, ...]         # at least one
    findings: tuple["Finding", ...]    # those that do not stop the table, as commentary_page

    @property
    def raws(self) -> tuple["RawRow", ...]: ...
```

`CutPages` always holds a `Binding`. A parser never carries `Binding | None` into `assemble`
(R1, R2, R3 type finding).

```python
# checkedtables/cells.py
class Reading(StrEnum):
    DIRECT = "direct"
    REVIEWED = "reviewed"          # a ReviewedReading supplied the value
    CORRECTED = "corrected"        # a CorrectedReading supplied the value (decision 36)
    UNTESTED = "untested"          # an UntestedReading supplied the value (decision 51)
    PANEL_PROVEN = "panel_proven"        # a PanelReading supplied the value, with its Grade
    PANEL_AGREED = "panel_agreed"        # (decision 52)
    PANEL_UNCERTAIN = "panel_uncertain"


@dataclass(frozen=True, slots=True)
class Amount:
    printed: Decimal               # the number as printed, before unit scale
    text: str                      # verbatim joined word text
    words: tuple[WordRef, ...]
    source: SourceKind             # decides whether a passing check can prove it (section 8.3)
    reading: Reading = Reading.DIRECT
    review_id: str | None = None
    marks: tuple[str, ...] = ()    # "*" on "242,096*", a superscript digit

    def __post_init__(self) -> None:
        if not self.words:
            raise ValueError("an Amount needs the words it was read from")
        if self.review_id == "":
            raise ValueError("an Amount names an empty review id")
        if (self.reading is not Reading.DIRECT) != (self.review_id is not None):
            raise ValueError("an Amount not read direct names its review, and only then")


@dataclass(frozen=True, slots=True)
class Dash:
    text: str                      # as printed, or the word of ocr_dashes that OCR read for it, or
                                   # empty where a record read it and OCR no word (decision 72)
    words: tuple[WordRef, ...]
    meaning: DashMeaning
    rule_id: str | None = None     # the DashRule that set ZERO, if any
    review_id: str | None = None   # the ReviewedReading that read it where OCR read no word

    def __post_init__(self) -> None:
        if not self.words:
            raise ValueError("a Dash needs the words it was read from")


@dataclass(frozen=True, slots=True)
class NotApplicable:
    text: str                      # "N/A", "NA"
    words: tuple[WordRef, ...]


@dataclass(frozen=True, slots=True)
class Blank:
    pass


@dataclass(frozen=True, slots=True)
class Unreadable:
    text: str
    words: tuple[WordRef, ...]
    reason: UnreadableReason
    accepted_by: str | None = None # review id that accepts publishing null


@dataclass(frozen=True, slots=True)
class Text:
    text: str
    words: tuple[WordRef, ...]


Cell = Amount | Dash | NotApplicable | Blank | Unreadable | Text
```

What this makes impossible:

- a number without words;
- a dash that is silently zero, because its meaning comes from a declared rule that is named;
- "blank" and "dash" as two flags on one field;
- an OCR number that hides its source.

```python
# checkedtables/table.py
class RowKind(StrEnum):
    HEADING = "heading"
    ITEM = "item"
    SUBTOTAL = "subtotal"
    TOTAL = "total"
    BREAKDOWN = "breakdown"    # inside a parent already counted (Civilian under Police Total)
    MEMO = "memo"              # comparator or memo; published, never summed


class Additivity(StrEnum):
    ADDITIVE = "additive"
    COMPONENT = "component"
    NONE = "none"


def additivity_of(kind: RowKind) -> Additivity: ...
    # ITEM, SUBTOTAL, TOTAL -> ADDITIVE; BREAKDOWN -> COMPONENT; MEMO, HEADING -> NONE


@dataclass(frozen=True, slots=True, order=True)
class RowKey:
    parts: tuple[tuple[str, str], ...]      # sorted by name: (("breakdown", "civilian"), ("dept", ...))

    def __post_init__(self) -> None: ...    # ValueError: no parts, names not strictly ascending,
                                            # an empty name, or "|" or "=" in a name or value

    def __str__(self) -> str: ...           # "breakdown=civilian|dept=phl_dept_police"

    @staticmethod
    def of(**parts: str) -> "RowKey": ...   # sorts the parts by name

    @staticmethod
    def parse(text: str) -> "RowKey": ...   # inverse of str; TOML records only; code uses RowKey.of
                                            # ValueError: a part with no "="

    @property
    def has_occurrence(self) -> bool: ...   # an "occurrence" part from a list table


class Severity(StrEnum):
    BLOCK = "block"
    WARN = "warn"


@dataclass(frozen=True, slots=True)
class Finding:
    severity: Severity
    code: str                  # "unknown_row", "style_unavailable", "check_not_evaluated", ...
    subject: str               # "<doc sha8>:<table>:<row key or label>"
    message: str
    page: int | None = None
    doc_sha256: Sha256 | None = None   # step 8, S8-A (67-3): the whole sha of the file the
                                       # subject names; None for a finding of no file

    # __post_init__: ValueError for a subject that opens with a sha8 and a colon and no
    # doc_sha256, and for a doc_sha256 whose first eight characters do not open the subject.
    # __lt__, __le__, __gt__, __ge__: by the six fields, a None page before every int page,
    # as WordRef does for child, and a None doc_sha256 as "".


@dataclass(frozen=True, slots=True, order=True)
class TableId:
    name: str
    instance: tuple[tuple[str, str], ...] = ()   # (("fund", "phl_fund_general"),) or (("zone", "location"),)

    def part(self, name: str) -> str: ...        # KeyError when the part is absent

    def __str__(self) -> str: ...                # "supplemental_revenues|fund=phl_fund_general"


@dataclass(frozen=True, slots=True)
class Column:
    name: str
    kind: ValueKind
    caption: str               # printed caption text, for the release: the first page's
                               # Binding.captions; empty when not printed or bound by position
    printed: bool              # a fact read from the page: False when an optional column was absent
    density: Density = Density.DENSE  # its ColumnSpec's (step 8, S8-A)


@dataclass(frozen=True, slots=True)
class Row:
    key: RowKey
    kind: RowKind
    label: Label
    parent: RowKey | None
    page: int
    label_words: tuple[WordRef, ...]   # the words of label.printed: line number words, then label
    cells: tuple[Cell, ...]    # aligned with Table.columns
    entity: str | None
    unit: str | None

    @property
    def additivity(self) -> Additivity: ...      # additivity_of(self.kind)


@dataclass(frozen=True, slots=True)
class Table:
    id: TableId
    doc_sha256: Sha256
    era: str
    pages: tuple[int, ...]
    columns: tuple[Column, ...]
    rows: tuple[Row, ...]

    def __post_init__(self) -> None:
        keys = [r.key for r in self.rows]
        if len(keys) != len(set(keys)):
            raise ValueError(f"{self.id}: duplicate row keys")
        if any(len(r.cells) != len(self.columns) for r in self.rows):
            raise ValueError(f"{self.id}: ragged row")
        known = set(keys)
        if any(r.parent is not None and r.parent not in known for r in self.rows):
            raise ValueError(f"{self.id}: parent key not in table")

    def cell(self, key: RowKey, column: str) -> Cell: ...   # KeyError: no such row or column
    def row(self, key: RowKey) -> Row | None: ...
    def children(self, key: RowKey) -> tuple[Row, ...]: ...
```

Additivity is derived from the row kind. A `MEMO` row that is `ADDITIVE` cannot be built (R3).
`Table.__post_init__` raises because `assemble` has already turned duplicate keys and dangling
parents into findings. Reaching the raise is a bug (section 9).

```python
# checkedtables/rows.py
@dataclass(frozen=True, slots=True)
class RawRow:
    page: int
    prefix: tuple[Word, ...]                          # words BodyRule.prefix split off
    label_words: tuple[Word, ...]                     # left of label_right, marks included
    cells: tuple[tuple[str, tuple[Word, ...]], ...]   # each column of the binding, declared order,
                                                      # -> words in its lane; () when not printed
    stray: tuple[Word, ...]                           # in no lane, right of the label area
    bold: bool | None                                 # all label words bold; None if style unknown
                                                      # or no label word; a page fact (decision 20)
    x0: float                                         # left edge of the first word after the prefix

    def has_values(self) -> bool: ...                 # a lane holds a word of the row


class Truncation(StrEnum):
    NONE = "none"
    UNIQUE_PREFIX = "unique_prefix"    # a printed prefix of exactly one label matches (MCITY-Q21)


@dataclass(frozen=True, slots=True)
class RowDef:
    key: RowKey
    kind: RowKind
    labels: tuple[str, ...]            # filled by schema_for: schema labels, or registry names
    parent: RowKey | None = None       # None: the schema root, if the schema has one
    within: RowKey | None = None       # block that must be open for this row to match
    follows: RowKey | None = None      # unlabeled rows only: matches the line right after this row
    presence: Presence = Presence.REQUIRED
    entity: str | None = None          # registry link; such a row's labels come from the registry
    unit: str | None = None            # row-level unit; O-3's positions rows take theirs from a RowMeasure

    def __post_init__(self) -> None:
        if self.follows is not None and self.labels != ("",):
            raise ValueError(f"{self.key}: only an unlabeled row may use follows")


@dataclass(frozen=True, slots=True)
class RowSchema:
    table: str
    rows: tuple[RowDef, ...]           # already narrowed to one edition
    root: RowKey | None = None         # the grand total; rows with no parent hang under it
    drop: tuple[str, ...] = ()
    truncation: Truncation = Truncation.NONE

    def __post_init__(self) -> None:
        keys = [r.key for r in self.rows]
        if len(keys) != len(set(keys)):
            raise ValueError(f"duplicate RowDef key in {self.table}")


@dataclass(frozen=True, slots=True)
class KeyedRow:
    raw: RawRow
    label: Label
    key: RowKey
    kind: RowKind
    parent: RowKey | None
    entity: str | None = None
    unit: str | None = None


@dataclass(frozen=True, slots=True)
class RowMatch:
    rows: tuple[KeyedRow, ...]
    findings: tuple[Finding, ...]
```

```python
# checkedtables/grammar.py
class Values(StrEnum):
    ANY = "any"
    PRESENT = "present"        # the row has at least one value word in a lane
    ABSENT = "absent"


class Style(StrEnum):
    ANY = "any"
    BOLD = "bold"
    NOT_BOLD = "not_bold"      # either one on a row with bold=None is a style_unavailable finding


@dataclass(frozen=True, slots=True)
class AllSlots:
    pass                       # a grand total closes every open level, root included


@dataclass(frozen=True, slots=True)
class RowRule:
    name: str
    kind: RowKind
    pattern: str                             # regex matched at the start of Label.text, ignoring case
    values: Values = Values.ANY
    style: Style = Style.ANY
    within: str | None = None                # the slot that must be open for the rule to match
    opens: str | None = None                 # slot this row opens with its label; an ITEM joins it
    closes: tuple[str, ...] | AllSlots = ()  # slots this row closes; their rows get it as parent
    key: tuple[str, ...] = ()                # slot names and "label", in order
    fixed: tuple[tuple[str, str], ...] = ()  # constant key parts, e.g. (("line", "total"),)


@dataclass(frozen=True, slots=True)
class Unique:
    pass                                     # a repeated key is a duplicate_row finding


@dataclass(frozen=True, slots=True)
class Occurrences:
    block: str                               # slot name, or "root"; repeated keys are numbered in it


Repeats = Unique | Occurrences


@dataclass(frozen=True, slots=True)
class RowGrammar:
    table: str
    slots: tuple[str, ...]                   # outer to inner; "root" is implicit and always open
    rules: tuple[RowRule, ...]               # tried in order; the first match wins
    drop: tuple[str, ...] = ()
    repeats: Repeats = Unique()

    def __post_init__(self) -> None:
        levels = ("root", *self.slots)
        if len(set(levels)) != len(levels) or {"label", "occurrence"} & set(self.slots):
            raise ValueError(f"{self.table}: a slot repeats or takes a reserved name: {levels}")
        if isinstance(self.repeats, Occurrences) and self.repeats.block not in levels:
            raise ValueError(f"{self.table}: occurrences are numbered in no slot: {self.repeats}")
        for rule in self.rules:
            closes = () if isinstance(rule.closes, AllSlots) else rule.closes
            unknown = [k for k in rule.key if k != "label" and k not in self.slots]
            unknown += [slot for slot in closes if slot not in self.slots]
            if unknown or (rule.opens is not None and rule.opens not in self.slots):
                raise ValueError(f"{self.table}.{rule.name}: unknown slot {unknown or rule.opens}")
            if rule.opens is not None and rule.closes != ():
                raise ValueError(f"{self.table}.{rule.name}: a rule both opens and closes")
            names = [*rule.key, *(name for name, _ in rule.fixed), "occurrence"]
            if len(set(names)) != len(names):
                raise ValueError(f"{self.table}.{rule.name}: key parts share a name: {names}")
```

What these make impossible:

- a row without a key;
- a schema with two rows of one key;
- a breakdown row that matches outside its parent block (`within`);
- an unlabeled row that claims any orphan amount line (`follows`, QCASH-Q27);
- a rule that tests bold and silently matches nothing on a scan (`Style` plus `style_unavailable`);
- a key part named after a slot that does not exist;
- a repeated label in a table that did not declare itself a list.

```python
# checkedtables/records.py: the record types the kit applies to cells
@dataclass(frozen=True, slots=True)
class ReviewedReading:
    id: str                    # never blank: a reviewed Amount names it
    doc_sha256: Sha256
    table: str                 # never blank: the table of the file it reads (step 8, S8-A)
    page: int
    box: Box                   # where the reviewer looked
    source: SourceKind         # the word layer being read
    seen: str                  # what extraction returns inside the box, joined: "2918" or "1o4.o"
    reading: str | None        # what a person reads on the rendered page; None accepts null
    reason: str                # never blank: a human reading is a record with a page and a reason

    def __post_init__(self) -> None: ...   # ValueError: an id, a table or a reason empty
                                           # after strip(), or a doc_sha256 that is not a Sha256


@dataclass(frozen=True, slots=True)
class CorrectedReading:            # decision 36, section 16.4
    id: str                    # never blank: a corrected Amount names it
    doc_sha256: Sha256
    table: str                 # never blank, as a ReviewedReading's (step 8, S8-A)
    page: int
    box: Box                   # where the reader looked
    seen: str                  # what OCR returns inside the box, joined: "63"
    reading: str               # what the reader reads on the rendered page: "53". Never null
    reason: str                # never blank
    read_by: str               # never blank: the person who read the page
    read_on: date

    def __post_init__(self) -> None: ...   # ValueError: an id, a table, a reason or a reader
                                           # empty after strip(), or a doc_sha256 that is not a
                                           # Sha256


@dataclass(frozen=True, slots=True)
class UntestedReading:             # decision 51, section 16.5
    id: str                    # never blank: an untested Amount names it
    doc_sha256: Sha256
    table: str                 # never blank, as a ReviewedReading's
    page: int
    box: Box                   # where the reader looked
    seen: str                  # what OCR returns inside the box, joined: "5.6"
    reading: str               # the number the reader gives the cell: "5.8". Never null
    reason: str                # never blank
    read_by: str               # never blank: the person who gave the number
    read_on: date

    def __post_init__(self) -> None: ...   # ValueError as a CorrectedReading's


@dataclass(frozen=True, slots=True)
class PanelReading:                # decision 52, section 16.6. Code writes it, so it has no reader
    id: str                    # never blank: the panel's Amount names it
    doc_sha256: Sha256
    table: str                 # never blank, as a ReviewedReading's
    page: int
    box: Box                   # the box of the cell's words
    seen: str                  # what OCR returns inside the box, joined
    reading: str               # the number the cell takes. Never null
    grade: Grade
    others: tuple[str, ...]    # the other candidates, in the order that ranks them
    reason: str                # never blank

    def __post_init__(self) -> None: ...   # ValueError: an id, a table or a reason empty after
                                           # strip(), a doc_sha256 that is not a Sha256, or
                                           # values that are not each a number and all different

    @property
    def values(self) -> tuple[Decimal, ...]: ...   # the reading, then the others, as numbers


CellReading = ReviewedReading | CorrectedReading | UntestedReading | PanelReading


@dataclass(frozen=True, slots=True)
class EveryRow:
    pass


@dataclass(frozen=True, slots=True)
class DashRule:
    id: str                    # never blank: a Dash the rule sets to ZERO names it
    table: str
    columns: tuple[str, ...]
    rows: tuple[RowKey, ...] | EveryRow
    meaning: DashMeaning
    evidence: str              # "maintainer confirmed 2026-10-01 against page 2"

    def __post_init__(self) -> None: ...   # ValueError: an id empty after strip()
    def covers(self, column: str, row: RowKey) -> bool: ...
    def applied(self, dash: Dash) -> Dash: ...   # with the rule's meaning; assemble and
                                                 # verify_cell_provenance both call the two (S9-C)


@dataclass(frozen=True, slots=True)
class CellRecords:
    readings: tuple[CellReading, ...]       # for this document only
    dash_rules: tuple[DashRule, ...]        # already narrowed to this edition's period
    confidence_floor: float                 # OCR words below it need a reading (change 4)
    pinned_floor: float | None = None       # step 8 (S8-G), decision 46: an Amount with a
                                            # word under the floor and none under this keeps
                                            # its value for a check to pin; None keeps none.
                                            # ValueError when over confidence_floor

    def __post_init__(self) -> None: ...    # ValueError: an id that two records share, two
                                            # readings, two dash rules, or one of each, since
                                            # Assembly.used names a record by its id alone
```

A reading is keyed by file hash, page, box and the text the extraction returned. It is never
keyed by word index, which shifts when the extraction library changes. If the words inside the
box stop joining to `seen`, the reading is stale and blocks. A reading whose digits are not a
transliteration of `seen`, less the mark words that end an `Amount`, is refused
(`transliteration_ok`, MSCH-Q26, VAL-Q28). A `CorrectedReading` has no source, since it reads
OCR words alone. It reads one number word or one glyph as another number, with the sign the
word prints or as the word less its minus (`correction_ok`, section 16.4), and a sum proves it
unless it keeps the sign and every digit OCR saw in a column that declares its decimals
(`keeps_digits`, decision 49). An
`UntestedReading` has a correction's fields and claims no proof: it reads one number as another
(`untested_ok`) where every sum of the cell passes with either (section 16.5, decision 51). It is
a record of its own, so a correction still claims a proof and the gate still asks for it. A
`PanelReading` gives a scanned cell the number that the panel rule took (section 16.6, decision
52). Its readers saw the image, so it may change a digit, a point or a sign, and it may give the
number OCR read. It carries its grade and its other candidates, and it names no reader, since no
person wrote it. The kit applies it, and the gate and a test hold its grade.

```python
# checkedtables/assemble.py
@dataclass(frozen=True, slots=True)
class Assembly:
    table: Table | None            # None when blocking findings make a table impossible
    findings: tuple[Finding, ...]
    used: frozenset[str]           # ids of readings and dash rules that changed a cell
```

```python
# checkedtables/checks/dsl.py
@dataclass(frozen=True, slots=True)
class Exact:
    pass


@dataclass(frozen=True, slots=True)
class PerOperand:
    increment: Decimal             # bound = increment x (1 + n) / 2, strict (tables/checks.py:80-100)


@dataclass(frozen=True, slots=True)
class Absolute:
    bound: Decimal


Tolerance = Exact | PerOperand | Absolute
EXACT = Exact()


def bound_of(tolerance: Tolerance, n_parts: int) -> Decimal:
    match tolerance:
        case Exact():
            return Decimal(0)
        case PerOperand(increment=i):
            return i * (1 + n_parts) / 2
        case Absolute(bound=b):
            return b
        case _:
            assert_never(tolerance)


# Row selectors: a closed union, no flags.
@dataclass(frozen=True, slots=True)
class AllRows:
    pass


@dataclass(frozen=True, slots=True)
class Keys:
    keys: tuple[RowKey, ...]


@dataclass(frozen=True, slots=True)
class Kinds:
    kinds: tuple[RowKind, ...]


@dataclass(frozen=True, slots=True)
class AdditiveRows:
    pass                           # rows whose additivity is ADDITIVE


@dataclass(frozen=True, slots=True)
class Has:
    column: str                    # rows where this cell is printed (from A)


@dataclass(frozen=True, slots=True)
class Except:
    base: "RowSel"
    keys: tuple[RowKey, ...]       # e.g. the reporting-year row (SUPCAP-Q29)


RowSel = AllRows | Keys | Kinds | AdditiveRows | Has | Except


@dataclass(frozen=True, slots=True)
class FirstPresent:
    columns: tuple[str, ...]       # the first printed one; the last must be a required column (from B)


ColumnRef = str | FirstPresent


@dataclass(frozen=True, slots=True)
class CellSel:
    table: TableId
    row: RowKey
    column: str


@dataclass(frozen=True, slots=True)
class FileCellSel:                    # step 8, S8-E: a cell of one file, so two editions compare
    doc_sha256: Sha256
    table: TableId
    row: RowKey
    column: str


CellRef = CellSel | FileCellSel


# Terms of a column sum: a closed union.
@dataclass(frozen=True, slots=True)
class Plus:
    rows: RowSel


@dataclass(frozen=True, slots=True)
class Minus:
    rows: RowSel


@dataclass(frozen=True, slots=True)
class PlusIfPrinted:
    rows: RowSel                   # an operand with no value is dropped (TRANS), but an
                                   # Unreadable one is missing, as under Plus


@dataclass(frozen=True, slots=True)
class PlusLines:                   # step 9 (S9-C): each row adds its children that print a value
    rows: RowSel                   # in the column, or itself where none does (MCITY-Q32); an
                                   # Unreadable child is missing


Term = Plus | Minus | PlusIfPrinted | PlusLines


# The six relations. One class each; the shape test pins every field list.
@dataclass(frozen=True, slots=True)
class RowSum:
    id: str
    total: ColumnRef
    parts: tuple[ColumnRef, ...]
    rows: RowSel = AllRows()
    tolerance: Tolerance | None = None     # None: the CheckSet default
    severity: Severity = Severity.BLOCK


@dataclass(frozen=True, slots=True)
class RowDifference:
    id: str
    minuend: ColumnRef
    subtrahend: ColumnRef
    result: ColumnRef
    rows: RowSel = AllRows()
    tolerance: Tolerance | None = None
    severity: Severity = Severity.BLOCK


@dataclass(frozen=True, slots=True)
class ColumnSum:
    id: str
    total: RowKey
    terms: tuple[Term, ...]
    columns: tuple[str, ...]
    na_excluded: tuple[RowKey, ...] = ()
    tolerance: Tolerance | None = None
    severity: Severity = Severity.BLOCK


@dataclass(frozen=True, slots=True)
class ChildrenSum:
    id: str
    parents: RowSel
    columns: tuple[str, ...]
    na_excluded: tuple[RowKey, ...] = ()
    tolerance: Tolerance | None = None
    severity: Severity = Severity.BLOCK
    total_alone: tuple[str, ...] = ()  # the sparse columns where a total may print over no part


@dataclass(frozen=True, slots=True)
class Ratio:
    id: str
    numerator: ColumnRef
    denominator: ColumnRef
    result: ColumnRef
    scale: Decimal = Decimal(100)
    rows: RowSel = AllRows()
    severity: Severity = Severity.BLOCK
    zero_bases: tuple[ColumnRef, ...] = ()   # the columns that check_all_missing reads beside
                                             # the denominator: where every row prints a dash for
                                             # the result, it warns if all are zero, or if the
                                             # numerator is zero and all have a value (step 12,
                                             # decisions 73 and 74)


@dataclass(frozen=True, slots=True)
class CellsEqual:
    id: str
    left: tuple[CellRef, ...]
    right: tuple[CellRef, ...]
    tolerance: Tolerance | None = None
    severity: Severity = Severity.BLOCK

    def __post_init__(self) -> None: ...   # ValueError: an empty side, a cell named twice
                                           # across the two sides (step 8, S8-A, 65-5), or
                                           # cells that name a file beside cells that name
                                           # none (S8-E)


Check = RowSum | RowDifference | ColumnSum | ChildrenSum | Ratio | CellsEqual


@dataclass(frozen=True, slots=True)
class CheckSet:
    table: str
    checks: tuple[Check, ...]
    default_tolerance: Tolerance
    eras: tuple[str, ...] = ()    # the layouts it runs on; empty is every one (step 12, S12-E)

    def __post_init__(self) -> None:
        relations = [c.id for c in self.checks if not isinstance(c, CellsEqual)]
        firsts = [(c.id, c.left[0]) for c in self.checks if isinstance(c, CellsEqual)]
        if (
            len(relations) != len(set(relations))
            or len(firsts) != len(set(firsts))
            or not {id for id, _ in firsts}.isdisjoint(relations)
        ):
            raise ValueError(f"{self.table}: duplicate check id")

    def add(self, check: Check) -> "CheckSet": ...    # chained; fills tolerance=None from the default


def declare(table: str, tolerance: Tolerance, eras: tuple[str, ...] = ()) -> CheckSet: ...
```

A check that names both a column and a row set, or neither, cannot be built. Each relation is
its own class, so a field that does not apply to it does not exist on it (R1, R2, R3).

A `CellsEqual` result is keyed on its first left cell, as `FailureKey` holds one table, row and
column. Step 8 (S8-A, 64-7 and 67-7) keeps that key, which the checks parquet and every
acknowledgment pin, and refuses the checks whose results would share one: a `CellsEqual` id that
is also a relation's id, and two `CellsEqual` of one id and one first left cell. `CheckSet`
refuses them within a set and `run_checks` across its sets.

A `CellSel` names no file, so its `CellsEqual` runs once in each file. A `FileCellSel` names the
file by its sha, as `Table.doc_sha256` and `FailureKey` do, so a `CellsEqual` of them runs once,
on the files it names, and its result is keyed on the file of its first left cell. That is how
`same_subject_agrees` compares two editions (section 6.4). A `CellsEqual` names a file for every
cell or for none (step 8, S8-E).

```python
# checkedtables/checks/engine.py
class Outcome(StrEnum):
    PASS = "pass"
    FAIL = "fail"                     # all operands numeric, |residual| >= bound (> 0 for Exact)
    MISSING_TOTAL = "missing_total"   # total not numeric, not unreadable, over non-zero parts
    MISSING_OPERAND = "missing_operand"


class Evidence(StrEnum):
    TEXT_LAYER = "text_layer"
    OCR = "ocr"                       # OCR words with no reviewed reading
    REVIEWED = "reviewed"             # a reviewed, a corrected or an untested reading


class CellKind(StrEnum):              # which member of the Cell union an operand was read from
    AMOUNT = "amount"
    DASH = "dash"
    NA = "na"
    BLANK = "blank"
    UNREADABLE = "unreadable"
    TEXT = "text"


@dataclass(frozen=True, slots=True, order=True)
class FailureKey:
    doc_sha256: Sha256
    check_id: str
    table: TableId                    # with its instance part (from A)
    row: RowKey | None                # the total's row
    column: str | None                # the total's column; a RowDifference's or Ratio's result


@dataclass(frozen=True, slots=True)
class Operand:
    table: TableId
    row: RowKey
    column: str
    page: int
    value: Decimal | None             # printed value; None when not numeric
    cell: CellKind
    evidence: Evidence | None         # REVIEWED for a reviewed Amount, else its source;
                                      # None for a cell that is not an Amount


@dataclass(frozen=True, slots=True)
class Result:
    key: FailureKey
    outcome: Outcome
    residual: Decimal | None          # total minus the signed sum of parts, exact; a Ratio's
                                      # is the total minus the scaled quotient. None unless
                                      # the outcome is PASS or FAIL
    bound: Decimal
    total: Operand
    parts: tuple[Operand, ...]
    severity: Severity


@dataclass(frozen=True, slots=True)
class CheckReport:
    results: tuple[Result, ...]       # sorted by key
    findings: tuple[Finding, ...]     # coverage: check_not_evaluated, total_without_parts, ...

    def failures(self) -> tuple[Result, ...]: ...   # FAIL and MISSING_TOTAL
```

`CheckReport.skipped` is gone. A declared check that produces no evaluation is a blocking finding
(change 1, section 8.2).

```python
# checkedtables/checks/acks.py
class AckKind(StrEnum):
    SOURCE_ARITHMETIC = "source_arithmetic"   # printed parts do not add to the printed total
    SOURCE_TYPO = "source_typo"               # one printed cell blank, repeated or misplaced
    SOURCE_OMISSION = "source_omission"       # the total leaves out a printed row
    LAYOUT_EXCEPTION = "layout_exception"     # the relation does not hold by design in this edition
    UNCERTAIN_READING = "uncertain_reading"   # it reads a number whose reading is uncertain, so a
                                              # misreading or the source may be the reason
                                              # (decision 57)


@dataclass(frozen=True, slots=True)
class ExpectedFailure:
    key: FailureKey
    residual: Decimal | None        # None only for MISSING_TOTAL
    page: int                       # page of the total operand
    operands: tuple[tuple[str, str, str, str], ...]   # (table, row key, column, signed printed
                                                 # value), sorted; total first. The table is the
                                                 # operand's TableId as str (step 8, S8-A, 67-1),
                                                 # so a swap of two values between tables at one
                                                 # row and column reopens the failure.
                                                 # No coordinates, so a moved line still
                                                 # matches and a changed operand reopens the failure.
                                                 # The value is the Decimal in fixed point, as
                                                 # "-134", or the CellKind value, as "blank", when
                                                 # there is none. A dash that a rule reads as zero
                                                 # is "0", the value the engine gives it (67-12)

    @staticmethod
    def of(failure: Result) -> "ExpectedFailure": ...   # what a person writes to cover failure


@dataclass(frozen=True, slots=True)
class Acknowledgment:
    id: str
    kind: AckKind
    expects: tuple[ExpectedFailure, ...]
    reason: str
    reviewed_by: str
    reviewed_on: date
    root: str | None = None         # groups one defect repeated across editions

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise ValueError("an acknowledgment needs an id")     # 67-5
        if not self.expects:
            raise ValueError(f"{self.id}: an acknowledgment must name what it covers")


@dataclass(frozen=True, slots=True)
class Gate:
    covered: tuple[tuple[Result, str], ...]          # (failure, acknowledgment id), claimed once
    blocking: tuple[Result, ...]                     # BLOCK failures with no acknowledgment
    findings: tuple[Finding, ...]                    # BLOCK findings in scope (parse, coverage)
    unused: tuple[tuple[str, ExpectedFailure], ...]
    mismatched: tuple[tuple[str, ExpectedFailure, Result], ...]
    double_covered: tuple[Result, ...]               # claimed twice or more
    refused: tuple[tuple[str, ExpectedFailure], ...] # expectations on occurrence-numbered keys

    @property
    def passed(self) -> bool:
        return not (self.blocking or self.findings or self.unused or self.mismatched
                    or self.double_covered or self.refused)
```

The first four kinds say that the failure is the source's, and none of them covers an extraction
error. An extraction error is fixed by a word source or a reviewed reading, never by acknowledging
arithmetic (MSCH-Q27, MSCH-Q28). `UNCERTAIN_READING` covers a failure that may be either, and its
record says so (decision 57).

### 2.2 `datadesk.core` types

```python
# datadesk/core/domain.py
class Stage(StrEnum):
    NONE = "none"
    ADOPTED = "adopted"
    PROPOSED = "proposed"


@dataclass(frozen=True, slots=True, order=True)
class Period:
    start: date
    end: date

    def __post_init__(self) -> None:
        if self.start > self.end:
            raise ValueError(f"period ends before it starts: {self}")

    def holds(self, day: date) -> bool:
        return self.start <= day <= self.end


@dataclass(frozen=True, slots=True, order=True)
class EditionKey:
    series: str                # "qcmr", "collections_city", "birt_sector", "qsmr", ...
    period: Period             # the period the edition reports; BIRT, sales and residency: the
                               # newest year it prints; wage and RTT: the month it runs through;
                               # QCMR: its fiscal quarter, from the quarter's first day to the
                               # printed end, so FY2026 Q4 is 2026-04-01 to 2026-06-30
    stage: Stage = Stage.NONE

    def id(self) -> str: ...   # "qcmr:2023-06-30:none"
    def stem(self) -> str: ... # "qcmr_2023_06_30", the stem of its word fixtures and of its
                               # records file, with no colon; a stage that is not NONE follows


class Via(StrEnum):
    PUBLISHER = "publisher"
    WAYBACK = "wayback"
    MANUAL = "manual"          # hand-entered URL (QSMR-Q01), or a held copy that has no URL


class Holding(StrEnum):
    WHOLE = "whole"            # the publisher's file, byte for byte
    EXCERPT = "excerpt"        # a hand-cut section; only for an edition with no full document (section 16)


@dataclass(frozen=True, slots=True)
class DocumentVersion:
    sha256: Sha256
    edition: EditionKey
    listed_at: str             # sortable: upload stamp or "<listing date>#<position>";
                               # document-finder: the 14-digit upload stamp in the URL path;
                               # the latest of the stamps at which each of its urls joined the
                               # line, so a URL the line already holds, listed again at a later
                               # stamp, changes nothing
    urls: tuple[str, ...]      # every URL that served these bytes, canonical host; () for a
                               # held copy
    title: str                 # listing title, verbatim
    printed_period: Period | None
    supersedes: Sha256 | None  # sha of the earlier version of the same edition; its listed_at
                               # may equal this one's (new bytes behind an unchanged URL)
    via: Via = Via.PUBLISHER
    holding: Holding = Holding.WHOLE


@dataclass(frozen=True, slots=True)
class ArchiveIndex:
    versions: tuple[DocumentVersion, ...]   # sorted by (edition, listed_at, sha256)

    def __post_init__(self) -> None:
        if problem := index_problem(self.versions):
            raise ValueError(problem.message)

    def current(self, edition: EditionKey) -> DocumentVersion | None: ...
        # the edition's version that no other version supersedes
    def by_sha(self, sha: Sha256) -> DocumentVersion | None: ...


def sort_versions(versions: Iterable[DocumentVersion]) -> tuple[DocumentVersion, ...]: ...
def index_problem(versions: tuple[DocumentVersion, ...]) -> Finding | None: ...
    # the rules an index never breaks, each a BLOCK finding: versions sorted by
    # (edition, listed_at, sha256); one sha on one line (content_alias); supersedes names a
    # version of the same edition (supersedes_outside_edition); one version per edition that
    # nothing supersedes (two_current_versions); following supersedes from that version reaches
    # every version of its edition once and then ends, so a version that supersedes itself or a
    # cycle of versions is refused (broken_chain)
```

What this makes impossible:

- identity from a file path (BSALES-Q04, SUPCAP-Q03);
- two editions sharing one set of bytes without a rejection (MSCH-Q01);
- a revision that silently replaces bytes (RTT-Q07);
- an edition whose versions are not one chain from one current version.

```python
# datadesk/core/records.py   (the shell's load_records reads them from TOML, section 3.2)
@dataclass(frozen=True, slots=True)
class WordSourcePlan:
    id: str
    doc_sha256: Sha256
    pages: tuple[int, ...]           # empty means every page; strictly ascending, each from 1
    source: SourceKind
    reason: str                      # the constructor refuses a blank id or reason


class NoteKind(StrEnum):
    PRINTED_PERIOD = "printed_period"     # the file prints another period (QCMR FY14 Q2)
    CUTOFF = "cutoff"                     # last actual month differs from the quarter default
    HEADER_MISPRINT = "header_misprint"   # a caption prints a wrong year (wage 2023_12)
    DROP_LINE = "drop_line"               # one printed line is debris (City 2023-07 orphan)
    HEADER_ILLEGIBLE = "header_illegible" # scan header unreadable; bind by lane order on this page
    HEADER_MISREAD = "header_misread"     # OCR misread words of a scan's header: printed is a run of
                                          # words of one header line as OCR read them, value the same
                                          # count of words as the page prints them (FY2008 Q2)
    BLANK_CELL = "blank_cell"             # a value cell the page prints blank (QPOS-Q21); printed
                                          # is the row's label_printed, value the column's name,
                                          # row its key where the label prints on more than one row
    LABEL_UNREAD = "label_unread"         # OCR read no word of a row's label on a scan (FY2008 Q1);
                                          # value is the label as the page prints it, box its
                                          # place, row the key of its row, and printed is empty


@dataclass(frozen=True, slots=True)
class EditionNote:
    id: str
    kind: NoteKind
    doc_sha256: Sha256
    table: str          # the table of the file it is about (step 8, S8-A)
    page: int | None
    printed: str        # the exact printed text the note is about; must be found or the note fails.
                        # Empty in a LABEL_UNREAD note, for which no page is searched
    value: str          # "2014-03-31", "2009-04", "Oct-Dec 2023"; a CUTOFF note's is "YYYY-MM"
                        # with a month 01 to 12, else ValueError (step 8, S8-D, F076), and
                        # neither year 0 nor December 9999, which scope_for cannot date (S8-G);
                        # a HEADER_MISREAD note's has a word for each word of printed, else
                        # ValueError
    reason: str
    row: RowKey | None = None  # BH-D: the one row a BLANK_CELL note is about, which it names
                               # where its page prints the label on more than one row of the
                               # table; a LABEL_UNREAD note always names its row, and a note of
                               # another kind names none (ValueError)
    box: Box | None = None     # the place of a LABEL_UNREAD note's label, which it always names;
                               # a note of another kind names none (ValueError)


class Turn(IntEnum):                 # the clockwise turn that sets a page with no glyph upright,
    NONE = 0                         # counted from the page as pdfium draws it with the file's
    QUARTER = 90                     # /Rotate applied; the frame is (/Rotate + turn) % 360
    HALF = 180
    THREE_QUARTERS = 270


class Renderer(StrEnum):             # what drew a scan's page for its Textract call
    PDFIUM = "pdfium"                # datadesk ocr --spend
    PYMUPDF = "pymupdf"              # the old repo, whose saved response is imported


@dataclass(frozen=True, slots=True)
class TablePages:
    id: str
    doc_sha256: Sha256
    table: str
    first: int                       # 1-based page numbers in the whole report; the
    last: int                        # constructor refuses first < 1 and last < first
    turn: Turn                       # read only for a page with no glyph; the constructor
                                     # refuses a value that is not a Turn (step 7, S7-D)
    reason: str                      # "scan; no text to find the TABLE P-1 band"
    other_turns: tuple[tuple[int, Turn], ...] = ()  # each page of the run that lies another way
                                     # than turn, strictly ascending; the constructor refuses a
                                     # page that is not the table's and one that takes the
                                     # run's turn
    pages: tuple[int, ...] = ()      # every page of a table on more than one run, strictly
                                     # ascending from first to last, as the constructor checks
    render: Renderer = Renderer.PDFIUM  # the constructor refuses a turn on a PYMUPDF page

    @property
    def numbers(self) -> tuple[int, ...]: ...       # pages, or first to last with none listed
    def turn_of(self, page: int) -> Turn: ...       # the page's own turn, or the run's


@dataclass(frozen=True, slots=True)
class GlyphNames:                    # what the codes of one font of one file draw, as datadesk
                                     # glyphs prints it (QPOS-Q38)
    id: str
    doc_sha256: Sha256
    font: str                        # the name as the file writes it, subset tag included
    like: tuple[Sha256, ...]         # the files that the names come from
    names: tuple[tuple[int, str], ...]  # code and text, strictly ascending by code
    reason: str                      # the constructor refuses a blank id or reason, no like
                                     # file, no name, a code below 0, and a text that is empty
                                     # or holds "(cid:"


@dataclass(frozen=True, slots=True)
class DashRuleRecord:                # one [[dash_rule]] (step 9, S9-C). The kit's DashRule names
    doc_sha256: Sha256               # no file, since CellRecords holds one document's rules
    rule: DashRule


@dataclass(frozen=True, slots=True)
class RecordsFile:                   # one file data/records/<series>/<stem>.toml
    stem: str                        # names its edition, as EditionKey.stem writes it
    word_sources: tuple[WordSourcePlan, ...]
    table_pages: tuple[TablePages, ...] = ()
    notes: tuple[EditionNote, ...] = ()
    readings: tuple[CellReading, ...] = ()    # [[reading]], [[correction]] and [[untested]]
    glyph_names: tuple[GlyphNames, ...] = ()
    dash_rules: tuple[DashRuleRecord, ...] = ()       # step 9, S9-C
    expected_tables: tuple[ExpectedTables, ...] = ()  # step 12, S12-C (section 18.3)


@dataclass(frozen=True, slots=True)
class RepoRecords:                   # every records file of the checkout, in path order
    files: tuple[RecordsFile, ...]


@dataclass(frozen=True, slots=True)
class EditionRecords:
    word_sources: tuple[WordSourcePlan, ...]
    readings: tuple[CellReading, ...]
    notes: tuple[EditionNote, ...]
    table_pages: tuple[TablePages, ...]
    glyph_names: tuple[GlyphNames, ...] = ()
    dash_rules: tuple[DashRuleRecord, ...] = ()
    expected_tables: tuple[ExpectedTables, ...] = ()

    def of_tables(self, tables: frozenset[str]) -> "EditionRecords": ...
        # the word sources and the glyph names, which hold for the whole file, and the table
        # pages, notes, readings, dash rules and lists of statements of these tables (step 8, S8-A)


@dataclass(frozen=True, slots=True)
class AcksFile:                      # one file data/acks/<dataset>/<stem>.toml
    dataset: str                     # the release dataset whose gate matches it, its folder
    stem: str                        # names its edition, as EditionKey.stem writes it
    acknowledgments: tuple[Acknowledgment, ...]
```

`RecordsFile` and `EditionRecords` hold `word_sources` from step 7's S7-A, `table_pages` from
S7-D, and `notes` and `readings` from S7-E, each after `word_sources` with the default `()`.
Decision 36 adds `[[correction]]`, whose `CorrectedReading`s join the readings, and decision 51
adds `[[untested]]`, whose `UntestedReading`s join them. Decision 52 adds `[[panel]]`, whose
`PanelReading`s join them too.
The report of September 30, 2026 adds `[[glyph_names]]`, and step 9 (S9-C) `[[dash_rule]]`, which
omits `rows` when it holds for every row of its table. Step 12 (S12-C) adds `[[expected_tables]]`.
From step 8 (S8-A) one file may print several tables, so `[[table_pages]]`, `[[note]]`,
`[[reading]]`, `[[correction]]`, `[[untested]]`, `[[panel]]`, `[[dash_rule]]` and
`[[expected_tables]]` each name their table in `table`.
A `[[word_source]]` and a `[[glyph_names]]` name none, since the file is read once for all its
tables.
Each other kind of record joins them with its reader, at the pull request that writes the
first record of the kind (`docs/plans/step-07.md`, shape 1). The acknowledgments are kept
apart, in `data/acks/<dataset>/<stem>.toml` (section 8.4): no parse reads them, and a gate
takes those of its own dataset and edition. S7-G reads each file as an `AcksFile`, and
`RepoSnapshot.acks` holds them.

`TablePages` exists because of decision 1 (section 16). The archive holds whole reports only. The
code that finds a table's pages by its header band must work on the FY2022-on QCMR reports, which
have a text layer. For older reports, above all the scans, a record names the pages instead. The
parser then skips the search, and `plan_parse` sends only the declared pages of a scan to OCR
(`ocr_pages`, section 3.2). A wrong range is caught by the row schema and the checks, as any
other misread would be. An unused record blocks, like every record. From step 8 (S8-F) each of
the 26 scanned QCMR reports also declares the two pages of Table O-2 and its two cash pages, one
record for each table, 104 pages beside Table P-1's 52, and each table waits for its own pages
alone.

`turn` exists because a scan has no glyph whose matrix could say which way its page lies
(`docs/plans/step-07.md`, fact 18). It is the clockwise quarter turns that set the page upright
as pdfium draws it with the file's `/Rotate` applied, so the page's frame is `/Rotate` plus
`turn`, modulo 360. It is read by eye from the page drawn with that turn. FY2011 Q2 pages 34
and 35 hold `/Rotate 270` and lie on their side as drawn, so their turn is 90 and their frame is
0, the page drawn with no rotation. A page with glyphs takes its frame from them (section 4), so a
record's turn applies to a page with no glyph alone, and `render` refuses any turn but
`Turn.NONE` on a page with glyphs, so a turn is never silently passed over.

`other_turns` exists because one table may lie two ways. In the report of March 31, 2007, pages 24,
31 and 34 of Table O-3 lie a quarter turn from the nine others, and cash page 71 lies upside down to
page 72. In the report of June 30, 2007, pages 35 and 36 of Table O-3 lie a quarter turn from the
ten others. A file and table have one record, so the record keeps the turn of its run and names each
page that differs, as `other_turns = { 24 = 90, 31 = 90, 34 = 90 }`. A record whose pages all lie
one way leaves the key out.

`pages` exists because the two tables of the Budget in Brief's fund statements take turns. FY2011
prints its fund summaries on pages 22, 24, 36 and twelve more, with its revenue schedules between
them (`docs/plans/step-11.md`, fact 3). A record for each run would take about 150 records. Such a
record lists every page of its table, and `declared_run` refuses it, since a `PageRun` from its
first page to its last would hold the other table's pages. Its parser reads `numbers`.

`render` exists because the old repo paid Textract for every page of the five Budget in Brief scans,
and drew each with PyMuPDF (fact 4 of that plan). A record with `render = "pymupdf"` takes those
responses, which `datadesk ocr --saved` imports (section 4.3). PyMuPDF drew each page with its
`/Rotate` alone, so such a record takes no turn. A record that leaves both keys out reads as it did
before step 11, and its envelopes keep their keys.

`GlyphNames` exists because eight fonts of the report of September 30, 2026 do not say which
characters they draw (QPOS-Q38). Each is a Type0 font with the encoding `Identity-H`, an identity
`CIDToGIDMap`, an embedded TrueType program and no `ToUnicode` map, so a code is the number of a
glyph in that program and nothing in the file names the character. The City's reports of March 31
and June 30, 2026 print the same glyphs from fonts that have a map. A code takes the text that such
a like font gives it when the font has the same name less its subset tag, when the two programs
hold the same glyph there, its `glyf` record, its advance width and the record of each of its parts,
and when no such font gives the code another text (`propose_names`, section 3.2). Any other code
keeps no name, and its cell is `Unreadable` with `font_code`. The rule reads no vocabulary, no sum
and no offset, and no person types a name: `datadesk glyphs` prints the records and a held test runs
the rule again (`docs/plans/fy2027-q1.md`, "The names"). So each name is one that the publisher gave
the same drawing, and hard rule 4 holds. A repost of the file has another sha256, and no record
names it.

`ERA_OVERRIDE` from design C is gone. A date outside an era's expected range is fixed by widening
the range in code, which is a reviewed change (R1, R3 regrowth finding).

#### Column vocabulary

The old repo described columns with a short flat list of roles in `config/semantics.yml`. A
printed column the list had no word for was filed under the nearest role. QCMR O-2 has three
printed columns under `budget_estimate` (QOBL-Q34). Budget in Brief has two or three change
columns under `increase_decrease` (BIB-Q33). All eight BIRT columns were `year_actual`, and the
year was overwritten afterwards (BSALES-Q24). Period windows went into table names: five wage
subsets and twelve realty transfer subsets (WAGE-Q27, RTT-Q46).

The first version of this design gave each column a name, unit, scale and year, and left
`measure` as a free string. The sketches in section 5 set it to the column name. That left three
defects:

- Nothing said what kind of number a column holds in words that mean the same in every table.
- Section 6.4 picked the canonical value as "the newest edition that prints this (row key,
  measure, value period)". With the measure equal to the column name, a prior-year column never
  matched the earlier edition's current column, so the rule could not work as written. The
  cross-edition checks had the same problem.
- `qcmr_cash.mark_actuals` computed which cash months are actual, and no field of the release row
  carried the answer. `WindowKind` and `MeasureSet` were used in signatures and defined nowhere.

A column is now described by parts drawn from closed lists.

| Part | Question it answers | Values |
|---|---|---|
| kind | What sort of number is it? | actual, budget, projection |
| version | Which budget? | adopted, revised, proposed, target |
| window | What span does it cover? | month, quarter, fiscal year to date, calendar year to date, fiscal year, calendar year, tax year |
| year, month | Which one? | whole years back from the edition; a fiscal month for a column of a month grid |
| quantity | What does it count, if not what the table mainly counts? | 14 values, such as encumbrances, accruals, transactions |
| dims | Which slice does the column carry? | fund, residency, tax base |
| how, of | For a column the publisher computed: how, and from which columns? | difference, percent change, ratio, share, annual growth |

"As of a date" is not a window. `Basis` already says whether a value is a flow or a level, and a
level is read at the end of its window. A second way to say it would allow contradicting pairs.
`Offset` and `Calendar` are gone for the same reason: the window says whether a year is fiscal,
calendar or a tax year, so `year` is a plain count of years back.

```python
# datadesk/core/vocab.py: the closed lists. No table logic.
class Kind(StrEnum):
    ACTUAL = "actual"            # a recorded result
    BUDGET = "budget"            # an authorized or planned amount; always has a Version
    PROJECTION = "projection"    # the publisher's forecast for a window that has not closed


class Version(StrEnum):
    NONE = "none"                # every column that is not a budget
    ADOPTED = "adopted"          # as first enacted: "Adopted", "Original"
    REVISED = "revised"          # as changed after adoption, at the edition's date: "Final", "Revised"
    PROPOSED = "proposed"        # the Mayor's proposal, before Council acts
    TARGET = "target"            # the administration's target: "Target Budget", "YTD Target Plan"


class Window(StrEnum):
    MONTH = "month"
    QUARTER = "quarter"
    FISCAL_YTD = "fiscal_ytd"        # July 1 to the end of the edition's period
    CALENDAR_YTD = "calendar_ytd"    # January 1 to the end of the edition's period
    FISCAL_YEAR = "fiscal_year"
    CALENDAR_YEAR = "calendar_year"
    TAX_YEAR = "tax_year"            # BIRT


class How(StrEnum):
    DIFFERENCE = "difference"            # of[0] minus each later operand
    PERCENT_CHANGE = "percent_change"    # 100 x (of[0] - of[1]) / of[1]
    RATIO = "ratio"                      # 100 x of[0] / of[1]
    SHARE = "share"                      # 100 x part / whole; of[0] is the column that holds the whole
    ANNUAL_GROWTH = "annual_growth"      # compound yearly rate from of[1] to of[0]


class Dim(StrEnum):
    FUND = "fund"                # a registry fund id, or ALL
    RESIDENCY = "residency"      # resident, nonresident, ALL
    TAX_BASE = "tax_base"        # net_income, gross_receipts, ALL


class Quantity(StrEnum):         # set on a column that counts something other than its table's main quantity
    OBLIGATIONS = "obligations"                  # expenditures plus encumbrances (capital tables)
    EXPENDITURES = "expenditures"
    ENCUMBRANCES = "encumbrances"
    NOT_FINANCED = "not_financed"                # capital authorizations with no financing yet
    ENCUMBERED_AUTHORIZATIONS = "encumbered_authorizations"
    AUTHORIZATIONS_MERGED = "authorizations_merged"
    CASH = "cash"                                # cash received, before accruals (collections June close)
    BUDGET_BASIS = "budget_basis"                # as the budget counts it: revenue is cash plus accruals and any
                                                 # Not Accrued, obligations cash plus vouchers payable, encumbrances
                                                 # and any Mergers (the scans of FY2007 to FY2010)
    ACCRUALS = "accruals"                        # accrued to the year, not yet cash
    NOT_ACCRUED = "not_accrued"                  # QCMR cash, FY2017 on
    VOUCHERS_PAYABLE = "vouchers_payable"
    MERGERS = "mergers"                          # QCMR cash expense grid, FY2007 to FY2010
    TRANSACTIONS = "transactions"                # recorded deed transfers ("Records")
    ACCOUNTS = "accounts"                        # taxpayer accounts or filers


ALL = "all"
DIM_VALUES: MappingProxyType[Dim, tuple[str, ...]]   # RESIDENCY and TAX_BASE; FUND is checked against the registry
DEFINITIONS: MappingProxyType[str, str]              # "kind.actual" -> one line, for the release manifest
```

Step 5 wrote the 37 lines of `DEFINITIONS`. The lines of five `Quantity` members,
`encumbered_authorizations`, `authorizations_merged`, `not_accrued`, `vouchers_payable` and
`mergers`, name the caption that prints the column, since their meaning is provisional until
their table is built (section 17.3). The release manifest publishes the 37 lines and a 38th,
`DERIVED_DEFINITION` of `release/rows.py`, for the kind `derived` (section 3.3).

```python
# datadesk/core/measures.py
class Basis(StrEnum):
    FLOW = "flow"      # amount over the window
    POINT = "point"    # level at the end of the window (positions, balances)


Dims = tuple[tuple[Dim, str], ...]


@dataclass(frozen=True, slots=True)
class Stated:                          # a number the publisher reports
    kind: Kind
    window: Window
    year: int = 0                      # whole years back from the edition's own window: 0, -1, -2, -3
    version: Version = Version.NONE
    month: int | None = None           # fiscal month 1 to 12 (July is 1), for a month column of a grid
    quantity: Quantity | None = None   # None: the table's main quantity; the row says which line
    dims: Dims = ()

    def __post_init__(self) -> None:
        if (self.kind is Kind.BUDGET) != (self.version is not Version.NONE):
            raise ValueError("a budget column has a version, and only a budget column has one")
        if self.month is not None and self.window is not Window.MONTH:
            raise ValueError("only a month column names a fiscal month")
        if self.month is not None and not 1 <= self.month <= 12:
            raise ValueError(f"fiscal month {self.month} is not 1 to 12")
        if self.year > 0:
            raise ValueError("a column never reports a later year than its edition")


@dataclass(frozen=True, slots=True)
class Derived:                         # a number the publisher computed from other printed columns
    how: How
    of: tuple[str, ...]                # operand columns of the same table, in the order `how` reads them;
                                       # a difference takes two or more: of[0] minus each later one
    dims: Dims = ()                    # for a share: which part of the whole; for a difference: which
                                       # part of it, where the table prints no operand of that part
                                       # (the residency summary, step 10, S10-C)
    dated_by: str | None = None        # the operand whose window and period the column is published
                                       # under; None when every operand covers one window and period

    def __post_init__(self) -> None:   # a difference takes two or more operands, a share one,
        ...                            # and the other three ways two each; dated_by is one of `of`


@dataclass(frozen=True, slots=True)
class NotPublished:                    # read and checked, never written to a release
    reason: str


Meaning = Stated | Derived | NotPublished


@dataclass(frozen=True, slots=True)
class MeasureSpec:
    column: str
    meaning: Meaning
    unit: str             # "USD", "positions", "fte", "transactions", "accounts", "percent"
    scale: Decimal        # published value = printed x scale (1, 1000, 1000000)
    basis: Basis
    repeats: str | None = None   # step 8, S8-A (shape 11): the monthly column that this annual
                                 # column prints again; the catalog rules then let the two
                                 # share a description under an exact check that holds them
                                 # equal, and select_canonical marks the monthly cell (S8-G).
                                 # ValueError when it names its own column


@dataclass(frozen=True, slots=True)
class RowMeasure:
    match: tuple[tuple[str, str], ...]   # key parts a row must carry: (("metric", "positions"),)
    column: str
    spec: MeasureSpec                    # replaces the column's spec on every matching row (change 12)

    def __post_init__(self) -> None:     # spec.column != column raises ValueError (step 8)
        ...


@dataclass(frozen=True, slots=True)
class MeasureSet:
    columns: tuple[MeasureSpec, ...]
    rows: tuple[RowMeasure, ...] = ()


@dataclass(frozen=True, slots=True)
class Scope:                           # what a description may depend on besides the era; no cell values
    edition: EditionKey                # period and stage
    table: TableId                     # instance parts: fund, zone, window, tax year
    printed: frozenset[str]            # names of the era's columns printed in this table
    actual_through: date               # last day of recorded results: the period end unless a CUTOFF note says so


@dataclass(frozen=True, slots=True, order=True)
class Subject:                         # what a stated value is about, apart from edition, table and column name
    kind: Kind
    version: Version
    quantity: Quantity | None
    dims: Dims                         # sorted, so one set of slices given in two orders is one subject
    unit: str                          # added after the Codex review: counts never meet dollars
    start: date | None                 # None for a point value: only the date matters
    end: date
```

What these make impossible:

- a budget column with no version, or a version on a column that is not a budget;
- a derived column that does not name what it was computed from;
- a derived column whose operands cover two periods and that names none to date it;
- a published column with no description: the only other choice is `NotPublished`, which carries
  a reason and produces no release rows;
- a description that depends on a cell value, because `Scope` holds none.

A table module's `measures(era, scope)` returns a `MeasureSet`. Most tables ignore the scope.
Five need one fact from it:

| Table | What the description depends on | Scope field |
|---|---|---|
| Budget in Brief | the Budget column is adopted in an adopted book and proposed in a proposed one | `edition.stage` |
| Wage by industry | the window the table title names | `table` |
| BIRT | the page's leading tax year | `table` |
| QCMR cash | months through the cutoff are actual, later months are projections (QCASH-Q41) | `actual_through` |
| Collections | remaining and percent collected use the revised budget when the edition prints it (MSCH-Q32) | `printed` |

`scope_for` builds the scope once per parsed table from the document version, the table id, the
printed-column flags and the edition's notes. It replaces `qcmr_cash.mark_actuals`. It reads only
the `CUTOFF` note of its own file and table, and returns its id. A parser adds that id to its used
set only when its measures read `actual_through`, as the four cash tables' do, so a `CUTOFF` note
of a table whose measures never read it still blocks as unused (step 8, S8-D, F081).
`plan_release` reads the same notes, so a release row is dated as its check was.

The cash 13th column is the annual sum on flow rows. Opening Balance and CLOSING BALANCE are
levels in every column (QCASH-Q37, Codex review). A month's opening balance is dated at the end of
the month before, so it matches that month's close, and July's is last June's close. Row
overrides on `line=opening_balance` and `line=closing_balance` say so. O-3 does the same for its
`metric=positions` rows, which print counts under dollar headers. Two overrides of one column
must disagree on some key part, so no cell matches two.

`subject_of` turns a stated column and a scope into a `Subject`: kind, version, quantity,
dimensions and dates. It sorts the dimensions, and `description` sorts them too, so two columns
that give one set of dimensions in two orders are one subject and one description (F084). The
window is left out, so a fiscal year to date that ends June 30 and a
prior-year actual for the same fiscal year are one subject. A point value keeps only its end
date, so a quarter-end count on June 30 and next year's "Year-End Actual" are one subject.
`select_canonical` and the cross-edition checks group by subject (section 6.4).

The lists and types above were written as running Python in `final/vocab/`, and every in-scope
column was declared with them: 272 columns in 23 column sets and 40 layouts, evaluated for 72
sample editions (`final/vocab/COLUMNS.md` lists each one). The tests of section 11.2 pass on
them. Four deliberate mistakes fail: Target Budget described like Adopted Budget, two Budget in
Brief change columns with the same operands, an operand that is not a column, and a budget with
no version. The 35 QSMR columns declared from the two editions read needed no new list member.

Limits of that run. The column lists come from the dossiers, not from the PDFs. 47 of the 272
descriptions are provisional (section 17.3). The Codex review found five descriptions wrong
against the printed pages (section 18.1), which shows the tests check consistency and not print. Two columns are `NotPublished`. Six captions are a
judgment between two readings (section 16, decision 11).

```python
# datadesk/core/context.py
@dataclass(frozen=True, slots=True)
class RepoSnapshot:                        # what gather_repo reads from the checkout (section 4)
    catalog: SourceCatalog
    index: ArchiveIndex
    registry: Registry
    rows: tuple[RowSchemaSource, ...]      # each table's row schema, before schema_for narrows it
    records: RepoRecords                   # every records file, held to the index (step 7, S7-A)
    acks: tuple[AcksFile, ...] = ()        # every acknowledgments file, held to the index (S7-G)


@dataclass(frozen=True, slots=True)
class Refused:                             # what a loader or gather_repo gives for text it refuses
    findings: tuple[Finding, ...]          # never empty, every one BLOCK


@dataclass(frozen=True, slots=True)
class ParseContext:
    version: DocumentVersion
    schemas: tuple[RowSchema, ...]         # narrowed to this edition by schema_for(), one per table
    registry: Registry
    cell_records: CellRecords
    notes: tuple[EditionNote, ...]         # for this sha only
    table_pages: tuple[TablePages, ...]    # for this sha only
    # the constructor refuses two schemas of one table, and a note, a TablePages record or a
    # reading of another sha

    @property
    def period(self) -> Period: ...        # version.edition.period, named once
    @property
    def fiscal_year(self) -> int: ...      # fiscal_year_of(period.end)
    def schema(self, table: str) -> RowSchema: ...   # KeyError for a table it holds no schema of


@dataclass(frozen=True, slots=True)
class Parsed:
    tables: tuple[Table, ...]
    cuts: tuple[CutPages, ...]             # each table's cut, kept for the ink ledger; the
                                           # constructor refuses a table with no cut, and a cut
                                           # with a word of another file than its table's (F069)
    findings: tuple[Finding, ...]
    used: frozenset[str]                   # record ids that changed a cell or a line


@dataclass(frozen=True, slots=True)
class Failed:
    findings: tuple[Finding, ...]          # at least one BLOCK, which the constructor checks


ParseResult = Parsed | Failed


@dataclass(frozen=True, slots=True)
class Waiting:                             # a table of a scan that no parser read (step 7, S7-D)
    pages: tuple[OcrPage, ...]             # its declared pages with no archived envelope; never
                                           # empty, which the constructor checks


@dataclass(frozen=True, slots=True)
class ParsedDocument:                      # what run_parse_job gives, or plan_parse for a wait
    version: DocumentVersion
    table: str                             # the TABLES entry whose parser ran
    doc: Document                          # the words it read, which provenance reads again;
                                           # a table that waits holds its file with no page
    result: ParseResult | Waiting
    # the constructor refuses words or a table of another file than version, and a table of
    # another name
    @property
    def tables(self) -> tuple[Table, ...]: ...   # a Parsed result's tables; none for Failed
```

A record that was passed in and not used becomes a BLOCK finding `unused_record`. This is one
rule for every record type (from A). It is the lesson of the retired 2022-07 acknowledgment
(MCITY-Q47).

```python
# datadesk/core/tables/catalog.py: the one static list of tables (change 14)
@dataclass(frozen=True, slots=True)
class TableEntry:
    name: str                                            # "qcmr_positions"
    dataset: str                                         # release dataset it feeds
    series: str                                          # EditionKey.series of its documents
    parse: Callable[[Document, ParseContext], ParseResult]
    checks_for: Callable[[str, Period], CheckSet]        # (era name, period): never the parsed table
    eras: tuple[Era, ...]
    measures: Callable[[Era, Scope], MeasureSet]         # column descriptions and row overrides
    cross_checks: Callable[[Sequence[Table]], CheckSet] | None = None
        # checks between a family's tables in one file, from which tables they are; the cash
        # tables share qcmr_cash.cross_checks, and check_all runs it once an edition (S8-E)
    pinned_floor: float | None = None
        # decision 46: 0 for Table O-2, Table O-3 (S8-H, a choice of the build) and the four
        # cash tables, whose numbers under the floor keep their values until a check pins
        # each; None keeps every such word for a reading
    printed_on: Callable[[Document], frozenset[int]] | None = None
        # step 10 (S10-C): the pages of a file whose titles name the table, for a table that
        # some files of its series lack; None for a table that every file prints
    series_id: Callable[[TableId], TableId] | None = None
        # step 10 (S10-C): the table's lines across editions, for a table whose instance holds
        # its year, or that takes another name in another form; None where the id names them
    listed_as: Callable[[Table, CutPages], str] | None = None
        # step 12 (S12-C): a parsed table as an ExpectedTables record lists it (section 18.3),
        # for a table whose statements a record lists; None for every other


TABLES: tuple[TableEntry, ...] = (
    TableEntry("qcmr_positions", "qcmr_positions", "qcmr", qcmr_positions.parse,
               qcmr_positions.checks_for, qcmr_positions.ERAS, qcmr_positions.measures),
    TableEntry("qcmr_obligations", "qcmr_obligations", "qcmr", qcmr_obligations.parse,
               qcmr_obligations.checks_for, qcmr_obligations.ERAS, qcmr_obligations.measures),
    # ... one entry per published table; QSMR entries are added in the last build step
)


def entry(name: str) -> TableEntry: ...       # linear search; KeyError names the table
def series_of(table: TableId) -> TableId: ...    # its entry's series_id of it, or the id itself
```

`TABLES` is a tuple literal. Importing the module runs no code beyond building it. There is no
dispatch by module-name string and no `PARSER_REVISION`. Step 5 built `TableEntry` without
`checks_for`, and step 6 added it with the check DSL, the first step whose check names a check.

```python
# datadesk/core/registry/model.py
class EntityKind(StrEnum):
    DEPARTMENT = "department"
    FUND = "fund"
    CLASS = "class"
    TAX = "tax"
    GROUP = "group"


@dataclass(frozen=True, slots=True)
class Dated:
    value: str
    first_fy: int | None
    last_fy: int | None
    tables: tuple[str, ...] = ()      # a name's tables; empty holds in every table (S8-B)


class Residual(StrEnum):
    NO = "no"
    YES = "yes"           # "All Other Sectors", "Unclassified", "Other Funds"


@dataclass(frozen=True, slots=True)
class Entity:
    id: str
    kind: EntityKind
    names: tuple[Dated, ...]          # official names with fiscal-year ranges
    codes: tuple[Dated, ...] = ()     # department numbers, fund codes, class codes
    parents: tuple[Dated, ...] = ()   # parent id with a year range (QOBL-Q15: Sanitation)
    members: tuple[str, ...] = ()     # GROUP only: "City Rep. / Commerce"
    residual: Residual = Residual.NO


class RelationKind(StrEnum):
    MERGED_INTO = "merged_into"
    SPLIT_FROM = "split_from"
    REPORTED_UNDER = "reported_under"


@dataclass(frozen=True, slots=True)
class Relation:
    kind: RelationKind
    source: str
    target: str
    first_fy: int
    last_fy: int | None
    fund: str | None
    evidence: str


@dataclass(frozen=True, slots=True)
class Alias:
    entity: str
    label: str                        # printed form
    tables: tuple[str, ...]           # never empty: an alias always has a table scope
    first_fy: int | None
    last_fy: int | None
    editions: tuple[Sha256, ...] = ()   # doc shas; required for OCR damage, one-edition misprints
                                        # and a spelling that changes inside a fiscal year


@dataclass(frozen=True, slots=True)
class Registry:
    entities: tuple[Entity, ...]
    relations: tuple[Relation, ...]
    aliases: tuple[Alias, ...]


@dataclass(frozen=True, slots=True)
class LookupScope:
    table: str
    fiscal_year: int                  # of the edition's period end
    edition: Sha256                   # the file, which an alias with editions must name


class MatchedBy(StrEnum):
    NAME = "name"
    ALIAS = "alias"
    CODE = "code"                     # resolve_fund alone: no fund has the banner's name


@dataclass(frozen=True, slots=True)
class Resolved:
    entity_id: str
    via: MatchedBy                    # NAME when the label is a name and an alias of the entity
    conflict: str | None = None       # a fund banner whose name and code disagree (name wins)


@dataclass(frozen=True, slots=True)
class Unknown:
    label: str


@dataclass(frozen=True, slots=True)
class Ambiguous:
    label: str
    candidates: tuple[str, ...]


Resolution = Resolved | Unknown | Ambiguous
```

Step 5 builds every type above but the five of a resolution, which joined `resolve` at step 11
with the Budget in Brief obligation history (BH-C). `via` is a `MatchedBy` and not a `str`, by
the type rule (`docs/principles.md`, section 8).

What this makes impossible:

- a global alias, because an `Alias` always names its tables;
- an OCR misprint that captures rows in other editions, because it names its editions;
- a null id that looks like a match;
- a department that is a parent in one year and a division in another without a dated record.

```python
# datadesk/core/vintage.py
class VintagePolicy(StrEnum):
    ALL_VINTAGES = "all_vintages"          # QCMR, collections, BiB, supplemental, QSMR
    NEWEST_COVERING = "newest_covering"    # BIRT, wage residency (step 10, S10-C)
    CURRENT_COLUMN = "current_column"      # sales, RTT, wage by industry (step 10, S10-C)
```

```python
# datadesk/core/release/proof.py
class Proof(StrEnum):
    ARITHMETIC = "arithmetic"          # text-layer or reviewed cell in a PASS; says nothing about binding
    OCR_ARITHMETIC = "ocr_arithmetic"  # OCR cell in a PASS, a zero dash too: totals tie, digits not
                                       # proven (change 4)
    ACKNOWLEDGED = "acknowledged"      # in a covered failure and no open one; wins over a PASS
    UNCHECKED = "unchecked"


CellAt = tuple[TableId, RowKey, str]   # table, row key, column


@dataclass(frozen=True, slots=True)
class CellProof:
    proof: Proof
    check_ids: tuple[str, ...]     # the checks with a PASS that reads the cell, sorted, each once
    ack_ids: tuple[str, ...]       # the acknowledgments of covered failures that read it, sorted


ProofMap = MappingProxyType[CellAt, CellProof]   # one for each Amount cell
```

```python
# datadesk/core/release/rows.py
DERIVED = "derived"                    # the kind of a derived column's rows, outside Kind
DERIVED_DEFINITION = "A value the publisher computed from other values, as how and derived_from say."


class BoundBy(StrEnum):
    CAPTION = "caption"                # the lane's printed caption matched the column spec
    POSITION = "position"              # lane order only: a HEADER_ILLEGIBLE note, or a page with no caption
    DECLARED = "declared"              # TablePages record chose the pages


class EntityStatus(StrEnum):
    LINKED = "linked"
    UNKNOWN = "unknown"                # registry Unknown (section 7.3)
    NONE = "none"                      # a total, a Civilian row


@dataclass(frozen=True, slots=True)
class ReleaseRow:
    dataset: str
    edition_id: str                # EditionKey.id(): "qcmr:2024-06-30:none"
    doc_sha256: Sha256
    table: str
    table_instance: str            # "fund=phl_fund_general"; empty for a table printed once
    row_key: str                   # str(RowKey): "breakdown=civilian|dept=phl_dept_police"
    row_kind: RowKind
    label_printed: str             # the label's words, marks kept, line number dropped
    marks: str                     # the label's marks in print order, joined by a space
    entity_id: str | None
    entity_status: EntityStatus    # LINKED or NONE in a closed table
    column: str
    caption_printed: str           # Column.caption
    kind: str                      # a Kind value, or DERIVED; any other raises ValueError
    version: Version               # NONE unless kind is budget
    window: Window
    quantity: Quantity | None      # set when the column counts something other than the table's main quantity
    dims: str                      # "fund=phl_fund_general", sorted and joined by "|"; empty when the column carries none
    how: How | None                # derived columns only
    derived_from: str | None       # derived columns: the operand columns joined by ",", "adopted_total,actual_total"
    value: Decimal | None          # printed x scale, exact in a context the function owns; 0 for a Dash that means zero; None for any other cell
    printed: str | None            # verbatim cell text; None for a blank cell (step 7, S7-E) and
                                   # for a cell that OCR read no word in, whose review_id names
                                   # its record
    mark_meaning: str | None       # "zero" or "no_value" for a Dash, "not_applicable" for an N/A or a spreadsheet error, else None (step 9, S9-C)
    unit: str
    scale: Decimal
    value_year: int                # the period end's fiscal year for quarter (decision 25), fiscal_ytd and fiscal_year; its calendar year for the other windows
    period_start: date
    period_end: date
    basis: Basis
    reading: Reading
    review_id: str | None          # the reading that gave the value or the dash, or accepted the
                                   # cell as null
    page: int
    box: str                       # "x0,top,x1,bottom" rounded to 0.01 pt; for a blank cell,
                                   # its lane across its row's line
    word_source: SourceKind
    proof: Proof
    bound_by: BoundBy
    check_ids: str                 # CellProof.check_ids joined by ","
    ack_ids: str                   # CellProof.ack_ids joined by ","
    is_canonical: bool
    # __post_init__: ValueError for a kind outside Kind and DERIVED, and for an optional text
    # field that is "" rather than None
```

The row carries what a reader needs to open the page and see the number (VAL section 6.1). That
is the file hash, page, box, source, method and proof. It also carries the column's description
in the vocabulary of section 2.2, so a reader filters on `kind`, `version` and `window` and never
on a column name. A derived column's kind is `derived`, outside `Kind`, and its version is `none`.
It is published under the window, `value_year` and period of the stated column that `dated_as`
gives: the operand that `dated_by` names, followed to a stated column, or the first operand when
every operand covers one window and period. Table P-1's `over_under`, the adopted budget less the
month-end actual of the same fiscal year, takes the quarter of `actual_total` (decision 27). A
change from an earlier period to a later one is dated at the later period, and an actual as a
percent of its budget is dated by the actual (decision 28). `NotPublished` columns produce no
rows.

## 3. The functional core

The core never opens a file, a socket or a process. It never reads the clock, the environment or
a random source. It holds no module-level mutable state and fills no registry at import time.
Module constants are tuples, frozen dataclasses or `MappingProxyType`. It does no logging; it
returns findings. Every function below is pure and deterministic, and sorts any collection before
returning it.

### 3.1 `checkedtables`

```python
# checkedtables/text.py
def normalize_space(s: str) -> str: ...
    # NBSP, thin spaces, U+2010 and U+2011 hyphens, spaced hyphens -> one form; collapse runs.
    # Every Unicode space is a plain space, U+2010 and U+2011 are "-", a hyphen between two
    # letters loses the spaces around it, and the ends are trimmed.
def normalize_label(s: str) -> str: ...
    # casefold, & -> and, punctuation -> a space except a comma or point between two digits,
    # normalize_space ("Delivery/couriers" -> "delivery couriers", as entities.py:95 did)
def squash(norm: str) -> str: ...
    # remove spaces; matches kerning gaps such as "truc k" and "LI QUOR"
def parse_label(prefix: Sequence[Word], words: Sequence[Word]) -> Label: ...
    # Decision 17 (section 16) narrows the bare digit at the step decision 18 names: a mark
    # only when small and raised, or when the row schema says the pages use digit footnotes.
    # As built:
    # splits trailing marks until none is left, kept in print order: "(N)", "(Note N)", "(*)",
    # "**N", "*", "see note" with any one space or none between its words, ", subtotal",
    # "(19+20)" forms, and one bare digit after a word ("Sheriff 2", ENT-Q07; "CLASS 100" keeps
    # its number);
    # prefix words become line_no; printed keeps every word
def split_line_prefix(line: Line, pattern: str) -> tuple[tuple[Word, ...], Line]: ...
    # leading words that fullmatch `pattern` leave the line before lanes are found, so a column
    # of "23", "24", "26" prefixes can never form a lane (QPOS-Q08, ENT-Q08, QSMR-Q04).
    # The line keeps its box. A line of only prefix words comes back with no words, so no
    # value word is left to seed a lane. text.py names Line only under TYPE_CHECKING and
    # builds the line with dataclasses.replace, because lines.py imports normalize_space.


# checkedtables/lines.py
def group_lines(page: Page) -> tuple[Line, ...]: ...
    # Step 7 (S7-E) gives the rule by the page's word source. Page.source.kind tells them
    # apart, and every word of an OCR page carries a confidence while no text layer word does.
    # A text layer page takes the rule below, unchanged since step 5. An OCR page takes the
    # tilt rule after it.
    # Text layer rule: cluster by word bottom; a word joins a line only if its bottom is
    # within 0.35 x median word height of the line's first word. Never chains: a tall word
    # cannot bridge two lines.
    # Words are taken by bottom, then x0, then ref. The first word opens a line, and a word
    # that does not join the open line opens the next.
    # Then decision 14 (section 16), built at step 5: one of those lines holds a word when
    # the line's top is above the word's bottom, its bottom is at or below it, and the word's
    # box height is under 0.7 of the line's median. Of the lines that hold a word, it joins
    # the one with the nearest bottom. Boxes and medians are those before any move, so moves
    # never chain. No two lines share a bottom, so no tie occurs. A line's words sort by x0,
    # lines by top.
    # OCR tilt rule: a scan lies at a slight angle and OCR boxes have none, so on the 52
    # scanned P-1 pages a row's bottoms drift by up to about 3 points across the page and a
    # lone "-" or "(1)" sits off its row's bottom. The page's tilt is the one least-squares
    # slope of word bottom against box middle, pooled within the lines the text rule gives.
    # A word's span is its top and bottom less tilt x the middle of its box. Words are taken
    # by x0, then bottom, then ref. A word joins a line whose last word ends no more than the
    # text rule's tolerance (0.35 x median word height) right of the word's x0 and whose span
    # shares more than a tenth of the shorter span's height with the word's span; of those,
    # the line whose last word's span middle is nearest, the first opened on a tie. Otherwise
    # it opens a line. Lines sort by the median span middle of their words, so a tall margin
    # word does not move its line. Decision 14's move is not applied, since the overlap holds a
    # raised mark. One tolerance, the text rule's, and no constant fitted to a page. On the 52
    # pages it gives 1,628 body lines, each a whole row, and drops no word. The tenth came at
    # S8-G: on page 24 of FY2008 Q1's Table O-2 a tall word of a gray shade, whose row OCR read
    # no label for, grazed the label below by 0.18 of 5.88 points and took it from its values.
    # Of the 86,093 joins on the 195 OCR pages that day, it and one margin page number's graze
    # shared under a tenth, the next 0.13.
def page_lines(page: Page) -> PageLines: ...             # group_lines, and the page's rules
def has_values(line: Line) -> bool: ...                  # a value word, as lanes_from_values defines it
    # The last word that is not a mark word decides. A mark word holds only *, †, ‡, §, #,
    # a backtick and superscript digits. A value word is N/A, NA, n/a (step 10, S10-D), a
    # spreadsheet error (#DIV/0!, #VALUE! or #REF!, step 9, S9-C, or ERR, step 12, S12-E), a dash
    # placeholder (-, --, U+2010 (step 12, S12-D), an en dash, an em dash), or a digit with nothing else but
    # , . $ % ( ), minus glyphs and trailing marks. "Class 100 Total" has no values; "2.8" then a backtick word has.
def lines_text(lines: Sequence[Line]) -> str: ...
    # each line's text, joined with a newline


# checkedtables/pages.py
def header_band(lines: Sequence[Line], n: int) -> str: ...
def find_runs(pages: Sequence[PageLines], matches: Callable[[str], bool]) -> tuple[PageRun, ...]: ...
    # every maximal run of consecutive pages whose two-line header band matches (change 7)
def only_run(runs: Sequence[PageRun], doc_sha256: Sha256, table: str) -> PageRun | Finding: ...
    # zero runs: table_not_found; two or more: several_runs, with the subject
    # "<doc sha8>:<table>" (step 8, S8-A, 67-3). A module that expects a table to break around
    # an inserted page joins runs with its own named rule and says why.
def slice_body(lines: Sequence[Line], body: BodyRule
               ) -> tuple[tuple[Line, ...], tuple[Line, ...], tuple[Line, ...]]: ...
    # (header, body, furniture), each line in one of them. Header: lines above the first start
    # match, or every line when none matches. Body: from it to the first stop match inclusive,
    # or the page end. Furniture: body lines a drop regex matched, body lines of only prefix
    # words (a page number at the foot), and every line below the stop line (a notice).


# checkedtables/columns.py
def choose_era(eras: Sequence[Era], header_text: str, on: date) -> Era | Finding: ...
    # exactly one era whose signature regexes all match and whose excludes all miss; then the
    # expected range, both ends included, must contain `on`. BLOCK findings whose subject is
    # the eras' names: era_not_found for no candidate, several_eras for two or more, and
    # era_out_of_range for a date outside.
def lanes_from_values(body: Sequence[Line]) -> tuple[Lane, ...]: ...
    # cluster right edges of the cells of value words. A value word is a numeric word with no
    # non-numeric word to its right on its line but mark words, so "Class 100 Total" never
    # seeds a lane. A "$" with a value word right of it ends no such row either (step 10,
    # S10-C, F015). A cell is a run of words, each closer than the line's median word height
    # to the word on its left, that holds a value word and no other word with a letter. A
    # value word opens a new run when the open run holds one, unless it is a raised digit
    # after the word before it, which lex_cell reads as a mark. A "$" always opens a new run,
    # and the value word after it joins that run however far it stands. So two amounts that stand
    # close are two cells, and "$ 2.8 1" with a raised mark is one (VAL-Q28). A U+2010 that
    # touches the number right of it opens that number's run, is no value word of its own, and is
    # cut into the number's cell (step 12, S12-D, SUPOP-Q77). A mark
    # beside a label is in the label's run and seeds no lane (QPOS-Q11). The "(1)" after
    # "Human Services" in Table P-1 stands at most 2.06 points off, and a label ends at least
    # 38.94 points before its first number, against a median height of 7.44 on all 40 grid
    # pages. A run of one "(N)" word of one or two digits, set smaller than a lettered word
    # before it, is a mark too and seeds no lane, though Table O-2 of FY2021 Q1 to Q3 prints
    # it 6.8 points after "Planning & Development", at size 5.16 against 6.48 (QOBL-Q48). A
    # value prints in its label's size. An OCR word has no size, and there the run is a mark
    # when it starts less than twice the line's median word height after the lettered word:
    # the scans of FY2008 and FY2009 print "Full-Time Positions (1)" in Table O-3 6.6 to 7.4
    # points off, 1.18 to 1.55 heights, and a value stands far to the right (QOBL-Q24). Sorted, an edge joins the open lane when it is within
    # the median height of the cells of the lane's last edge and within twice that height of
    # its first edge (step 8, S8-G): one column of Table O-2 of FY2013 Q2, a skewed scan, runs
    # from 628.2 down the page to 634.6 against a height of 5.86, and no lane chains wider than
    # twice the height. Of the 1,208 pages that `datadesk check` cuts, its two pages alone
    # change: two lanes of page 19 join, and two pairs of page 20. A lane runs
    # from the right edge of the lane before it to its own rightmost edge, so lanes meet and a
    # caption over the left part of a column lands over its lane. The first lane starts at the
    # leftmost left edge of its cells, so a "$" that opens a cell is in it.
def lanes_from_extents(body: Sequence[Line]) -> tuple[Lane, ...]: ...
    # step 9 (S9-C), for the monthly collections, whose dashes and N/As end anywhere in their
    # column (MCITY-Q60). The cells are lanes_from_values', and the pieces of one number are one
    # cell (S9-E, MSCH-Q49). Those that hold a digit join into one span where one overlaps the span
    # by more than 0.3 of the narrower of the two. On the 281 collections reports with a whole text
    # layer the least such share is 0.361, a lone "0" on page 3 of January 2019, and all 104,313
    # joins stay. Two columns of five School reports touch and share at most 0.257. Any other cell
    # widens the leftmost span it comes within one of its glyphs of, and makes no lane, so a column
    # of dashes alone has none (QCASH-Q35). A lane runs from the right edge of the one before it to
    # that of its span.
def lanes_from_rules(rules: Sequence[Rule], region: Box) -> tuple[Lane, ...]: ...
    # lanes between consecutive vertical rules that run from the region's top or above to its
    # bottom or below; the region's x0 and x1 are not read. A rule is vertical when under 1 pt
    # wide, at the middle of its box. Pieces under 1 pt apart across whose spans meet or come
    # under 1 pt apart are one rule (Table P-1 draws a rule in up to three). cut_pages takes
    # the group bands from it; lanes from rules alone wait for the first table whose rules
    # bound its columns (BiB, supplemental), which declares that choice.
def bind_columns(era: Era, header: Sequence[Line], lanes: Sequence[Lane],
                 bands: Sequence[Lane]) -> Binding | Finding: ...
    # 1. Lane caption: header words that overlap the lane horizontally, top to bottom. A group
    #    caption spanning three lanes lands in all three; captions that share one printed line
    #    each land over their own lanes (from B, MCITY-Q12).
    # 2. Not built yet: add an empty lane for a required caption printed over no values
    #    (QCASH-Q35). It waits for the step that parses the first page that prints the case.
    # 3. Each lane's candidates are the specs whose caption regex it contains and, for a spec
    #    with a group, whose group regex is found in the caption of the band that holds the
    #    lane's right edge. A band's caption is the header words whose horizontal middle is in
    #    it, top to bottom, so a group caption centered over three lanes, and whole over none,
    #    is whole in its band. Lanes take their specs left to right. The longest match wins
    #    and a spec binds once, so "Prior Year Actual" never binds to "Actual". Specs with
    #    identical captions and groups bind in declared left-to-right order. Binding equal
    #    fund captions by the era's order would pass a page that swaps two groups (QPOS-Q02,
    #    section 18.1).
    # 3a. Step 7 (S7-E): a page with no band draws no rule, as a scan does. There each group
    #    regex must match once in the words of one header line, joined by spaces, and the
    #    groups take the order of the middles of the words it matched. The k-th lane from the
    #    left that a caption several groups share binds to the group printed k-th from the
    #    left among them, so a page that swaps two groups binds each fund column under the
    #    group printed over it and step 4 gives columns_out_of_order. A group that prints on
    #    no line, or more than once, binds no spec. The bound spec's printed caption is the
    #    group's matched words, then the lane's caption as in the band case. On the 52
    #    scanned P-1 pages each page binds its ten columns this way, under the words that
    #    print them, and no page needs a HEADER_ILLEGIBLE note.
    #    Step 8 (S8-G): a group found on no single line is then matched whole against each
    #    stack of two header lines that follow each other: a run of the upper line's words,
    #    then the lower line's words whose middle falls in the run's span. The scans of
    #    Table O-2 print "CURRENT PROJECTION" over "(OVER) UNDER" (follow-up 3 of pull
    #    request 106). A stack found more than once is no place either.
    # 4. BLOCK findings whose subject is the era's name, the first of: columns_tie for two
    #    candidates of different caption or group with the same longest match, column_unbound
    #    for a required spec with no lane, lane_unclaimed for a lane with no candidate, and
    #    columns_out_of_order when the bound specs are not left to right in declared order.
def bind_by_position(era: Era, lanes: Sequence[Lane]) -> Binding | Finding: ...
    # only for pages a HEADER_ILLEGIBLE note names; lane count must equal the era's column
    # count, else a BLOCK finding lane_count_differs. The lanes keep empty captions.
def cut_line(line: Line, binding: Binding, prefix: tuple[Word, ...]) -> RawRow: ...
    # label words: right edge at or left of label_right; any other word goes to the first bound
    # lane that holds its right edge, or whose right edge it passes by no more than one glyph
    # of the word, its width over its count of characters (step 8, S8-G); the rest is stray,
    # and so are the words of a lane that holds only mark words, which then holds no cell
    # (step 8, S8-D). Each word lands in one place. A lane ends at the rightmost edge of the
    # cells that seed it, and a row whose last word holds a letter seeds none, so such a row's
    # cells may end a little past their lanes. The Pension row of Table O-2 on page 18 of the
    # scan of FY2012 Q1 ends in an OCR "o", and its year to date target ends 0.38 points past
    # its lane, so it fell in the next lane. Of the words on the 1,208 pages that `datadesk
    # check` cuts, 26 end less than 3.64 points past a lane's edge, each 0.01 to 0.48 past,
    # all on the scans of Table O-2; the next is the stray backtick of FY2025 Q3's cash page,
    # 3.64 past against its width of 1.71. The rule changes 22 of the 34,075 lines cut, all
    # on those scans.


# checkedtables/pipeline.py
def cut_pages(layout: Layout, pages: Sequence[PageLines], on: date,
              positional: frozenset[int] = frozenset()) -> CutPages | Finding: ...
    # A page is commentary when its text holds no signature regex of any era. A commentary
    # page before the first grid page is not cut and gives a WARN finding commentary_page. A
    # commentary page after a grid page stops the table with commentary_after_grid. A page
    # that `positional` names is a grid page whatever it prints.
    # The era is chosen from the first grid page that `positional` does not name, and every
    # such page's header must choose it: a choose_era finding stops the table, and another era
    # gives eras_differ_by_page. No such page at all gives no_grid_page.
    # For each grid page: slice_body, split_line_prefix on every body line, lanes_from_values,
    # then bind_by_position for a page that `positional` names, else bind_columns with the
    # bands of lanes_from_rules over the last header line, then cut_line. Lanes always come
    # from values: the rules of Table P-1 bound each group of three fund columns, not one
    # column (QPOS-Q01). Every page must bind the same column names, else a page-level Finding
    # `columns_differ_by_page` (from B). A page-level failure stops the table, as a BLOCK
    # finding on its page with the subject "<doc sha8>:<table>", the sha from the pages' words;
    # line-level problems travel in the result (change 19). A row that the body rule does not
    # know goes into the header, so a page that `positional` does not name and whose last
    # header line ends in a value gives a BLOCK row_in_header on its page, in the result's
    # findings (step 8, S8-A, F029). A last header line that prints the caption of every
    # column of the era is the caption row and gives none, as `July 31 ... June 30` over the
    # balances of the QCMR cash page 2 (step 8, S8-D, follow-up 1 of pull request 105).
    # Step 9 (S9-C): lanes come from layout.lanes. Under Uncaptioned.CONTINUE a page after a
    # grid page is no commentary, since the monthly City collections may print their captions
    # on page 1 alone (MCITY-Q61). Such a page binds in order the
    # columns that the page before it bound, when its lanes are as many and each ends within one
    # glyph of that page's, else BLOCK continuation_lanes_differ. A page with no body line gives
    # no row and a WARN page_without_rows, or a BLOCK row_in_header when one of its lines ends in
    # a value.


# checkedtables/lex.py
def split_numeric_runs(word: Word) -> tuple[Word, ...]: ...
    # "TAX434,605,553" -> ("TAX", "434,605,553"); "12.3%45,678" -> ("12.3%", "45,678");
    # children get WordRef.child and a box cut in proportion to characters. A cut falls between
    # a letter and a comma-grouped number on either side, so "FY2016" stays whole, after a "%" or
    # ")" that a digit, "(" or "$" follows, and after the last group of three digits of a number
    # that a percent follows, "6,962,27288.46%" (S9-E, MSCH-Q49). A word with one run comes back
    # unchanged, and so does a word that holds "(cid:", whose ")" ends a font code (VAL-Q05).
def lex_cell(words: Sequence[Word], col: ColumnSpec, source: SourceKind) -> Cell: ...
    # Decisions 15 and 16 (section 16) change, at the steps decision 18 names, which forms are
    # not applicable, a dash or a minus glyph, and when a leading digit joins a grouped number.
    # As built:
    # In order: no words -> Blank; a word that holds "(cid:", a font code that extraction could
    # not decode, -> Unreadable font_code in every column (VAL-Q05); YEAR, CODE and TEXT
    # columns -> Text; one word "N/A", "NA", "n/a", "#DIV/0!", "#VALUE!", "#REF!" or "ERR" ->
    # NotApplicable, its text kept (decision 15; step 9, S9-C; step 10, S10-D; step 12, S12-E); one word "-", "--", en or em
    # dash, or U+2010 (step 12, S12-D), alone or after one "$" word ("$ -", RTT-Q39) ->
    # Dash(col.dash), so one word that holds a space, such as "$ -", is neither. On an OCR page one word of col.ocr_dashes, alone
    # in the cell, is a Dash too, with the text OCR read (step 11, S11-C, decision 71).
    # Marks then leave the end of the cell into Amount.marks: *, †, ‡, §, #, a backtick,
    # Unicode superscript digits, and a last word of one digit, alone or with those glyphs after
    # it ("1*"), under 0.7 of the size of the number word just before it whose bottom sits above
    # that word's bottom (VAL-Q28). That word is one mark as it prints. Not small and raised,
    # such a word reads only alone or after one "$" word, so "1*" is 1 with the mark "*" and
    # "2.8 1*" is Unreadable two_tokens. A "$" word that opens the cell leaves its tokens for
    # the join and comes back in front of the number they give, so "$ $1,234" prints two "$".
    # One token reads through one private reader, which apply_reading also calls. Paired
    # parentheses or one leading minus glyph (-, U+2212, en dash, em dash) is negative, and so is
    # a number that the word U+2010 before it touches, at a gap under 0.5 of a point (step 12,
    # S12-D, SUPOP-Q77: 0.05 at most in its eleven cells of the 23 supplemental reports, where a
    # dash stands 19.74 at least before the number of the next cell). A "$"
    # stands at most once before the digits on either side of that sign, and the digits are
    # [0-9]{1,3}(,[0-9]{3})* or [0-9]+, then an optional .[0-9]+, ASCII only, with a leading
    # zero only as the whole integer part. The Decimal is built from the text, so no decimal
    # point is ever inserted and no float is used.
    # Two tokens join only in a MONEY or PERCENT column on a text layer, after a pair of
    # parentheses around the whole cell leaves, and only when the joined text reads as one
    # number. Shape 1: a bare digit, then 1 or 2 digits and comma groups ("1 37,332,523").
    # Shape 2: a number with a point whose integer part is 1 to 3 digits or comma-grouped, which
    # may carry a "$" and a minus glyph, then one digit ("67,215,504.0 0"). So two bare integers
    # never join (QPOS-Q27), and neither do "1234.5 6", "$1 37,332,523", a detached minus or %,
    # or tokens that end in a comma ("10, 936, 234", decision 12). Parentheses after a "$" word
    # do not wrap the whole cell, so "$ (1 23,456)" and "$ (1.2 3)" do not join, and neither
    # old reader joins them. No shape joins a cell that both old readers refuse, compared on the
    # cell without its marks.
    # Shape 3 is for a column whose fmt.pieces is JOIN alone (step 9, S9-E, MSCH-Q49). Any count
    # of words join when together they are one comma-grouped number, with its parentheses or its
    # percent sign, and one of them alone is not: "10, 708, 259", "35,5 00,000", "( 1, 130, 698)",
    # "64. 63%". "12 345" and "12 3,456" are whole numbers side by side and stay two_tokens.
    # A "%" follows col.fmt.percent, and printed decimals equal col.fmt.decimals unless None.
    # Anything else -> Unreadable with the first UnreadableReason that applies: not_a_number
    # (a glyph no number, sign, mark or separator uses, or no digit), two_tokens (tokens that
    # fit no join shape), sign (a plus, a minus after a digit, an unpaired or misplaced
    # parenthesis such as the ")" of "(1).23", two signs), percent_sign, grouping (what is left
    # is not one strictly grouped number, a misplaced "$", "%" or mark included), decimals.
    # Amount and Unreadable keep the word texts joined by one space and the ref of every word.
def transliteration_ok(seen: str, reading: str) -> bool: ...
    # Step 7 (S7-E) builds decision 13 here: true when `reading` reads as one signed number
    # through the reader of lex_cell and clauses 1 to 5 of section 16.2 hold (digits, word
    # shape, one number, the point, the sign). Every row of the table of section 16.2 that
    # those clauses decide gives its result. apply_reading makes clauses 6 and 8, assemble
    # the count column's two tests, and clause 7 waits for step 8.
def digits_kept(seen: str, reading: str) -> bool: ...
    # clause 1 alone, which load_records makes with a record's two texts. As built at step 2:
    # the digits of `reading`, in order, equal the digit-or-OCR-confusable glyphs of `seen`;
    # B and b read as 8, D, d, O, o, Q and q as 0, & as 6, and every other glyph as nothing,
    # except that a decimal digit that is not ASCII (str.isdecimal, so not a superscript) in
    # either text fails ("1o4.o" -> "104.0" passes; "2918" -> "291.8" passes; "65.8" -> "85.8"
    # fails; "77,500,000" -> "7,500,000" fails; "７7,500,000" -> "7,500,000" fails). A `seen`
    # that holds "(cid:" fails against every reading, since a font code that extraction could
    # not decode is no evidence of any digit ("10(cid:28)" -> "10028" and -> "109" fail, VAL-Q05)
def prints_confusable(seen: str) -> bool: ...
    # whether `seen` holds one of the nine confusable glyphs, which clause 6 refuses on a
    # text layer that the publisher's software wrote
def correction_ok(seen: str, reading: str) -> bool: ...
    # decisions 36, 41, 49 and 69 (section 16.4): true when `reading` reads as one signed number
    # through the reader of lex_cell; `seen`, less the mark words that end it, is one number
    # word, as clause 2 of section 16.2 tells one, or one glyph alone; for a number word,
    # `reading` has the sign the word prints, or is the word less the minus that leads it and
    # its marks; and when the word, less the mark glyphs that end
    # it, reads as a number through the same reader, `reading` is another number. "63" ->
    # "43", "t" -> "0", "6B" -> "58", "(5,678)‡" -> "(5,688)", "242,096 *" -> "242,098" and
    # ".1,816,142" -> "1,816,142" and "-11.0" -> "11.0" pass; "63" -> "63", "1*" -> "1",
    # "(63)" -> "63", "-63" -> "53", "Bob" ->
    # "808", ".-63" -> "-63", "12 345" -> "12,345" and "(cid:3)" -> "5" fail
def keeps_digits(seen: str, reading: str) -> bool: ...
    # decision 49: true when `seen`, less the mark words that end it, is one number word or one
    # confusable glyph alone, digits_kept holds, and `reading` reads as one signed number with
    # the sign the word prints and no sign for a confusable alone. "(4.920)" -> "(4,920)",
    # "12.037.221" -> "12,037,221", "9.1,145" -> "91,145", "D" -> "0" and "6B" -> "68" keep
    # their digits; "63" -> "53", "t" -> "0", "Bob" -> "808" and "408,491,218 1,234" ->
    # "4084912181234" do not
def untested_ok(seen: str, reading: str) -> bool: ...
    # decision 51 (section 16.5): correction_ok holds, and `seen`, less the mark words and the
    # mark glyphs that end it, reads as a number through the reader of lex_cell, and the sign
    # stays. "5.6" -> "5.8" passes; "3.810.1" -> "3870.1", "t" -> "0", ".1,816,142" ->
    # "1,816,142" and "-11.0" -> "11.0" fail, though each is a correction


# checkedtables/records.py
def reading_for(cell_words: Sequence[Word], page_words: Sequence[Word], source: SourceKind,
                readings: Sequence[CellReading]) -> CellReading | Finding | None: ...
    # Decision 13 (section 16.2, clause 7) adds at the step decision 18 names: the two number
    # words of a reading stand within the gap limit of decision 16. As built:
    # A reading is a candidate when its source is `source` and its box, with 1.0 pt of slack,
    # holds a cell word of its file and page. A CorrectedReading is a candidate by the same
    # box test, and only when `source` is OCR (decision 36), and so are an UntestedReading
    # (decision 51) and a PanelReading (decision 52). None: no candidate. duplicate_reading: two
    # or more, of any two kinds, named by the least id. The page words the box holds must be
    # exactly the cell's words, each as many times, and the cell's words joined by one space in
    # the order given, the order lex_cell joins them in, must equal `seen`, else
    # stale_reading. So a box that
    # holds part of a cell or two cells is stale for each, and a cell whose words share a left
    # edge reads as group_lines ordered them.
    # page_words takes the place of a page number, which every word's ref carries: without
    # them a word that moved into the box could not be seen. The caller passes the words the
    # cells were cut from.
def apply_reading(cell: Cell, words: Sequence[Word], source: SourceKind,
                  reading: CellReading) -> Cell | Finding: ...
    # Step 7 (S7-E) gives it the cell's words and their page's source (68-4) and builds
    # clauses 6 and 8 of section 16.2. ValueError when `words` are not the words the cell's
    # refs name. As built:
    # 1. Only an Amount or an Unreadable takes a reading, else reading_refused.
    # 2. The reading's source is `source`, its box with 1.0 pt of slack holds each of the
    #    cell's words on its file and page, and the cell's text equals `seen`, else
    #    stale_reading. transliteration_ok reads both texts from the record, so without this
    #    test a reading could put its value on another cell's words.
    # 2a. Clause 6: on a text layer a reading of a cell whose text prints a confusable glyph
    #    is reading_refused. Clause 8: on an OCR page a reading that reads as the number an
    #    Amount already prints, with an equal as_tuple(), confirms it and needs no other
    #    clause. Clause 8 on a text layer waits for step 8, which says whether clause 6 still
    #    applies to it (section 16.2, decision 18).
    # 3. A None reading gives Unreadable(accepted_by=id). An Unreadable keeps its reason, and
    #    an Amount gets "reviewed_null".
    # 3a. A reading of a dash, such as "--", gives an OCR cell with no text Dash("", its words,
    #    NO_VALUE, review_id=id), and the caller gives it its column's meaning. Any other cell
    #    refuses it under 4 (step 11, S11-C, decision 72).
    # 4. Any other reading must pass transliteration_ok(kept, reading), where kept is the
    #    cell's text less each mark that ends an Amount, with a space before it or none (the
    #    whole-word marks, such as a small raised digit, are the last words of the text, and a
    #    glyph mark such as "‡" may end the number's word, VAL-Q28), and read as one signed
    #    number through the private reader of lex_cell, else reading_refused. So the mark "1"
    #    of "$ 2.8 1" never enters the number, which reads as "2.8" and not "2.81".
    #    No column format applies, so "29.18" reads in a one-decimal column. Then Amount(the
    #    reading's number, the cell's text and words, the reading's source, REVIEWED, the
    #    reading's id, the cell's marks); an Unreadable has none.
    # A CorrectedReading (decision 36, section 16.4): only an Amount or an Unreadable takes it
    # (decision 41), else reading_refused. A source that is not OCR, a box that does not hold
    # each of the cell's words, or a cell text that is not `seen` is stale_reading.
    # correction_ok(kept, reading) must hold, else reading_refused, and so is a correction of
    # an Amount whose number is the number the cell prints, or has another sign and is not that
    # number less its minus (decisions 49 and 69).
    # Then Amount(the reading's number, the cell's text and words, OCR, CORRECTED, the record's
    # id, the cell's marks); an Unreadable has none.
    # An UntestedReading (decision 51, section 16.5) passes the same tests, with untested_ok in
    # place of correction_ok, and only an Amount takes it: an Unreadable is reading_refused.
    # Its Amount is UNTESTED.
    # A PanelReading (decision 52, section 16.6): an Amount or an Unreadable takes it, else
    # reading_refused, and it is stale_reading as a correction is. No test compares its number
    # with the text. Its Amount has the reading of its grade: PANEL_PROVEN, PANEL_AGREED or
    # PANEL_UNCERTAIN.
    # Every finding of both functions is BLOCK, on the reading's page, with the subject
    # "<doc sha8>:reading:<reading id>", or with correction, untested or panel in place of
    # reading for a record of that kind. They have no table name for the form of Finding.subject.
def left_by_floor(cell: Cell, words: Sequence[Word], col: ColumnSpec,
                  records: CellRecords) -> Cell: ...
    # step 11 (S11-C, decision 71): a Dash whose text col.ocr_dashes lists comes back as it is, at
    # any confidence, and any other cell as floored leaves it under the records' two floors.
    # assemble and verify_cell_provenance both call it, so they apply one floor (68-16)
def floored(
    cell: Cell, words: Sequence[Word], floor: float, pinned_floor: float | None = None
) -> Cell: ...
    # step 7 (S7-E): an Amount, a Dash or a NotApplicable that holds an OCR word whose
    # confidence is under `floor` is Unreadable("low_confidence"); any other cell is as it is.
    # Step 8 (S8-G, decision 46, the pinned rule): a cell that pinnable keeps comes back as it is
def faint_dash(cell: Cell, words: Sequence[Word], floor: float) -> bool: ...
    # step 11 (S11-C, decision 71): a Dash that only its column's ocr_dashes makes one, since OCR
    # read its word under `floor` or read a word that prints no dash, such as ":", at any
    # confidence. No proof leans on one (check_all)
def seen_value(amount: Amount) -> Decimal | None: ...
    # the number of a read cell's text, kept as apply_reading keeps it, with the sign of the
    # number the cell prints, so "(5,678)‡" gives -5,678; the text's own sign when the cell
    # prints the text's number less its minus, so "-11.0" read as 11.0 gives -11.0; None when it
    # reads as no number, which the text of an untested Amount never does
def correction_keeps_digits(amount: Amount) -> bool: ...
    # decision 49: keeps_digits of that same text and the number a corrected Amount prints, so
    # "(55.000)" read as -55,000 keeps its digits. ValueError for an Amount that is not
    # corrected, a bug of the caller
def pinnable(cell: Cell, words: Sequence[Word], floor: float, pinned_floor: float) -> bool: ...
    # an Amount read DIRECT from its words, zero or not, with an OCR word under `floor` and
    # none under `pinned_floor`. A word that reads as no number ("O", "7,4" in a one-decimal
    # column), a Dash, a NotApplicable and an Amount that a record gave are never pinnable


# checkedtables/rows.py
def join_rows(upper: RawRow, lower: RawRow) -> RawRow: ...
    # the words of upper, then of lower, on upper's page; bold read again from both labels
def starts_known_row(schema: RowSchema) -> Callable[[Line], bool]: ...
    # a line whose normalize_label text is a schema label, normalized, or starts with one and
    # a space; the empty label of an unlabeled row starts no line
def match_rows(raws: Sequence[RawRow], schema: RowSchema) -> RowMatch: ...
    # Walks rows in print order, across pages, with a stack of open blocks. A row whose key a
    # RowDef names as its parent or within opens one when it matches. A matched row pops the
    # blocks above its home (its within, else its parent), so a home that is not open closes
    # them all. A label with no value that matches nothing closes them all too, as a heading the
    # schema lacks (F025); any other row that matches nothing leaves them. Candidates: label
    # matches by norm,
    # then squash, then (with Truncation.UNIQUE_PREFIX, for a label that is not empty) a
    # prefix of a norm; the first stage with candidates decides, so an exact match always
    # beats a prefix. `within` must be on the stack, and of one stage's candidates those bound
    # to the innermost open block win (step 10, S10-C, F030): Other Services is a part inside
    # Professional Services and a sector outside it. `follows` must be the row just before,
    # matched. A line of footnote marks alone, with no label and no value, has no candidate,
    # so it never takes the empty label of an unlabeled row (step 8, S8-A, F031). Exactly one
    # candidate or a Finding. A label-only row with no candidate joins
    # the next row of its page when that gives exactly one candidate (a wrapped label). A row
    # matched as the start of a label takes the next line of its page when that line ends the
    # label and one of the two prints no value (F026). A spreadsheet error under a number of the
    # row is no value there, and the join drops it (MCITY-Q59).
    # Parent: the RowDef's parent, else the schema root; the root row itself has none.
    # BLOCK unknown_row (no candidate) and ambiguous_row (two or more), named by the printed
    # label; WARN truncated_label for a prefix match, quoting the full label. After the walk:
    # duplicate_row for a key two rows got, both kept, and missing_row for an unmatched
    # REQUIRED RowDef. The subject is "<doc sha8>:<table>:<label or row key>". No row is
    # ever guessed.
def stray_findings(raws: Sequence[RawRow]) -> tuple[Finding, ...]: ...
    # one per stray word, quoted: a value word (has_values) is BLOCK stray_value, a value
    # outside every lane; others, a mark alone in its lane among them, are WARN stray_word,
    # "in no cell". The subject is
    # "<doc sha8>:stray:<printed label>", since a raw row knows no table.


# checkedtables/grammar.py
def read_grammar(raws: Sequence[RawRow], grammar: RowGrammar,
                 initial: tuple[tuple[str, str], ...] = ()) -> RowMatch: ...
    # See section 3.1.1.


# checkedtables/assemble.py
def assemble(table_id: TableId, cut: CutPages, rows: Sequence[KeyedRow],
             records: CellRecords) -> Assembly: ...
    # lexes every cell with lex_cell and the page's source; applies dash rules, then readings.
    # The one dash rule of the table that names a Dash's column and row gives it the rule's
    # meaning, and its rule_id only for ZERO; two such rules are BLOCK duplicate_dash_rule and
    # change nothing. reading_for gets the words of the cut page: header, rows, furniture, and
    # the readings of every kind whose table is the table id's name (step 8, S8-A).
    # Step 7 (S7-E): each cell takes the source of its own page (F038). In a count column a
    # reading with a point, and any reading but null of a cell that prints two number words,
    # is BLOCK reading_refused before apply_reading runs (section 16.2), and so is a correction, an
    # untested reading or a panel reading that prints another count of decimals than its column's
    # fmt.decimals, when that is not None (decisions 49, 51 and 52): "12.037.221" reads as
    # 12,037,221 alone where a column declares decimals=0. A plain reading keeps its rule. A
    # reading of a dash that the column's ocr_dashes does not list is reading_refused too, and one
    # that applies makes a Dash with the column's meaning (step 11, S11-C, decision 72). A cell
    # that no reading accepts, whether none covers it or its reading is refused or stale, is as
    # left_by_floor leaves it: an Amount, a Dash or a NotApplicable that holds an OCR word under the
    # confidence floor becomes Unreadable("low_confidence"), a dash under a ZERO rule included
    # (F027, F028, F039), unless pinnable keeps it under the records' pinned_floor (step 8, S8-G)
    # or it is a dash whose word its column lists (step 11, S11-C).
    # An Unreadable cell without an accepting reading is BLOCK unreadable_cell.
    # A record is in `used` when it changed a cell.
    # Duplicate keys (duplicate_key) or dangling parents (dangling_parent) give table=None
    # with findings. The columns are the first page's binding, each with its caption there.


# checkedtables/checks/engine.py
def run_checks(tables: Sequence[Table], checks: Sequence[CheckSet]) -> CheckReport: ...
    # runs each check on the tables in its scope (section 8.2 item 7), a None tolerance filled
    # from its set's default, and adds the findings of check_coverage. ValueError for two sets
    # of one layout of a table (65-3; step 12, S12-E), and for two checks of the sets whose results would share a key
    # (step 8, S8-A, 64-7)
def evaluate(check: Check, tables: Sequence[Table]) -> tuple[Result, ...]: ...
    # expands a check into instances, reads operands, computes the residual exactly in Decimal,
    # compares with the bound. No operand value is ever changed. A None tolerance is EXACT.
    # A RowSum, a ColumnSum or a ChildrenSum leaves out a Blank cell of a SPARSE column
    # (step 8, S8-A and S8-D), and a CellsEqual a Blank part of any printed column (step 11,
    # S11-D).


# checkedtables/checks/coverage.py
def check_coverage(tables: Sequence[Table], checks: Sequence[CheckSet],
                   results: Sequence[Result]) -> tuple[Finding, ...]: ...
    # check_not_evaluated (BLOCK): a declared check with no result for a table in its scope.
    # A result answers a check when its id and its relation are the check's, so a CellsEqual
    # and a relation of one id never answer each other (step 8, S8-A, 65-2).
    # check_all_missing (BLOCK): every result of a check on one table is MISSING_OPERAND. WARN,
    # whatever its severity, for a Ratio that names zero_bases, each a column of the table, when
    # each row it selects but an empty heading prints a dash for it, and one of two cases holds in
    # all of those rows: its denominator and each of those columns are zero (step 12, S12-C,
    # decision 73), or its numerator is zero and each of them has a value (S12-D, decision 74).
    # total_without_parts (BLOCK): a TOTAL or SUBTOTAL row with an Amount, no child other than
    # itself, and no declared ColumnSum in scope or CellsEqual left cell that names it as
    # total (change 2).


# checkedtables/checks/acks.py
def match_acknowledgments(report: CheckReport, acks: Sequence[Acknowledgment],
                          scope: frozenset[Sha256]) -> Gate: ...
    # scope: doc shas this gate decides; expectations for other docs are out of scope, and so
    # are failures of other docs. A finding is out of scope when its doc_sha256 is not in
    # scope, so a file whose sha opens with the same eight characters stays out (step 8,
    # S8-A, 67-3); one that names no doc is in every scope
    # ValueError: two failures in scope share a key, which is a bug (section 9)


# checkedtables/checks/report.py
def report_rows(report: CheckReport, gate: Gate) -> tuple[tuple[str, ...], ...]: ...
    # the header, then one row per result in report order: doc_sha256, check_id, table, row,
    # column, outcome, severity, residual, bound, page, n_parts, acknowledgment. Each is the str
    # of its value, or fixed point for a Decimal; None, and a result no acknowledgment covers,
    # give "". No operand's value
def render_text(report: CheckReport, gate: Gate) -> str: ...
    # the verdict, then the open items under each doc's sha8 and check id: blocking and double
    # covered failures, WARN failures no acknowledgment covers, mismatched, unused and refused
    # expectations; findings under the sha8 of their doc_sha256, or "no document"


# checkedtables/suggest.py
@dataclass(frozen=True, slots=True)
class Suggestion:
    check: Check
    holds_in: int
    fails_in: int
def suggest_checks(tables: Sequence[Table], tolerance: Tolerance) -> tuple[Suggestion, ...]: ...
    # the editions of one table (ValueError for two names). Tries only: a column that adds the
    # two or more adjacent columns on its left or right, in the rows that print it (RowSum over
    # Has); a column that is the difference of the two on its left, either order; each parent
    # that adds its children; each TOTAL row that adds the item rows or the subtotal rows. Each
    # candidate runs on each table alone, as run_checks runs it: holds_in counts the tables
    # with a PASS and no failure, fails_in those with a FAIL or MISSING_TOTAL. A candidate is a
    # suggestion when it holds in at least two tables and in more than it fails in. The
    # one-column candidates of a parent, or of a total and a kind of row, join in one check over
    # the columns where each is a suggestion, and the joined check must pass the same rule, so
    # a sum that holds in some months by chance is none (step 8, S8-E). Runs at no publish,
    # adds no check, changes no cell; no datadesk module imports it (section 12.5)
def promotions(report: CheckReport, warn_ids: Sequence[str]) -> tuple[Suggestion, ...]: ...
    # not built: step 13, with datadesk suggest --promote. WARN checks that passed in every
    # edition of the corpus (change 16)
def render_chain(suggestions: Sequence[Suggestion]) -> str: ...
    # a line ".add(<check>)  # holds in N, fails in M" for each, Python that builds the check


# checkedtables/testing.py (shipped in the wheel, from B)
def page_from_text(text: str, sha: Sha256, page: int) -> Page: ...
    # lays out a monospace block as Words: one character is 6 pt wide, one line is 12 pt;
    # "**text**" marks bold words; returns style None when the block starts with "#ocr".
    # A word is a run of characters with no ASCII space, so a tab or a non-breaking space
    # stays inside it. A ** that starts a word opens a bold span when the word's next
    # character is not *, and a ** that ends a word closes one when the character before it
    # is not *. Each closer pairs with the nearest unpaired opener to its left on the same
    # line. Every other ** stays in the text, so "**1  **1,234**" gives "**1" and a bold
    # "1,234" (RTT-Q38).
def doc_of(*pages: Page) -> Document: ...
    # pages sorted by number; ValueError for no pages, two files or a repeated page number
```

The kit holds no Philadelphia fact. It knows no fiscal year: `choose_era` and `cut_pages` take a
date, and a measure's year lives in `datadesk`.

#### 3.1.1 `read_grammar`, stated in full

`read_grammar` reads open tables. It walks rows in print order with an implicit `root` level
and the grammar's slots below it. Every level keeps a list of pending rows.

1. A row takes the first rule whose pattern, `values` and `style` match. A pattern matches at the
   start of `Label.text`, ignoring case, and `Values.PRESENT` holds when `RawRow.has_values()`
   does. A rule whose style the row's `bold` contradicts does not match, and the next rule is
   tried. If the first rule whose pattern and values match needs a style and the row's `bold` is
   `None`, the row gets a BLOCK `style_unavailable` finding and matches nothing (change 5). A rule
   with `within=X` is passed over while X is not open, so a line may take one key under a refining
   heading and another under none (step 11).
2. `opens=X`. If X is open with the same normalized label, the slot continues. A continuation
   page that reprints its banners keeps one block (SUPOP-Q20, from A). A value-less row that
   continues its slot makes no row and gets a WARN `continued_heading`. A valued one is keyed as
   an opener is, and the slot keeps its owner. If X is open with another label, X and every
   deeper slot close without a closing row; their pending rows move up one level, to the
   innermost open level outer to the slot. When X is not open, the open slots deeper than X close
   the same way. Then X opens, and the opener joins the pending list of the level above X. A
   valued opener (a department line that prints its own amounts) owns its slot. When that slot
   closes, by rule 2, 3 or 4, its pending rows get the owner as parent. An ITEM adds nothing up, so a
   valued opener of that kind owns no slot: it joins its own slot's pending list as the first row,
   as the "Current" line of a hotel tax whose Subtotal names no tax (step 11).
3. `closes=(X, ...)`. The rows pending in X and its deeper slots get this row as parent. Those
   slots close. If the slot had a valued owner, the owner is not overridden by a later closer.
   The closing row joins the pending list of the level above. When X is not open, the open slots
   deeper than X close, and the closing row still joins the level above X.
4. `closes=AllSlots()`. Every level closes, root included. Root's pending rows get this row as
   parent. Root reopens at once, empty, and the closing row joins it (from A's `Grand`).
5. An item, breakdown or memo row joins the pending list of the innermost open level. So does a
   total or subtotal row that neither opens nor closes.
6. A heading row has no parent and joins no pending list, whether it opens a slot or not.
7. A row no rule matches gets a BLOCK `unknown_row` finding and joins nothing.
8. Keys come from slot values, the normalized label and `fixed`. A slot's value is its opener's
   normalized label. A key part named by a slot is read before the row closes anything, and an
   opener reads the slots open after it opens, its own included. A rule with no `key` and no
   `fixed` keys by every such open slot, as a heading does. A row whose key names a slot that is
   not open gets a BLOCK `unkeyed_row` finding, joins nothing, and opens and closes nothing. Under
   `Unique()`, a repeated key is `duplicate_row`. Under `Occurrences(block)`, every key that
   repeats inside one value of the block slot gets an `("occurrence", n)` part in print order. A
   key that does not repeat gets none (change 6). `Occurrences("root")` numbers across the whole
   table. A row keyed while the block slot is closed is numbered alone, and a key that still
   repeats is `duplicate_row` there too. The first row of a repeated key keeps it, and each later
   row makes no row. A key that only headings share is no duplicate: a heading that comes back once
   its slot has closed opens it again and makes no row, with a WARN `continued_heading`, as "First
   Judicial District" does on pages 30 and 31 of the FY2016 book (step 11).
9. `initial` opens slots before the first row, in the grammar's slot order, each value passed
   through `normalize_label`. The supplemental activity tables use it to seed the agency slot from
   a single-agency fund banner (ENT-Q32, SUPOP-Q07). An `initial` slot that the grammar lacks, or
   one named twice, is a `ValueError`.

A finding names `<doc sha8>:<table>:<printed label>` on the row's page, as `match_rows` does, and
`duplicate_row` names the key on the page of the second row. Rows still pending when the walk
ends have no parent. `read_grammar` does not read `RowGrammar.drop`, which is the table's
`BodyRule.drop`.

Rule 3 gives every category total its children, and rule 4 gives the grand total the category
totals. Design C's grand total had no children because the category total had already cleared
the slot (R1).

### 3.2 `datadesk.core`

```python
# datadesk/core/periods.py
MONTHS: MappingProxyType[str, int]                            # "january" -> 1
def fiscal_year_of(d: date) -> int: ...                       # July starts the next FY
def fiscal_quarter(period_end: date) -> tuple[int, int]: ...  # Sep 30 -> (FY+1, 1); any other
                                                              # date gives the quarter it is in
QUARTER_ENDS: frozenset[tuple[int, int]]                      # (3, 31), (6, 30), (9, 30), (12, 31)
def quarter_ending(end: date) -> Period: ...                  # 2009-06-30 -> 2009-04-01 to
                                                              # 2009-06-30; ValueError for a day
                                                              # that ends no quarter
def fiscal_period(kind: Window, label_year: int, months: tuple[int, int]) -> Period: ...
    # one place for "FY2026 July to December is calendar 2025" (WAGE-Q07) and for the year
    # basis of each window: month, quarter and calendar year use calendar years; FYTD and
    # fiscal year use July to June (RTT-Q41, WAGE-Q34). `months` is the first and the last
    # calendar month, both included, and the period runs from the first day of one to the
    # last day of the other; ValueError for a month outside 1 to 12 or a span that runs back
def month_ending(end: date) -> Period: ...                    # 2014-12-31 -> 2014-12-01 to
                                                              # 2014-12-31; ValueError for a day
                                                              # that ends no month


# datadesk/core/catalog.py
# datadesk/data/catalog.toml holds one [[source]] table for each listing, with the fields of
# SourceEntry and its [[source.capture]], [[source.mistitled]] and [[source.held]] tables, and one
# [[dataset]] table for each dataset, with its [[dataset.withheld]] records. Later steps add the
# lag, the recheck interval and missing_ok.
YEAR_MARK = "{fiscal_year}"  # in a listing_url: the source has a page for each fiscal year
HELD = "sha256:"             # opens the address of a held copy, which is no URL
class ListingShape(StrEnum):
    DOCUMENT_FINDER = "document_finder"
    PHILA_DOCUMENTS = "phila_documents"
    MANUAL = "manual"
@dataclass(frozen=True, slots=True)
class Capture:               # a report the listing lacks, as the Wayback Machine captured the file
    period_end: date         # its last day; ValueError for a day that ends no quarter
    url: str                 # "https://web.archive.org/web/<14 digits>id_/<the file's URL>", which
                             # gives the bytes as captured; ValueError for another form
    title: str               # the index line's title, since no listing gives one; not empty
    found_on: str            # the page that links the file, or a capture of it; not empty
    @property
    def stamp(self) -> str: ...                     # the 14 digits of the url
    def edition(self, series: str) -> EditionKey: ...   # the quarter_ending of period_end for
                             # the QCMR, and its month_ending for any other series
@dataclass(frozen=True, slots=True)
class Mistitled:             # a listed file whose title names another month than its page 1 prints
    url: str                 # on www.phila.gov; not empty
    period_end: date         # the last day of the month page 1 prints; ValueError for a day that
                             # ends none
    reason: str              # what the title says and what page 1 prints; not empty
    def edition(self, series: str) -> EditionKey: ...   # as Capture's
@dataclass(frozen=True, slots=True)
class Held:                  # a report that no known address serves, as a copy in the saved folder
    period_end: date         # the last day of its month; ValueError for a day that ends none
    sha256: Sha256           # the copy's; plan_fetch refuses any other bytes
    title: str               # the publisher's title; not empty
    listed_at: str           # the publisher's upload stamp; ValueError for no 14 digits
    reason: str              # what is known of the copy; not empty
    @property
    def address(self) -> str: ...                       # held_address(sha256)
    def edition(self, series: str) -> EditionKey: ...   # as Capture's
def held_address(sha: Sha256) -> str: ...   # "sha256:<sha>", the FetchRequest.url of a held copy
@dataclass(frozen=True, slots=True)
class SourceEntry:
    id: str                  # "qcmr"
    series: str              # the series of its editions, and the key of its title rule
    shape: ListingShape
    listing_url: str         # may hold YEAR_MARK
    category: str            # document-finder: the category whose documents are read; "" for any
                             # other shape
    first_period_end: date   # an edition that ends earlier is never fetched
    captures: tuple[Capture, ...] = ()   # the qcmr source names FY2009 Q4 (decision 29)
    mistitled: tuple[Mistitled, ...] = ()   # the School source names December 2014 (MSCH-Q01)
    held: tuple[Held, ...] = ()          # the wage source names June 2024 (WAGE-Q10)
    other_listing_urls: tuple[str, ...] = ()   # the later pages of a source that names each,
                             # oldest first (RTT-Q01)
    def listing_urls(self, today: date) -> tuple[str, ...]: ...
        # one page for each fiscal year from first_period_end's to today's when listing_url holds
        # YEAR_MARK, and otherwise listing_url and then other_listing_urls
@dataclass(frozen=True, slots=True)
class Withheld:              # cells parsed and checked and never written (decision 23)
    rows: tuple[RowKey, ...]         # RowKey text in the file
    columns: tuple[str, ...]
    editions: tuple[str, ...]        # EditionKey.id() text: "qcmr:2023-09-30:none"
    reason: str                      # published in the manifest
    # ValueError when rows, columns or editions is empty, or the reason is ""
@dataclass(frozen=True, slots=True)
class DatasetSpec:
    id: str                          # TableEntry.dataset
    tables: tuple[str, ...]
    vintage: VintagePolicy
    notes: tuple[str, ...]           # lines for the manifest
    withheld: tuple[Withheld, ...]
    value_places: int = 6            # the digits after the point of the value field of its
                                     # files (SUPOP-Q120); under 6 or over 37 raises ValueError
    def withheld_in(self, edition: EditionKey) -> frozenset[tuple[RowKey, str]]: ...
        # each (row, column) of each record that names the edition, for to_release_rows
@dataclass(frozen=True, slots=True)
class SourceCatalog:
    entries: tuple[SourceEntry, ...]           # an id repeated raises ValueError
    datasets: tuple[DatasetSpec, ...] = ()     # an id repeated raises ValueError
    def entry(self, id: str) -> SourceEntry: ...     # KeyError for an id it lacks
    def dataset(self, id: str) -> DatasetSpec: ...   # KeyError for an id it lacks


# datadesk/shell/loaders/catalog.py: in the shell (section 4), and listed here beside its values
def load_catalog(text: str) -> SourceCatalog | Refused: ...
    # strict pydantic models private to the module read each [[source]] and [[dataset]] on its
    # own, and every problem is a BLOCK finding: catalog_not_toml, catalog_unknown_field,
    # catalog_missing_field, catalog_wrong_type (a date and time is not a date),
    # catalog_unknown_shape, catalog_bad_value (TOML that tomllib cannot read for another
    # reason, a vintage that is no member, a row key that RowKey.parse refuses, a withheld
    # record that names nothing, a value_places that DatasetSpec refuses), catalog_duplicate_id.
    # A source gives a finding for each of its problems, and a dataset one for its first


# datadesk/core/listings/*.py   (one module per publisher page shape)
@dataclass(frozen=True, slots=True)
class ListedLink:
    url: str               # canonical host (admin and www are one asset, QCASH-Q04)
    title: str             # titled anchor wins over the icon anchor (WAGE-Q03)
    position: int          # from 0, in page order
    edition: EditionKey | None
    skip_reason: SkipReason | None   # what the title rule returned; a link has an edition or a
                                     # skip reason, never both or neither
    listed_at: str         # from the shape's parser: the upload stamp in the URL
@dataclass(frozen=True, slots=True)
class Listing:
    source: str
    url: str
    html_sha256: Sha256    # sha256 of html encoded as UTF-8
    links: tuple[ListedLink, ...]
def parse_listing(source: SourceEntry, url: str, html: str) -> Listing | Finding: ...
    # dispatches on SourceEntry.shape, a closed enum, to document_finder.parse,
    # phila_documents.parse or manual.parse (QSMR: URLs typed into the catalog, QSMR-Q01).
    # A shape parser returns the page's links as PageLink(title, url, listed_at), or a finding.
    # parse_listing reads each title with TITLE_RULES[source.series] and puts each URL on the
    # canonical host. A link to a file that source.mistitled names takes that record's edition.
    # Any other edition that ends outside the fiscal year in the page's URL, "/documents/fy-2016-",
    # becomes SkipReason.NOT_A_MONTH_OF_ITS_PAGE. It matches the rule's result with one arm for EditionKey, one for
    # SkipReason and a last arm that calls assert_never. BLOCK findings: listing_unsupported for
    # a shape with no parser yet or a series with no title rule, listing_unreadable from the
    # shape parser.

# datadesk/core/listings/document_finder.py
def parse(source: SourceEntry, text: str) -> tuple[PageLink, ...] | Finding: ...
    # the feed is a JSON list of categories, each with a title and its documents. It reads the
    # documents of the categories titled source.category, in feed order, and nothing else.
    # listed_at is the 14-digit upload stamp in the URL path. Text that is not JSON, no such
    # category, a document with no title or URL, and a URL with no stamp are listing_unreadable.

# datadesk/core/listings/phila_documents.py
def parse(source: SourceEntry, html: str) -> tuple[PageLink, ...] | Finding: ...
    # one link for each <tr class="clickable-row">, in page order: its data-href, and the first
    # text of its <span class="title"> with single spaces. The icon anchor of the row and the
    # page's meta tags hold other /media/ links, and none of them is read. listed_at is the upload
    # stamp. A page with no row, a row with no URL or title, and a URL with no stamp are
    # listing_unreadable.

# datadesk/core/listings/titles.py
class SkipReason(StrEnum):           # why a link names no edition; pinned (section 11.4)
    INFOGRAPHIC = "infographic"
    UNRELATED = "unrelated"
    NOT_A_QUARTER_END = "not_a_quarter_end"
    UNSTAGED = "unstaged"            # a title that names no budget stage (BIB-Q04); bib_title
    NOT_A_MONTH_OF_ITS_PAGE = "not_a_month_of_its_page"   # collections_title and parse_listing
    NAMES_NO_PERIOD = "names_no_period"                   # tax_month_title, tax_year_title and
                                                          # supplemental_title
TITLE_RULES: MappingProxyType[str, Callable[[str], EditionKey | SkipReason]]   # series -> its rule:
                                     # qcmr_title, bib_title, collections_title for
                                     # collections_city and collections_school, tax_month_title
                                     # for wage_industry and rtt, tax_year_title for
                                     # wage_residency, birt_sector and sales_sector, and
                                     # supplemental_title
def qcmr_title(title: str) -> EditionKey | SkipReason: ...
    # "infographic" anywhere in the title: INFOGRAPHIC. "Quarterly City Managers Report" or
    # "Quarterly City Manager's Report", a hyphen or an en dash, then "<Word> <D>, <YYYY>" and
    # nothing more, where <Word> is any run of letters, is a report title. A report title whose
    # date is a quarter end gives the edition Period(first day of the fiscal quarter, that date).
    # Any other report title is NOT_A_QUARTER_END, one whose word names no month included, so
    # it raises a WARN instead of vanishing. Any other title: UNRELATED. The edition comes from
    # the title alone, never from the URL.
def bib_title(title: str) -> EditionKey | SkipReason: ...
    # a Budget in Brief title names the book, "Budget in Brief" or the FY2009 adopted book's
    # "Budget Summary", in any case, and one fiscal year as "FY<YYYY>". "Approved by" gives
    # Stage.ADOPTED and "Proposed to" Stage.PROPOSED (BIB-Q02), from the title alone, since the
    # FY2011 proposed book's file is named "approved" (BIB-Q03). The edition is
    # EditionKey("bib", Period(July 1 of YYYY - 1, June 30 of YYYY), stage). A title that names
    # the book and its year and no stage is UNSTAGED (BIB-Q04), and plan_watch requests nothing
    # for it. Any other title is UNRELATED, one that names both stages, two fiscal years or a
    # year of two digits included. Of the feed's 35 books, 19 adopted and 16 proposed, no
    # title lacks a stage.
def collections_title(series: str, title: str) -> EditionKey | SkipReason: ...
    # a title that opens with "<Month> <YYYY>" is the edition of that calendar month, whatever
    # words follow. Any other title is NOT_A_MONTH_OF_ITS_PAGE. The URL is never read, since the
    # School files of July and August 2025 are named 2026 (MSCH-Q02).
def tax_month_title(series: str, title: str) -> EditionKey | SkipReason: ...
    # a title that opens with "<YYYY> Q<n>", "<Month> <YYYY>" or "<Month> to <Month> <YYYY>", with
    # a hyphen or an en dash for "to", is the edition of the last month it names. The year is that
    # month's calendar year, and after "FY" the fiscal year (WAGE-Q07). Any other title is
    # NAMES_NO_PERIOD. The URL is never read, since several file names carry another period.
def tax_year_title(series: str, basis: Window, title: str) -> EditionKey | SkipReason: ...
    # the newest year of four digits that the title names, in any order (WAGE-Q50, BSALES-Q10):
    # a fiscal year for the sales tax and a calendar year for the other two. No year is
    # NAMES_NO_PERIOD.
def supplemental_title(title: str) -> EditionKey | SkipReason: ...
    # "Supplemental Report of Revenues and Obligations FY<YYYY>" and nothing more is the edition
    # Period(July 1 of YYYY - 1, June 30 of YYYY), as each of the feed's 23 titles is. A title that
    # opens with the report's name and goes on in another way is NAMES_NO_PERIOD, which warns. Any
    # other title is UNRELATED.


# datadesk/core/watch.py
@dataclass(frozen=True, slots=True)
class ListingFetch:
    source: str
    url: str
    missing_ok: bool       # a fact from the catalog: the current fiscal year's page may 404
@dataclass(frozen=True, slots=True)
class FetchRequest:
    edition: EditionKey
    url: str
    title: str
    listed_at: str
    reason: str            # "new", "revision", "url_reused", "wayback"
    via: Via = Via.PUBLISHER   # the index line's via; WAYBACK for a capture the catalog names,
                           # and MANUAL for a held copy, whose url is its held_address
@dataclass(frozen=True, slots=True)
class WaybackLookup:
    url: str
    edition: EditionKey
@dataclass(frozen=True, slots=True)
class Gap:
    series: str
    edition: EditionKey
    note: str
@dataclass(frozen=True, slots=True)
class WatchPlan:
    fetch: tuple[FetchRequest, ...]
    wayback: tuple[WaybackLookup, ...]
    gaps: tuple[Gap, ...]
    findings: tuple[Finding, ...]
@dataclass(frozen=True, slots=True)
class PullRequestPlan:
    files: tuple[tuple[str, str], ...]   # (path in the checkout, the file's whole text)
    branch: str
    title: str
    body: str
def plan_listing_fetches(catalog: SourceCatalog, today: date) -> tuple[ListingFetch, ...]: ...
def judge_listing_responses(fetches: Sequence[ListingFetch],
                            statuses: Sequence[int]) -> tuple[Finding, ...]: ...
    # a 404 on a page the catalog marks missing_ok is no finding; any other non-200 is BLOCK
def plan_watch(catalog: SourceCatalog, listings: Sequence[Listing], index: ArchiveIndex,
               today: date) -> WatchPlan: ...
    # Last link per edition wins: the greatest listed_at, and on equal ones the latest position,
    # since the City appends a revised attachment after the original (QPOS-Q32). An edition that
    # ends before its entry's first_period_end is dropped. A kept link is requested unless an
    # indexed version of its own edition holds its URL, with reason "new" when the edition has no
    # version and "revision" when it has one. A URL that another edition holds is still requested.
    # plan_fetch rejects the bytes as content_alias when their sha is indexed under an edition other
    # than the request's, whatever URL served them. Each link skipped as NOT_A_QUARTER_END,
    # NOT_A_MONTH_OF_ITS_PAGE or NAMES_NO_PERIOD is a WARN finding with the reason as its code. An
    # earlier sha stays as a superseded version (plan_fetch). A capture of a listed source is requested, with
    # reason "new", its stamp as listed_at and Via.WAYBACK, when its edition is not dropped, has no
    # indexed version and has no kept link (step 7, S7-A), and so is a held copy, with its listed_at
    # and Via.MANUAL (step 10, S10-B). The requests are in edition order.
    # Step 3 builds the rules above, with the captures of step 7, and step 13 the rules below.
    # A URL whose sha changed under an older listing becomes url_reused plus a WaybackLookup
    # (WAGE-Q10, Q11).
    # Expected editions from the catalog minus indexed ones become gaps, after the declared lag.
    # Indexed URLs not fetched within the catalog's recheck interval become `recheck` requests:
    # the executor downloads and hashes them, and a new sha behind an unchanged listing goes
    # into the pull request as a replaced document (Codex review).
def pick_capture(cdx_rows: Sequence[tuple[str, str, str]], lookup: WaybackLookup) -> FetchRequest | Finding: ...
def with_captures(plan: WatchPlan, picks: Sequence[FetchRequest | Finding]) -> WatchPlan: ...
def plan_pull_request(plan: WatchPlan, today: date) -> PullRequestPlan: ...


# datadesk/core/fetch.py
@dataclass(frozen=True, slots=True)
class Fetched:
    request: FetchRequest
    status: int
    sha256: Sha256 | None
    size: int
    page1_text: str | None          # from PdfReader, before any decision
class StoreKey(str):                 # "pdf/<sha[:2]>/<sha>.pdf"; the constructor checks the form,
    ...                              # the two characters of the folder the sha's first two, and
                                     # raises ValueError for any other text, as Sha256 does
@dataclass(frozen=True, slots=True)
class StoreObject:
    sha256: Sha256
    dest_key: StoreKey
@dataclass(frozen=True, slots=True)
class HttpFailure:                   # a fetch that got no bytes; its code is "http_<status>"
    status: int
class Refusal(StrEnum):              # why plan_fetch refuses bytes, other than a period
    CONTENT_ALIAS = "content_alias"  # reader's refusal; pinned (section 11.4)
    SUPERSEDED_SHA_RELISTED = "superseded_sha_relisted"
    LISTED_BEFORE_CURRENT = "listed_before_current"
    PERIOD_MISMATCH = "period_mismatch"
    PERIOD_UNSUPPORTED = "period_unsupported"
    HELD_SHA_DIFFERS = "held_sha_differs"                       # not the held copy asked for
    VERSIONS_OUT_OF_ORDER = "versions_out_of_order"             # the four other codes of
    SUPERSEDES_OUTSIDE_EDITION = "supersedes_outside_edition"   # index_problem, which
    TWO_CURRENT_VERSIONS = "two_current_versions"               # add_versions can return
    BROKEN_CHAIN = "broken_chain"
@dataclass(frozen=True, slots=True)
class Rejection:
    request: FetchRequest
    reason: HttpFailure | PeriodRefusal | Refusal   # the body prints "http_<status>" or the
                                                    # member's value, matched to assert_never
@dataclass(frozen=True, slots=True)
class FetchPlan:
    store: tuple[StoreObject, ...]
    index_add: tuple[DocumentVersion, ...]
    rejections: tuple[Rejection, ...]
    pull_request: PullRequestPlan   # the new index lines, for review. files is () when
                                    # index_add is empty, and otherwise one pair, INDEX_PATH and
                                    # the rendered index after every added line. The branch
                                    # "fetch/index" and the title are fixed. The body lists each
                                    # added line (edition id, sha, URLs) and each rejection
                                    # (edition id, URL, reason).
INDEX_PATH = "packages/datadesk/src/datadesk/data/index.jsonl"
class PeriodRefusal(StrEnum):        # why a reader reads no period; pinned (section 11.4)
    UNREADABLE = "period_unreadable"
    AMBIGUOUS = "period_ambiguous"
    NOT_A_QUARTER_END = "period_not_a_quarter_end"
PERIOD_READERS: MappingProxyType[str, Callable[[str], Period | PeriodRefusal]]   # series -> its reader:
                                                                                # qcmr_period, bib_period
                                                                                # (bib, sales_sector),
                                                                                # collections_period for
                                                                                # both series,
                                                                                # tax_month_period
                                                                                # (wage_industry, rtt),
                                                                                # residency_period,
                                                                                # birt_period and
                                                                                # supplemental_period
def qcmr_period(page1_text: str) -> Period | PeriodRefusal: ...
    # finds every "PERIOD ENDING" caption on page 1 (QCASH-Q05, QOBL-Q04), in any case, with a
    # word boundary before PERIOD and after ENDING, and any run of whitespace between words,
    # line breaks and U+00A0 included (QOBL-Q02). Each caption must be followed by a readable
    # "<Month> <D>, <YYYY>". Its month word is any run of word characters that is a key of
    # MONTHS after casefold, its day makes a real date, the comma is optional and the year is
    # not followed by another digit. The bare date that the cover also prints is not read. No
    # caption, or any caption without a readable date after it, is UNREADABLE, so an
    # unreadable phrase beside a readable one is unreadable. Captions that name two dates are
    # AMBIGUOUS. A date that is not a quarter end is NOT_A_QUARTER_END. Any other date gives
    # Period(first day of its fiscal quarter, the date), so a September 30, 2021 cover is
    # FY2022 Q1 (QPOS-Q34).
def bib_period(page1_text: str) -> Period | PeriodRefusal: ...
    # reads every "FISCAL YEAR <YYYY>" and "Fiscal <YYYY>" phrase of page 1, in any case, with a
    # word boundary before FISCAL and no digit after the year. The cover prints "FOR FISCAL
    # YEAR 2009", and page 1 of the FY2010 book is a contents page that prints "Fiscal 2010".
    # No phrase is UNREADABLE, phrases of two years are AMBIGUOUS, and one year gives
    # Period(July 1 of YYYY - 1, June 30 of YYYY). NOT_A_QUARTER_END is never a book's. A
    # scan's page 1 has no word (BIB-Q36), so each of the five has a word source that skips
    # confirm_period (section 6.3). It reads "Fiscal Year <YYYY> Collections" of a sales tax
    # report too, whose first page is its newest year (BSALES-Q11).
def supplemental_period(page1_text: str) -> Period | PeriodRefusal: ...
    # reads every "Fiscal Year Ended June 30, <YYYY>" phrase of the cover, in any case (SUPCAP-Q45),
    # and takes the year as bib_period does: no phrase is UNREADABLE, phrases of two years are
    # AMBIGUOUS, and one year gives Period(July 1 of YYYY - 1, June 30 of YYYY).
def collections_period(page1_text: str) -> Period | PeriodRefusal: ...
    # the "MONTH OF <month>" that stands before FISCAL YEAR TO DATE names the month, so a sentence
    # above or below that caption does not (MCITY-Q07, MSCH-Q05), and on a page without one a
    # "<Month> <D>,<YYYY>" on a line of its own does (City, October 2018). The word is a key of
    # MONTHS or one of two misprints listed beside the reader, SEPTMEBER and SEPT (MCITY-Q06). The
    # one "FY<YYYY>" on the page dates it. City March 2016 prints none, so a page without one takes
    # the year printed after the month's name (MCITY-Q04). No month or no year is UNREADABLE, and
    # two years are AMBIGUOUS.
def tax_month_period(page1_text: str) -> Period | PeriodRefusal: ...
    # the latest month that page 1 prints with its year, as "Jan 2014", "Mar-21", "Jul - Sep 2021"
    # or "April 2022 - June 2022" (WAGE-Q14), since the other columns are earlier years. A page
    # that prints "FYTD <YYYY>" is a year to date: its last month is the one that its title names,
    # "July - December", in the latest fiscal year (WAGE-Q34). A page with neither is UNREADABLE.
def birt_period(page1_text: str) -> Period | PeriodRefusal: ...
    # the newest year of the "Period: 12/31/<YYYY>" line (BSALES-Q17), and never the Tax Year
    # caption (BSALES-Q18). No such line is UNREADABLE.
def residency_period(page1_text: str) -> Period | PeriodRefusal: ...
    # the newest year of "Calendar Years <YYYY> and <YYYY>" or "... through <YYYY>". No such title
    # is UNREADABLE.
def confirm_period(series: str, page1_text: str, expected: EditionKey,
                   notes: Sequence[EditionNote]) -> Period | Finding: ...
    # reads page 1 with PERIOD_READERS[series] and matches the result with one arm for
    # PeriodRefusal, one for Period and a last arm that calls assert_never. Each finding is BLOCK,
    # with expected.id() as its subject: period_unsupported for a series with no reader, and for a
    # refusal its value, so Finding.code stays a plain str. A printed period equal to
    # expected.period is confirmed. Another one is confirmed only by a PRINTED_PERIOD note on page 1
    # or on no page that quotes the words that print the period. Page 1 holds the note's printed
    # text, both compared with each run of whitespace made one space, with no word character right
    # before it and none right after it, so a quote cut from inside a longer word such as SUBPERIOD
    # clears nothing. The series reader reads that text alone as the very period page 1 prints, so a
    # blank note, or one that quotes other words, clears nothing. The note's value is the printed
    # end in ISO form. Then the printed period is returned. Otherwise it is period_mismatch
    # (QOBL-Q06). No note clears a refusal. The caller passes only the notes of the sha at hand.
    # A reader for a later step: "Quarterly School Manager Report" and its period ending date
    # (QSMR).
def plan_fetch(fetched: Sequence[Fetched], index: ArchiveIndex,
               notes: Sequence[EditionNote], records: RepoRecords) -> FetchPlan: ...
    # a fold over fetched in input order. A working index starts as index and grows by
    # add_versions after each added line, so two requests in one batch see each other. The
    # first rule that fits a fetch decides it:
    # 1. A status other than 200, or no sha, is the rejection HttpFailure(status). Bytes for a held
    #    copy whose sha its address does not name are "held_sha_differs". Its line has no url.
    # 2. A sha indexed under another edition is "content_alias" (MSCH-Q01).
    # 3. A sha indexed under the request's edition that is not its current version is
    #    "superseded_sha_relisted". With bytes A, then B, then A again, B stays current.
    # 4. The current sha at a URL its line holds adds nothing.
    # 5. The current sha at a new URL stores nothing and adds the line with urls (url,) and the
    #    request's listed_at. add_versions merges it into the held line, which keeps the later
    #    listed_at. So after a repost, new bytes listed before the repost are
    #    "listed_before_current" by rule 6.
    # 6. A new sha goes to confirm_period with page1_text, or "" when it is None, and the notes
    #    whose doc_sha256 is the sha. A finding is a rejection with the member of PeriodRefusal
    #    or Refusal that its code names. The exception is a
    #    sha that a WordSourcePlan of the records file of the request's edition (its stem, as
    #    EditionKey.stem writes it) gives to OCR with no pages named: a scan, whose cover no
    #    reader reads, skips confirm_period and its printed_period is None (step 7, S7-A). Any
    #    other file still needs its cover. run_fetch reads the cover of a file whose fonts lack
    #    a map through its [[glyph_names]] (section 4.2, QPOS-Q38). New bytes whose
    #    listed_at is earlier than the current version's are "listed_before_current". Otherwise
    #    the sha gets one StoreObject and a DocumentVersion with the confirmed printed_period and
    #    the request's via that supersedes the current version. An equal listed_at supersedes
    #    too. A finding from add_versions is a rejection with the member of Refusal that its
    #    code names.
def pdf_key(sha: Sha256) -> StoreKey: ... # "pdf/<sha[:2]>/<sha>.pdf", the archive's key for a PDF


# datadesk/core/index.py
# The index file is packages/datadesk/src/datadesk/data/index.jsonl. Each line is one
# DocumentVersion as a JSON object: its keys sorted at every level (section 10), the edition as
# series, period start, period end and stage (never the id alone, which drops the start), dates
# in ISO form, printed_period an object or null, and a newline after every line. The empty
# index is "".
def parse_index(jsonl: str) -> ArchiveIndex: ...         # splits on "\n" alone, then sorts
    # builds each sha256, and each supersedes that is not null, with Sha256, so it raises
    # Sha256's ValueError on a line whose sha256 or supersedes is not a string of 64 lowercase
    # hex characters, the form hexdigest() writes. It builds the sha256 before it reads urls, so
    # a line with both wrong reports the sha. It raises ValueError on a line whose urls is not a
    # JSON list. A fetch run writes neither line, since the shell passes plan_fetch the
    # hexdigest() of the bytes and render_index writes urls as a list. So in the checkout only a
    # hand edit makes one, and parse_index refuses it rather than fold the case or split a
    # string into characters
def render_index(index: ArchiveIndex) -> str: ...        # sorted, one JSON object per line
def add_versions(index: ArchiveIndex, new: Sequence[DocumentVersion]) -> ArchiveIndex | Finding: ...
    # a new version whose sha and edition are indexed adds each URL that line lacks, after the
    # URLs it holds. When a URL joins, the line holds each URL once and takes the later of its
    # own listed_at and the new version's, and nothing else changes. A version with no URL the
    # line lacks leaves the line exactly as it was, its URLs and listed_at included. The result
    # must pass index_problem, so a sha under another edition is a content_alias finding


# datadesk/shell/loaders/records.py: in the shell (section 4), and listed here beside its values
def load_records(texts: Sequence[tuple[str, str]], index: ArchiveIndex,
                 tables: frozenset[str]) -> RepoRecords | Refused: ...
    # (path, text) of each records file, data/records/<series>/<stem>.toml, whose stem names
    # its edition. tables: the names of the TABLES entries, which gather_repo passes. Strict pydantic models private to the module read each record on its own,
    # which gives its first problem. Step 7's S7-A reads [[word_source]] alone, and an array of
    # another kind is records_unknown_field until its reader lands. Every problem is a BLOCK
    # finding: records_not_toml, records_bad_value (a sha that is not one, a source that is no
    # SourceKind, pages that WordSourcePlan refuses), records_missing_field, records_unknown_field,
    # records_wrong_type, records_duplicate_id, records_two_word_sources (two word sources of one
    # file), and records_wrong_edition: once the index holds a record's file, or the edition its
    # records file names, the file must be a version of that edition. Before then the record
    # waits, since a scan's record must exist before its fetch indexes it. S7-D reads
    # [[table_pages]], whose turn is an integer that Turn holds, and adds records_two_table_pages
    # (two records of one file and table, which declared_run cannot choose between, F074) and
    # records_bad_value for a turn that is not 0, 90, 180 or 270; an id is unique across every
    # kind, and records_wrong_edition holds every kind of record as it holds a word source.
    # S7-E reads [[note]], whose page a note on no one page omits, and [[reading]], whose box is
    # [x0, top, x1, bottom] in points and whose reading a null reading omits, since TOML has no
    # null. records_bad_value adds a kind that is no NoteKind, an inverted box, and a reading
    # that fails clause 1 (digits_kept) or clause 6 (a text layer reading of a seen for which
    # prints_confusable holds) of section 16.2, the two clauses that need no cell. Decision 36
    # reads [[correction]], whose box is a reading's, whose reading is never omitted and whose
    # read_on is a TOML date, and refuses one that fails correction_ok as records_bad_value
    # (section 16.4). Decision 51 reads [[untested]], with a correction's keys, and refuses one
    # that fails untested_ok as records_bad_value (section 16.5). Decision 52 reads [[panel]],
    # with a correction's keys less read_by and read_on, and with grade and others, an array of
    # texts that may be empty and is never omitted. It refuses a grade that is no Grade and what
    # PanelReading refuses as records_bad_value (section 16.6). BH-D reads a note's row, which
    # a note names as the text of a RowKey and omits where it names none, and refuses as
    # records_bad_value a row that RowKey.parse refuses and a row on a note of another kind than
    # BLANK_CELL and LABEL_UNREAD. The rows of FY2008 Q1 read a note's box, four numbers in points
    # as a reading's, and refuse as records_bad_value a box on a note of another kind than
    # LABEL_UNREAD, and a LABEL_UNREAD note with no box, with no row or with a printed. Step 8
    # (S8-A) reads the table that a note and a reading of any kind must each name, as
    # records_missing_field refuses, and adds records_unknown_table, with the record's id as its
    # subject, for a table pages record, a note or a reading of any kind whose table is not in
    # tables. S8-D adds records_two_cutoffs, with "<sha>:<table>", for two CUTOFF
    # notes of one file and table, and records_bad_value for a CUTOFF note whose value is no
    # "YYYY-MM" (F076), and S8-G for one of year 0 or of December 9999. A HEADER_MISREAD note
    # whose value has another count of words than its printed is records_bad_value. The report of
    # September 30, 2026 reads [[glyph_names]], whose names is a TOML table from a code, written as
    # Python prints it, to its text. It refuses as records_bad_value a key that is no code and what
    # GlyphNames refuses, and adds records_two_glyph_names, with "<sha>:<font>", for two records of
    # one file and font. The reports of 2007 add other_turns to [[table_pages]], a TOML table from
    # a page, written as a code of [[glyph_names]] is, to its turn. It refuses as records_bad_value
    # a key that is no page, a turn that Turn does not hold and what TablePages refuses. S11-C adds
    # pages and render, and refuses as records_bad_value a render that is no Renderer. S9-C reads
    # [[dash_rule]]: a meaning that is no DashMeaning, a row that is no RowKey and a blank id are
    # records_bad_value, and an empty list of columns or of rows is records_wrong_type. S12-C reads
    # [[expected_tables]], whose absent is a TOML table from a statement to its reason, and refuses
    # as records_bad_value what ExpectedTables refuses. S12-D reads its no_total, a table like absent,
    # and adds records_two_expected_tables, with "<sha>:<table>", for two lists of one table of one
    # file. Later kinds add their own refusals


# datadesk/shell/loaders/acks.py: in the shell (section 4), and listed here beside its values
def load_acks(texts: Sequence[tuple[str, str]], index: ArchiveIndex) -> tuple[AcksFile, ...] | Refused: ...
    # (path, text) of each data/acks/<dataset>/<stem>.toml, whose folder names its dataset and
    # whose stem names its edition. It reads [[acknowledgment]] and its
    # [[acknowledgment.expects]] as section 8.4 writes them, each acknowledgment on its own,
    # and sorts the parts of each expectation's operands. Every problem is a BLOCK finding:
    # acks_not_toml, acks_bad_value (a blank id, 67-5; a kind that is no AckKind; a row key
    # with an occurrence part, change 6; a residual or an operand value not in fixed point; an
    # operand's table with an instance part that has no "=", step 8, S8-A),
    # acks_missing_field (an expectation with no row or no column, 65-9), acks_unknown_field,
    # acks_wrong_type, acks_duplicate_id across every file, and acks_wrong_edition, which holds
    # each expectation's file to the stem's edition as records_wrong_edition holds a record
def load_legacy_acks(text: str) -> tuple[LegacyAck, ...] | Refused: ...
    # the acknowledge_totals records of an old layout file, which is YAML; the one reader of
    # YAML (section 12.5). legacy_not_yaml, or the first problem as pydantic reports it. A
    # record's edition is that of its layout's one document, or in a layout of many that of the
    # document its evidence names, by quarter or by month (step 9, S9-D)


# datadesk/core/records.py
def records_for(records: RepoRecords, sha: Sha256, period: Period) -> EditionRecords: ...
    # the records of the file, from every records file: word sources, table pages, notes,
    # readings, corrections and glyph names; period is for the records of a period, of which no
    # kind is loaded yet
def ocr_source(records: EditionRecords) -> WordSourcePlan | None: ...
    # the file's word source of source OCR with no pages, when a TablePages record declares some
    # of its pages; the plan then reads those pages alone from their archived envelopes. A word
    # source of another form changes no word job, so it stays an unused_record (step 7, S7-D)
def unused_records(records: EditionRecords, used: frozenset[str]) -> tuple[Finding, ...]: ...
    # a BLOCK unused_record finding, with the subject "<sha8>:<record id>", for each word
    # source, table pages record, note, reading, correction, glyph names, dash rule and list of
    # statements whose id is not in used
def drop_noted_lines(lines: Sequence[Line], notes: Sequence[EditionNote],
                     page: int) -> tuple[tuple[Line, ...], frozenset[str]]: ...
    # removes the one line whose whole text is a DROP_LINE note's printed text on that page, and
    # gives the ids of the notes that did; a text on no line, or on two, removes nothing
def illegible_pages(notes: Sequence[EditionNote], sha: Sha256,
                    run: Sequence[PageLines]) -> tuple[frozenset[int], frozenset[str]]: ...
    # the pages of the HEADER_ILLEGIBLE notes of this sha, and their ids. Step 7 (S7-E): a
    # note names its page only when the page is in the table's run and a line of it prints
    # the note's non-empty printed text, so a note on a wrong page binds nothing and stays
    # unused (F065, F066); a note on no page names none
def reread_headers(
    notes: Sequence[EditionNote], sha: Sha256, run: Sequence[PageLines], body: BodyRule
) -> tuple[tuple[PageLines, ...], tuple[Finding, ...], frozenset[str]]: ...
    # the run's pages with each word that a HEADER_MISREAD note of this sha names in its value's
    # text, before they are cut, so the heading checks and caption_printed read the page's words.
    # A note stands only on an OCR page of the run whose header, the lines above its body, holds
    # printed once on one line, and only when another page of the run holds value on one line of
    # its header, word for word, as OCR read it. Any other note of the sha, and a second note on
    # the same words, changes nothing and is a BLOCK header_note_unproven finding with the subject
    # "<sha8>:<note id>" on the note's page. The ids are of every note read, so a refused one is
    # no unused_record. No word below a header changes, so no note changes a value. The parsers of
    # Tables O-2 and O-3 call it
def declared_run(records: Sequence[TablePages], table: str) -> tuple[PageRun | None, frozenset[str]]: ...
    # the run a TablePages record names for this table, and its id for the used set; raises
    # ValueError when two records name the table, or when its record lists more than one run
def unread_places(
    doc: Document, table: str, notes: Sequence[EditionNote], readings: Sequence[CellReading]
) -> tuple[Document, tuple[Finding, ...], frozenset[str]]: ...
    # the file's words with a new one at each place of the table where OCR read none (Table O-2 of
    # FY2008 Q1). Each word of a LABEL_UNREAD note's label goes in the note's box, and one word with
    # no text in the box of each record whose seen is empty. A new word takes the next free index of
    # its page and an OCR confidence of 0. A place stands only on a scanned page, and only when its
    # box, grown by one point, holds the middle of no word that OCR read. Any other adds no word
    # and is a BLOCK unread_place_unproven finding with the subject "<sha8>:<record id>". The ids
    # are of every note read, so a refused one is no unused_record. The kit reads a word with no
    # text as Unreadable, so the record of the same box is the cell's and gives it no value
def words_of(doc: Document, tables: Sequence[Table]) -> dict[WordRef, Word]: ...
    # step 9 (S9-C): each word of the file by its ref, with the parts of each word that
    # split_numeric_runs cut and that a cell or a label of the tables names (MCITY-Q62).
    # misplaced_labels, verify_cell_provenance and to_release_rows look words up in it (68-6)
def misplaced_labels(
    doc: Document, tables: Sequence[Table], notes: Sequence[EditionNote]
) -> tuple[Finding, ...]: ...
    # a BLOCK label_note_unproven finding for each LABEL_UNREAD note whose words in doc are not
    # the whole label of the row that its row names
def lane_box(page: CutPage, row: Row, column: str) -> Box | None: ...
    # the column's lane across the row's line on the page, or None when the page binds no lane to
    # the column. The release rows give it to a blank cell, and the panel to a cell of a row in
    # part unread
def blank_cells(
    table: Table, notes: Sequence[EditionNote],
    unprinted: frozenset[tuple[RowKey, str]] = frozenset(),
) -> tuple[tuple[Finding, ...], frozenset[str]]: ...
    # step 7 (S7-E, 68-2): a BLOCK blank_cell finding, on the row's page with the subject
    # "<sha8>:<table>:<row key>", for each cell of a printed column that holds no word, unless
    # a BLANK_CELL note on the table's file names its page, label_printed(row.label) and its
    # column; the ids of the notes that named a blank cell, for the used set. A cell of a SPARSE
    # column gives none (step 8, S8-A), and nor does a row and column that `unprinted` names, a
    # cell that no page of the table prints (step 10, S10-C, BSALES-Q38). A check that
    # lacks an operand does not fail, so without it a number the words miss passed the gate.
    # A HEADING row gives none, since it holds no value. Over the 14 text books of the
    # obligation history the gate then sees the 8 blank cells of the pages, where heading
    # rows would add 5,254 more (BH-C). BH-D: a note that names a row excuses that row alone,
    # and one that names none excuses the cell only where its page prints the label on one
    # row of the table. Where it prints it on more, the cell stays a finding whose message
    # says a note names its row, and the note stays unused, so a note never excuses a row it
    # was not written for. The table is where the rows are seen, so the rule lives here and
    # not in the loader
def label_printed(label: Label) -> str: ...
    # the label's words as printed, marks kept and the line number that leads them dropped,
    # as ReleaseRow.label_printed and a BLANK_CELL note write it (QPOS-Q10)


# datadesk/shell/loaders/registry.py: in the shell (section 4), and listed here beside its values
def load_registry(texts: Sequence[tuple[str, str]]) -> Registry | Refused: ...
    # (path, text) of each file. A file holds arrays of tables named by EntityKind values,
    # [[department]], [[fund]], [[group]] and the rest, then [[alias]] and [[relation]]. A
    # name, code or parent is an inline table { value, first_fy, last_fy }, and a name may add
    # tables, which a code or a parent refuses as registry_unknown_field. Strict pydantic
    # models private to the module read each record on its own, which gives its first
    # problem, and a repeated entity id is registry_duplicate_id


# datadesk/core/registry/resolve.py
def resolve(reg: Registry, kind: EntityKind, label: Label, scope: LookupScope) -> Resolution: ...
    # LookupScope(table, fiscal_year, edition). Candidates: official names valid in that FY
    # whose tables, if any, include `table`, plus aliases whose tables include `table`, whose
    # FY range holds it and whose editions, if any, include `edition`. Exact on norm, then on
    # squash. No prefix or fuzzy rule.
    # DEPARTMENT takes the GROUP entities too, since a table prints a group as one department
    # (section 7.2). The matches of one entity are Resolved, of two or more Ambiguous with the
    # ids sorted, and of none Unknown, each with the label's text without marks (BH-C)
def resolve_fund(reg: Registry, banner: str, code: str | None, fiscal_year: int) -> Resolution: ...
    # official names only, exact on norm, then the code, each in its fiscal years (BIB-Q45)
def labels_for(reg: Registry, entity: str, scope: LookupScope) -> tuple[str, ...]: ...
    # every printed form the registry allows for this entity in this table, year and edition
def normalize_printed_code(code: str) -> str: ...
    # "010" -> "01", "02-150" -> "15". FY2021 prints "011" and "01-011" for one fund, both "011"
def lint_registry(reg: Registry, schemas: Sequence[RowSchemaSource]) -> tuple[Finding, ...]: ...


# datadesk/core/rowschemas.py
@dataclass(frozen=True, slots=True)
class RegistryLabels:
    entity: str
    forms: tuple[str, ...]           # "{name}" once and no other field; ("{name}",) by default


@dataclass(frozen=True, slots=True)
class EditionLabel:                  # a spelling that holds in the files it names alone
    label: str                       # "Early Childhood, Youth & Women's Hith." (ENT-Q06)
    editions: tuple[Sha256, ...]     # one or more; ValueError for none


@dataclass(frozen=True, slots=True)
class SchemaLabels:
    labels: tuple[str, ...]          # a table line's own labels: "Civilian", "TOTAL ALL FUNDS"
    edition_labels: tuple[EditionLabel, ...] = ()   # [[row.edition_labels]], section 5.1


@dataclass(frozen=True, slots=True)
class RowSource:                     # one [[row]], before schema_for narrows it
    key: RowKey
    kind: RowKind
    labels: RegistryLabels | SchemaLabels   # one home per spelling, never both (change 11)
    parent: RowKey | None = None
    within: RowKey | None = None
    follows: RowKey | None = None
    presence: Presence = Presence.REQUIRED
    unit: str | None = None
    periods: tuple[Period, ...] = ()          # empty: every edition; an open end is date.min
                                              # or date.max, written "" in `periods`, or
                                              # left out of `since` and `until` (section 5.1)
    absent_editions: tuple[Sha256, ...] = ()


@dataclass(frozen=True, slots=True)
class RowSchemaSource:
    table: str
    rows: tuple[RowSource, ...]
    root: RowKey | None = None
    drop: tuple[str, ...] = ()
    truncation: Truncation = Truncation.NONE


def schema_for(source: RowSchemaSource, version: DocumentVersion, reg: Registry) -> RowSchema: ...
    # keeps RowDefs with no periods or a period that holds the edition's period end, and whose
    # `absent_editions` do not name its sha (MSCH-Q23); fills an entity row's labels from
    # labels_for() and the row's `forms` templates ("{name} Total", "{name} - Total", QPOS-Q37);
    # a table line's labels, then each of its edition labels that names the sha (ENT-Q06)


# datadesk/shell/loaders/rows.py: in the shell (section 4), and listed here beside its values
def load_row_schema(table: str, toml_text: str) -> RowSchemaSource | Refused: ...
    # strict pydantic models private to the module read the file's own keys, then each [[row]]
    # on its own, which gives its first problem; a [[row]] with `entity` and `labels` or
    # `edition_labels` is refused: one home per spelling (change 11). Two rows may have one key
    # when no edition is in the spans of both, so a line may change its block. The four short
    # forms of a row are in section 5.1


# datadesk/core/measures.py
def scope_for(version: DocumentVersion, table: TableId, printed: frozenset[str],
              notes: Sequence[EditionNote]) -> tuple[Scope, frozenset[str]]: ...
    # actual_through is the period end, or the last day of the month that a CUTOFF note of
    # this sha and table gives as "YYYY-MM" (fact 4 of the step 8 plan); ValueError for two
    # such notes, which the loader refuses first; returns the id of the note it read, which a
    # parser whose measures read actual_through adds to its used set (F081). It never sees a
    # cell.
def measure_for(measures: MeasureSet, row: RowKey, column: str) -> MeasureSpec: ...
    # the override whose match the row's parts hold, else the column's spec; ValueError for
    # two overrides that match, KeyError for a column with no spec
def period_of(stated: Stated, scope: Scope) -> Period: ...
    # the dates a stated column covers, through periods.fiscal_period; a quarter is the fiscal
    # quarter that holds the last month of the edition's period, and a fiscal month of a grid is
    # a month of the edition's fiscal year, each with `year` added to its year
def dated_as(measures: MeasureSet, row: RowKey, column: str) -> Stated: ...
    # the stated column whose window and period a column is published under. A stated column:
    # itself. A derived column with dated_by: dated_as of that operand, so an operand that is
    # itself derived is followed to a stated one. A derived column with none: every operand's
    # dated_as has one window, year and month, and it returns the first. ValueError when they
    # differ, when a column on the way is NotPublished, and when a column dates itself
def subject_of(spec: MeasureSpec, scope: Scope) -> Subject | None: ...
    # None for Derived and NotPublished: computed columns are never matched across editions
def description(meaning: Meaning) -> tuple[object, ...]: ...   # the comparable form the catalog test uses


# datadesk/core/parse_plan.py
class WordKey(str):                      # the key of a word cache entry; equals its text
    __slots__ = ()
    def __new__(cls, text: str) -> "WordKey": ...   # ValueError for anything but a str of 64
                                                    # lowercase hex characters; builds from the
                                                    # characters it matched, as Sha256 does
    def __repr__(self) -> str: ...                  # WordKey('7c4a...')
def word_key(doc_sha256: Sha256, pages: tuple[int, ...], tool: str) -> WordKey: ...
    # sha256 of json.dumps([FORMAT, doc_sha256, list(pages), tool], separators=(",", ":")),
    # with FORMAT from codec, so a new format number gives new keys
@dataclass(frozen=True, slots=True)
class WordJob:
    doc_sha256: Sha256
    pages: tuple[int, ...]               # empty means every page
    source: SourceKind
    cache_key: WordKey
    names: tuple[GlyphNames, ...] = ()   # the file's glyph names, which the reader reads through
    def __post_init__(self) -> None: ...  # ValueError: a page below 1, or pages that are not
                                          # strictly ascending, a repeat included
def text_layer_job(doc_sha256: Sha256, pages: tuple[int, ...], names: Sequence[GlyphNames],
                   tool: str) -> WordJob: ...
    # the one way a text-layer job is built, for plan_parse, fixture and crops, under
    # word_key(doc_sha256, pages, named_tool(tool, names))
@dataclass(frozen=True, slots=True)
class ParseJob:                          # no cache key: the parse cache is dropped (section 18.4)
    doc_sha256: Sha256
    table: str                           # a TABLES entry name, looked up in a static tuple
    word_keys: tuple[WordKey, ...]
def ocr_word_key(page: OcrPage) -> WordKey: ...
    # word_key(page.doc_sha256, (page.number,), page.tool): one cache entry for each OCR page,
    # whose tool string names the config, the turn and OCR_WORDS (step 7, S7-D)
@dataclass(frozen=True, slots=True)
class ParseSnapshot:                     # what plan_parse reads; the shell builds it once
    index: ArchiveIndex
    records: RepoRecords                 # whose word sources and TablePages name a scan's pages
    cached: frozenset[WordKey]           # LocalCache.keys(), read once
    tool: str                            # PdfReader.tool(), which every text-layer key holds
                                         # as named_tool gives it
    archived: frozenset[str]             # ObjectStore.list(OCR_PREFIX), read once
@dataclass(frozen=True, slots=True)
class ParsePlan:
    extract: tuple[WordJob, ...]         # whole-document text-layer jobs whose key the cache lacks
    decode: tuple[OcrPage, ...]          # a scan's declared pages whose words the cache lacks,
                                         # when every page that their table declares is archived
    parse: tuple[ParseJob, ...]          # one for each current version and table of its series,
                                         # but a table of a scan that waits or declares no page
    waiting: tuple[ParsedDocument, ...]  # a Waiting result for each table of a scan with a
                                         # page of its own that has no envelope
    ocr_missing: tuple[OcrPage, ...]     # those pages
    @property
    def to_ask(self) -> tuple[OcrPage, ...]: ...     # those of OCR_CONFIG, for ocr --spend
    @property
    def to_import(self) -> tuple[OcrPage, ...]: ...  # the others, for ocr --saved
def plan_parse(snapshot: ParseSnapshot) -> ParsePlan: ...
    # a version is current when no version of its edition supersedes it, and a series no
    # TABLES entry names gets no job. A scan, whose records give ocr_pages, is read from the
    # archived envelopes of its declared pages alone, each page under ocr_word_key, and its text
    # layer is never read. Each table of a scan waits for its own declared pages alone (step 8,
    # S8-A). When one of them has no envelope, the table gets a Waiting result in place of a
    # parse and the page joins ocr_missing, so the edition stops alone (section 4.5), and the
    # scan's other tables are parsed. A table of a scan that declares no page gets no job, so
    # check_all gives it not_parsed. Every other version is read whole, by the text_layer_job of
    # its glyph names. Each version gets a ParseJob for each TABLES entry of its series.
    # The design's OcrPlan and plan_ocr are not built: ocr_missing is the OCR plan, each
    # OcrPage names its config and its archive key, and the ocr command prints it (step 7, S7-D)
CONFIDENCE_FLOOR = 95.0                  # decision 8: one OCR floor for every series
def parse_context(job: ParseJob, repo: RepoSnapshot) -> ParseContext: ...
    # the file's index entry (KeyError for a sha the index lacks), the job's row schema, which is
    # that of its table's dataset where the dataset's tables share one (step 10, S10-D),
    # narrowed by schema_for, the registry, and the file's notes and TablePages records from
    # records_for, with CellRecords(readings, rules, CONFIDENCE_FLOOR, pinned_floor) of the file's
    # readings (step 7, S7-E) and dash rules (step 9, S9-C), whose pinned_floor is the job's
    # table's TABLES entry's, or None for a table with no entry (step 8, S8-G, decision 46).
    # Each record but a word source and a font's glyph names is the job's table's alone, by
    # EditionRecords.of_tables (step 8, S8-A)
def run_parse_job(job: ParseJob, doc: Document, ctx: ParseContext) -> ParsedDocument: ...
    # ValueError unless the document, the job and the context are of one file (F064), then
    # unread_places, TABLES lookup and entry.parse on the document with the new words, which the
    # ParsedDocument holds, and misplaced_labels on the tables. Their findings join the result's.


# datadesk/core/glyphs.py: built for the report of September 30, 2026 (QPOS-Q38)
@dataclass(frozen=True, slots=True)
class CodedFont:                         # one Type0 font of the form that section 2.2 gives
    name: str                            # with its subset tag
    program: bytes                       # the TrueType program; b"" for a font of another form
    names: tuple[tuple[int, str], ...] | None   # its ToUnicode map, or None when it has none
    printed: tuple[tuple[int, tuple[int, ...]], ...]   # each code that a page prints, its pages
class WhyUnnamed(StrEnum):
    NO_LIKE_GLYPH = "no_like_glyph"      # no like font of the name names the same glyph, or the
                                         # font has a map, which lacks the code
    NAMED_APART = "named_apart"          # two such fonts give the code different texts
@dataclass(frozen=True, slots=True)
class Unnamed:                           # a code that a page prints and that neither its font's
                                         # map nor a record names
    font: str
    code: int
    pages: tuple[int, ...]
    why: WhyUnnamed
def propose_names(doc_sha256: Sha256, fonts: Sequence[CodedFont],
                  like: Mapping[Sha256, Sequence[CodedFont]]
                  ) -> tuple[tuple[GlyphNames, ...], tuple[Unnamed, ...]]: ...
    # the rule of section 2.2, over head, maxp, loca, glyf, hhea and hmtx of each program. A
    # program that ends inside a table, a glyph that ends inside its record, a composite that is
    # a part of itself, and a tagged name that two different fonts of the file share give no name
def named_tool(tool: str, names: Sequence[GlyphNames]) -> str: ...
    # tool itself for no names, so a file with none keeps its word keys; otherwise tool with
    # ";glyph_names=<sha256>" of each font with its codes and texts, in any order of the records


# datadesk/core/ocr.py: built at step 7, S7-D (VAL-Q07)
OCR_DPI = 300
OCR_CONFIG = "textract:AnalyzeDocument;FeatureTypes=TABLES;image=png;dpi=300"
OCR_PREFIX = "ocr/"
OCR_WORDS = 1                            # numbers what textract_to_document makes of a response
ENVELOPE = 1                             # numbers the envelope's layout
@dataclass(frozen=True, slots=True)
class OcrPage:                           # one declared page of a scan, read by OCR
    doc_sha256: Sha256
    number: int
    turn: Turn                           # turn_of its TablePages record
    config: str                          # OCR_CONFIG, with ";render=pymupdf" for a page of a
                                         # record whose render is PYMUPDF
    @property
    def key(self) -> str: ...            # ocr/<sha>/<page>/<sha256 of [config, turn]>.json
    @property
    def tool(self) -> str: ...           # "<config>;turn=<turn>;words=<OCR_WORDS>"
def ocr_pages(records: EditionRecords) -> tuple[OcrPage, ...]: ...
    # every page a TablePages record of the file declares, by number, when ocr_source gives a
    # word source; none otherwise
def ocr_envelope(page: OcrPage, width: float, height: float, rotation: int,
                 response: bytes) -> bytes: ...
    # one JSON object, keys sorted, no spaces, ASCII: config, doc_sha256, format (ENVELOPE),
    # height, page, response (the raw response as text), response_sha256 (of its bytes),
    # rotation, turn and width; ValueError for a response that is not UTF-8, or a NaN or
    # infinite size
def textract_to_document(sha: Sha256, envelopes: Sequence[tuple[OcrPage, bytes]]) -> Document: ...
    # each WORD block of a response gives one word: its text verbatim, its confidence, and its
    # box in points in the page's frame, each BoundingBox fraction times the envelope's width
    # or height; its index counts the WORD blocks from 0 in the response's order; no style,
    # no size and no rule. ValueError for an envelope of another layout or format, one whose
    # sha, page, config or turn is not its OcrPage's, a response whose sha256 is not the
    # envelope's, blocks that are not Textract's as read here, a page of another file than
    # sha, and two envelopes of one page


# datadesk/core/codec.py
FORMAT = 1                               # numbers the byte layout; every word key holds it
def encode_document(doc: Document) -> bytes: ...
    # one JSON object: asdict(doc) and "format": FORMAT, keys sorted, separators (",", ":"),
    # UTF-8 with surrogatepass, so any str encodes; ValueError for a NaN or an infinity. One
    # document always gives the same bytes; equal documents may not, since 0.0 == -0.0
def decode_document(data: bytes) -> Document: ...
    # each sha through Sha256, each value through its kit constructor, tuples, SourceKind
    # members; ValueError for bytes that are not such UTF-8 JSON, a NaN or an infinity, a format
    # that is not the int FORMAT, a missing key, a value of the wrong JSON kind, or a value a
    # constructor refuses
def render_fixture(page: Page) -> str: ...
    # a word fixture: a module that imports the kit's types, binds SHA = Sha256('...') and
    # PAGE = Page(...), each field written out, one Word or Rule on a line, words' refs naming
    # SHA, every number and text as its repr, so an int width stays an int; run, it gives a
    # PAGE equal to the page, which renders to the same text; ValueError for a NaN or infinity
def encode_parse_result(result: ParseResult) -> bytes: ...   # not built: the parse cache is
def decode_parse_result(data: bytes) -> ParseResult: ...    # dropped (section 18.4)


# datadesk/core/checks/series.py: built at step 8, with the first cross-table check (decision 24)
def cross_edition_checks(dataset: str, tables: Sequence[tuple[DocumentVersion, Table]],
                         notes: Sequence[EditionNote]) -> CheckSet: ...
    # WARN severity. Two relations. One is generic, same_subject_agrees: two editions that print
    # the same (series_of the table, row key, Subject) of an actual, an adopted budget or a proposed
    # budget should print the same value (section 6.4), and each cell keeps its own table's id
    # (step 10, S10-C). Each later edition's Amount is a CellsEqual of
    # FileCellSel cells against the earliest edition that prints the subject, within the later
    # table's declared rounding. It covers prior columns against earlier editions, the adopted
    # budget across a year's quarters, and Q4 against the next FY-1 actual. `notes` gives the
    # CUTOFF notes that date the cash months. ValueError for a table of another dataset.
    # The other, month_is_the_change_in_the_year_to_date (step 9, S9-D), holds a row's year to date
    # to that of the month before and the month, for a table with a `month` column, in one fiscal
    # year. A June close is held by fytd_pre_accrual. Declared later: the occurrence counts of a
    # list table's labels between editions
@dataclass(frozen=True, slots=True)
class Comparison:
    subject: Subject
    earlier: DocumentVersion          # the earliest edition that prints the subject, or the month
                                      # before: the first part
    later: DocumentVersion            # the file that keys the result: the total
    result: Result                    # WARN; residual = later value less the parts
@dataclass(frozen=True, slots=True)
class SeriesReport:
    dataset: str
    comparisons: tuple[Comparison, ...]   # sorted by result key; a FAIL is a difference
def compare_editions(checked: Sequence[CheckedEdition],
                     notes: Sequence[EditionNote]) -> tuple[SeriesReport, ...]: ...
    # one report a dataset, sorted; it reads the editions and changes none, so no edition's
    # report, gate or release file holds a comparison. `datadesk check` prints them


# datadesk/core/checks/run.py
@dataclass(frozen=True, slots=True)
class CheckedEdition:
    dataset: str
    version: DocumentVersion
    parsed: tuple[ParsedDocument, ...]   # the file's parse of each of the dataset's tables
    report: CheckReport                  # the edition's results alone, and every BLOCK finding of
                                         # coverage, of the parse, of verify_cell_provenance and
                                         # of the dataset's withheld records
    gate: Gate
    # the constructor refuses a member of parsed whose version is not version
def checks_for_document(entry: TableEntry, tables: Sequence[Table], period: Period) -> tuple[CheckSet, ...]: ...
    # one set for each era the tables print, and one for two eras that declare the same checks (step
    # 11, S11-C)
    # entry.checks_for(era, period) for each era the tables print
def cross_checks_for(documents: Sequence[ParsedDocument]) -> tuple[CheckSet, ...]: ...
    # each distinct TableEntry.cross_checks of the parses' tables, once, on all their tables;
    # check_all adds them to the edition's sets (S8-E)
def check_all(parsed: Sequence[ParsedDocument], repo: RepoSnapshot) -> tuple[CheckedEdition, ...]: ...
    # one CheckedEdition for each (dataset, edition), sorted; ValueError for two files of one
    # edition. The editions are those of the parses and each current version that repo.index
    # holds of a series of the dataset's tables. Each table of the dataset whose series is the
    # edition's and that no parse of the file names is the BLOCK finding not_parsed, with the
    # subject "<sha8>:<table>", so an indexed edition that no parse gave is checked as its
    # current version with parsed (), and plan_release names it as left out (step 7, S7-I,
    # finding 3 of docs/reviews/codex-2026-12-03.md). Its records and withheld cells are not
    # held to it, as for a Waiting result. Each edition's checks run on its own tables, so no
    # report holds another edition's results, and match_acknowledgments gives its gate with
    # scope its file's sha. A
    # Failed parse adds the BLOCK finding parse_failed and a parse that gave no table the BLOCK
    # finding no_table, each with the subject "<sha8>:<table>" of the document's own file, so
    # a Failed or empty parse never passes, whatever file its own findings name. Where the
    # table's entry gives printed_on, no_table is instead one finding for each page whose title
    # names the table and that no parsed table holds, so a file with no such page passes
    # without the table (step 10, S10-C). Where the table's entry gives listed_as, the tables of a
    # Parsed result are held to the ExpectedTables of the file, as section 18.3 says, and such a
    # record counts as used (step 12, S12-C). The gate
    # matches the acknowledgments of each AcksFile of repo.acks whose dataset and stem are the
    # edition's, and none other, so an acknowledgment of a Failed parse is unused and stops it
    # (S7-G). A check set that names no table of the edition, and holds a check other than a
    # CellsEqual, is the BLOCK finding check_set_unmatched with the subject
    # "<sha8>:<set table>", since none of its checks ran (finding 2 of
    # docs/reviews/codex-2026-12-03.md). verify_cell_provenance reads each cell again with the readings of records_for
    # the edition's file and CONFIDENCE_FLOOR (step 7, S7-E).
    # unproven_corrections(tables, checks, report, declared) reads each corrected Amount of the
    # edition's tables by table, row and column, where declared holds the table and the name of
    # each column whose ColumnSpec of the table's era declares its decimals. A cell that
    # correction_keeps_digits, in a column of declared, needs no sum (decision 49). Any other
    # needs a proof: one PASS that refutes the value OCR read and reads no untested cell
    # (decision 51), no panel cell graded proven or uncertain (decision 52) and no other
    # corrected cell that needs a sum. A PASS refutes seen_value, the
    # value OCR read with the cell's own sign, when it fails with that value in the cell under
    # the check's strict bound (step 8, S8-D, shape 9, 93-11). When the text reads as no number,
    # a PASS refutes it only at a bound of zero, or when the correction keeps every digit OCR
    # saw (shape 0 of docs/plans/fy2008-cash.md). A corrected cell that is the total of a FAIL,
    # or that a MISSING_TOTAL reads, is the BLOCK finding unproven_correction on the row's page,
    # with the subject "<sha8>:correction:<record id>". A FAIL of severity WARN that reads it as
    # a part stops it unless a proof of it has severity BLOCK and bound zero. A corrected part
    # of a BLOCK FAIL is no finding of its own: that failure stops the gate unless an
    # acknowledgment covers it, and the acknowledgment pins the corrected value among its
    # operands. The finding joins the report before any acknowledgment is matched, so no
    # acknowledgment covers an unproven_correction (decisions 36, 42 and 49, section 16.4).
    # refused_untested_readings(tables, checks, report) -> tuple[Finding, ...] gives each untested
    # Amount of the edition's tables the BLOCK finding refused_untested_reading on the row's page,
    # with the subject "<sha8>:untested:<record id>", unless a result reads it, every result that
    # reads it is a PASS with a bound over zero and a PASS again with seen_value in the cell's
    # place, and each reads two untested cells at most and passes with seen_value in both. It runs
    # the checks once more for each untested cell and each pair that one result reads. The finding
    # joins the report beside those of unproven_corrections, so no acknowledgment covers one
    # (decision 51, section 16.5).
    # Step 11 (S11-C, decision 71): a faint_dash is a dash only because its column lists the word,
    # so it is no finding of its own and no proof leans on it. unpinned_cells counts it as not
    # sure, unsure_cells holds it, so no panel cell is graded or stays proven through it, and
    # unproven_corrections takes no proof that reads one.
    # refused_panel_readings(tables, checks, report, readings, unsure) -> tuple[Finding, ...]
    # gives each Amount that a PanelReading graded proven the BLOCK finding refused_panel_reading
    # on the row's page, with the subject "<sha8>:panel:<record id>", unless its value is the one
    # candidate that proven_alone finds. proven_alone holds the proof of clause 6 of section 16.6,
    # and decide of core/panel/rule.py calls it too, so the rule and the gate hold one proof. The
    # candidates are the record's values, each tried in the cell's place with the checks run once
    # more. unsure is what unsure_cells tells, which counts each panel cell graded proven or
    # uncertain. An agreed cell counts as sure, as a reviewed one does, and the gate does not hold
    # an agreed or an uncertain grade, since no result shows the reads and the reports behind it.
    # The finding joins the report beside the others, so no acknowledgment covers one (decision
    # 52).
    # refused_acknowledgments(tables, report, acks) -> tuple[Finding, ...] gives a failure that an
    # expectation claims the BLOCK finding refused_acknowledgment on its total's page, with the
    # subject "<sha8>:ack:<acknowledgment id>", when the kind of the acknowledgment does not fit
    # the cells that the failure reads. The kind uncertain_reading covers each failure that reads a
    # panel cell graded uncertain and has a residual, and no other failure, and no other kind covers
    # one (decision 57). So a record of it stops its edition once the cell has a sure value.
    # Step 8 (S8-G, decision 46, the pinned rule): TableEntry.pinned_floor is 0 for Table O-2,
    # Table O-3 (S8-H, a choice of the build) and the four cash tables, so no least confidence,
    # and None for every other table, and parse_context and verify_cell_provenance pass it on. A
    # cell that pinnable keeps, with CONFIDENCE_FLOOR and the entry's pinned floor, is faint. A
    # PASS of a BLOCK check with a bound of zero pins a faint cell it reads, as its total or a
    # part, when every other cell it reads is a word at or over the floor, a reading, a
    # correction or a pinned cell, and pins are taken until no check pins another. A panel cell
    # graded proven or uncertain is none of these (decision 52). Each faint
    # cell left unpinned is the BLOCK finding unpinned_value on the row's page, with the subject
    # "<sha8>:<table id>:<row key>" and a message that opens with the column, so it needs a
    # reading. A WARN check, a check that misses an operand, a rounded check and an acknowledged
    # failure pin nothing, and two faint cells that one check reads and nothing else pins both
    # stay unpinned. A pinned cell keeps Reading.DIRECT.
    # unused_records of records_for the edition's file, narrowed by of_tables to the dataset's
    # tables, with the ids that its Parsed results used, joins the edition's report, so an
    # unused record stops its own dataset's edition alone, and a record of another table of
    # the file never stops this one. A word source names no table, so every dataset of the
    # file counts it, and it is used when a parse of any table of the file used it (step 8,
    # S8-A). The
    # ocr_source of a scan counts as used, since the plan read the scan's words through it, and a
    # TablePages record is used when the parser's declared_run took its run (step 7, S7-D). The
    # glyph names of a file are used, all of them, when each page of its parses has the tool
    # string that named_tool gives for all of them. A word names no font, and three of the seven
    # named fonts of the report of September 30, 2026 print on no table page, so no parse can tell
    # the use of one record from another's.
    # A Waiting result gives the BLOCK finding ocr_missing for each page with no envelope, with
    # the subject "<sha8>:p<page>" and the envelope's key in its message. Its edition's records
    # and the withheld cells that name it are not held to it, since no parser ran that could use
    # them, so no unused_record of its own stands beside ocr_missing; a withheld record that
    # names an edition the index lacks still blocks every gate.
    # KeyError when the catalog has no dataset of a table.
    # Each (row, column) that a withheld record of the dataset names in an edition must be on
    # a row of one of the edition's tables, in a column the table prints; each that is not is
    # the BLOCK finding unused_record on that edition's gate, so a record that names two rows
    # stops an edition that lacks one of them. A record that names an edition the index lacks
    # gives an unused_record finding whose subject names no file, on every gate of the dataset
def unpinned_values(documents: Sequence[ParsedDocument],
                    report: CheckReport) -> tuple[Finding, ...]: ...
    # the unpinned_value findings of the pinned rule, as check_all above gives them (S8-G)


# datadesk/core/vintage.py
def subject_key(row: ReleaseRow) -> Subject | None: ...
    # a stated row's kind, version, quantity, dims, unit and dates, with no start for a point
    # basis: subject_of of its column. None for a derived row, never matched across editions
def select_canonical(
    policy: VintagePolicy,
    rows: Sequence[ReleaseRow],
    repeats: Mapping[tuple[str, str, str], str],
    listed_at: Mapping[str, str] = {},                     # upload stamp by edition id
    series_of: Callable[[TableId], TableId] = <itself>,    # tables.catalog.series_of
) -> tuple[ReleaseRow, ...]: ...
    # every row, in the order given, with is_canonical set. ALL_VINTAGES groups the stated rows
    # by (table, instance, row key, window, subject_key), never by column name, and marks the
    # row of the edition whose period ends last, read from edition_id. Every derived row is
    # canonical. Step 8, S8-G (shape 11): repeats maps a cell's (table, row key, column) to the
    # monthly column that its MeasureSpec.repeats names; of the newest edition's rows of a
    # group, a row whose cell repeats the column of another row of its edition is left
    # unmarked, so the monthly cell is canonical and both publish. plan_release builds repeats
    # with measure_for from the measures of every table that an edition of `checked` parsed,
    # passed or not, so a kept row finds its cell by the fields it publishes. ValueError for
    # two rows of one group whose editions end on one day, or two rows of one edition where
    # neither repeats the other. Step 10, S10-C: NEWEST_COVERING and CURRENT_COLUMN choose one
    # edition for every line of a (series_of the table, window, period end), as section 6.4
    # says, and plan_release gives listed_at from `checked`. ValueError where two editions rank
    # alike or the chosen one prints a subject twice, KeyError for an edition with no stamp


# datadesk/core/tables/<table>.py: the interface every table module has (section 5)
ERAS: tuple[Era, ...]
def measures(era: Era, scope: Scope) -> MeasureSet: ...
def parse(doc: Document, ctx: ParseContext) -> ParseResult: ...
def checks_for(era: str, period: Period) -> CheckSet: ...


# datadesk/core/tables/collections_common.py
STACKED_LABELS: Period    # July 2014 to November 2015 (MCITY-Q20, MSCH-Q30)
def read_statement(table: str, eras: tuple[Era, ...], doc: Document,
                   ctx: ParseContext) -> ParseResult: ...    # step 9 (S9-E): parse of both (5.3)
def split_welds(page: Page) -> Page: ...                # step 9 (S9-C), as the next one: the parts
                                                        # split_numeric_runs gives of each word
def opens_known_row(schema: RowSchema) -> Callable[[Line], bool]: ...    # step 9 (S9-D): a line
    # whose words left of its first value are a row's label or the start of one (MCITY-Q21)
def lift_label_words(raws: Sequence[RawRow]) -> tuple[RawRow, ...]: ...    # labels over columns
def attach_stacked_labels(raws: Sequence[RawRow]) -> tuple[RawRow, ...]: ...
def join_displaced_cells(raws: Sequence[RawRow]) -> tuple[RawRow, ...]: ...    # step 9 (S9-C)
def orphan_findings(raws: Sequence[RawRow]) -> tuple[Finding, ...]: ...
    # step 9 (S9-C): BLOCK orphan_amounts, "<sha8>:orphan", for each row of amounts with no label
def whole_captions(cut: CutPages) -> CutPages: ...
    # step 9 (S9-D): each column's caption from the line that prints NECESSARY to the line of the
    # years, a heading over two columns of years in both, as "MONTH OF AUGUST 2027"
def caption_year_findings(binding: Binding, header: Sequence[Line], period: Period,
                          notes: Sequence[EditionNote]) -> tuple[tuple[Finding, ...], frozenset[str]]: ...
def budget_columns(end: date) -> tuple[str, ...]: ...
    # step 9 (S9-D): the columns that remaining and pct read, the first one printed first:
    # revised_budget, current_estimate in January to June, budget (MCITY-Q14, Q26)
def money_measures(era: Era, scope: Scope) -> MeasureSet: ...
    # remaining and percent collected name the first of budget_columns that scope.printed holds;
    # current_estimate is of the year before in a report of July to December; KeyError for a
    # column that neither table prints


# datadesk/core/tables/qcmr_cash.py
@dataclass(frozen=True, slots=True)
class Grids:                    # the lines of page 1 each grid is cut from, top to bottom
    revenue: tuple[Line, ...]   # through TOTAL CASH RECEIPTS
    expense: tuple[Line, ...]   # the expense captions through TOTAL DISBURSEMENTS
    lifecycle: tuple[Line, ...] # the expense captions, then every line under TOTAL DISBURSEMENTS
    # S8-G: where no line of the expense captions prints every month, as on the scans of
    # FY2008 to FY2010, expense and lifecycle open with the first line before TOTAL CASH
    # RECEIPTS that does, cut after its Total

def split_grids(lines: tuple[Line, ...], doc_sha256: Sha256, table: str) -> Grids | Finding: ...
    # cut page 1 at TOTAL CASH RECEIPTS, EXPENSES AND OBLIGATIONS and TOTAL DISBURSEMENTS, in
    # that order, else BLOCK grids_not_found; no text edition prints E(cid:N) or ANO (fact 7)
def month_kind(scope: Scope, month: int) -> Kind: ...
    # ACTUAL when the fiscal month ended on or before scope.actual_through, else PROJECTION
def find_balance_page(pages: tuple[PageLines, ...], run: PageRun,
                      doc_sha256: Sha256) -> PageLines | Finding: ...
    # section 6.2
@dataclass(frozen=True, slots=True)
class UnreadCutoff:             # a cutoff line whose words name no day, as a scan damages
    text: str                   # "December" into "Decemher": the line as its words print it

PrintedCutoff = date | UnreadCutoff | None
def printed_cutoff(lines: tuple[Line, ...], fiscal_year: int) -> PrintedCutoff: ...
    # "Projection as (of) March 31, 2014", or a scan's "Actual thru October" as its last day; a
    # month or a day printed without its year is of the edition's fiscal year (fact 4).
    # UnreadCutoff when the words after the lead name no month, or a day that no calendar
    # holds, as "32,", and None when no line prints the lead. Page 1's cutoff that is not
    # scope.actual_through, an UnreadCutoff and None are each a BLOCK heading_mismatch (S8-G)
def cross_checks(tables: Sequence[Table]) -> CheckSet: ...
    # closing_is_general, WARN: page 1's CLOSING BALANCE equals page 2's General in each month,
    # PerOperand(0.1); an empty set unless the tables hold both grids (S8-E)


# datadesk/core/tables/rtt.py
def table_name(era: str) -> str: ...                 # "rtt_quarter", one table for each form
def split_zones(lines: Sequence[Line]) -> tuple[tuple[str, tuple[Line, ...]], ...]: ...
    # each heading's zone, "property", "location" or "famis", with its lines to the next heading
def printed_on(era: str, doc: Document) -> frozenset[int]: ...
def parse(era: Era, doc: Document, ctx: ParseContext) -> ParseResult: ...
    # one table for each zone of the form, its instance (("zone", zone),), and none in a file that
    # does not print the form. The lanes are the spaces between the vertical rules that cross the
    # captions, so no word of the body seeds one (F019). A page with no zone of a named form and
    # no list of top transactions is BLOCK unnamed_form. A caption over a pair that names another
    # period than the pair's own is BLOCK heading_mismatch, unless a HEADER_MISPRINT note of the
    # page gives the year it prints and the right one (RTT-Q24)
def cross_checks(tables: Sequence[Table]) -> CheckSet: ...
    # zone_totals_agree: the total of the property zone is that of the location zone in every
    # printed column of every form, the percents too. grid_quarter_is_the_quarter: the quarter of
    # the monthly grid is the first pair of rtt_quarter on every line but the voided one


# datadesk/core/tables/wage_industry.py
def period_kind(title: str, header: str, version: DocumentVersion
                ) -> tuple[Window, Period] | Finding: ...
    # the window of the title and its days. `header` is the first tax's caption, as a
    # HEADER_MISPRINT note of its page corrects it (step 10, S10-E)


# datadesk/core/tables/bib_revenue_schedule.py
def grammar_for(page: Page) -> RowGrammar: ...
    # TEXT_GRAMMAR where a word of the page is bold, SCAN_GRAMMAR otherwise (6.1)
def recap_checks(tables: Sequence[Table]) -> CheckSet: ...
    # recap_adds_up: the lines of a schedule that add its sources over every owner, "Federal",
    # "State" and so on, add up to its total. They hold the owners' money again, so no
    # ChildrenSum reads them. The cross checks of this table's entry (5.4)


# datadesk/core/release/*.py
def to_release_rows(dataset: str, scope: Scope, table: Table, cut: CutPages, doc: Document,
                    measures: MeasureSet, proof: ProofMap,
                    withheld: frozenset[tuple[RowKey, str]]) -> tuple[ReleaseRow, ...]: ...
    # scope is the one measures was built for, and gives the edition; doc gives the boxes;
    # withheld is DatasetSpec.withheld_in(edition), cells parsed and checked but not written
    # (decision 23, BSALES-Q32), so rows.py never imports the catalog. A HEADING row gives no
    # row, since it holds no value (BH-C), and nor does a column that the edition does not print
    # (S9-D). Step 7 (S7-E): cut is
    # the one the table was assembled from, and a row's bound_by is its page's in the cut:
    # POSITION for a page bind_by_position bound, which records no caption, or that prints no
    # caption and continues the page before it (Uncaptioned.CONTINUE), and CAPTION for
    # any other, a page with no drawn rule included. is_canonical is False until
    # select_canonical. Step 7 (S7-E, shape 9): a Blank cell, which only a BLANK_CELL note
    # lets through the gate, gives a row with value and printed None, reading DIRECT, the box
    # of its column's lane on its page across its row's line, its page's word source and proof
    # UNCHECKED. An Unreadable that a null reading accepted gives a row with value None,
    # printed the words read, reading REVIEWED, review_id the reading's id, the box of its
    # words and proof UNCHECKED (decision 31). Neither has a CellProof, so check_ids and
    # ack_ids are empty. An Amount that a CorrectedReading gave has the words read as printed,
    # reading CORRECTED, review_id the record's id and its proof (decision 36). One that an
    # UntestedReading gave has the same with reading UNTESTED and proof UNCHECKED (decision 51).
    # One that a PanelReading gave has the same with the reading of its grade (decision 52).
    # Step 9 (S9-C): a Dash and a NotApplicable give a row with value None, the mark as printed,
    # its mark_meaning, reading DIRECT and proof UNCHECKED. A Dash that means zero gives value 0,
    # its rule as review_id, and the proof of the sums that read it.
    # ValueError for a Text and an Unreadable that no reading accepted, for a blank cell in a
    # column that its page does not print and another page does, and for a derived column that
    # `dated_as` refuses
def proof_of(report: CheckReport, gate: Gate, tables: Sequence[Table],
             docs: Sequence[Document] = ()) -> ProofMap: ...
    # the proof of each Amount of the tables and each Dash that means zero (section 8.3). docs hold
    # the page of each such Dash, which says whether OCR read it, or it is a KeyError. UNCHECKED
    # for an untested value and for one the panel graded uncertain, whatever reads it (decisions
    # 51 and 52). An instance reads
    # its total and its parts; a covered failure is a result of the report that gate.covered holds,
    # an open failure any other FAIL or MISSING_TOTAL. ValueError when the report holds a result of
    # a file no table is of, and when the gate covers a result the report does not hold, so the gate
    # of another report cannot acknowledge a failure whose residual changed (69-3)
def verify_cell_provenance(table: Table, doc: Document, cut_formats: Sequence[ColumnSpec],
                           readings: Sequence[CellReading], floor: float,
                           pinned_floor: float | None = None,
                           dash_rules: Sequence[DashRule] = ()) -> tuple[Finding, ...]: ...
    # for each cell with words: lex_cell of the words that its refs name in doc, with the
    # column's spec of the era and its page's source, then the reading the cell names
    # (review_id or accepted_by), of any kind, through apply_reading. A cell that
    # differs, a ref that names no word of words_of(doc), as a ref of another file does, and a
    # named reading that readings lack or that does not apply are the BLOCK finding
    # provenance_mismatch, on the row's page. Step 7
    # (S7-E): a cell that names no reading is read through left_by_floor with `floor`, as assemble
    # reads it (68-16), and apply_reading holds a named reading to the cell's box and source.
    # Step 8 (S8-G): left_by_floor takes `pinned_floor` too, the table entry's, as assemble's
    # records give it (decision 46), and the column's spec of the era (step 11, S11-C). Step 9
    # (S9-C): a dash takes the meaning of the one rule of its table that covers it, before the
    # floor, as assemble gives it. A Dash that a reading gave takes its column's meaning (S11-C)
def encode_parquet(rows: Iterable[ReleaseRow], places: int = 6) -> bytes: ...
def decode_parquet(data: bytes) -> tuple[ReleaseRow, ...]: ...
def encode_csv(rows: Iterable[ReleaseRow], places: int = 6) -> bytes: ...
def decode_csv(data: bytes, places: int = 6) -> tuple[ReleaseRow, ...]: ...
    # in release/encode.py. Both files hold one line for each row, sorted by the key of
    # diff_rows, and the encoders raise ValueError for two rows of one key, so the bytes depend
    # only on the set of rows (section 10). Parquet: one field for each field of ReleaseRow, in
    # order and under its name; text, a Sha256 and a member of a list as string, value as
    # decimal128(38, places), scale as decimal128(38, 6), dates as date32, value_year and page
    # as int32, is_canonical as bool, and only the optional fields nullable. CSV: the field
    # names, then one line for each row; an empty field is None in an optional field and "" in
    # another. Both encoders round no value and raise ValueError for a decimal that is not
    # finite or needs more digits after the point than its field holds or more than the rest of
    # its 38 before it, a whole number outside int32, and text UTF-8 cannot write. decode_csv
    # reads a field only in the one form encode_csv writes, and
    # decode_parquet refuses a file of another schema, each with ValueError. `places` is the
    # dataset's value_places, and decode_parquet reads it from the file (step 12, S12-E)
def encode_checks(rows: Sequence[Sequence[str]]) -> bytes: ...
    # the rows of report_rows, the field names first, as Parquet with every field a string that
    # is not nullable, in the order given. ValueError for no first row, a name given twice or a
    # row of another length
def release_vocabulary() -> Vocabulary: ...
    # the manifest's vocabulary: each member of the six lists with its line of DEFINITIONS, and
    # DERIVED under kind with DERIVED_DEFINITION. 38 members
@dataclass(frozen=True, slots=True, order=True)
class ReleaseKey:                       # in release/diff.py; no two rows of a release share one
    dataset: str
    edition_id: str
    table: str
    table_instance: str
    row_key: str
    column: str


@dataclass(frozen=True, slots=True)
class RowState:                         # what one release holds at a key
    value: Decimal | None
    entity_id: str | None


@dataclass(frozen=True, slots=True)
class RowChange:                        # ValueError when both sides are None
    key: ReleaseKey
    before: RowState | None             # None: the previous release has no row of the key
    after: RowState | None              # None: the current release has no row of the key


@dataclass(frozen=True, slots=True)
class RowDiff:
    added: tuple[RowChange, ...]        # editions only the current rows hold
    removed: tuple[RowChange, ...]      # editions only the previous rows hold
    value_changed: tuple[RowChange, ...]
    entity_changed: tuple[RowChange, ...]
    key_changed: tuple[RowChange, ...]  # a key on one side alone, in an edition both hold
    @property
    def sha(self) -> Sha256: ...        # phillyledger.manifest.Sha256 of the diff's one text


def diff_rows(previous: Sequence[ReleaseRow], current: Sequence[ReleaseRow]) -> RowDiff: ...
    # keyed by ReleaseKey. An edition is (dataset, edition_id). Each list sorted by key. The
    # sha's text is JSON with no spaces of the five lists by name, each change as its key's
    # fields, then before and after as [value, entity_id] or null, a value in plain digits with
    # no trailing zero after the point, so no exponent and no decimal context changes it.
    # ValueError for two rows of one side with one key


@dataclass(frozen=True, slots=True)
class PreviousRelease:                  # in release/plan.py
    manifest: Manifest
    rows: tuple[ReleaseRow, ...]        # every row, of every dataset, as a rows file reads back
    pointer_etag: str                   # the etag of releases/latest.json read with the manifest


@dataclass(frozen=True, slots=True)
class ReleaseInputs:                    # ValueError for a dataset or an edition given twice, or
    checked: tuple[CheckedEdition, ...] # an edition or a previous row of a dataset not given
    notes: tuple[EditionNote, ...]      # every records file's notes, as check_all read them; a
                                        # CUTOFF note moves its table's scope (step 8, S8-D)
    datasets: tuple[DatasetSpec, ...]
    previous: PreviousRelease | None    # None for the first release
    release_id: ReleaseId
    created_at: datetime                # UTC
    accepted_diff: Sha256 | None
    panel: PanelNotes | None = None     # None when no record is graded uncertain (decision 52)


@dataclass(frozen=True, slots=True)
class PanelNotes:                       # what the note on uncertain rows says and no row holds
    others: Mapping[str, tuple[str, ...]]   # each panel record's other candidates, by its id
    scored: GradeCount                  # the uncertain cells of the scoring half in the two scans
                                        # of FY2008, and how many have the proven value
    proven: GradeCount                  # the same of the cells graded proven, decided again with
                                        # no sum (decision 58)


@dataclass(frozen=True, slots=True)
class PointerAbsent: ...                # the pointer must not exist: the first release


@dataclass(frozen=True, slots=True)
class PointerAt:
    etag: str                           # the pointer must still be the object read at planning


type PointerPrecondition = PointerAbsent | PointerAt


@dataclass(frozen=True, slots=True)
class PointerMove:
    key: str                            # POINTER_KEY, "releases/latest.json"
    new_sha256: Sha256                  # of the new latest.json, a key of the blobs
    precondition: PointerPrecondition


@dataclass(frozen=True, slots=True)
class ReleaseFile:
    path: str                           # from the release folder, as "qcmr_positions.parquet"
    sha256: Sha256
    size: int


@dataclass(frozen=True, slots=True)
class ReleasePlan:
    release_id: ReleaseId
    files: tuple[ReleaseFile, ...]      # every file of the folder, sorted by path
    manifest: Manifest
    diff: RowDiff
    withheld: WithheldEntries           # as the manifest lists it
    pointer: PointerMove
    panel_rows: int                     # the rows the panel rule read, kept rows among them


@dataclass(frozen=True, slots=True)
class ReleasePlanned:
    plan: ReleasePlan
    blobs: MappingProxyType[Sha256, bytes]   # each file's bytes and the pointer's, by sha


@dataclass(frozen=True, slots=True)
class ReleaseBlocked:
    findings: tuple[Finding, ...]       # BLOCK, sorted
    diff: RowDiff                       # the diff the release would have had, so its report
                                        # shows each key and entity change before it is accepted


@dataclass(frozen=True, slots=True)
class Approval:                         # one line of docs/evidence/panel/approval.tsv
    approved_on: date
    page_sha256: Sha256                 # of the score page he read
    words: str                          # his words. ValueError when blank


def plan_release(inputs: ReleaseInputs) -> ReleasePlanned | ReleaseBlocked: ...
    # a passed edition releases its rows from proof_of, to_release_rows with the dataset's
    # withheld_in(edition), and select_canonical over every row its dataset's release holds; a
    # blocked edition keeps the previous rows (decision 7) and is listed; a previous edition
    # not in checked keeps its rows; a kept row of a withheld cell is dropped. Blocked by
    # diff_not_accepted (a key or entity change, and no accepted_diff), accepted_diff_differs
    # (an accepted_diff that is not diff.sha, whatever the diff holds), release_id_taken (the
    # previous release's id), release_without_rows (no dataset has a row) and
    # panel_candidates_missing (an uncertain row whose id panel.others lacks). A dataset with no
    # row is absent, with no entry and no files; its blocked editions and withheld cells are
    # still listed. Writes <id>.parquet, <id>.csv and <id>.checks.parquet (the report_rows of the
    # editions it releases, the header once, editions by id) for each dataset with a row,
    # manifest.json, and SHA256SUMS, each other file sorted by path as "<sha256>  <path>\n";
    # latest.json is JSON of release_id and manifest_sha256 with sorted keys, two spaces to a
    # level and a final newline. ValueError when a rows file does not decode as its rows in key
    # order, or vocabulary_problems names a word of its rows
def approval_problem(planned: ReleasePlanned, approval: Approval | Refused | None,
                     page_sha256: Sha256 | None) -> Finding | None: ...
    # the BLOCK finding panel_not_approved when the plan has a panel row and approval does not
    # name the sha of the score page as it is now (section 16.6, clause 9). approval is None for a
    # missing file, and Refused for one that cannot be read; page_sha256 is None for a page that
    # is missing or cannot be read. None when panel_rows is zero
```

`release/encode.py` imports names from `pyarrow` and `pyarrow.parquet`, never a module, so the
purity pin of section 11.1 holds them. That is computation over values in memory, so it sits in
the core. pyarrow is pinned to one version in `packages/datadesk/pyproject.toml`, since a
Parquet file names its writer. A test pins the sha256 of the Parquet bytes of fixed rows, and
another holds equal rows, in any order, to equal bytes (section 10).

### 3.3 `phillyledger`

```python
# phillyledger/manifest.py: the standard library alone, since the reader may not import the kit
FORMAT = "phillyledger-release"
FORMAT_VERSION = 1
class Sha256(str): ...                 # the kit's rule written again: 64 lowercase hex characters
class ReleaseId(str): ...              # "YYYY.MM.DD" of a day, with an optional ".N", N from 1, no leading zero
class FileRole(StrEnum): ...           # rows, checks
class FileFormat(StrEnum): ...         # parquet, csv


@dataclass(frozen=True, slots=True)
class FileEntry:
    path: str                          # from the release folder: "qcmr_positions.parquet"
    sha256: Sha256
    size: int                          # bytes, 0 or more
    role: FileRole
    format: FileFormat


@dataclass(frozen=True, slots=True)
class DatasetEntry:
    id: str
    editions: tuple[str, ...]          # EditionKey.id() of each edition
    rows: int                          # release rows in each rows file
    vintage: str                       # a VintagePolicy value
    checks: tuple[str, ...]            # the ids of the checks its report holds
    notes: tuple[str, ...]             # DatasetSpec.notes, then a count of the rows of each
                                       # kind the dataset holds, when it holds any (S7-E,
                                       # decisions 36, 49 and 51): "Rows with no value and no
                                       # printed text, since the page prints the cell blank:
                                       # <n>.", "Rows with no value, since a reviewer could not
                                       # read the cell on the page with confidence, so printed
                                       # holds the words read and review_id names the reading:
                                       # <n>.", "Rows whose value a named reader gave in place
                                       # of the scan's words, so printed holds those words,
                                       # reading is corrected and review_id names the record:
                                       # <n>." and "Rows whose value a named reader gave in place
                                       # of the scan's words, where each sum that reads the cell
                                       # holds with either, so printed holds those words, reading
                                       # is untested and review_id names the record: <n>." A row of
                                       # a cell where OCR read no word is in no count of the first
                                       # two, which its review_id and its null printed tell. A note
                                       # of its own counts it: "Rows of a cell where OCR read no
                                       # word, so printed is null and review_id names the record
                                       # that reads the cell or leaves it with no value: <n>." Then the
                                       # notes of the panel's rows (decision 52), of which the one on
                                       # uncertain rows names each printed row with such a cell, by
                                       # row_key and edition_id, and last one that
                                       # names each failing sum that reads an uncertain row, with
                                       # its residual (decision 57)
    files: tuple[FileEntry, ...]


Terms = MappingProxyType[str, str]     # a member to its one-line definition


@dataclass(frozen=True, slots=True)
class Vocabulary:                      # ValueError for an empty member or definition
    kind: Terms                        # Kind and derived
    version: Terms
    window: Terms
    quantity: Terms
    how: Terms
    dim: Terms                         # the names a row's dims may hold


@dataclass(frozen=True, slots=True)
class BlockedEdition:                  # an edition whose gate did not pass (decision 7)
    dataset: str
    edition: str


@dataclass(frozen=True, slots=True)
class WithheldCells:                   # a Withheld record of the catalog, with its dataset (decision 23)
    dataset: str
    rows: tuple[str, ...]
    columns: tuple[str, ...]
    editions: tuple[str, ...]
    reason: str


@dataclass(frozen=True, slots=True)
class WithheldEntries:
    editions: tuple[BlockedEdition, ...]
    cells: tuple[WithheldCells, ...]


@dataclass(frozen=True, slots=True)
class Manifest:
    format: str                        # FORMAT
    format_version: int                # FORMAT_VERSION
    release_id: ReleaseId
    created_at: datetime               # UTC
    previous: ReleaseId | None
    datasets: tuple[DatasetEntry, ...]
    vocabulary: Vocabulary
    withheld: WithheldEntries
    verify: str                        # "shasum -a 256 -c SHA256SUMS"
    # ValueError for another format or version, a created_at not in UTC, two datasets of one id
    # and two files of one path


@dataclass(frozen=True, slots=True, order=True)
class VocabularyProblem:
    vocabulary: str                    # kind, version, window, quantity, how or dim
    value: str


def parse_manifest(text: str) -> Manifest: ...
    # each object exactly its keys, each once; ValueError naming where, for anything else
def render_manifest(m: Manifest) -> str: ...
    # JSON, keys sorted at every level, two spaces to a level, a final newline, created_at as
    # "2026-11-30T12:00:00Z"; parse_manifest(render_manifest(m)) == m
def vocabulary_problems(manifest: Manifest, rows: Iterable[Mapping[str, str | None]]) -> tuple[VocabularyProblem, ...]: ...
    # rows as a reader reads them from a release file, a field name to its text. Each kind,
    # version, window, quantity, how and dims name that the vocabulary lacks, once, sorted.
    # kind, version and window must each be a member; quantity, how and dims may be empty


# phillyledger/plan.py
def plan_load(manifest: Manifest, request: LoadRequest, cached: frozenset[str]) -> LoadPlan: ...
def cite(manifest: Manifest, row: Mapping[str, object]) -> str: ...


# phillyledger/lineage.py (moved as is from gov_budget_data/lineage.py)
def predecessor_spans(registry_rows: Sequence[Mapping[str, object]], entity: str) -> tuple[Span, ...]: ...
```

## 4. The imperative shell

Every effect sits behind one `typing.Protocol` with a real adapter and one fake. `Http` has two
real adapters, `http_saved` from step 3 and `http_httpx` from step 13. There are six ports. The
`Clock` port is gone: each command in `cli.py` reads the time once and passes values down
(change 20).

```python
# datadesk/shell/ports.py
@dataclass(frozen=True, slots=True)
class HttpResponse:
    status: int
    body: bytes
    @property
    def text(self) -> str: ...                       # body decoded as UTF-8


class Http(Protocol):
    def get(self, url: str) -> HttpResponse: ...     # any status is a result; a failed effect raises


@dataclass(frozen=True, slots=True)
class CreateOnly:
    pass                               # S3 PutObject with If-None-Match: *


@dataclass(frozen=True, slots=True)
class IfMatch:
    etag: str | None                   # None: the key must not exist yet, as CreateOnly


type Condition = CreateOnly | IfMatch


class PreconditionFailed(Exception): ...   # the condition did not hold; never tried again


class EffectError(Exception): ...          # an effect failed and may be tried again


class IntegrityError(Exception): ...       # bytes read from a store are not what their sha, or
                                           # the file that names them, says; never read again


class ObjectStore(Protocol):               # bound to one bucket
    def put(self, key: str, data: bytes, condition: Condition) -> str: ...   # new etag
    def head(self, key: str) -> str | None: ...                               # etag
    def get(self, key: str) -> bytes: ...                                     # KeyError if absent
    def exists(self, key: str) -> bool: ...
    def list(self, prefix: str) -> tuple[str, ...]: ...   # sorted; one caller: the archived OCR
                                                          # envelopes for plan_parse


class OcrService(Protocol):
    def analyze(self, page_png: bytes, config: str) -> bytes: ...   # the raw response body; an
                                                                    # adapter refuses a config
                                                                    # it does not make


@dataclass(frozen=True, slots=True)
class Rendered:                            # one page drawn, with its size in the frame drawn
    png: bytes
    width: float                           # points
    height: float
    rotation: int                          # the /Rotate of that frame


class PdfReader(Protocol):
    def page1_text(self, pdf: bytes, names: Sequence[GlyphNames] = ()) -> str: ...
                                                                     # "" for a page with no text
    def words(self, pdf: bytes, sha256: Sha256, pages: Sequence[int],
              names: Sequence[GlyphNames] = ()) -> Document: ...     # empty pages: every page
    def fonts(self, pdf: bytes) -> tuple[CodedFont, ...]: ...        # for propose_names
    def render(self, pdf: bytes, page: int, dpi: int, turn: Turn) -> Rendered: ...
                                                                     # for OCR and review images
    def tool(self) -> str: ...                # the tool string words gives with no names


class LocalCache(Protocol):               # a failed effect raises EffectError
    def get(self, key: WordKey) -> bytes | None: ...    # None when absent
    def put(self, key: WordKey, data: bytes) -> None: ...   # replaces the entry the key had
    def keys(self) -> frozenset[WordKey]: ...


class GitHost(Protocol):
    def open_pull_request(self, plan: PullRequestPlan) -> str: ...  # files, branch, title, body


@dataclass(frozen=True, slots=True)
class Deps:
    http: Http | None                      # None: the command sends no request (check, release)
    store: ObjectStore                     # the archive bucket, which also stages each release
    pdf: PdfReader
    cache: LocalCache                      # the word cache, .cache/words
    public: ObjectStore | None             # the release bucket; None: the command reads and
                                           # writes no release (fetch, check)
    ocr: OcrService | None                 # None for every command but ocr --spend


def given[T](port: T | None, name: str) -> T: ...   # the port an executor reads; ValueError
                                                    # for None, a bug of the command
```

Step 3 builds `HttpResponse`, `Http`, the conditions, both exceptions, `ObjectStore` with `put`,
`head` and `get`, `PdfReader` with `page1_text`, and `Deps` with those three ports. `exists` and
`list` join `ObjectStore` at the step that first calls them, `list` at step 7's S7-D, `words`, `render` and `tool` join
`PdfReader` at step 4, and each later port joins `Deps` at the step that builds it. The exception is
`LocalCache`: step 4 builds it and `cache_dir`, which keeps one file for each key, written under
another name and then renamed. It joins `Deps` at the step that builds `run_parse`, since step 5
adds no command (`docs/plans/step-05.md`, shape 20). Each adapter turns
its library's failures into `EffectError`, chained with `from`, and `PreconditionFailed` is not an
`EffectError`. R2 has no setting that makes one object public, because its S3 API does not take
`x-amz-acl` (step 3 plan, fact 7). So `put` takes no `public` flag, and each store is bound to one
bucket. A step that needs another bucket adds a store for it to `Deps`.

Step 6 adds `cache` and `public`, the store of the release bucket (decision 22). A command builds
each port it has an input for. `check` and `release` have no saved folder, so their `http` is
`None`, and `fetch` and `check` read and write no release, so their `public` is `None` and only
`release` needs `DATADESK_R2_RELEASE_BUCKET`. The type says which ports a command may leave out,
and the executor that reads one takes it through `given`, so a command that left out a port its
executor reads fails with `ValueError`. `run_fetch` and `fetch_command` take `http` that way,
and `run_release` and `release_command` take `public`.

Step 7's S7-D adds `ocr`, the `OcrService`. Only `datadesk ocr --spend` builds it, so no other
command builds a client that can spend, and `datadesk ocr` without `--spend` needs only the
archive's four variables and prints its plan before the Textract keys exist. `run_ocr` takes it
through `given`. S7-D also gives `render` a `turn` and has it return `Rendered`, the page's
size in the frame it was drawn in, which the envelope of a Textract response needs, since a
response gives each box as a fraction of the image (`docs/plans/step-07.md`, fact 19).

`textract_to_document` is a pure function in `datadesk.core.ocr`; only the call to Textract is an
effect. Archived responses live privately at `ocr/<sha>/<page>/<config-hash>.json` (VAL-Q07),
each in the envelope that `ocr_envelope` writes (section 3.2). A response names no file, page
or page size, so the envelope binds it to its file, page, config, turn and the page's size and
rotation in the frame of the image, and holds the sha256 of the response's bytes beside the
response as text. The config hash is the sha256 of the JSON list of the config and the turn, so
a new config or a corrected turn gives a new key and an old envelope is never read for an image
drawn in another frame. An imported page has a config of its own, which the Textract adapter
refuses, so no run pays for it (step 11, S11-C). The config names what decides the call: the operation, its feature
`TABLES`, a PNG and 300 dpi. It names no library version and no region. A response is archived
once and never asked for again (step 7 plan, risk 9), so a new pdfium or pdfplumber must not
orphan the 52 paid envelopes. The region is a setting that only `ocr --spend` reads, and the
plan is printed without it. A scan's words reach the parse through the word cache: `decode_ocr`
reads each envelope once, decodes it with `textract_to_document` and caches the page under
`ocr_word_key`, whose tool string names the config, the turn and `OCR_WORDS`, so
`merged_document` joins a scan's pages as it joins a text layer's, and a check reads no
envelope from the bucket once its words are cached.

The shell reads repository files once. `gather_repo(root)` reads each file's text at its path in
the checkout and passes it to a loader, and the values make a `RepoSnapshot`, which
`core/context.py` defines (section 2.2). The catalog, the registry, the rows files and the
records files go to `load_catalog`, `load_registry`, `load_row_schema` and `load_records` in
`datadesk.shell.loaders`, which read them with strict pydantic models (section 12.5) and return
the core's values, and the index to `parse_index` of the core. The snapshot holds `catalog:
SourceCatalog` and `index: ArchiveIndex`, from `CATALOG_PATH` in `gather.py` and `INDEX_PATH` in
`core/fetch.py`, `registry: Registry`, from every `.toml` file under `REGISTRY_PATH`, and `rows`,
one `RowSchemaSource` for each `<table>.toml` of `ROWS_PATH`.
`gather_repo` returns `RepoSnapshot | Refused` (`Refused` of `core/context.py`), with every
finding of the checkout: each finding of the six loaders; `catalog_unreadable`,
`index_unreadable`, `registry_unreadable`, `rowschema_unreadable`, `records_unreadable` or
`acks_unreadable` for a file that cannot be read or is not UTF-8, or a registry, rows, records
or acks folder that is not there; and `index_unreadable` when the index makes `parse_index`
raise. Step 7 adds `records`, from every `.toml` file under `RECORDS_PATH`, `data/records`, in
path order, which `load_records` holds to the index, or to an empty index when the index cannot
be read, and S7-G adds `acks` from `ACKS_PATH`, `data/acks`, which `load_acks` holds the same
way. The parse
cache is dropped (section 18.4), so the snapshot holds no code tree sha. An executor then holds
the snapshot and the plan, and passes both to pure functions only (R3 purity finding).

`load_textract_settings(environ)` reads `DATADESK_TEXTRACT_ACCESS_KEY_ID`,
`DATADESK_TEXTRACT_SECRET_ACCESS_KEY` and `DATADESK_TEXTRACT_REGION`, names every missing one of
the three, and returns `TextractSettings(access_key_id, secret_access_key, region)`, frozen, with
both keys left out of its `repr`. Only `datadesk ocr --spend` calls it. `hide_keys(text,
*settings)` hides the keys of every settings a command has loaded, the archive's and Textract's.
`textract_ocr(settings)` builds the Textract adapter with the explicit keys and region, the
botocore session of `s3_store` that maps no session variable to the environment, botocore's own
retries off, and `ignore_configured_endpoint_urls`, so neither `AWS_ENDPOINT_URL_TEXTRACT` nor
`AWS_ENDPOINT_URL` sends a page elsewhere. It asks `AnalyzeDocument` with `FeatureTypes` of
`TABLES` and the PNG's bytes, as the old repo asked it, and keeps the response body that
botocore's `before-parse` event hands over, so the archive holds the bytes Textract sent and
not botocore's dict. Every client or botocore error becomes `EffectError`, chained.

`load_settings(environ)` reads `DATADESK_R2_ENDPOINT_URL`, `DATADESK_R2_ACCESS_KEY_ID`,
`DATADESK_R2_SECRET_ACCESS_KEY` and `DATADESK_R2_ARCHIVE_BUCKET`, and no other variable. It returns
`Settings(endpoint_url, access_key_id, secret_access_key, archive_bucket)`, frozen, with both keys
left out of its `repr`. An absent or empty variable is missing, and one `MissingSettings` names
every missing variable and holds no value. `load_release_settings(environ)` reads those four and
`DATADESK_R2_RELEASE_BUCKET`, names every missing one of the five the same way, and returns
`ReleaseSettings(archive, release_bucket)`. Only `datadesk release` calls it. The release bucket
opens with the archive's endpoint and keys, and `release_store(settings)` is the store of
`s3_store(settings.archive)` bound to `release_bucket`. `s3_store(settings)` builds the S3 adapter's client with
region `auto`, path-style addressing and botocore's own retries off. Its botocore session maps none
of its session variables to an environment variable and reads `os.devnull` as its config and
credentials files, so no environment variable behind a session variable, `AWS_PROFILE` and
`AWS_REQUEST_CHECKSUM_CALCULATION` among them, changes the client. Given only explicit keys, a boto3
1.44.5 client still raised `ProfileNotFound` under a missing `AWS_PROFILE`. botocore 1.44.5 still
reads some variables that are not session variables. It reads `AWS_S3_US_EAST_1_REGIONAL_ENDPOINT`,
`AWS_S3_USE_ARN_REGION` and `AWS_S3_DISABLE_MULTIREGION_ACCESS_POINTS` into its S3 settings, and it
checks the first when it builds a client, so an invalid value would stop the client from being
built. The client's `Config` sets those three S3 settings to the values botocore assumes when none
is given, `legacy`, true and false, and a value in `Config` overrides the environment's. So an
invalid `AWS_S3_US_EAST_1_REGIONAL_ENDPOINT` builds the client and sends the same put, and in a
probe no value tried for the other two changed a put. `AWS_BEARER_TOKEN_S3` changed no put or get
in a probe.
`AWS_EXECUTION_ENV` joins the user agent, and `AWS_LAMBDA_FUNCTION_NAME` with `_X_AMZN_TRACE_ID`
adds a trace header. urllib reads the proxy variables, `REQUESTS_CA_BUNDLE` and `SSLKEYLOGFILE`
change TLS, and botocore reads its own `BOTO_*` and `BOTOCORE_*` switches. botocore may also follow
one S3 region redirect inside a call, so one call can send two requests.
`CreateOnly` and `IfMatch(None)` send `IfNoneMatch="*"`, and `IfMatch(e)` sends `IfMatch=e`. A 412
`PreconditionFailed` raises `PreconditionFailed`, `head` of an absent key returns `None`, and `get`
of an absent key raises `KeyError`. The pdfplumber reader builds page 1 alone. It hands the first
page that pdfminer's `PDFPage.create_pages` yields to pdfplumber's `Page` and builds no other page,
so a broken box on a later page does not hide the cover. In pdfplumber 0.11.10 the document's page
list has pdfminer build every page, even when `pages=[1]` limits the pages pdfplumber builds, and
`close` builds that list again, so the reader uses neither. Any `Exception` raised while pdfplumber
opens the PDF and reads page 1 becomes `EffectError`, chained, as for bytes it cannot open or a
box on page 1 that pdfminer or pdfplumber cannot read. The two libraries raise
many types on a malformed PDF, such as `TypeError` for a box that is one number, `IndexError` for a
box of two numbers and `MalformedPDFException` for a box that holds a name.

`words` and `render` walk the pages the same way and build none after the last page asked for.
pdfminer builds the pages in turn and reads each one's media box and crop box, so a broken one of
those after that page does not stop the read (step 4 plan, fact 10).
The reader builds pdfplumber's page only for a page asked for, so a box that pdfplumber alone reads,
such as an art box, stops the read only on such a page. A page the file lacks, and any `Exception`
the libraries raise on a page at or before the last page asked for, becomes `EffectError` whose
message names the page. pdfplumber's `extract_words` runs with `x_tolerance=2`,
`y_tolerance=2`, `use_text_flow=True` and `extra_attrs=["fontname"]`, the old backend's options,
held in one table that the tool string also reads. A word's text is what pdfplumber returns, a font
code included. Its size is the median size of its glyphs, and it is bold when its font's name holds
bold, semibold, demibold, demi, black or heavy in any case. A line object or a rect at most 3 points
thick and at least 8 long gives a `Rule` on its centerline, a box of no width when it is upright and
of no height when it is level, so an upright stroke 1.44 points wide reads as vertical. A thicker or
shorter shape gives none, and so does a slanted line whose box is wider and taller than 3 points.
Lines come before rects, each in pdfplumber's order. Every coordinate, width and height is a
`float`. pdfplumber gives a page's `/Rotate` as written, while pdfminer lays the page out at
rotation 0 when `/Rotate` is not an integer, so a rotation that is not an `int` is an `EffectError`.
Each page is read in its upright frame, which one function of the adapter gives. pdfminer gives
each glyph's matrix in the frame of the page as shown, and a glyph drawn a quarter turn runs up
the page, as `(0, 1, -1, 0)` does, or down it. When more than half of a page's glyphs run one of
those ways, the frame is a quarter turn on from `/Rotate`, clockwise for glyphs that run up and
counterclockwise for glyphs that run down. The reader then builds the page again with `/Rotate`
set to the frame, which pdfplumber and pdfminer both read, so the words, the rules, the width,
the height and `Page.rotation` all come in that frame. Every other page, one with no glyph
included, keeps its `/Rotate`. Twenty QCMR editions, FY2014 Q3 to FY2015 Q4 and FY2016 Q2 to
FY2019 Q3, print Table P-1 with its glyphs running up a page whose `/Rotate` is 270 or 0, and
read upright this way (step 7 plan, fact 7). No page of the 76 indexed QCMR reports has between a
quarter and three quarters of its glyphs running one way sideways, which a test on the held
reports checks (step 7 plan, risk 3).
`page1_text` and `words` take the file's `GlyphNames` and raise `ValueError` for the names of
another sha256. The adapter gives pdfplumber's document its own store of fonts, in which a coded
font with no map holds the names of the codes that pdfminer gives no text. pdfminer takes every font
from that store, for a page built again in another frame and for a form that a page draws, so a
named glyph has its text before pdfplumber forms a word. A code with no name reads as `(cid:N)`, and
every other glyph as it does without names. `fonts` runs pdfminer over every page with a device that
keeps the codes each font prints and draws nothing. It lists each coded font, and each other font
that prints a code pdfminer cannot name, with no program. `render` takes no names, since the file's
own fonts draw each glyph.
The tool string is `pdfplumber==<version>;pdfminer.six==<version>;words=<n>` and then each option
with its value in JSON, and `named_tool` adds the sha256 of a file's names. `<n>` is `WORDS` in the
adapter, 2 since the frame rule, and a pull request raises it when it changes what the adapter
gives for a page: the frame, the size, the style, the rules or the order. It stayed 2 when the
names came, since a file with none reads as before. `render` gives the whole page as PNG bytes
from `to_image`, saved with every color pdfium draws, with the page's width, height and rotation
in the frame it was drawn in. pdfium draws the page by the `/Rotate` of the file's bytes, so
`render` turns the image to the page's frame. One function of the adapter gives that frame. A page
with glyphs takes it from them, as above, and is the frame `words` uses. A page with no glyph, such
as a scan, takes its `/Rotate` turned on by the turn its `TablePages` record gives it (section 2.2),
which `datadesk ocr` passes, and a crop of a text page passes `Turn.NONE`. A turn on a page with
glyphs would contradict them, so `render` refuses it as `EffectError`.

### 4.1 `watch`

```python
# datadesk/shell/run_watch.py
def run_watch(deps: Deps, repo: RepoSnapshot, today: date) -> str | None:
    catalog, index = repo.catalog, repo.index
    fetches = plan_listing_fetches(catalog, today)                          # pure
    responses = [deps.http.get(f.url) for f in fetches]                     # effect
    problems = judge_listing_responses(fetches, [r.status for r in responses])   # pure
    parsed = [parse_listing(catalog.entry(f.source), f.url, r.text)        # pure per response
              for f, r in zip(fetches, responses) if r.status == 200]
    listings = [p for p in parsed if isinstance(p, Listing)]
    problems = (*problems, *(p for p in parsed if isinstance(p, Finding)))
    plan = plan_watch(catalog, listings, index, today)                      # pure
    picks = [pick_capture(parse_cdx(deps.http.get(cdx_url(w.url)).text), w)  # effect, then pure
             for w in plan.wayback]
    plan = with_captures(plan, picks)                                       # pure
    pr = plan_pull_request(replace(plan, findings=(*plan.findings, *problems)), today)  # pure
    return deps.git.open_pull_request(pr) if pr.files else None
```

The pull request carries `watch/plan-<date>.json` (the plan itself) and a readable summary.
`watch` downloads no PDF and parses nothing. A finding from `parse_listing` joins the problems,
and only a `Listing` reaches `plan_watch`. The executor opens no pull request for a
`PullRequestPlan` with no files. Apart from those two branches, the executor branches only on
HTTP status, which is the effect's outcome. Whether a 404 matters is decided by
`judge_listing_responses` from the catalog's `missing_ok` fact (R2: the port has no `accept_404`
flag).

### 4.2 `fetch`

```python
# datadesk/shell/run_fetch.py
TRIES = 3


def retried[T](effect: Callable[[], T]) -> T: ...   # runs effect up to TRIES times while it raises
                                                    # EffectError; the last failure propagates


def run_fetch(deps: Deps, plan: WatchPlan, repo: RepoSnapshot) -> FetchPlan:
    held: dict[Sha256, bytes] = {}                                # bytes by sha, in memory
    fetched: list[Fetched] = []
    for req in plan.fetch:
        r = retried(partial(given(deps.http, "http").get, req.url))
        if r.status != 200:
            fetched.append(Fetched(req, r.status, None, 0, None))
            continue
        sha = Sha256(sha256(r.body).hexdigest())
        held[sha] = r.body
        names = records_for(repo.records, sha, req.edition.period).glyph_names
        fetched.append(Fetched(req, 200, sha, len(r.body), deps.pdf.page1_text(r.body, names)))
    result = plan_fetch(fetched, repo.index, (), repo.records)    # pure: every decision
    for obj in result.store:
        retried(partial(put_immutable, deps.store, obj.dest_key, held[obj.sha256], obj.sha256))
    return result


# datadesk/shell/cli.py (excerpt)
@dataclass(frozen=True, slots=True)
class FetchRun:
    listing_sha256s: tuple[Sha256, ...]            # one for each listing page
    findings: tuple[Finding, ...]                  # plan_watch's findings
    plan: FetchPlan


def fetch_command(deps: Deps, root: Path, source: str, today: date) -> FetchRun:
    repo = gather_repo(root)                       # findings: FetchStopped
    entry = repo.catalog.entry(source)             # a source the catalog lacks: FetchStopped
    http = given(deps.http, "http")
    listings = [_read_listing(http, entry, url) for url in entry.listing_urls(today)]
        # a page that is not 200, not UTF-8 or a finding of parse_listing: FetchStopped
    watch = plan_watch(repo.catalog, listings, repo.index, today)
    plan = run_fetch(deps, watch, repo)
    for path, text in plan.pull_request.files:     # last, after every put
        written = (root / path).with_name(f".{Path(path).name}.tmp")
        written.write_text(text, encoding="utf-8", newline="")
        written.replace(root / path)               # a rename within one folder
    return FetchRun(tuple(listing.html_sha256 for listing in listings), watch.findings, plan)
```

Download, hash and decide is a loop of small plans, as the principles allow. Bytes stay in memory
keyed by hash until `plan_fetch` decides; nothing is staged and copied (R2). A watch pull request
adds a handful of PDFs, so memory is not a concern. `put_immutable` (section 4.5) lives in
`run_fetch.py`, its first caller. Each `http.get` and each `put_immutable` is tried up to three
times while it raises `EffectError`, and the third failure propagates (section 9). botocore's own
retries are off, so these are the only retries, though botocore may follow one S3 region redirect
inside a call (section 4). Other bytes under a report's key raise `PreconditionFailed`, which is not
tried again. `plan_fetch` gets no notes until the loader for edition notes arrives, at the first
step that has a note to load (`docs/plans/step-05.md`, shape 17). From step 7 it gets the
snapshot's records, whose word sources tell a scan from a cover that no reader can read
(`docs/plans/step-07.md`, shape 3).

`run_fetch` returns the `FetchPlan` and calls no `GitHost`. `fetch_command` writes the plan's files
into the checkout after every put, each to a temporary file with a fixed name in the same folder and
then renamed. So a run alone that stops leaves the index file as it was, and the session opens the
pull request. One checkout runs one fetch at a time. The fixed name lets the next run overwrite a
temporary file that a crash left behind. Two runs at once on one checkout share the temporary file,
and the file renamed last becomes the index. A line one run added can then be lost, and a run that
stops can have the file it wrote renamed into place by the other. Step 13 builds `GitHost` and its
adapter. Catalog or index findings, a source the catalog lacks, a listing status other than 200, a
listing body that is not UTF-8 and a listing finding each raise `FetchStopped` before any report is
fetched, so nothing is stored and no file is written.

`main(argv)` is the `datadesk` script, `datadesk fetch <source> --saved <folder>`. It runs a
typer app, returns the integer code of a `SystemExit` that reaches it, and lets any other
exception propagate. Section 9 lists the exit codes. At step 3 `fetch` was the app's
one command, and step 4 adds `fixture` and `crops`. An `@app.callback()` holds the tool's help
line, because typer runs an app that has one command and no callback as that command, and then
reads `fetch` as the source. At step 3 `--saved` is required. The City refuses a client that is
not a browser (step 3 plan, facts 6 and 11), so no command sends the City a request. A browser
saves the listing and the reports, and the command reads the saved folder. From step 7 the folder
also holds the file of each capture that the catalog names, listed under the capture's address
(`docs/plans/step-07.md`, fact 2).

The `fetch` command reads the clock once, calls `load_settings` once for the four
`DATADESK_R2_*` variables, and reads the working directory as the checkout. It builds `Deps` from
`SavedHttp(folder)`, `s3_store(settings)` and the pdfplumber reader, calls `fetch_command`, prints
the listing digest, each finding, the plan's title and body and each file it wrote, and exits 0.
A missing variable, a saved folder that `SavedHttp` refuses, a `FetchStopped` or an `EffectError`
prints a message to stderr and exits 1. A `PreconditionFailed` that
reaches `fetch` means the store holds other bytes under a report's key, and it prints such a
message naming that object and exits 1.
Any other exception raised after the settings load, while `fetch` builds `Deps`, runs the fetch
or prints the plan, prints its traceback to stderr and exits 1, so a bug stays visible. A
`KeyboardInterrupt` there is the operator's stop, not a bug (section 9), and `fetch` prints its
traceback the same way and exits 1. Python would print an uncaught exception with the messages
of the exceptions chained to it, such as the S3 error under a `PreconditionFailed`, so `fetch`
catches each of these itself and raises `typer.Exit(1) from None`. `fetch` prints neither R2 key.
Once `Settings` is loaded, everything it prints, a traceback included, goes through `hide_keys`,
which replaces each non-empty key with `$` and the name of its variable, so a service message that
echoes the access key prints `$DATADESK_R2_ACCESS_KEY_ID` in its place.

typer and click handle what happens before a command's body runs, and section 9 lists the exit
codes. The app turns three typer features off. `add_completion=False` drops
`--install-completion`, which writes `~/.bashrc` or `~/.zshrc`. `rich_markup_mode=None` prints
help and usage errors as click's plain lines, not in a box drawn with rich.
`pretty_exceptions_enable=False` keeps typer's own traceback printing, on by default in typer
0.29.3, the version the lock holds, from printing a line that skips `hide_keys`. Libraries read
variables of their own. typer reads `TYPER_USE_RICH` when it is imported, `_DATADESK_COMPLETE` on
every run, and `TYPER_STANDARD_TRACEBACK` when an exception reaches Python's hook, and click reads
`COLUMNS`, `LINES` and the locale variables to lay out help and usage errors. Only `load_settings`
and `load_release_settings` read the R2 settings.

Each later command takes the same shape. A typer command in `cli.py` reads the clock and the
settings, builds `Deps`, calls one plain function that tests call directly, as `fetch` calls
`fetch_command`, prints through `hide_keys`, and turns the result into an exit code. Only
`cli.py` imports typer, and an import-linter contract holds it (section 12.5). The word
commands of step 4, `fixture` and `crops`, read no clock and build no `Deps`. Each builds the
ports it reads and passes them to its plain function (step 4 plan, shape 10).

`datadesk crops <tsv> <folder>` draws what the step 4 check compares: a rendered crop of a row
against its extracted digits (step 4 plan, shape 13). `<tsv>` is a crop file, such as
`docs/evidence/crops/qcmr_positions.tsv`, with the tab-separated header `edition`, `sha256`,
`page`, `row`, `page_label`, `crop_label`, `values` and `read_by`, one `CropRow` on each later
line, and a newline after every line. An empty field is one no reader has typed yet. A
`page_label` is typed from the image of the whole page, and the crop label and the values from
the crop alone. `read_crop_rows` in `shell/report.py` reads the file for the command and for
the check's test, and raises `ValueError` naming the line for another header, a row with another
number of fields, a sha that is not one, a page that is not a positive integer and a row end
other than `first` or `last`. `crops_command(store, pdf, cache, root, *, tsv, folder)` stops with
`CropsStopped` before it reads any PDF for a file it cannot read, a checkout it cannot read, a
sha the index lacks, and an `edition` that is not the indexed edition of its sha. For each sha
it reads the words of the pages its rows name through the word cache under one key, as
`fixture` does, and draws each page at 200 dpi with `PdfReader.render`. It always writes
`<folder>/pages/<stem>_p<n>.png`, where the stem names the edition as a word fixture does. For
each row with a `page_label`, `row_line(page, label)` returns the one line of `group_lines` whose
first words have the texts of the label's words, `NoLine`, or `TwoLines` with each line that
begins so, and never picks one (step 4 plan, risk 6). The command finds every row's line before
it writes any row file. When a label begins no line or more than one, it raises `CropsStopped`
naming each such row and writes no row file and no sheet. Otherwise each such row gets
`<folder>/rows/<stem>_p<n>_<first|last>.png`, the band of its line across the whole page, from
one point above the line's box to one point below. When every row has a crop, a `crop_label` and
`values`, the command writes `<folder>/sheet.png`, the crops stacked in the file's order, each
followed by one printed line of its edition, page, end, crop label and values. Each file is
written under a temporary name in its folder and renamed. The pages and the crops go to two
folders, so a reader can be shown one folder alone, and the sheet, which prints the readings,
exists only once both readings do (step 4 plan, risk 5). The `crops` command builds the store
from the four `DATADESK_R2_*` variables, the pdfplumber reader and the word cache in
`.cache/words`, and no `Http`. It prints `wrote <path>` for each file and stops as `fixture`
does (section 9), and it reads the working directory inside the part it catches, so a missing
one prints its traceback through `hide_keys`. No image goes in git.

`datadesk readings <folder>` draws the sheets that the owner checks before a release that holds
reviewed readings (decision 30, step 7 shape 11). A run under the standing go draws them and names
them in its digest, and its release does not wait for his check (decision 53). Once the panel piece
is released, a reading of the panel needs no check of his (decision 52). `readings_command(store,
pdf, root, *, folder)` stops with `ReadingsStopped` before it reads any PDF for a checkout it cannot
read and a reading whose sha the index lacks. It draws each page that a reading names once, at 200
dpi with `PdfReader.render`, turned by the `TablePages` record that declares the page or not at all.
`reading_crop` in `shell/report.py` cuts the reading's box with four points round it, in the page's
upright frame, the frame of the box. `reading_sheet` stacks an edition's crops in the order of its
records files, each followed by `reading_caption`: the reading's id, its page, the text seen and the
reading, or `null`. A correction's caption says `corrected` and an untested reading's `untested`,
each with the reader and the day (decisions 36 and 51). The command writes `<folder>/<stem>.png` for
each edition with a reading, under a temporary name and renamed, and returns each sheet's path with
the ids it shows, so a test holds the sheets to the records one to one. It builds the store from the
four `DATADESK_R2_*` variables and the pdfplumber reader, prints `wrote <path>: <n> readings` for
each sheet through `hide_keys`, and stops as `crops` does. No image goes in git.

`datadesk glyphs <pdf> --like <sha256>`, with one `--like` for each like file, prints the
`[[glyph_names]]` records of a saved file whose fonts lack a map (section 2.2). The file is on disk
and not in the archive, since the fetch refuses it until the checkout holds its records.
`glyphs_command(store, pdf, saved, like)` in `shell/run_glyphs.py` reads each like file from the
archive, checks its sha256, lists the fonts of every file with `PdfReader.fonts` and returns what
`propose_names` gives. It stops with `GlyphsStopped` for no like file, one that is not a sha256 or
not in the archive, and a saved file it cannot read. `render_glyph_names` writes the records as
TOML, each character outside ASCII as an escape, and then a comment line for each code left with no
name, with its pages and the reason. So the output is the records file, and nobody types a name.
The command writes nothing, and stops as `crops` does.

`datadesk panel` holds the seven commands of the panel (section 16.6), and none of them calls a
model. `docs/evidence/panel/batch_cells.tsv` lists the cells of each batch of the panel's work, and
one call holds up to 19 of them. `datadesk panel batches <folder>` parses and checks every scan as
it stood before the last batch of that list, or before the second when the last is the third, since
the two are decided as one (section 16.6), and draws one folder for each call of the batch that a
reader still lacks, `<folder>/r<run>_b<call>_<prompt>/`, with an image under each number,
`prompt.md` and nothing else. `<prompt>` is the first eight hex digits of the sha256 of `prompt.md`,
as in `r1_b33_46f3b9a1`. The calls are numbered on from the batch before, so batch 2 starts at 33.
`<folder>/key.tsv` says which cell each number is, so the folder must be outside the checkout. It
must also be empty, so nothing of an earlier draw is taken for this one. The command prints the
shell line of each call, which runs in the call's folder and keeps its log at
`<folder>/<reader>_r<run>_b<call>.jsonl`.
`datadesk panel collect <folder>` takes each new answer from its log, writes
`docs/evidence/panel/reads/<reader>.tsv` and `runs.tsv`, and prints each call it refuses. A call is
refused for its form, its model, a tool, an opened file that is not an image of the call or the
prompt, or another folder than the call's own, which its log or its Codex session names. `collect`
builds the name of that folder from the checkout's prompt, and it also refuses a call when the draw
has no such folder or the folder's `prompt.md` holds other bytes. No call is refused for
what it read.
`collect` reads every file it adds to before it writes one, and a read that a stopped `collect`
left in a file is written once when it runs again.
`datadesk panel ink` writes the classifier's votes on every batch to `reads/ink.tsv`, each batch
from the scans that `batches` draws it from. `batches` and `ink` draw a page at 300 dpi, the scans'
own resolution, and only read the bucket. Both stop, naming the pages, when the archive lacks an
envelope of a declared page. No image goes in git.
`datadesk panel score` prints the score page and `datadesk panel decide` the record of each cell of
the last batch, and of the second with the third: a `[[panel]]` under the id of the null reading it
replaces, or under a new id for a cell with no record, and a null `[[reading]]` for a cell with no
candidate and no record. A cell that has the owner's own record gets none, and the Zoning Board's
cell of decision 57 gets none once its record is a person's (section 16.6). When one set of
linked open cells of a row has more combinations than `MOST_TOGETHER`, a million, `decide` names the
row and the count, prints no record and exits 1. Neither command writes a file.
Both parse and check every edition first, since any may print a figure of the batch, so they read
the bucket too. Each stops and names every reader whose reads are missing.

The last two commands follow a batch that has its records (`shell/run_batch.py`), and work on the
last piece, which is the last batch with the one that it is decided with. `datadesk panel
sums <folder>` works on the open `BLOCK` failures of every edition of the reports that the piece
reads, one with no drawn cell too. Its first lines are `unfit <dataset> <edition>: <id>`, one for
each acknowledgment that `unfit` names (section 16.6). It leaves those out and checks the editions
again before anything else.
The piece of batch 2 has a check of its sums. Its first run draws each operand that has no record,
and the one cell with a build's record that decision 57 lets through, as `batches` draws a cell,
with the value that the edition holds beside the number, and prints the `codex exec` line of each
call. Its prompt is `docs/evidence/panel/sum_check_prompt.md`. With every log in, the next run writes
`docs/evidence/panel/sum_checks.tsv`: the cell, the value held, the sums that asked for it, what the
check read, the call, its day and the sha256 of the prompt. It refuses a log as `collect` does, and
it stops before it writes when one log is missing or refused, or when the draw's key names other
cells or values than the edition holds. From then on each run does one of two things. When the check
reads a number otherwise that the panel has not read, it adds that cell to `batch_cells.tsv` as
batch 3, with the numbers that `is_told_of` names and each cell that they free (section 16.6). It
prints how many cells there are to decide and how many a reader must read first, since a freed cell
may have its reads. When there is no such cell, it prints each sum that holds its edition with the
reason, and the acknowledgments file of the others: the City's own sums, and those that read an
uncertain cell (section 16.6).
A later piece has no check. While it has one batch, the command adds each cell of `second_pass` to
`batch_cells.tsv` as the next batch, and it leaves `<folder>` as it is. With no such cell, or once
the piece has two batches, it prints the sums and the files as above. The blind reads stand there for
the check of the City's own sums (decision 62, section 16.6), and the reason of an acknowledgment
names their calls of `runs.tsv`.
`datadesk panel page` parses and checks every edition, writes
`docs/evidence/panel/other_figures.tsv`, each figure of the last piece's editions that another report
prints otherwise, and prints the page of the piece, which goes in `batch_2.md` or in
`batch_<its first batch>.md`. It keeps the lines that an earlier piece wrote, since the rows of a
later piece would change them. The page is built from the files and the checked editions alone, so a
test rebuilds it.

The saved folder holds the saved files and `responses.tsv`, whose first row is the header
`url<TAB>file` and whose other rows each pair a URL with a file name. `SavedHttp(folder)` reads it
when built. It refuses a file it cannot read or that is not UTF-8, a file with another header, a
row that is not one URL and one file name, a URL that does not start with `https://` or `http://`
or that holds whitespace, a URL listed twice, and a name that is not a file directly in the folder
or that is a symbolic link. `get` answers a listed URL with status 200 and the bytes of its file,
a `held_address` with the `.pdf` of the folder that has its sha256, and any other URL with 404.

### 4.3 `ocr`

```python
# datadesk/shell/run_ocr.py
def run_ocr(deps: Deps, pages: Sequence[OcrPage]) -> tuple[str, ...]:
    service = given(deps.ocr, "the OCR service")

    def ask(page: OcrPage, png: bytes) -> bytes:
        return retried(partial(service.analyze, png, page.config))

    return _archive(deps, pages, ask)


def import_saved(deps: Deps, pages: Sequence[OcrPage], folder: Path) -> tuple[str, ...]:
    saved = {page: _saved_response(folder, page) for page in pages}   # OcrStopped before any put
    return _archive(deps, pages, lambda page, _: saved[page])


def _archive(deps, pages, response_to) -> tuple[str, ...]:
    held: dict[Sha256, bytes] = {}
    written: list[str] = []
    for page in pages:
        if page.doc_sha256 not in held:                       # a file's PDF is read once
            data = retried(partial(deps.store.get, pdf_key(page.doc_sha256)))
            if sha256(data).hexdigest() != page.doc_sha256:
                raise IntegrityError(pdf_key(page.doc_sha256))
            held[page.doc_sha256] = data
        drawn = deps.pdf.render(held[page.doc_sha256], page.number, OCR_DPI, page.turn)
        response = response_to(page, drawn.png)
        envelope = ocr_envelope(page, drawn.width, drawn.height, drawn.rotation, response)
        digest = Sha256(sha256(envelope).hexdigest())
        retried(partial(put_immutable, deps.store, page.key, envelope, digest))
        written.append(page.key)
    return tuple(written)


# datadesk/shell/cli.py (excerpt)
def ocr_command(deps: Deps, root: Path) -> ParsePlan:
    repo = _snapshot(root, OcrStopped)
    return plan_parse(parse_snapshot(deps, repo))             # lists the envelopes; reads no PDF


@app.command()
def ocr(spend: bool = False, saved: Path | None = None) -> None:  # both: a usage error
    settings = load_settings(environ)
    textract = load_textract_settings(environ) if spend else None
    service = None if textract is None else textract_ocr(textract)
    deps = Deps(None, s3_store(settings), PdfPlumberReader(), cache, None, service)
    plan = ocr_command(deps, Path.cwd())
    print(render_ocr_plan(plan))        # each page, its edition, turn and key, and the count
    if saved is not None:
        written = import_saved(deps, plan.to_import, saved)
    elif spend:
        written = run_ocr(deps, plan.to_ask)
    else:
        return
    for key in written:
        print(f"wrote {key}")
```

Textract runs only here. No other command calls `OcrService`, so `watch`, `parse` and `release`
can never spend money (change 15). The CLI flag decides whether to spend.
No executor branches on data to decide it. The plan is `to_ask`, the declared pages of a
scan with no archived envelope, so a page whose envelope exists is never asked for again and a
second run after a whole run plans nothing. `datadesk ocr` without `--spend` builds no Textract
client, reads only the four archive variables, lists the envelopes and reads the word cache's
keys, and prints the plan. With `--spend` it also reads the three Textract variables, then
draws each page at `OCR_DPI` in its frame, asks Textract, and puts each envelope create-only at
its page's key. Each read of a PDF, each call and each put is tried up to three times while it
raises `EffectError`. Every line it prints passes through `hide_keys` with every settings it
loaded. The 52 pages of step 7 draw as PNGs of 122,677 to 347,168 bytes and at most 3,317 pixels
a side at 300 dpi, against the synchronous limits of 10 MB and 10,000 pixels a side that AWS
documents for `AnalyzeDocument` (step 7, S7-D).

`datadesk ocr --saved <folder>` archives a page that the old repo already paid for, and calls no
service (step 11, S11-C). The folder is that repo's `textract_cache`, which it only reads. The
pages are `to_import`, which the plan lists on lines of their own with their own count. The
response to a page is the one file at `<folder>/*/<sha>/<config>/page_NNN.json`, with the sha256 of
the archived PDF and the one config folder that stands for Textract's `TABLES` on a 300 dpi PNG.
The old repo's older files name no sha, so none is read. A page with no such file or with two, or
whose file is not a response that `textract_to_document` reads, stops the import with
`OcrStopped` before it puts any envelope. The envelope takes the page's size from `render`, as
that of a paid page does. On the 39 pages of the obligation history, which both repos read, the
saved responses hold 12,017 words and the archived envelopes 12,016, and 12,011 have the same text
within two points.

### 4.4 `parse`

```python
# datadesk/shell/run_parse.py
def extract_words(store: ObjectStore, pdf: PdfReader, cache: LocalCache,
                  jobs: Sequence[WordJob]) -> None: ...
    # for each job, pdf.words of store.get(pdf_key(job.doc_sha256)), read through job.names,
    # encoded and put under
    # job.cache_key, each read tried up to three times while it raises EffectError (S8-F,
    # 73-10); reads no cache entry; ValueError before any read when a job's source is
    # not TEXT_LAYER, since the reader reads the text layer alone; IntegrityError, before the
    # reader reads them, when the bytes under the key have another sha
def merged_document(cache: LocalCache, keys: Sequence[WordKey]) -> Document: ...
    # decodes each key's entry and joins the pages ascending; KeyError for a key the cache
    # lacks; ValueError for no key, entries of two files, or a page in two entries
def decode_ocr(store: ObjectStore, cache: LocalCache, pages: Sequence[OcrPage]) -> None: ...
    # for each page, textract_to_document of store.get(page.key), encoded and put under
    # ocr_word_key(page); KeyError for a page with no envelope; IntegrityError, chained, for an
    # envelope its page refuses, such as one swapped under another page's key
def parse_snapshot(deps: Deps, repo: RepoSnapshot) -> ParseSnapshot: ...
    # the index, the records, LocalCache.keys() and ObjectStore.list(OCR_PREFIX), each read once
def run_parse(deps: Deps, repo: RepoSnapshot) -> tuple[ParsedDocument, ...]:
    plan = plan_parse(parse_snapshot(deps, repo))                       # pure
    extract_words(deps.store, deps.pdf, deps.cache, plan.extract)       # only what the plan lists
    decode_ocr(deps.store, deps.cache, plan.decode)
    parsed = tuple(
        run_parse_job(job, merged_document(deps.cache, job.word_keys), parse_context(job, repo))
        for job in plan.parse                                           # pure, from cached words
    )
    return (*parsed, *plan.waiting)
```

A scan with a declared page that has no archived envelope is not parsed. `plan_parse` gives
each of its tables a `Waiting` result, `run_parse` returns it beside the other parses, and
`check_all` gives that edition's gate BLOCK `ocr_missing`, so the edition stops alone and every
other edition parses, checks and releases (sections 4.5 and 18). Step 7's S7-D builds this in
place of the `OcrNeeded` that stopped the whole run. `ocr_command` builds its `ParseSnapshot`
the same way.

`plan_parse` decides which words to extract and which OCR responses exist. The executor does not
re-read the cache to decide again (R1, R2). `merged_document` builds one `Document` whose pages
each come from the declared source. A page never appears twice: two entries that hold one page are
a `ValueError`. Each word function takes the ports it reads.

### 4.5 `release`

```python
# datadesk/shell/run_release.py
def run_release(deps: Deps, planned: ReleasePlanned) -> Released:
    public = given(deps.public, "the release bucket")
    plan, blobs = planned.plan, planned.blobs                 # plan lists files by sha only
    files = _manifest_first(plan.files)                       # the staged manifest claims the id
    for f in files:
        key = staged_key(plan.release_id, f.path)             # releases/<id>/staged/<path>
        retried(partial(put_immutable, deps.store, key, blobs[f.sha256], _kit(f.sha256)))
    for f in files:                                           # gate step 2: what was staged
        key = staged_key(plan.release_id, f.path)
        if _sha(retried(partial(deps.store.get, key))) != f.sha256:
            raise StagingCorrupted(key)
    for f in files:
        key = release_key(plan.release_id, f.path)            # releases/<id>/<path>
        retried(partial(put_immutable, public, key, blobs[f.sha256], _kit(f.sha256)))
    for f in files:                                           # what was published
        _checked(public, release_key(plan.release_id, f.path), f.sha256)  # IntegrityError
    match plan.pointer.precondition:
        case PointerAbsent():
            condition: Condition = CreateOnly()
        case PointerAt(etag=etag):
            condition = IfMatch(etag)
        case unhandled:
            assert_never(unhandled)
    data = blobs[plan.pointer.new_sha256]
    try:
        retried(partial(public.put, plan.pointer.key, data, condition))
    except PreconditionFailed:                                # a lost reply looks the same
        if retried(partial(public.get, plan.pointer.key)) != data:
            raise                                             # another release moved it: replan
    return Released(plan.manifest)


def load_previous_release(public: ObjectStore) -> PreviousRelease | None:
    for _ in range(TRIES):
        etag = retried(partial(public.head, POINTER_KEY))
        if etag is None:
            return None                                       # before the first release
        body = retried(partial(public.get, POINTER_KEY))
        if retried(partial(public.head, POINTER_KEY)) == etag:
            return _previous(public, body, etag)              # every part checked, below
    raise EffectError(f"{POINTER_KEY} changed under each of {TRIES} reads")


# datadesk/shell/cli.py (excerpt)
def release_command(deps: Deps, root: Path, release_id: ReleaseId, created_at: datetime,
                    accepted_diff: Sha256 | None) -> ReleasePlanned | ReleaseBlocked:
    repo = _snapshot(root, ReleaseStopped)                    # a checkout it cannot read stops it
    refuse_unread_dashes(root / PANEL_PATH, repo.records)     # decision 72
    previous = load_previous_release(given(deps.public, "the release bucket"))
    checked = check_all(run_parse(deps, repo), repo)          # as check_command does
    notes = tuple(note for file in repo.records.files for note in file.notes)
    panel = panel_notes(root / PANEL_PATH, repo.records)
    return plan_release(ReleaseInputs(checked, notes, repo.catalog.datasets, previous, release_id,
                                      created_at, accepted_diff, panel))   # puts no object


# datadesk/shell/run_fetch.py (excerpt)
def put_immutable(store: ObjectStore, key: str, data: bytes, sha: Sha256) -> None:
    try:
        store.put(key, data, CreateOnly())
    except PreconditionFailed:                                # a retry or a racing run wrote it
        if sha256(store.get(key)).hexdigest() != sha:
            raise
```

Each store is bound to one bucket (section 4). `run_release` stages in the private archive bucket
through `deps.store` and publishes through `deps.public`, the store of the release bucket, which
is private until step 13 gives it a public address (decision 22). Each put and each read is tried
up to three times while it raises `EffectError` (section 4.2). The manifest is staged first, and
create-only, so a second run of one release id with other bytes, such as another `created_at`,
stops at the staged manifest with `PreconditionFailed`, before any public put, and the owner takes
a new id. Each published file is then read back from the release bucket, and one whose bytes
have another sha than the plan gives raises `IntegrityError` before the pointer moves. The
pointer's put is the last put. When it is refused and `latest.json` already holds this
release's pointer bytes, the move is done, since a put whose reply was lost looks the same.
Otherwise the error stands and the owner plans again. A rerun of a release the pointer already
names plans to `release_id_taken`.

A release with a row that the panel rule read needs the owner's approval of the score page (decision
52, section 16.6). `panel_approval` reads `docs/evidence/panel/approval.tsv` and the sha of
`docs/evidence/panel/scores.md` and calls `approval_problem`. The approval file holds the header
`approved_on<TAB>page_sha256<TAB>words` and one line. Every run of `datadesk release` prints the
finding. A dry run goes on, and `--publish` exits 1 before `run_release` puts any object. A missing
file, a file that cannot be read, one that is not UTF-8 or holds no line or two, and one that names
another page each stop it.

`panel_notes` gives the note on uncertain rows its other candidates and its two counts of right
values. It reads the read files only when a record is graded `uncertain`, and it raises
`PanelStopped` when a read of a counted cell is missing or when `THRESHOLDS` is not the setting that
the score cells pick.

`refuse_unread_dashes` raises `PanelStopped` for a record that reads a dash unless a batch holds its
cell and each of the panel's six reads of it is two hyphens (decision 72). The parse reads no file
of the panel, so `datadesk check` passes such a record.

`load_previous_release` reads the pointer's etag before and after its body and reads again when
the two differ, so the etag the plan keeps is that of the body it read. It then holds each part
to what names it: the manifest's bytes to the sha in the pointer, each dataset's Parquet rows file
to its sha in the manifest, and the rows to the dataset's id, its row count and its editions. A
part that does not match raises `IntegrityError`.

`datadesk check` reads the four archive variables, builds `Deps` with no `http` and no `public`,
runs `check_command(deps, root)`, prints each edition's dataset, id and `render_text` of its gate,
and exits 1 when one gate does not pass and 0 when all pass. From step 8 (S8-E) `check_command`
gives a `CheckRun`, the checked editions and `compare_editions` of them, and the command then prints
`render_series`: for each dataset, table and relation the cells compared across editions, how many
differ, and each difference, every line at WARN. A difference changes no exit code. `datadesk
release <release id>` reads the five variables, prints `render_plan` of what `release_command` gives and
puts no object in either store. Both commands may fill the local word cache. With `--publish` a
planned release runs `run_release`, and `--accept-diff <sha>` passes the sha the owner accepts. A
run under the standing go passes the sha of the dry run it checked, when that diff changes no key
and no entity, which holds the published diff to the checked one (decision 53). The
plan prints each file, each dataset's counts and notes, each blocked edition and withheld record,
the diff's sha, the count of each of its lists and each key and entity change, and the pointer's
move. A blocked plan exits 1, and prints its findings and the same diff. `release` reads the clock
once, for `created_at` in whole seconds, and `check` reads none. Both print every line through
`hide_keys`.

`ReleasePlan` holds `files` (path, sha, size), `manifest`, `diff`, `withheld` and `pointer`. The
bytes travel beside it in `ReleasePlanned.blobs`, keyed by sha. A dry run prints the plan without
megabytes of Parquet (change 13). The release executor runs no parse. The CLI composes parse,
check and release, and each step is a value the next one reads (R1, R2).

Gating is per (dataset, edition) (change 17). `plan_release` withholds a blocked edition, keeps
the previous release's rows for it, and lists it in the manifest's `withheld`. An edition that still needs
OCR is withheld the same way and the others release: its gate holds BLOCK `ocr_missing` (section
4.4). So is an edition the index holds that no parse gave: `check_all` gives it a gate that holds
BLOCK `not_parsed` (section 3.2, step 7, S7-I). The manifest carries the dataset's notes. A
`Withdrawal`
record (section 18) stops the
carry-forward: rows it names are removed and the release notes point to the correction. The
pointer moves only if its etag is the one read when the release was planned, or for the first
release only if it does not exist, so a slower run cannot undo a newer release. A key change or an
entity change in an edition present in both releases blocks unless `--accept-diff <sha>` names the
sha of the reviewed diff (from A).

### 4.6 The reader's `load`

```python
# phillyledger/api.py
def load(dataset: str, release: str | None = None, cache_dir: Path | None = None) -> pa.Table:
    shell = default_shell(cache_dir)                            # http and cache adapters
    manifest = parse_manifest(shell.http.get(manifest_url(release)).text)
    plan = plan_load(manifest, LoadRequest(dataset, "parquet"), shell.cache.keys())   # pure
    for d in plan.downloads:
        body = shell.http.get(d.url).body
        if sha256(body).hexdigest() != d.sha256:
            raise IntegrityError(d.url)
        shell.cache.put(d.sha256, body)
    body = need_bytes(shell.cache.get(plan.open_sha256))
    if sha256(body).hexdigest() != plan.open_sha256:                # verify on use, not only on download
        raise IntegrityError(plan.open_sha256)
    return pq.read_table(pa.BufferReader(body))
```

`path`, `datasets` and `cite` follow the same shape. Pinning is a `release` argument plus a
`phillyledger.lock` file read by the shell. The reader's cache port has the same three methods
as the desk's, so `load` uses `keys()` (R2).

## 5. How a table parser is written

A table module has five parts, always in this order: column eras, `measures`, the row schema or
grammar, `parse`, and `checks_for(era, period)`. It imports `checkedtables`, its family helper and
`datadesk.core` values. It imports nothing from the shell and no other table module.

`parse` follows one path of about eight calls: `find_runs` and `only_run`, `cut_pages`,
`match_rows` or `read_grammar`, `assemble`, then findings. `cut_pages` holds the per-page loop
that design C repeated in every module (R2 counted about 500 copied lines).

`checks_for` takes the era name and the period and never the parsed table. So a check cannot
choose its members from the values it is about to judge (R3). Section 11.3 tests this.

The examples below are complete modules. They have not been run. Line counts exclude the
docstring and blank lines.

### 5.1 QCMR positions (Table P-1)

Closed row schema, one era, exact counts, rows from two or three pages (QPOS section 11).

```python
# datadesk/core/tables/qcmr_positions.py
"""QCMR Table P-1: full-time positions by department. Whole QCMR PDF in, one Table out."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal
from re import compile
from typing import assert_never

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import (EXACT, CheckSet, ChildrenSum, Kinds, RowDifference,
                                      RowSum, declare)
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.kinds import ValueKind
from checkedtables.lines import Line, page_lines
from checkedtables.pages import BodyRule, PageRun, find_runs, only_run
from checkedtables.pipeline import CutPages, Layout, cut_pages
from checkedtables.rows import RowSchema, match_rows, starts_known_row, stray_findings
from checkedtables.table import Finding, RowKind, Severity, TableId
from checkedtables.words import Document

from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import (Basis, Derived, Meaning, MeasureSet, MeasureSpec, Scope,
                                    Stated)
from datadesk.core.periods import MONTHS
from datadesk.core.records import declared_run, illegible_pages
from datadesk.core.vocab import ALL, Dim, How, Kind, Version, Window

TABLE = "qcmr_positions"
_COUNT = NumberFormat(decimals=0)
_GROUPS = (("prior", r"YEAR\s+END\s+ACTUAL"), ("adopted", r"ADOPTED\s+BUDGET"),
           ("actual", r"MONTH\s+END\s+ACTUAL"))     # as FY2022 to FY2026 print them
_FUNDS = (("general", "General"), ("other", "Other"), ("total", "Total"))
_OVER = r"\(OVER\)"

COLUMNS: tuple[ColumnSpec, ...] = (     # each fund caption binds inside its group's band
    *(ColumnSpec(f"{g}_{f}", fcap, ValueKind.COUNT, _COUNT, group=gcap)
      for g, gcap in _GROUPS for f, fcap in _FUNDS),
    ColumnSpec("over_under", rf"MONTH\s+END\s+ACTUAL\s+{_OVER}\s*UNDER", ValueKind.COUNT,
               _COUNT),         # MONTH END, ACTUAL (OVER), UNDER BUDGET: three header lines
)
_FUND_COLUMNS = tuple(c.name for c in COLUMNS if c.name != "over_under")
_ALL_COLUMNS = tuple(c.name for c in COLUMNS)
ERAS = (Era("p1_ten_columns", signature=(*(gcap for _, gcap in _GROUPS), _OVER),
            columns=COLUMNS, expected=(date(2007, 1, 1), None)),)

_LINE_NO = r"(?:\d{1,2}|I)"          # "23 Civilian", "I Uniform" (QPOS-Q08), "2 5 Records"
_COUNT_WORD = compile(r"\(?\d[\d,]*\)?")
_BAND = compile(r"(?<!\S)TABLE\s+P-1(?!\S)")           # in capitals, as whole words (F067)
_PERIOD_ENDING = compile(r"PERIOD\s+ENDING\s*(\S.*)")   # FY2020 Q2 prints ENDINGDECEMBER
_FISCAL_YEAR = compile(r"FISCAL\s+YEAR\s+(\d{4})")


_FUND_IDS = (("general", "phl_fund_general"), ("other", "phl_fund_other"), ("total", ALL))
_GROUP_MEANINGS = (
    ("prior", Stated(Kind.ACTUAL, Window.FISCAL_YEAR, year=-1)),     # the level when last year ended
    ("adopted", Stated(Kind.BUDGET, Window.FISCAL_YEAR, version=Version.ADOPTED)),
    ("actual", Stated(Kind.ACTUAL, Window.QUARTER)),                 # the level when the quarter ended
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    by_fund = tuple(
        _count(f"{g}_{f}", replace(meaning, dims=((Dim.FUND, fund_id),)))
        for g, meaning in _GROUP_MEANINGS for f, fund_id in _FUND_IDS)
    variance = _count("over_under", Derived(How.DIFFERENCE, of=("adopted_total", "actual_total"),
                                            dated_by="actual_total"))   # the quarter (decision 27)
    return MeasureSet((*by_fund, variance))


def _count(column: str, meaning: Meaning) -> MeasureSpec:
    return MeasureSpec(column, meaning, unit="positions", scale=Decimal(1), basis=Basis.POINT)


def _is_p1(band: str) -> bool:     # other pages of FY2015 Q1 to FY2017 Q3 print "Table P-1"
    return _BAND.search(band) is not None


def _is_grand_total(line: Line) -> bool:
    return "TOTAL ALL FUNDS" in line.text.upper()


def _ends_with_counts(line: Line) -> bool:     # a word, then a count for each column
    tail = line.words[-len(COLUMNS):]
    return len(line.words) > len(COLUMNS) and all(_COUNT_WORD.fullmatch(w.text) for w in tail)


def _layout(schema: RowSchema) -> Layout:
    known = starts_known_row(schema)

    def starts(line: Line) -> bool:
        return known(line) or _ends_with_counts(line)

    body = BodyRule(start=starts, stop=_is_grand_total, drop=schema.drop, prefix=_LINE_NO)
    return Layout(TABLE, ERAS, body)


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    schema = ctx.schema(TABLE)
    pages = tuple(page_lines(p) for p in doc.pages)
    declared, pages_used = declared_run(ctx.table_pages, TABLE)          # older reports only
    run = declared or only_run(find_runs(pages, _is_p1), doc.sha256, TABLE)
    match run:
        case PageRun(): pass
        case Finding(): return Failed((run,))
        case _: assert_never(run)
    taken = run.take(pages)
    positional, notes_used = illegible_pages(ctx.notes, doc.sha256, taken)  # scans, with a note only
    cut = cut_pages(_layout(schema), taken, ctx.period.end, positional)
    match cut:
        case CutPages(): pass
        case Finding(): return Failed((cut,))
        case _: assert_never(cut)
    matched = match_rows(cut.raws, schema)
    built = assemble(TableId(TABLE), cut, matched.rows, ctx.cell_records)
    findings = tuple(sorted((*cut.findings, *_title_findings(cut, ctx, f"{doc.sha256[:8]}:{TABLE}"),
                             *matched.findings, *built.findings, *stray_findings(cut.raws))))
    if built.table is None:
        return Failed(findings)
    return Parsed((built.table,), (cut,), findings, built.used | notes_used | pages_used)


def _title_findings(cut: CutPages, ctx: ParseContext, subject: str) -> tuple[Finding, ...]:
    end = ctx.period.end
    month = next(name for name, number in MONTHS.items() if number == end.month)
    expected = f"{month.upper()} {end.day}, {end.year}"         # JUNE 30, 2026
    years = (ctx.fiscal_year - 1, ctx.fiscal_year)              # FISCAL YEAR 2025 FISCAL YEAR 2026

    def block(code: str, message: str, page: int | None = None) -> Finding:
        return Finding(Severity.BLOCK, code, subject, message, page, ctx.version.sha256)

    findings: list[Finding] = []
    dated = False
    for page in cut.pages:
        texts = [line.text for line in page.header]
        dates = [found[1] for text in texts if (found := _PERIOD_ENDING.search(text))]
        headings = tuple(int(year) for text in texts for year in _FISCAL_YEAR.findall(text))
        if any(date != expected for date in dates):
            findings.append(block("period_mismatch", f"prints {dates}", page.number))
        if headings and headings != years:
            findings.append(block("heading_mismatch", f"prints {headings}", page.number))
        dated = dated or bool(dates)
    if not dated and ctx.version.printed_period is None:   # a scan, whose cover no reader reads
        findings.append(block("period_unconfirmed", "no grid page prints the period end"))
    return tuple(findings)


def checks_for(era: str, period: Period) -> CheckSet:
    return (
        declare(TABLE, tolerance=EXACT)
        .add(RowSum("fund_split_prior", total="prior_total",
                    parts=("prior_general", "prior_other")))
        .add(RowSum("fund_split_adopted", total="adopted_total",
                    parts=("adopted_general", "adopted_other")))
        .add(RowSum("fund_split_actual", total="actual_total",
                    parts=("actual_general", "actual_other")))
        .add(RowDifference("variance", minuend="adopted_total", subtrahend="actual_total",
                           result="over_under"))
        .add(ChildrenSum("civilian_plus_uniform", parents=Kinds((RowKind.SUBTOTAL,)),
                         columns=_ALL_COLUMNS))
        .add(ChildrenSum("all_funds_total", parents=Kinds((RowKind.TOTAL,)),
                         columns=_FUND_COLUMNS))
    )
```

131 lines, with no blank line, docstring or path comment counted. Step 5 built `TABLE`,
`COLUMNS`, `ERAS`, `measures`, `_layout` and `parse` as shown and ran them on the 20 editions of
FY2022 to FY2026, and step 6 built `_FUND_COLUMNS`, `_ALL_COLUMNS` and `checks_for` as shown.
Step 7 built `_is_p1` and `_title_findings` as shown and ran them on the 50 text editions of
FY2014 Q3 to FY2026 Q4. Its fund and group tables are tuples. The row schema is data. Department
spellings are not in it (change 11):

```toml
# datadesk/data/rows/qcmr_positions.toml (an excerpt)
table = "qcmr_positions"
key_part = "dept"                 # an entity row with no key has the key dept=<entity>
root = "line=total_all_funds"     # every department hangs under the grand total (change 2)
drop = ['^\(\d+\)\s', '^NOTE:']  # the footnotes and the notice under the first grid page's rows

[[row]]
kind = "subtotal"
entity = "phl_dept_police"
forms = ["{name} - Total"]        # QPOS-Q37; "Police" itself lives in the registry

[[row]]
key = "breakdown=civilian|dept=phl_dept_police"
kind = "breakdown"
parent = "dept=phl_dept_police"   # no within: the row sits within its parent
labels = ["Civilian"]

[[row]]
key = "group=streets_with_sanitation"   # a group's key is not its entity id
entity = "phl_group_streets_sanitation"
since = "2017-07-01"
until = "2025-06-30"

[[row]]
entity = "phl_dept_streets"       # no kind: an item
periods = [
  ["", "2017-06-30"],
  ["2025-07-01", ""],
]

[[row]]
key = "line=total_all_funds"
kind = "total"
labels = ["TOTAL ALL FUNDS"]
```

A row says four things the short way, and the long way still loads to the same `RowSource`. A
row with `entity` and no `key` takes the key `RowKey.of(**{key_part: entity})`, of one part, so
its file names `key_part`. A key the row writes wins, as each group row's does. A row with no
`kind` is an `item`. A breakdown row with a `parent` and no `within` sits within its parent.
Any other row with a `parent` and no `within` matches where it prints, since a line of the
cash grids prints above the subtotal it adds into (step 8, S8-D). `since` and
`until` give one span, and either one left out leaves that end open. A row of two or more spans
keeps `periods`, where `""` is an open end, as City Representative does. `since` or `until`
beside `periods` is refused, and so is `""` as either one.

A row of the table's own labels may also hold `[[row.edition_labels]]`, each a `label` and the
`editions` it holds in, by sha. The label joins the row's labels in those files alone, as an
`[[alias]]` with `editions` does for an entity (section 7.2). It is how an OCR spelling of a
table line binds, never as a label of every edition (ENT-Q06, QCASH-Q25, WAGE-Q43). An edition
label that names no file is refused, and a row that names an entity holds none, since the
registry spells it. Table O-3 binds `Early Childhood, Youth & Women's Hith.` this way in the 20
scans whose words print it, where the page prints `Hlth.` (step 8, S8-H).

The file holds the rows of the 79 editions, FY2007 Q3 to FY2027 Q1: the 28 scans and the 51
text editions. A row that every one of them prints has no periods. Another row's period starts
on the first day of the first quarter that prints it and ends on the last day of the last
quarter that prints it. Its start stays open when FY2007 Q3 prints it, and its end when FY2027
Q1 does. Civic Center and Tax Reform Commission print in FY2007 alone, and the Board of Ethics
from FY2008 Q1 (QPOS-Q40). `Streets` is the department in FY2007 to FY2013, and
`Streets - Transportation` is the same department in FY2014 to FY2017 (decision 33).
`Streets - Sanitation` prints through FY2017 Q4, a department of its own, and `Streets` labels the
group Streets with Sanitation from FY2018 Q1 (QPOS-Q12). The six editions of FY2007 Q3 to FY2008 Q4
print `City Rep. / Commerce`, a group row that FY2009 Q1 splits into City Representative and
Commerce (QPOS-Q13). Fairmount Park and Recreation print through FY2010 Q4, and Parks and Recreation
from FY2011 Q1, beside a Fairmount Park row through FY2011 Q4.

```toml
# datadesk/data/registry/aliases/qcmr_positions.toml (an excerpt)
[[alias]]
entity = "phl_group_streets_sanitation"
label = "Streets"                           # P-1 only (QPOS-Q12, ENT-Q02); the group has no name
tables = ["qcmr_positions"]
first_fy = 2018
last_fy = 2025

[[alias]]
entity = "phl_dept_fleet_management"
label = "Fleet Management"                  # prints in FY2022 Q1 alone, and Fleet Services is
tables = ["qcmr_positions"]                 # the department's name for all of FY2022
editions = ["<sha of FY2022 Q1>"]
```

Step 7 adds the OCR aliases of the scans, each bound to its files, such as `Sherlff` for Sheriff
in FY2008 Q1 (QPOS-Q09). A crop of each shows the page's own spelling.

What the module shows:

- The run is the pages whose band prints `TABLE P-1` in capitals, as whole words. Pages of
  FY2015 Q1 to FY2017 Q3 that are not the table print `Table P-1` in their band, and a band of
  `TABLE P-10` names another table (`docs/plans/step-07.md`, fact 9, F067).
- Each grid page's title must print `PERIOD ENDING` with the edition's period end, and its two
  `FISCAL YEAR` headings must be the year before the edition's and then its own. Another date
  is BLOCK `period_mismatch` and another year BLOCK `heading_mismatch`, on that page. A page
  that prints no date or no heading gives no finding of its own, since the cover confirmed the
  period at fetch. A file whose index line holds no printed period, as a scan's, is BLOCK
  `period_unconfirmed` when no grid page prints a date. All 100 grid pages of the 50 text
  editions print both.
- Columns bind by caption. A lost column on a scan is a binding finding, never a shifted role.
  The three fund captions repeat in each group, so each binds only inside the rule band whose
  caption prints its group. On a page bound by caption, two groups that trade places give
  `columns_out_of_order`. On all 100 grid pages of FY2014 Q3 to FY2026 Q4 the ten columns bind
  so (QPOS-Q02).
- The `prefix` rule takes "23" and "I" off a line before lanes are found. A column of OCR
  prefixes cannot form a lane (R3, QPOS-Q08). On every grid page of FY2014 Q3 to FY2023 Q3 it
  takes the digits of the sideways page number off the rows they join (QPOS-Q10). On the four
  grid pages of FY2014 Q3 and Q4, one of the two digits prints on a line of its own, which is
  furniture.
- The body starts at the first line that opens with a schema label or ends with a count for
  each column. Its drop patterns are the schema's `drop`, `^\(\d+\)\s` and `^NOTE:`, so the
  footnotes and the notice under the first grid page's rows are furniture, and so is a line
  of line number words alone, such as the page number at the foot.
- Civilian and Uniform match only inside their parent's block. Indentation is never read
  (QPOS-Q07).
- `all_funds_total` is a children sum under the schema root. The engine never counts a total
  among its own parts, and Civilian is Police's child, so nothing is counted twice (R1, R2).
- The FY2010 blank variance cells lex to `Blank`. `variance` then reports `MISSING_OPERAND`,
  which never blocks (QPOS-Q21, Q22).
- The old repo's seven acknowledgment records become six acknowledgments, one for each of six
  editions. They key on `all_funds_total` and the `fund_split_*` check of the same total cell,
  with the row key `line=total_all_funds` and the column name, since one wrong cell fails each
  check that reads it. Their pages are whole-report pages (QPOS-Q31 is gone). In FY2008 Q2,
  TOTAL ALL FUNDS' -9 names two failures, and the District Attorney's +100 and TOTAL ALL FUNDS'
  +10 name none, since two corrected readings, 535 and 27,652, make those sums hold (decisions
  35 and 42).

### 5.2 Supplemental revenues (the hardest supplemental table)

`supplemental_revenues` has the deepest hierarchy, statements of up to nine pages, the offset
Sub-Total label and 21 of the family's 26 acknowledgments (SUPOP section 11). It is an open
table, so it uses a grammar. S12-C built it on the 14 statements of FY2010, and S12-D reads the
284 of the other 22 reports with the same grammar.

```python
# datadesk/core/tables/supp_revenues.py
TABLE = "supplemental_revenues"
SCHEDULES = r"I-(?:D-2|[E-Z]-1)"          # I-D-1 is another table, the revenues by major source
COLUMNS: tuple[ColumnSpec, ...]           # original, final, actual, percent, prior_actual, increase
    # the five of money are SPARSE, a dash zero. The percent is SPARSE, a dash no value. Each takes
    # the decimals it prints, since five amounts are in whole dollars (SUPOP-Q85)
ERAS = (Era("net_revenue", ("Original", "Budget", "Actual", "Collected", "(Decrease)"), ...),
        Era("net_revenue_unnamed_budgets", (the same but "Original"), ..., excludes=("Original",)))
GRAMMAR = RowGrammar(TABLE, ("category", "tax_group", "tax", "department", "source_group",
                             "source"), _RULES, drop=("Department:", "Fund Source:"))
TOTAL = RowKey.of(line="total_net_revenue")


def measures(era: Era, scope: Scope) -> MeasureSet: ...
    # original: an adopted budget; final: a revised one; actual; percent: actual over final;
    # prior_actual: the actual of the year before; increase: the change of the two, dated at the
    # later (decision 28). Each is a flow of a fiscal year, in dollars but for the percent
def checks_for(era: str, period: Period) -> CheckSet: ...
    # sections_add_up: ChildrenSum of each subtotal and total, in the five columns of money, EXACT
    # increase_is_actual_less_prior: RowDifference, EXACT
    # percent_collected: Ratio at WARN, never checked before (SUPOP section 6). Its zero_bases are
    # the original and the final budget (decisions 73 and 74)
def parse(doc: Document, ctx: ParseContext) -> ParseResult: ...
    # one table for each statement, and Failed when one of them cannot be read. A statement that
    # prints no grand total is BLOCK no_grand_total, since a page whose schedule is not read is in no
    # statement (S12-D). The gate drops it for one that the file's record names (section 18.3)
```

The family helper does the work that is the same for the six operating tables:

```python
# datadesk/core/tables/supp_common.py (signatures)
@dataclass(frozen=True, slots=True)
class Statement:
    table: str
    ctx: ParseContext
    schedule: str                  # in no key, since its letters move between editions (SUPOP-Q09)
    banner: Label | None           # the fund's name without the word "Fund"
    pages: tuple[PageLines, ...]

    def finding(self, code: str, message: str, page: int,
                severity: Severity = Severity.BLOCK) -> Finding: ...


def split_statements(doc: Document, ctx: ParseContext, table: str, schedules: str
                     ) -> tuple[tuple[Statement, ...], tuple[Finding, ...], frozenset[str]]: ...
    # the first schedule that a page prints names its table, whatever its title says (SUPOP-Q47),
    # so a page of another schedule is in no statement. Pages that follow one another and print one
    # schedule and one fund are one Statement. DROP_LINE notes are applied here, and their ids come
    # back. Statements that share a page of FY2003 to FY2007 are split at their titles (SUPOP-Q03).
    # WARN repeated_page for a page that prints the page before it again, which is read
    # once (SUPOP-Q49)
def statement_id(statement: Statement) -> TableId | Finding: ...
    # the fund, through the registry; BLOCK unknown_fund
def statement_body(statement: Statement, last_caption: str, last_row: str, drop: tuple[str, ...]
                   ) -> BodyRule: ...
    # the lines from a page's first captions to the statement's grand total (SUPOP-Q91)
def statement_lanes(body: Sequence[Line], columns: int) -> tuple[Lane, ...]: ...
    # lanes_from_values, or lanes_from_extents where only that gives a lane to each column, since a
    # dash can end left of its amounts (SUPOP-Q81). Where neither does, each lane too narrow for an
    # amount is joined to the lane on its left. The first lane starts right of each label
def year_findings(statement: Statement, page: CutPage
                  ) -> tuple[tuple[Finding, ...], frozenset[str]]: ...
    # BLOCK heading_mismatch for a line over an activity statement whose year is not the report's,
    # and for a page that prints none. A HEADER_MISPRINT note excuses one (SUPOP-Q78)
@dataclass(frozen=True, slots=True)
class StatementLayout:             # S12-E: how the pages of one table's statements are cut
    eras: tuple[Era, ...]
    years: Callable[[Statement, CutPage], tuple[tuple[Finding, ...], frozenset[str]]]
    lanes: Callable[[Sequence[Line], int], tuple[Lane, ...]] = statement_lanes
    uncaptioned: Uncaptioned = Uncaptioned.STOP
def cut_statement(statement: Statement, layout: StatementLayout, body: BodyRule
                  ) -> CutStatement | Finding: ...
    # Each caption is every word that its column prints under "(Amounts in USD)", and no word of
    # another's (SUPOP-Q57). Words less than half their height apart go together to the lane that
    # holds most of them, where bind_columns gives each word alone to one. BLOCK heading_mismatch
    # for a page that does not print that line
@dataclass(frozen=True, slots=True)
class ReadStatement:               # what a table module read from the cut
    rows: Sequence[KeyedRow]
    raws: Sequence[RawRow]
    findings: Sequence[Finding]
    total: RowKey
def statement_table(statement: Statement, table: TableId, cut: CutStatement, read: ReadStatement
                    ) -> Parsed | Failed: ...
@dataclass(frozen=True, slots=True)
class StatementTable:              # a table whose every instance is one statement of a report
    name: str
    schedules: str
    read: Callable[[Statement], Parsed | Failed]
def read_statements(doc: Document, ctx: ParseContext, table: StatementTable) -> ParseResult: ...
def named_rows(rows: Sequence[KeyedRow], statement: Statement, kind: EntityKind,
               read: Callable[[KeyedRow], Label]) -> tuple[tuple[KeyedRow, ...],
                                                           tuple[Finding, ...]]: ...
    # the entity that each row's label names in place of its `label`; BLOCK unknown_<kind>
def caption_findings(statement: Statement, page: int, binding: Binding, years_back: Mapping[str, int]
                     ) -> tuple[tuple[Finding, ...], frozenset[str]]: ...
    # BLOCK heading_mismatch for a caption whose year is not the column's. A HEADER_MISPRINT note
    # gives the words it should print (SUPOP-Q73), and the ids of the notes used come back
def statement_lines(raws: Sequence[RawRow], statement: Statement, category: str
                    ) -> tuple[tuple[RawRow, ...], tuple[Finding, ...]]: ...
    # a label that wraps is one row, WARN joined_label (SUPOP-Q52). A category that is printed
    # again opens nothing, WARN continued_heading (SUPOP-Q20). A lone dash beside a heading is left
    # out, WARN stray_word (SUPOP-Q56, Q96). Of two labels drawn over one another the last stands,
    # WARN hidden_label (SUPOP-Q84). Where a page prints labels one line over their values, each
    # label from the one with no value on goes one line down, WARN lowered_label (SUPOP-Q18)
def listed_as(table: Table, cut: CutPages) -> str: ...
    # a statement as an ExpectedTables record lists it, "I-D-2 phl_fund_general": the schedule over
    # its first page, which the cut holds and the table does not, and its fund


# datadesk/core/tables/common.py (BH-C: the first table to use it is no supplemental one)
def dedupe_overprint(page: Page) -> Page: ...           # removes words, never creates them (5.3)
def link_departments(rows: Sequence[KeyedRow], ctx: ParseContext, slot: str,
                     table: str) -> tuple[tuple[KeyedRow, ...], tuple[Finding, ...]]: ...
    # resolves each distinct slot value once, as the label of the row that opened it, as a
    # DEPARTMENT in (table, fiscal year, file); Unknown -> WARN unknown_department; Ambiguous ->
    # BLOCK ambiguous_department. A resolved value's rows take the id in place of the value, in
    # key and parent, and the id as entity, so a respelled heading keeps its keys (section 7.1).
    # A value that resolves to an id an earlier value took is BLOCK duplicate_row, and its rows
    # are dropped, as read_grammar drops a repeated key
def link_sections(rows: Sequence[KeyedRow], slot: str, scope: LookupScope,
                  find: Callable[[Label], Resolution]
                  ) -> tuple[tuple[KeyedRow, ...], tuple[Finding, ...]]: ...
    # what link_departments does with any lookup, as a fund's where a fund owns the rows
def with_rows(cut: CutPages, rows: Sequence[KeyedRow]) -> CutPages: ...
    # the cut with each row as it was joined, whose lines lane_box reads for a blank cell
    # (collections_common until S12-D)
class AnnualTable:                 # step 10, S10-C: BIRT and sales
    name: str
    part: str                      # the instance part of a page's year, "tax_year" or "fiscal_year"
    eras: tuple[Era, ...]
    stop: Callable[[Line], bool]
    years_on: Callable[[PageLines], tuple[int, ...]]     # the years a page names, later first
    fits: Callable[[CutPages, tuple[int, ...]], bool]    # whether the columns are of those years
    unprinted: frozenset[tuple[RowKey, str]] = frozenset()        # as blank_cells takes them
    lanes: Callable[[Sequence[Line]], tuple[Lane, ...]] = lanes_from_values
def lanes_from_labels(body: Sequence[Line], lanes: Sequence[Lane]) -> tuple[Lane, ...]: ...
    # the lanes, the first from where the widest label ends. The "#" of "# Entities" ends 41 points
    # left of the counts in the sales reports of FY2012 to FY2014, so no lane of the counts' width
    # holds it. No word of a body line stands between the two edges, so none changes its place.
    # read_annual, residency and the supplemental revenues use it
def read_annual(annual: AnnualTable, doc: Document, ctx: ParseContext) -> ParseResult: ...
    # one table from each page, its instance the first year the page names. The pages must name
    # each year of the title once: a page of no year, and a missing, repeated or other year, is
    # Failed with a BLOCK page_years. Columns of other years are a BLOCK heading_mismatch
```

What the module shows:

- **The schedule and the columns say what table a statement is.** Four statements of the held
  reports print another statement's title over their schedule (SUPOP-Q47), so no title is read.
- **Two eras, one layout.** FY2010 page 82 prints neither "Original" nor "Final" over its two
  budgets (SUPOP-Q53). Only there do they bind in print order. One era whose two words are optional
  reads every page too, but it publishes each caption without the word.
- **A key holds each heading that stands open**: `category`, then `tax_group` and `tax`, or
  `department`, `source_group` and `source`, then `label`. A department's only line, as on FY2010
  page 51, is keyed `category` and `department`. A category and a department are ids, so "Taxes:"
  and "Tax Revenues:" are one category.
- **Parents come from `closes`.** Sources hang under their Sub-Total, Sub-Totals under the category
  total, and category totals under the grand total through `AllSlots` (change 2). A row of a category
  that prints no total hangs under the grand total. One `ChildrenSum` checks every level.
- **A category can hold a source with no department, or an amount of its own.** The PICA lines, the
  transfers of the Water Residual fund and "Federal" of FY2011 page 52 are keyed `category` and
  `label` (SUPOP-Q87), and "Rev from Other Funds" of two pages `category` alone (SUPOP-Q88). The
  Grants Revenue fund of FY2003 to FY2007 prints no category, and its rows are keyed `department`
  (SUPOP-Q92).
- **A Sub-Total names its department where the heading does not.** FY2018 and FY2019 page 21 print no
  "Public Health:" (SUPOP-Q90), WARN `unprinted_heading`. Page 20 of FY2018 to FY2022 prints
  "Mayor's Office:" over the sources of "Managing Director Sub-Total", and the sum and the reports of
  FY2017 and FY2023 give them to the Managing Director (SUPOP-Q93), WARN `misprinted_heading`. The
  heading gives way only when the Sub-Total's name is a department of the registry and shares no word
  with it. A Sub-Total with no line over it since the last total or banner blocks,
  `sub_total_without_sources`.
- **A statement with no grand total blocks.** FY2019 page 62 prints none (SUPOP-Q83).
- **A total with no label is told by the row after it** (SUPOP-Q55). Over another department it is
  its department's, and over another category or the grand total it is its category's.
- **No bold rule.** The bold lines of FY2010 Water are its banner and its three category headings,
  which hold no value and stand above their rows (SUPOP-Q21), so the one grammar reads it. Each of
  its sections adds up in four columns. Two printed increases miss by 1,427.00, and three checks
  fail on them.
- **Ten printed increases of FY2010 miss a sum**, eight of the General Fund and two of Water. Twelve
  checks fail on them, and four acknowledgments cover the twelve, one for each cause. In the other
  22 reports 336 checks fail. 162 of them block, and 65 acknowledgments cover those (S12-D). The
  other 174 are printed percents, and they warn. FY2012 needs no acknowledgment, and its page 76
  warns, since nothing was collected there and every percent is a dash (SUPOP-Q94).
- **A name that the registry lacks blocks.** A department is a part of its rows' keys here, and a
  key made of a spelling would start a new series at the next one.
- A Sub-Total printed as a dash under valued sources needs a `[[dash_rule]]` of no value, and is
  then `MISSING_TOTAL`, a failure that needs an acknowledgment (SUPOP-Q24, Q28). FY2010's revenue
  has none.
- `percent_collected` starts at WARN. It becomes BLOCK only after a `suggest` run shows it holds
  over the corpus (change 16). No row of FY2010 fails it, and 174 of the other 22 reports
  do. `docs/evidence/step-12/percents.tsv` has a line for each (SUPOP-Q100).

**The five other operating tables** (S12-E) are 667 statements that the same helpers read.
`supp_columns.py` holds the columns, the measures and the checks that a revenue table shares with
the other two, and an activity table with the other two.

```python
# datadesk/core/tables/supp_columns.py (signatures)
def revenue_columns(budgets: tuple[str, str], collected: str, pieces: Pieces = Pieces.REFUSE
                    ) -> tuple[ColumnSpec, ...]: ...
def revenue_checks(table: str) -> CheckSet: ...
def activity_eras(pieces: Pieces = Pieces.REFUSE) -> tuple[Era, ...]: ...    # five, six, seven, nine
def activity_checks(table: str, era: str) -> CheckSet: ...
    # sections_add_up in each money column that the era prints;
    # obligations_are_encumbrances_and_expenditures; unencumbered_is_final_less_obligations;
    # percent_obligated at WARN (SUPOP-Q118). `nine` adds expenditures_are_famis_and_adjustments
```

- **A summary joins the pieces of a split number** (`Pieces.JOIN`, SUPOP-Q80). FY2025 page 11 splits
  six and FY2020 page 12 one. No other table of the family joins any.
- **"Total General Fund" has the key of "General"**, `fund=phl_fund_general`, which is the fund's line
  in every other report. FY2020 page 11 alone prints "General" and "Budget Stabilization Reserve" under
  it, and their keys add `fund_group=general_fund`.
- **An agency's key holds its unit.** `unit` is one of 20 parts of the Director of Finance and of the
  Mayor's Office, told by its words, since the indents differ from report to report (SUPOP-Q112).
  A class under "100 Personal Services:" or "700 Debt Service:" is a class of its own, so its key
  holds no `class_group`.
- **A total with no label closes what stands open**: the office first, then its agency. Most print
  none, and some "x" or "Department Total" (SUPOP-Q108). Where one total stands under an agency with
  one office it is the agency's, and where a fund of one agency prints one total it is the fund's.
- **A name that no page prints is taken from the pages beside it, with a WARN.** The Grants Revenue
  and Wage Tax Reduction funds print no heading over "Office of Director of Finance:", which is a unit
  in every report (SUPOP-Q110). The HealthChoices and Water Residual funds print their one agency in
  some reports only (SUPOP-Q07).
- **An agency that one statement prints twice is numbered** with `Occurrences("agency")` (SUPOP-Q114).
  It is "Zoning Code Commission" of FY2010 page 32 and "Health" of FY2009 page 78. Where each class
  of the second block is a 700 class, its rows take `class_group=700 debt service` and neither block
  has a number. That is "Director of Finance" of the Aviation fund in FY2015 to FY2017.
- **A class that prints no label has the key `line=unlabeled`** (FY2021 page 56, SUPOP-Q105).
- **56 checks of the five tables block**, in 11 reports, and 18 acknowledgments cover them, one for each
  cause in a report (SUPOP-Q27 to Q29, Q109, Q113 and Q119). FY2012 stays blocked. Every percent of
  its pages 77 and 78 is a dash where nothing was spent, and `percent_obligated` names no `zero_bases`
  (SUPOP-Q94).
- **Three lines that print no amounts of their own are left out, with a WARN**: a dash beside a
  heading, a dash beside an amount, and a line of dashes with no label (SUPOP-Q107). A dash after an
  amount is the next column's where that column prints nothing else.

### 5.3 Monthly City collections

Closed schema with blocks, optional columns, a June close era, caption-year checks, overprint
and stacked labels, and era-dependent checks. One function reads this statement and the School
District's (step 9, S9-E). The blocks below leave out the imports, the row keys, which the names
say, and the docstrings.

```python
# datadesk/core/tables/collections_common.py
def read_statement(table: str, eras: tuple[Era, ...], doc: Document,
                   ctx: ParseContext) -> ParseResult:
    schema = ctx.schema(table)
    pages: list[PageLines] = []
    used: set[str] = set()
    for page in doc.pages:
        cleaned = split_welds(dedupe_overprint(page))                          # MCITY-Q18, Q62
        lines, dropped = drop_noted_lines(group_lines(cleaned), ctx.notes, page.number)
        pages.append(PageLines(page.number, page.source.kind, lines))
        used |= dropped
    layout = Layout(table, eras, BodyRule(opens_known_row(schema), None, schema.drop),
                    lanes=lanes_from_extents, uncaptioned=Uncaptioned.CONTINUE)    # MCITY-Q60, Q61
    cut = cut_pages(layout, pages, ctx.period.end)
    if isinstance(cut, Finding):
        return Failed((cut,))
    cut = whole_captions(cut)                                                       # MCITY-Q12
    findings = list(cut.findings)
    for page in cut.pages:
        years, excused = caption_year_findings(page.binding, page.header, ctx.period, ctx.notes)
        findings += years
        used |= excused
    raws = lift_label_words(cut.raws)
    if STACKED_LABELS.holds(ctx.period.end):
        raws = attach_stacked_labels(raws)
    raws = join_displaced_cells(raws)                                              # MCITY-Q63
    matched = match_rows(raws, schema)
    joined = with_rows(cut, matched.rows)       # the rows as joined, whose lines lane_box reads
    built = assemble(TableId(table), joined, matched.rows, ctx.cell_records)
    findings += (*orphan_findings(raws), *stray_findings(raws), *matched.findings, *built.findings)
    if built.table is None:
        return Failed(tuple(sorted(findings)))
    blanks, noted = blank_cells(built.table, ctx.notes)
    return Parsed((built.table,), (joined,), tuple(sorted((*findings, *blanks))),
                  built.used | used | noted)
```

```python
# datadesk/core/tables/collections_city.py
"""The City's monthly collections: one statement of the General Fund and the dedicated funds."""

TABLE = "collections_city"
PARKING_MOVED = date(2023, 7, 31)                               # MCITY-Q27
_PARKING_YEAR_BEFORE = Period(date(2023, 7, 1), date(2024, 6, 30))
_YEAR = r"20\d\d|2,0\d\d"
_OPT = Presence.OPTIONAL


def _money(name: str, caption: str, presence: Presence = Presence.REQUIRED) -> ColumnSpec:
    return ColumnSpec(name, caption, ValueKind.MONEY, NumberFormat(decimals=None),
                      presence=presence, density=Density.SPARSE)


_LEAD = (                       # each pattern is matched on the first line of its caption (F042)
    _money("prior_year_final", r"20\d\d (TO )?(JUNE, ?)?20\d\d|TO (JUNE, ?)?20\d\d", _OPT),
    _money("budget", r"FY ?20\d\d (Original |Adopted )?([\d/]+ )?Budget"
                     r"|FY ?20\d\d ([\d/]+ )?(ORIGINAL |ADOPTED )?([\d/]+ )?(2015|2016)?BUDGET",
           _OPT),
    _money("current_estimate", r"CURRENT\s+ESTIMATES", _OPT),
    _money("revised_budget", r"Revised Budget|REVISED BUDGET", _OPT),
    _money("month", _YEAR), _money("month_prior", _YEAR))
_CLOSE = (_money("fytd_pre_accrual", _YEAR), _money("fytd_prior_pre_accrual", _YEAR),
          _money("net_accrual", r"NET ACCRUALS"), _money("net_accrual_prior", r"ACCRUALS"))
_TAIL = (_money("fytd", _YEAR), _money("fytd_prior", _YEAR),
         _money("increase", r"INCREASE( \(DECREASE\))?(?!.*20\d\d)"),
         _money("remaining", r"TO MEET( \(DECREASE\))? (BUDGET|CURRENT) ESTIMATES?"),
         ColumnSpec("pct", r"ESTIM COLL\.?", ValueKind.PERCENT,
                    NumberFormat(decimals=None, percent=PercentSign.OPTIONAL),
                    density=Density.SPARSE))
ERAS = (Era("ordinary", ("NECESSARY",), (*_LEAD, *_TAIL), (date(2014, 7, 31), None),
            excludes=("NET ACCRUALS",)),
        Era("june_close", ("NECESSARY", "NET ACCRUALS"), (*_LEAD, *_CLOSE, *_TAIL),
            (date(2020, 6, 30), None)))
measures = money_measures


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    return read_statement(TABLE, ERAS, doc, ctx)


_AT_TOTALS_ALONE = ("prior_year_final", "budget", "current_estimate", "revised_budget")
_PICA = (Plus(Keys(_totals("pica"))),)          # the totals of its wage, earnings and net profits


def checks_for(era: str, period: Period) -> CheckSet:
    (columns,) = (each.columns for each in ERAS if each.name == era)
    summed = tuple(column.name for column in columns
                   if column.kind is ValueKind.MONEY and column.name != "remaining")
    added = tuple(column for column in summed
                  if column != "increase" or not _PARKING_YEAR_BEFORE.holds(period.end))
    na_excluded = _GENERAL_FUND_PARKING if period.end >= PARKING_MOVED else ()
    budget = FirstPresent(budget_columns(period.end))
    checks = (
        declare(TABLE, tolerance=PerOperand(Decimal(1)))
        .add(ChildrenSum("parts_add_to_totals", Kinds((RowKind.SUBTOTAL, RowKind.TOTAL)), added,
                         na_excluded, total_alone=_AT_TOTALS_ALONE))
        .add(ColumnSum("less_pica_restates_pica", _LESS_PICA_OF_GROSS, _PICA, summed))
        .add(ColumnSum("general_fund_less_pica_restates_pica", _LESS_PICA, _PICA, summed))
        .add(ColumnSum("city_net_is_gross_less_pica", _NET,
                       (Plus(Keys((_GROSS,))), Minus(Keys((_LESS_PICA_OF_GROSS,)))), summed))
        .add(ColumnSum("lines_add_to_general_fund_and_pica", _GFP,
                       (PlusLines(Keys(_GFP_BLOCKS)),), added, na_excluded))
        .add(ColumnSum("general_fund_is_gfp_less_pica", _TGF,
                       (Plus(Keys((_GFP,))), Minus(Keys((_LESS_PICA,)))), summed))
        .add(RowDifference("fytd_increase", "fytd", "fytd_prior", "increase"))
        .add(RowDifference("remaining_budget", budget, "fytd", "remaining",
                           Except(AllRows(), _DEDICATED_PARKING), severity=Severity.WARN))
        .add(Ratio("percent_collected", "fytd", budget, "pct", severity=Severity.WARN))
    )
    if period.end >= PARKING_MOVED:                                                # MCITY-Q26
        checks = checks.add(RowDifference("remaining_parking", budget, "fytd", "remaining",
                                          Keys(_DEDICATED_PARKING)))
    if period.end.month == 7:
        checks = checks.add(RowSum("july_month_is_fytd", "fytd", ("month",)))
    if era == "june_close":
        checks = (checks
                  .add(RowSum("accruals", "fytd", ("fytd_pre_accrual", "net_accrual")))
                  .add(RowSum("accruals_prior", "fytd_prior",
                              ("fytd_prior_pre_accrual", "net_accrual_prior"))))
    return checks
```

What the module shows (step 9, S9-D, from a run over the 143 saved reports):

- Eras are chosen by captions. `excludes` keeps the ordinary era from claiming a close page. The
  optional columns bind only when their caption is printed (MCITY-Q14, Q15). The June closes
  that print accruals print each pair of years together: the two years to date in cash, the two
  accruals, then the two years to date with them.
- Every column is `SPARSE`, since many lines print a budget alone or none, and a sum over the
  column finds a lost number. `prior_year_final` and the three budgets print at some totals and on
  none of their lines, so a total there may stand alone (`total_alone`, MCITY-Q32).
- The columns of years share one caption pattern and bind in printed order. `whole_captions` then
  reads each caption again, from the line that prints NECESSARY to the line of the years, and gives
  a heading over two columns of years to both (MCITY-Q12). `caption_year_findings` holds every page
  to it: a year to date prints FISCAL YEAR TO DATE and no other column does, so a page that turns
  the two headings round is BLOCK `heading_mismatch`. It also checks the printed years against the
  calendar basis before FY2022 and the fiscal basis after (MCITY-Q11).
- Stacked labels are joined only inside the 2014 window. Outside it, a heading followed by an
  amount-only line is an orphan finding (change 18), which `orphan_findings` gives.
- `dedupe_overprint` removes, and never creates, words. It drops three shapes on one line, each only
  where one word covers nine tenths of the other's box (step 9, S9-C). One is a twin with the same
  text without its commas, points and colons, as TAX under "TAX:" (S9-E, MSCH-Q25). Another is a
  piece of a word that is printed whole over it, as the "p" over "Taxpayer" (step 10, WAGE-Q43).
  The third is a label painted without spaces, whose letters equal those of the words it covers
  ("PICAWAGETAX" over "PICA", "WAGE", "TAX"), and no word is a piece of it. When such a label prints a mark that those words lack, it takes their spaces and
  they are dropped, so "ALLOTHERLOCALNON-TAXES" keeps its hyphen. No saved file prints an amount
  inside a label span, so none is looked for (MCITY-Q18).
- A label may print over the number columns or be one word with its number (MCITY-Q62, MSCH-Q40).
  `split_welds` cuts such a word, and `lift_label_words` gives the label each word of a cell that is
  neither a value word nor a lone comma, point, parenthesis or percent sign (MSCH-Q49), and each
  `*` that `cut_line` left stray.
- `join_displaced_cells` joins a line of amounts alone to the row just above or below it that prints
  a label and a value and prints nothing, or a dash, in each column where the line prints a number
  (MCITY-Q63, MSCH-Q41). The dash gives way: the totals under it add up with the number. A line that
  fits neither row or both stays alone, so it is an orphan finding. The rule has no distance limit.
- `opens_known_row` opens a page at its first line whose label is a row's, or the start of one. Page
  2 of April 2016 opens with a label cut at the width of its column (MCITY-Q21).
- The hotel fund and the beverage tax each have one key in every report, with a `[[row]]` for each
  form. The fund is `line=total_hotel_fund` under TOTAL TAX to January 2020, under HOTEL TAX alone
  from February 2020 to September 2024, and under TOTAL HOTEL FUND after (MCITY-Q28). The tax is
  `line=total|tax=beverage`, on one line to December 2017 and as the total of two lines after. In
  the two forms with one line the row keeps the kind of a line, since nothing adds into it.
- TOTAL GENERAL FUND AND PICA prints over no list of its parts, so
  `lines_add_to_general_fund_and_pica` holds it to every line above that adds into it. `PlusLines`
  takes the lines of a block, or its subtotal in a column that the lines leave blank.
- `budget_columns` gives the columns that `remaining` and `pct` read: the revised budget, else the
  estimate in a report of January to June, else the budget. The estimate is that of March, so one
  printed from July to December is of the year before, as August 2016 prints "March 2016". The first
  that the edition prints counts for each row. A printed but unusable revised cell does not fall
  back; the check reports `MISSING_OPERAND`.
- Remaining budget is BLOCK only on the Dedicated Parking row. On every other row it and percent
  collected start at WARN. `remaining` fails on 7 rows of the 143 reports, and `pct` on
  47 of August 2021 (MCITY-Q65).
- N/A parking cells leave the operands of the two sums only from July 2023 and only for the two
  General Fund keys. Everywhere else N/A is a missing operand. Through June 2024 those lines print
  N/A for the increase over a printed year before, so no list of parts makes the increase of a total
  above them. The two sums leave the column out there, and `fytd_increase` holds each increase.
- The 74 old records name 97 failures of these sums, among them the 96 cells of
  `docs/evidence/step-09/city-old-cells.tsv`.

**The School District's table** (step 9, S9-E). `collections_school.py` has the same interface and
its own columns, rows and checks, declared from its pages. Its counts are from a run over the 126
saved reports whose text layer is whole and whose file is the City's current one.

- It prints two increases, so the ordinary era has `month_increase`, dated by the month, beside
  `increase`, dated by the year to date. The close prints one increase, between the years to date.
- A tax is a heading over CURRENT YEAR and PRIOR YEARS to November 2015, and each line names its
  tax from December 2015. A line has one key in both forms, so the rows file holds two definitions
  of the key, each with its span.
- A column is dense but for five: `prior_year_final`, the two months and the two accruals. Pages
  print blanks there and nowhere else (MSCH-Q43).
- `years_add_to_tax_total` holds each tax's total in every dollar column.
  `lines_add_to_total_revenue` adds the four totals and the other lines, in each column but
  `remaining`. The miscellaneous line has no budget and prints N/A there, and TOTAL REVENUE takes
  its collections off all the same (MSCH-Q44). A line that prints a dash is left out of that sum
  (`PlusIfPrinted`, MSCH-Q24), or 417 of its 1,042 results would have a missing operand.
- The second Use and Occupancy total, with the settlements, says the first again. It has a check of
  its own and adds into nothing (MSCH-Q22).
- Every row check is BLOCK, `remaining_budget` and `percent_collected` too, since each holds on
  every row that prints its operands.
- June 2020 prints one line where the months beside it print two. The line has the key of the
  payment in lieu of taxes, and it holds the other line's 4,619 too (MSCH-Q23). From September 2020
  the one line has a key of its own, `line=pilot_and_miscellaneous_non_tax`.
- The 11 pages of `docs/plans/step-09.md`, fact 15, take their words from their text layer, as every
  other page does. It holds the digits that the pages draw, but prints an amount as several words,
  welds it to the percent beside it or paints a label twice (MSCH-Q49, MSCH-Q25). So each column
  of the table declares `Pieces.JOIN`, which the City's columns do not.
- `whole_captions` mends the words of a caption that the text layer cuts or welds. Six reports cut
  one of three words, `D ATE`, `INCREA SE` and `Fi nal`, and two weld a year to the next caption,
  as `2016BUDGET` (MSCH-Q49). The words are a closed list, so a cut that it lacks is published as
  the text layer has it, and one in FISCAL YEAR TO DATE is BLOCK `heading_mismatch`.
- One `DashRule` makes the month of the miscellaneous line zero in August 2026. The row prints a
  dash, (68,436) for the year before and an increase of 68,436 (MSCH-Q24).

### 5.4 Budget in Brief cross-table check

The relations are fixed by the book. The instances depend on which funds and schedules the book
prints. So the relation is code, and the instances come from table keys, never from values.

```python
# datadesk/core/tables/bib_cross.py
from collections.abc import Sequence
from itertools import product

from checkedtables.checks.dsl import EXACT, CellSel, CellsEqual, CheckSet, declare
from checkedtables.table import RowKey, RowKind, Table, TableId
from datadesk.core.tables.bib_common import FUND
from datadesk.core.vocab import ALL

MEASURES = ("actual", "original_budget", "current_estimate", "budget", "increase")
_SUMMARY, _SCHEDULE = "bib_fund_summary", "bib_revenue_schedule"
_TOTAL = RowKey.of(line="total")


def cross_checks(tables: Sequence[Table]) -> CheckSet:
    """Declare that each schedule feeds its fund's summary, and that the funds add up to all funds.

    Both are exact, in every column but the percent. ``schedule_feeds_summary`` leaves the
    summary's line less the schedule's total, and ``funds_sum_to_all_funds`` the line of all funds
    less the funds that print it. In FY2024 all funds and the General Fund print two advances lines
    and every other fund prints the second alone, whose key says so, so each of the two lines is
    held to its own funds (BIB-Q41).

    A schedule whose fund has no summary or no such line, a schedule with no total, and a fund's
    line that the summary of all funds lacks each name a cell that no table holds, which stops the
    gate.
    """
    checks = declare("bib_cross", tolerance=EXACT)
    schedules = [table.id for table in tables if table.id.name == _SCHEDULE]
    for schedule, column in product(schedules, MEASURES):
        line = CellSel(
            _summary(schedule.part(FUND)), RowKey.of(line=schedule.part("category")), column
        )
        total = CellSel(schedule, _TOTAL, column)
        checks = checks.add(CellsEqual("schedule_feeds_summary", (line,), (total,)))
    all_funds = _summary(ALL)
    funds = [table for table in tables if table.id.name == _SUMMARY and table.id != all_funds]
    lines = dict.fromkeys(
        row.key for fund in funds for row in fund.rows if row.kind is not RowKind.HEADING
    )
    for key, column in product(lines, MEASURES):
        parts = tuple(CellSel(fund.id, key, column) for fund in funds if fund.row(key) is not None)
        checks = checks.add(
            CellsEqual("funds_sum_to_all_funds", (CellSel(all_funds, key, column),), parts)
        )
    return checks


def _summary(fund: str) -> TableId:
    return TableId(_SUMMARY, ((FUND, fund),))
```

A schedule's grand total is found by its key, which the grammar's `AllSlots` rule gives. Design C
took the last TOTAL row by position (R2). The residual is the summary's line less the schedule's
total, and the line of all funds less the funds. The increase is compared too, since two pages
can print one budget and one estimate and two changes (FY2026 pages 17 and 23).

The checks are exact, since three of the 26 comparisons that differ miss by 5 or less (step 11,
S11-D). `cross_checks` returns no finding of its own. A schedule with no summary, no line or no
total names a cell that no table holds, which the kit blocks as `check_not_evaluated`, and so does
each line of a book with no statement of all funds. Two schedules of one fund and category parse as
one table, or stop as `several_runs`.

The row keys split the advances lines of FY2024 (BIB-Q41). There the statements of the General Fund
and of all funds print two, and the other 15 funds print one, which the row schema keys as the
second. So all funds' budget of 13,360 on the first is the General Fund's alone, and its 1,074,000
on the second is the 54,000 of the General Fund, the 1,000,000 of Grants Revenue and the 20,000 of
Community Development.

The entry of the fund summary names `cross_checks`, and that of the schedules `recap_checks`, the
sums within one schedule. `cross_checks_for` runs each on every table of the book. Table modules do
not import each other (section 12.5), so neither calls the other.

`cross_checks` reads keys and the set of printed tables. It never reads a value, and section
11.3 tests that. The eight `resolved_assertions.yml` records become acknowledgments on
`schedule_feeds_summary` and `funds_sum_to_all_funds`. They key on the summary's table instance,
row key and column, plus the document sha they never had (VAL-Q48).

### 5.5 The held-out case: QSMR CF-3 vendor payments, a list table

CF-3 prints an open list of vendors over $100,000 across 6 to 14 pages. Names are cut at about 30
characters and a vendor can repeat (QSMR-Q11). The 2016 layout prints a vendor number; the 2023
layout prints two vendors to a line (QSMR-Q10). This module uses the list-table rule of change 6
and no other kit change.

```python
# datadesk/core/tables/qsmr_vendor_payments.py
"""QSMR CF-3 Vendor Payments over $100,000: a list table (QSMR-Q10, Q11)."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from decimal import Decimal

from checkedtables.assemble import assemble
from checkedtables.checks.dsl import EXACT, CheckSet, ChildrenSum, Kinds, declare
from checkedtables.columns import ColumnSpec, Era, NumberFormat
from checkedtables.grammar import AllSlots, Occurrences, RowGrammar, RowRule, Values, read_grammar
from checkedtables.kinds import ValueKind
from checkedtables.lines import Line, PageLines, page_lines
from checkedtables.pages import BodyRule, find_runs, only_run
from checkedtables.pipeline import Layout, cut_pages
from checkedtables.refs import Box
from checkedtables.rows import RawRow, stray_findings
from checkedtables.table import Finding, RowKind, Severity, TableId
from checkedtables.words import Document, Word

from datadesk.core.context import Failed, ParseContext, Parsed, ParseResult
from datadesk.core.domain import Period
from datadesk.core.measures import Basis, MeasureSet, MeasureSpec, Scope, Stated
from datadesk.core.vocab import Kind, Window

TABLE = "qsmr_vendor_payments"
_AMOUNT = (ColumnSpec("amount", r"AMOUNT", ValueKind.MONEY, NumberFormat(decimals=0)),)
# Era boundary unknown: both read editions are inside these ranges. Narrow after the first run.
ERAS = (
    Era("one_up", signature=(r"VENDOR\s+(NO|NUMBER|#)", r"AMOUNT"), columns=_AMOUNT,
        expected=(date(2015, 7, 1), None)),
    Era("two_up", signature=(r"VENDOR", r"AMOUNT"), excludes=(r"VENDOR\s+(NO|NUMBER|#)",),
        columns=_AMOUNT, expected=(date(2015, 7, 1), None)),
)
_VENDOR_NO = r"C?\d{4,8}"          # 2016 vendor numbers become Label.line_no, never a lane
GRAMMAR = RowGrammar(
    TABLE, slots=(), drop=(r"Page\s+\d+",), repeats=Occurrences(block="root"),
    rules=(
        RowRule("grand_total", RowKind.TOTAL, r"(Grand\s+)?Total\b", values=Values.PRESENT,
                closes=AllSlots(), fixed=(("line", "total"),)),
        RowRule("subtotal", RowKind.SUBTOTAL, r"Sub\s*-?\s*Total\b", values=Values.PRESENT,
                closes=AllSlots(), fixed=(("line", "subtotal"),)),
        RowRule("other", RowKind.ITEM, r"(All\s+)?Other\s+Payments\b", values=Values.PRESENT,
                fixed=(("line", "other_payments"),)),
        RowRule("void", RowKind.MEMO, r".*\bVOID\b", key=("label",), fixed=(("status", "void"),)),
        RowRule("vendor", RowKind.ITEM, r".+", values=Values.PRESENT, key=("label",)),
    ),
)


def measures(era: Era, scope: Scope) -> MeasureSet:
    return MeasureSet((MeasureSpec("amount", Stated(Kind.ACTUAL, Window.FISCAL_YTD), unit="USD",
                                   scale=Decimal(1), basis=Basis.FLOW),))


def parse(doc: Document, ctx: ParseContext) -> ParseResult:
    pages = tuple(page_lines(p) for p in doc.pages)
    run = only_run(find_runs(pages, _is_cf3), doc.sha256, TABLE)
    if isinstance(run, Finding):
        return Failed((run,))
    halves = tuple(half for pl in run.take(pages) for half in _halves(pl))    # QSMR-Q10
    body = BodyRule(start=_ends_in_amount, stop=_is_grand_total, drop=GRAMMAR.drop,
                    prefix=_VENDOR_NO)
    cut = cut_pages(Layout(TABLE, ERAS, body), halves, ctx.period.end)
    if isinstance(cut, Finding):
        return Failed((cut,))
    raws = tuple(_void_to_label(r) for r in cut.raws)
    matched = read_grammar(raws, GRAMMAR)                      # repeated names get occurrences
    built = assemble(TableId(TABLE), cut, matched.rows, ctx.cell_records)
    findings = tuple(sorted((*cut.findings, *matched.findings, *built.findings,
                             *stray_findings(raws))))
    if built.table is None:
        return Failed(findings)
    return Parsed((built.table,), (cut,), findings, built.used)


def _is_cf3(band: str) -> bool:
    return "CF-3" in band.upper()


def _ends_in_amount(line: Line) -> bool:
    return bool(line.words) and line.words[-1].text.replace(",", "").replace("$", "").isdigit()


def _is_grand_total(line: Line) -> bool:
    return re.match(r"(GRAND\s+)?TOTAL\b", line.text, re.IGNORECASE) is not None


def _halves(pl: PageLines) -> tuple[PageLines, ...]:
    """2023 prints two vendors to a line. Cut just right of the first AMOUNT caption; the right
    half then reads like a one-vendor page, and the left half comes first in print order."""
    for line in pl.lines:
        amounts = [w for w in line.words if w.text.upper() == "AMOUNT"]
        if len(amounts) >= 2:
            gutter = amounts[0].box.x1 + 1.0
            return (_keep(pl, lambda w: w.box.x1 <= gutter), _keep(pl, lambda w: w.box.x0 > gutter))
    return (pl,)


def _keep(pl: PageLines, keep: Callable[[Word], bool]) -> PageLines:
    lines: list[Line] = []
    for line in pl.lines:
        words = tuple(w for w in line.words if keep(w))
        if words:
            lines.append(Line(line.page, words, Box.around(w.box for w in words)))
    return PageLines(pl.number, pl.source, tuple(lines))


def _void_to_label(raw: RawRow) -> RawRow:
    """A "VOID" word in the amount lane would lex as Unreadable and block every edition. It moves
    into the label, where the void rule makes the row a memo that no sum counts."""
    moved = tuple(w for _, ws in raw.cells for w in ws if w.text.upper() == "VOID")
    if not moved:
        return raw
    cells = tuple((name, tuple(w for w in ws if w.text.upper() != "VOID")) for name, ws in raw.cells)
    return replace(raw, label_words=(*raw.label_words, *moved), cells=cells)


def checks_for(era: str, period: Period) -> CheckSet:
    return (
        declare(TABLE, tolerance=EXACT)
        .add(ChildrenSum("subtotal_and_other_make_total", parents=Kinds((RowKind.TOTAL,)),
                         columns=("amount",)))                      # QSMR section 5
        .add(ChildrenSum("vendors_make_subtotal", parents=Kinds((RowKind.SUBTOTAL,)),
                         columns=("amount",), severity=Severity.WARN))   # inferred, not stated
    )
```

106 lines. What the module shows about the held-out test:

- A repeated truncated name gets `occurrence=1`, `occurrence=2` within the table. A name that
  prints once gets no occurrence part.
- No acknowledgment may target an occurrence-numbered key. `load_acks` refuses one and the
  gate lists it as `refused`. Failures here sit on the Subtotal and Total rows, whose keys are
  fixed, so nothing needs to.
- A re-parse of the same document may change the occurrence count of a name. The row diff then
  reports `key_changed`, and the release blocks until `--accept-diff` names the reviewed diff.
  Between editions a changed count is a WARN in `cross_edition_checks`, because vendor lists
  change every quarter.
- The two-up layout becomes two half pages before `cut_pages`. Each half binds one `amount`
  column, so no table carries an empty right-hand column.
- The 2016 vendor number is split off by `BodyRule.prefix` and published as `Label.line_no`.
  A 2023 name that starts with a 4 to 8 digit token would lose it to `line_no`. Its printed
  label still carries every word.
- Where VOID prints (name or amount) is not known. The rule handles both and is not verified.
- Kit changes made for the QSMR: the list-table rule and the "NA" token. Both went into the kit
  before the first QSMR parse. Everything in this module is `datadesk` code. Section 15 step 14
  is the test that the kit then stays unchanged for the remaining QSMR tables.

## 6. Format eras, editions and restatements

### 6.1 Where eras live

There are four kinds of era, and each lives in one place.

| Kind of era | Lives in | Chosen by | Cross-check |
|---|---|---|---|
| Column layout | `ERAS` tuple in the table module | printed captions: `signature` all present, `excludes` all absent | `expected` date range; a mismatch is a BLOCK finding, fixed by widening the range in code |
| Row set and labels | `periods`, or `since` and `until` for one span, `absent_editions` and a line's `edition_labels` in `datadesk/data/rows/<table>.toml`; entity spellings in the registry | the edition's period and sha, in `schema_for` | `match_rows` fails on unknown, missing and duplicate rows |
| Line repairs and style rules | a named `Period` or a (fiscal year, fund) constant in the table module | the edition's period | a repair outside its window does not run |
| Word source | `WordSourcePlan` records | the document sha and page | the City's sums, and the panel's reads of a scanned cell that needs a reading (section 16.6) |

A one-edition exception is an `EditionNote`, never a copied profile (WAGE-Q32 and MCITY-Q36 are
artifacts that cannot recur). An unused note is a blocking finding.

A repair that is tied to neither an era window nor an edition record does not exist (change 18):

| Repair or style rule | Window | Dossier |
|---|---|---|
| `attach_stacked_labels` (City) | `STACKED_LABELS`, 2014-07 to 2015-11 | MCITY-Q20 |
| `attach_stacked_labels` (School) | `STACKED_LABELS`, 2014-07 to 2015-11, confirmed on the saved files (S9-C) | MSCH-Q30 |
| Bold owner banners (BiB revenue schedules) | each page that holds a bold word; the pages of the FY2021 book, four of FY2022 and the FY2011 to FY2015 scans use the scan grammar | BIB-Q21, Q73 |
| `dedupe_overprint` | every City edition; it only removes overlapping duplicates, so it cannot change a clean page | MCITY-Q18 |
| Labels one line over their values (supplemental revenues) | every report; a label moves only when one with no value opens the run, and values with no label or a second half of a label close it: FY2006 and FY2007 page 19 and FY2017 page 17 | SUPOP-Q18 |
| One of two labels drawn in one place (supplemental revenues) | every report; the one drawn last, which the page shows, on pages 17, 19 and 20 of FY2020 and of FY2022 to FY2025 | SUPOP-Q84 |
| A word beside an owner's name (BiB revenue schedules) | `WORDS_BESIDE_OWNERS`, FY2027 | BIB-Q74 |
| The upper line of a wrapped source label (BiB revenue schedules) | every book, since each prints them; it joins only the three upper lines that `_UPPER_LINES` names in full | fact 13 of `docs/plans/step-11.md` |

Budget in Brief revenue schedules have two grammars. `bib_revenue_schedule.grammar_for(page)`
picks one from the words of a schedule page:

- A page with a bold word: owner banners are value-less bold lines (`Style.BOLD`); refining
  sub-banners are value-less lines that are not bold (`Style.NOT_BOLD`).
- Any other page: no style rule. `SCAN_SUB_BANNERS` is a closed regex list, "Federal:", "State:"
  and "Other Governments:". A value-less line on that list refines; any other value-less line is
  an owner banner. The scans of FY2011 to FY2015 (BIB-Q36) print no style, and neither do the
  FY2021 book and four pages of FY2022 (BIB-Q73).

On the 505 schedule pages of the text books with a bold word the two give the same rows. A
schedule with one page of no bold is read whole by the scan grammar.

A text-era grammar on a scan page yields `style_unavailable` and blocks. It can never match
nothing in silence (change 5, R1, R2).

Column eras per table, as they will be declared:

| Table | Eras (signature tokens) | Optional columns | Dossier |
|---|---|---|---|
| QCMR cash revenue grid | `legacy` ("Under" and "(Over)", FY2007 to FY2010), `middle` ("Accru" and "Revenues", excludes "Not Accrued" and "(Over)"; FY2014 Q3 to FY2016 Q4 among the text editions, which print the accrual's caption as "Accrued", "Net Accrual / Adjust." or "Accrued / Adjust."), `modern` ("Not Accrued", from FY2017 Q1) | none; an empty printed column binds Blank, and the accrual, estimate, voucher and encumbrance columns are `SPARSE` | QCASH-Q32, Q34, Q35 |
| QCMR cash expense grid | `with_mergers` ("Mergers" or "mergere", FY2007 to FY2010), `no_mergers` ("Vouchers" and "Obligations", excludes "Mergers" or "mergere") | none | QCASH-Q26, Q33 |
| QCMR cash page 2 | `fund_balances` (twelve month captions) | none | QCASH-Q38 |
| QCMR cash, the four lines under the expense grid | `monthly` ("July 31" and "June 30", excludes "Mergers" or "mergere"; twelve months), `with_year` ("July 31", "June 30" and "Mergers" or "mergere", FY2007 to FY2010; twelve months and Total), each read in the expense captions | none | QCASH-Q43 |
| QCMR O-2 | `nine` ("YEAR TO DATE" and "CURRENT PROJECTION"), `year_end` ("CURRENT PROJECTION", excludes "YEAR TO DATE"; six columns, printed in every Q4 from FY2011, while Q4 of FY2008 to FY2010 prints nine); captions accept "Original" or "Adopted", and the captions choose the form, never the quarter (step 8, fact 14). A column's caption is the words printed over its own values, and the two differences of the projection add the heading `CURRENT PROJECTION (OVER) UNDER`, printed once over both, as their group. `YEAR TO DATE`, `FULL YEAR` and `FISCAL YEAR` print over groups of columns and join no caption | none | QOBL section 2, Codex review |
| QCMR O-3 | `in_year` ("YEAR TO DATE" and "Departmental Projection"; eleven columns), `year_end` ("Departmental Projection", excludes "YEAR TO DATE"; eight columns, in every Q4 from FY2011); the captions choose the form, never the quarter (step 8, fact 19). Each form has a second era, `in_year_qualified` and `year_end_qualified`, whose signature adds "Original" or "Current" and whose target is `Original Target Budget` or `Current Target Budget`; the first two exclude those words (section 6.2). The three prior years share the caption `FY nn Year End Actual`, `FY nn Unaudited Actual` or `FY nn Actual`, bind left to right, and must print the three years before the edition's; the projection is `Year End Departmental Projection`. A column's caption is the words printed over its own values, and the projection's two differences add the heading `Departmental Projection (Over) Under`, printed once over both, as their group, as O-2's do. `YEAR TO DATE`, `FULL YEAR` and the fiscal year join no caption | none: all 50 text editions print the three prior years, so FY-3 and FY-2 wait for a scan that lacks one (S8-H) | QOBL-Q28, Q30, Q31 |
| QCMR P-1 | `p1_ten_columns`, from January 1, 2007. The two reports of 2006 print the General Fund alone, in the columns of Table O-3, and match no era | none | QPOS-Q01, Q39 |
| Collections, City and School | `ordinary`, `june_close` ("NET ACCRUALS") | final, budget, current estimate, revised | MCITY-Q14 to Q16, MSCH-Q09 to Q13 |
| Wage by industry | `nine` ("3-Yr Annualized"). The caption of each of the three growths starts with the heading over them, such as `12-Month Growth Rate (Jan - Jan)`, which the parser reads from the line that prints 3-Yr Annualized (step 10, S10-E) | none; the period kind comes from the title, and from the caption where the title names months alone | WAGE-Q19, Q23, Q24 |
| Wage residency, each of its two tables | `first` (10 columns on the summary and 16 on the detail), `rolling` (17 and 18). The 2023 file has no detail page, so it gives the summary alone | none | WAGE-Q52, Q54 |
| BIRT | `two_halves` (8 columns, or the 4 of the left half) | the four columns of the right half: a file of an odd count of years ends on a page of one half | BSALES-Q23, Q54 |
| Sales | `three` and `eleven` (growth captions) | none | BSALES-Q35 |
| RTT | `monthly_grid`, `monthly_comparison` (14), `quarter`, `fytd`, `fiscal_year`, `calendar_year`, each the one era of a table of its own, `rtt_monthly_grid` and so on, chosen by the title over a zone. A column's caption is the period printed over its pair and its own words | none: a grid prints no percents and each other form does | RTT-Q19, Q20 |
| BiB obligation history | `five`, `six` ("Prior Adopted"), `seven` ("Prior Increase") | none | BIB-Q32 |
| BiB fund summary | `ruled` (FY2009 and FY2010), `ruled_scan` (FY2011 to FY2015, whose columns list the dashes of a scan, section 8.3) and `ruled_with_blanks` (from FY2016, whose columns are `SPARSE`), told apart by the fiscal year over the budget column. `ruled_scan_with_no_change_year` reads page 69 of FY2015, which prints no year over its change, and two HEADER_MISPRINT notes date it (BIB-Q79). The schedule reference is a TEXT column that is not published, and LINE NO. is the row's prefix. A dash is zero | none: each text page prints six columns | BIB-Q26, Q29, Q30, Q50 |
| BiB revenue schedules | `ruled`, `ruled_scan`, `ruled_with_blanks` (FY2016 to FY2018) and `ruled_with_blanks_and_zeros` (from FY2019), told apart in the same way. A dash is no value to FY2018 and zero from FY2019 | none | BIB-Q26, Q30, Q50 |
| Supplemental revenues | `net_revenue`, and `net_revenue_unnamed_budgets` for a page that prints no "Original" | none | SUPOP-Q53 |
| Supplemental revenues by source and summary of net revenues | `by_source`, `summary_revenues` | none | SUPOP-Q09, Q80 |
| Supplemental activity, four eras for the three tables | `five` (the summary to FY2007, which excludes "Unencumbered"), `six` (excludes "Expenditures", the Grants Revenue agencies of FY2018), `seven` (excludes "FAMIS") and `nine` ("FAMIS", FY2021 pages 75 and 76) | none | SUPOP-Q15 (unsure), Q75 |
| Supplemental capital activity | `nine` and `ten` (leading numeric column) | none | SUPCAP-Q14 |
| QSMR CF-3 | `one_up`, `two_up` | none | QSMR-Q10 |

A month column of a cash era is the calendar month its caption names, whatever day February's
caption prints. Its cells are dated as section 2.2 dates them, at the month's last day, or the
last day of the month before for an opening balance, and the release keeps the printed caption
in `caption_printed` (step 8, S8-G). In the leap years FY2008 and FY2012 the scans print
"Feb 28" on both cash pages of FY2008 Q1 and Q2 and FY2012 Q1 to Q4, and on page 2 of FY2008
Q3 and Q4, whose page 1 prints "Feb 29". Each of those months ends February 29.

### 6.2 Three table rules the reviews found unwritten

QCMR cash page 2 (QCASH-Q38). Its caption is damaged or missing in some editions, so a header
band cannot find it. `qcmr_cash.find_balance_page(pages, run, doc_sha256)` takes the page right
after the page-1 run. It accepts that page only if it prints a General line with values, the
captions of the `fund_balances` era above that line, and a TOTAL FUND EQUITY line with values
below it. Otherwise it returns a BLOCK `balance_page_not_found` finding. The parse then matches
its rows to the page-2 schema, from General down to TOTAL FUND EQUITY. The title is never read,
and FY2023 Q1 and Q2 wrap it over two lines (step 8, S8-D).

QCMR O-3 blocks, notes and the citywide block (QOBL-Q12 to Q14, Q19, Q20). The three metric
labels repeat in every block, so no stateless rule ends the body or tells a note from a heading.
The O-3 module reads the body lines of the run, in page order, with each lone margin digit taken
off as a line prefix, before the cut (step 8, shape 5):

```python
# datadesk/core/tables/qcmr_personal_services.py
_Read = _Metric | _Row | _Plain    # a metric line | another valued line | the rest


def _notes(lines: Sequence[Line], names: Mapping[str, frozenset[str]]) -> tuple[Line, ...]:
    """The value-less lines since the last metric row wait. A metric line takes the longest run
    of them, counted up from the line above it, that names a section whose block that metric
    opens as its heading; every other waiting line is a note. Full-Time Positions opens every
    block but one that prints Class 100 Total alone. With no match above Full-Time Positions the
    line above stays a row, and match_rows gives its unknown_row. Lines still waiting at the end
    are notes."""


def block_schema(sections: RowSchema) -> RowSchema:
    """Each section of the rows file gives a HEADING row and a row of each metric, keyed
    section and metric, `within` the section, whose parent is the same metric of the section's
    parent or of the root. A section that prints Class 100 Total alone gives that one row."""
```

The notes leave the body before the lanes are found, so no note seeds a lane, and go back to
their pages' furniture, so the ink ledger (section 11.2) still accounts for every word. A note
needs no mark: FY2026 Q3 continues one on a line that opens with none (fact 20). TOTAL GENERAL
FUND is a block like any other, the rows file's root, and the body runs to the notice under each
page's rows; no box or stop rule is needed. The sub-department blocks that print under their
parents are `BREAKDOWN` sections listed under their parent in the rows file, with the years they
print (QOBL-Q14). Streets of FY2016 to FY2025 is the group `phl_group_streets_sanitation`, whose
Sanitation and Transportation print as its sub-blocks in FY2016 and FY2017 (QOBL-Q15).
`parent_is_sub_blocks` sums them at WARN: a parent misses in 30 of 3,369 sums of the 50 text
editions, all in the First Judicial District and Public Health (change 16, fact 21).

The 26 scans read the same way (step 8, S8-H). With no rule to bound a group, a column binds
the lane whose caption matches it longest, so the two differences take the short captions
`Adopted` and `Target`. Eight scans from FY2011 Q2 to FY2013 Q4 print the target as `Original
Target Budget` or `Current Target Budget`, the qualifier on a header line above `Target`. Since
`Binding.captions` reads a caption from the lowest header line from which its regex still
matches, no one regex keeps that qualifier and also matches `Target Budget` alone. So each form
has a second era, `in_year_qualified` and `year_end_qualified`, which the header's `Original`
or `Current` chooses and whose target needs it. The sideways page number, which OCR reads as
`-20-` or `I`, is a line prefix. Through FY2013 Sanitation prints as a department of its own and
Streets as the sum of five divisions in italics, `BREAKDOWN` lines under Streets, and
`(See footnote above)` under a division's Overtime row is a note. FY2008 Q4, FY2009 Q4 and
FY2010 Q4 print the in-year form. Each scan's words bind its rows. Textract's misreadings of the
metric labels on FY2007 Q3 and Q4, FY2008 Q2 and FY2014 Q2, such as `Fuß-Time Positions` and
`Overlime`, are labels of every block, and its `Hith.` for `Hlth.` in 20 scans is an edition label
(section 5.1, ENT-Q06).
A title that OCR reads `SEPTEMBER 30. 2007`, with a point for the comma after the day, prints
the period end (QOBL-Q04). On page 36 FY2013 Q1 prints the Non-Rep/Exempt Compensation Package
above TOTAL GENERAL FUND, as a block of its heading and Class 100 Total alone. It is a section of
that quarter, and the total adds it. On pages 26, 27 and 31 FY2008 Q2 prints `FY 06` over the second
prior year's actual and Textract reads `FY 08`, a wrong digit that a `HEADER_MISREAD` note mends, as
one does on pages 26, 31 and 32 of FY2007 Q3 and on page 23 of its Table O-2. On both pages of Table
O-2 of FY2007 Q4 the last digit of the year is filled in, and Textract reads `FY os` and `FY as`. With
no other page to prove a note, the caption's pattern takes both spellings, and `title_findings` has no
digits of that prior year to hold.

Unlabeled subtotal on QCMR cash (QCASH-Q27). The dossier read Current Year Appropriation as a
line that prints amounts and no label. It prints its label on every page seen, scans included,
so the rows file names it. The unlabeled line is another one, a subtotal under Prior Year
Encumbrances in the legacy scans, which S8-G reads (step 8, fact 7 and risk 3).

### 6.3 Editions

An edition is what the publisher reports for one period: `EditionKey(series, period, stage)`. A
document is bytes: `DocumentVersion`, keyed by sha. One edition can have several versions. They
form one chain through `supersedes`, and `current` is the one version that nothing supersedes. A
QCMR edition's period is its fiscal quarter, `Period(first day of the quarter, printed end)`, so
editions never overlap and FY2026 Q4 is `qcmr:2026-06-30:none`. A Budget in Brief edition's period
is the fiscal year its budget is for, `Period(July 1, June 30)`, and its stage is the one its
listing title names (`bib_title`), so the FY2027 adopted book is `bib:2027-06-30:adopted`, whose
stem is `bib_2027_06_30_adopted`. Its adopted and proposed books are two editions of one period.
A monthly collections edition's period is its calendar month, so the City's July 2014 is
`collections_city:2014-07-31:none`. A wage by industry or realty transfer edition's period is the
month its report runs through, whatever span the report covers, so July to December of FY2023 is
`wage_industry:2022-12-31:none`. A BIRT, sales or residency edition's period is the newest year its
file prints: a tax year, a fiscal year and a calendar year. The older years of the file are no part
of its key, so the BIRT file of 2018 to 2023 is `birt_sector:2023-12-31:none`.

| Case | Rule | Where |
|---|---|---|
| Revised attachment listed after the original (QPOS-Q32, RTT-Q06, MCITY-Q02) | Later `listed_at` wins, and on equal ones the link listed later; the earlier version stays in the index with `supersedes` pointing at it | `plan_watch` |
| Same bytes under two periods (MSCH-Q01, MCITY-Q08) | Rejected as `content_alias`; the missing period is reported as a gap | `plan_fetch`, `plan_watch`, `add_versions` |
| A listed title that names another month than the file's page 1 (MSCH-Q01, WAGE-Q10) | A `Mistitled` record of the source names the file's URL and the month it prints, so the file is indexed once, under that month. Three wage addresses each serve a newer report than one of the two pages that list them says | `parse_listing` |
| Same bytes of the same edition at a new URL | When the bytes are the edition's current version, the URL joins that version's `urls`, after the ones it holds. The line then holds each URL once, the held ones first, and takes the later of the two `listed_at`. Nothing is stored | `plan_fetch`, `add_versions` |
| Superseded bytes listed again: bytes A, then B, then A | Rejected as `superseded_sha_relisted`, for the owner. B stays current, because one line for each sha cannot say that A now supersedes B | `plan_fetch` |
| New bytes listed before the current version | Rejected as `listed_before_current`, for the owner. New bytes supersede the current version only when their `listed_at` is later or the same | `plan_fetch` |
| A URL whose bytes changed, old pages pointing at new bytes (WAGE-Q10) | The index keys by sha, so the change is visible; `url_reused` plus a Wayback lookup for the old period | `plan_watch`, `pick_capture` |
| Printed period disagrees with the listing (QOBL-Q06, QCASH-Q07) | Rejected unless a `PRINTED_PERIOD` note names the sha and quotes the words that print the period | `confirm_period` |
| BIRT same-coverage revision (BSALES-Q04) | A new sha for the same `EditionKey` is a new version; nothing is keyed by path | `plan_watch` |
| Stale link must not overwrite a good file (MCITY-Q09) | Nothing is overwritten; versions are added only after `confirm_period` | `plan_fetch` |
| No listing page (QSMR-Q01) | Catalog entries with shape `manual` hold the URLs; `Via.MANUAL` in the index | `parse_listing`, index |
| Old editions once held only as cut sections or excerpts (QCMR before FY2022, BiB FY2006 to FY2008 and proposed) | The whole documents are indexed (section 16, decision 1). For the QCMR of FY2007 to FY2021 they are the City's current files and two Wayback captures, since none of the owner's copies has the City's sha (`docs/plans/step-07.md`, fact 3, and `docs/plans/fy2007.md`). Where code cannot find a table's pages, a `TablePages` record names them. An edition with no full document is a `Gap` in the watch pull request, decided then | index, `declared_run` |
| A report the listing lacks (QCMR FY2007 Q1 and FY2009 Q4, wage by industry December 2022 and March 2024) | A `Capture` in the catalog names the Wayback Machine's copy of the City's file, and the index line says `wayback` (decision 29) | `plan_watch`, `plan_fetch` |
| A report that no known address serves (wage by industry June 2024, WAGE-Q10) | A `Held` record in the catalog names the copy by its sha256, with the City's title and stamp and what is known of the copy. Bytes of another sha are refused, page 1 must still print the period, and the index line says `manual` and holds no URL | `plan_watch`, `plan_fetch` |
| A scan whose cover no reader can read (QCMR FY2007 Q1 to FY2014 Q2, Budget in Brief FY2011 to FY2015, wage by industry December 2023) | A `WordSourcePlan` that gives the file to OCR on every page skips `confirm_period`, and the index line holds no printed period. Any other file still needs its cover | `plan_fetch` |
| Missing editions (QCASH-Q08) | The catalog declares expected editions and lag; the difference is a `Gap` in the watch pull request | `plan_watch` |

### 6.4 Restatements

Every observation is published with its edition. No value is dropped because a later edition
prints the same period. `select_canonical` sets `is_canonical` per dataset policy.

| Policy | Rule for `is_canonical` | Datasets |
|---|---|---|
| `ALL_VINTAGES` | the newest edition, by its period end, that prints this (table, instance, row key, window, `subject_key`); every derived row | QCMR four tables, collections City and School, Budget in Brief, supplemental, QSMR |
| `NEWEST_COVERING` | of the editions that print the table's lines for this window and period, every line of the one with the latest upload stamp; every derived row | BIRT (BSALES-Q01, Q03), wage residency (WAGE-Q49, Q55) |
| `CURRENT_COLUMN` | every line of the table whose own column is this window and period; if none, of the newest edition, by its period end, that prints it; every derived row | sales (BSALES-Q13: FY2019 from FY2020's prior column), RTT (RTT-Q48), wage by industry (WAGE-Q47) |

The last two choose one edition for a whole year or month and never row by row, so the lines that
make a total come from the report that prints the total (step 10, S10-C). A line that only a later
report prints for that year stays uncanonical, and it publishes. `TableEntry.series_id` names a
table's lines across editions. A table's own columns are those of the latest year that it prints in
the window, so each page of a file that binds five sales reports has its own.

The canonical row is computed once, in code, by the policy that the dataset's `DatasetSpec`
names. No canonical edition is typed again as data (BSALES-Q05 is gone). Stated rows are grouped
by `subject_key`, the `Subject` of section 2.2, never by column name. A prior-year column and the
earlier edition's current column have different names and the same subject, so they land in one
group. `is_canonical` is chosen inside one window: a quarter and a year to date that cover the
same months stay two series. So a June count and the next year's prior-year count are one
subject in two windows, each canonical in its own. A derived row is never matched across
editions (section 3.2), so every derived row is canonical: the four `over_under` cells that the
FY2026 editions print for `TOTAL ALL FUNDS` are four observations, each dated at its own
quarter end. One edition may print one subject twice in a row: the cash scans of FY2007 to FY2010
print the year's opening and closing balance under Total, which are July's opening and June's
closing again. The annual cell's `MeasureSpec.repeats` names the monthly column, so both publish
and the monthly cell is the canonical one (step 8, S8-G, shape 11). Any other two rows of one
edition and one group still stop the release with `ValueError`.

Cross-edition relations run in `datadesk.core.checks.series.cross_edition_checks`. Four of the six
relations first listed here are one statement, `same_subject_agrees`: two editions that print the
same row and the same subject of a fact that no edition restates, an actual or an adopted or
proposed budget, should print the same value. It compares by span alone, so a fiscal year to date at
June 30 is checked against next year's prior-year actual. A projection, a target and a revised
budget are left out, since each edition restates them on purpose: comparing them would add 2,563
differences among 6,548 more cells on the 50 editions of O-2 and 4,817 among 6,735 on the cash
pages, against 228 and 508 differences of the facts (step 8, S8-E). A derived column has no subject
and is never compared. Each later edition's cell is compared with the cell of the earliest edition
that prints the subject. Comparing neighbours would hide a restatement that later editions repeat:
on the 20 P-1 editions of FY2022 to FY2026 it gives 4 of the 16 known differences of decision 24,
where the earliest edition gives all 16, among 5,949 cells compared.

- `same_subject_agrees` covers the adopted budget across a fiscal year's QCMR quarters, Q4
  against the next year's prior-year actual, sales and RTT prior columns against earlier
  editions, and supplemental prior actual against the previous edition's actual;
- `month_is_the_change_in_the_year_to_date` holds a collections row's year to date to that of the
  month before and the month (MCITY A13), since it relates two subjects. `same_subject_agrees`
  holds A15, and each July's own check A14 (step 9, S9-D);
- a list table's occurrence count per label between editions stays declared.

No edition's report holds a cross-edition result, so none reaches a row's proof, a checks file or
a gate, and both printed values of a difference publish as they are. `datadesk check` prints them.
They are WARN because restatement is expected. Whether any of them should ever block is an
owner decision (section 16, decision 2). Promotion is a one-word severity change in code.

## 7. Row identity and the entity registry

Row identity is decided while parsing, by the table's own schema or grammar. The registry holds
what several families share and has official names or codes. It is the only home of their
spellings (change 11).

### 7.1 Row keys by table

| Table | Schema form | `RowKey` parts | Shared parts resolved in the registry |
|---|---|---|---|
| QCMR P-1 | closed, by period, root `line=total_all_funds` | `dept` or `group`, `breakdown` for Civilian and Uniform, `line` for the grand total | department (labels from the registry) |
| QCMR O-2 | closed, by period, root `line=total_general_fund` | `dept`, with `line` for a component under its department, for `unassigned` and for the total | department (names scoped to the table, and table-scoped aliases) |
| QCMR O-3 | closed, by period, root `line=total_general_fund`, each section a block of a heading and its metric rows (`block_schema`) | `section`, `metric` (positions, class_100, overtime), with `line` for a sub-block under its department's `section` that the registry does not name, and for the total | department (names and aliases scoped to the table) |
| QCMR cash | closed, by period, with `within` blocks | `grid` (revenue, expense, lifecycle, balances), `line`, `memo` | tax concept (link only) |
| Collections City | closed, with blocks | `block` (other taxes, local non-tax, governmental, dedicated funds), `tax` or `line`, `scope` (city, pica, city_and_pica) for the wage, earnings and net profits taxes, `cohort` (current, prior), `line=total` for a tax's total | tax concept (link only) |
| Collections School | closed, with blocks to November 2015 | `tax` with `cohort` (current, prior) or `line=total`, `line` for the other lines and the total | none; School entities are table-local (MSCH-Q35) |
| Wage industry and residency | closed | `industry`, `sub_industry`, `line` | none (ENT-Q51) |
| BIRT | closed | `sector`, `sub_sector`, `line` | none |
| Sales | closed, by period | `sector`, `store_type`, `line` | none |
| RTT | closed, by period, with blocks: one rows file, `rtt`, for the six tables, of which a zone reads its own sections and the lines with no section | zone in the table instance; `section`, `class`, `line`. A class that the City split in September 2024 ends, and its parts are new keys (RTT-Q36) | none |
| BiB obligation history | grammar | `dept` (the registry id of the running section's department), `class` (a class id), `line` for `total` and `total_general_fund` | department, class |
| BiB fund summary | closed, by period | fund in the table instance; `line` | fund |
| BiB revenue schedule | grammar, text or scan | fund and category in the instance; `agency`, `refine`, `label` for a source, `group`, `tax`, `label` for a tax of the General Fund, `line` for a subtotal, a total and the recap | fund, department |
| Supplemental activity by class | grammar | fund in the instance; `agency`, with `occurrence` where a statement prints it twice, `unit`, `class_group` for a heading over classes and for an agency's second block of debt service, `class`; `line` for a subtotal, a total and the one class with no label | fund, department, class |
| Supplemental summaries | grammar | `fund_group`, `fund`; `line` for a group's total and the grand total | fund |
| Supplemental revenues by source | grammar | as the supplemental revenues | fund |
| Supplemental revenues | grammar | fund in the instance; `category`, then `tax_group` and `tax`, or `department`, `source_group` and `source`, then `label`; `line` for a subtotal and a total | fund, department |
| Supplemental capital | grammar | `agency`, `category`, `project` (label as printed); summary: `budget_year` | department |
| QSMR CF-3 | list grammar | `label`, `occurrence` when a label repeats; `line` for Subtotal, Other Payments, Total | none |

The printed label is published beside the key, always (ENT section 11, step 6).

The obligation history's keys hold no printed spelling (BH-C). A class line is
`class=phl_class_personal_services|dept=phl_dept_board_of_ethics`, a block's Total
`dept=<id>|line=total` and the last row `line=total_general_fund`, since a key made of a
spelling would start a new series at every respelling. Its grammar matches a rule's pattern
against `Label.text`, the label with its marks off and its spacing as printed:

- A class rule's pattern is its class's spellings in the book's year, matched whole, with
  values or without (`Values.ANY`). So a class line that prints no value is still a class line,
  whose cells are blank, and the join of a wrapped heading never takes a line that spells a
  class or "Total". Every class line of the 14 text books prints at least one value.
- A spelling with other spacing, as "Pers. Svcs.- Emp.Benefits", matches no class rule. With
  values it is BLOCK `unknown_row`, never a heading. "Debt Service (Sinking Fund)" and
  "Sinking Fund Commission (Debt Service)" match no class whole and are headings.
- A heading is any other line with no value. Its row stays in the table, with every cell
  blank: `blank_cells` and `to_release_rows` pass over a HEADING row.
- A page's body starts at its first line that holds a word with a letter or a digit that no
  line of the title or the captions prints, so a mark that OCR reads for the title's dash
  starts no body (BIB-Q64). It stops at "Total, General Fund" or at the first numbered note,
  and a line of the page number, "65" or "-64-" as the FY2011 scan prints it, is furniture
  (BIB-Q24, Q63).

A line of a fund statement has one key through every book too (step 11). The fund summary's keys
are in its rows file. A source of a revenue schedule is keyed by its owner's id, the name that
refines it and its own label, so a new owner or a new label would start a new series. Where the
budget of the last book with one label is the original budget of the first book with another,
`_ONE_LINE` of `bib_revenue_schedule.py` gives both one key. Where the money of a schedule carries
across from one owner to another in the same way, `_OWNER_CHANGES` gives every line that the older
owner has there the newer owner's id, its Subtotal too, up to the last book before the change. For
Streets the General Fund's own revenue goes line by line, since only its collection lines moved to
Sanitation in FY2026. So an owner's id in a key may be newer than the book. The row's entity is the
owner that its own book prints. Two labels or two owners with nothing on the page to show that they
are one source stay two, and `docs/evidence/step-11/new-lines.tsv` lists each line that starts or
stops (BIB-Q77).

### 7.2 The registry

```text
datadesk/data/registry/
  departments.toml     ~110 entities: names and codes with FY ranges, dated parents, residual
  groups.toml          combined scopes: City Rep. / Commerce, Streets with Sanitation, Commerce
                       with Aviation; each with its members, and a name where a page prints one
  funds.toml           22 City funds, the 18 with a number under their dated codes; scopes
                       ("All Funds", "Operating Funds")
  school_funds.toml    QSMR funds under their own ids; none is a City fund (QSMR section 6)
  classes.toml         classes of spending as the Budget in Brief prints them, with dated
                       spellings; no class number, which waits for the supplemental report
  taxes.toml           ~25 tax concepts (link targets only, never series keys)
  relations.toml       merged_into, split_from, reported_under (fund and FY scope)
  aliases/<table>.toml table-scoped aliases with FY range and, for misprints, edition shas
```

One home for each spelling (change 11):

- A department, fund or tax spelling lives only in the registry: an official name with a year
  range, or a table-scoped alias.
- An entity id has the shape `phl_[a-z0-9]+(_[a-z0-9]+)*`, as `phl_dept_police` does, and is
  never a printed spelling.
- A row definition that names an entity carries no labels. `schema_for` fills them from
  `labels_for` and the row's `forms` templates. Such a row may leave out its key when its file
  names `key_part`, and then takes the key of its entity under that part (section 5.1).
  `load_row_schema`, in `datadesk.shell.loaders.rows`, refuses an entity row with labels, and
  the lint repeats the check in CI.
- An OCR misspelling or a one-edition misprint is an alias with an `editions` list of file
  hashes. It matches in that file only (QPOS-Q09, SUPOP-Q34).
- A name's span is whole fiscal years. A spelling that changes inside a year is an alias with
  the shas of the files that print it in that year, and the other spelling stays a name for
  the whole year, since either one gives the row its one key. P-1 prints `Fleet Management` in
  FY2022 Q1 alone and `Creative Philadelphia` from FY2025 Q3.
- A name may name the tables it holds in, as an alias does. With no `tables` it holds in
  every table. Table O-2 prints `Mayor's Office-Comm. Empowerment & Opp.` where P-1 prints
  `Mayor's Off. of Comm Empowerment/Oppor.`, so the first is the official name in O-2 and the
  second an alias of P-1 (F049). A release row holds the printed label and the entity id, not
  the official name, so a name scoped to one table changes no byte of another's release.
- A spelling that changes at the start of a fiscal year is a name with years. P-1 prints
  `Labor Relations, Mayor's Office of` through FY2016, `Labor, Mayor's Office of` in FY2017 to
  FY2020 and `Labor` from FY2021, all one department. One name may hold two spans:
  `Streets` names the department through FY2013 and from FY2026, `Streets - Transportation`
  names it in FY2014 to FY2017 (decision 33), and in FY2018 to FY2025 the group Streets with
  Sanitation alone claims `Streets`, by its alias. `Commerce` names the department
  from FY2024, and the group Commerce with Aviation through FY2023.
- A group has a name only for the years a page names it: P-1 prints `City Rep. / Commerce` in
  FY2008, and so do the scans of Table O-2 (QOBL-Q53). A table that prints another group as
  one row reaches it through a table-scoped alias, as P-1 prints `Streets` and `Commerce`.
  `resolve` reaches a group for a DEPARTMENT.
  Table O-2 prints `Commerce` and `Streets` in years the names exclude (85-6), and its own
  aliases reach them: `Commerce` the department in every year, and `Streets` the group Streets
  with Sanitation in FY2017 to FY2025, since FY2017 Q1 adopts 125,560,192 for the one row that
  FY2016 Q4 prints as Streets-Transportation and Streets-Sanitation, 92,288,259 and 33,118,461.
- A block that the Budget in Brief prints under a department, as "Finance-Refunds", is an
  entity of its own whose parent is that department (BIB-Q48). A department that Table P-1
  never prints, such as the Art Museum, has no parent, and
  `docs/evidence/labeled/bib_history_departments.tsv` lists it. The FY2014 book prints
  `Streets` for the department where P-1 prints `Streets - Transportation`, and an alias of
  the obligation history names it (BH-E).
- An owner of a Budget in Brief revenue schedule is a department, and under Revenue from Other
  Funds a fund (step 11). Four funds own sources there and print no statement of their own: the
  Bond, Capital Projects, Employee Benefits and Water Rate Stabilization Funds. `Streets` of
  FY2009 to FY2025 is the group Streets with Sanitation, since it owns the collection fees and the
  salvage that Sanitation owns from FY2026, so the department's name `Streets` to FY2013 names the
  four tables it holds in. The Pennsylvania Intergovernmental Cooperation Authority, a state
  authority, is an owner in FY2027 alone.
  `docs/evidence/labeled/bib_revenue_schedule_owners.tsv` lists the 99 printed names with the
  entity, the books and a page of each.
- Lines that belong to one table (cohorts, cash lines, collection lines, industries, RTT
  classes) keep their labels in that table's row schema. Putting them in a shared registry is
  what made one label claim several ids (ENT-Q01).

`lint_registry` runs in CI and in `datadesk check`, and blocks on:

1. One normalized or squashed label claimed by two entities, or by two `RowDef`s, whose (table,
   period, block) overlap. This catches the "retail" defect (ENT-Q11) and the two Streets
   meanings.
2. An alias with no table scope, or an OCR or misprint alias with no edition list.
3. An alias equal to its entity's own name after normalization (66 cases, ENT-Q63).
4. Overlapping date ranges for one code, one name or one parent.
5. A relation that names an unknown id or a year outside both entities' ranges.
6. A schema row with both `entity` and `labels`.
7. A gate year outside the edition range it governs (ENT-Q57).

The registry is published as its own dataset `registry` in every release, so gov-budget-data can
read department ids without owning a copy (ENT-Q65).

### 7.3 What happens when identity is unclear

| Situation | Closed table | Grammar table | List table |
|---|---|---|---|
| Label matches no `RowDef` or rule | BLOCK `unknown_row` | BLOCK `unknown_row` | BLOCK `unknown_row` |
| Label matches two `RowDef`s at one match stage | BLOCK `ambiguous_row` | not possible: the first rule wins, tested per rule | same |
| Two rows get one key | BLOCK `duplicate_row` (MDO-Base against the MDO block, ENT-Q61) | BLOCK `duplicate_row`, also when two headings resolve to one id | numbered `occurrence` parts |
| A required row is missing | BLOCK `missing_row` | not applicable | not applicable |
| Registry `Unknown` for a shared part | not applicable: labels come from the registry | WARN; `entity_status="unknown"`; a dataset can declare `identity_required` to block. The obligation history's parse returns `Failed` with each as BLOCK, since its key holds the id (BH-C) | not applicable |
| Registry `Ambiguous` | not applicable | BLOCK | not applicable |
| Entity of a key changes between releases | row diff `entity_changed`; blocks without `--accept-diff` (Codex review) | same | same |
| A key disappears and another appears in one edition between releases | row diff `key_changed`; blocks without `--accept-diff` | same | same |

## 8. Checks and acknowledgments

### 8.1 Declaration

Checks are declared in each table module's `checks_for(era, period)` with `declare(...).add(...)`
chains over the six relation classes of section 2.1. A check has a stable id written by a person.
`suggest` may print candidate chains. It never runs at publish time and never adds a check. A
candidate is a suggestion when it holds in at least two editions and in more than it fails in
(section 3.1). On the 50 cash editions it finds 17, which `tests/test_cash_checks.py` pins. It
cannot find a month that opens at the last month's close, which joins two rows in two columns,
or page 1's closing as page 2's General, which joins two tables.

Cross-table checks are built by code from the set of parsed tables and their keys:

- `bib_cross.cross_checks` for Budget in Brief, a schedule against its line of the fund's summary
  and the funds against all funds, both exact (section 5.4), and
  `bib_revenue_schedule.recap_checks`;
- `rtt.cross_checks`, property total against location total in each printed column, and the monthly
  grid's quarter against the quarterly comparison, both exact;
- `qcmr_cash.cross_checks`, page 1 CLOSING BALANCE against page 2 General, at WARN until confirmed;
- `qsmr_cross.cross_checks`, OF-3 section totals against OF-1 rows (added with the QSMR).

Cross-edition checks are built in `checks.series`.

Checks that start at WARN, because no corpus run has shown they hold (change 16):

| Check | Table | Why WARN |
|---|---|---|
| `remaining_budget` outside Dedicated Parking | collections City | A11 is declared for Dedicated Parking only (MCITY section 5). It fails on 7 rows of the 143 saved reports (step 9, S9-D) |
| `percent_collected` | collections City | A12 was never declared for the City. It fails on 47 rows of August 2021 (MCITY-Q65) |
| `percent_collected` | supplemental revenues | never checked by the old code (SUPOP section 6) |
| `parent_is_sub_blocks` | QCMR O-3 | a parent misses its sub-blocks in 30 of 3,369 sums of the 50 text editions (step 8, fact 21), and in 76 of 3,126 sums of the 25 scans that parse (S8-H) |
| every cross-edition check | all | restatement is expected |
| `closing_is_general` | QCMR cash | page 1's closing is page 2's General in all 600 months of the 50 text editions (step 8, S8-E), and no scan is read yet |
| `vendors_make_subtotal` | QSMR CF-3 | inferred; the dossier does not state it |

`datadesk suggest --promote` runs `promotions` over the corpus report and prints the WARN checks
that passed in every edition. The owner promotes one by changing its severity in code.

### 8.2 Engine semantics

1. Expansion. Each relation runs a fixed set of instances.
   - `RowSum`, `RowDifference`, `Ratio`: once per selected row.
   - `ColumnSum`: once per named column.
   - `ChildrenSum`: once per (selected parent that has at least one child, column).
   - `CellsEqual`: once in each file whose tables hold every cell it names, since a `CellSel`
     names no file. One of `FileCellSel` cells runs once, on the files they name, and its key
     takes the file of its first left cell (S8-E). Its first left cell is the total, and its
     other left cells are parts taken away.

   The total of a `RowDifference` or `Ratio` is its result column, and a `RowDifference` takes
   its subtrahend away. A column, a `ColumnSum` total row or a `CellSel` cell that the tables
   lack gives no instance.
2. A total row is never one of its own parts, whatever the selector says, and a parent is never
   one of its own children. A test asserts it for every selector (change 1, R1, R2).
3. Operands. `Amount` gives its printed value. `Dash(ZERO)` gives 0. Everything else gives no
   value. An N/A operand whose row key is in `na_excluded` is dropped. A `PlusIfPrinted` operand
   with no value is dropped unless its cell is `Unreadable`: the page prints a value there that
   no reader could read, so it is a missing operand (shape 1 of `docs/plans/fy2008-cash.md`).
   Under `PlusLines` the children of a row that this rule keeps stand for the row, and where it
   keeps none the row stands for itself (step 9, S9-C). A
   blank cell of a column its table declares sparse is dropped from a `RowSum`, a `ColumnSum`
   and a `ChildrenSum` (step 8, S8-A and S8-D). A `ChildrenSum` keeps its children in a column of
   its `total_alone` when all are blank, so a total printed over no part misses its operands
   and does not fail by its whole amount (MCITY-Q32; step 9, S9-D). `ChildrenSum` sums children
   whose additivity is `ADDITIVE` or `COMPONENT`; `AdditiveRows` selects `ADDITIVE` only.
   A blank part of a `CellsEqual` is dropped in a column of either density that its page prints,
   and is a missing operand in an optional column that it does not (step 11, S11-D). The
   Budget in Brief for FY2018 leaves the General Fund's Other Sources blank (page 21) and prints
   what the other funds add up to for all funds (page 70), and six such cells of the FY2011 to
   FY2013 scans stand in dense columns. A blank of a dense column with no note stops its edition as
   a finding of its own, and an `Unreadable` part is a missing operand.
4. `FirstPresent` resolves once per table: the first listed column the table printed. A table that
   prints none of them gives the check no instance, so every edition should print one. Each saved
   City report prints a budget, a revised budget or both, or the estimate (step 9, S9-D).
5. Outcome, in this order:
   - the total and every part have no value: no instance (an empty Sub-Total, SUPOP-Q23);
   - a required part has no value: `MISSING_OPERAND`, never a failure, never zero;
   - the total has no value in a row relation: `MISSING_OPERAND`, since a blank of a dense
     column already stops its edition as a blank with no note. A row relation whose total is a
     blank cell of a column its table declares sparse, which needs no note, takes the two rules
     below for its total, as a `ColumnSum` does (follow-up 2 of pull request 105);
   - the total has no value in a `ColumnSum`, `ChildrenSum` or `CellsEqual` because its cell is
     `Unreadable`: `MISSING_OPERAND`. An unreadable total is a fault of the reading, not of the
     source. A parse finding stops it, or a null reading accepts it and leaves the sums that
     need it unchecked, so its edition still releases (decision 31);
   - the total has no value in a `ColumnSum`, `ChildrenSum` or `CellsEqual` and the parts sum to
     non-zero: `MISSING_TOTAL`. A total printed as a dash or left blank under valued parts is a
     source fault (SUPOP-Q24, BIB-Q51);
   - the total has no value in a `ColumnSum`, `ChildrenSum` or `CellsEqual` and the parts sum to
     zero: `MISSING_OPERAND`;
   - a `Ratio` whose denominator is zero: `MISSING_OPERAND`;
   - otherwise the residual is the total minus the signed sum of parts, exact in `Decimal`, and
     for a `Ratio` the total minus the scaled quotient, which is rounded half even to 28
     significant digits. `PASS` when `|residual| < bound` (strict, VAL-Q49), or `residual == 0`
     for `Exact`. Else `FAIL`.

   The engine computes in decimal contexts it owns, exact for sums, residuals and bounds, so the
   caller's context changes no result and gains no flag.
6. Bound. `PerOperand(i)` gives `i x (1 + n) / 2` with n parts, the old bound at
   `tables/checks.py:80-100`. `Ratio` uses half the printed increment of the result cell.
7. Coverage (change 1). A `CellsEqual`'s scope is the tables its cells name, and every other
   relation's is the tables named as its `CheckSet`, of an era the set names where it names any
   (step 12, S12-E: FY2018 and FY2021 each print one table in two layouts). For every table in a
   check's scope, a declared check must return at least one result, else BLOCK `check_not_evaluated`. A check whose every
   result on a table is `MISSING_OPERAND` gives BLOCK `check_all_missing` (changed after the Codex
   review: evidence that disappears must not pass). It is WARN in two cases, whatever the check's
   severity. In both the check is a `Ratio` that names `zero_bases`, the table has each of those
   columns, and its result is a printed dash in each row that the check selects. In the first, the
   denominator and each of those columns are zero in every such row. FY2010 page 73 of the
   supplemental report prints a dash for every budget and every percent (decision 73). In the second,
   the numerator is zero in every such row, printed as a dash or as 0, and the denominator and each
   of those columns have a value. FY2012 page 76 prints budgets of 136,000.00 and a dash for every
   actual and every percent (decision 74). A table whose rows need both cases blocks. A heading that
   prints nothing in the check's columns is passed over. A blank budget blocks, also in a row that
   gives no result. No check names `zero_bases` by default, and `percent_collected` alone names any,
   the original and the final budget. The three revenue tables of the supplemental report have it.
   The rule reads the cells and computes nothing. A TOTAL or SUBTOTAL row with an Amount and no child other than
   itself gives BLOCK `total_without_parts` (change 2). The exception is a row that a declared
   `ColumnSum` in scope names as its total, or that a `CellsEqual` names among its left cells. This
   closes the silent loss of MSCH-Q14.
8. The engine reads `Table` values only. It cannot import words, lines or the lexer, and it
   never writes to a cell.

### 8.3 Report and proof

`CheckReport.results` holds every instance with outcome, residual, bound and operands, each with
its page and evidence. `report_rows` flattens it for the release (`checks.parquet`) and
`render_text` prints the open items grouped by document and check. A row of `report_rows` names
its instance by key and gives its outcome, severity, residual, bound, the total's page, the count
of parts and the id of the acknowledgment that covers it. It gives no operand's value, so the
checks file of a release names a withheld cell and never prints it (decision 23). `render_text`
also prints each `WARN` failure that no acknowledgment covers, and such a failure never blocks.
Cell proof for the release:

| Proof | Meaning |
|---|---|
| `arithmetic` | the cell is a text-layer, reviewed or corrected value (decision 36), or a panel value graded `proven` or `agreed` (decision 52), and the total or a part in at least one `PASS`. It says the sums tie. It does not say the number sits under the right row or column: swapping two funds or two departments preserves every sum (Codex review, problem 1). |
| `ocr_arithmetic` | the cell is an OCR value with no reviewed reading, a dash that means zero included, in at least one `PASS`. The totals tie, and a tie does not prove digits (change 4, R3 case F4). |
| `acknowledged` | the cell is in a covered failure and in no open failure. It wins over a `PASS` on the same cell. It does not say that the source is wrong: under an `uncertain_reading` record another cell of the sum may be misread (decision 57). |
| `unchecked` | the cell is in no evaluated instance, or only in `MISSING_OPERAND` instances, or in an open failure and in no `PASS`, or the cell is an untested reading (decision 51) or a panel value graded `uncertain` (decision 52) |

`proof_of` gives an untested reading `unchecked`, since each sum that reads it passes with the
value OCR read as well (section 16.5). It gives an uncertain panel value `unchecked` too, since no
sum settled it. It gives any other `Amount` cell `acknowledged` when that row holds, else
`arithmetic` or `ocr_arithmetic` when the cell is in a `PASS`, and else `unchecked`. So an open
failure takes nothing from a `PASS`. An instance reads its total and its parts. A covered failure is
one that `Gate.covered` lists, and an open failure is any other `FAIL`
or `MISSING_TOTAL`. A cell's `check_ids` are the checks with a `PASS` that reads it, for an
untested reading and an uncertain panel value too, and its `ack_ids` the acknowledgments of the
covered failures that read it. Of the cells that are not an `Amount`, only a dash that means zero
has a proof. On a page that OCR read, such a dash is an OCR value, and one that a record reads
(decision 72) is a reviewed one. A `Dash` holds no source, so `proof_of` takes the words of the
edition's files and reads the source from the dash's page (step 11, S11-D).

Binding is shown separately in `bound_by`. Evidence that a number is under the right name comes
from three places, none of them arithmetic: caption binding on every page, labeled page fixtures
per layout that tie a number to its row label and column caption, and the cell-by-cell
comparison with a pinned earlier release before a table first publishes (section 15, step 6).

For Table P-1 the evidence is four files under `docs/evidence/` (step 7, S7-H). The baseline,
`baseline/qcmr_positions_2026.08.02.tsv`, holds the old release's 4,648 rows of the 76 editions,
with each old `value_text` as printed. A cell the old release lacks is an empty field, and only the
12 variance cells of FY2010 that print blank take one (QPOS-Q21). The resolved file,
`resolved/qcmr_positions.tsv`, holds each pair of the 56 older editions that differs, by edition,
old entity, qualifier and column, with the page, the old text, the new text, the new value, the
reading's id, what the crop prints, a kind and a note. Its kinds are `null_reading`, a cell whose
reading gives no value (decision 31), `same_value`, equal values printed apart, `old_misread`, a
crop that prints the new text where the old release read another, `withheld`, a cell the catalog
withholds, whose note is the record's reason, and `corrected`, a cell whose text is the old one
and whose value a named reader's correction gives (decision 36). A cell has one line, so the one
withheld cell that the parse and the old release print apart keeps its `same_value` line. Its last
field, `read_by`, names who read each line's crop and when. In what a crop prints, a bracket stands
for one glyph that could be any character it holds: `[56]` is a 5 or a 6, and `[.,]` a point or a
comma. The crop file `crops/qcmr_positions_resolved.tsv` names the page and the boxes
of each crop, in points of the upright frame. The labeled file ties cells of eight pages to their
row labels and captions. A scan's `label_printed` keeps Textract's words, so a label the page prints
otherwise is a literal of the test, with its edition.

For the four cash tables, Table O-2 and Table O-3 (step 8, S8-I) the baseline holds one file for
each table, `baseline/<table>_2026.08.02.tsv`, with one line for each printed row of the old
release. P1's test compares every cell of both sides by edition, table, row key and column, as
number, printed text and period, the period being the month and its kind or the fiscal year, as
the old release tags it and as our caption gives it. It holds our parsed cells of every edition
and our release rows of the editions that pass, and a blocked edition or a withheld cell must be all
that sets them apart. A difference passes only when a cell line or a rule holds it. The cell lines
are in `resolved/<table>.tsv`, in the precedent's fields with the row key and the column in place of
the entity and its qualifier, and their kinds are the precedent's five. In these tables `corrected`
is a cell whose value a named reader's record gives: a correction, a signed reading (decision 50,
shape 6 of `docs/plans/fy2008-cash.md`) or an untested reading (decision 51), or whose value the
panel rule gives where it is not the old release's (decision 52). The rules are in
`resolved/qcmr_rules.tsv`, one line for each cause that would run to hundreds of cell lines. Each
names its table, its editions, rows and columns as patterns. A rule's kind is one of thirteen. Four
say where the cells are: `same_report` (the old edition is another archived report, so its keys move
there), `subtotal_filed_below` (the old release files a printed subtotal under the row below it),
`old_lacks` and `old_mark` (the old release holds a bare mark, and ours no cell). Four say when the
cells are: `opening_dated_before`, `prior_year_filed_current`, `cutoff_moved` (the old release
dates an actual month a projection) and `projection_dated_actual` (it dates a projected month
actual). Five say how the old text reads: `decimal_mark`, `zero_letter`, `backtick`, `old_glyph` and
`old_no_number`. A rule still checks each cell it covers. A moved key must agree where it lands, a
subtotal must be the sum of its printed parts within 0.1, and a region must hold no cell on the side
it says lacks one. A line or a rule that claims no difference fails the test. The word fixtures that
the test reads in CI hold each edition of cash and O-2, and of O-3 the four editions of FY2007 and
some later ones. A held test, which skips in CI, reads Table O-3 of each later edition from the
City's files and the archived envelopes (step 8, shape 2).

The blind reads of S8-I fill every cell line and each of the 96 rules with a crop. The four reports
of FY2007 add 73 cell lines and twelve rules. The read of 71 of the lines is the panel's first blind
read of `gpt-6.3-astra`. An Opus agent of the build read the two other cells, which the panel does
not read, and the words of the twelve rules, on the drawn pages. A cell line's read must bear
out its kind: `old_misread` must hold ours and neither the old text nor its number, `withheld` must
print the old text, and `null_reading` claims only that ours publishes no value, that a reviewed
reading with no value names the cell by its id, page and seen text, and that the line has a read.
The seen text is Textract's, and the read need not hold it. `corrected` claims that the record its
`review_id` names is of the cell, gives the line's value and holds the line's new text as its seen
text. Its read is the blind reader's and need not hold the value. A rule's
read must hold the words of its crop. Where Textract's word and the page differ, as `0-2` for
`O-2`, the test names the word and what the page prints, rule by rule. The labeled files
`labeled/qcmr_cash.tsv`, `labeled/qcmr_obligations.tsv` and `labeled/qcmr_personal_services.tsv`
hold 1,542 cells of 17 pages read blind, every layout of the three tables and scans among them, in
the precedent's fields with `caption` in place of `fund_caption`. The test ties each line by
under and row label to one row key, and by the caption bands and caption to one column whose
published caption is the last words of what the page prints over the cell. The words before it
must be a band (`Amounts in Millions`, `FISCAL YEAR 2012 YEAR TO DATE`), and the band, any year
the caption names and the month of a month's caption must agree with the cell's period. Then the
value must be ours. A blank read under a caption of the page's other grid stands for a cell our
table does not publish. Three lists of the test are the only other freedom, each entry looked at
on the page: the headings the page prints that our table holds no row for (`REVENUES`, over the
rows it names), and the labels and the captions Textract reads otherwise (`V.P.` for `V. P.`).

The page that settles each provisional description of the QCMR tables is in
`descriptions/qcmr.tsv` (step 8, S8-I, shape 17 of `docs/plans/step-08.md`). It holds one line for
each of the 16 columns that the prototype marks provisional: the prior year's actual in the
year-end form of Table O-2, and the columns right of Total in each form of the two cash grids. A
line names the table, the form, the column, the edition, the sha256 of the City's archived file and
a page. It gives the caption as the page prints it and the box of its words, the meaning in the
words of `measures.py`, such as `stated: kind=projection window=fiscal_year quantity=accruals` or
`derived: how=difference of=budget,total,accrued`, and the sum on the page that shows it. The sum
is an equation in column names, such as `estimate = total + accrued + not_accrued`, or a row that
is the sum of its components. The line also counts the rows that print the column and that the sum
holds on, and names who read it, with a note that says what the sum shows and what it leaves open.
Its test reads the page's word fixture and parses the page. The page must parse as the line's
form, the parse must bind the caption to the column, and the box must hold the caption's words
above the column's values. No row of the page may fail the sum within the table's own rounding
bound, through the check engine. The sum must relate the column to another printed cell. A
difference must be the sum as a linear relation, and a stated column must be an addend or the
result. A sum shows how a column adds and not always what it counts, so the note says which, and
the owner decides the rest before the release. A run under the standing go decides it as a
recorded call, which he reads in its digest (decision 53).

OCR words below the confidence floor need a reviewed reading before they lex as a number.

A column may list the words that OCR gives a dash the page prints (`ColumnSpec.ocr_dashes`, step
11, S11-C, decision 71). On an OCR page a cell of that column that holds one listed word and no
other is a `Dash`, over the floor or under it, with no record. A page with a text layer is never
read this way, and a dash word that the list lacks keeps the floor. The release's `printed` stays
the word that OCR read. Such a dash is faint when its word is under the floor or prints no dash, as
`:` does. A sum that reads a faint dash still runs, and it pins no number under the floor, proves no
correction and proves no cell of the panel. OCR can misread a number as a dash, and a sum of that
dash and a second faint cell could pass with both wrong. So `docs/evidence/step-11/scan_dashes.tsv`
names each of the 4,288 cells so read, with what OCR read, its confidence and the size of the bars
that the page prints there, and `test_every_scan_dash_is_a_dash_on_the_page` measures them again. It
also names the seven cells in which OCR read no word (decision 72, section 16.6), with no `read`.
Each is one bar or two on one line, 4 to 8.3 points wide and at most 1.4 high. A `PlusIfPrinted` or a `PlusLines` term
drops a dash with no value, and its result does not name the cell, so a table that lists such words
adds with `Plus`, under which that dash is a missing operand. Only the fund summary and the revenue
schedules of the Budget in Brief may list such words, and
`test_only_the_fund_statements_may_list_the_dashes_of_a_scan` holds that.

### 8.4 Acknowledgments

One TOML file per edition: `datadesk/data/acks/<dataset>/<stem>.toml`, where the stem is
`EditionKey.stem`, as `qcmr_2010_12_31`, since an edition id holds colons and Windows refuses a
colon in a file name (S7-G).

```toml
[[acknowledgment]]
id = "qcmr-positions-fy2011-q2-total-all-funds"
kind = "source_omission"
reason = "Publisher omission in the Month End Actual Total column. ..."
reviewed_by = "S7-G"
reviewed_on = 2026-12-11

  [[acknowledgment.expects]]
  doc_sha256 = "<64 hex>"
  check = "fund_split_actual"
  table = "qcmr_positions"
  row = "line=total_all_funds"
  column = "actual_total"
  residual = "-134"
  page = 35
  operands = [
    ["qcmr_positions", "line=total_all_funds", "actual_total", "26423"],
    ["qcmr_positions", "line=total_all_funds", "actual_general", "21995"],
    ["qcmr_positions", "line=total_all_funds", "actual_other", "4562"],
  ]
```

The kind `uncertain_reading` says that nobody knows why the sum fails, since it reads a number whose
reading is uncertain (decision 57). Only `datadesk panel sums` writes one (section 16.6). The gate
matches it as any other, and `refused_acknowledgments` stops an edition whose record has a kind that
does not fit the cells of its failure. A change of any operand reopens the failure.

An acknowledgment may also give a `root`, a name shared by the acknowledgments of one cause
across editions. TOML has no null, so a missing `root`, and the `residual` of a MISSING_TOTAL,
are left out. `load_acks` sorts the parts of `operands`, so a person may write them in any
order, and refuses an expectation with no `row` or no `column` (65-9).

Matching, in `match_acknowledgments`:

1. Index the failures (`FAIL`, `MISSING_TOTAL`) of the documents in scope by `FailureKey`. Two
   failures in scope with one key raise `ValueError`, since no expectation could tell them apart.
   The engine gives each instance its own key, and `CheckSet` and `run_checks` refuse the checks
   whose instances could share one (section 2.1), so reaching the raise is a bug (section 9).
2. An expectation in scope whose row key has an occurrence part is `refused` (change 6). An
   expectation of a document outside scope is in no list.
3. For each other expectation in scope, find the failure with that key. None found gives `unused`.
   A different residual, total page or `operands` tuple gives `mismatched`. Otherwise the
   expectation claims the failure.
4. A failure that one expectation claims is covered. One that two or more claim, in one
   acknowledgment or in several, gives `double_covered`.
5. A `BLOCK` failure with no claim is `blocking`. A `WARN` failure with no claim is in no list.
6. BLOCK findings in scope (parse, coverage, unused records) are carried as `findings`. The kit
   writes a finding's subject as `"<doc sha8>:<table>:<row key or label>"`, and a finding whose
   subject names a document holds that document's whole sha in `doc_sha256`. A finding is out of
   scope only when its `doc_sha256` is not a sha in scope, so a file whose sha opens with the same
   eight characters as the gate's stays out (step 8, S8-A, 67-3). A BLOCK finding that names no
   document blocks every gate.
7. `Gate.passed` only when all six lists are empty. One gate is computed per (dataset, edition),
   with `scope` set to that edition's document shas (change 17).

An expectation's operands are the total and then the parts in sorted order, each as the `str` of
its table, its row key, its column, and its printed `Decimal` in fixed point, such as `"-134"`, or the value
of its `CellKind`, such as `"blank"`, when it has none. The value keeps its printed sign, and a
subtrahend is not negated. Failures and expectations sort by a key that puts a `None` row or
column first, since `FailureKey` orders its fields as they are and cannot compare `None` with a
`RowKey`. An expectation with a `None` row or column matches no failure the engine gives.

Why the key does not shift. Every part of `FailureKey` comes from something printed or declared:

- the file hash;
- a check id written by a person;
- a table instance from a printed banner;
- a row key from the schema or grammar, never from print order outside a list table;
- a column name from the era.

A re-extraction that moves rows, a new extraction tool version or a change to lane geometry
leaves the key alone (QCASH-Q48, SUPOP-Q41, VAL-Q44). A change that alters the value alters the
residual, and the acknowledgment stops matching (QCASH-Q47, MCITY-Q47). A property test adds
unrelated rows above a failing row and asserts the gate is unchanged (from B).

Moving the 215 old records. `datadesk acks migrate <file> --reviewed-by <name>` reads an old
layout file with `load_legacy_acks`, parses and checks every edition as `datadesk check` does,
then calls the pure function below for each record and prints the proposed files with
`render_migration`. A person reviews each proposal against the page before it becomes a file.
The 14 old records of the tax families do not move this way: `load_legacy_acks` refuses their file
as `legacy_bad_value`, and their acknowledgments are written from the failures of the new checks
(step 10).

```python
def propose_rekey(old: LegacyAck, checked: Sequence[CheckedEdition], reviewed_by: str,
                  reviewed_on: date) -> Rekeyed | Unmatched | Unchecked: ...
    # finds the checked edition of the record's dataset and period end (Unchecked when none),
    # then each failure whose residual is an old residual, whose total is on one of the old
    # pages in the whole report, and whose total's row label matches the old label pattern. A
    # pattern that no label matches whole is the first line of a label that wraps, and names each
    # row whose label starts with it (step 9, S9-D). The id names the quarter, or the month of a
    # monthly edition.
    # One wrong cell fails each check that reads it, so one residual can name several failures.
    # Rekeyed holds one Acknowledgment that expects each failure, as ExpectedFailure.of writes
    # it, and the old residuals that no failure has; Unmatched is a record none of whose
    # residuals a failure has
```

The old cut files held a table's pages alone, in order, so cut page n is the table's nth page
in the whole report, and `propose_rekey` reads it from the table's pages. That replaces the
`page_map` and the `ArchiveIndex` of the first signature, and the checked edition replaces the
bare report, since a label pattern is matched against the table's rows (S7-G).

Old fingerprints and ordinals are not read, so the 102 inert records migrate like the rest
(VAL-Q43). The 63 August 2026 dash records do not migrate: they become one `DashRule`
(VAL-Q47). The 34 decimal repairs (33 FY07 Q3 cells and FY08 Q1 "69,2") become `ReviewedReading`
records, since no format inserts a decimal point (QCASH-Q21). The panel rule puts one in a cash
number (decision 61, section 16.6).

## 9. Errors

A problem in the documents is a returned value. An exception means input the command refuses, a
failed effect, a bug or the operator's stop, a `KeyboardInterrupt`.

| Situation | Kind | Who handles it |
|---|---|---|
| Table pages not found, two page runs, era not chosen, a page that binds no columns or other columns than page 1 | `Failed` with findings; the table stops | gate; the owner fixes a band rule, an era or a note |
| Unknown, ambiguous, duplicate or missing row | `Finding` (BLOCK); the parse continues | gate; the owner adds a label, a schema row or a registry alias |
| A rule needs bold on a page without style | `Finding` (BLOCK) `style_unavailable` | the owner scopes the rule by era |
| Unreadable cell, or an OCR value under the confidence floor, without a reading. A dash whose word its column lists for a scan is neither (section 8.3, decision 71) | `Finding` (BLOCK) `unreadable_cell` | the Build agent reads the cell from a 200 dpi crop and writes a `ReviewedReading`, and the owner checks the sheet that `datadesk readings` draws before the release (decision 30); or a `WordSourcePlan` |
| A value cell of a printed column with no word | `Finding` (BLOCK) `blank_cell` | the Build agent looks at the page and writes a `BLANK_CELL` note when the page prints the cell blank (QPOS-Q21, 68-2) |
| Stale or refused reading (the text in its box changed, or the reading breaks section 16.2) | `Finding` (BLOCK) `stale_reading` or `reading_refused`; a cell under the floor stays `Unreadable` | the Build agent reads the crop again |
| A `HEADER_MISREAD` note that no other page of its run proves, or whose own page is no scan that reads its words once in its header (section 3.2) | `Finding` (BLOCK) `header_note_unproven` | the Build agent looks at the page and fixes or removes the note |
| A `LABEL_UNREAD` note, or a record that saw no word, whose box is on no scanned page or holds a word that OCR read (section 3.2) | `Finding` (BLOCK) `unread_place_unproven` | the Build agent looks at the page and fixes or removes the record |
| A `LABEL_UNREAD` note whose words are not the whole label of the row it names | `Finding` (BLOCK) `label_note_unproven` | the Build agent looks at the page and fixes the note's box or its row |
| A corrected cell that is the total of a failure, that a `MISSING_TOTAL` reads, or that a `WARN` failure reads as a part with no exact proof; or one that changes a digit, or keeps its digits in a column that declares no decimals, and that no passing check of its own proves (section 16.4) | `Finding` (BLOCK) `unproven_correction`, before any acknowledgment is matched (decisions 36, 42 and 49) | the owner reads the crop again |
| An untested cell that no sum reads, that a failure, an acknowledged one too, or a result with no value reads, that an exact sum reads, that a sum tells from the value OCR read, or that shares one sum with two others (section 16.5) | `Finding` (BLOCK) `refused_untested_reading`, before any acknowledgment is matched (decision 51) | the owner reads the crop again: a sum that tells the two values apart asks for a correction |
| A cell that the panel graded `proven` whose value no sum that stands alone proves any more, against the record's other candidates (section 16.6, clause 6) | `Finding` (BLOCK) `refused_panel_reading`, before any acknowledgment is matched (decision 52) | a Build agent runs `datadesk panel decide` again and writes the record it prints |
| An acknowledgment of the kind `uncertain_reading` on a failure that reads no uncertain cell or has no residual, or one of another kind on a failure that reads an uncertain cell | `Finding` (BLOCK) `refused_acknowledgment`, before any acknowledgment is matched (decision 57) | a Build agent runs `datadesk panel sums` again and puts in the records it prints |
| A release with a panel row and no approval of the score page as it is now | `Finding` (BLOCK) `panel_not_approved`, from `approval_problem`; `--publish` exits 1 and a dry run prints it (decision 52) | the owner reads the page and approves it |
| An uncertain panel row whose other candidates no record gives | `ReleaseBlocked` with `panel_candidates_missing` (decision 52) | a Build agent puts the record back, or the owner's own record replaces it |
| A number that OCR read under the floor, in Table O-2, Table O-3 or a cash table, that no exact BLOCK check pins: no passing check with a bound of zero reads it with every other cell sure, a reading, a correction or pinned. A faint dash is not sure (section 8.3) | `Finding` (BLOCK) `unpinned_value` (decision 46) | a reading of the cell |
| Unused record of any kind | `Finding` (BLOCK) `unused_record` | the owner removes or fixes it |
| A declared page of a scan with no archived OCR envelope | `Finding` (BLOCK) `ocr_missing` on its edition alone | the owner runs `datadesk ocr --spend`, or `--saved` for a page that the old repo paid for |
| An archived OCR envelope that its page refuses | `IntegrityError` | stop; never read again |
| Declared check with no evaluation, or a total with an Amount and no parts | `Finding` (BLOCK) | the owner fixes the declaration or the schema |
| Arithmetic failure | `Result` in the report; blocks its edition through `Gate` | the owner acknowledges after reading the page; for a failure that reads an uncertain cell, `datadesk panel sums` writes the record, and the release names the sum (decision 57) |
| `MISSING_OPERAND` | `Result`; never blocks; a check that is all missing on a table is a BLOCK (Codex review) | listed; cells stay `unchecked` |
| Registry `Unknown` in a grammar table | `Finding` (WARN) | listed |
| Printed period mismatch at fetch | `Rejection` in the plan | the watch or fetch pull request shows it |
| Key or entity change between releases | `RowDiff.key_changed` or `entity_changed`; blocks without `--accept-diff` | the owner reviews the diff |
| `Table` or `RowSchema` invariant violated in `__post_init__` | `ValueError` | a bug: a loader or `assemble` should have produced a finding |
| HTTP, S3 or Textract error | `EffectError` from the adapter | the executor tries the same plan item three times in all, then stops; index and pointer are written last, so nothing is half committed. A `PreconditionFailed` is not an `EffectError` and is never tried again |
| Hash mismatch on staged or downloaded bytes | `StagingCorrupted`, `IntegrityError` | stop; never retried silently |

Where this table names the owner, a run under the standing go does the work as a recorded call
and lists it in its digest (decision 53, `CLAUDE.md`). Two rows stay his in every run: a paid
`datadesk ocr --spend`, and a key or entity change. They are stops 1 and 5. Once the panel piece
is released, a reading of the panel needs no sheet check of his in any release (decision 52).

Findings are collected per line (change 19). A page-level failure stops its table, because
nothing below it can be read. A line-level problem becomes a finding and the parse continues, so
one run shows every problem in an edition.

A core function may catch the exception a library raises on bad input, to return a finding or a
code for that input. `document_finder.parse` returns the `ValueError` of `json.loads` as the
BLOCK finding `listing_unreadable`, and `_printed_date` catches the `ValueError` of `date`, so
`qcmr_period` returns `period_unreadable`. The loaders of `datadesk.shell.loaders` do the same in
the shell: `load_catalog`, in `datadesk.shell.loaders.catalog`, returns the `TOMLDecodeError` of
`tomllib` as the BLOCK finding `catalog_not_toml`, and any other `ValueError` or `RecursionError`
of `tomllib` as `catalog_bad_value`. `checkedtables` catches no exception. The shell catches
effect exceptions. Reading text is an effect, so the `UnicodeDecodeError` of a checkout file, a
saved `responses.tsv` or a listing body that is not UTF-8 is an effect exception, and the shell
turns it into a finding or a stop. The shell turns a core exception into a finding in two
places. A loader reads the `ValueError` of a core value's rule, such as an alias that names no
table, as a bad_value finding of its record. `parse_index` raises on an index file it cannot
read, and `gather_repo` returns that as the BLOCK finding `index_unreadable`, because the file is
input from the checkout (section 4). A `KeyboardInterrupt` is the operator's stop, wherever it is
raised, and is not a bug. Any other exception that escapes the core is a bug and fails the
command.

`fetch` catches every exception raised after the settings load, while it builds `Deps`, runs the
fetch or prints the plan. `fixture` does the same while it builds its ports, writes the fixtures
or prints their paths, `glyphs` while it builds its ports, reads the files or prints the
records, `crops` while it reads the working directory, builds its ports, writes
the images or prints their paths, and `readings` while it reads the working directory, builds
its ports, writes the sheets or prints their paths. `check` and `release` do the same while
they read the working directory, build `Deps`, parse, check, plan, publish or print, and `ocr`
while it builds its ports, plans, calls Textract, puts an envelope or prints. The `datadesk` script exits with these
codes for these reasons.

- **0.** A run that ends normally, or help.
- **2.** A usage error. typer and click write it on stderr.
- **1.**
  - A refused input (a `MissingSettings`, a saved folder that `SavedHttp` refuses, a
    `FetchStopped`, a `FixtureStopped`, a `GlyphsStopped`, a `CropsStopped`, a
    `ReadingsStopped`, a `CheckStopped`, a `ReleaseStopped`, an `OcrStopped`, or a release id or
    accepted sha that is not one), an `EffectError`, an `IntegrityError`, a `StagingCorrupted`
    or, from `fetch`, `ocr` and `release`, a `PreconditionFailed`. The command writes a message
    on stderr.
  - From `check`, an edition whose gate does not pass, and from `release`, a blocked plan. The
    command prints the gates or the plan on stdout.
  - Any other exception that the command catches, a `KeyboardInterrupt` included. The command
    writes its traceback on stderr through `hide_keys`. A checkout file that cannot be written
    ends here, as it did under `argparse`.
  - A bug before the settings load. Python prints its traceback.
  - One of typer's own ends. Runs showed two: `_DATADESK_COMPLETE` set to a non-empty value,
    which runs no command because shell completion is off, and `Aborted!` after an `EOFError`.
- **130.** A `KeyboardInterrupt` that the command does not catch, such as one before the
  settings load.

`main` returns the integer code of a `SystemExit` that reaches it. It lets any other exception
propagate.

From the settings load on, everything `fetch`, `fixture`, `glyphs`, `crops`, `check`, `ocr` and
`release` print passes through `hide_keys`.
Before it, no key is loaded.

Help is `--help` alone. typer adds no `-h`, and click takes no abbreviation of an option, so `-h`
and `--sav` are usage errors. Under `argparse`, at `36807de`, `-h` printed help and `--sav` was
read as `--saved`.

## 10. Caching and determinism

Words are cached because extraction is slow and OCR costs money. There is no staleness graph.

| Cache | Key | Value | Where |
|---|---|---|---|
| Words, text layer | `sha256(codec format number, doc sha, page set, tool string)`, a `WordKey`, whose tool string holds the sha256 of the file's glyph names when it has any | encoded `Document` | `LocalCache`; optional shared copy in the object store |
| OCR responses | `ocr/<sha>/<page>/<sha256 of [config, turn]>.json` | the envelope of one raw Textract response (section 4) | private archive bucket, permanent (it costs money), written once |
| Words, OCR | `ocr_word_key(page)`: `sha256(codec format number, doc sha, [page], tool string)`, whose tool string names the config, the turn and `OCR_WORDS` | encoded `Document` of one page, decoded from its envelope | `LocalCache`, beside the text layer's words |
| PDFs | doc sha | bytes | the archive bucket, private at step 3, where the step that first needs a public read decides whether they get a public copy; git-ignored local copy |
| Reader downloads | file sha | bytes | `phillyledger` cache dir |

The parse-result cache, and the code tree sha its key held, are dropped (section 18.4), so every
run parses every table from cached words. The tool string carries the extraction library version
and options, so the cache cannot serve words from another extractor.

Determinism rules:

- Findings sort by `Finding` order and results by `FailureKey`.
- Money and counts are `Decimal`, from text. No float reaches a value, a residual or a bound.
  Residuals in TOML are decimal strings.
- `release_id` and `created_at` are arguments.
- A file of release rows holds them sorted by the release key, `(dataset, edition_id, table,
  table_instance, row_key, column)`, the key of `diff_rows`, and its encoder refuses two rows of
  one key. So the bytes depend only on the set of rows, and a file does not keep the order in
  which a table prints its rows.
- Parquet is written with a fixed Arrow schema, where a dataset's `value_places` alone sets the
  digits after the point of the `value` field, zstd, dictionary encoding off, no statistics, a
  pinned writer version and no timestamps in metadata. Its key-value metadata holds the Arrow
  schema alone. CSV uses `\n`, UTF-8, quoting only when needed. In the CSV a value has one text
  form: a decimal in plain digits with no trailing zero after the point and "0" for zero, a date
  as `2024-06-30` and a bool as `true` or `false`. So equal rows give equal bytes, a value of
  `Decimal("1")` and one of `Decimal("1.0")` alike.
- JSON (index, manifest, plans) is rendered with sorted keys and no whitespace variation.
- A test runs `plan_release` twice on equal inputs, built apart and given in another order, and
  compares plans and blobs byte for byte. Two more processes, under `PYTHONHASHSEED` 1 and 2, plan
  the same inputs and must give the same shas, since two calls in one process share one hash order.

## 11. Tests

### 11.1 Layers

| Layer | What | Needs | Runs |
|---|---|---|---|
| `checkedtables` unit | every pure function, on pages built by `testing.page_from_text` | nothing | every commit |
| `checkedtables` property | lexer, line grouping, ink ledger, engine, matcher invariants (Hypothesis) | nothing | every commit |
| `checkedtables` shape | parameter rules, field snapshots, relation and note lists, size budget | nothing | every commit |
| `datadesk.core` unit | listing parsers, period readers, `plan_watch`, `plan_fetch`, `plan_parse`, registry lint, vintage, release plan | literal strings and values; the release plan's tests also build checked editions of Table P-1 from the word fixtures and the data folder, through a helper under `packages/datadesk/tests/core` | every commit |
| Table fixtures | each table parser on frozen word fixtures of real pages | fixture modules (Python values) | every commit |
| Records | every TOML record loads, every ack and reading is used, lint passes | the data directory, read by a shell-side conftest | every commit |
| Adapter contracts | each port's fake and real adapter pass the same tests | network or MinIO for some real ones | every commit for an adapter that needs neither, such as `http_saved` and `pdf_pdfplumber`; nightly and before release for the others |
| Corpus | every archived edition parses and its gate passes | the archive | before release |
| Canary | one full run from bytes to a published release (section 11.5) | fakes and the word fixtures of two editions; the two held reports of those editions | every commit; the held reports' form skips in CI |
| Purity | AST scan of `checkedtables`, `datadesk.core` and `phillyledger.manifest` for `open`, `print`, `input`, `.now()`, `.today()`, `.utcnow()`, `os.`, `random`, `time.`, `builtins`, `__import__`, and mutable module state: a module-level assignment of a list, dict or set display, a comprehension of one, or a call to `list`, `dict`, `set` or `bytearray`. The scan also fails every relative import, and every import from outside the package that the import pin below does not hold | nothing | every commit |

The core suites run under `pytest-socket` with sockets disabled and an empty temporary directory
as the working directory (from A). Word fixtures of real pages are generated once by
`datadesk fixture <sha> <pages>` into
`packages/datadesk/tests/fixtures/words/<series>_<YYYY_MM_DD>_p<n>.py`, with `_<stage>` before
`_p` when the stage is not `none`, so page 35 of `qcmr:2022-09-30:none` is
`qcmr_2022_09_30_p35.py`. Each is the Python module that `render_fixture` writes (section
3.2), so importing one is not I/O. The command takes pages as `35,36`, sorted and each read
once, names the files by the indexed edition of the sha, and reads the words through the word
cache under the key of those pages. It stops before it reads the PDF for a sha that is not 64
lowercase hex characters, pages that are not such a list, a checkout it cannot read, a sha the
index lacks, and a file of that name that names no sha or another sha in its `SHA` line, since
two versions of one edition share a name. It leaves that file as it was. ruff and prek leave the
folder alone. `test_each_word_fixture_regenerates_byte_identical` writes every fixture again
from the PDFs in the folder that `DATADESK_HELD_PDFS` names and compares the bytes. It skips
when the variable is unset, as in CI.

pytest-socket replaces only the names `socket.socket`, `socket.getaddrinfo` and
`socket.gethostbyname` and lifts its block before fixture finalizers run, so an audit hook in the
root `conftest.py` also refuses the `socket.__new__` and resolver audit events unless the running
test carries the `enable_socket` marker. Each core test module also starts in its own empty
folder, so a module-scoped fixture never sees the checkout.

The pure packages import from outside themselves only by name. `tests/test_purity.py` pins, for
each pure package, every `module.name` pair that it imports, and the test fails when the pairs in
the source differ from the pin in either direction. The scan reads each file as the importer
does, coding cookie included. An import statement that binds an outside module, a star import
from outside, and a pinned name that is itself a module all fail, so no import, read as written,
gives pure code a module object from outside. A star import from outside fails whatever the pin
holds. `checkedtables` counts its own modules as inside. `datadesk.core` counts its own modules and
`checkedtables` as inside. `phillyledger.manifest` counts itself as inside, and imports the
standard library alone. A name taken from an outside module counts as inside when its full name
is at or under an inside name, as `from datadesk import core` is. A relative import fails, inside or
out. Python resolves it through the module global `__package__`, which source can rebind, so pure
code imports by absolute name. The scan reads source as written. Source that changes a module global
at run time, such as `__path__`, can still make an absolute import bind another module, and a static
scan cannot see that change. The note "The pure packages can still reach effects the gates do not
name" in `docs/plan-notes.md` lists the routes found, and review reads for them. The modules each
package imports from are a closed list, given below. A pull request that imports from a module
outside the list changes the list and the pin together.

| Package | Outside modules it imports from |
|---|---|
| `checkedtables` | `collections.abc`, `dataclasses`, `datetime`, `decimal`, `enum`, `re`, `statistics`, `typing` |
| `datadesk.core` | `collections`, `collections.abc`, `csv`, `dataclasses`, `datetime`, `decimal`, `enum`, `hashlib`, `html.parser`, `io`, `itertools`, `json`, `phillyledger.manifest`, `pyarrow`, `pyarrow.parquet`, `re`, `types`, `typing` |
| `phillyledger.manifest` | `collections.abc`, `dataclasses`, `datetime`, `enum`, `json`, `re`, `types`, `typing` |

libarrow, the C++ library under `pyarrow`, reads settings of its own from the environment, such
as `ARROW_DEFAULT_MEMORY_POOL` and `OMP_NUM_THREADS`, which no scan or spy of Python code sees,
and decision 26 keeps the Parquet encoder in the core with those reads as its named exception.

### 11.2 Property tests

- Lexer round trip: any `Decimal` with k decimals, printed with commas, parentheses, a leading
  minus or a dollar sign, lexes back to itself.
- An `Amount`'s digits are the digits of its words, always.
- Every word lands in exactly one line.
- No ink lost (from A). On any generated table page, every word ends in exactly one place. That
  is a header line, a cell or the label of an assembled row (a prefix included), declared
  furniture, or a stray-word, unknown-row, ambiguous-row, style-unavailable, unkeyed-row,
  continued-heading or duplicate-row finding.
- A total row is never one of its own parts, for every `RowSel` case.
- Every TOTAL or SUBTOTAL row in an assembled table has children or holds no Amount. The one
  exception is a row that a declared `ColumnSum` or `CellsEqual` names as total.
- Adding unrelated rows above a failing row leaves the gate unchanged (from B). This is the shift
  that broke ordinal keys.
- Permuting acknowledgments or results leaves the gate unchanged.
- `read_grammar` keys are unique, and every parent exists, for any row sequence under `Unique()`.
- Under `Occurrences`, numbering depends only on labels in print order inside the block.
- `checks_for` and `cross_checks` give the same `CheckSet` when every `Amount` in the input
  tables is replaced by another value (section 5 rule; R3).
- Catalog test, for every table in `TABLES`, every era, and every scope the era allows (each
  stage, each window, a cutoff before and after the period end, optional columns printed and
  absent):
  - every money, count, percent and text column has exactly one `MeasureSpec`, and every `RowMeasure`
    names a declared row and column, so the two lists cannot drift (R3). A text column's is
    `NotPublished`, since a release row holds no text (step 11);
  - no two published columns of one table have the same `description`. This is the test the old
    repo would have failed for O-2's three columns under `budget_estimate` (QOBL-Q34). The one
    exception is an annual column whose `MeasureSpec.repeats` names the monthly column it
    prints again, under an exact BLOCK check that holds the two equal on every row it meets: a
    `RowSum` of one part or a `CellsEqual` of the two cells of one row (step 8, S8-A, shape
    11);
  - every operand in a `Derived.of` is a published column of the same table, and where a
    `RowDifference` or `Ratio` check names the column as its `result`, the check's operands are
    the same columns in the same order (minuend then subtrahend, numerator then denominator),
    and the relation fits `Derived.how`: a `RowDifference` result is a `DIFFERENCE` and a
    `Ratio` result a `RATIO` (step 8, S8-A, 64-8);
  - every published derived column is dated: `dated_as` raises for none, on a row that no
    override meets and on each row that a set of overrides can meet together;
  - every `Dim.FUND` value is a registry fund id or `ALL`, and other dimension values come from
    `DIM_VALUES`;
  - every list member has a line in `DEFINITIONS`, and every `Quantity` member is used by at
    least one table.

  Step 5 builds the rules that read one table as one function, `catalog_problems` in
  `tests/test_table_catalog.py`, which returns its complaints. Beside the rules above, it
  requires each caption, group, signature and excludes regex to compile, each `decimals` to be
  None or at least 0, and a percent change, ratio, share or annual growth to have the unit
  `percent`, as the prototype did. `packages/datadesk/tests/core/test_vocab.py` holds the rule on
  `DEFINITIONS`. Step 6 adds the rule on a check's operands. For it `catalog_problems` calls
  `checks_for` with the era's name and each scope's period, and reads a `FirstPresent` operand
  as the first of its columns that the scope prints, as section 8.2 resolves it. Step 8 (S8-A)
  gives the rules each edition's declared rows, from `data/rows/<table>.toml` through
  `schema_for`; a table read by a grammar declares none, so any override of it is a problem.
  Every `RowMeasure` names a declared row, and on each declared row that an override meets the
  description, operand, unit and check rules run again on the specs that `measure_for` gives
  there, so an override can break no rule that the columns keep (F080, 64-2). A problem found
  there alone says its row. Two overrides of one column still disagree on a key part. One rule
  waits: "every `Quantity` member is used" holds only once the last table is built.

### 11.3 Example tests

```python
def test_bare_integers_never_join() -> None:                       # QPOS-Q27, VAL-Q21
    cell = lex_cell(words("12", "345"), COUNT_COLUMN, SourceKind.TEXT_LAYER)
    assert isinstance(cell, Unreadable)


def test_transliteration_refuses_a_digit_swap() -> None:           # H1, QCASH-Q22
    assert transliteration_ok("1o4.o", "104.0")
    assert transliteration_ok("2918", "291.8")
    assert not transliteration_ok("65.8", "85.8")
    assert not transliteration_ok("77,500,000", "7,500,000")


def test_police_lesson_missing_column_is_a_binding_finding() -> None:   # SUPOP-Q14
    page = page_from_text(REVENUES_PAGE_WITHOUT_PERCENT, sha=SHA, page=1)
    layout = Layout(supp_revenues.TABLE, supp_revenues.ERAS, BODY)
    cut = cut_pages(layout, (page_lines(page),), date(2021, 6, 30))
    assert isinstance(cut, Finding) and cut.code == "column_unbound"


def test_unevaluated_check_blocks() -> None:                       # MSCH-Q14, change 1
    report = run_checks([table_without_column("remaining")], [checks_naming("remaining")])
    assert [f.code for f in report.findings] == ["check_not_evaluated"]


def test_the_grand_total_of_fy2010_water_adds_its_three_category_totals() -> None:  # change 2, R1
    assert child_keys(table(77)) == [str(category_total(category)) for category in CATEGORIES]


def test_bold_rule_on_a_scan_blocks() -> None:                     # change 5, BIB-Q21
    matched = read_grammar(cut_rows(page_from_text("#ocr\n" + SCHEDULE, sha=SHA, page=1)),
                           bib_revenue_schedule.TEXT_GRAMMAR)
    assert "style_unavailable" in {f.code for f in matched.findings}


def test_ack_on_an_occurrence_key_is_refused() -> None:            # change 6
    gate = match_acknowledgments(REPORT, [ack(row=RowKey.of(label="acme", occurrence="2"))], SCOPE)
    assert gate.refused and not gate.passed


def test_positions_fy2011_q2_fails_on_opa() -> None:               # QPOS-Q18, real-word fixture
    parsed = qcmr_positions.parse(FY2011_Q2_P1, context(FY2011_Q2))
    assert isinstance(parsed, Parsed)
    report = run_checks(parsed.tables, [qcmr_positions.checks_for("p1_ten_columns", FY2011_Q2.period)])
    [failure] = [r for r in report.failures()
                 if r.key.check_id == "all_funds_total" and r.key.column == "actual_total"]
    assert failure.residual == Decimal("-134")


def test_plan_watch_is_idempotent() -> None:
    plan = plan_watch(CATALOG, LISTINGS, INDEX, date(2026, 11, 22))
    after = add_versions(INDEX, versions_for(plan))
    assert isinstance(after, ArchiveIndex)
    assert plan_watch(CATALOG, LISTINGS, after, date(2026, 11, 22)).fetch == ()


def test_release_bytes_are_deterministic(tmp_path: Path) -> None:   # five editions, two datasets
    children = {seed: under_hash_seed(seed, tmp_path) for seed in ("1", "2")}
    pairs = {"first": (first_inputs_a, first_inputs_b), "next": (next_inputs_a, next_inputs_b)}
    releases = []
    for inputs_a, inputs_b in pairs.values():          # no previous release, then first()'s rows
        a = planned(plan_release(inputs_a()))
        b = planned(plan_release(inputs_b()))         # built apart, in another order
        assert dict(a.blobs) == dict(b.blobs) and a.plan == b.plan
        releases.append(digests(a))
    for seed, child in children.items():
        out, err = child.communicate(timeout=600)
        assert loads(out) == releases, f"PYTHONHASHSEED={seed}"
```

### 11.4 Library shape tests (from B)

These are the guard against regrowth. A change to the kit's shape fails a test, so it is a
visible and reviewed act (change 10).

```python
# checkedtables/tests/test_library_shape.py
def test_no_bool_parameters_and_at_most_four() -> None:
    for fn in public_functions(checkedtables):
        params = list(inspect.signature(fn).parameters.values())
        assert len(params) <= 4, fn.__qualname__
        assert not bool_parameters(fn), fn.__qualname__


def test_kit_dataclass_fields_are_pinned() -> None:
    assert {cls.__name__: field_names(cls) for cls in kit_dataclasses()} == FIELD_SNAPSHOT


def test_bool_fields_are_page_facts_only() -> None:
    assert bool_fields(kit_dataclasses()) == {("Word", "bold"), ("RawRow", "bold"),
                                              ("Column", "printed")}


def test_closed_lists_are_pinned() -> None:
    assert [c.__name__ for c in get_args(Check)] == ["RowSum", "RowDifference", "ColumnSum",
                                                     "ChildrenSum", "Ratio", "CellsEqual"]
    assert [c.__name__ for c in get_args(CellRef)] == ["CellSel", "FileCellSel"]   # S8-E
    assert [c.__name__ for c in get_args(RowSel)] == ["AllRows", "Keys", "Kinds", "AdditiveRows",
                                                      "Has", "Except"]
    assert [d.value for d in Density] == ["dense", "sparse"]            # step 8, S8-A
    assert [k.value for k in AckKind] == ["source_arithmetic", "source_typo", "source_omission",
                                          "layout_exception", "uncertain_reading"]
    assert [k.value for k in NoteKind] == ["printed_period", "cutoff", "header_misprint",
                                           "drop_line", "header_illegible", "header_misread",
                                           "blank_cell", "label_unread"]
    assert [k.value for k in PeriodRefusal] == ["period_unreadable", "period_ambiguous",
                                                "period_not_a_quarter_end"]
    assert [k.value for k in Refusal] == ["content_alias", "superseded_sha_relisted",
                                          "listed_before_current", "period_mismatch",
                                          "period_unsupported", "held_sha_differs",
                                          "versions_out_of_order", "supersedes_outside_edition",
                                          "two_current_versions", "broken_chain"]
    assert [k.value for k in SkipReason] == ["infographic", "unrelated", "not_a_quarter_end",
                                             "unstaged", "not_a_month_of_its_page",
                                             "names_no_period"]
    assert [r.value for r in UnreadableReason] == ["not_a_number", "two_tokens", "sign",
                                                   "percent_sign", "grouping", "decimals",
                                                   "font_code", "reviewed_null",
                                                   "low_confidence"]
    assert [v.value for v in Values] == ["any", "present", "absent"]
    assert [s.value for s in Style] == ["any", "bold", "not_bold"]
    assert [k.value for k in Kind] == ["actual", "budget", "projection"]
    assert [v.value for v in Version] == ["none", "adopted", "revised", "proposed", "target"]
    assert [w.value for w in Window] == ["month", "quarter", "fiscal_ytd", "calendar_ytd",
                                         "fiscal_year", "calendar_year", "tax_year"]
    assert [h.value for h in How] == ["difference", "percent_change", "ratio", "share",
                                      "annual_growth"]
    assert [d.value for d in Dim] == ["fund", "residency", "tax_base"]
    assert [q.value for q in Quantity] == ["obligations", "expenditures", "encumbrances",
                                           "not_financed", "encumbered_authorizations",
                                           "authorizations_merged", "cash", "budget_basis",
                                           "accruals", "not_accrued", "vouchers_payable",
                                           "mergers", "transactions", "accounts"]
    assert [p.value for p in VintagePolicy] == ["all_vintages", "newest_covering",
                                                "current_column"]
    assert [p.value for p in Proof] == ["arithmetic", "ocr_arithmetic", "acknowledged",
                                        "unchecked"]
    assert [b.value for b in BoundBy] == ["caption", "position", "declared"]
    assert [s.value for s in EntityStatus] == ["linked", "unknown", "none"]


def report_budget() -> None:                    # printed in CI and in the PR; never fails the build
    print(f"checkedtables: {source_lines(checkedtables)} lines (budget 3,800), "
          f"{len(public_names(checkedtables))} public names (budget 140)")
```

`bool_parameters` names each parameter whose annotation is `bool` or a union with `bool` as a
member, so `flag: bool | None` and `flag: Optional[bool]` fail as `flag: bool` does. It
evaluates each parameter's annotation in the function's module, a quoted one and a quoted member
such as `Optional["bool"]` included, and never the return type. A name that does not resolve at
run time, such as one imported only under `TYPE_CHECKING`, stands for an unknown type, so it
raises nothing and a `bool` beside it in a union still counts. A `bool` inside another type, such
as `tuple[bool, ...]`, does not count. A method's bound first parameter does not count toward the
four. `public_functions` reads each function and class, once, that a public name in a public
module reaches, when its `__module__` is the scanned module or a module under it, private modules
included. A public class's methods, and its `__init__` when it is not a dataclass, include those
it inherits from a base class in the scanned package, private or not, each read once as the class
resolves it, without `self`. A base outside the package, such as `object`, `Enum` or `Exception`,
adds nothing. A dataclass's generated constructor stays out, because the two field tests pin its
fields and allow the `bool` fields `Word.bold`, `RawRow.bold` and `Column.printed`. Each is a fact
read from the page. `RawRow.bold` joined at step 5 (decision 20), and `Column.printed` joined
with `Column` at step 5.

`NoteKind` lives in `datadesk`, but its list is pinned in the same test file. A new kind of
per-edition switch is then as visible as a new kit field (R1). The six vocabulary lists are pinned
the same way, so a new word for a column is a reviewed change with a definition, never a string
typed into one table module. So are the four lists that step 6 adds: `VintagePolicy`, `Proof`,
`BoundBy` and `EntityStatus`. The `*_common` family modules in `datadesk` run the first test too.

### 11.5 Contract tests

One suite per port, run against the fake and the real adapter:

| Port | Fake | Real |
|---|---|---|
| `ObjectStore` | dict store | S3 API via MinIO. The real half reads its target from `DATADESK_CONTRACT_S3_ENDPOINT_URL`, `DATADESK_CONTRACT_S3_ACCESS_KEY_ID`, `DATADESK_CONTRACT_S3_SECRET_ACCESS_KEY` and `DATADESK_CONTRACT_S3_BUCKET`, and skips with a message naming them when one is unset, as in CI |
| `Http` | replays recorded responses | `http_saved` on a folder the test writes, every commit; from step 13, one phila.gov listing, nightly |
| `PdfReader` | none needed | `page1_text`, `words` and `render` on PDFs the test builds: a text page, an image page, pages with a box the libraries cannot read or a rotation that is not an integer, a text layer with bold words in two sizes, drawn lines with thin and thick rects, a page turned by `/Rotate 90`, pages whose glyphs run up the page on `/Rotate` 0 and 270 and down it on `/Rotate` 0, which read as the same page with `/Rotate` set to the frame and render like it outside the word boxes, pages with two, half or more than half of their glyphs turned, or with none, a page with no glyph drawn with each turn, which draws as the page with `/Rotate` set to its frame, `/Rotate 270` with a quarter turn among them, and pages of a coded font with a map and with none, upright, turned and in a form, read with names and without |
| `OcrService` | returns archived responses, keyed by the page's PNG | the first page that a `TablePages` record of Table P-1 declares, one of the 52 of step 7, through `run_ocr`, archived in the archive bucket. It skips with a message that names the four `DATADESK_R2_*` and three `DATADESK_TEXTRACT_*` variables when one is unset, as in CI, and with one that names `DATADESK_CONTRACT_TEXTRACT_SPEND` unless that variable is `1`. Only the run the owner approves sets it, on its command line: `DATADESK_CONTRACT_TEXTRACT_SPEND=1 uv run --env-file .env pytest packages/datadesk/tests/shell/test_ocr_service_contract.py`. It reads the archived envelope instead of calling Textract when the page's key holds one |
| `GitHost` | records the plan | a sandbox repository, before release |
| `LocalCache` | dict | temp directory |

The canary runs `fetch` of two pinned PDFs from the fake HTTP; from build step 13 it begins with
`watch` on a recorded listing. It then runs `parse`, `check` and `release` into a
fake store and compares the manifest with a golden file. It has two forms, since PDFs are not in
git (step 6 plan, shape 15). The first runs on every commit. It copies the data folder with an
empty index, fetches two stand-in files from the fake HTTP, and reads the word fixtures of
`2026-03-31` and `2026-06-30` under the stand-in shas from a fake reader. It runs
`release_command`, which runs `run_parse`, `check_all` and `plan_release`, and then `run_release`
into two dict stores, and compares the manifest with `tests/golden/canary_manifest.json`, which
holds each data file's sha. The copied catalog keeps only the withheld records that name an
edition the canary indexes, since a record that names an edition the index lacks blocks every gate
of its dataset (section 3.2, `check_all`), and a test that stays runs the canary on the whole
catalog and requires that block. The second form skips in CI unless `DATADESK_HELD_PDFS` names the
held reports. It serves the two held reports of those editions, checked against their shas in the
index, runs the same path with the real reader and an empty word cache, and requires every object
the same path publishes from a fake reader that serves the fixture pages under those shas.

## 12. Module layout

Three packages in one uv workspace. Estimates are lines of Python without tests or data. They are
estimates; nothing has been written. They leave out docstrings, blank lines and comments, as the
kit size report that CI prints does. As decision 51 was built, the ten modules it changed hold, in
lines counted the same way: `cells.py` 52 lines, `lex.py` 277, `records.py` 278, `assemble.py`
185, `core/records.py` 236, `core/checks/run.py` 447, `core/release/proof.py` 69,
`core/release/plan.py` 347, `shell/loaders/records.py` 291 and `shell/report.py` 261. As the third
pull request of decision 52 was built, `records.py` holds 328, `core/checks/run.py` 556,
`core/release/plan.py` 443 and `shell/loaders/records.py` 320. As the lists of statements of step 12
landed, `core/records.py` holds 518, `core/checks/run.py` 711 and `shell/loaders/records.py` 438.

### 12.1 `packages/checkedtables` (on PyPI)

| Module | Job | Lines |
|---|---|---:|
| `__init__.py` | public re-exports, nothing else | 30 |
| `refs.py` | `Box`, `Sha256`, `WordRef` | 60 |
| `kinds.py` | `SourceKind`, `ValueKind`, `DashMeaning`, `Presence`, `Density`, `PercentSign`, `Grade`, `UnreadableReason` | 40 |
| `words.py` | `WordSource`, `Word`, `Rule`, `Page`, `Document` | 90 |
| `labels.py` | `Label`, kept apart so tables and checks never import words | 30 |
| `text.py` | `normalize_space`, `normalize_label`, `squash`, `parse_label`, `split_line_prefix` | 150 |
| `lines.py` | `Line`, `PageLines`, `group_lines`, `page_lines`, `has_values`, `lines_text` | 120 |
| `pages.py` | `PageRun`, `BodyRule`, `header_band`, `find_runs`, `only_run`, `slice_body` | 130 |
| `columns.py` | `NumberFormat`, `ColumnSpec`, `Era`, `Lane`, `Binding`, `choose_era`, lanes, `bind_columns`, `bind_by_position`, `cut_line` | 330 |
| `pipeline.py` | `Layout`, `CutPage`, `CutPages`, `cut_pages` with the page agreement check | 130 |
| `cells.py` | the `Cell` union and `Reading` | 90 |
| `lex.py` | `split_numeric_runs`, `lex_cell`, `transliteration_ok`, `digits_kept`, `prints_confusable`, `correction_ok`, `keeps_digits`, `untested_ok` | 265 |
| `records.py` | `ReviewedReading`, `CorrectedReading`, `UntestedReading`, `PanelReading`, `CellReading`, `DashRule`, `CellRecords`, `reading_for`, `apply_reading`, `seen_value`, `correction_keeps_digits`, `left_by_floor`, `floored`, `faint_dash`, `pinnable` | 210 |
| `table.py` | `RowKind`, `Additivity`, `RowKey`, `Finding`, `TableId`, `Column`, `Row`, `Table` | 190 |
| `rows.py` | `RawRow`, `RowDef`, `RowSchema`, `KeyedRow`, `RowMatch`, `match_rows`, `join_rows`, `starts_known_row`, `stray_findings` | 290 |
| `grammar.py` | `Values`, `Style`, `AllSlots`, `RowRule`, `Unique`, `Occurrences`, `RowGrammar`, `read_grammar` | 260 |
| `assemble.py` | `Assembly`, `assemble` | 140 |
| `checks/dsl.py` | tolerance, selector and term unions, the six relations, `CheckSet`, `declare` | 280 |
| `checks/engine.py` | `Outcome`, `Evidence`, `CellKind`, `FailureKey`, `Operand`, `Result`, `CheckReport`, `run_checks`, `evaluate` | 270 |
| `checks/coverage.py` | `check_coverage`: unevaluated checks, totals without parts | 90 |
| `checks/acks.py` | `AckKind`, `ExpectedFailure`, `Acknowledgment`, `Gate`, `match_acknowledgments` | 190 |
| `checks/report.py` | `report_rows`, `render_text` | 100 |
| `suggest.py` | `Suggestion`, `suggest_checks`, `render_chain`; `promotions` at step 13 | 210 |
| `testing.py` | `page_from_text`, `doc_of`, shipped for users' tests (from B) | 90 |
| **total** | 24 modules | **3,785** |

### 12.2 `packages/phillyledger` (on PyPI, the reader)

| Module | Job | Lines |
|---|---|---:|
| `__init__.py` | public re-exports | 20 |
| `manifest.py` | release format schema, the `vocabulary` block, `Sha256`, `ReleaseId`, `parse_manifest`, `render_manifest`, `vocabulary_problems`, which names each `kind`, `version`, `window`, `quantity`, `how` or dimension name of a file that its manifest lacks | 240 |
| `plan.py` | `LoadRequest`, `LoadPlan`, `plan_load`, `cite` | 130 |
| `api.py` | `load`, `path`, `datasets`, `cite`: thin shell | 170 |
| `pin.py` | `phillyledger.lock` model | 60 |
| `lineage.py` | `predecessor_spans`, moved as is | 90 |
| `_shell/http.py` | HTTP adapter | 60 |
| `_shell/cache_dir.py` | content-addressed cache adapter | 70 |
| **total** | 8 modules | **840** |

### 12.3 `packages/datadesk` (never published)

| Module | Job | Lines |
|---|---|---:|
| `core/domain.py` | `Stage`, `Period`, `EditionKey`, `Via`, `Holding`, `DocumentVersion`, `ArchiveIndex`, `sort_versions`, `index_problem` | 150 |
| `core/vocab.py` | `Kind`, `Version`, `Window`, `How`, `Dim`, `Quantity`, `DIM_VALUES`, `DEFINITIONS` | 120 |
| `core/measures.py` | `Basis`, `Stated`, `Derived`, `NotPublished`, `MeasureSpec`, `RowMeasure`, `MeasureSet`, `Scope`, `Subject`, `scope_for`, `measure_for`, `period_of`, `dated_as`, `subject_of`, `description` | 230 |
| `core/context.py` | `RepoSnapshot`, `Refused`, `ParseContext`, `Parsed`, `Failed`, `ParsedDocument` | 80 |
| `core/periods.py` | fiscal mapping, `quarter_ending`, `month_ending`, window year basis | 200 |
| `core/catalog.py` | `ListingShape`, `SourceCatalog`, `SourceEntry`, `Capture`, `Mistitled`, `Held`, `DatasetSpec`, `Withheld` | 111 |
| `core/listings/document_finder.py` | listing parser for document-finder posts | 160 |
| `core/listings/phila_documents.py` | listing parser for phila.gov document pages | 170 |
| `core/listings/manual.py` | catalog-typed URLs for sources with no listing (QSMR) | 40 |
| `core/listings/titles.py` | per-series title rules: stage, period, infographics | 190 |
| `core/watch.py` | `plan_listing_fetches`, `judge_listing_responses`, `plan_watch`, `pick_capture`, `plan_pull_request` | 320 |
| `core/fetch.py` | `confirm_period`, `plan_fetch` | 230 |
| `core/index.py` | archive index parse, render, add | 100 |
| `core/records.py` | record types, `records_for`, `unused_records`, `drop_noted_lines`, `illegible_pages`, `reread_headers`, `declared_run`, `blank_cells`, `unread_places`, `words_of`, `misplaced_labels`, `lane_box`, `label_printed` | 273 |
| `core/rowschemas.py` | `RegistryLabels`, `EditionLabel`, `SchemaLabels`, `RowSource`, `RowSchemaSource`, `schema_for` with registry labels, forms and edition labels | 77 |
| `core/registry/model.py` | entity, alias, relation and resolution types, `MatchedBy` | 120 |
| `core/registry/resolve.py` | `resolve`, `resolve_fund`, `labels_for`, `normalize_printed_code` | 190 |
| `core/registry/lint.py` | `lint_registry` | 170 |
| `core/glyphs.py` | `CodedFont`, `WhyUnnamed`, `Unnamed`, `propose_names`, `named_tool` and the reader of a TrueType program's glyphs | 151 |
| `core/ocr.py` | `OcrPage`, `ocr_pages`, `ocr_envelope`, `textract_to_document` and their constants | 90 |
| `core/codec.py` | encode and decode `Document`; `render_fixture` | 220 |
| `core/parse_plan.py` | `WordKey`, `word_key`, `ocr_word_key`, `WordJob`, `text_layer_job`, `ParseJob`, `ParseSnapshot`, `ParsePlan`, `plan_parse`, `CONFIDENCE_FLOOR`, `parse_context`, `run_parse_job` | 215 |
| `core/vintage.py` | `VintagePolicy`, `subject_key`, `select_canonical` by `Subject` or by one edition for a period | 100 |
| `core/checks/series.py` | `cross_edition_checks`, `same_subject_agrees`, `compare_editions`, `fixed_cells` | 200 |
| `core/checks/run.py` | `CheckedEdition`, `checks_for_document`, `declared_checks`, `unsure_cells`, `Tried`, `tried_at`, `with_cells`, `proven_alone`, `refused_panel_readings`, `uncertain_cells`, `refused_acknowledgments`, `check_all`: checks, coverage, provenance, one gate per edition | 150 |
| `core/acks_migrate.py` | `LegacyAck`, `Rekeyed`, `Unmatched`, `Unchecked`, `propose_rekey` for the 215 old records, `render_acks`, `render_migration` | 140 |
| `core/panel/reads.py` | what the panel asks and what comes back (section 16.6): `Reader`, `model_of`, `CellName`, `PanelCell`, `Batch`, `plan_batches`, `parse_read`, `PanelRead`, `Call`, `parse_answer`, `CodexSession`, and the readers of the two kinds of log | 210 |
| `core/panel/ink.py` | the digit classifier: `KnownDigit`, `count_votes`, `GlyphVotes`, `InkRead`, `ink_text`, `number_in`, and the votes as text | 74 |
| `core/panel/cells.py` | `scanned_cells`, `rule_cells`, `PANEL_READINGS`, `blank_cell`, `BatchKind`, `BatchCell`, `before_the_panel`, `without_later_additions`, `cells_read`, `calls_of`, `last_reads`, `is_read_again`, `is_told_of`, `opening_batch`, `ScoreCell`, `PanelScans`, `panel_scans`, `clear_words`, `examples`, `column_of`, `record_reads` | 337 |
| `core/panel/rule.py` | the panel rule: `CellReads`, `Thresholds`, `Candidate`, `candidates`, `try_candidates`, `beside`, `other_reports`, `Decision`, `decide`, `JointChoice`, `Chosen`, `write_reason`, `render_panel`, `THRESHOLDS`, `DRAWN_BY` | 460 |
| `core/panel/joint.py` | `OpenCell`, `failing`, `MOST_TOGETHER`, `TooMany` and `choose_together`: the one combination of the open cells of a row that leaves the fewest results failing (decision 57), or the row with too many to try | 100 |
| `core/panel/batch.py` | `decide_batch` and `DecidedBatch`: the order in which the rule decides a batch, which doubted numbers it takes, and where the joint choice runs | 285 |
| `core/panel/sums.py` | the check of the sums that still fail: `HeldOperand`, `unread_operands`, `SumCheck`, `third_batch`, `second_pass`, `unfit`, `unread_parts`, `BlindReads`, `blind_reads`, `open_sums` with `CitysOwn`, `ReadsUncertain` and `Holds` | 346 |
| `core/panel/page.py` | `PageEdition`, `OtherFigure`, `other_figures` and `batch_page`, the page of a batch | 258 |
| `core/panel/score.py` | `SETTINGS`, `ASKED_ONCE`, `ReadCell`, `of_fy2008`, `tally_settings`, `choose_thresholds`, `GradeCount`, `count_grade`, `count_without_sums`, `tell_share`, `markdown_table` and `score_page`, the page the owner approves | 667 |
| `core/panel/clauses.py` | `Rewritten` and `rewritten_clauses`: the clauses of section 16.6 that changed, for that page | 34 |
| `core/release/rows.py` | `ReleaseRow`, `BoundBy`, `EntityStatus`, `DERIVED`, `DERIVED_DEFINITION`, `to_release_rows` | 180 |
| `core/release/proof.py` | `Proof`, `CellProof`, `ProofMap`, `proof_of` | 110 |
| `core/release/provenance.py` | `verify_cell_provenance` | 90 |
| `core/release/encode.py` | `encode_parquet`, `encode_csv`, their decoders, `encode_checks`, `release_vocabulary` | 130 |
| `core/release/diff.py` | `ReleaseKey`, `RowState`, `RowChange`, `RowDiff`, `diff_rows`, `key_of` | 150 |
| `core/release/plan.py` | `PreviousRelease`, `ReleaseInputs`, `PointerAbsent`, `PointerAt`, `PointerMove`, `ReleaseFile`, `ReleasePlan`, `ReleasePlanned`, `ReleaseBlocked`, `plan_release`, `PanelNotes`, `Approval`, `approval_problem`, per-edition withholding | 210 |
| `core/articles.py` | `ArticleFigure` records and `recompute_figures` against a pinned release (section 18) | 80 |
| `core/tables/catalog.py` | `TableEntry`, `TABLES`, `entry`, `series_of` | 90 |
| `core/tables/common.py` | what tables of several families share: `dedupe_overprint`, `link_departments`, `link_sections`, `AnnualTable`, `lanes_from_labels`, `read_annual` | 59 |
| `core/tables/qcmr_common.py` | QCMR band test and quarter helpers | 60 |
| `core/tables/qcmr_cash.py` | cash page 1 grids, `split_grids`, `month_kind`, `find_balance_page`, page 2 | 225 |
| `core/tables/qcmr_obligations.py` | O-2 | 120 |
| `core/tables/qcmr_personal_services.py` | O-3, `block_schema` and the typed reader of notes | 170 |
| `core/tables/qcmr_positions.py` | P-1 (section 5.1) | 90 |
| `core/tables/collections_common.py` | `read_statement`, `split_welds`, `lift_label_words`, `attach_stacked_labels`, `join_displaced_cells`, `orphan_findings`, `whole_captions`, `caption_year_findings`, `money_measures` | 170 |
| `core/tables/collections_city.py` | City (section 5.3) | 130 |
| `core/tables/collections_school.py` | School | 120 |
| `core/tables/wage_industry.py` | wage by industry, `period_kind` | 130 |
| `core/tables/wage_residency.py` | wage by resident status | 110 |
| `core/tables/birt.py` | BIRT by sector, two tax years per page | 110 |
| `core/tables/sales.py` | sales tax by sector | 100 |
| `core/tables/rtt.py` | realty transfer tax, six tables: `table_name`, `split_zones`, `parse`, `cross_checks` | 150 |
| `core/tables/bib_common.py` | Budget in Brief title band, body rule and the join of a wrapped heading, and the columns, captions, pages and fund of the two fund statements | 60 |
| `core/tables/bib_history.py` | general fund obligation history: its eras, `measures`, `checks_for` and `parse` | 100 |
| `core/tables/bib_fund_summary.py` | operating fund summary | 100 |
| `core/tables/bib_revenue_schedule.py` | revenue schedules, `grammar_for`, `SCAN_SUB_BANNERS`, `schedule_lines`, `recap_checks` | 140 |
| `core/tables/bib_cross.py` | cross-table checks (section 5.4) | 60 |
| `core/tables/supp_common.py` | `Statement`, `split_statements`, `statement_id`, `statement_body`, `statement_lanes`, `caption_findings`, `year_findings`, `cut_statement`, `statement_table`, `read_statements`, `named_rows`, `statement_lines`, `listed_as` | 180 |
| `core/tables/supp_columns.py` | the columns, eras, measures and checks that the operating tables share | 200 |
| `core/tables/supp_activity.py` | agency by class, fund by class | 120 |
| `core/tables/supp_revenues.py` | Statement of Net Revenues (section 5.2) | 125 |
| `core/tables/supp_by_source.py` | revenues by major source | 90 |
| `core/tables/supp_summaries.py` | summary activity, summary revenues | 110 |
| `core/tables/supp_capital.py` | capital activity, prior, summary | 140 |
| `shell/ports.py` | the six protocols, the conditions, `PreconditionFailed`, `EffectError`, `IntegrityError`, `Rendered`, `Deps`, `given` | 80 |
| `shell/settings.py` | `Settings`, `ReleaseSettings`, `TextractSettings`, `load_settings(environ)`, `load_release_settings(environ)`, `load_textract_settings(environ)`, `hide_keys` | 50 |
| `shell/gather.py` | `gather_repo` | 110 |
| `shell/loaders/rows.py` | `load_row_schema`, its private pydantic models and the four short forms of a row | 167 |
| `shell/loaders/registry.py` | `load_registry` and its private pydantic models | 135 |
| `shell/loaders/catalog.py` | `load_catalog` and its private pydantic models | 105 |
| `shell/loaders/records.py` | `load_records` and its private pydantic models | 97 |
| `shell/loaders/acks.py` | `load_acks`, `load_legacy_acks`, the one reader of YAML, and their private pydantic models | 197 |
| `shell/loaders/findings.py` | what the loaders share: `built_by`, and `findings` and `finding`, which turn pydantic's errors into BLOCK findings | 43 |
| `shell/loaders/panel.py` | the panel's files, read and written: `load_score_cells`, `load_batch_cells`, `load_reads`, `load_ink_reads`, `load_calls`, `load_sum_checks`, `load_other_figures`, `load_approval` and a `render_` function for each file that a command writes | 198 |
| `shell/adapters/http_saved.py` | `Http` adapter over a folder that a browser saved (step 3) | 50 |
| `shell/adapters/http_httpx.py` | live `Http` adapter (step 13) | 60 |
| `shell/adapters/s3.py` | `ObjectStore` adapter, `s3_store`, `release_store` | 140 |
| `shell/adapters/textract.py` | `OcrService` adapter, `textract_ocr` | 80 |
| `shell/adapters/pdf_pdfplumber.py` | `PdfReader` adapter | 210 |
| `shell/adapters/cache_dir.py` | `LocalCache` adapter | 60 |
| `shell/adapters/github.py` | `GitHost` adapter | 110 |
| `shell/run_watch.py` | watch executor | 85 |
| `shell/run_fetch.py` | fetch executor | 60 |
| `shell/run_glyphs.py` | `datadesk glyphs`: `glyphs_command`, `render_glyph_names` | 69 |
| `shell/run_ocr.py` | the OCR executors: `run_ocr`, only behind `--spend`, and `import_saved`, behind `--saved` | 50 |
| `shell/run_parse.py` | parse executor: `run_parse`, `parse_snapshot`, `extract_words`, `decode_ocr`, `merged_document` | 90 |
| `shell/run_panel.py` | `datadesk panel`: `batches_command`, `collect_command`, `ink_command`, `panel_reads`, `score_command`, `decide_command`, `panel_clauses`, `panel_notes`, `refuse_unread_dashes`, `panel_approval`, the drawing of the batches and the cut of a word into glyphs | 633 |
| `shell/run_batch.py` | the two commands of a batch that has its records: `sums_command`, `page_command`, `open_sums_of`, `piece_repo` and `piece_page` | 315 |
| `shell/run_release.py` | release executor: `Released`, `StagingCorrupted`, `staged_key`, `release_key`, `run_release`, `load_previous_release` | 75 |
| `shell/report.py` | printing findings, plans and gates: `render_gates`, `render_plan`, from step 8 `render_series`; from step 4, the crop file's `CropRow` and `read_crop_rows`, `row_line`, and the row bands and sheet that `datadesk crops` draws; from step 7, `reading_crop`, `reading_caption` and `reading_sheet` for `datadesk readings` | 140 |
| `shell/cli.py` | `datadesk` commands on typer | 246 |
| **total** | 96 modules | **14,588** |

`datadesk/data/` holds data, not code: `catalog.toml`, `rows/*.toml` (one per table),
`registry/`, `acks/` and `records/`. It is not in the line counts.

The lines of `core/rowschemas.py`, `core/catalog.py` and the modules of `shell/loaders/` are
counted, not estimated. `core/rowschemas.py` and `shell/loaders/rows.py` were counted when
`load_row_schema` moved to the shell, where the two held 246 lines against the 200 estimated for
`core/rowschemas.py` alone. The rest were counted when `load_registry` and `load_catalog` moved
there too: `core/catalog.py` and the four modules of `shell/loaders/` hold 502 lines, where
`core/catalog.py`, `core/registry/load.py` and `shell/loaders/rows.py` held 505
(`docs/deviations/step-06.md`). `shell/loaders/records.py` was counted when `load_records` landed
in the shell at step 7, S7-A, with 97 lines, and the estimate of `core/records.py`, whose TOML
loaders it holds, gave up the same 97 (`docs/deviations/step-07.md`). `shell/loaders/acks.py`
was counted when it landed at S7-G, with 197 lines, and added to the totals, since no estimate
held it. `core/tables/common.py` was counted when it landed at BH-C, with 59 lines, and added to
the totals. The six modules of `core/panel/`, `shell/loaders/panel.py` and `shell/run_panel.py` were
counted as the third pull request of decision 52 was built, with 2,008 lines, and added to the
totals. They held 2,124 once the batch became a pinned list. With `core/panel/batch.py`,
`core/panel/sums.py`, `core/panel/page.py` and `shell/run_batch.py`, which decide a batch, check its
sums and write its page, the twelve held 2,968. With `core/panel/joint.py`, which chooses the open
cells of a row together, the thirteen held 3,221. They held 3,340 once a failing sum that reads an
uncertain cell took a record, 3,394 with the third batch, 3,527 with decision 58, 3,728 with the
code for a cell that OCR read no word in, 3,855 once Astra's blind reads stood for the check, 3,880
with decision 61 and 3,917 with decision 62. `core/glyphs.py` and `shell/run_glyphs.py` were counted
when they landed, with 151 and 69 lines, and added to the totals. The same pull request took
`shell/adapters/pdf_pdfplumber.py` from 136 lines to 240, past the 210 estimated.
`supp_common.py` keeps its 180, since its estimate never gave `link_departments` a share of its own.
`core/tables/supp_columns.py` was added to the totals when S12-E built it.

### 12.4 Totals

| Package | Modules | Lines |
|---|---:|---:|
| `checkedtables` | 24 | 3,785 |
| `phillyledger` | 8 | 840 |
| `datadesk` (core 11,133, shell 3,655) | 97 | 14,788 |
| **Grand total** | **129** | **19,413** |
| QSMR, added in build step 14 | 13 | 1,290 |
| Grand total with the QSMR | 142 | 20,703 |

QSMR modules, for the last build step:

| Module | Job | Lines |
|---|---|---:|
| `core/tables/qsmr_common.py` | QSMR band test, period reader, `caption_lanes` | 80 |
| `core/tables/qsmr_vendor_payments.py` | CF-3 (section 5.5) | 110 |
| `core/tables/qsmr_*.py, 10 more` | OF-1 to OF-3, CF-1, CF-2, P-1, P-2, SM-1, SM-4a, SM-5 | 1,050 |
| `core/tables/qsmr_cross.py` | OF-3 section totals against OF-1 | 50 |
| **total** | 13 modules | **1,290** |

This is about 3,500 lines more than design C's 11,100. The difference is in parts the reviews
asked for or C left uncounted, plus the column vocabulary added after the reviews:

| Part | Lines |
|---|---:|
| parse cache codec (`core/codec.py`) | 220 |
| `cut_pages` pipeline, which removes about 25 copied lines from each table module | 130 |
| check coverage, `check_all` and per-edition gates | 240 |
| kit record types and `testing.py` | 230 |
| `acks_migrate.py` and `gather.py`, not counted in C | 250 |
| closed unions in the check DSL, era-scoped grammars, O-3 and cash page-2 rules | about 600 |
| the remaining tables, re-estimated after writing section 5 | about 800 |
| the column vocabulary: `vocab.py`, the larger `measures.py`, the manifest block, and about 10 lines of column descriptions in each table module | 555 |
| declared table pages for old reports, and the supplemental title rule (decisions 1 and 4) | 60 |
| changes from the Codex review (section 18.5) | 405 |

The table modules shrink with `cut_pages`, but the estimates above do not count that saving
twice. The QSMR estimate comes from R3's three parsers, about 100 lines each, and the eight
smaller tables.

### 12.5 Import rules

Inside `checkedtables` the dependency order is `refs` and `kinds`, then `labels`, `cells`, `table`
and `checks`. Separately `words`, `lines`, `text`, `pages`, `columns`, `pipeline`, `lex`,
`records`, `rows`, `grammar`, `assemble` and `suggest` sit above `table`. `checks` imports none of
them, so arithmetic can never reach a word.

```toml
[tool.importlinter]
root_packages = ["checkedtables", "phillyledger", "datadesk"]
include_external_packages = true

[[tool.importlinter.contracts]]
name = "checkedtables holds no I/O and no Philadelphia"
type = "forbidden"
source_modules = ["checkedtables"]
forbidden_modules = ["phillyledger", "datadesk", "pdfplumber", "pypdfium2", "fitz", "boto3",
                     "botocore", "httpx", "requests", "urllib", "http", "pyarrow", "logging",
                     "subprocess", "socket", "asyncio", "threading", "os", "pathlib", "time",
                     "random", "tempfile", "shutil", "pytest", "hypothesis", "importlib", "yaml"]

[[tool.importlinter.contracts]]
name = "arithmetic never sees words"
type = "forbidden"
source_modules = ["checkedtables.checks"]
forbidden_modules = ["checkedtables.words", "checkedtables.lines", "checkedtables.text",
                     "checkedtables.pages", "checkedtables.columns", "checkedtables.pipeline",
                     "checkedtables.lex", "checkedtables.records", "checkedtables.rows",
                     "checkedtables.grammar", "checkedtables.assemble", "checkedtables.suggest",
                     "checkedtables.testing"]

[[tool.importlinter.contracts]]
name = "the reader stands alone"
type = "forbidden"
source_modules = ["phillyledger"]
forbidden_modules = ["datadesk", "checkedtables", "pdfplumber", "boto3", "botocore", "logging",
                     "subprocess"]

[[tool.importlinter.contracts]]
name = "the reader's core is pure"
type = "forbidden"
source_modules = ["phillyledger.manifest", "phillyledger.plan", "phillyledger.pin",
                  "phillyledger.lineage"]
forbidden_modules = ["phillyledger.api", "phillyledger._shell", "httpx", "urllib", "http", "os",
                     "pathlib", "socket", "time", "random", "logging"]

[[tool.importlinter.contracts]]
name = "datadesk core is pure"
type = "forbidden"
source_modules = ["datadesk.core"]
forbidden_modules = ["datadesk.shell", "pdfplumber", "pypdfium2", "fitz", "boto3", "botocore",
                     "httpx", "requests", "urllib", "http", "logging", "subprocess", "socket",
                     "asyncio", "threading", "os", "pathlib", "time", "random", "tempfile",
                     "shutil", "importlib", "yaml"]

[[tool.importlinter.contracts]]
name = "no check or release runs suggest"          # step 8, S8-E
type = "forbidden"
source_modules = ["datadesk"]
forbidden_modules = ["checkedtables.suggest"]

[[tool.importlinter.contracts]]
name = "datadesk imports the reader's pure modules alone"
type = "forbidden"
source_modules = ["datadesk"]
forbidden_modules = ["phillyledger.api", "phillyledger._shell"]

[[tool.importlinter.contracts]]
name = "shell over core"
type = "layers"
layers = ["datadesk.shell", "datadesk.core"]

[[tool.importlinter.contracts]]
name = "table modules do not import each other"
type = "independence"
modules = ["datadesk.core.tables.qcmr_cash", "datadesk.core.tables.qcmr_obligations",
           "datadesk.core.tables.qcmr_personal_services", "datadesk.core.tables.qcmr_positions",
           "datadesk.core.tables.collections_city", "datadesk.core.tables.collections_school",
           "datadesk.core.tables.wage_industry", "datadesk.core.tables.wage_residency",
           "datadesk.core.tables.birt", "datadesk.core.tables.sales", "datadesk.core.tables.rtt",
           "datadesk.core.tables.bib_history", "datadesk.core.tables.bib_fund_summary",
           "datadesk.core.tables.bib_revenue_schedule", "datadesk.core.tables.bib_cross",
           "datadesk.core.tables.supp_activity", "datadesk.core.tables.supp_revenues",
           "datadesk.core.tables.supp_by_source", "datadesk.core.tables.supp_summaries",
           "datadesk.core.tables.supp_capital"]

[[tool.importlinter.contracts]]
name = "family helpers do not import table modules"
type = "forbidden"
source_modules = ["datadesk.core.tables.common", "datadesk.core.tables.qcmr_common",
                  "datadesk.core.tables.collections_common", "datadesk.core.tables.bib_common",
                  "datadesk.core.tables.supp_common", "datadesk.core.tables.supp_columns"]
forbidden_modules = ["datadesk.core.tables.catalog", "datadesk.core.tables.qcmr_cash",
                     "datadesk.core.tables.qcmr_obligations",
                     "datadesk.core.tables.qcmr_personal_services",
                     "datadesk.core.tables.qcmr_positions", "datadesk.core.tables.collections_city",
                     "datadesk.core.tables.collections_school",
                     "datadesk.core.tables.wage_industry", "datadesk.core.tables.wage_residency",
                     "datadesk.core.tables.birt", "datadesk.core.tables.sales",
                     "datadesk.core.tables.rtt", "datadesk.core.tables.bib_history",
                     "datadesk.core.tables.bib_fund_summary",
                     "datadesk.core.tables.bib_revenue_schedule", "datadesk.core.tables.bib_cross",
                     "datadesk.core.tables.supp_activity", "datadesk.core.tables.supp_revenues",
                     "datadesk.core.tables.supp_by_source", "datadesk.core.tables.supp_summaries",
                     "datadesk.core.tables.supp_capital"]

[[tool.importlinter.contracts]]
name = "a read of the panel sees no check"
type = "forbidden"
source_modules = ["datadesk.core.panel.reads", "datadesk.core.panel.ink"]
forbidden_modules = ["checkedtables.checks", "datadesk.core.checks", "datadesk.core.release",
                     "datadesk.core.panel.cells"]

[[tool.importlinter.contracts]]
name = "only the command line imports typer"
type = "forbidden"
source_modules = ["checkedtables", "phillyledger", "datadesk"]
forbidden_modules = ["typer"]
ignore_imports = ["datadesk.shell.cli -> typer"]

[[tool.importlinter.contracts]]
name = "only the loaders import pydantic"
type = "forbidden"
source_modules = ["checkedtables", "phillyledger", "datadesk"]
forbidden_modules = ["pydantic", "pydantic_core"]
ignore_imports = ["datadesk.shell.loaders.* -> pydantic",
                  "datadesk.shell.loaders.* -> pydantic_core"]
```

Only `datadesk.shell.loaders` imports pydantic. A model there is private to its loader, which
returns the core's dataclasses or `Refused`, so `datadesk.core`, `checkedtables` and
`phillyledger` import none of it. No module imports `pydantic.experimental`. Ruff's `banned-api`
is off outside `checkedtables` and `datadesk.core`, so
`test_no_module_imports_pydantic_experimental` in `tests/test_workspace.py` reads the imports of
every module under the three `packages/*/src` trees.

YAML is read in one place, `load_legacy_acks` of `shell/loaders/acks.py`, which reads the old
repo's layout files for `datadesk acks migrate` (S7-G). The kit and the core forbid `yaml`.

`datadesk` depends on `phillyledger` and imports names of the reader's pure modules, as
`release/encode.py` imports `Vocabulary` from `phillyledger.manifest`, never `phillyledger.api`
or `phillyledger._shell`. The reader never imports `datadesk`.

The QSMR table modules join the independence list and the forbidden list of the helper contract
in build step 14, and `qsmr_common` joins the helper contract's sources. Ruff's
`flake8-tidy-imports.banned-api` bans `datetime.datetime.now`, `datetime.date.today` and
`tomllib.load` (only `tomllib.loads` on text) under `checkedtables/` and `datadesk/core/`. The
purity test of section 11.1 catches builtins that neither tool can ban. import-linter skips a
folder with no `__init__.py`, and `test_source_folders_are_packages` fails such a folder under
the three `packages/*/src` trees.

import-linter 2.16 treats a listed standard-library module as an external package and fails the
contract. Build step 1 planted `import os`, `from pathlib import Path`, `import logging`,
`import time` and `import random` in `datadesk.core`, one at a time, and each broke
`datadesk core is pure`. Design C left `os`, `pathlib`, `time` and `random` out of its lists (R2).

## 13. Quirk coverage

`/home/claude/scratch/v2/final/coverage.tsv` has one row for each of the 437 inherent quirks. New
in this version, it also has one row for each of the 87 unsure quirks, as R2 asked.
It starts from design C's file. Every renamed mechanism and every quirk whose handling changed
was updated. Of the 437 inherent rows, 85 changed, 50 of them to a new mechanism, and three
mechanism names changed module. `docs/evidence/coverage.tsv` started with the same counts, 437
inherent rows and 87 unsure rows, and step 3 added one inherent quirk, QPOS-Q38. Mechanisms over
the 438 inherent quirks of `docs/evidence/coverage.tsv`, with the number each carries. The table
leaves out the quirks that later steps added, so that file can give a mechanism more:
`supp_common.statement_lines` has one here and seven there.

| Mechanism | Quirks | By dossier |
|---|---:|---|
| `DATA:RowSchema` | 43 | BIB 3, BSALES 4, ENT 10, MCITY 5, MSCH 1, QCASH 7, QOBL 3, QPOS 3, RTT 4, WAGE 3 |
| `DATA:Acknowledgment` | 33 | BIB 4, BSALES 2, MCITY 7, QCASH 1, QOBL 1, QPOS 3, RTT 3, SUPCAP 1, SUPOP 5, VAL 2, WAGE 4 |
| `datadesk.core.listings.parse_listing` | 24 | BIB 4, BSALES 3, MCITY 1, MSCH 1, QCASH 2, QOBL 1, QPOS 1, RTT 3, WAGE 8 |
| `DATA:Registry` | 23 | BIB 3, ENT 10, QOBL 6, QPOS 2, SUPOP 2 |
| `checkedtables.grammar.read_grammar` | 17 | BIB 4, ENT 4, SUPCAP 4, SUPOP 5 |
| `checkedtables.rows.match_rows` | 17 | BSALES 1, ENT 6, MCITY 1, MSCH 4, QCASH 1, QPOS 2, RTT 1, WAGE 1 |
| `checkedtables.checks.dsl.CheckSet` | 16 | BSALES 2, MCITY 3, QCASH 3, QOBL 2, QPOS 1, RTT 1, SUPCAP 1, SUPOP 1, VAL 2 |
| `checkedtables.lex.lex_cell` | 14 | BIB 1, BSALES 1, MCITY 1, MSCH 1, QCASH 2, QPOS 1, RTT 1, SUPCAP 2, SUPOP 1, VAL 3 |
| `checkedtables.columns.bind_columns` | 13 | BIB 1, MCITY 3, MSCH 3, QCASH 3, QOBL 2, SUPOP 1 |
| `datadesk.core.tables.supp_common.split_statements` | 13 | SUPCAP 5, SUPOP 8 |
| `checkedtables.columns.choose_era` | 10 | BIB 1, BSALES 1, MCITY 1, MSCH 2, QCASH 2, QOBL 1, SUPCAP 1, WAGE 1 |
| `datadesk.core.watch.plan_watch` | 10 | MCITY 3, MSCH 1, QCASH 1, QPOS 1, RTT 2, WAGE 2 |
| `DATA:Era` | 9 | BIB 2, QCASH 1, QOBL 1, QPOS 1, RTT 2, SUPCAP 1, VAL 1 |
| `checkedtables.checks.dsl.Tolerance` | 9 | BSALES 1, MCITY 1, QCASH 2, QOBL 1, QPOS 1, RTT 2, VAL 1 |
| `checkedtables.text.parse_label` | 9 | BIB 2, BSALES 1, ENT 1, QOBL 2, QPOS 1, RTT 1, WAGE 1 |
| `datadesk.core.fetch.confirm_period` | 9 | MCITY 4, MSCH 2, QCASH 1, QOBL 1, WAGE 1 |
| `checkedtables.pages.slice_body` | 8 | BIB 1, BSALES 1, QOBL 1, SUPCAP 1, SUPOP 2, VAL 1, WAGE 1 |
| `DATA:MeasureSpec` | 7 | BIB 1, MSCH 1, QCASH 1, QOBL 1, QPOS 1, SUPOP 1, VAL 1 |
| `checkedtables.table.Additivity` | 6 | BSALES 1, ENT 1, QCASH 1, QPOS 1, WAGE 2 |
| `datadesk.core.vintage.select_canonical` | 7 | BSALES 2, QCASH 1, QOBL 1, RTT 1, WAGE 2 |
| `DATA:WordSourcePlan` | 6 | BIB 1, MSCH 1, SUPCAP 1, VAL 3 |
| `checkedtables.checks.engine.run_checks` | 6 | BIB 1, MCITY 1, MSCH 1, QOBL 1, SUPOP 1, VAL 1 |
| `datadesk.core.tables.wage_industry.period_kind` | 6 | WAGE 6 |
| `DATA:EditionNote` | 5 | MCITY 1, QCASH 1, RTT 1, VAL 1, WAGE 1 |
| `DATA:SourceCatalog` | 5 | RTT 1, SUPCAP 2, SUPOP 1, WAGE 1 |
| `checkedtables.pages.find_runs` | 5 | BIB 2, QCASH 2, QOBL 1 |
| `datadesk.core.registry.resolve_fund` | 5 | BIB 2, ENT 3 |
| `checkedtables.lex.split_numeric_runs` | 4 | BSALES 1, VAL 3 |
| `datadesk.core.tables.bib_cross.cross_checks` | 4 | BIB 4 |
| `datadesk.core.tables.bib_fund_summary.parse` | 4 | BIB 4 |
| `datadesk.core.tables.birt.parse` | 4 | BSALES 4 |
| `datadesk.core.tables.collections_common.attach_stacked_labels` | 4 | ENT 1, MCITY 1, MSCH 1, VAL 1 |
| `datadesk.core.tables.qcmr_cash.split_grids` | 4 | QCASH 2, VAL 2 |
| `datadesk.core.tables.supp_capital.parse` | 4 | SUPCAP 4 |
| `DATA:DashRule` | 3 | MCITY 1, MSCH 1, VAL 1 |
| `DATA:ReviewedReading` | 3 | MSCH 1, QCASH 2 |
| `checkedtables.text.normalize_label` | 3 | BSALES 2, SUPOP 1 |
| `datadesk.core.periods.fiscal_period` | 2 | WAGE 2 |
| `datadesk.core.tables.bib_revenue_schedule.parse` | 3 | BIB 3 |
| `datadesk.core.tables.common.dedupe_overprint` | 3 | MCITY 1, MSCH 2 |
| `datadesk.core.tables.qcmr_personal_services.block_schema` | 3 | QOBL 3 |
| `datadesk.core.tables.qcmr_personal_services.parse` | 3 | ENT 2, VAL 1 |
| `datadesk.core.tables.rtt.split_zones` | 4 | ENT 1, RTT 3 |
| `datadesk.core.tables.sales.parse` | 3 | BSALES 3 |
| `checkedtables.checks.acks.match_acknowledgments` | 2 | QCASH 1, VAL 1 |
| `checkedtables.records.apply_reading` | 2 | VAL 2 |
| `checkedtables.text.split_line_prefix` | 2 | ENT 1, QPOS 1 |
| `datadesk.core.fetch.qcmr_period` | 2 | QOBL 1, QPOS 1 |
| `datadesk.core.panel.rule.decide` | 2 | QCASH 2 |
| `datadesk.core.tables.bib_revenue_schedule.grammar_for` | 2 | BIB 1, ENT 1 |
| `datadesk.core.tables.collections_city.parse` | 2 | MCITY 2 |
| `datadesk.core.tables.qcmr_obligations.parse` | 2 | QOBL 2 |
| `datadesk.core.tables.rtt.parse` | 2 | RTT 2 |
| `datadesk.core.tables.wage_residency.detail_pages` | 2 | WAGE 2 |
| `datadesk.core.tables.rtt.measures` | 1 | RTT 1 |
| `DATA:GlyphNames` | 1 | QPOS 1 |
| `NOT_HANDLED` | 1 | SUPOP 1 |
| `checkedtables.checks.coverage.check_coverage` | 1 | SUPOP 1 |
| `checkedtables.checks.dsl.FirstPresent` | 1 | MSCH 1 |
| `checkedtables.columns.lanes_from_rules` | 1 | VAL 1 |
| `checkedtables.lines.group_lines` | 1 | QCASH 1 |
| `checkedtables.rows.Truncation` | 1 | MCITY 1 |
| `checkedtables.rows.join_rows` | 1 | BIB 1 |
| `checkedtables.words.WordSource` | 1 | VAL 1 |
| `datadesk.core.checks.series.cross_edition_checks` | 1 | WAGE 1 |
| `datadesk.core.fetch.plan_fetch` | 1 | MCITY 1 |
| `datadesk.core.measures.measure_for` | 1 | QCASH 1 |
| `datadesk.core.registry.resolve` | 1 | QOBL 1 |
| `datadesk.core.release.rows.to_release_rows` | 1 | BSALES 1 |
| `datadesk.core.rowschemas.schema_for` | 1 | MSCH 1 |
| `datadesk.core.tables.collections_city.checks_for` | 1 | MCITY 1 |
| `datadesk.core.tables.collections_school.parse` | 1 | MSCH 1 |
| `datadesk.core.tables.qcmr_cash.find_balance_page` | 1 | QCASH 1 |
| `datadesk.core.measures.scope_for` | 1 | QCASH 1 |
| `datadesk.core.tables.qcmr_personal_services._notes` | 1 | QOBL 1 |
| `datadesk.core.tables.qcmr_personal_services.measures` | 1 | QOBL 1 |
| `datadesk.core.tables.qcmr_positions.parse` | 1 | QPOS 1 |
| `datadesk.core.tables.supp_activity.parse_agencies` | 1 | SUPOP 1 |
| `datadesk.core.tables.supp_common.statement_lines` | 1 | SUPOP 1 |
| `datadesk.core.tables.wage_industry.parse` | 1 | WAGE 1 |

`DATA:` record kinds:

| Kind | What it is |
|---|---|
| `RowSchema` | a `[[row]]` entry in `datadesk/data/rows/<table>.toml`: key, kind, period, labels for table lines, `forms` for entity rows, `follows`, `absent_editions` |
| `Registry` | an entry in `datadesk/data/registry/`: entity, dated name, code, parent, alias, relation |
| `Acknowledgment`, `WordSourcePlan`, `ReviewedReading`, `DashRule`, `EditionNote` | the record types of sections 2.1 and 2.2 |
| `Era` | an `Era` value in a table module |
| `MeasureSpec` | a `MeasureSpec` or `RowMeasure` value in a table module (design C filed these under `Era`, R1) |
| `SourceCatalog` | an entry in `datadesk/data/catalog.toml`: listing URL pattern or manual URLs, slug exceptions, expected editions, lag |

Why the large ones are not catch-alls:

- `DATA:RowSchema` (42) is data, not code. Each quirk is one or two lines in one table's file. It
  is a label for a table line, a period bound, an edition-bound spelling (`[[row.edition_labels]]`)
  or a form template. The file
  has one shape and no options, and the lint rejects overlaps. Department spellings moved out of
  it into the registry (change 11), which is why it fell from 46.
- `DATA:Acknowledgment` (33) is one record per printed source fault, with an exact key and
  residual. A record cannot cover a second failure, and an unused one blocks.
- `parse_listing` (24) dispatches on a closed enum to one small parser per listing shape. The
  per-series title rules live in `listings/titles.py`, one function per series. The count is
  high because publishers are sloppy about titles and filenames. No single function decides much.
- `DATA:Registry` (23) holds dated names, codes, parents and three relation kinds. It has no
  matching rules; matching is `resolve`, exact on norm then squash.
- `read_grammar` (17) and `match_rows` (17) are the two row readers. Each quirk they carry is a
  rule, slot or block in one table's own grammar or schema. The functions hold no
  family-specific branch, and their parameters and fields are pinned by the shape test.

`NOT_HANDLED`:

| Id | Reason |
|---|---|
| SUPOP-Q46 | The comparison of FY2020 supplemental cells with the FY2021 budget book belongs to budget detail, which stays in gov-budget-data. The supplemental values publish as printed. |

How the 87 `unsure` quirks are treated. Each now has a row in the coverage file. The design fails
closed on each, so the first corpus run settles it instead of a guess:

- A column, caption or era question (QPOS-Q02, QOBL-Q29, SUPOP-Q15, MSCH-Q12, RTT-Q21) becomes a
  binding or era finding if the guess is wrong.
- A label question (QPOS-Q10, MSCH-Q19 to Q21, ENT-Q09, ENT-Q10, ENT-Q64, QOBL-Q47) becomes an
  `unknown_row`, `duplicate_row` or truncation finding.
- A source question (QCASH-Q18, QOBL-Q18, WAGE-Q15) becomes a stray-word, unreadable-cell or
  period finding.
- A publisher-or-OCR question on arithmetic (QPOS-Q19, Q20, SUPCAP-Q21, Q22) becomes a blocking
  failure. Someone must look at the page before writing an acknowledgment or a reading.
- A completeness question (QOBL-Q10, BIB-Q07, BIB-Q08) becomes a `Gap` in the watch
  pull request. Decisions 1 and 4 settled where the documents come from (section 16).
- Design C's `datadesk probe` command is dropped (R3). The first corpus run answers these
  questions through findings, and a question it cannot answer is listed in section 17.

Why each dossier's `artifact` quirks do not arise here:

| Dossier | Reason |
|---|---|
| BIB | No first-match profiles or dummy markers. Titles find pages. Acks key on a semantic `FailureKey`. Cross-table checks are declared relations over table keys, with no exclusion list and no 1,747-line engine. |
| BSALES | Identity is the sha; the coverage path is never used. Canonical years come from one policy function. Years come from the Period line once. Row roles come from the schema, with no indentation trial. TOML cannot split an alias at a comma. |
| ENT | Aliases are table-scoped and edition-scoped. Spellings have one home. Resolution happens during parsing with a duplicate-key check. The release diff keys rows semantically and flags entity and key changes. |
| MCITY | Dash and N/A are cell types. Each record is matched one to one and must be used. Eras are chosen by captions; no glob picks a profile. The manifest says "period" where the old one said "fiscal_year". |
| MSCH | Checks are declared per era in code and must evaluate, so no profile shadows another. Every value is `Decimal`. Acks cover failures, never cells. |
| QCASH | No table-finder priors, no fixed lookback and no stitching. Page 2 is its own table, found by its rows. One word source is declared per page. Columns bind by caption. |
| QOBL | No cut PDFs. One declared source per page. Headers are always verified and columns have names. Every check is declared and must evaluate, so none can be dropped on a retry. |
| QPOS | One parser per table, with records kept apart from layout. No hypothesis search and no value repair. Count columns lex strictly. |
| RTT | The index keys by sha, with versions. Zones split by headings, with no consensus region or budget-detail clip. Each zone is one long table with the window as data. |
| SUPCAP | The period is read from the page. Column eras are declared. The reporting-year exclusion is an `Except` selector declared in the check. |
| SUPOP | Lanes bind by caption and rules, so no positional shift. No region bridging. Acks are semantic. |
| VAL | No backend ranking, letter maps or arithmetic digit picks, but for the panel rule of a scanned cell, where a sum may choose among the values that readers read, or settle a glyph that a reader left open (decision 52, section 16.6). One lexer, which never inserts a decimal point. The panel rule puts one in a cash number that a read shows without it (decision 61). Dash meaning is declared. Every published row carries its evidence and proof kind. |
| WAGE | `watch` owns the URL reuse guard for every command. Subsets are typed by period kind. Per-edition notes replace copied profiles. Years are read from headers. |

## 14. What moves from the old code

Paths drop `packages/gov-budget-etl/src/gov_budget_etl/`.

| Old file | Fate | Goes to |
|---|---|---|
| `qcmr.py` (435) | Rewrite smaller: header band, page runs, period phrase, quarter mapping; drop splitting | `checkedtables.pages`, `datadesk.core.periods`, `listings/titles.py` |
| `phila_media.py` (932) | Rewrite smaller: titled-link parser, media regex, `MONTHS` | `listings/phila_documents.py`, `periods.py` |
| `phila_source_sync.py` (231) | Knowledge only: host aliasing, FY2022 floor, `allow_unpublished` | `watch.py`, `catalog.toml` |
| `revenue_collections.py` (888) | Moves with changes: listing regex, `_month_year`, one-edit months, alias rule, validate before add | `listings`, `fetch.confirm_period`, `watch` |
| `wage_tax_industry.py` (304), `wage_tax_residency.py` (111) | Moves with changes: title period parse, reuse detection, Wayback recovery, year-range parse | `listings/titles.py`, `watch.pick_capture` |
| `birt_sector.py` (165), `sales_tax_sector.py` (214), `realty_transfer_tax.py` (135) | Moves with changes: coverage and upload stamp, page-year check, title-first period; drop path storage and page cutting | `listings`, `fetch`, table modules |
| `budget_in_brief.py` (195), `publication_stage.py` (29) | Moves with changes: stage from title, FY token rule | `listings/titles.py`, `domain.Stage` |
| `funds.py` (319) | Rewrite smaller: `normalize_printed_code`, code intervals, scope before name | `registry/resolve.py` |
| `entities.py` (1,494) | Rewrite smaller: `normalize_entity_label` (78-98), suffix split, succession shape, code interval checks | `checkedtables.text`, `registry` |
| `resolution.py` (2,267) | Knowledge only: qualifier cases become declared parents; org context rules become grammar slots | row schemas and grammars |
| `tables/amounts.py` (278) | Rewrite smaller: strict grouping, paired parentheses, split sequences; fix the bare-integer join | `checkedtables.lex` |
| `tables/checks.py` (1,357) | Rewrite smaller: the rounding bound at 80-100 | `checkedtables.checks.dsl.PerOperand` |
| `semantic_accounting.py` (631) | Rewrite smaller: exact row identity, half-increment ratio | `checks.engine`, `Ratio` |
| `series_checks.py` (203) | Moves with changes: three cross-edition checks | `checks/series.py` |
| `page_table_scoping.py:1170-1218` | Rewrite smaller: zone rebuild from amount lines | `rtt.split_zones`, `lanes_from_values` |
| `tables/rule_grid.py` (1,366) | Rewrite smaller: lanes from vertical rules only | `lanes_from_rules` |
| `tables/line_repair.py`, `row_detection.py:152-334` | Rewrite smaller: overprint dedupe with welded copies, stacked labels scoped to the 2014 window | `collections_common` |
| `tables/text_cleaning.py` (274) | Rewrite smaller: currency, fused suffix | `lex.split_numeric_runs` |
| `parsers/pdfplumber_backend.py` (476), `parsers/textract_backend.py` (495) | Moves with changes: extraction and response mapping only | shell adapter, `core/ocr.py` |
| `gov_budget_data/lineage.py` (86) | Moves as is: `predecessor_spans`, split refusal | `phillyledger.lineage` |
| Reconciler, recovery, stitching, region detection, staleness, backend ranking (`reconcile.py`, `value_recovery.py`, `numeric_value_recovery.py`, `reconciliation_*.py`, `stitching.py`, `region_detection.py`, `fused_columns.py`, `totals.py`, `staleness.py`, `artifact_selection.py`, `reconciliation_status.py`, `resolved_assertions.py`) | Knowledge only | nothing |
| `config/entities.yml` (4,730) | Data, split: department, fund, class and tax spellings to `registry/`; table lines to `rows/*.toml`; OCR aliases with editions | data |
| `config/layouts/*.yml` acks, `config/resolved_assertions.yml` | Data, re-keyed by `propose_rekey` | `data/acks/` |
| `config/semantics.yml` | Knowledge: column lists per era become `ERAS` constants; the 34 decimal repairs become readings | table modules, `data/records/` |
| `config/page_types.yml` | Knowledge: titles and banner regexes | table modules |
| Tests: listing, period, alias, Wayback, stage tests | Moves with changes | `tests/core/` |
| Tests: continuity and acknowledgment tests | Knowledge: expected residual sets become ack records and fixture assertions | `tests/tables/` |

## 15. Build order

This order has no deadline. A step is finished when its check passes, and nothing is published
before step 6. The last gov-budget-data release, pinned by its manifest sha, is the baseline: the
new parser's output is compared with it cell by cell, and every difference is resolved on the page
before the first release (Codex review).

The first release-quality table from the new code is QCMR positions for FY2022 Q1 to FY2026 Q4, at
step 6. Those 20 editions are whole publisher PDFs with a text layer, so they need no declared
pages and no OCR. None of those 20 files prints a `(cid:N)` font code on any page. The codes
that the Codex review found on the grid pages of FY2023 Q1 to FY2025 Q2 are in the old repo's cut
copies, which have other shas. Sixteen of the 20 have a commentary page before the grid that also
prints the `TABLE P-1` band (`docs/plans/step-04.md`, facts 1, 2 and 8). The report of September
30, 2026 prints them on 86 of its 92 pages, and its `[[glyph_names]]` records name all but 21
glyphs, none of which is on a table page (section 2.2, QPOS-Q38).

1. **Workspace.** Three packages, uv, `uv_build`, ruff, ty, import-linter, prek, pytest-socket,
   the purity test and the library shape test on empty modules.
   *Check:* CI is green. A planted `import boto3` in `datadesk.core`, a planted `bool` parameter
   in `checkedtables`, and a planted socket call in a core test each fail CI.
2. **Kit, words to cells.** `refs`, `kinds`, `words`, `labels`, `text`, `lines`, `cells`, `lex`,
   `records`, `testing.page_from_text`, the `NumberFormat` and `ColumnSpec` types of `columns`,
   and the `RowKey`, `Severity` and `Finding` types of `table`, with unit and property tests.
   *Check:* Hypothesis suites pass. The 55 probe inputs of VAL section 3.2 give the documented new
   results (decision 12). `transliteration_ok` refuses "65.8" to "85.8" and "77,500,000" to
   "7,500,000".
3. **Archive for the QCMR from FY2022.** Index format, `confirm_period`, `plan_fetch`, the S3
   adapter, the QCMR catalog entry, and a one-time import of held FY2022 to FY2026 reports by sha.
   *Check:* each of the 20 reports is indexed once, by the sha in an inventory checked by hand.
   Fetching the same listing again adds nothing.
4. **Words.** PDF adapter, word cache, `codec`. A word that holds `(cid:` lexes as `Unreadable`.
   *Check:* word fixtures regenerate byte-identical. A cache hit returns an equal `Document`. On
   the 20 P-1 grid pages of FY2023 Q1 to FY2025 Q2, no word holds `(cid:`, and a rendered crop of
   each page's first and last department rows matches the extracted digits.
5. **QCMR positions parser.** Kit `pages`, `columns`, `pipeline`, `table`, `rows`, `assemble`; the
   department part of the registry; `rowschemas`; `vocab`, `measures` and the catalog test;
   `qcmr_positions`.
   The run starts at the first page whose header carries the era's captions; a page with the
   `TABLE P-1` band and no grid captions is commentary, reported and not parsed.
   *Check:* the 20 editions parse with no BLOCK finding. The no-ink-lost property holds on their
   fixtures. Each department label resolves through the registry, and the schema carries none.
   The ten positions columns have ten different descriptions, and the catalog test fails when
   two are made equal. Paired fixtures on both sides of each entity seam in the range resolve to
   different entities: "Streets" in FY2025 Q4 is Streets with Sanitation, and in FY2026 Q1 it is
   Streets.
6. **Checks, gate and release for positions.** The check DSL (`checks/dsl.py`), with
   `checks_for` and its field of `TableEntry`, and the catalog rule on a check's operands;
   engine, coverage, acks, gate, report; release
   rows, proof, provenance, encoders, diff, `plan_release` and its executor, with conditional
   writes and a two-writer test; the manifest schema. The reader is built at step 13 (section
   18.4).
   *Check:* every positions check evaluates in every edition. The gate passes for FY2022 to
   FY2026. The canary passes. Two runs give identical bytes. A hand-edited cell value is caught by
   `verify_cell_provenance`. Every release row carries its column's description, and the manifest
   carries the vocabulary with a definition per member; a release file with a value
   outside it fails validation. The Q4 FY2024 quarter-end count and the FY2025 "Year-End Actual" are one subject.
   Every cell matches the pinned gov-budget-data release by edition, row key and column, or the
   difference is resolved on the page. Labeled fixtures for each layout tie a number to its row label and
   fund caption. This step ships the files, the manifest and a checksum command. Both the CSV and
   the Parquet file are read back, and their typed contents equal the approved rows.
   **First release-quality dataset.**
   Step 6 leaves these parts for later steps (`docs/plans/step-06.md`, shape 1). The
   cross-edition checks of `checks/series.py` wait for step 8 and its first cross-table check,
   since a `CellSel` cannot name an edition (decision 24). The acknowledgment loader and
   `load_records` wait for step 7, which has the first record, so `check_all` matches no
   acknowledgment. The parse cache stays dropped (section 18.4), so `ParseJob` has no cache key,
   `gather_repo` computes no code tree sha, and `codec` gains nothing. `VintagePolicy` has
   `ALL_VINTAGES` alone, and step 10 adds `NEWEST_COVERING` and `CURRENT_COLUMN` with the
   datasets that use them. `Withdrawal` waits for step 13, where section 18.3 rehearses a
   correction before the first public release, so until then `plan_release` keeps the previous
   rows of every edition it does not release, less the cells its dataset withholds. The `registry` dataset of section 7.2 waits for
   step 13, with the reader. `ocr_missing`, `OcrNeeded` and `plan_ocr` wait for step 7,
   which has the first page that needs OCR, so `ParsePlan` holds `extract` and `parse` alone.
7. **Older QCMR positions.** The whole reports from FY2008 to FY2021 indexed by sha;
   `TablePages` records for reports whose P-1 pages code cannot find, scans first;
   `WordSourcePlan` records for scans; `datadesk ocr --spend` for declared pages with no archived
   response; the seven old records migrated, which give six acknowledgments (decision 35).
   *Check:* 76 editions parse and 75 release (decision 29). Nine of the 12 known residual cells
   reproduce, and the three of FY2008 Q2 whose sums hold a null reading are named. FY2008 Q2 is
   withheld with its open failures, each pinned by a test, until the owner reviews it
   (decision 5), and every other edition still releases (per-edition gate). Every `TablePages`
   record is used. Each entity seam from FY2008 to FY2021 has paired fixtures, as at step 5.
   Decision 36 of December 11, 2026 ends the withholding: FY2008 Q2 has three corrected
   readings (`docs/plans/fy2008-q2-readings.md`), and the plan of the 76 tables releases all 76
   editions. Decision 42 fills the 40 null readings of FY2008 Q2
   (`docs/plans/fy2008-q2-blank-cells.md`): ten of the 12 reproduce, and the other two, the
   District Attorney's and TOTAL ALL FUNDS' prior-year totals, were the old pipeline's misreads
   of a filled 5, which two corrected readings now read.
8. **The rest of the QCMR.** Cash (page 1 grids and page 2), O-2 in both layouts (nine columns, and
   the six-column year-end form), O-3; `suggest`, first used on the cash identities. From this step
   on, each table's provisional column descriptions are settled by reading one page before the table
   releases (section 17.3).
   *Check:* cash eras are chosen by captions in every edition. Page 2 is found by its rows in editions
   with a damaged caption. O-3 citywide sums are exact; `parent_is_sub_blocks` runs at WARN.
   O-2's nine columns have nine descriptions. A cash month is actual in the edition whose cutoff
   covers it and a projection in the editions before.
   Decision 43 of December 15, 2026 moved the FY2007 reports to a later piece of work, which has its
   own plan and lands before step 13 (`docs/plans/fy2007.md`), and one clause of this check with
   them: "FY07 Q4 reports exactly three source disagreements, and three readings clear them."
   Decision 65 of December 29, 2026 retired the clause and took out the comparison of two word
   sources that it needed. The text layer of the City's file for June 30, 2007 holds no word of its
   18 table pages (`docs/evidence/fy2007/text_layer.tsv`), so they have no second source to compare.
   Decision 48 of December 20, 2026 holds five gates of the FY2008 Q1 and Q2 scans out of the
   whole corpus that passes before the release, cash and Table O-2 of both and Table O-3 of
   FY2008 Q2, so 318 of the 323 gates pass and the plan names the five as left out
   (`docs/plans/step-08.md`, clause P2). The readings of decision 50 let the two cash gates pass,
   and the panel's records let Tables O-2 and O-3 of FY2008 Q2 pass (section 16.6). So Table O-2 of
   FY2008 Q1 alone is still held, and decision 59 leaves it unpublished.
9. **Monthly City and School.**
   *Check:* 143 City and 142 School editions parse. Of the 74 numeric records 73 are re-keyed as
   they are, that of June 2021 is rewritten for the report the City now publishes (decision 70),
   and all are used. August 2026 needs one `DashRule`. Stacked labels join only inside the 2014
   window; a test page from 2016 with the same shape gives an orphan finding.
10. **The five tax families.** Wage by industry, wage by resident status, BIRT, sales, RTT.
    *Check:* BIRT canonical years equal the old split. Sales FY2019 comes from FY2020's prior
    column. RTT property totals equal location totals.
11. **Budget in Brief.** Obligation history, fund summary, revenue schedules with both grammars,
    and `bib_cross`.
    *Check:* the 26 cross-table cells are acknowledged. FY2011 to FY2015 schedules parse with the
    scan grammar. The text grammar on a scan fixture yields `style_unavailable`.
    The obligation history is built ahead of steps 8 to 10, and its check is clauses H1 to H18
    of `docs/plans/bib-obligation-history.md` (decision 38).
12. **Supplemental reports.** A catalog entry and title rule on the Finance document-finder feed
    the QCMR already uses, which lists every report from FY2003 to FY2025 (section 16.1). Then six
    operating tables and three capital tables. Acceptance is per statement, not per family: each
    of the nine tables passes on its own, and the first difficult edition of the operating
    statement (about 430 rows) is finished, with review, before the others start (Codex review).
    *Check:* the 32 records are re-keyed or replaced (FY23 p93 by the declared reporting-year
    `Except`). Every grand total has the category totals as children. FY2010 Water passes
    `sections_add_up` or shows which side its bold line sits on.
13. **`watch`, the reader and the first full release.** `watch` with Wayback and gaps, the pull
    request executor, `suggest --promote` and registry lint in CI. The reader (`plan_load`,
    `load`, `pin`, `lineage`, HTTP and cache), with its return type settled first. Then a
    release, diffed against the last gov-budget-data release by (dataset, edition, row label,
    column).
    *Check:* a recorded listing with a reused URL yields one `url_reused` item and one Wayback
    lookup. The canary starts from `watch`. The reader opens a release by manifest sha, verifies
    each file's hash on every open, and rejects a value the manifest does not define. Every
    difference from the old release is explained in the release notes.
14. **QSMR, the held-out test.** Catalog entries with manual URLs, the QSMR period reader, School
    District funds in the registry, `qsmr_common`, CF-3 and the other tables, `qsmr_cross`.
    *Check:* `git diff <step-13 tag> -- packages/checkedtables` is empty, and the shape snapshot is
    unchanged. Any kit change found here is reported as a failed test of the design, then decided
    in review. The same holds for the vocabulary: the kind, version, window, derivation and
    dimension lists are unchanged, and a new `Quantity` member is reported.

## 16. Decisions

The owner answered these on November 22, 2026. Decision 6 followed the Codex review the same day. Two setup questions were settled the same day: the repository and its folder are
named `phillyledger`, and both buckets use Cloudflare R2. Decision 12 came on November 23, 2026.
Decisions 13 to 17 came the same day, after the step 2 build run. The run put five
recommendations to the owner in chat, each a few sentences long, and he adopted them with the
words "follow your recommendations". The rows below give each recommendation as he saw it.
The run then checked them against real pages and the old repository's readings. That work
went further than the recommendations, and in one place against one. Section 16.3 lists,
decision by decision, what was worked out after he answered. The run told him in chat that
the reading rule of section 16.2 goes beyond his recommendation and reverses it on confusable
letters, and he confirmed that rule the same day with the words "I approve the detailed
ruled". The other entries of section 16.3 are proposals. The owner confirms or changes each
before the plan of the step that builds it. Until that step the code keeps the rule that section
3.1 states, and section 3.1 points at the decision from each function it touches.

Decisions 18 to 21 came on November 27, 2026, in the Plan session of step 5. Each row gives the
option he chose and its text as he saw it, and `docs/plans/step-05.md` holds each question in
full. Rows 13, 15, 16 and 17 stay as he saw them on November 23. Where one of them says step 5,
decision 18 now names the step.

Decisions 22 to 24 came on November 29, 2026, in the Plan session of step 6. Each row gives the
option he chose and its text as he saw it, and `docs/plans/step-06.md` holds each question in
full. Decision 25 came on November 30, 2026, during the S6-E build. Decision 26 came the same
day, during the S6-F build, through the Step 6 planning session.

Decisions 27 and 28 came on December 3, 2026, in the planning hub, after Codex's review of the
design after step 6 (`docs/reviews/codex-2026-12-03.md`, finding 1). `docs/plans/derived-period.md`
holds each question in full. Where a row gives a reading of his answer, it says whose reading it
is.
Decisions 29 to 32 came on December 5, 2026, in the Plan session of step 7. Each row gives the
option he chose and its text as he saw it, and `docs/plans/step-07.md` holds each question in
full.
Decision 33 came on December 5, 2026, and decision 34 on December 10, 2026, both in the step 7
hub session, and pull request S7-F of step 7 applied them. Decision 35 came on December 11, 2026,
in the same hub session, and pull request S7-G applied it. Each row gives his words and what he
was shown, then what was worked out after he answered, marked as such.
Decision 36 came on December 11, 2026, in the same hub session, after step 7 landed.
`docs/plans/fy2008-q2-readings.md` holds both questions in full and plans the build.
Decisions 37 to 40 came on December 12, 2026, in the Plan session of the Budget in Brief
obligation history. Each row gives the option he chose and its text as he saw it, and
`docs/plans/bib-obligation-history.md` holds each question in full, with every choice he was
shown and what that session worked out after he answered.
Decision 42 came on December 15, 2026, in the Plan session of
`docs/plans/fy2008-q2-blank-cells.md`, which holds the four questions in full.
Decision 47 came on December 19, 2026, in the hub session of step 8, and pull request S8-H2
builds it. Its row gives his words and what he was shown, and `docs/deviations/step-08.md` holds
what the build chose. Decision 48 came on December 20, 2026, in the same hub session, and pull
request S8-J builds it. Its row gives his words and what he was shown, then what was worked out
after he answered, marked as such.
Decisions 52 and 53 came on December 22, 2026, in the same hub session. Each row gives his words
and what he was shown. His answer asks for a write-up of both rules. Sections 16.6 and 16.7 and
`CLAUDE.md` hold it, and he adopts both by landing the pull request that adds them.

| # | Question | Answer |
|---|---|---|
| 1 | Excerpts and the "no cut PDFs" rule | Whole documents only. The owner holds most or all full QCMR reports from before FY2022. Page-finding code must work on the FY2022-on reports; older reports, scans above all, get a `TablePages` record naming each table's pages (section 2.2). An edition with no full document is listed as a `Gap` and decided then; `Holding.EXCERPT` stays for that case only. The same rule applies to the Budget in Brief books held as excerpts. |
| 2 | Does cross-edition agreement ever block? | No. Always WARN. |
| 3 | When does `checkedtables` go to PyPI? | After build step 14 passes with no kit change. |
| 4 | Supplemental report acquisition | From the City's site, through the Finance document-finder feed the QCMR already reads. Years the City no longer posts are indexed by hand from held copies or the old `/reports/pdfs/` address. No Wayback search for this family. What the City posts is below. Found at step 12, and not his words: the feed lists every year from FY2003 to FY2025, so no year is indexed by hand. |
| 5 | QCMR positions FY2008 Q2 | Withheld for now, fixed later. The release notes list it. |
| 6 | QSMR repeated labels | The printed vendor number when the edition prints one, unique within the edition. Otherwise an occurrence number within the edition. No vendor identity across editions, and no acknowledgment may target an occurrence key. Decided on November 22 after both Codex runs recommended it. |
| 7 | What happens to a withheld edition | Keep the previous release's rows. An edition never released, such as FY2008 Q2, is simply absent. |
| 8 | OCR confidence floor | One floor of 95 for every series. Decision 45 narrowed it for a lone zero, and decision 46 replaced that rule with the pinned rule. Decision 71 takes the dashes of the five scanned Budget in Brief books out of it. |
| 9 | A wrapped supplemental source label | WARN on each join. |
| 10 | Keep `verify_cell_provenance` | Keep. |
| 11 | Six captions where the kind of number is a judgment | As filed in section 2.2. The owner confirmed that Budget in Brief "Current Estimate" and collections "Current Estimates" are projections. |
| 12 | Which 55 inputs does the probe clause of step 2 mean? | The 55 of VAL section 3.2.1. The original inputs are in no file. The owner decided on November 23, 2026, with the words "[u]se your list, but make row 4 unreadable." |
| 13 | What may a reviewed reading change? | Tighten the rule, and fix its exact form before step 5, after a run on the old repository's reviewed readings. Every word of the cell must look like a number, or the cell takes only a null reading. A reading may add a decimal point or a sign that extraction lost, and may not move or drop one the cell prints. The pinned confusable list stays as it is. Section 16.2 holds the exact form the run proposes, and section 16.3 sets it beside this row. `transliteration_ok` keeps its signature. Built at step 5, with `load_records`. |
| 14 | A raised footnote mark that falls outside its row | `group_lines` lets a small word join a line when its bottom edge falls inside that line's vertical span, with the 0.7 ratio of the lexer's raised-digit rule. Built at step 5 and proven on a word fixture of the page that holds "Human Services (1)", where the raised `(1)` opens a line of its own today. That is page 2 of the held FY2026 Q4 positions excerpt. The old repository's splitter audit puts positions on pages 32 to 34 of the publisher's 92-page report, which makes it page 33 of the publisher's file. Section 16.3 holds two details the run proposes. |
| 15 | Which printed forms are a value with no number? | `N/A` and `NA` in any case are not applicable (`n/a` on page 19 of the FY2009 Budget in Brief). A cell that holds only U+2010 is a dash (page 17 of the FY2021 supplemental report). `#DIV/0!` is a value word and lexes as `NotApplicable` with its text kept (page 1 of the July 2020 School report). VAL section 3.2.1 pins `N/A` in upper case at row 28 and holds no row with `n/a`, U+2010 or `#DIV/0!`, so no acceptance row changes. Built at step 5. The recommendation said U+2010 is not a minus sign until a page prints it as one. A page does, and step 12 reads it so (S12-D): a U+2010 that touches a number, in the cell of a column that reads a number, is its minus. Eleven value cells of the supplemental reports print one (SUPOP-Q77). That is a call of the run, which the owner may overturn (section 16.3). |
| 16 | When may a leading digit join a grouped number? | Only when the two words have the same size and the gap between them is under a limit. Step 5 sizes the limit on word fixtures. It must keep every row of VAL section 3.2.1 as documented, and it must leave `6` and `30,223` as two cells, which page 1 of the held FY2006 obligation-history excerpt prints 51.55 points apart. |
| 17 | Is a bare digit at the end of a label a footnote mark? | Off by default. It is a mark only when it is small and raised, or when the table's row schema says its pages use digit footnotes ("Sheriff 2", ENT-Q07). Otherwise it stays in the label, so the project label that ends in "PHASE 2" on page 107 of the FY2023 supplemental report keeps its 2. The recommendation asked for this to be settled before step 12. Section 16.3 proposes building it at step 5, with the row schemas. |
| 18 | Which of decisions 13 to 17 does step 5 build? | "Only 14 now (Recommended)". Its text: "Step 5 builds decision 14 and proves it on the 16 editions that print a raised mark. Decisions 13, 15, 16 and 17 each move to the first step whose pages print the case, and are sized there on word fixtures of real pages. Step 5 cannot hold those fixtures, because the reports that print the cases are not archived yet. I reword the four rows of section 16 and the pointers in section 3.1. Step 5 is six pull requests." He was shown that all 11,620 value words of Table P-1 in the 20 archived reports read as numbers and that no page prints the cases of the other four decisions. Two numbers he was shown were wrong: 12 editions print a raised mark, not 16, and the value words are 11,740 (`docs/plans/step-05.md`, facts 7 and 11). All of them read as numbers. Shown the corrected counts the same day, he answered "Answers stand". |
| 19 | Are the three details of decision 14 in section 16.3 confirmed? | "Confirm as proposed (Recommended)". Its text: "Step 5 builds decision 14 with the three details of section 16.3, and the row of section 16.3 is marked confirmed with your words." He was shown that 16 editions print raised marks and that exactly one line holds each. Twelve editions do, with 32 marks, and one line holds each. Found after he answered: the rule also moves the lone digit of a margin page number onto its row, on 14 pages (`docs/plans/step-05.md`, fact 9). Shown the corrected count and that result the same day, he answered "Answers stand". On November 27, 2026, he was shown "The S5-A Build session stopped at the plan's risk 1 and needs your answer. The decision 14 rule moves 54 words on the 56 fixture pages, not the 46 the plan states: the 32 raised marks, the 14 margin digits on grid pages, and 8 more margin digits on the commentary pages of 2022-06-30, 2022-09-30, 2022-12-31 and 2023-03-31, where both digits of the sideways page number join the prose line "Note for FY.. Q.:". My own rerun confirms the 54. My earlier check skipped the commentary pages, which is how the plan got 46. Commentary pages are reported and not parsed, so no value, label or row changes. The session also reports that two step 2 property tests fail under the rule: test_a_line_never_spans_more_than_the_tolerance and test_a_word_within_the_tolerance_never_opens_a_line hold every word of a line to the old 0.35 tolerance, and a raised mark sits 4.2 points above its row against a tolerance of 2.60. How should S5-A go on?" He chose "Build as confirmed (Recommended)". Its text: "S5-A builds decision 14 as you confirmed it. Its test pins all 54 moved words by ref. It corrects the plan's sentence that says 46. It restates the two step 2 properties so they hold for every word the new rule did not move, and the pull request shows each property before and after." The other option was "Stop, revisit decision 14". |
| 20 | What does step 5 do with `RawRow.bold`? | "Pin it as a page fact (Recommended)". Its text: "RawRow.bold is built as designed and joins the pinned set beside Word.bold and Column.printed. Section 11.4 changes in the same pull request. It is a fact read from the page, like the other two." |
| 21 | Is `Commerce` an entity seam like `Streets`? | "Yes, two entities (Recommended)". Its text: "Through FY2023 Q4 the row is a group entity, Commerce with Aviation, with its own row key. From FY2024 Q1 it is the Commerce department. A paired-fixture test covers FY2023 Q4 and FY2024 Q1, as for Streets. One thing stays as printed: in the four FY2024 editions the Commerce row's prior-year columns still hold the combined FY2023 number, and Aviation's are 0. I leave that for the step 6 plan." The FY2024 grid prints the footnote "In FY23 and prior, positions for the Department of Aviation was reported under the Department of Commerce." |
| 22 | Where does the first release go? | "New private bucket (Recommended)". Its text: "You create one more R2 bucket and add DATADESK_R2_RELEASE_BUCKET to .env. The last pull request runs the store's contract suite against it once, since the pointer's If-Match has never run on R2, then runs one real release after your go in that session. Nothing is public. Its public address waits for step 13, with the reader." |
| 23 | What does the release do with the 36 prior-year cells of Table P-1 that print another row's number? | "Leave out all 36 (Recommended)". Its text: "The cells are parsed and checked but not written. A catalog record names the rows, columns and editions with its reason, and the manifest lists the record. A record that matches no cell blocks." He was shown that in the four FY2024 editions Commerce prints 53, 637 and 690 as its prior year and Aviation 0, 0 and 0, under the footnote of decision 21, and that in the four FY2025 editions Office of Education prints 3, 0 and 3, the June 2024 count of Office of Children and Families, with no note. One sentence he was shown was wrong: "Each number also publishes from the June edition before, under the row that held it then." No earlier edition prints an Aviation row, so no other page prints Aviation's 12 zeros (`docs/plans/step-06.md`, fact 5). Shown that correction the same day, with "Left out, those 12 zeros are in no file of the release", he answered "Answer stands (Recommended)". |
| 24 | When is the cross-edition check built? | "Step 8, as planned (Recommended)". Its text: "The step 6 release holds the six within-edition checks alone, and its manifest says so. Both June 2022 values still publish, each with its edition. Step 8 builds the cross-edition check with the first cross-table check." He was shown that on Table P-1 the check would report at least 16 known differences, the June 30, 2022 counts of Managing Director's Office and TOTAL ALL FUNDS, which the four FY2023 editions print 13 higher than the June 2022 edition did, and that the step 6 release is private. |
| 25 | Which do you want for `value_year` on a September or December quarter-end count: the fiscal year, the calendar year, or drop the column? | "Fiscal year". Before the question he asked "Why do we do value year and not an as of date". He was shown that the September 30, 2024 count in the FY2025 Q1 report publishes as 2025 under the fiscal year and as 2024 under the calendar year; that it touches 1,764 of the 11,704 rows, the quarter-end actual counts in the 10 September and December editions, and March and June editions come out the same either way; that the build at `1450ccd` uses the calendar year, and the old release 2026.08.02 uses the fiscal year on every quarter-end count in all 20 editions; that the design named the field and gave no rule for it; that every row also publishes `period_end` and `basis`, and for a headcount `basis` is `point`, so the as-of date is published under either choice, and design section 2.2 says "as of a date" is not a window; and that `value_year` is set in one place, `rows.py`, from `window` and `period_end`, and no check, canonical choice or test names it. One thing he was shown was wrong. "No check, canonical choice or test names it" did not hold, since `tests/test_positions_release.py` at `1450ccd`, lines 243 to 245, read `value_year` and expected 2026 under `fiscal_year` (follow-up 7 of pull request 69). He was given three choices, the fiscal year, the calendar year or drop the column, and the recommendation was the fiscal year. The question covered the `quarter` window, which Table P-1's `actual` columns use. He was not asked about `month`, `calendar_ytd`, `calendar_year` or `tax_year`. |
| 26 | Should the Parquet encoder stay in the core, or move to the shell? | "Follow your recommendation", which was to keep it in the core. He was shown that pyarrow's own C++ library reads process settings from the environment (the memory pool, the CPU instruction level and the thread count); that the fix round removes every read the Python side makes, but these cannot be removed and the purity test cannot see them; and that hard rule 3 allows no environment read in the core. Keeping it records the reads as a named exception, and the design and the plan stay as they are. Moving it to the shell means the pure `plan_release` can no longer make the Parquet file, so the release shapes change, and S6-H and S6-I with them. The recommendation gave three reasons: the settings change how the library works and not what it writes, since the S6-F session ran the pinned rows under seven settings and got the same bytes each time; the Parquet bytes are pinned to one sha256 by a test that CI passes on Python 3.12 and 3.14, and the session reports the same sha on his Mac; and moving it buys no determinism, since the same library would run in the shell. He was told that hard rule 3 needs one sentence for the exception, whose wording goes in the step's cleanup pull request for him to read. He was also shown the five blocking findings of Codex's review of pull request 70, and that three more are follow-ups. He was not shown that under `ARROW_DEFAULT_MEMORY_POOL=jemalloc` libarrow prints one line to stderr, `Unsupported backend 'jemalloc'`, and the bytes stay the same (follow-up 14 of pull request 70). The exception: the settings that libarrow's own C++ code reads from the environment for itself, which no Python code of the core reads. |
| 27 | "The variance's period: 'Quarter end, fix now', 'Quarter end, fix in step 7' or 'Keep as published'?" | "Quarter end, fix now". He was shown the planning hub's count from the published CSV of release `2026.12.02`: `over_under` has 1,174 rows, all `window=fiscal_year`, and in 880 of them, in 15 editions, `period_end` is June 30 of the fiscal year where the page prints a quarter end. The example was `TOTAL ALL FUNDS` of FY2026 Q1: adopted 34,408 (fiscal year, to 2026-06-30), month-end actual 28,651 (quarter, to 2025-09-30), variance 5,757 published to 2026-06-30. He was told that the values, labels and edition ids are right, that the bucket is private, and that a fix changes the CSV and the rows Parquet and means a corrected release and a change to the design's rule. He was asked first "Which period does a budget-less-actual variance take, in every table: 'The actual's quarter' or 'Keep fiscal year'?", and then, with the recommendation to fix it now in its own small pull request with a corrected release before step 7's plan, the question in this row. Three readings are the planning hub's and not his words: that the answer covers every budget-less-actual variance in every table; that "fix now" is the go for the Plan run of the fix; and that the review's false sentences and its notes for later plans ride in the fix's pull request, which he was shown as a recommendation and did not change. |
| 28 | The period of the other derived columns of two periods | "Go on all three". He was shown one message that covered the plan of this fix, the short-forms plan and pull request 76. For the fix it said: one pull request, then the corrected release, then a docs record; only the 1,174 variance rows change, in window and period; a derived column names the operand that dates it; publishing still needs his go typed in the build session. It put this question in these words: "The other columns of two periods (71 in later tables, none built): date a change at its later period, and a percent of budget by its actual. This is what the old rule already gave for 65 of them." It also put a proposed sentence of `CLAUDE.md` and the call to put no line about `2026.12.02` in the manifest. The hub wrote "I recommend going ahead with both as written", and asked "Do you give the go to build both plans as recommended and to merge pull request 76: 'Go on all three' or 'I have changes'?" That "as recommended" answers this question as the plan recommends, so that this row is written, is the planning hub's reading and not his words. |
| 29 | What does step 7 do with FY2009 Q4, which the City's feed does not list? | "Index it: 76 and 75 (Recommended)". Its text: "The Wayback file is indexed as a whole document, with its capture address and the way it came. The step's check becomes "76 editions parse and 75 release", recorded in design section 15 with your answer. FY2008 Q2 is still the one edition withheld." He was shown that the Wayback Machine's copy of the City's file was saved: 65 scanned pages, the cover "FOR THE PERIOD ENDING JUNE 30, 2009", and Table P-1 on pages 34 and 35. |
| 30 | Who reads a scanned cell whose words are under the confidence floor of decision 8? | "Agent reads, you check (Recommended)". Its text: "The Build agent reads each such cell from a 200 dpi crop and writes the reading record with its page and reason. Each pull request gives you one contact sheet for each edition, crop beside value. A reading is released only after your look at its sheet, and every reading is still held to the exact row and column sums." He was shown that 322 of 16,532 number words in the old repo's Textract responses are under 95, and that the City's scans may give more or fewer. |
| 31 | What happens to a scanned cell whose crop shows other digits than Textract read, since decision 13 lets no reading change a digit? | "No value for that cell (Recommended)". Its text: "A null reading accepts the cell as unreadable. It publishes as a row with no value, beside the words Textract read, and the sums that need it go unchecked. Its edition still releases, and the manifest's notes count such cells. A second word source can fill it at a later step." |
| 32 | What does the release do with a prior-year cell, from FY2008 to FY2021, that prints the count of the row its row replaced? | "Leave them out". The option he was first shown was "Leave them out (Recommended)", with the text: "As decision 23: each such cell is parsed and checked but not written. A catalog record names its rows, columns and editions with the reason, and the manifest lists it. The count still publishes from the June edition, under the row that held it then. Each record is listed in its pull request for your one reading before the release." He asked for more detail, and was shown the two rows of fact 22 of the plan and both choices in plain words. He then asked whether every value is still parsed and stored, with only these prior-year values not released where entities change. He was told yes: the cells are parsed and checked, a record names each case, deleting a record publishes its cells again, and a number that the page prints nowhere else is then in no release file. |
| 33 | "Is `Streets - Transportation` of FY2014 to FY2017 the same department as `Streets` of FY2008 to FY2013?" | "Sure one department". He was shown that pull request 85 made `Streets - Transportation`, which prints in FY2014 to FY2017, its own department, following the old registry. FY2014 Q3 and Q4 print 525 as its prior year, which is the June 30, 2013 count of plain `Streets` as the old pipeline read the FY2013 Q4 scan, and the new pipeline had not read that scan yet. One department means one id with names by year, and nothing is left out. A separate department means decision 32 leaves out those six prior-year cells. The hub recommended one department. Worked out after he answered, and not his words: one entity, `phl_dept_streets`, is named `Streets` in FY2008 to FY2013 and from FY2026 and `Streets - Transportation` in FY2014 to FY2017; no withheld record covers its prior-year cells; and the group Streets with Sanitation of FY2018 to FY2025 has that department among its members. S7-F read the FY2013 Q4 scan: page 45 prints 525 as the Streets total of June 30, 2013, a Textract word at confidence 99.9, and its 200 dpi crop shows 525. |
| 34 | "Should a checked reading be allowed to read a lone O as 0?" | "Yes". He was shown three crops drawn at 200 dpi from the City's held files: FY2008 Q1 page 40, Civil Service Commission, `actual_other`, the Textract word `O` at confidence 49.4; FY2008 Q1 page 41, Register of Wills, `adopted_other`, `O` at 51.4; and FY2008 Q2 page 40, Register of Wills, `adopted_other`, `o` at 64.0. With them came these words: "Textract read three printed zeros as the letter O. I drew each cell from the City's file, and each prints a plain 0 like the zeros around it." "The reading rule as written accepts no number for such a cell, because a number must start with a real digit. But on December 5 I told you a checked reading may restore "a pinned look-alike such as o for 0". So the rule and what I told you disagree on this one case." "As built: the three zeros publish with no value, and their rows' sums go unchecked." "The other choice: a narrow change to the rule, so a checked reading may read a lone O as 0. I recommend this, since the page plainly prints the zero and you see each reading on its sheet." Worked out after he answered, and not his words: clause 2 of section 16.2 changes so that a `seen` that is one `O` or one `o` alone reads as 0, and `O5`, `l2` and a lone `B` get nothing from it; the lexer does not change, so such a cell stays unreadable until a reading record with its page and reason accepts it; and clause 6 still refuses it on a publisher's text layer. |
| 35 | "Is it OK to change the finish test to say that 9 of the 12 show up, that the other 3 in FY2008 Q2 are named as untestable, and that FY2008 Q2 stays withheld with the problems the new reading finds?" | "Yes, change it". He was shown two crops drawn at 200 dpi from the City's held files, each FY2008 Q2 above FY2008 Q1 for the same prior-year cell: District Attorney Total (`635` above `535`, with `111` beside each) and TOTAL ALL FUNDS (`27,662` above `27,652`, with `4,602` beside each). A first message, which he did not follow, proposed this wording: "Nine of the 12 known residual cells reproduce, and the three of FY2008 Q2 whose sums hold a null reading are named. FY2008 Q2 is withheld with its open failures, each pinned by a test, until the owner reviews it (decision 5)." It named the other choice: "to hold step 7 until FY2008 Q2 reads whole. I know of no cleaner copy: the old pipeline read the same 635 from your file." He replied "what's the issue sorry?", and a second message in plain words, which he answered, said: "step 7 has a written finish test. Two numbers in it came from the old project, and they turn out to be wrong for one blotchy report. Only you may change a finish test". "The City's scan of FY2008 Q2 is blotchy. Ink fills in the 5s so they look like 6s." For the District Attorney's prior year, the two parts print "424 and 111, which add to 535", the old project read the total as "635, so it recorded "the City is off by 100"", and the cleaner FY2008 Q1 report prints "535". "A second one is the same story (27,652 misread as 27,662)." "The new pipeline does not guess blotted digits. Under your earlier decision, such a cell gets no value, and a sum with a missing cell cannot be tested." "9 of the 12 known errors show up, as expected." "3 do not, all in FY2008 Q2. Two were misreads, and the third is a real City error that can't be tested there because a neighbouring number is blotted." "FY2008 Q2 shows 5 problems, not 11." "FY2008 Q2 was already held out of the release, and it stays held out either way." Worked out after he answered, and not his words: the check takes the first message's wording, which S7-G's tests bear out; the three cells are the District Attorney's and TOTAL ALL FUNDS' prior-year totals and TOTAL ALL FUNDS' adopted total, whose sums hold the null readings `qcmr_2007_12_31_district_attorney_prior_total`, `qcmr_2007_12_31_total_all_funds_prior_total` and `qcmr_2007_12_31_total_all_funds_adopted_other`. The hub corrected "5 problems, not 11" in its reply: the five hold TOTAL ALL FUNDS -4, one of the nine, so once the acknowledgments load FY2008 Q2 shows four open failures and one covered. The old repo's records of the three have no failure to cover, and an acknowledgment whose residual no failure has stops its edition (section 8.4), so S7-G migrates seven records as six acknowledgments and names the three residuals as unmatched. In each of FY2008 Q2's four open failures, a 5 in place of one 6 as read would make the sum hold. |
| 36 | "Should the three cells (63, 67 and 1,766) publish blank so that FY2008 Q2 can be released?" | "why would they publish blank? can we publish the correct values? I confirm they should be fives not sixes. can we acknowledge and release?" He was shown eight sheets the hub drew from the City's held file, pages 39 and 40 at 300 dpi, of the 40 cells with a null reading and the three behind FY2008 Q2's four open failures, each with its crop, what the scan read, a proposed value and the evidence. Sheet 1 came again with the message he answered, which named its entries 1 to 3 as the three cells and gave this table: City Planning Commission, adopted budget, total, scan reads 63, the page's sums give 49 + 4 = 53; Mayor's Office, December 2007 actual, total, 67, 54 + 3 = 57; Human Services, December 2007 actual, General Fund, 1,766, 1,797 - 41 = 1,756. It said the edition passes its checks in a trial with the three cells blank, that "The build agent looked at these three crops and wrote that they print 63, 67 and 1,766, as the scan read", and that "Today's rule lets no reading change a digit the scan read". A second message said the correct values can publish under "A new kind of record for your own reading of a blotted digit, kept narrow", with five limits: "It applies only to a scanned page, never to a PDF with real text." "It may only swap digits that ink fill makes look alike, such as 5 and 6." "It carries your name, the date, the page and the reason." "The corrected value must make the page's sums hold, or the report is stopped." "The release marks the cell as your reading, with what the scan read beside it." It said "FY2008 Q2 would publish with the three cells corrected and 40 cells still blank", and asked "Should I write the plan for this now, covering the three cells you confirmed?" He answered "Yes, plan it". Worked out after he answered, and not his words: he reads the three cells as 53, 57 and 1,756; "acknowledge" is his confirmation of the digits and not an acknowledgment record of section 8.4, which would publish the sixes; the other 40 cells keep their null readings; and the exact rule, which `docs/plans/fy2008-q2-readings.md` proposes and the pull request it plans builds, pins 5, 6 and 8 as the look-alike digits and holds a corrected cell to a passing check. FY2008 Q2 stays withheld until the release that plan describes. The plan asked him two questions. On December 11, 2026, after the plan and Codex's review of it, the hub sent him both with its recommendation. The first: "Step 7's finish test says FY2008 Q2 stays withheld "until the owner reviews it". The plan adds a sentence that your decision ends the withholding and replaces the test that pins the four failures. Only you may change a finish test. I recommend yes." The second: "Which digits count as look-alikes. I showed you "such as 5 and 6". The plan uses 5, 6 and 8, because this scan fills all three; one of the 40 blank cells needs a 6 for an 8. The narrower choice is 5 and 6 only. I recommend 5, 6 and 8." Asked "Do you approve both as recommended, so that I merge pull request 92 once its CI passes and start the build session?", he answered "Yes". Worked out after he answered, and not his words: step 7's check in section 15 gains the plan's sentence, the test of the plan's clause R9 replaces the one that pinned the four failures, and `LOOK_ALIKE_DIGITS` is 5, 6 and 8. Worked out by the build of that pull request, and not his words: the record is the `CorrectedReading` of section 16.4, written `[[correction]]`; each of the three records has `read_by` `owner`, `read_on` December 11, 2026, his words "I confirm they should be fives not sixes" and the sum its row then holds; City Planning Commission's confirming reading goes and its correction takes its id; the three corrected cells are read by passing sums, `fund_split_adopted`, `fund_split_actual`, and `fund_split_actual` with `variance`, so `datadesk check` passes all 76 gates and FY2008 Q2 gives "results 278, failures 1, covered 1"; and a dry run of release `2026.12.12` adds its 600 rows and changes no other. |
| 37 | Which Budget in Brief books does the first build of the obligation history cover? | "19 adopted books (Recommended)". Its text: "FY2009 to FY2027. Proposed books and anything older wait for a later plan." He was shown that "The City lists 19 adopted books, FY2009 to FY2027, and whole copies of all 19 are on your machine", and one row of the FY2027 book, page 81: "Board of Ethics, Personal Services, 1,239,258 FY2025 actual, 1,385,853 FY2026 estimate, 1,490,068 FY2027 budget." |
| 38 | May the plan of the obligation history hold the table's finish test, with one sentence under step 11 that points to it? | "Yes, use the plan's test (Recommended)". Its text: "The plan's clauses H1 to H18 are the finish test for this table, and step 11 gains one sentence naming the plan." He was shown that "Step 11's finish test in the design says nothing about this table", that the plan's has 18 clauses, and one of them: "every department's lines must add to its printed Total or the miss is named. FY2009 page 75, District Attorney: the Total's change prints 1,890,834, its four lines add to 1,668,805." |
| 39 | How do the 19 books reach the archive? | "Session saves via Chrome (Recommended)". Its text: "A Build session saves the 19 files from phila.gov through Chrome, as was done for the QCMR, and checks each sha256 against the copies on hand." He was shown that "They are 85 MB in all, for example budget-in-brief-FY2009-approved.pdf at 425 KB", and that "A Build session would ask you again, with the full list, before it saves or uploads anything." |
| 40 | What does the obligation history publish? | "Every column, newest canonical (Recommended)". Its text: "All three fiscal years of each book are published with their book. Where two books print one number, the newest book's row is the canonical one." He was shown the recommendation, "one dataset, bib_obligation_history, in whole dollars as printed, with every column of every book", and one example: "Board of Ethics, Personal Services, FY2026 budget is 1,367,043 in the FY2026 book (page 78) and again in the FY2027 book (page 81). Both rows are kept and the newer book's is marked canonical." |
| 41 | "Do you keep the Commerce cell blank and accept the filings list? Or should the cell publish 1,816,142 as your reading?" | "For the 1816142 number, can we acknowledge it and pubish the correct number? The rule should be to publish as many correct values as possible, and acknowledge the ones that aren't parsed correctly and need to be reviewed by a human". He was shown two crops drawn at 200 dpi from the City's FY2014 Budget in Brief, page 73, the row of Commerce's Personal Services and its FY2013 estimate cell, with these words: "The FY2014 book, page 73, prints Commerce's Personal Services estimate for FY2013 as 1,816,142. A small speck sits low before the first digit, and Textract read it as a decimal point. Our rule says a reading can never drop a printed point, so the build published no value for this cell." "The row's own changes agree with 1,816,142: 1,594,665 plus 221,477, and 1,850,054 minus 33,912." He was told that the FY2013 book budgeted 1,821,678 for that year, that the FY2015 book prints the FY2013 actual as 1,685,843, and that the old release published 1,816,142. The recommendation was to leave it blank, as built, and the other choice was "your own reading of 1,816,142, recorded as yours, and then the cell publishes." The same message asked him to accept a list of ten page-settled filings together, and his answer does not speak to them. Worked out after he answered, and not his words: a correction of decision 36 may also drop one point that OCR read before the first digit, so the cell publishes 1,816,142 as a corrected reading by the owner, proven by the sums that read it. His second sentence, the general rule, is recorded here and applied to no other cell in this pull request. |
| 42 | "Do you approve all four recommendations and read the seven cells as proposed?" | "Yes, all four". He said nothing else. On December 14, 2026 the Plan session sent him one message with two images drawn at 300 dpi from the City's held files: a sheet of the seven cells whose value changes a digit, each above the same cell of the September 2007 report where that report prints it, with the sum that holds; and the Mayor's Office row of June 30, 2007 counts above the same row of the September 2007 report. The message said "the page's own sums settle 34 of the 40 cells, and the other three FY2008 reports settle the last 6. 33 come out exactly as the scan read them. 7 change one digit, always a 5, 6 or 8", and "I recommend yes to each." Its four questions, in its words. The first: "Who reads. You look at a sheet before the release, as on December 12 and 14. The 7 digit changes go in as corrections under your name, and the other 33 as plain readings you check on the report's sheet. The other choice is to publish before you look, marked "awaiting review". That needs a new mark in the release and a change to the rule that every published number is someone's reading of the page, and it gains nothing, since every release waits for your go anyway." The second: "Six cells that no sum of the page settles. Example (second image): Mayor's Office, June 30, 2007 count. The scan reads 56 and 59, and the page's sums also allow 66 and 69, or 86 and 89. The September 2007, March 2008 and June 2008 reports all print 56 and 59 for that same count. May a reading give those three reports as its reason? Without it, 6 cells stay blank: Mayor's Office, Procurement and TOTAL ALL FUNDS, two each." The third: "The City's own bad totals. With the cells filled, two grand totals of this report can be tested for the first time. Both are off, by 9 and by 4. These are the City's errors: the other three reports print the same 29,346 over rows that add to 29,355. On December 11 you were shown "The corrected value must make the page's sums hold, or the report is stopped." As built, that stops the whole report, because three corrected cells (two are yours from December 11) are among the 53 rows those totals add. My recommendation: a corrected cell still needs a sum that holds with it, and it may also be one of the rows of a total we have acknowledged as the City's error. Without it, two cells must stay blank on purpose so that those totals are not tested." The fourth: "Finish tests. Step 7's finish test says nine of the 12 known City errors show up and three in FY2008 Q2 are named as untestable. It becomes ten of 12, with the other two (635 and 27,662) named as old misreads. The December 11 tests that count "40 blank, 3 corrected" take the new counts, 0 and 10. Only you may change a finish test." It ended: "Do you approve all four as recommended, and do you read the seven cells on the sheet as proposed (65, 535, 95, 156, 586, 5 and 27,652)?" The session's closing message of December 14 repeated the four in short, with "recommend yes to each" and "No correction is written in your name before your word": "Who reads. You look at a sheet before the release. The 7 digit changes go in as corrections under your name, and the other 33 as plain readings."; "Six cells no sum settles. May a reading give the other three FY2008 reports as its reason? Without it 6 cells stay blank."; "The City's bad totals. May a corrected cell be one of the rows of a total we acknowledge as the City's error? Without it 2 cells stay blank on purpose."; and "Finish tests. May step 7's finish test and the December 11 tests take the new counts (ten of 12 known errors, 0 blank and 10 corrected)?" It also told him what Codex's review changed in question 3: "The first draft of the rule change let a warning-level failure carry a correction. It now applies to blocking failures only, which keeps question 3 true as I put it to you." It ended: "Do you approve all four as recommended, and do you read the seven cells on the sheet as 65, 535, 95, 156, 586, 5 and 27,652?" The app showed that question under the message as the question of this row, with the answers "Yes, all four" and "Not yet". Worked out after he answered, and not his words: his answer is yes to each of the four questions and also his reading of the seven cells, since the one question asked both and question 1 puts the seven in his name, so the seven corrections carry `read_by` `owner` and `read_on` December 15, 2026: Board of Pensions 65, the District Attorney 535, the Mayor's Office of Community Empowerment 95, Public Property 156, Streets 586, the Zoning Board 5 and TOTAL ALL FUNDS 27,652. The general rule of decision 41 reaches these 40 cells (follow-up 100-9). Each value is the one of the plan's table of the 40: the page's sums settle 34, and the reports of September 30, 2007, March 31, 2008 and June 30, 2008 settle the other six, the June 30, 2007 General Fund and total counts of the Mayor's Office, Procurement and TOTAL ALL FUNDS. 33 are readings with the scan's words, and 7 are corrections. The rule is clause 4 of section 16.4: a corrected cell may be a part of a `BLOCK` failure that an acknowledgment covers, and is still `unproven_correction` when no `PASS` reads it, when a `MISSING_TOTAL` or a `WARN` failure reads it, or when it is the total of a failure. Filled, FY2008 Q2 gives 279 results and four failures, all of TOTAL ALL FUNDS and each acknowledged, and its 600 cells are 487 `direct`, 103 `reviewed` and 10 `corrected`. He looks at the edition's reading sheet and at a crop of the row TOTAL ALL FUNDS before the release, and may change any of the seven there. His answer is no go to publish or to land. Worked out by the build, and not his words: the acknowledgment of FY2008 Q2 is the proposal of `datadesk acks migrate` for the old record, with four failures and +10 left unmatched. Its reviewer is `FY08Q2-A`, the build, on December 15, 2026, which compared each operand of the two column sums with the words of pages 39 and 40, and the row TOTAL ALL FUNDS with a 300 dpi crop of page 40 drawn from the City's held file. The six values rest on the second P-1 page of each other report: September 30, 2007 page 41, March 31, 2008 page 40 and June 30, 2008 page 41. `datadesk check` passes all 95 gates, and FY2008 Q2 gives "gate passed: results 279, failures 4, covered 4". |
| 43 | "Do you accept all three recommendations: moving FY2007 to a later piece, planning both Textract runs, and accepting zeros that an exact sum proves?" On FY2007. | "Yes, accept all three". On December 15, 2026 the Plan session of step 8 sent him three recommendations in one message. This one read: "I recommend moving the FY07 Q4 check and the source comparison out of step 8, into a later piece that archives those reports and reads all four tables." Above it the message said: "the design expects exactly three source disagreements. The old repo's copy gives 140, and no FY2007 report is archived." |
| 44 | The same question, on the scans. | "Yes, accept all three". It read: "the 26 scanned reports need 427 Textract pages, about $6.41 at AWS's listed rate. I recommend all of them, in two runs. You would still approve each run. Leaving out the O-3 scans cuts it to 104 pages, about $1.56." |
| 45 | The same question, on faint zeros. | "Yes, accept all three". It read: "Textract is unsure of most lone zeros. I recommend accepting one when an exact sum proves it. That leaves at least 760 readings for you to check, by my estimate, instead of about 4,350. It narrows your decision 8 (the confidence floor of 95)." Its first sentence was wrong, and the counts do not rest on it: in the old responses for O-2 and O-3, 1,973 of 7,089 lone zeros are under the floor, and they are most of the cells under it (`docs/plans/step-08.md`, fact 3). The least confidence of 50 is the plan's and was not in the message. Decision 46 replaced this rule on December 18, 2026. |
| 46 | "Which rule should count a value under the floor as read: the pinned rule, decision 45 as it stands, or the widened rule?" | "The pinned rule, and bind the rows first". On December 18, 2026 the hub session of step 8 sent him its summary of the stop of the S8-G build, and he answered that summary. It held a table of three rules, each with the readings it needs and what counts without one: "Decision 45 as built", 2,131, "1,227 lone zeros that an exact check passes"; "Widened to any value an exact check passes", 1,892, "239 more cells, 172 of them passing only together with another unsure cell"; and "Pinned rule (the session's recommendation)", "about 2,018", "Any value, zero or not, when every other cell in its passing exact check is sure, read, or pinned the same way". Under the table it read: "Cash is the bulk under any rule. It needs about 1,427 readings, because its sums are rounded and prove no value." "Why not the widened rule. Example 9 on the sheet I sent shows the risk. On FY2008 Q2, two faint 2,500,000s pass their check together, and would pass just as well as 2,600,000." "My view. I agree with the pinned rule. It differs from decision 45 mainly by counting 66 non-zero numbers that an exact check pins, and by asking for readings of up to 78 zeros that 45 accepts today." "Order of work. I'd have the session bind the O-2 rows and recount before it records anything, so you see the true total." He was also told that "The session counted cells only in rows that bind today", that the hub's own count of words finds about 835 more O-2 cells under the floor outside that count, and that the hub's guess of 250 to 320 more readings puts part two "near 2,300 to 2,450 rather than 2,000". That range is a guess and not a count. He saw two sheets drawn at 200 dpi from the archived scans: eight example cells, each boxed on its row, and example 9, FY2008 Q2 page 20, the projection of Art Museum Subsidy boxed on its row. Worked out after he answered, and not his words: a cell under the floor of 95 whose words read as a number is pinned when a `PASS` of a `BLOCK` check with a bound of zero reads it, and every other cell that check reads is a word at or over the floor, a reading, a correction, or a cell pinned the same way. A `WARN` check, a check that misses an operand, a rounded check and an acknowledged failure pin nothing, and a cell that no check pins needs a reading. The rule sets no least confidence, as the count of about 2,018 assumed, so the zero floor of 50 of decision 45 goes. It reaches Table O-2 and the four cash tables, the tables whose cells that count held, and Table P-1 keeps its floor. "Bind the rows first" sets the order: the O-2 rows of FY2008 to FY2014 Q2 bind and the count is rerun over every bound cell before any reading, correction or acknowledgment of these tables is recorded, and he sees that total first. The S8-H build extends the rule to Table O-3 as a choice of the build, which the owner may overturn (`docs/deviations/step-08.md`). |
| 47 | "Which should it be for FY2010 Q4's Under (Over) column: withhold it, publish it as printed with acknowledgments, describe it as reversed, or leave the edition held?" | "Let's leave out the column on that 2010 cash report". He answered on December 19, 2026. Before he answered, the hub session of step 8 showed him two drawings of PDF page 70 of the June 30, 2010 report: the row labels beside the last four columns, and the whole page with the ten failing sums marked. It told him "No digit is misread", that each column adds down to its total, and "The trouble is across each row". It showed him a table of ten lines, each with Total, Accrued, Current Revenues, Under (Over) as printed, and what the caption gives: Property Taxes 409.8, blank, 398.9, 10.9, (10.9); Wage, Earnings, NP Tax 1,132.1, blank, 1,136.3, (4.2), 4.2; Realty Transfer Tax 118.4, blank, 114.7, 3.7, (3.7); Sales Tax 184.2, 20.0, 204.8, (1.1), 0.6; Business Privilege Tax 358.7, blank, 376.7, (12.5), 18.0; Other Taxes 93.8, blank, 94.7, (0.9), 0.9; Locally Generated Non-tax 229.9, 0.0, 247.3, (17.4), 17.4; Other Governments 649.9, 190.0, 855.7, (15.8), 15.8; Other Governments-PICA 284.4, 6.0, 288.2, 2.2, (2.2); Total Current Revenue 3,478.1, 232.1, 3,750.3, (35.1), 40.1. It said that seven lines are the exact reverse of the caption, that Sales Tax is off by 0.5 and Business Privilege Tax by 5.5 and fit neither way, and that the total line is the sum of the printed column, so it carries their net 5.0. It said that FY2008 Q4 follows its caption (Property Taxes, 406.0 collected against a budget of 399.7, prints (6.3)), that FY2009 Q4 and FY2010 Q3 print 0.0 on every line, and that FY2010 Q4 is the only scan where this sum fails. It gave four choices. The first, which the hub recommended: "Withhold the column on this page. Everything else on the page publishes, and the 11 cells of Under (Over) publish no value, with the reason. The positions release already withholds cells whose printed values don't mean what their column says. Anyone can still work the figure out from the other three columns." The others: publish as printed and acknowledge the ten sums; describe the column as reversed for this one edition; leave the edition's cash held. The hub also wrote: "I have not checked how much code it needs on the cash tables." |
| 48 | "Want me to start the S8-J session with its check changed to 318 of 323 gates and the five FY2008 gates named as held?" | "Let's do it". He answered on December 20, 2026, and said nothing else. Before he answered, the hub session of step 8 showed him: "The plan's last check requires all 323 gates to pass. Five do not, all in the two FY2008 scans:", then a table of two columns, "Gate" and "What holds it", with four rows: "Cash, FY2008 Q1 and Q2", "No sum fails. The 169 blank cells leave whole checks with nothing to compute."; "Table O-2, FY2008 Q1", "Pages 23 and 24 bind no row for 11 departments, Police and Human Services among them."; "Table O-2, FY2008 Q2", "Textract reads the heading's year as 2003, and three sums fail."; and "Table O-3, FY2008 Q2", "Textract reads `FY 08` where the page prints `FY 06`, and 13 totals fail." Then: "I recommend changing the check to 318 of 323, with the five gates named as held, and reading the two scans in a piece of their own afterward. That is what you did at step 7 (decision 35), and FY2008 Q2's positions followed in pull requests 102 and 103. The other choice is to hold S8-J until the five pass. That needs a person's reading of the 169 cash cells and the O-2 rows, plus a new kind of record for a misread heading, which is a build of its own." Worked out after he answered, and not his words: the hub corrected two of its sentences in its next message to him. Table O-2 of FY2008 Q1 lacks 11 rows, not 11 departments: six departments (Historical Commission, Human Services, Managing Director, Supportive Housing, Police, Public Property) and Human Services' five lines. In the cash of FY2008 Q2 two sums fail and an acknowledgment covers each, so none is open. The 169 blank cells of the two cash gates are null readings of the records, 86 of FY2008 Q1 and 83 of FY2008 Q2. The session's `datadesk check` at `ee11d47` passes 318 of the 323 gates: 76 of 76 of Table P-1, 19 of 19 of the obligation history, 74 of 76 of cash, 74 of 76 of Table O-2 and 75 of 76 of Table O-3. The five that stop are `qcmr_cash` and `qcmr_obligations` of `qcmr:2007-09-30:none` and `qcmr:2007-12-31:none`, and `qcmr_personal_services` of `qcmr:2007-12-31:none`. The cash of FY2008 Q1 gives 190 results and no failure, and stops on 12 `check_all_missing` findings, and that of FY2008 Q2 gives 190 results and two failures, both covered, and stops on 11. Table O-2 of FY2008 Q1 gives 296 results and three failures, all covered, and stops on 11 `missing_row` findings, 10 `unknown_row` findings of pages 23 and 24, 8 `blank_cell` findings of the row printed `Information Mayors Office` on page 24 and one `check_all_missing` of `departments_add_up`. Table O-2 of FY2008 Q2 gives 347 results and three open failures, and stops on them, on a `heading_mismatch` of page 20, whose headings print fiscal year 2003 as Textract reads them, and on one `check_all_missing` of `departments_add_up`. Table O-3 of FY2008 Q2 gives 830 results and 79 failures, none covered: 62 open failures of BLOCK checks, of which 13 are totals (`departments_add_up`) and 49 printed differences, and 17 of `parent_is_sub_blocks` at WARN. It stops on the 62, on three `heading_mismatch` findings of pages 26, 27 and 31, 80 `unreadable_cell` and 475 `unpinned_value`. So Table O-3 fails in 49 printed differences besides the 13 totals he was shown. |
| 49 | "Do you sign off on the 43 corrections, with the 5 left blank?", and then "Should I publish release 2026.12.21 as built to the release bucket, and start the build that adds the 43 signed cells with a yes to all three questions?" | "Yes, sign off on the 43", and then "Yes". He gave both answers on December 21, 2026, and said nothing else with the second. Before the first answer the hub session of step 8 sent him 15 sheets, `signoff_a.png` to `signoff_o.png`, drawn from the City's archived files. For each of 51 proposed cells of Tables O-2 and O-3, and for two published cells in doubt, a sheet shows its crop, its row under the column heads, what Textract read, the proposed value, the old release's value, the earlier readers' reads and two blind reads by `gpt-6.3-astra`. With the sheets came a table of three columns, "My take", "Cells" and "Which", with four rows: "Accept, a blocking check proves the value", 25, "Group A's 15, plus 10 from group C: P17, P27 to P32, P36 to P38"; "Accept, read and not proven", 18, "P01 to P06, P10 to P13, P39, P43, P45 to P47, P49 to P51"; "Leave blank, a digit is in doubt", 5, "P40, P41, P42, P44, P48"; and "Wait with the held FY2008 Q2", 3, "P07 to P09". Of the cells where only a separator is in doubt it said "These tables print whole numbers, so it can only be a comma." It also said "The corrections get tested when written. Each one runs through the checks, so a wrong value that breaks a sum stops its edition and shows up at once." Before the second answer the hub sent him the plan `docs/plans/signed-scan-cells.md`, as revised at `df0f49e`, and a message. Under "Two things I told you before you signed that were off" the message said: "I called 18 cells "read and not proven". A passing sum actually reads 16 of them. Only P45 and P46 have no sum that can run." and "I said the 43 would go in the first release. The first release is ready now, so the plan puts the 43 in the release after it." Under "Three questions in the plan, each with my recommendation of yes" it said: "Any digit, when a sum proves it. Ten cells read a 0 where the scan read a 1, a 4, a comma, a `t` or an `a`. The limit you saw in December allowed only look-alike digits such as 5 and 6. Each of the ten is proven by a sum of its own row."; "No sum, when the scan read every digit. 24 cells keep every digit and only change a point, a comma or a letter that stands for a digit. A sum reads 22 of them anyway. P45 and P46 would publish as your reading, marked `unchecked`."; and "A failing warning-level sum. P30 is proven by its own row, but its block's parent line already fails against its divisions in 8 of 11 columns on `main`. The rule would let such a failure pass a cell that an exact sum proves." Under "Calls I made that you can overturn" it said: "P04 needs one new acknowledgment: its column total is off by 1 because the page's target total is off by 1, which an existing acknowledgment already covers."; "Five of the 43 go in as plain readings, since the scan's digits were already right."; "A lone `B`, `D` or `Q` may be read as its digit with no sum."; and "The manifest note on corrected rows gets new words, since "a look-alike digit" is no longer true of every corrected row." It told him of the twelve findings of the plan's review, and said of one: "The "no sum needed" case reached the cash tables, where moving a decimal point keeps every digit but changes the value. It now applies only to columns that print whole numbers, which is all of O-2 and O-3." Worked out after he answered, and not his words: the rule is shapes 1 to 6 of the plan, and section 16.4 states it. A correction reads one number word, or one glyph alone, as another number with the sign the word prints. It prints the decimals its column declares. One that changes a digit needs a passing check that fails with the value OCR read. One that keeps every digit needs none in a column that declares its decimals. A failing `WARN` sum stops a corrected part that no exact pass proves. The 43 are 38 corrections and 5 readings, with one new acknowledgment. The build's runs bear out the hub's counts: a passing sum reads 16 of the 18, 12 of them at `BLOCK` and P39, P47, P50 and P51 at `WARN` alone; each of the ten zeros has a passing `BLOCK` check of its own row; a passing sum reads 22 of the 24, P47 at `WARN` alone; and the parent line of P30's block fails in 8 of its 11 columns without P30 and in 9 with it. Three sentences do not hold as written. The rule takes any of the nine glyphs that OCR confuses for a digit, `B`, `b`, `D`, `d`, `O`, `o`, `Q`, `q` and `&`, and not a `B`, a `D` or a `Q` alone; the 43 hold only those three. The case with no sum reaches every column that declares its decimals, which takes in Table P-1 and the Budget in Brief's obligation history beside O-2 and O-3, and each of them prints whole numbers. A wrong value of P39, P50 or P51 would break a `WARN` sum alone, which stops no edition for a plain reading, and no passing sum reads P45 or P46, so a wrong value there would not show up. He was not asked about the decimals test, the declared columns or the order of the two releases, so each is a call he may overturn (`docs/deviations/step-08.md`). |
| 50 | "Do you sign off on the 169 cells of batch 1, with A009, A063 and A013 left blank and the five waiting for batch 2?", and then "Should I start the Opus build session for the FY2008 cash pull request, with a yes to its three questions as recommended?" | "Yes, sign off on the 169", and then "Yes". He gave both answers on December 21, 2026. Before the first answer the hub session of step 8 sent him the results of batch 1, a review by `gpt-6.3-astra` of 177 cells: the 169 cash cells of FY2008 Q1 and Q2 with a null reading, and the 8 cells of Tables O-2 and O-3 that decision 49 left unsigned. He was sent sheets 01 to 17, which hold the 8 cells and the 55 cash cells with a flag, and was told that sheets 18 to 46, of the other 114 cash cells, were on disk. Its table had three columns, "My take", "Cells" and "Which", and four rows: "Accept: a check proves it, or it confirms what the scan read", 165, "162 cash cells, plus P09, P42, P44"; "Leave blank: Astra could not decide between a 6 and an 8", 2, "A009, A063"; "Leave blank: the sums pass with Astra's value and with the scan's", 5, "A013, A056, A107, A152, A153"; and "Wait for the next batch", 5, "P07, P08, P40, P41, P48". It said "FY2008 Q1 cash passes" and "FY2008 Q2 cash passes with two new acknowledgments", and asked "Do you sign off on the 165, with 7 left blank and 5 waiting for the next batch?" He answered "Should you show me any pictures to sign off on ones Astra couldn't figure out? And opus 5.6 is out. Should we ask for its review on any?" The hub then sent him four sheets, and later six, of ten contested cells: the seven left blank, and A129, A144 and P44. The six add each reader's value: the scan, Astra, two blind reads, one review with the full context by `claude-opus-5-6`, and the estimate of a prototype digit classifier that he had proposed. It said of A056 "Three later reports print 5.8, and both sums close", of A107 "The row closes only at 27.6", of A152 "Its parts add to it, and Q3 and Q4 print it" and of A153 "Two separate sums give it", and "Sign 169: the 165 from before, plus A056, A107, A152 and A153. As before, that carries the two new FY2008 Q2 cash acknowledgments". Before the second answer the hub sent him the plan `docs/plans/fy2008-cash.md` with three questions. On the two acknowledgments it said "Total Disbursements prints 3,982.7 and its parts add to 3,803.3. The 179.4 missing is Prior Year Encumbrances, which prints a Total of 0.0 where its months add to 179.4", "Total Cash Receipts prints 3,787.9 and its parts add to 3,787.5, which is 0.4 short" and "I recommend yes. Without them FY2008 Q2 cash stays held and Q1 releases alone." On two cells that he had not been asked to sign it said "Total Current Revenue's Total stays 3,696.3, as the scan read it" and, of Locally Generated Non-tax in May, "I recommend it publishes 17.8, as the scan read it, and waits for the rule of question 3. The other choice is a blank." On A056 and A107 it said "I recommend yes to that rule as the next small piece, with the two cells blank in this release." Worked out after he answered, and not his words: 167 of the 169 are records, 148 readings that give the number the scan read and 19 corrections. A sum passes with each correction and fails with the scan's value, but for three whose text reads as no number: A030 and A111 keep every digit, and P09's sum is exact. A sum with a tolerance refutes the scan's value and does not single out his: between 3 and 13 values of one decimal pass in place of each of the 17 cash corrections, and he was told that a check proves these cells and not this limit. A152 and A153 are proven once two cash totals leave out a line that prints nothing (shape 2 of the plan). A056 and A107 wait, since each sum that reads them passes with his value and with the scan's, and "The row closes only at 27.6" means that A107's row adds exactly at 27.6 alone. The message that asked him to sign those two did not say that no rule recorded them, and the first message did not say that Total Current Revenue's own months add to 3,696.7. So A009, A013 and A063, which he left blank, and A056 and A107 keep their null readings, and 17.8 publishes with no record. Both cash gates of decision 48 pass. Three of its five are still held, Table O-2 of FY2008 Q1 and Q2 and Table O-3 of FY2008 Q2, and P09 is recorded in the second of them. `docs/plans/fy2008-cash.md` holds more of each message. |
| 51 | "Yes to both questions as recommended, and start the Opus build?" | "Yes". He answered on December 22, 2026. Two answers came before it. On December 21, 2026 question 3 of `docs/plans/fy2008-cash.md` said that publishing A056 and A107 "takes a new kind of record: his reading of a digit, marked in the release as one that no sum can test", and recommended "yes to the rule, planned as the next small piece, with the two cells blank in this release". He answered "Yes" (decision 50). On December 22, 2026 the hub session told him pull request 120 was verified and gave "Two things to weigh before you say publish. Neither is a wrong number." The first: "Four record reasons say too much. For A020, A060, A102 and A109 the reason says "The crop shows" your value. No reader on file read it from the ink alone. Each stands on its sum and your sign-off." The second: "The release's notes miscount nine rows. Seven values are counted as read "on the page" where the sum and your sign-off give the digit. A056 and A107 are counted as cells a reviewer could not read, though you signed both." It ended "I would publish and fix both with the next piece, the rule for a reading no sum can test, since that piece changes these notes anyway." He answered "Okay do it". After Codex's review of `docs/plans/untested-readings.md` the hub showed him that plan, with its first question, the rule, in six lines: "It applies only to a scanned page."; "It reads one printed number as another number, with the same sign."; "It carries his name, the date, the page and the reason."; "At least one sum must read the cell. Every sum that reads it must be whole and must hold, with his value and with the scan's. A blank elsewhere in a sum stops the cell. If a sum can tell his value from the scan's, the cell takes a correction, as today."; "One sum may read two such cells at most, and must hold with every mix of their values."; and "The release marks the cell `untested`, with what the scan read beside it, and gives it no proof. The release's notes count such cells apart." It said "A056 at 5.8 and A107 at 27.6 both meet it. I recommend yes." The second question was whether Locally Generated Non-tax in May of FY2008 Q2, which publishes 17.8 as the scan read it, may publish 17.6 as his untested reading. The hub sent him the sheet of the cell and gave three things. For 17.6: "its row closes exactly at 17.6 and is 0.2 off at 17.8. Its column is 0.1 off at 17.6 and 0.3 off at 17.8, and no passing revenue month column in the 50 text-layer reports is 0.3 off." For 17.8: "the ink. The scan and both blind crop reads gave 17.8." And "One caveat: the column evidence assumes A107 is 27.6, a value no reader read from the ink. The row evidence does not depend on A107." It said "I recommend yes. Without it the cell stays 17.8 with no mark." It named three of the plan's calls: A107's 27.6 "is the value that closes its row. Its reason will say that no reader read it from the ink"; "P40, P41 and P48 of Table O-3 stay blank, since no sum reads them"; and "The note on corrected rows drops "read on the page" in every dataset." The hub's message said the plan lists nine calls and gave those three. The other six are his to read before the release. Worked out after he answered, and not his words: section 16.5 holds the rule as the plan and the build wrote it out, and the one more blind read of the May cell that the second question asked for printed 17.8. One sum does read each of P40, P41 and P48, `departments_add_up` under `actual_fy1`. It is exact and misses an operand, so the rule leaves the three blank all the same. Two of the hub's claims quoted here were false, which was found on December 22, 2026 after his yes: Opus 5.6's blind crop reads gave 27.6 for A107 twice, and his value of A020, A060, A102 and A109 at least once each. He was told of A107 and asked whether to correct its record before the release, and he answered "Fix it first" (entry 131 of `docs/deviations/step-08.md`). |
| 52 | "Do you want me to write both changes into CLAUDE.md and the design as one pull request for you to read once: the panel rule for scanned cells, and the standing go for builds, releases and landings?" On the panel reading. | "Yes, write both changes up as one pull request". He answered on December 22, 2026, in the hub session of step 8. The answer asks for the write-up. He adopts the rule by landing the pull request that adds this row, and until then section 16.6 is a proposal. The question followed a message of his the same day, which began "I have two issues." The first: "i don't feel like i can reliably weigh in or acknowledge / make decisions on tricky cells right now with the current workflow. I feel like we should maybe build the most robust independent review possible using other agents/models (including the classifier) and maybe publish all but include notes when they are uncertain?" The hub answered "Yes to both. They share a cause: your sign-off stands in as the evidence for a digit, and you see that digit only through my summaries. Four of those summaries were wrong today, so your doubt is warranted." It went on "I would stop asking you to read digits and build what you describe:", in five lines: "Readers: Astra, Opus 5.6 and one more model each read the crop blind, more than once, and the classifier reads it too. Every read is saved as a data file in the repository."; "Checks: code runs every sum under each candidate and looks for other reports that print the same figure."; "Verdict: a rule in code picks the value and a grade, and generates the reason from the files. Today's errors were all sentences I wrote by hand about what readers or sums showed."; "Publishing: every cell publishes with a grade. The grades are proven by a sum, agreed by the readers or another report, or uncertain with the other candidates listed. A cell stays blank only when nothing supports any value."; and "Scoring: the panel is scored first on cells where an exact sum already proves the digit, so "uncertain" carries a measured error rate. This matters more than adding readers, because models share blind spots. In batch 1, 10 of the 39 digits Astra read as an 8 in such cells were 6s." Then: "There are two costs. Some values marked uncertain will be wrong. And this rewrites hard rule 4, which bars guessing and speaks of a human reading. You would approve the rule and its thresholds once, then read one page of scores per batch." A hub finding of December 22, 2026, made after his answer: the hub could not reproduce "10 of the 39". Its recount of `decisions.tsv` of batch 1, which is out of git, compares Astra's blind read of each cell with its decision, digit by digit. Of the 36 digits read as an 8 in the cells decided by ink and a sum, 8 were decided as a 6, and of the 89 in every cell with a decision, 16 were. |
| 53 | The question of decision 52. On the standing go. | "Yes, write both changes up as one pull request", the answer of decision 52, on December 22, 2026. It asks for the write-up. He adopts the rule by landing the pull request that adds this row, and until then the rule is a proposal. The second of his two issues read: "can we speed this process up at all? I feel like i have to sign off on a bunch of stuff. If we really want to make progress can we delegate more or use like a "persistent mode" similar to what codex just rolled out" The hub answered "Your approvals come in four kinds: cell sign-offs, the go to build, the publish and the landing. Part 1 removes the first. For the rest I propose a standing go while every release is private, which is until step 13:", in three lines: "One run: you set the order of pieces once. One Opus session takes each from plan to landing, then starts the next. Codex still reviews and verifies, and Fable only plans and reads each diff once."; "Stops: it comes to you only for money, the old repo, a check that cannot pass honestly, a blocking Codex finding still open after a second fix round, or a release that changes a published value the plan did not list."; and "Digest: you get one per landed piece, with the calls you may overturn. A later release can replace anything, since nothing is public." Under "The limits:" it gave three more: "Codex's new mode: I don't know it, since it is newer than what I know. The nearest thing here is pstack's autopilot playbook, which you start once by typing the command yourself."; "Sessions: the app does not let one session start another without a message from you, so the run stays in one session and uses subagents."; and "The machine: it still runs one heavy job at a time, so a piece takes hours. They would not be your hours." It ended "I would keep three things with you: spend, the first public release and the rule itself. Pull request 121 still needs your publish word under today's rules." `CLAUDE.md` holds the rule ("The standing go"), and section 16.7 says where the write-up goes beyond these lines. |
| 54 | "Do you sign off on the 45 cells as Astra decided them?" | "Yes, sign off on the 45". He answered on December 22, 2026. On December 21, 2026 he had set a standing rule: "My proposal was for any cells needing acknowledgments or human review, let's use Astra 6.3 to review as the "human" first and then i will review its decision." On December 22 he asked "Show me Astra's sheets for Table O-3 of FY2008 Q1". The hub sent one file of 15 pages: "Pages 1-2: the five cells Astra flagged, where its decision differs from its own blind read of the crop", "Pages 3-12: the other 37 cells" and "Pages 13-15: the earlier sheets that hold P40, P41 and P48, the three cells of this table left blank in the first batch." With it came a table of what Astra decided for the 45: "Keeps the scan's digits", 29, "Changes one digit", 12, and "Reads commas where the scan read points, as 4.129.697 to 4,129,697", 4. The hub also wrote: "The 12 digit changes: by Astra's run, each has an exact sum that passes with its value and fails with the scan's. I have not rerun those sums."; "The seven flagged cells are F012, F013, F032, F035 and F040 on pages 1-2, and P41 and P48 on pages 13-14. In six, the blind read saw a 6 as an 8 or the reverse, and Astra goes with what later reports print. F040 is the one to look at hardest. Astra overrules both the scan and its own blind read, 48,095,894 to 46,095,894. The column sum is off by exactly 2,000,000 with the scan's value, and three later reports print 46,095,894."; "What the sums do not settle: for 29 of the 42, no sum alone fixes the value, since it could move together with another cell. Those rest on the ink plus later reports. Only F018 and F019 have no later report printing the same figure, and both are clear ink."; "Astra's "refused" label is out of date.", since the hub had run the kit's rule on the four cells that read commas for points, "and each passes as a correction that keeps every digit."; "The gate has not been rerun on today's code.", since Astra's run "was before the stricter proof rule that landed with pull request 120. Rerunning it is the first step of this piece's plan, and anything that fails comes back to you."; and "I told you P40, P41 and P48 stay blank "since no sum reads them". That was loose. A sum reads each one. It cannot run while other cells in its column are blank." It said "I recommend signing them." and asked the question. A correction by the hub, made after his yes: "In six, the blind read saw a 6 as an 8 or the reverse" holds for four, F012, F013, F032 and F035. In P41 the blind reads gave a last digit 8, or left it open, where the scan read 9. In P48 one of two blind reads gave a first digit 6 where the scan read 5. No value he signed changes (entry 132 of `docs/deviations/step-08.md`). Worked out after he answered, and not his words: the 45 are the last null readings of `qcmr_personal_services`, and `docs/evidence/signed/fy2008_q1_o3_cells.tsv` lists each. 29 are readings and 16 are corrections, 12 of which change one digit. The gate rerun on the code of pull request 122 passes with the 45 in, and each of the 12 has an exact sum that fails with the value the scan read. `docs/plans/fy2008-q1-o3-cells.md` holds the rest. |
| 55 | "Do you approve the panel rule and its thresholds as the score page gives them, so I can publish private release 2026.12.26 and merge pull requests 124, 125 and 126?" | "Yes". He answered on December 23, 2026, in the session of the run, and said nothing else. The session had sent him `docs/evidence/panel/scores.md`, the page whose sha is in `docs/evidence/panel/approval.tsv`, with a message. It gave the counts of the second half, 199 of 200 `agreed` and 85 of 99 `uncertain` cells right, and the three cells of the release with their values, 11.8, 23.6 and 3.6, and the other option of each. It recommended yes, and said "A stricter setting would have avoided that one `agreed` mistake, but got 281 values right instead of 284." He first asked about the one `agreed` cell that is wrong, the Mayor's Office of FY2008 Q2, 67 for 57: "That agreed mistake was because i said 57 earlier? I was probably just signing off on whatever was presented. That's not necessarily right". The session answered that the page's sums give 57, as 54 + 3 = 57 and 67 - 57 = 10, and sent the row drawn from the scan. It also said that the panel has not read the other 204 cells he signed, and that about 175 of them lean on his sign-off. Then it asked the question again. |
| 56 | "Do you want me to accept the Opus 5.5 answer for this one call, and add that single exception to the panel rule?" | "Sure". He answered on December 24, 2026, in the session of the run. One of the 258 calls that read batch 2 had been stopped by a safeguard of Opus 5.6, and he had answered "Yes" to "Do you want me to run that one stopped Opus call again, with the same 19 images and the same instructions?" The message with the question said that the safeguard flagged the call again after image 16, that Claude Code switched to Opus 5.5 by itself and that Opus 5.5 finished all 19 cells. It said that the rule names Opus 5.6, so the collector refused the answer, and that the session had compared it with no other read. It gave him two other ways, to grade the 19 cells on five reads, or to leave the call out, which would hold both tables. It recommended the exception and said "The catch with option 1 is that Opus 5.5 was never part of the accuracy test you approved." |
| 57 | "Should I make both changes to the panel rule, so the two FY2008 Q2 tables can be published with their uncertain cells marked and their failing sums named?" | "Make both changes and you permission to use more credits". He answered on December 24, 2026, in the session of the run. The message above the question gave the two changes in these words: "**Choose cells together:** the rule may change several cells at once, only to values the readers read, and only when a single combination leaves the fewest sums failing. Those cells stay marked uncertain." and "**Publish with a note:** after the re-read, a failing sum that uses an uncertain cell no longer holds back its table. The release names the sum and how far off it is." It also said "The second change loosens a check, so a few wrong numbers could be published, though marked uncertain. Releases are still private, and a later one can replace them." On the sure numbers it said "Misread 'sure' numbers: the sums point to five, but the scan is too blurred for me to confirm them by eye. One is a number you signed: Zoning Board of Adjustment, 167,440, which the sums put at 157,440. The panel would re-read all five without being told the sums." The words "a number you signed" were wrong. A build recorded that reading (pull request 112), and the session told him so. Worked out after he answered, and not his words: the sentences quoted here do not say three things. A sure number of the batch that keeps the scan's may change with the uncertain cells of its row. When a combination mends a sum, the cells that it did not change are decided again, so a grade can rise. The rule was written after the reads of batch 2 were seen, and entry 207 of `docs/deviations/step-08.md` counts what it changed. Nor do they say three things of the second change. The sure numbers of a sum that is named keep their place beside its uncertain ones, with the proof `acknowledged` and not `unchecked`. The rule holds for every later edition too, and not for these two tables alone. A sum with no printed total still holds its table, since there is no number to say how far off it is. The check of the sums then read all five numbers as the tables held them, and the panel read them anyway, as batch 3, since he had been told that it would (entry 210). |
| 58 | "Should I widen the classifier setting, require the classifier's agreement for "agreed", and correct the release note, with your yes also approving the updated score page?", and then "Should I have the rule skip the settings that check the classifier twice, so it keeps the setting you approved, with your yes also covering the score page that explains this?" | "Yes, make both changes and correct the release note", and then "Yes". He gave both answers on December 24, 2026, in the session of the run. He had asked whether the panel of models and the classifier is the best way to read these digits, and two reviewers had read the rule and its results. The message above the first question told him: "**The classifier's second choices are cut off too tightly (both reviewers).** A wider setting scores the same on the test cells. In these tables it corrects the Free Library number to 41,531,065, which two later reports also print. It also leaves O-2 with no failing sums."; "**"Agreed" ignores the classifier when it disagrees (both).** On FY2008 cells with known answers, when all six AI reads matched and the classifier agreed, they were wrong 1 time in 152. When it disagreed, they were wrong 4 times in 10."; and "**The release note is too rosy (both).** It says 85 of 99 uncertain numbers were right on the test cells. On harder numbers from these tables, it was 77 of 100." A table gave now and after: proven 166 and 190, agreed 349 and 373, uncertain 303 and 255, and failing sums 15 and 13. Then: "**What changes:** only the Free Library value. One other number drops from proven to uncertain, and the three cash numbers already published stay the same."; "**Test cells:** the same 284 of 299 are right, and the one wrong "agreed" becomes uncertain."; and "**The catch:** we chose these changes after seeing the results, so those test cells are no longer an untouched check. The score page will say so." It also told him that one read of each model instead of two, a stronger classifier and numbers built digit by digit are not part of this. The build then found that the consent makes another setting win. The message above the second question told him: "If several settings make no "agreed" mistakes there, it takes the one that marks the most numbers "agreed". Now that "agreed" also needs the classifier, a different setting wins by two numbers, 182 to 180. That setting does worse overall". A table set the setting he had approved against the one that the rule would pick: test cells right, 284 and 281 of 299; wrong "agreed" on the scoring half, 0 and 0; proven, agreed and uncertain, 190 / 373 / 255 and 165 / 342 / 311; failing sums, 13 and 15; and the Free Library, 41,531,065 "(two later reports print this)" and 41,531,085 "(unchanged)". It said "The setting that wins belongs to a group that already required the classifier's agreement in its own way. Your change now requires that everywhere, so the group checks the classifier twice." and "**The catch:** I'd be changing how the rule picks after seeing the results. The score page would say so and show both counts, 182 and 180." Worked out after he answered, and not his words: a cell that loses only the consent keeps the value that its reads agree on, since ranking its candidates afresh gives 281 of the 299 test cells their proven value against 284. He was not shown that choice or those two numbers for it, so it is a call he may overturn (entry 215 of `docs/deviations/step-08.md`). |
| 59 | "Should I leave Table O-2 for September 2007 unpublished, merge the first pull request without a release, and move on to the fiscal 2007 reports?" | "Leave it unpublished". He answered on December 27, 2026, in the session of the run, and said nothing else. The panel had read 359 numbers of the table, and `datadesk panel decide` had stopped at the bound of section 16.6, with no record written. The message above the question said: "Table O-2 for September 2007 can't be published well from this scan, and I recommend leaving it unpublished." It told him that a test in memory had run the rule to its end by another way of counting, and a table gave 6 numbers proven by a sum, 28 agreed and 326 uncertain. Then: "all 63 numbers in the seven shaded rows are uncertain. In 15 of those rows' 21 sums, no combination of the readings adds up. So either a number was misread every time or the printed sum itself is off."; "263 of the other 297 numbers are uncertain too. Even if I ignore the failing sums, only 71 of those 263 would settle."; and "60 sums fail, including the department total in all nine columns." It gave the other choice as the table published with the marks, after his OK to the other way of counting and about 96 more model calls. On this choice it said: "I'd merge the first pull request, which has the code for this table's rows, once it passes its final read. It changes no published number. The readings stay saved on their branch, so they won't need to be run again." |
| 60 | "Should I keep going with all four fiscal 2007 reports, and leave a table's 2006 quarters out of the public release if its 2007 quarters can't be read?" | "Yes keep gping". He answered on December 28, 2026, in the session of the run, and said nothing else. He had written: "There's some value in continuous coverage of reports. I'm wondering if the work for the FY 2007 reports isn't worth it if the coverage will have gaps". The session answered: "I'd keep going, but treat fiscal 2007 as all four reports or none." A table gave where each table starts without the four reports and with them: staffing costs (O-3) and cash flow on September 2007 and on September 2006, positions (P-1) on September 2007 and on March 2007, each with no gaps, and spending (O-2) on December 2007 with no gaps and on September 2006 with "one gap: September 2007". On whether the reports of 2007 can be read it said "Probably", from one spending page of each. It said that the full-year actuals by department are already in the fiscal 2008 reports, that the panel would read 611 numbers of the reports of 2006 and about 2,000 to 2,500 of those of 2007, and: "If a 2007 table turns out to be unreadable, I'd leave that table's 2006 quarters out of the public release too." |
| 61 | "Should I add this decimal point step to the panel rule for the cash tables, with your yes also covering the updated accuracy page?" | "Yes, add it and update the accuracy page". He answered on December 28, 2026, in the session of the run. The message above the question gave the addition in these words: "in the cash tables only, a number read with no decimal mark gets its point before the last digit." It said that on one page of the December 2006 cash tables two numbers "would come out ten times too big: 13 instead of 1.3, and 3667 instead of 366.7", and that of the 47,288 cash numbers that can be read in every report held only four show no mark there, all on that page. Under "The catch" it said: "the panel would be adding a mark no reader saw, which the rule doesn't allow today." It told him that the two numbers come out right, that the page's own sums support both, that four numbers move from uncertain to agreed, one of them the 1.3, and that no other value or grade changes among the 611 unclear numbers of the reports of 2006. Of the page he approved it said: "The accuracy page you approved lists the rule's wording, so it would gain this sentence. Its scores stay the same, and no new model calls are needed." The other choice it gave was to leave the cash tables of December 2006 unpublished. |
| 62 | "Should I let the other two models and the scan text confirm a number when Astra misreads it, so these two tables can be published?" | "Yes". He answered on December 28, 2026, in the session of the run, and said nothing else. The message above the question said that the 2006 tables of spending by department for September and of staffing and payroll for December were blocked, and that the other four were ready. It said: "three of the City's printed totals are off by $1 or $2. We publish a total like that only after confirming we read every number in it correctly. Today that takes two matching reads from one particular model, Astra, and it misread six of the numbers." It said that for all six "the other two models read the same value as our table both times, and so did the original scan text", that the session had looked at the images and all six are easy to read, and that none of Astra's readings would make the totals add up. It gave the change in these words: "a number would also count as confirmed when both reads from each of the other two models match the scan text. No published number or grade changes. The notes would still list each total that doesn't add up." The other choice it gave was to keep the check, with both tables out of the release. |
| 63 | "Should I cut those words from the panel rule and accuracy page, and make the two rule changes and the count fix in `CLAUDE.md`, worded as above?" | "Yes". He answered on December 28, 2026, in the session of the run, and said nothing else. The message above the question said that the new decimal point sentence "says cash numbers always print one decimal. That's wrong, because four of them print three, such as 861.974." It gave the sentence without the words "whose numbers print one decimal": "In the cash tables a read with no mark for the point has it before its last digit (decision 61)." It said: "This doesn't change how the rule works, or any score, value or grade." For `CLAUDE.md` it gave the sentence that hard rule 4 gains at its end, the words that take the place of "which `gpt-6.3-astra` first checks against the page" in the standing go, and the count of saved reports, 79 from the City and two from the Wayback Machine. `CLAUDE.md` holds the two in the words that he was shown. |
| 64 | "Should I remove those 240 fiscal 2013 position counts in the next private release?" | "Yes". He answered on December 29, 2026, in the session of the run, and said nothing else. He had asked: "What's the issue with the positions count in the 2026 and 2013 releases?" The message above the question said that the City "appears to have made the same mistake twice: it didn't update one column of its positions table", that the General Fund column was updated while "the Other column still holds counts from a year earlier", and that the Total mixes two years. A table gave Human Services at June 30, 2012 as 804, 830 and 1,634 in the June 2012 report and as 804, 48 and 852 in all four fiscal 2013 reports, and another gave Fire at June 30, 2026. It said that the total of all departments is 657 too low, 25,715 for 26,372, that most departments are off by a few positions, that the 240 counts are "30 rows, two columns each, in four reports", and that the 64 counts of 2026 are already left out. It said: "No good data is lost, because the correct June 2012 numbers are already in the release from the June 2012 report." It also said that the final review "only caught them last night", which was wrong: the review of pull request 88 had noted the gap and read it as the City's restatement. Later that day he was told that the release tool lists the 240 as "changed keys" and not as "removed rows", that the rules stop a run for any changed key, and that the release would be published only if those 240 were the only ones. Asked "Can I publish the next private release with those 240 fiscal 2013 counts listed as changed keys, as long as they are the only ones?", he answered "Yea". |
| 65 | "Should I drop the June 2007 comparison check from the plan and remove its unused code?" | "Sure drop the check". He answered on December 29, 2026, in the session of the run, and said nothing else. The message above the question said that the plan he approved has a check for the June 2007 report that "compares two text versions of the scan and expects exactly three differences". It said that the second version would be text inside the City's PDF, that a count of the words on all 18 table pages finds none, that the old project's copy had some only because that project scanned it again in 2018, and: "So this check can't be run on the City's file." It recommended to "drop the check, and remove the comparison code that was started for it", said that nothing else uses the code, and that the June 2007 numbers "would still be checked in two ways: three models read each unclear number separately, and the City's own totals test the results." The other choice it gave was to bring in the old project's 2018 copy as the second version, which it did not recommend, "because it isn't the City's text, and an earlier look found about 140 differences in it, not three." |
| 66 | "Should I change the review rules so that a weak test alone goes on the follow-up list, starting after the 2007 reports?" | "Yes, make the reviews lighter after the 2007 reports". He answered on December 29, 2026, in the session of the run. He had asked: "are we being too careful and sacrificing speed?" The message above the question said: "If the code is right and only a test is weak, it goes on the follow-up list and doesn't start another fix round. Wrong numbers, failed checks and broken hard rules would still stop the work. The risk is that a weak test could miss a later mistake, but I'd still compare every release with the previous one, row by row." Later that day the run stopped on one such finding of pull request 143, and he was asked "Can I apply the lighter review rule to the rest of the 2007 work now, and put this finding on the follow-up list?" He answered "Yes". `docs/plans/README.md` holds the rule, and `CLAUDE.md` the two places that name the stop. That a clause with no test at all still blocks is a choice of the run, and he was told of it. |
| 67 | "Should I make this change to the panel rule, with your yes also covering the updated accuracy page and the 13 grade changes?" | "Yes". He answered on December 29, 2026, in the session of the run. He was first asked it under a message that gave the change in these words: "a number that's still unsettled starts from the value all six model reads give, when they agree, before any classifier guess is tried." It said: "The sums can still overrule it, and "agreed" still needs the classifier to match." A table set the March 2007 cash table under "Higher limit, same rule" against "With the change": numbers that no model read, 19 and 0; main sums that fail, 12 and 1; proven, agreed and uncertain, 17, 65 and 164, and 28, 95 and 123. It told him that no value changes among the 1,432 released numbers that the panel has read, that 13 numbers of the December 2006 cash tables move from uncertain to agreed, and that the accuracy page gains the sentence and keeps its scores. Under "The catch" it said: "I found this change after seeing the 2007 results. It also leans more on the models, so if all six reads make the same mistake and no sum catches it, the wrong number stays." The other choice it gave was to leave the table unpublished, which under decision 60 keeps the other cash tables of fiscal 2007 out of the public release. He then asked "What's your recommendation and what's the issue". The session recommended the change, gave one number as an example, 4.6 in all six model reads and in the scan's text, for which the rule took the classifier's 4.0, repeated the risk, and asked the same question again. |
| 68 | "Should I change the staffing cost check to allow that one blank, and update the fingerprint for the four reworded explanations?" | "Sure". He answered on December 29, 2026, in the session of the run, and said nothing else. The message above the question said that an older check "says no staffing cost table may ever have a blank from a number we couldn't read", and that March 2007 has one, "the Zoning Board's gap between projected and target spending", where the page shows "a zero with a speck in front, so the models read `.0` or `,0`." It said that the number is almost certainly 0, since the projection and the target both read 396,718, and: "But your rules don't let me fill it in from the other numbers, so it stays blank." It recommended to "change the check to allow that one blank and no other." The other choice it gave was "to leave out the whole March table, 2,574 numbers, over one zero." On the fingerprint of the December 2007 records it said that the rule change of decision 67 "also reworded the explanations on four of them", and: "No number or grade changed." |
| 69 | None was put to him as a question. A message of the run said: "March 2007 cash shows "Other Funds" at April 30 as -11.0, marked uncertain. I looked at the page: that minus sign is a stray speck, and the column only adds up with +11.0. But the scan text and all six model reads gave -11.0, so your rules don't let me correct it without you." | "Correct and acknowledge that number". He answered on December 29, 2026, in the session of the run, and said nothing else. He had the message and no image. The session sent him the crop of page 72 after he answered. Worked out after he answered, and not his words: the cell takes a correction with him as its reader. Decision 49 let no correction change a sign, so a correction may now also drop the one minus that leads a number word, when it changes nothing else and a sum proves it. No other cell takes one by this decision. |
| 70 | "Should I use the City's current June 2021 report and make those three changes?" | "Yes". He answered on December 30, 2026, in the session of the run, and said nothing else. The message above the question said: "Step 9's check says every one of the old project's 74 notes about City totals that don't add up must still match its page. **73 can, but June 2021's can't**, because the City replaced that report in December 2021." A table gave the gap of the "Total General Fund and PICA" line in the old version and in the City's current report: last year's June, 63,969,128 in both; last year, year to date, 63,969,133 and 65,350,121; this year, year to date, 53 and 52. It named three changes: the check "would say 73 notes carry over as they are, and June 2021's is rewritten for the current report"; in the list of old amounts "the two changed gaps get their new values"; and the June 2021 note "would cover all eight amounts on that line that don't add up in the current report, each checked against the page." It said that the City's numbers are still published "exactly as printed, with the mismatch noted." The other choice it gave was "to publish the preliminary version, which leaves the check alone but uses numbers the City has since replaced." Not in the message: the current report prints the year to date twice, before and with accruals, and last year's gap before accruals is still 63,969,133. |
| 71 | "Should I add this exception to hard rule 4 in `CLAUDE.md`, so the five scanned books can be published?" | "Yes, add the dash exception". He answered on December 31, 2026, in the session of the run, and said nothing else. The message above the question gave the words for the rule: "One exception stands: in the fund summary and the revenue schedules of the Budget in Brief for FY2011 to FY2015, which are scans, a cell that OCR read as `--`, `:`, `;` or `I` alone is the dash that the page prints, however sure OCR was. A list names each such cell with its ink, and a test rebuilds it from the pages." It said that the software "was unsure of about 3,250 of those marks, and read about 1,000 more as `:`, `;` or `I`", that "every one is a `--`", and that with them as zero in the fund summaries "17,005 of 17,007 sums come out exactly, and the other two are off by 1". It also said: "In the fund summaries the dash would count as zero. In the revenue schedules it would stay "no value", because some subtotals there include amounts that aren't itemized", and "This also relaxes your 95% confidence minimum for those cells." He had two sheets of crops with it, 107 crops of cells that OCR read as `:`, `I` or `;`. He was reminded of it once: "a yes or no on the dashes in the five scanned books". Worked out after he answered, and not his words: the rule already held one exception, that of decision 61, so its sentence begins "A second exception stands, by decision 71". |
| 72 | "Should I make these three edits, so the seven cells count as dashes?" | "Yes". He answered on December 31, 2026, in the session of the run, and said nothing else. The message above the question gave the three edits: hard rule 4 in `CLAUDE.md` adds "So is a cell of those tables in which OCR read no word, when all six panel reads give it as two hyphens."; the first clause of the panel rule is to "say that such a cell is a dash, so the panel doesn't decide it"; and the accuracy page is to "update its wording to match. If any score changes, I'll come back to you before going further." It said that the seven are cells "of the fiscal 2011 and 2013 books" in which "the page prints `--`, but the scanning software read nothing", that "three AI models each read them twice and saw `--` every time", and that with a yes "five become zeros in the fund summaries, and two are recorded as dashes with no value in the revenue schedules". With a no, "the fiscal 2011 and 2013 books stay out of this release". The session had sent him one sheet of crops earlier that day, of the 18 cells in which OCR read no word, with the caption "The first seven print two hyphens, and the other eleven print nothing." Not in the message: the cells are two on page 59 and one on page 78 of the FY2011 book, and four on page 73 of the FY2013 book (BIB-Q83). |
| 73 | "Should I change the rule so a table gives a warning instead of a block when every budget in it is zero and every percentage is a printed dash?" | "Yes, make that change". He answered on January 1, 2027, in the session of the run, and said nothing else. The message above the question said that page 73 of the 2010 report is the Wage Tax Reduction Fund, that "the City printed a dash for every budget that year, so the "percent of budget collected" column is all dashes too", and that "one of our rules blocks a report when a check can't test anything in a table. It's there so missing numbers can't slip through. Nothing is missing here, but the rule can't tell the difference, and it holds back all of the 2010 operating tables." It said what a yes would do: "A table would get a warning instead of a block only when every budget in it is zero and every percentage is a printed dash. In any other case the rule would still block. The dashes would be published just as the City printed them." With a no, "the 2010 operating tables stay unpublished until we find another way to handle that page." An earlier message that day had said that the rule would still block "if any row has a real budget, a blank budget or a printed percentage", and that this was the only one of 297 revenue statements found with no percentages at all, by a rough search. The build holds "every budget" to both budget columns, the original and the final. On page 73 both are dashes. |
| 74 | "Should I change the rule so a table gives a warning instead of a block when nothing was collected on any line and every percentage is a printed dash?" | "Yes". He answered on January 1, 2027, in the session of the run, and said nothing else. He had asked "What's the issue", and the answer showed him page 76 of the 2012 report, the Parks & Recreation Program Facilities Fund, as a table: a budget of 136,000.00, original and final, and a dash for what was collected and for the percent, on its only line and its total. It said: "Here we read it correctly: 0 out of $136,000 is 0%, and the City printed that as a dash. But the rule can't tell the difference, so it blocks all of the 2012 operating tables." It said that his first exception (decision 73) was "only for tables where every budget is zero", and what a yes would do: "The table would get a warning instead of a block only when nothing was collected on any line and every percentage is a printed dash. If any money was collected, it would still block. Of the 298 revenue statements, this is the only one it would change, and the dashes would be published just as the City printed them." With a no, "the 2012 operating tables stay unpublished, and the other years go ahead." An earlier message that day had said that on the 390 lines of the 23 reports with a budget and nothing collected, the City printed a dash on 295, 0.00 on 94 and left one blank. After he answered, the session told him that "a budget that's missing will still block." The build holds "nothing was collected" to a printed dash or zero in the actual column of every row, and asks each budget to have a value. |

### 16.1 Supplemental reports the City posts

The Finance document-finder feed, `151831`, lists 23 supplemental reports in the category
"Supplemental Report of Revenues and Obligations": one for each fiscal year from FY2003 to FY2025,
with no gap. Each title is "Supplemental Report of Revenues and Obligations FY<YYYY>", and each
file is under `phila.gov/media/`. A browser saved the 23 files on January 1, 2027, and the archive
holds them. The 11 that the old repo also holds are its copies, byte for byte
(`docs/evidence/step-12/files.tsv`).

| Fiscal years | Stamp of the City's file | In the old repo |
|---|---|---|
| FY2003 to FY2007, FY2009 to FY2019 | October 19, 2020 | FY2003, FY2004, FY2005, FY2010, FY2015 |
| FY2008, FY2020, FY2021 | March 3, 2023 | FY2020, FY2021 |
| FY2022 | March 2, 2023 | FY2022 |
| FY2023 | February 28, 2024 | FY2023 |
| FY2024 | February 24, 2025 | FY2024 |
| FY2025 | August 28, 2026 | FY2025, in an audit folder |

FY2002 is not in the feed, and step 12 leaves it out. A search of phila.gov on November 22, 2026
found it at the City's old `/reports/pdfs/` address. That search had read no feed, and it missed
FY2007 to FY2009 and FY2023.

### 16.2 The reading rule (decision 13)

The owner adopted decision 13 as its row above states it. The exact rule below was worked out
after he answered, through three verifications and three Codex reviews, and section 16.3 says
where it goes beyond or against what he saw. He was told of that in chat and confirmed the
rule on November 23, 2026, with the words "I approve the detailed ruled". He was not shown
this section clause by clause. The list at its end, of what the plan of the step that builds
this rule carries (decision 18), is not part of what he confirmed, and one question on it is
his to answer.

`transliteration_ok(seen, reading)` is true when `reading` reads as one signed number through the
private reader of `lex_cell`, and clauses 1 to 5 hold. `seen` is the cell's text less its mark
words, which `apply_reading` removes today for an `Amount`. Its words are the pieces between
single spaces. A digit glyph is an ASCII digit or a pinned confusable glyph, which reads as its
digit. The minus glyphs are the four of section 3.1 and U+2010 (decision 15).

1. Digits. The digits of `reading`, in order, equal the digit glyphs of `seen`. This is the rule
   of section 3.1, unchanged, with its refusal of a font code and of a decimal digit that is
   not ASCII.
2. Word shape. A number word is, in this order: a lead of at most one `(`, at most one `$` and at
   most one minus glyph, in any order; a body made of digit glyphs and the glyphs `.`, `,` and
   `:`, whose first digit glyph is an ASCII digit; an optional `%`; an optional `)`; and any
   number of mark glyphs. A word whose lead holds a `(` may hold a `j` in the place of the `)`
   (VAL-Q36, `(59.8j`). Every word of `seen` is a number word, with two exceptions: the first
   word may be `$` alone, and any word after the last number word may be `%` alone or made of
   mark glyphs. An empty word, which two spaces in a row would make, is neither. One more
   exception came with decision 34 on December 10, 2026: a `seen` that is one `O` or one `o`
   and nothing else is a number word, and reads as 0. `O5` and a lone `B` still fail this
   clause, and clause 6 still refuses a lone `O` on a publisher's text layer.
3. One number. `seen` holds one number word or two. Two stand for one number whose decimal point
   was lost at the break between them (`(29 1)`, `67: 3`, VAL-Q35). The first then ends with its
   body. The second has no lead, and its body holds digit glyphs only. An optional `%`, an
   optional `)` and mark glyphs may follow that body.
4. The point. `seen` prints a point in three places: at each `.` of a body; at each `,` or `:`
   that stands between two digit glyphs of one body and is not a grouping comma; and at the
   break between two number words. A grouping comma is a `,` followed by exactly three digit
   glyphs and then by a glyph that is not one, or by the end of the body. So `69,2` prints a
   point, `1,234` prints none, and `1,370,4` prints one, at its second comma. Where `seen` prints
   one point, as many digits come before the point of `reading` as digit glyphs come before the
   point in `seen`, and a reading with no point counts as having it after its last digit. Where
   `seen` prints two or more, no reading passes. Where it prints none, a reading may place a
   point anywhere.
5. The sign. `seen` prints a sign when a number word holds a minus glyph, a `(`, a `)` or the
   `j` that stands for one. Then `reading` reads as a negative number, a negative zero included.
   Where `seen` prints no sign, a reading may add one.

Three more tests need what the two texts do not hold, so `apply_reading` and `reading_for` make
them and the function does not.

6. The source. On a text layer that the publisher's software wrote, `seen` holds no confusable
   glyph. Such a layer prints its own letters, so `15030B`, a project number on page 92 of the
   FY2015 supplemental report, is not 150308. A text layer that a scanner's OCR wrote counts as
   an OCR page here. The held FY2007 Q4 cash report is one: ScanSnap and Acrobat Paper Capture
   made it, and its text layer holds `20.B` and `25.B`. `apply_reading` knows the reading's
   source, and `SourceKind` does not yet tell the two kinds of text layer apart.
7. The gap. The two number words of clause 3 have the same size and stand closer than the gap
   limit, both as decision 16 sets them. `reading_for` sees the word boxes. On page 1 of
   the held FY2006 excerpt, `30,217` and `6` are two columns, and without this test they read
   as 30217.6. Where one extraction word holds both number words, there is no gap to measure and
   the clause holds: Textract returned `(29 1)`, `(3 2)` and `266 1` of the FY2007 Q3 cash
   report as one word each.
8. A confirmation. `apply_reading` accepts, without the function, a reading that reads as the
   very number an `Amount` cell already prints, with an equal `as_tuple()`, so that a printed
   sign on a zero stays. It confirms what the lexer read. The lexer's two join shapes would fail
   clauses 3 and 4 (`1 37,332,523` and `67,215,504.0 0`, rows 36 and 37 of VAL section 3.2.1).

A null reading needs none of these. It accepts the cell as unreadable.

The table is for an OCR page, and for clauses 1 to 5 alone unless the row names another.

| `seen` | `reading` | Section 3.1 today | This rule | Clause that fails |
|---|---|---|---|---|
| `408,491,218 NET PROFITS TAX` | `4084912180` | passes | fails | 2 |
| `TOTAL TAX REVENUE *` | `0` | passes | fails | 2 |
| `#DIV/0!` | `0.0%` | passes | fails | 2 |
| `29l8` | `29.8` | passes | fails | 2 |
| `10( cid:28)` | `10028` | passes | fails | 2 |
| `Bob` | `808` | passes | fails | 2 |
| `5-3` | `53` | passes | fails | 2 |
| `408,491,218 1,234` | `4084912181234` | passes | fails | 3 |
| `110,626,142.01 92.31` | `1106261420192.31` | passes | fails | 3 |
| `29.18` | `291.8` | passes | fails | 4 |
| `29.` | `2.9` | passes | fails | 4 |
| `(29.1)` | `29.1` | passes | fails | 5 |
| `$-5` | `5` | passes | fails | 5 |
| `6 30,223` | `630223` | passes | fails | 3 |
| `B $23,014` | `823014` | passes | fails | 2 |
| `.5` | `5` | passes | fails | 4 |
| `(29.8l` | `(29.8)` | passes | fails | 2 |
| `Q2` | `0.2` | passes | fails | 2 |
| `69,2` | `6.92` | passes | fails | 4 |
| `67:3` | `673` | passes | fails | 4 |
| `‐2.75` | `2.75` | passes | fails | 5 |
| `2918` | `291.8` | passes | passes |  |
| `1o4.o` | `104.0` | passes | passes |  |
| `(29 1)` | `(29.1)` | passes | passes |  |
| `67: 3` | `67.3` | passes | passes |  |
| `69,2` | `69.2` | passes | passes |  |
| `1,370,4` | `1370.4` | passes | passes |  |
| `(59.8j` | `(59.8)` | passes | passes |  |
| `$ 2.8` | `2.8` | passes | passes |  |
| `$(1,234)` | `(1234)` | passes | passes |  |
| `2Q` | `20` | passes | passes |  |
| `15030B` | `150308` | passes | passes |  |
| `‐435.43%` | `-435.43%` | passes | passes |  |
| `65.8` | `85.8` | fails | fails | 1 |
| `77,500,000` | `7,500,000` | fails | fails | 1 |
| `O` | `0` | passes | passes |  |
| `o` | `0` | passes | passes |  |
| `O5` | `0.5` | passes | fails | 2 |
| `l2` | `12` | fails | fails | 1 |
| `B` | `8` | passes | fails | 2 |
| `Q` | `0` | passes | fails | 2 |
| `O O` | `0.0` | passes | fails | 2 |
| `15030B` on a publisher's text layer | `150308` | passes | fails | 6 |

The rule was run on November 23, 2026, as a prototype outside this repository, with the kit at
`2638173a` for clause 1, for the reader and for the "today" column. It passes all 34 reviewed
readings of the old repository (`reviewed_fixed_decimal_cells` in `config/layouts/qcmr-cash.yml`
at `22f355da`), all of them OCR readings of the cash report. Without the colon in clause 2,
`67: 3` read as 67.3 fails, and it is a right reading. The table above is printed from that run,
and 121 cases in all gave the results that clauses 1 to 6 state. Clauses 7 and 8 were not run.
The seven rows from `O` to `O O` came with decision 34, and `test_lex.py` pins them with the
rest.

The rule took four forms, and each change came from a check of the one before.

- The first asked only that each word hold permitted glyphs. A verifier that built it from its
  words alone refused it, because it passed `Bob` read as `808` and joined `408,491,218 1,234`.
- The second stated the word shapes. A second verifier built that from its words, matched every
  row of its table, and found that a word could open with a confusable, so that the quarter
  label `Q2` read as 0.2. The body's first digit glyph is an ASCII digit for that reason.
- The Codex review of the second form found the last three clauses and the comma: `69,2` read
  as 6.92 or 692 as well as 69.2, `15030B` read as 150308, `30,217 6` read as 30217.6, and a
  reviewer could not confirm three amounts the lexer reads.
- A third verifier built the fourth form from its words and matched every row and all 34
  readings. It and the third Codex review changed no result of the table. They corrected this
  section where it disagreed with itself or with a held file: the scanned FY2007 Q4 report, the
  three Textract words that hold a space, and the wording of clauses 4, 7 and 8. No verifier
  and no Codex review has read the section since that last correction.

The plan of the step that builds this rule (decision 18) carries what the run could not settle.

- None of the 34 readings uses a confusable letter. The pinned list rests on the examples of
  section 3.1 and on VAL-Q36, not on a reviewed reading. It stays as it is, and `l` or `I` for 1
  joins it only when a page shows the need (hard rule 6 of `CLAUDE.md`).
- On an OCR page a confusable still reads as its digit after an ASCII digit, as `1o4.o` needs.
  So `2Q` reads as 20, and `15030B` would read as 150308 on a scanned page. The rule cannot tell
  such a label from a damaged number. The cut keeps labels out of value cells.
- Clause 6 needs to know which kind of text layer a document has. `SourceKind` has one member
  for both. Step 4, which ports the word reader, records which documents carry a scanner's OCR
  as their text layer. Until it does, clause 6 would refuse a right reading of `20.B` on the
  FY2007 Q4 cash report wherever that layer is the primary source.
- A cell that the cut gave a label word takes only a null reading. The first rows of the table
  are such cells, and so is `B $23,014`, which the last word of "Series 2008 A & B" on page 12
  of the FY2010 Budget in Brief would make. The fix for such a cell is the cut, not a reading.
- Two number words read only with the point at their break. `12 345` reads as `12.345` and not
  as `12345`.
- The rule sees no column. In a count column `12 345` still reads as 12.345, where VAL calls
  that input two count cells in one lane, and a count has no fraction. A reading may also place
  a point inside a grouped number, so `1,234` reads as 12.34. That plan decides whether assembly,
  which knows the column, refuses a point in a count column or a reading outside the column's
  decimals. `apply_reading` applies no column format today.
- A comma or a colon at the edge of a word prints no point, so `29:` reads as 2.9 while `29.`
  does not.
- Decision 16 names the first join shape only. The second, a fraction digit on a word of its
  own, joins `39,414.37` and `9` into 39414.379 on page 2 of the March 2013 realty transfer
  report, which prints them 68 points apart in two columns. The owner decides whether the size
  and gap test covers both shapes. Clause 8 would confirm either join.
- `load_records` cannot call the whole function. It has the record's text and source and no
  cell, so it can make the tests of clauses 1 and 6 and no more: a confirmation of rows 36 and
  37 would fail clauses 3 and 4 before any cell exists. Section 3.2 says the loader refuses a
  reading whose digits fail, which is clause 1. That plan says which clauses run at load.
- An `Unreadable` cell keeps a raised footnote digit in its text, because `Unreadable` has no
  marks. `2918` with a raised `1` then reads only as `2918.1`, where the page prints 291.8 and a
  footnote. That plan either gives `apply_reading` the marks the lexer found for an `Unreadable`
  cell, or keeps the mark out at the cut (the notes "What a reviewed reading can still do" and
  "The loader's digit check and a footnoted reading disagree" of `docs/plan-notes.md`).
- A word that extraction glued from two printed numbers still reads. `1,2345,678` reads as
  1.2345678: clause 4 takes its first comma as the point, since four digits follow it, and its
  second as grouping, and clause 7 measures no gap inside one word. The last verifier found
  it at `13b94b9`. The word reader and the cut keep two numbers in two words.
- Clauses 7 and 8 are not yet exact enough to build. Clause 7 does not say how the size of two
  words is compared, or which finding a failure raises. Clause 8 does not say whether clause 6
  still applies to a confirmation. The last verifier asked both, and that plan answers.
- A cell that prints `.5` takes only a null reading. A reading of `0.5` adds a digit the cell
  does not print, the reader does not read `.5`, and row 14 of VAL section 3.2.1 keeps `.5`
  unreadable.

### 16.3 What was worked out after the owner answered

The owner saw five short recommendations and adopted them. The second column gives each as he
saw it. The third gives what sections 16 and 16.2 hold beyond it. The last says whether he has
confirmed that.

| # | As recommended and adopted | Worked out after | Confirmed |
|---|---|---|---|
| 13 | Every word of the cell must look like a number. A reading may add a point or a sign that extraction lost, and may not move or drop one the cell prints. The confusable list stays. The recommendation also said that confusables would not be limited to OCR pages. | The five clauses and three tests of section 16.2. They add a limit of two number words with the point at their break, a comma or a colon between digits as a point unless the comma groups thousands, a `j` for a closing parenthesis, a first digit glyph that is an ASCII digit, a gap test on two words, and a confirmation of an `Amount`. One of them goes against the recommendation: clause 6 reads a confusable as a digit only on an OCR page, because `15030B` on a publisher's text layer would otherwise read as 150308. | Yes, on November 23, 2026: "I approve the detailed ruled". |
| 14 | A small word joins a line when its bottom falls inside that line's vertical span, at the lexer's 0.7 ratio, proven on the FY2026 Q4 positions page as a word fixture. | The span holds the edge when the line's top is above it and the line's bottom is at or below it. Small is measured against that line's median word height. Where two lines hold the word, it joins the one whose bottom edge is nearer to its own, and on a tie it stays a line of its own. | Yes, on November 27, 2026: "Confirm as proposed (Recommended)" (decision 19). |
| 15 | `N/A` and `NA` in any case. U+2010 as a dash placeholder only, and not a minus sign until a page shows it as one. `#DIV/0!` as a value word that lexes as `NotApplicable`. | U+2010 is also a minus glyph. The FY2021 supplemental report prints it before 2.75 on page 15 and before 435.43% on page 18, and nine more cells of FY2016 to FY2019 print it (SUPOP-Q77). The owner was told of the first two in chat and has not answered. Built at step 12 under the standing go, as call 5 of its plan. | Not yet. |
| 16 | Keep the join, only at equal size and a small gap, with the limit sized on real fixtures at step 5. | Nothing. One question is open and is the owner's: whether the same test covers the lexer's second join shape (the list at the end of section 16.2). | The question is open. |
| 17 | Off by default. A mark when small and raised, or where the row schema says the pages use digit footnotes. To be decided before step 12. | It was proposed for step 5, with the row schemas. Decision 18 moves it to the first step whose pages print the case. | Not yet. |

### 16.4 The corrected reading (decision 36)

Decision 36 adds one narrow record for a named person's reading of a scanned cell.
`docs/plans/fy2008-q2-readings.md` gave its first rule, and `docs/plans/signed-scan-cells.md`
gives the rule as it now stands. The owner saw the five limits of decision 36 as its row quotes
them, and not these clauses. Clause 1 of section 16.2 stands for every `ReviewedReading`: a
plain reading still cannot change a digit, and a loader refuses one that does. Decision 41 let a
correction drop a point that OCR read before the first digit. Decision 42 changed the fourth
limit he was shown on December 11, "The corrected value must make the page's sums hold, or the
report is stopped": a corrected cell may also be a part of a failing total that an
acknowledgment covers (clause 4). Decision 49 replaces the second and the fourth limits, on the
owner's yes to the three questions of `docs/plans/signed-scan-cells.md`. In place of the
second, "It may only swap digits that ink fill makes look alike, such as 5 and 6", a
correction reads one number word or one glyph as any other number, with the sign the word
prints (clause 2). In place of the fourth, a correction that keeps every digit OCR saw, in a
column that declares its decimals, needs no passing sum, and an exact proof lets a corrected
part of a failing `WARN` sum stand (clause 4). `docs/plans/fy2008-cash.md` then asks more of a
proof, before the first corrections under a sum with a tolerance (clause 4).

1. The record. A `CorrectedReading` holds an id, a file, a page, a box, `seen`, a `reading` that
   is never null, a reason, `read_by` and `read_on`. It has no source, since it reads OCR words
   alone, and it is a record of its own, never a field or a flag on a `ReviewedReading`. A
   records file writes it as `[[correction]]`.
2. The two texts. `correction_ok(seen, reading)` holds when `reading` reads as one signed
   number through the reader of `lex_cell`; `seen`, less the mark words that end it, is one
   number word, as clause 2 of section 16.2 tells one, or one glyph alone; for a number word,
   `reading` has the sign the word prints, or is the word less the minus that leads it and its
   marks (decision 69); and when the word, less the mark glyphs that end it,
   reads as a number through the same reader, `reading` is another number (decision 49). So a
   correction may change any digit, read as 0 a printed zero that OCR read as a comma, a `t` or
   a `D`, drop a point that OCR read before the first digit (decision 41), and read a comma
   where OCR read a point: "63" to "43", "t" to "0", ".1,816,142" to "1,816,142" and "(4.920)"
   to "(4,920)" pass. It may drop a minus that is a speck and change nothing else, so "-11.0" to
   "11.0" passes and "-63" to "53" fails. It never confirms what OCR read, never changes a sign
   in another way, and never reads a label word, a font code or two amounts in one cell: "63" to
   "63", "1*" to "1", "(63)" to "63", "Bob" to "808" and "12 345" to "12,345" fail.
   `keeps_digits(seen, reading)` tells a correction that changes no digit: `seen`, less the mark
   words that end it, is one number word or one confusable glyph alone, `digits_kept` holds, and
   `reading` has the sign the word prints, and no sign for a confusable alone, as "(4.920)" to
   "(4,920)" and "D" to "0". The loader refuses a correction that fails `correction_ok` as
   `records_bad_value`.
3. The cell. A correction is a candidate only on an OCR page, by the box test of a reading, and
   a reading and a correction on one cell are `duplicate_reading`. Only an `Amount` or an
   `Unreadable` takes it, else `reading_refused`, so ".1,816,142", which lexes as "grouping",
   takes one (decision 41). A source that is not OCR, a box that does not hold each of the
   cell's words, or a cell text that is not `seen` is `stale_reading`. `correction_ok` of the
   cell's text less each mark that ends an `Amount`, with a space before it or none, and the
   reading must hold, and on an `Amount` the reading's number must differ from the number the
   cell prints, and keep its sign unless it is that number less its minus, else
   `reading_refused`. `assemble` also refuses, as
   `reading_refused`, a correction whose reading prints another count of decimals than its
   column's `fmt.decimals`, when that is not None, so "12.037.221" reads as 12,037,221 alone in
   a column of `decimals=0`. It gives an `Amount` of the reading's number with the cell's text and
   words, the marks of an `Amount`, `Reading.CORRECTED` and the record's id. Its operands have
   `Evidence.REVIEWED`, so a `PASS` gives it `arithmetic`, and a covered failure that also reads
   it gives `acknowledged`, since that proof wins over a `PASS` (section 8.3).
4. The sums. `check_all` finds each corrected `Amount` of an edition's tables in the results of
   its report by table, row and column, and gives `unproven_corrections` the columns of each
   table's era whose `fmt.decimals` is not None. A cell that `correction_keeps_digits`, in a
   column that declares its decimals, needs no passing check, since its digits and the column's
   decimals leave one value (decision 49). Any other needs a proof, and shape 0 of
   `docs/plans/fy2008-cash.md` says what one is. A proof is one `PASS` that refutes the value
   OCR read and reads no untested cell (decision 51) and no other corrected cell that needs a
   sum.
   - A `PASS` refutes the value OCR read when it fails with that value in the cell's place,
     under the check's strict bound. `seen_value` gives the value, with the cell's own sign, or
     with the minus where the correction dropped one. A
     text that reads as no number leaves no value to try, so a `PASS` refutes it only when its
     bound is zero or when the correction keeps every digit OCR saw.
   - Two corrections that one sum reads could both be wrong and still add. The lines 63 and 10
     add to 73, and so do 53 and 20. So a sum that reads two cells that each need a sum proves
     neither, and one result must both refute and stand alone.
   - An untested cell (section 16.5) could hold the scan's value, and the sum could then pass
     with the value OCR read for both cells. So a sum that reads one proves no correction.
   - Under a tolerance a proof shows that the value OCR read cannot stand while the sum's other
     cells are right. It does not pick the corrected value: `PerOperand(0.1)` allows a cash sum
     of twelve months 0.65, and up to 13 values of one cash cell pass. The value is the named
     reader's. When the read and the corrected value both pass, neither is proven (step 8, S8-D,
     shape 9, 93-11).

   So a correction in a cash column, whose `fmt.decimals` is None, needs its sum whatever it
   changes. A corrected cell also stops when it is the total of a `FAIL` or a `MISSING_TOTAL`
   reads it. A `FAIL` of severity `WARN` that reads it as a part stops it unless a proof of it
   has severity `BLOCK` and bound zero, the pass that pins a cell under decision 46 (decision
   49). One that stops, or that needs a proof and has none, is the BLOCK finding
   `unproven_correction` on its row's page, with the subject `<sha8>:correction:<record id>`. A
   corrected cell may be a part of a `FAIL` of severity `BLOCK`: that failure stops the gate
   unless an acknowledgment covers it, and the acknowledgment pins every operand, the corrected
   value among them. The finding joins the report before any acknowledgment is matched, so no
   acknowledgment covers an `unproven_correction` (decision 42).

### 16.5 The untested reading (decision 51)

Decision 51 adds one record for a signed reading of a scanned cell where no sum on the page can
tell the value from the number OCR read. `docs/plans/untested-readings.md` gives the rule and the
runs behind it. The owner saw the six lines that the decision's row quotes, and not these clauses.

1. The record. An `UntestedReading` has the fields of a `CorrectedReading` (clause 1 of section
   16.4). It is a record of its own and not a field of a correction, so a `[[correction]]` still
   claims a proof and the gate still asks for it. A records file writes it as `[[untested]]`,
   with the keys of a `[[correction]]`.
2. The two texts. `untested_ok(seen, reading)` holds when `correction_ok` does and `seen`, less
   the mark words and the mark glyphs that end it, reads as a number. So the cell always has a
   number of its own to try the sums with. "5.6" to "5.8" passes, and "3.810.1" to "3870.1", "t"
   to "0" and ".1,816,142" to "1,816,142" fail, though each is a correction. The loader refuses
   an untested reading that fails it as `records_bad_value`.
3. The cell. The kit applies it as clause 3 of section 16.4 applies a correction, with two
   differences: only an `Amount` takes it, so an `Unreadable` is `reading_refused`, and
   `untested_ok` stands where `correction_ok` does. `assemble` refuses a count of decimals that
   is not its column's, and two records of any two kinds on one cell are `duplicate_reading`. It
   gives an `Amount` of the reading's number with the cell's text and words, `Reading.UNTESTED`
   and the record's id.
4. The sums. `refused_untested_readings` holds each untested cell to every sum around it. A
   result reads a cell as its total or as a part, at any severity. All of these must be so.
   - At least one result reads the cell.
   - Each result that reads it is a `PASS`. A `FAIL`, a `MISSING_TOTAL` and a `MISSING_OPERAND`
     each stop it, and an acknowledged failure stops it too.
   - None of them has a bound of zero. An exact sum tells the two values apart, and then the cell
     takes a correction, or it does not turn on the cell at all, as `0 = general - general`.
   - Each is a `PASS` again with `seen_value` in the cell's place. One that fails tells the two
     values apart, so the cell takes a correction. One that has no value to compare any more, as a
     ratio over a denominator of zero, stops it as well.
   - Each reads two untested cells at most. One that reads two is also a `PASS` with `seen_value`
     in both, so it holds with every mix of the two cells' values. One that reads three or more
     stops each of them.

   A cell that breaks one is the BLOCK finding `refused_untested_reading` on its row's page, with
   the subject `<sha8>:untested:<record id>`. It joins the report before any acknowledgment is
   matched, so no acknowledgment covers one. In an edition that passes its gate no exact result
   reads an untested cell, so no pin of decision 46 rests on one.
5. The release. The proof of the cell is `unchecked`, whatever reads it, and its `check_ids` are
   the checks that pass with it (section 8.3). Its row has `reading = untested`, the words OCR
   read in `printed` and the record in `review_id`, and the dataset's notes count such rows apart
   (section 3.3). A sum that the value completes gives its other cells the proof that any `PASS`
   gives.

Three cells take one, all in the cash tables of FY2008 (`docs/plans/untested-readings.md`, fact
1). A residual is the printed total less its parts, under a bound of 0.65 for a row and 0.55 for a
column.

| Cell | OCR read | Published | Its row, at each | Its column, at each |
|---|---|---|---|---|
| Materials, Equipment in July, page 71 of FY2008 Q1 | 5.6 | 5.8 | 0.2 and 0.0 | 0.2 and 0.0 |
| Other Governments-PICA in May, page 68 of FY2008 Q2 | 27.0 | 27.6 | 0.6 and 0.0 | 0.5 and -0.1 |
| Locally Generated Non-tax in May, the same page | 17.8 | 17.6 | -0.2 and 0.0 | -0.3 and -0.1 |

The last two are in one column, so each one's residuals there hold the other at its published
value. With both at the values OCR read, the column is 0.3 off.

### 16.6 The panel reading (decision 52)

Decision 52 takes the owner out of the reading of a scanned cell. A panel of readers reads the
cell, code picks the value, and the release says how sure the reading is. The owner saw the five
lines that the decision's row quotes, and not these clauses. The clauses are the hub's write-up of
December 22, 2026. The plan of the panel piece, `docs/plans/panel-readings.md`, turns them into
types, checks and release columns, and clauses 1, 2, 4, 5, 6, 8 and 10 stand as it settles them.

He saw "every cell publishes with a grade". Clause 10 says less. The rule gives a cell its value
and changes no gate, so an edition whose gate fails for another reason stays held.

1. The cells. The rule reads each cell of a scanned page that has no value, a null reading's cell
   among them, and each number under the confidence floor that `unpinned_values` names, since no
   exact sum pins it. A cell whose text holds no digit and is more than one glyph is a label, and
   it is not the rule's subject. A cell of the fund summary or the revenue schedules of the Budget
   in Brief for FY2011 to FY2015 in which OCR read no word, and which all six reads of the panel
   give as two hyphens, is a dash, and the rule does not decide it (decision 72). A cell that takes
   its value from a build's record keeps that record. A cell that the owner signed keeps his record
   (clause 9), and a cell that the catalog withholds stays withheld.
2. The readers. Three models of two vendors read the crop of the cell, each twice:
   `gpt-6.3-astra`, `gpt-6.2-sol` and `claude-opus-5-6`. A read is blind: the reader sees the crop
   and is told no sum, no other read, no other report and no candidate. The digit classifier,
   `datadesk panel ink`, votes on each digit glyph from the ink alone. It takes the nine known
   digits of the same report that differ least from the glyph, and each gives one vote to its digit.
   What OCR read counts as one more read. A letter in OCR's text gives no value.

One call stands outside clause 2, by decision 56: Opus's first run of batch 52, which reads 19 cells
of batch 2. A safeguard of Opus 5.6 stopped it twice, and the second time Claude Code gave the call
to `claude-opus-5-5`, whose answer the panel takes. `runs.tsv` names that model for the call, and
`collect` takes such an answer for no other. The score page holds no read of Opus 5.5.

3. The read files. Each read is one row of a data file in the repository: the cell, the reader,
   the run, the text it read, and each glyph it left open. A test pins the sha256 of each file, as
   one pins each list under `docs/evidence/signed/`. No read is kept in a cache alone.
4. The candidates. A value is a candidate when a read gave it, or when it fits a read at every
   glyph but the ones that read left open. A sum adds no candidate and opens no glyph (hard rule
   4). So where no read leaves a glyph open, no sum changes it. In a column that prints no decimals
   a point before three digits reads as a comma, since a scan can lose the tail of one. In the cash
   tables a read with no mark for the point has it before its last digit (decision 61). The second
   open question below asks whether the classifier's score is a read that can leave one open.
5. The checks. Code evaluates every result that reads the cell, of any severity, with each
   candidate in its place, and looks for another report that prints the same figure. A figure is a
   table, a row key and the fixed subject of section 6.4, so a cell with no value is matched the
   same way. Another report counts when its cell is read direct, from a text layer or from words
   that are each at or over the floor, whether or not its gate holds it. It counts once for each
   value it prints. A cell with a record does not count, the panel's own included.
6. The grade. Code gives each cell with a candidate one grade, the first of these three that
   holds, and no model and no person writes one. In the first two, no result that reads the cell
   fails with the value.
   - `proven`: one candidate alone has a passing sum that reads the cell and stands alone, as
     section 16.4 asks of a correction's proof: it reads no other cell that is untested, that is
     unpinned or whose own proof is a sum. Its bound is zero, or the cell has another candidate
     and that same sum fails with each other candidate in the cell's place.
   - `agreed`: one candidate alone has this support: as many other reports as the thresholds ask
     print it for the same figure, or every read that they ask gave it with no glyph left open and
     the classifier's best digits give the same value.
   - `uncertain`: any other cell. Where the reads agree on a value and only the classifier's does
     not, the cell keeps the value that the reads agree on. A cell that is still unsettled starts
     from the value that all six model reads give, when they agree, before the classifier's votes
     rank its candidates (decision 67). The value of any other is the candidate that the rule ranks
     first: by the count of results that pass with it, then of other reports that print it, then of
     the classifier's votes for its digits, then of model reads that give it or fit it at every glyph
     but the open ones. A tie on all four goes to the value that OCR read, and then to the lesser
     number, so the same read files always give the same value. The release lists the other
     candidates beside it.

   A sum with a tolerance passes with each value near the printed one. So it proves a value against
   the other candidates alone, and it can pass with a neighbour that no read allows. A result that
   misses an operand is neither a pass nor a failure, and one that misses its total is a failure.

   In the words of hard rule 4, the rule settles a cell that is `proven` or `agreed`, and it does
   not settle one that is `uncertain`. A cell with no candidate stays blank.
7. The reason. Code writes the reason of each record that the rule writes, from the read files and
   the check results, and a test rebuilds every such reason and compares it. A plan, a pull
   request and this design cite the files and do not restate what a reader read or what a sum
   showed. Four sentences that the hub gave the owner on December 22, 2026 about what a reader or
   a sum read were false, and each was written by hand (entry 132 of
   `docs/deviations/step-08.md`).
8. The scores. Before the rule decides a cell, the panel reads 600 scanned cells whose digits an
   exact sum already proves, and the rule gets no sum of any of them. They are the 64 cells whose
   value a correction gives, the 461 other hard cells of two or more digits and 75 of one digit,
   where a hard cell has a word under the floor or its value from a record. They are no random
   sample of the scanned cells.
   The plan split them in two, stratum by stratum, before any read. Code tries 32 settings on one
   half: which reads `agreed` asks, how many other reports it asks, and what the classifier may do.
   It picks the one with the fewest wrong `agreed` cells, then the most cells whose candidates hold
   the proven value, then the most `agreed` cells, then the one whose classifier leaves the most
   glyphs open, then the strictest. It passes over the settings that ask the classifier's read of an
   `agreed` cell, since clause 6 already asks for its value. The score page counts, on the other
   half, what each reader and the rule got right, by grade and by pair of digits. For the uncertain
   cells it gives the share whose candidates hold the proven value, by that name. No sum ranked the
   scored cells, so the page says that this share does not measure a released uncertain cell, which
   its sums ranked first. The release's note on its uncertain cells gives that share for the two
   scans of FY2008 alone, and beside it the same count for the `proven` cells of the batches,
   decided again with no sum.
9. The owner's part. He approves the rule and its thresholds once, on the score page of the first
   batch. That page is stop 7 of the standing go, and no reading that the rule decides is released
   before he approves it. After it no cell waits for him. A record of his own on a cell wins over
   the panel's, so he may overturn any cell. A cell he has signed keeps its record and its
   value, and takes no grade. Its proof follows the sums, as it does today, and a sentence of its
   reason that a later reading makes false is corrected as `docs/plans/README.md` says.
10. The release. Each cell with a candidate takes a value in its table, with what OCR read in
    `printed` and the id of its record in `review_id`. Its `reading` is `panel_proven`,
    `panel_agreed` or `panel_uncertain`. The `proof` of a proven or an agreed cell follows the sums
    that read it, as a reviewed cell's does, and an uncertain cell's is `unchecked`. The dataset's
    notes count each grade. The note on uncertain cells lists the other candidates of each by its
    `review_id`, since no column holds them, and gives the two counts of clause 8. An edition is still
    released only when its gate passes. So a `BLOCK` sum that fails with every candidate, a row that
    does not bind or a heading that OCR misread holds its edition as before. The gate also refuses a
    `proven` cell whose proof no longer stands.

The first pull request of the piece builds clauses 1, 2a, 2b and 3 and the split of clause 8, by the
letters of the plan's check. The rule's cells are 1,058: 3 of cash and 261 of Table O-2 in FY2008
Q1, and 239 of Table O-2 and 555 of Table O-3 in FY2008 Q2. The gate of cash passes, so its 3 are
read first, with the 600 score cells of `docs/evidence/panel/score_cells.tsv`. A reader sees each
cell in a batch of up to 19 cells of any report, under a number, with six clear words of the same
page and their text beside them. No clear word and no digit that the classifier knows is of a cell
that the rule reads or of a score cell. The modules that hold the reads and the votes import no
check (section 12.5), so neither can use a sum.

The second builds clauses 4 to 7, what OCR read as one more read, and the thresholds and the page of
clause 8. `core/panel/rule.py` picks a cell's value and grade, and `core/panel/score.py` picks the
thresholds and writes the page. `datadesk panel score` prints the page, and it prints none while a
read is missing or while `THRESHOLDS` is not the setting that the half picks. The first batch is
the 3 cells of cash, whose gate passes.

The third builds clauses 9 and 10 and the test of clause 7. A `[[panel]]` record holds each value
the rule decided, with its grade, its other candidates and its reason, and takes the place and the
id of the cell's null reading. A test rebuilds every such record from the read files and compares
it, so a record that a person edits fails. The rule skips a cell with a record (clause 1), so
the panel's own records would change the cells, the words that a reader is shown and the
classifier's votes. `before_the_panel` gives the checkout as it stood before a batch, and the rule,
the page, the votes and the folders of a batch are built from that, so the page he approved is still
the page that the files give. `approval_problem` holds clause 9: no release with a
panel row is published unless his approval names the page as it is now. The page also shows each
clause above that the piece rewrote, as it stood at `f09d0e1`, which
`docs/evidence/panel/clauses_before.md` keeps, and as it stands here.

Each batch is a list that is fixed before any reader sees a cell of it
(`docs/plans/panel-fy2008.md`, shape 2). `docs/evidence/panel/batch_cells.tsv` names each cell with
its batch, why the batch holds it, the null reading that it had when the batch was drawn, and each
other report that prints its figure. Batch 1 is the 3 cells of cash. Batch 2 is 813 cells of Tables
O-2 and O-3 of FY2008 Q2: the 794 of clause 1, 16 sure numbers that a failing sum or every other
report contradicts, and three numbers under the floor whose only proof reads one of the 16. Batch 3
is 50 cells of the same two tables, which the check of the sums gives (below). Batch 4 is 862 cells
of the reports for September 30 and December 31, 2006: the 611 of clause 1 and 251 sure numbers that
a failing sum or every other report contradicts. From batch 4 on, a sure number of a cash table in
whose word OCR read no decimal point is drawn as one of these too, since OCR drops the point of some
numbers (QCASH-Q21). No cell is in batch 4 for that alone: the four such numbers of 2006 are all
under the floor. Batch 6 is 2,507 cells of the reports for March 31 and June 30, 2007, and the first
with cells of Table P-1: the 2,340 of clause 1, 165 sure numbers that a failing sum or every other
report contradicts, and two that are there only because OCR read no decimal point in them. Its second
pass is the 379 cells of batch 7, as batch 5 is of batch 4. Batch 8 is of a wage report and batch 9
of the fund statements of the Budget in Brief (below). For each cell of a batch or of a later
one, `before_the_panel` puts back the null reading that the list names and drops any other record. A
`BLANK_CELL` note of such a cell gives way to that null reading too. It also drops each
acknowledgment that `datadesk panel sums` wrote for the file of such a cell. So a record of batch 2
moves no word that batch 1 was read beside. A cell of a batch that is also a score cell keeps the
reads it has.

The clauses leave open the order in which a batch is decided, and the plan of the second batch sets
it. `decide_batch` in `core/panel/batch.py` calls `decide` for each decision. A sure number of the
batch first goes blank when a read allows a value that mends what contradicts it, or when no model
reads the scan's number. Any other keeps the scan's reading and takes no record. Rounds then decide
every cell that has no record, and each `proven` or `agreed` cell takes its record, until a round
settles none. Each cell left whose six model reads give one value, with no glyph open, then takes
that value as `uncertain`, all of them at once, and the rounds run again (decision 67). The cells
still left are decided one at a time, each on the records before it. Last, each cell that a failing
result reads and each `proven` cell whose proof no longer stands is decided again, until a pass
changes nothing. So a sum may still give a cell that started this way another value, and at the end
of a batch no settled cell sits in a failing result.

A `BLOCK` sum that still fails is checked once (`core/panel/sums.py`). `gpt-6.3-astra` sees each
operand that has no record, with the value that the edition holds beside it. That is no blind read,
so it changes no value. A number that it reads otherwise and that the panel has not read goes to the
panel as batch 3, with each cell that it frees. So do the five numbers that `is_told_of` in
`core/panel/cells.py` names, whatever the check reads, since the owner was told that the panel would
read them (decision 57). A freed cell that the panel has read keeps its reads, and no reader is
asked for it again. A sum that reads no cell with a panel record, and whose every operand the check
read as held, may take an acknowledgment that names the check. So may a sum that reads an uncertain
cell, as the second change of decision 57 says below. Any other holds its edition.

Decision 57 changes the rule in two ways. It stands beside clauses 1, 6 and 10 and beside the last
sentences on what the clauses leave open, and it changed no word of the page that he had approved on
December 23, 2026.

- **Clause 6 tries one cell at a time, and the open cells of a row are now also chosen together.**
  The open cells are the `uncertain` ones and each sure number of the batch that keeps the scan's.
  After the last pass, `choose_together` in `core/panel/joint.py` tries every combination of the
  values that their reads allow. It takes one when that combination alone leaves the fewest results
  failing, of any severity, among those that read the cells, and fewer than the values that stand. A
  tie changes nothing. A cell whose value changes so stays `uncertain`, though every read agree on
  it. The rounds and the last pass then run again over the other cells, since a sum that a
  combination mended no longer fails, and the joint choice after them, until nothing changes.
- **Clause 1 leaves out a cell that takes its value from a build's record, and one such cell is read
  again.** It is year-to-date actual of the Zoning Board of Adjustment in Table O-2 of FY2008 Q2,
  for which a build recorded 167,440. The check shows it, batch 3 may hold it, and its panel record
  then takes the build's place. `is_read_again` in `core/panel/cells.py` names that cell alone, and
  only while its record is the build's or the panel's. A record that a person gives it stays through
  the decision, and `panel decide` prints none for it (clause 9).
- Batch 3 holds numbers that batch 2 kept as the scan gave them. So `decide_batch` decides the two
  as one, on the checkout as it stood before batch 2, and batch 3 is drawn from that checkout. A
  number that the check doubts then takes part in the choice of its row.
- **Clause 10 holds an edition for a `BLOCK` sum that fails with every candidate, and one that reads
  an `uncertain` cell no longer holds it.** `open_sums` in `core/panel/sums.py` gives such a sum
  an acknowledgment of the kind `uncertain_reading` (section 8.4), once each other operand has a
  record, was read as held by the check or was read by the panel, a score cell too. Code writes its
  reason: the sum, its page and its residual, each uncertain cell with its value and its other
  candidates, and that the run does not know whether a reading or the City's sum is wrong. A sum
  with no printed total has no residual and holds its edition. So does one that reads a `proven` or
  an `agreed` cell and no `uncertain` one.
- The release names the sum. The last of its dataset's notes gives its check, its row, its column
  and its residual, and its line of the checks file holds the residual and the record's id. Each
  uncertain cell of the sum keeps the proof `unchecked`, and a sure number that it reads is
  `acknowledged` unless an open failure reads it too (section 8.3). The note also names a sum of
  severity `WARN` that fails with an uncertain cell. Such a sum never held a table, so it takes no
  record.
- The acknowledgment pins every operand, so it covers nothing once a value changes.
  `refused_acknowledgments` in `core/checks/run.py` stops the edition once the uncertain cell has a
  sure value, and it lets no other kind cover a sum that reads an uncertain cell.

Decision 58 changes the rule in two more ways, and clauses 6, 8 and 10 now hold them.

- **The classifier may leave more digits open.** The picked setting went from `open_3` to `open_2`.
  The two tie on the setting half, and a sum can only choose among the values that a read allows, so
  a tie now goes to the wider one.
- **The classifier must agree.** A candidate has support when enough other reports print it, or when
  every read that the setting asks gives it, and one candidate alone must have it. A value that the
  reads support and too few reports print then also needs the classifier's consent, which it has
  when the classifier's best digits give the same value. Each of the 32 settings asks for this
  consent. So the settings `all` and `models_ink` ask the classifier twice, and the pick passes over
  them. Without that, `models_ink` at `open_3` would win by 182 `agreed` cells to 180, and it scores
  281 of 299 on the other half against 284.
- He approved both changes, and then the way of picking, after the reads of the scored cells and of
  batches 2 and 3 and these counts had been seen. So neither half of the scored cells is an
  untouched check any more, and the page says so.
- Batches 2 and 3 were drawn, and their sums checked, under the rule as it stood before. The lists
  keep every byte. `DRAWN_BY` in `core/panel/rule.py` names that rule, and the tests that draw a
  list again use it.

Decision 61 gives clause 4 its sentence on the decimal point of a cash number.

- The step is the cash tables' own. `_CASH_COLUMNS` in `core/panel/rule.py` holds their columns, so
  a later table that declares no count of decimals does not take it.
- It reads each model's text, OCR's and the classifier's. A read that shows a comma in the place of
  the point stays as it is. So do a read of one digit, two words of OCR's such as `366 7`, and a
  number whose commas group it whole, such as 1,234.
- When no read of the value shows the point, the reason of the record says so.
- He approved it after the reads of batch 4 had been seen. No number of the score page moved.

Table O-2 of FY2008 Q1 prints seven rows under a shade. OCR read no word in 50 of their 63 cells, and
none of the label of six of them (`docs/plans/fy2008-q1-o2.md`). The clauses stand as they are for
such a table, and the code around the rule does what follows. The owner then left the table
unpublished (decision 59), so no batch of the checkout holds a cell of it.

- **A cell that OCR read no word in is the rule's.** `unread_places` (section 3.2) gives it a word
  with no text, and a null reading with an empty `seen` is its record. OCR and the classifier give it
  no value, so its value comes from the models alone. A cell that a `BLANK_CELL` note names holds no
  word and stays out.
- **A reader sees the lane of each cell of such a row**, across the row's line and drawn in by one
  point at the left, with any word of the cell in it. The right side stays whole, since the numbers
  of a column end there. OCR read fragments of 13 of the 63 cells, and the box of a fragment shows a
  part of the number.
- **The earlier batches are drawn without the unread places.** With them, one vote in `ink.tsv` and
  the reports of four cells of batch 2 change. `_UNREAD_FROM` in `core/panel/cells.py` names the
  first batch that is drawn with those of the file, batch 4, and `before_the_panel` leaves them out
  for each batch before it. `datadesk panel page` leaves them out too until that batch is drawn.
- **The earlier batches are drawn from the archive of their day.** The two reports of 2006 were
  archived after batch 3, and their Table O-3 prints actuals that FY2008 repeats, so with them the
  score cells, the reports that batches 2 and 3 name and `other_figures.tsv` would change
  (`docs/plans/fy2007.md`, shape 6). `_ARCHIVED_FROM` names the two files with batch 4, and the
  checkout that `before_the_panel` gives for a batch before it holds neither in its index, and no
  record of a reading of them. It names the two reports of 2007 with batch 6, since their envelopes
  came after batch 5 was decided, and the wage report of December 2023 with batch 8, the first after
  its envelopes (step 10). Batch 8 is the 109 growths of that report that OCR left unread. It holds
  no tax that another report prints otherwise, since later reports restate the taxes (WAGE-Q47). The
  rule grades 95 of them uncertain and leaves 14 blank. A model's read of a percent gives no value,
  since `parse_read` knows no percent sign.
- **The fund statements of the five scans come with batch 9** (step 11). The five books were in the
  archive before batch 1, so `_ARCHIVED_FROM` cannot leave them out. Their history holds six score
  cells, and the known digits of a cell come from every page of its file that has a table. So
  `_DECLARED_FROM` names the two tables with batch 9, and the checkout that `before_the_panel` gives
  for an earlier batch declares no page of them and holds no reading of them. Batch 9 is 30 cells,
  which `docs/evidence/step-11/open-cells.tsv` lists with what the page prints: 18 in which OCR read
  no word, five zeros that it read as `O`, the `-97.4%` of FY2015 page 69 that it read with an `I`
  before it, and four numbers and two percents under the floor that no exact sum pins. It holds no
  sure number. Two blind reads hold the 47 of the nine sums that fail, and 24 more are 12 budgets
  that two books in a row print otherwise (`docs/evidence/step-11/restated.tsv`). The rule reads the
  nine zeros, six `proven` and three `agreed`, and grades the two percents under the floor
  `uncertain`. The sum of the funds proves one of the six, the original budget on line 32 of FY2012
  page 58 (S11-D). The batch was drawn before the checks between the statements, so its redraw
  leaves them out. The `-97.4%` has no value, since no model's read of a percent gives one. Of the
  18 cells with no word all six reads of 11 are `blank`, and each of those has a `BLANK_CELL` note
  in place of its null reading. All six of the other seven are `--`.
- **A cell that all six reads give as two hyphens is a dash by its record** (step 11, decision 72).
  Its `[[reading]]` has an empty `seen`, as its null reading had, and reads `--`. The `Dash` has no
  text, names the record and takes the meaning of its column: zero in five cells of the fund
  summary, and no value in two of the schedules. Its row has `printed` null, `reading` `reviewed`
  and the record's `review_id`. A zero has the proof of the sums that read it, and as a faint dash
  it pins no number. Four things are refused: the record in a column that lists no `--`, on a page
  with a text layer, where OCR read a word, and, at a release, where one of the six reads is
  anything else.
- **The second pass of a later piece comes straight from its sums, with no check.** In the piece of
  FY2008 Q2 the check read as held five numbers that the sums pointed to, and the panel then gave
  each another. `second_pass` gives each number that `unread_operands` names, less the score cells
  and the cells drawn, and each cell that those free. It also gives each cell of clause 1 that no
  batch holds, though no sum is open. A number under the floor can become one when its only proof
  reads a number that the panel then decides. Batch 5 is decided as one with batch 4, as batch 3 is
  with batch 2.
- **In a piece with no check, the blind reads stand for it** (`BlindReads` in
  `core/panel/sums.py`). An operand counts as held when both reads of `gpt-6.3-astra` give the value
  that the edition holds. Where that model misreads one, it counts when both reads of each of the
  other two models and what OCR read all give that value (decision 62). No read that counts leaves a
  glyph open. A sum that reads no cell with a panel record is the City's own when every operand
  counts, and holds its edition when one does not. The reason of its acknowledgment names each
  operand that `gpt-6.3-astra` misread. The check still decides for the report of batches 2 and 3,
  whatever a blind read of its cells gives.
- **An acknowledgment that no longer fits is left out before a sum is judged.** `unfit` names each
  one that the gate lists as unused or mismatched, or that `refused_acknowledgment` stops. A person's
  record stands while its sum reads the numbers that it was written on and none of them is
  `uncertain`.

`choose_together` tries no set of linked cells with more than `MOST_TOGETHER` combinations, a million.
It returns `TooMany` with the row and the count, and the decision stops with no record. The bound
picks nothing, and no choice under it changes. The largest set that `datadesk panel decide` meets in
FY2008 Q2 has 4,080, in the Free Library's row of Table O-2.

The clauses left four things open. The plan settles them so, and each goes on the page that he
approves.

- The third reader is `gpt-6.2-sol`, a second OpenAI model, since no third vendor has a route that
  a subscription covers. Each model reads a cell twice. The page counts the cells where a model's
  two reads differ, and scores the rule from the first read of each model alone.
- A reader's own mark leaves a glyph open. The classifier leaves one open only where the picked
  setting lets it, to each other digit that has three, or two, of its nine votes. Only an open
  glyph can take a digit that no read gave. The page counts, for each setting of the classifier,
  the cells whose candidates lack the proven value. P44 of `docs/plans/fy2008-cash.md` is a cell
  that turns on this.
- The rule writes no acknowledgment. So a `BLOCK` sum that fails with the cell's value holds its
  edition, as clause 10 says, and the page names each such sum of the first batch.
- The panel reads again the cells he signed that are among the 600, 65 of 269, for the score
  alone. The page lists each one that the rule reads otherwise, and a difference changes nothing in
  the release.

### 16.7 The standing go (decision 53)

Decision 53 gives the owner's go once for a queue of pieces, while every release is private.
`CLAUDE.md` holds the rule ("The standing go"), `docs/queue.md` holds the queue, and
`docs/working-with-claude-code.md` holds the prompt that starts a run. The owner saw the lines
that the decision's row quotes. The hub's write-up of December 22, 2026 goes beyond them in eight
places, and he may overturn each (entries 133 to 140 of `docs/deviations/step-08.md`).

1. The row's "Stops" line names five things. The rule has seven. The sixth and the seventh come
   from "I would keep three things with you: spend, the first public release and the rule itself".
   The sixth adds an upload to PyPI. The seventh adds the page of the panel piece that he
   approves and the list of what blocks a pull request. Stop 4 adds a clause of a check that no
   test proves, and stop 5 adds a key or entity change, which this design gave him already
   (section 9).
2. The root session alone publishes and lands, on three conditions that hold at the top head of the
   piece, which in a run is one pull request or one stack. He was told "One Opus session takes each
   from plan to landing". The root passes `--accept-diff` with the sha of the dry run it checked,
   which the design and the code call the sha the owner accepts. Under the standing go that is his
   acceptance, given once, of a diff that the plan lists and that changes no key and no entity.
3. A question that a plan or a build would have asked him becomes a recorded call. That covers
   what a printed number means, and an acknowledgment of a printed total that does not add,
   which `gpt-6.3-astra` first checks against the page. Hard rule 7 stopped for the first before,
   and section 9 gave him the second.
4. The second fix round runs without his go. He was told that a run stops on "a blocking Codex
   finding still open after a second fix round". A light-track piece keeps its one round.
5. A false sentence in a record's reason is corrected in a commit of its own that changes no
   value, whenever it is found before the release, and Codex reads that commit. It is no fix round
   (`docs/plans/README.md`).
6. Each confirmed follow-up goes into `docs/followups.md` in the piece's own pull request, and he
   picks the ones to fix from the digest.
7. The root draws the reading sheets and names them in the digest, and a release does not wait for
   him to check them. Decision 30 had him check each sheet before the release.
8. The order of `docs/queue.md` is the hub's proposal.

Three limits of the rule are known and not closed.

- The release diff covers keys, values and entities. A change of a label, a period, a proof or a
  reading shows in no diff, so the root compares those columns by a script of its own until
  `datadesk release` prints them (`docs/plans/derived-period.md` met the same limit).
- A plan gives the count of the rows a piece adds, for each dataset and edition, and not each
  row. A count does not tell one added row from another, so the edition's gate is what holds an
  added row.
- A verdict carries over a rebase on an equal `git patch-id --verbatim` (`docs/plans/README.md`).
  A patch id ignores line numbers, and in a run no person looks at the rebased head.

`releases/latest.json` names a release id and no git head. Before it publishes, the root writes
the head, the diff's sha and the release id into the pull request's text, so a new run knows
that a piece published when the pointer names that id.

## 17. Known gaps

### 17.1 Reviewer findings fixed in this design

Every finding of kind missing, hand-waved, purity break or logic error against design C is listed
here with the section that answers it.

| Finding | Review | Where |
|---|---|---|
| SUPOP-Q21: no bold rule and no FY2010 era | R1, R2 | 5.2. Page 77 needs neither (step 12) |
| BIB-Q21: bold on scans undefined | R1, R2 | 3.1.1, 6.1 |
| QCASH-Q37: measure per column only | R1 | 2.2 `RowMeasure` |
| QCASH-Q38: page 2 with a damaged caption | R1 | 6.2 `find_balance_page` |
| MCITY-Q18: welded copies and amounts in label spans | R1, R3 | 5.3 |
| QOBL-Q19, Q20: O-3 stop rule and wrapped footnotes | R1 | 6.2 |
| QCASH-Q22, Q23, VAL-Q02: the comparison of two word sources had no caller | R1, R2 | 16, decision 65, which took it out |
| MCITY-Q20: stacked labels on every edition | R2 | 5.3, 6.1 |
| MCITY-Q21: `truncated_labels_ok` flag | R2 | 2.1 `Truncation` |
| QPOS-Q08, ENT-Q08: prefix numbers could form a lane | R3 | 3.1 `split_line_prefix` |
| QCASH-Q27: unlabeled `RowDef` claims any orphan line | R3 | 2.1 `follows`, 6.2 |
| MSCH-Q23: PILOT relabel makes the misc row missing | R3 | 3.2 `schema_for` |
| VAL-Q28: superscript digits | R3 | 3.1 `lex_cell` |
| DATA:Era filed for measure facts | R1 | 13, `DATA:MeasureSpec` |
| Wrapped source labels open phantom departments | R1 | 5.2 `statement_lines` |
| City remaining and percent at BLOCK on every row | R1 | 5.3, 8.1 |
| Supplemental percent collected at BLOCK | R1 | 5.2, 8.1 |
| Grand total gets no children | R1 | 3.1.1 |
| `all_funds_total` counts the total among its parts | R1, R2 | 8.2 rule 2, 5.1 |
| "Actual" caption also matches "Prior Year Actual" | R1 | 3.1 `bind_columns` |
| `drop_noted_lines` missing from the records API | R1 | 3.2 |
| MCITY-Q46 note says 0.5, code says 1 | R1 | coverage file |
| Checks silently stop applying (MSCH-Q14) | R2 | 8.2 rule 7, 11.3 |
| `ReleasePlan.blobs` holds bytes | R1, R2, R3 | 4.5 |
| Module-level dicts; `initial={}` | R1, R2 | 5.4, 3.1, 3.2 |
| `run_parse` re-reads the cache to decide again | R1, R2, R3 | 4.4 |
| `run_release` re-runs the parse | R1, R2 | 4.5 |
| `table_module: str` dispatch; `PARSER_REVISION` | R1, R2, R3 | 2.2 `TABLES` |
| `write_index_in_branch` needs an undeclared method | R2 | 4.2 |
| `Http.get(accept_404=...)`, `PdfReader.page_count` | R2 | 4, 4.1 |
| `Clock` port called inside executors | R2 | 1.4, 4 |
| Fetch stages every PDF and copies it | R2 | 4.2 |
| Reader calls `cache.index()`, port says `keys()` | R2 | 4.6 |
| Executors receive registry and records beside the plan | R3 | 4, `RepoSnapshot`, `parse_context` |
| `checks_for` reads the parsed table | R3 | 5, 8.1, 11.2 |
| Import-linter lists omit `os`, `pathlib`, `time`, `random` | R2 | 12.5 |
| `bib_cross` takes `totals[-1]` by position | R2 | 5.4 |
| `Binding` or `None` passed into `assemble` | R1, R2, R3 | 2.1 `CutPages` |
| `split_statements` returns lists | R2, R3 | 5.2 |
| Row keys parsed from strings at import | R2 | 5.3 `RowKey.of` |
| Table name put in `Finding.message` | R2 | 2.1 `Finding.subject` |
| `ctx.edition.edition.period` | R2 | 2.2 `ParseContext.period` |
| `Tolerance` as a literal tag; no `assert_never` | R1, R2, R3 | 2.1 |
| `Term` with three optional fields; `Check` with optional parts | R1, R2, R3 | 2.1 relation classes |
| `RowSel.additive_only` flag | R1, R2 | 2.1 `AdditiveRows` |
| `RowRule.values`, `RowRule.bold` tri-state flags | R1, R2, R3 | 2.1 `Values`, `Style` |
| `NumberFormat.implied_decimal` switch | R2, R3 | 2.1; readings only (8.4) |
| `RowKind` and `Additivity` overlap | R3 | 2.1 `additivity_of` |
| No-bool rule covers only `*_common` | R1, R2, R3 | 11.4 |
| `ERA_OVERRIDE` is a per-document layout switch | R1, R3 | 2.2, 6.1 |
| Department spellings in schemas and registry | R1, R2 | 7.2 |
| Repeated QSMR keys; no rule against acks on them | R1, R2, R3 | 5.5, 8.4 |
| "NA" token unknown to the lexer | R1 | 3.1 `lex_cell` |
| `find_run` drops a second run silently (case F5) | R3 | 3.1 `find_runs`, `only_run` |
| OCR-only values publish as proven (case F4) | R3 | 8.3 `ocr_arithmetic` |
| Textract could run outside a reviewed plan | R3 | 4.3 |
| One stray word stopping a table | R3 | 9 |
| Grammar tables have no line prefix (QSMR-Q04) | R3 | 2.1 `BodyRule.prefix` |
| VOID blocks every CF-3 edition | R3 | 5.5 |
| No Police-lesson test; no ack-shift property | R2 | 11.2, 11.3 |
| `Mapping` fields inside frozen values | R3 | 2.1, 2.2 |
| No rows for unsure quirks (ENT-Q61, QOBL-Q47) | R2 | coverage file |
| `MatchHow` diagnostics on every row | R1, R2, R3 | removed; a truncated match is a WARN finding |
| Protocols with one implementation | R1, R3 | removed; record types live in the kit |
| `datadesk probe` as a feature | R3 | removed |
| `MeasureSpec` list beside `ColumnSpec` can drift | R3 | 11.2 catalog test |

### 17.2 Kept as designed, with the reason

| Item | Review | Reason |
|---|---|---|
| Three row types: `RawRow`, `KeyedRow`, `Row` | R1, R3 | Each stage lacks something the next adds: identity, then lexed cells. Merging them would make half-built rows constructible. |
| `refs.py` and `kinds.py` | R3 | They let `checks` import cell and key types without importing words, which the "arithmetic never sees words" contract needs. |
| `verify_cell_provenance` | R2 | Decision 10. |
| `ObjectStore.list` | R2 | One caller, `plan_parse`, needs the set of archived OCR keys; one listing per run is cheaper than one `exists` per page. |
| `ReleaseRow` with 39 fields | R2 | It is the published schema; each field is something a reader asked for (VAL section 6.1). Values are now typed (`Decimal`, `date`, `Proof`). |
| `PageRun`, `Lane`, `Dated` as dataclasses | R2 | Named fields cost nothing and read better than tuples. `Offset` is gone: the window carries the year basis (section 2.2). |
| `used` record ids from `assemble` and note helpers | R2 | Readings and dash rules already leave ids on cells; notes change lines that leave no trace, so their helpers return the ids. |
| A Python module plus a TOML schema per table | R1 | Two files per table; the schema no longer repeats registry names, which was the drift risk. |
| `MeasureSpec` separate from `ColumnSpec` | R3 | The kit knows no fiscal year; the catalog test stops drift. |
| `checks_for` branches on era and period | R3 | Both are declared inputs, never parsed values; section 11.2 tests that. |
| `bib_cross` builds instances from the tables printed | R3 | The relation is fixed and the instances follow keys, never values; tested like `checks_for`. |
| `caption_lanes` stays in `qsmr_common` at its second user | R3 | Both users are QSMR tables; moving it into the kit would itself fail step 14. It moves only after step 14 passes, as a reviewed change. |

### 17.3 Gaps this design does not close

| Gap | Reason it stays open |
|---|---|
| A level shown only by indent (R3 case F3) | `RowRule` reads no x position. A family helper can rewrite rows first. If two families need it, an indent field on `RowRule` is a reviewed kit change. |
| Two rows with the same exact label in one block of one edition (R3 case F6) | `match_rows` reports `ambiguous_row` and blocks; telling them apart needs print position, which the design refuses outside list tables. |
| Supplemental wrapped-label joins warn instead of blocking | Decision 9. |
| Occurrence keys in list tables are positional among equal names | Accepted for CF-3, and for an agency that one supplemental statement prints twice (SUPOP-Q114), with acknowledgments refused on them and key changes gated by `--accept-diff`. |
| A 2023 CF-3 name that starts with a 4 to 8 digit token loses it to `line_no` | The printed label keeps every word; the key is affected. Narrow the prefix by era if the corpus shows such names. |
| SUPOP-Q46 comparison with budget books | Budget detail stays in gov-budget-data (section 13). |
| QSMR era boundaries, VOID position, OF-3 margin numbers | From two editions read through a summarising fetch; placeholders until the corpus is held. |
| QSMR P-1 FY2016 extracts scrambled (QSMR-Q13) | It depends on OCR quality. No design choice settles it. |
| Percent change, share and annual growth columns cannot be checked | None of the six check relations expresses them; `Ratio` covers only one column over another. These columns publish as `unchecked`: in wage by industry (4), the residency summary (4, its changes in dollars, since step 10), sales (5), RTT (6) and Budget in Brief (2). A seventh relation in the kit would be a reviewed kit change. |
| 47 of 272 column descriptions are provisional | The dossiers give the caption and not the meaning: QCMR cash endpoint columns, the three capital tables, residency change columns, the June close "before accruals" columns, and a few more. Each is settled when its table is built, by reading one page. |
| Supplemental "FAMIS" and "Fd BAL/AP Adjs" columns | `NotPublished` until a page shows what they hold (SUPOP-Q15). They are read and can be operands of checks. |
| QCMR positions FY2008 Q2 | Three corrected readings settle its four open failures (decision 36), and it releases. No cell is blank: 103 cells are `reviewed` and 10 `corrected`, and six values rest on the other three reports of the year (decision 42). |

### 17.4 Not verified

- Nothing in this design has been run against a PDF. The code in section 5 parses with Python's
  `ast` module and has not been type-checked; the kit it calls does not exist yet. The one
  exception is the column vocabulary: its lists, types and tests run as Python in
  `final/vocab/`, against column lists taken from the dossiers, not from the documents.
- Line estimates in section 12 are estimates.
- Whether any Budget in Brief category has more than one schedule per fund. The design now
  reports it as a finding (R1).
- Whether O-3 parent blocks equal the sum of their sub-blocks. In the 50 text editions a parent
  misses in 30 of 3,369 sums (step 8, fact 21), and in the 25 scans that parse in 76 of 3,126,
  so the check stays at WARN (R1).
- How QCMR cash page 2 reads in the editions where its caption is damaged (R1).
- Whether "Streets" means different things in two tables in one fiscal year. Table-scoped
  aliases can express it if so (R1).
- Whether City pages shift x positions between pages. Binding per page with the page agreement
  check handles either case (R2).
- Whether pdfplumber's font names give a reliable bold flag on these text layers.
- Whether any family prints superscript footnote digits on amounts (VAL section 3).

## 18. The Codex review of November 22, 2026

The owner ran the full plan past Codex (GPT-6.2 Astra at extra-high effort) twice with the prompt
in `codex-review/PROMPT.md`. The two runs agree on every main finding. Codex had the
gov-budget-data checkout and the City's PDFs. It ran the vocabulary tests, applied the P-1 checks
to the printed FY2026 Q4 grid, surveyed fonts on the 20 editions from FY2022 Q1 to FY2026 Q4, and verified a sample of
citations at the old repo's head (two cash line numbers had drifted; the facts held).

### 18.1 Accepted and changed

| Finding | Change | Where |
|---|---|---|
| Swapping General and Other Funds across the FY2026 Q4 P-1 grid, or the rows of two departments, still passes all 291 arithmetic comparisons, so a wrong name can publish as `proven` | `proven` becomes `arithmetic`, which claims only that sums tie. A `bound_by` field says how each column was bound. Labeled fixtures per layout and a cell-by-cell comparison with the pinned gov-budget-data release are the evidence for names. | 2.2, 8.3, 15 step 6 |
| The FY2022 to FY2026 set is 20 editions, not 19; FY2026 Q4 was published August 17, 2026 | Steps 3 to 6 name 20, from a hand-checked inventory of shas | 15 |
| Six P-1 runs open with a commentary page that also prints `TABLE P-1`, and the era is chosen from the first page | The run starts at the first page that carries the era's captions; a band-only page is reported as commentary | 15 step 5 |
| Grid pages in FY2023 Q1 to FY2025 Q2 extract as `(cid:N)` font codes on 20 pages | The review read the old repo's cut copies, and the archived files print no font code. So step 4 ports no repair, a font code lexes as `Unreadable`, and step 4 checks rendered crops of the same 20 pages (`docs/deviations/step-04.md`) | 15 step 4 |
| Legacy cash "Under (Over) Revenues" is Budget minus Total minus Accrued, and a difference could name only two columns | `Derived(DIFFERENCE)` takes two or more operands: the first minus each later one | 2.2, `vocab/` |
| O-3 Full-Time Positions rows inherited dollars and flow | Row overrides now match on key parts; every column of a `metric=positions` row is a count at a point | 2.2, `vocab/` |
| Monthly opening and closing cash balances inherited flow | Both rows are levels in every column. A month's opening balance is dated at the end of the month before, so it matches that month's close | 2.2, `vocab/` |
| QSMR OF-1 FY2023 has no adopted column and its variance is projection minus amended | Declaration corrected from the District PDF | `vocab/` |
| O-2 FY2026 Q4 prints a six-column year-end form | New `year_end` era | 6.1, 15 step 8 |
| An acknowledgment matched on residual alone survives a different error with the same residual | `ExpectedFailure.operands` pins each operand's row key, column and signed printed value; no coordinates | 2.1 |
| A check whose every result is `MISSING_OPERAND` only warned | It blocks | 8.2 |
| A cell in a passing check and a covered failure met two proof definitions | `acknowledged` wins | 8.3 |
| A whole fund statement can vanish without an arithmetic failure | `ExpectedTables` records list the statements each file holds; a missing one blocks unless its record gives the reason, and one that no record lists blocks too | 18.3 |
| `latest.json` was written with no precondition, so a slower run could undo a newer release | `ObjectStore.put` takes `CreateOnly` or `IfMatch(etag)`; the pointer moves only against the etag read at planning; immutable objects are create-only and a conflict verifies the existing bytes. The old repo already did this (`release_s3.py:513-524`) | 4, 4.5 |
| One edition needing OCR stopped every release | That edition is withheld and the rest release | 4.5 |
| Withholding carried a known-wrong published value forward | A `Withdrawal` record removes named rows, stops the carry-forward and points to a correction | 4.5, 18.3 |
| `watch` read listings only, so a replaced PDF behind an unchanged listing was invisible | Indexed URLs are re-downloaded and hashed on a catalog interval; a new sha goes into the pull request | 3.2 |
| The source comparison saw only overlapping numbers whose digits differ | The design gave it signs, decimal points and numbers that one source lacks. Decision 65 took it out before it was built | 16 |
| The reader trusted its cache by key | It verifies the hash on every open | 4.6 |
| The "Binance" alias named FY2009 Q2; the old continuity test pins FY2012 Q3 | Corrected | 5.1 |
| FY2011 supplemental report is on the City's site | Inventory corrected: 9 of the 12 missing years exist. Step 12 found all 12 in the feed | 16.1 |
| Fund ids were checked by prefix and the vocabulary pins were built from the live enums | A fund must be in the registry; the pins are literal lists | `vocab/` |
| Nothing tied an article's figures to a release | `ArticleFigure` records (section 18.3) | 18.3 |
| "Streets" is a different department on either side of FY2026, and a wrong effective year still gives a valid key and perfect arithmetic | Paired fixtures on both sides of each entity seam; `entity_changed` between releases blocks without `--accept-diff`, like `key_changed` | 4.5, 7, 15 steps 5 and 7 |
| Identical bytes from two builds only show a consistent encoding | Both packaged formats are read back and compared, typed, with the approved rows | 15 step 6 |
| The step 6 canary called `watch`, which step 13 builds | The canary starts from `fetch` of pinned PDFs until step 13 | 11, 15 |
| Step 12 combines nine statements and 32 records under one acceptance | Acceptance per statement; the first difficult operating edition is finished, with review, before the rest | 15 step 12 |

### 18.2 Partly accepted or not accepted

- **The swaps are mutations, not observed misbindings.** Columns bind by printed caption text and
  rows by printed labels through the registry, so the parser would need a bug or a positional
  binding to swap them. The point that arithmetic cannot show the binding stands, and 18.1
  answers it.
- **O-3 "Unaudited Actual" and the later "Year-End Actual (FY-1)" share a subject.** That is the
  intent: matching them is how a restated prior year shows up, and the newest edition already
  wins `is_canonical`. `Subject` now carries the unit, so counts and dollars never meet. Accounting
  basis is carried by `quantity` where the publisher prints it (cash, accruals, budget basis).
- **Shape tests as hard gates.** The closed-list pins stay as failing tests. The 3,800-line and
  140-name budgets become a report printed in CI.
- **The January recommendations.** Codex sized its advice to a January 2027 article: publish
  from the old release (the plan's option A) and defer five pieces of the new code. The owner set
  no date, so option A is dropped and the five pieces are placed by need (section 18.4). The
  old release keeps one role, as the pinned baseline for step 6.
- **Public archive takedown.** Accepted as a procedure: a `Withdrawal` can also remove an
  archived PDF's public bytes while its sha, URL and reason stay in the index. Whether the City's
  terms cover mirroring remains the owner's accepted risk.

### 18.3 New records and modules

```python
# datadesk/core/records.py (added)
@dataclass(frozen=True, slots=True)
class ExpectedTables:                # one [[expected_tables]] (step 12, S12-C)
    id: str
    doc_sha256: Sha256
    table: str
    instances: tuple[str, ...]       # each statement that the contents page lists or a page
                                     # prints, as TableEntry.listed_as names it
    absent: tuple[tuple[str, str], ...] = ()   # (instance, reason) for each of instances that
                                     # the contents page lists and no page prints
                                     # the constructor refuses an instance listed twice, an absent
                                     # one that is not listed, and a blank reason
    no_total: tuple[tuple[str, str], ...] = ()   # (instance, reason) for each of instances whose
                                     # pages print no grand total (S12-D, SUPOP-Q83). The
                                     # constructor refuses the same of it, and one that is absent


@dataclass(frozen=True, slots=True)
class Withdrawal:
    id: str
    dataset: str
    edition_id: str
    rows: tuple[str, ...]            # row keys; empty means the whole edition
    reason: str
    correction: str                  # URL of the published correction
    archive_bytes: Holding | None = None   # set to remove a PDF's public bytes as well


# datadesk/core/articles.py
@dataclass(frozen=True, slots=True)
class ArticleFigure:
    id: str                          # "vacancy-rate-fy2026"
    article: str                     # slug
    manifest_sha256: Sha256          # the pinned release
    formula: str                     # "1 - actual_total / adopted_total"
    cells: tuple[tuple[str, str, str, str], ...]   # (dataset, edition_id, row key, column)
    printed: str                     # the figure as the article prints it
    pages: tuple[str, ...]           # "sha8:p33"
    reviewed_by: str
    reviewed_on: date


def recompute_figures(figures: Sequence[ArticleFigure], rows: Sequence[ReleaseRow]) -> tuple[Finding, ...]: ...
```

`ExpectedTables` matters for open families: the supplemental report, Budget in Brief schedules,
and later the QSMR. A closed table already blocks on a missing required row. From step 12 (S12-C)
`check_all` holds the tables of a `Parsed` result to the records of its file, for a table whose
`TableEntry` gives `listed_as`. A statement that a record lists and no table is gives the BLOCK
finding `statement_missing`, unless the record says why it is absent. A table that no record lists,
that one says is absent, or that is the same statement as an earlier table gives the BLOCK finding
`statement_unlisted` on its first page. The subject of both is `"<sha8>:<table>:<statement>"`. So a
report with no record blocks on each statement it parses. The `no_grand_total` of a parse has the
same subject, and the gate drops it for a statement that `no_total` names (S12-D). One that it names
and whose grand total a page prints is BLOCK `grand_total_printed`. `supplemental_revenues` is the first table
to give `listed_as`. The Budget in Brief has no such list yet (`docs/followups.md`).

A CI test recomputes every `ArticleFigure` from its pinned release; a correction is rehearsed once
before the first public release by withdrawing a figure in a test release.

### 18.4 Built where first needed

Codex proposed deferring five pieces to reach a January date. With no date they are all built,
each at the step that first needs it:

- The reader's `api`, `plan`, `pin`, `lineage` and adapters (590 lines) at step 13. By then the
  manifest has carried every family, and the return type is settled against them: the
  engineering plan promised pandas by default, and the example in section 4.6 returns an Arrow
  table. Step 6 ships files, a manifest, a checksum command and the read-back test.
- `suggest.py` (210) at step 8, for the cash identities, the first not already known.
- `acks_migrate.py` (140) at step 7, where the seven historical acknowledgments are.
- `grammar.py` (260) was built ahead of step 8, for the Budget in Brief obligation history
  (`docs/plans/bib-obligation-history.md`, BH-A).
- The parse-result cache is dropped for correctness, not time. Its key left out the table name,
  and a parser run over cached words is quick. The word cache stays. If builds become slow, the
  cache returns with the table name in its key.

The section 12 totals count all of these, including the parse cache's share of `codec` and the
planner (about 100 to 180 lines), so they stay an upper bound.

### 18.5 Size

The changes add about 405 lines: conditional writes and the pointer race (55), font repair (60, which step 4 does not build),
watch re-hash (55), the new records and article figures (140), withdrawals and `bound_by` in the
release (30), the acknowledgment fingerprint (20), the source comparison (20, which
decision 65 took out), per-edition OCR withholding (15) and the reader's cache check (10).

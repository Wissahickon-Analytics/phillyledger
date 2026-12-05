# Notes for later plans

Notes that a build step left for the plan of a later step, and gaps in the gates that review
reads for. The Plan run of step N lists the titles here and reads each note that names step N
or names no step. A Build session reads a note only when its plan cites it. A note leaves this
file when the step it names has acted on it. A note or an entry named by its title is in this
file, `docs/progress.md`, `docs/followups.md` or `docs/deviations/`.

- **Formal verification skill, deferred to step 6** (November 22, 2026). The repo had no product
  code and no git history when `/pstack:setup-pstack` offered one, so there was nothing to
  verify against. Run `/pstack:create-formal-verification-skill` once `run_release` lands.
  - Target: the release protocol in design section 4.5. The promise is that `latest.json` never
    names a release whose files are not all written, and that a slower run cannot undo a newer
    release. Racing runs and retries suit a TLA+ model.
  - The question this note left open is settled by S6-I (step 6 plan, shape 14). The staged
    manifest is create-only, so a retry with the same release id and a new `created_at` stops at
    it, before any public put, and the owner takes a new id
    (`test_two_writers_of_one_release_id_never_mix_their_files`).
- **The loader's digit check and a footnoted reading disagree, a note for the plan of the step
  that builds decision 13**
  (November 23, 2026, step 2, S2-E fix round 2, finding 3 of the second Codex review of S2-E.
  Re-addressed November 27, 2026, by decision 18 of design section 16).
  Design section 3.2 says that `load_records`, which a later step builds in `datadesk`, refuses "a
  reading whose digits fail transliteration_ok" (`docs/design.md`, lines 2069 and 2070 at the
  S2-E head). The loader has only the record's text, so it cannot tell that the last `1` of the
  footnoted cell `$ 2.8 1` is a small raised mark. Run in a scratch copy of `64560f3`:
  `transliteration_ok("$ 2.8 1", "2.8")` is false, and `apply_reading` gives that cell, an
  `Amount` with the mark `1`, a reviewed `Amount` of 2.8 that keeps the mark. The reverse also
  holds: `transliteration_ok("$ 2.8 1", "2.81")` is true, and `apply_reading` gives
  `reading_refused`. So the loader as the design words it would refuse a record that the
  cell-level check accepts, and pass one that it refuses. That plan decides: either the
  loader leaves the digit check to `apply_reading`, or the record carries what the loader needs.
- **The pure packages can still reach effects the gates do not name** (November 22, 2026, step 1,
  S1-D, found in the Codex review of the stack and the build. Rewritten November 23, 2026, S2-A).
  At step 1, ten plants each passed every gate when planted alone in
  `datadesk/core/tables/birt.py`. The forbidden lists and the purity scan named specific modules
  and calls, and every review found more. The owner chose an allow-list on November 23, 2026, and
  S2-A pins it (see `docs/deviations/step-02.md`). Each plant was run again in a scratch copy of the S2-A head. The
  seven that import now fail `test_pure_packages_have_no_effects`, so `uv run pytest` fails. They
  are `from io import FileIO` reading a file, `sys.stdout.write("x")`, `uuid.uuid4()`,
  `sys.modules["os"].getcwd()`, `import posix` with `posix.getcwd()`, `import _socket` with
  `_socket.socket()`, and `defaultdict(list)` assigned at module level. The three that import
  nothing still pass all six gates: `write = print` then `write(1)`, `exec("print(1)")`, and a
  mutable class attribute. A core test that starts a subprocess, which opens a socket, also still
  passes all six gates. At `ad866a9`, before the pin, all ten passed `uv run pytest`. The pin reads
  static imports only. A list of the builtin names pure code may use would be a second closed list
  and a separate decision for the owner (Appendices B and C of `docs/plans/step-02.md`).
  - The S2-A verification lanes found six more routes. Three use the bare module globals:
    `getattr(__loader__, method)(path)` and `getattr(getattr(__spec__, loader), method)(path)`,
    with the names held in variables, and `__builtins__["open"]`. Three took the same objects
    with `from . import __builtins__`, `from . import __loader__` and `from . import __spec__`.
    Each was run again planted alone in `checkedtables/words.py`, with a docstring, in a scratch
    copy of `a4bac18`, the S2-A commit that refuses relative imports. Each plant read
    `pyproject.toml` at run time. The three bare globals still pass all six gates. The three
    relative spellings now fail `test_pure_packages_have_no_effects` with
    `words.py:1 relative import from .`, so `uv run pytest` fails, and the other five gates pass.
    The absolute spellings `from checkedtables import __builtins__`,
    `from checkedtables import __loader__` and `from checkedtables import __spec__`, used the same
    way, pass all six gates, because each full name is inside the kit. Written as
    `__loader__.get_data(path)` or `__spec__.loader.get_data(path)`, with the bare globals or the
    absolute spellings, the line fails `ty check`, which types `__loader__` as
    `LoaderProtocol | None` and `__spec__` as `ModuleSpec | None`. The routes that pass stay open
    because they are module globals that need no outside import, so no import pin sees them. A
    list of the builtin names pure code may use is a separate decision for the owner (Appendix B
    of the step 2 plan).
  - `datadesk.core` can import a name that the kit pins from a `checkedtables` module, with no pin
    of its own. With `dataclasses.dataclass` pinned for `checkedtables` and imported in
    `words.py`, `from checkedtables.words import dataclass` in `birt.py` passed all six gates in
    the same scratch copy. This is by design. Every pinned name is reviewed as legal in pure code,
    and no module object passes that way, because a pinned name that is a module fails.
  - An S2-A verification lane found that source which changes `__path__` at run time makes an
    absolute import bind a module from outside. It was run again in a scratch copy of `cd433543`
    on Python 3.12.15. `datadesk/core/__init__.py` held a function that declares
    `global __path__`, sets `__path__ = [*__path__, "<stdlib>"]` and is called at import, where
    `<stdlib>` is the folder of the standard library. `datadesk/core/tables/birt.py` held
    `from datadesk.core import subprocess` and a function that calls `subprocess.run` on `echo`.
    Importing `birt` bound `datadesk.core.subprocess` to the standard library's `subprocess.py`,
    and the function ran `echo`. With a stub `datadesk/core/subprocess.pyi` that holds
    `from subprocess import run as run`, all six gates exit 0. Without the stub, `ty check` exits
    1 with ``Module `datadesk.core` has no member `subprocess` ``, `prek` exits 1 on its `ty`
    hook, and the other four gates exit 0. The same plant in `checkedtables/__init__.py` and
    `checkedtables/words.py` binds the standard library's `subprocess` the same way, and
    `uv run pytest` exits 1 with or without the stub. The library shape test walks `__path__` and
    imports `asyncio/windows_events.py` from the standard library folder. That import raises
    `ImportError: win32 only`, so three tests in `test_library_shape.py` and the two planted shape
    tests in `tests/test_gates.py` fail. With the stub the other five gates exit 0, and without it
    `ty check` and `prek` also exit 1. The route stays open. `__path__` is a module
    global that source changes at run time, the family that Appendix B of the step 2 plan leaves
    to a separate decision for the owner. A rule against assigning `__path__` would also miss
    `__path__.append(...)`. Review reads for it, as design section 11.1 says.
  - libarrow, the C++ library under `pyarrow`, reads settings of its own from the environment, which
    no Python spy and no import pin sees (November 30, 2026, the S6-F fix round, finding 1 of the
    Codex review of S6-F). `ARROW_DEFAULT_MEMORY_POOL`, `ARROW_USER_SIMD_LEVEL`, `ARROW_IO_THREADS`,
    `OMP_NUM_THREADS` and `ARROW_DEBUG_MEMORY_POOL` are strings in the macOS wheel's
    `libarrow.2600.dylib`. The fix round removed every read the Python side made: at `9d70aea`, with
    `os.environ` replaced by a spy, `encode_parquet` of two rows read `PYARROW_IGNORE_TIMEZONE` 39
    times, `encode_checks` of four columns 4 times, and in a fresh process `decode_parquet` read
    `PYTHONDOCS` once, when `read_table` imported `pyarrow.dataset` and with it `pydoc`. After the
    fix the five encoders and decoders make no access, in a fresh process and in
    `test_the_encoders_and_decoders_read_no_environment_variable`. That test sees a read made on
    each call. A read made once, on a lazy import, shows only when nothing earlier in the process
    made that import. The pinned rows of `test_the_parquet_bytes_of_fixed_rows_are_pinned` gave both
    pinned shas, unchanged, in six runs of seven settings at the fix round's code:
    `ARROW_DEFAULT_MEMORY_POOL=system`, `ARROW_DEFAULT_MEMORY_POOL=jemalloc`,
    `ARROW_USER_SIMD_LEVEL=none`, `OMP_NUM_THREADS=1` with `ARROW_IO_THREADS=1`,
    `PYARROW_IGNORE_TIMEZONE=1` and `ARROW_DEBUG_MEMORY_POOL=abort`. Under
    `ARROW_DEFAULT_MEMORY_POOL=jemalloc`, libarrow wrote one line to stderr, `Unsupported backend
    'jemalloc' specified in ARROW_DEFAULT_MEMORY_POOL (supported backends are 'mimalloc',
    'system')`, and the bytes were the same. Decision 26 keeps the encoder in the core with
    libarrow's reads as a named exception (design sections 11.1 and 16).
- **What an OCR word carries, a note for the step 7 plan** (November 23, 2026, step 2, S2-B.
  Updated November 25, 2026, the step 4 plan). `Page` refuses a word with an OCR confidence on a
  text layer page. It does not refuse the converse states: a word on an OCR page with no
  confidence, or with a style, which the design says no OCR word has. Step 4 builds the pdfplumber
  adapter alone, so it does not learn what Textract returns. Step 7 builds the OCR path, so its
  plan decides whether `Page` refuses those states too, and records the choice in design section
  2.1.
- **What the step 2 rules do on real pages, for the plans of steps 5, 8, 10, 11
  and 12** (November 23, 2026, step 2, S2-C, found in the Codex reviews). Decisions 15 to 17 of
  design section 16 settle three of the results below, and decision 18 moves them to the first
  step whose pages print the case. Codex read three PDFs of
  `../gov-budget-data/data/phila/` with `pdftotext -bbox` and ran `group_lines`, `has_values` and
  `parse_label` on their word boxes at `8846f05`. The S2-C fix round reran the command (the
  block "PDF reproduction for findings 1-4" of `.codex-review/step-02-pr-8846f05c.md`) and
  printed the same eight lines. Real pages enter this repository's tests only as word fixtures
  that `datadesk fixture` writes, from step 4 on (`CLAUDE.md`, Tests), so S2-C changed none of
  the three functions for them. The boxes are those of `pdftotext`, not those of the adapter
  that step 4 builds.
  - Margin debris joins a cash row, for the step 8 plan.
    `test_debris_between_two_rows_joins_neither` (QCASH-Q16, VAL-Q13) uses made-up boxes. On
    page 1 of the FY2008 Q4 QCMR cash report (`qcmr/cash/FY08_Q4.pdf`), the run printed the
    words left of x 115 on three lines as `['~']`, `['Debt', 'Service-Long', 'Term']` and
    `['co', 'lnterfund', 'Charges']`. So the debris `~` is a line of its own, and the debris
    `co`, bottom 323.32, lands on the line of "lnterfund Charges", bottom 323.89, inside the
    page's tolerance of 1.859. The step that parses cash tests the real page.
  - A lower-case `n/a` hides a row, for the owner and the step 11 plan. Page 19 of the adopted
    FY2009 Budget in Brief (`budget-in-brief/adopted/FY09.pdf`) prints `n/a` in the last
    column of row 7. The run printed `7 Other Sources 57,353 69,000 0 0 0 n/a False`. The
    design names `N/A` and `NA` only, so `has_values` is false for that row. Under the lexer
    rules of the S2-D section of `docs/plans/step-02.md`, read and not run, the cell would be
    `Unreadable`, which blocks and publishes nothing. The old reader took the marker in any case
    (`tables/amounts.py:26`). Whether a lower-case `n/a` means not applicable is the owner's
    decision. Page 1 of the August 2020 realty transfer report
    (`collections/realty-transfer-tax/2020_08.pdf`) prints it too. Read with `pdftotext -bbox`
    in the S2-D fix round, the "Unclassified" row holds `n/a` in both local-tax cells of the
    percent-change columns, for 2020 against 2019 and 2020 against 2018, and the page repeats the
    row in its second table. At the S2-D head `lex_cell` reads `n/a` as
    `Unreadable not_a_number`, as `test_not_applicable_cells_are_never_numbers` asserts, and a
    copy of the old `is_null_amount_marker("n/a")` returns True.
  - Line formulas other than `(19+20)` stay in the label, for the step 11 plan. On the same
    page, the run printed `Subtotal (12 thru 17) ()` and `Operating Surplus (Deficit) for Fiscal
    Year (8-21) ()`. So rows 19 and 22 keep their line formulas in `Label.text`, because
    `parse_label` reads only the `(19+20)` form (BIB-Q38). The RTT reports print a class code in
    the same shape, "General Commercial (88-2)" (RTT dossier, "Legacy property labels"), so the
    kit cannot take `(8-21)` as a mark unless a table tells it to.
  - A bare digit after a word leaves a capital project's name, for the owner and the step 12
    plan. Page 107 of the FY2023 supplemental report (`supplemental-report/FY23.pdf`) prints the
    project heading `12-CENTER CITY TRAFFIC SIGNALS - PHASE 2` (finding 2 of
    `.codex-review/step-02-pr-6442b4eb.md`). The S2-C fix round 2 reran that command at
    `b6013a6`, in a scratch worktree, with `pdftotext -layout` 26.07.0 and a label built by
    `page_from_text`. It printed `12-CENTER CITY TRAFFIC SIGNALS - PHASE 2` as `Label.printed`,
    `12-CENTER CITY TRAFFIC SIGNALS - PHASE` as `Label.text` and `('2',)` as `Label.marks`. This
    is the bare-digit form that S2-C took from ENT-Q07 for "Sheriff 2", and the risk "A bare
    digit after a word becomes a mark" of Appendix C of `docs/plans/step-02.md` now has a real
    page. `Label.printed` keeps every word, and S2-C keeps the bare-digit form as it is. The
    supplemental capital tables of step 12 key a project by its label as printed (design section
    7.1), and `Label.text` and `Label.norm` drop the phase number that the label prints. The
    owner decides whether the bare-digit form stays in the kit or becomes a rule that a table
    declares.
  - A hyphen U+2010 printed as a dash placeholder hides two valued rows, for the owner and the
    step 12 plan. Page 17 of the FY2021 supplemental report (`supplemental-report/FY21.pdf`)
    prints U+2010 in the last cell of two revenue rows (finding 3 of
    `.codex-review/step-02-pr-0df73f36.md`). The S2-C fix round 3 reran that command at
    `0df73f3`, in a scratch worktree, with `pdftotext -layout` 26.07.0 and lines built by
    `page_from_text`. It printed `Disposal of Salvage (Recyclables) 10,000.00 - - - - -
    '\u2010' False` and `Reimbursement-Other Expenditures 25,000.00 12,000.00 0.00 0.00% 0.00 -
    '\u2010' False`. `Line.text` shows the glyph as `-`, because `normalize_space` reads U+2010
    as a hyphen. `has_values` tests the raw word, and its dash placeholders are `-`, `--`, an en
    dash and an em dash, as design section 3.1 lists them. So `has_values` is false for both
    rows, and the lexer's dash list in S2-D is the same four. Codex says it saw the same with
    `pdfplumber` word boxes, which this repository cannot run until step 4. This is the same kind
    of decision as the lower-case `n/a` above. The design names a closed list, and a real page
    prints another glyph. A dash means no value in this report (SUPOP-Q24), and the same edition
    prints U+2010 for the hyphens of its labels (SUPOP-Q32). The owner decides whether U+2010 and
    U+2011 join the dash placeholders of `has_values` and `lex_cell`. A change would touch both
    `lines.py` of S2-C and `lex.py` of S2-D, and the two lists of design section 3.1.
  - Join shape 1 joins two printed amounts, for the owner and the plan of the step that builds
    decision 16
    (finding 2 of `.codex-review/step-02-pr-0603fce3.md`). On page 1 of the adopted FY2006 Budget
    in Brief (`budget-in-brief/adopted/FY06.pdf`), the row "Purchase of Services" of the Board of
    L.&I. Review prints `6` under Increase/(Decrease) and `30,223` under FY2005 Estimated
    Obligations. Read with `pdftotext -f 1 -l 1 -bbox` 26.07.0 in the S2-D fix round 2, `6` has
    x0 346.56, top 443.52, x1 351.41 and bottom 454.24, and `30,223` has x0 402.96, top 443.52,
    x1 429.65 and bottom 454.24. The gap between them is 51.55 points, as Codex measured with
    `pdfplumber`. Given both words with those boxes as one cell of a money column on a text
    layer, `lex_cell` at the S2-D head returns `Amount 630223` through join shape 1, and a copy of
    the old `parse_amount` and `parse_decimal` joins them too. Each word alone reads as
    `Amount 6` and `Amount 30223`. This is the risk "Join shape 1 can join two cells" of Appendix
    C of `docs/plans/step-02.md`, which leaves the test of the cut to step 5 and its fixtures, and
    it now has a real page. The join shapes are part of the owner's decision of November 23, 2026,
    so S2-D does not change them. An idea for the owner, not a plan: `lex_cell` receives each
    word's box, so a join could also require the two words to sit close together. The size of
    that limit needs real fixtures, which the step that builds decision 16 holds.
  - Two percents in one row are two words on a real page, for the step 10 plan (finding 4 of
    `.codex-review/step-02-pr-0603fce3.md`). `test_two_percents_in_one_cell_split_apart`
    (RTT-Q22) splits one fused word, `12.3%4.5%`. On page 2 of the August 2020 realty transfer
    report (`collections/realty-transfer-tax/2020_08.pdf`), the Center City Condominiums row
    prints `-33.6%` and `-48.1%` as two separate words under the "% Difference" headings "# of
    records" and "local tax". Read with `pdftotext -f 2 -l 2 -bbox` in the S2-D fix round 2,
    `-33.6%` has x0 718.08, top 359.78, x1 746.60 and bottom 368.10, and `-48.1%` has x0 764.88,
    top 359.78, x1 793.39 and bottom 368.10, a gap of 18.28 points. Codex states that its
    `pdfplumber` run puts a vertical rule at x 748.08 to 748.92 between them. That is Codex's
    statement, since `pdfplumber` is not installed here until step 4. So the test proves the
    split of a fused word, and this page needs two columns bound by the rule between them. Given
    both words as one percent cell, `lex_cell` returns `Unreadable two_tokens`, and each word
    alone reads as an amount. The RTT dossier left the question open: RTT-Q22 is `unsure`, and
    its row asks for the same render and word-box check as RTT-Q21. The step 10 plan decides.
  - A percent and a tax amount are three words on a real page, for the step 10 plan (finding 5
    of `.codex-review/step-02-pr-fae7e17b.md`). `test_a_percent_and_a_tax_cell_fused_split_apart`
    (BSALES-Q36) gives `split_numeric_runs` one word, `12.3%45,678`. Codex states that its
    `pdfplumber` run, with the reference reader's word settings, finds no word with a character
    after its `%` on page 1 of the FY2017, FY2018 and FY2020 sales tax by sector reports
    (`collections/sales-tax-sector/FY17.pdf`, `FY18.pdf` and `FY20.pdf`), and that on the FY2017
    Construction row the percentage, the `$` and the amount are three words. That is Codex's
    statement, since `pdfplumber` is not installed here until step 4. Read with
    `pdftotext -f 1 -l 1 -bbox` 26.07.0 in the S2-D fix round 3, the three pages hold 150, 150
    and 160 words with a `%`, and none has a character after it. On the FY2017 Construction row,
    `2.3%` spans x 442.73 to 462.05, `$` 476.57 to 481.44 and `7,151,643` 501.05 to 540.21. So
    the test proves the split of a fused word. The BSALES dossier describes cells that fuse with
    no whitespace corridor between columns, which puts the separate words of two columns in one
    cell. Binding those two columns is a matter for the step 10 plan.
  - A heading of ZIP codes has values, for the step 10 plan. On page 1 of the March 2013 realty
    transfer report (`collections/realty-transfer-tax/2013_03.pdf`), the table "Realty Transfer
    Tax by Location" opens its Center City section with a heading that lists ZIP codes and ends
    in `92)` (finding 3 of `.codex-review/step-02-pr-7d1aa59d.md`). The S2-C fix round 4 reran
    that command at `7d1aa59`, in a scratch worktree, with `pdftotext -layout` 26.07.0 and a line
    built by `page_from_text`, and left out the part that loads the old `amounts.py`. It printed
    `Center City (19102, 03, 06, 07, 08, 09, 10, 23, 30, 46, 47, 92)` and
    `has_values: True last word: '92)'`. A value word may hold parentheses, and the heading's
    last word holds a digit and a closing parenthesis, so `has_values` is true for it. The
    risks "The design's rule gives a sentence that ends in a number values" and "A value word is
    defined twice" of Appendix C of `docs/plans/step-02.md` accepted this kind of result. The
    predicate in `lines.py` is loose by design. Step 5 adds one condition to `lanes_from_values`,
    for a number beside a label word (`docs/plans/step-05.md`, shape 7). Whether that is enough
    for this heading is for the step 10 plan. Step 10 parses this report, and the RTT dossier finds a zone's columns
    "from amount-bearing lines only" (section 4, rule 3).
  - A spreadsheet error hides two valued rows, for the owner and the step 9 plan (design section
    15, "Monthly City and School"). On page 1 of the July 2020 School report
    (`collections/monthly-school/2020_07.pdf`), the rows `PAYMENT IN LIEU OF TAXES` and
    `OTHER NON TAX` end in the text `#DIV/0!` in the percent column, and `has_values` is false
    for both. The design's rule reads the last word that is not a mark, and `#DIV/0!` is not a
    value word. No dossier records that text. The Codex review of S2-C at `d3dbb428` found it
    (finding 2 of `.codex-review/step-02-pr-d3dbb428.md`). The S2-E fix round 3 reran it at
    `f82950e`, read-only, with `pdftotext -f 1 -l 1 -layout` piped to a script that builds each
    row with `page_from_text` and calls `group_lines` and `has_values`. It printed
    `has_values=False` for `PAYMENT IN LIEU OF TAXES 4,574,002 - 96,584 350,198 (253,614)
    96,584 350,198 (253,614) (96,584) #DIV/0!` and for `OTHER NON TAX 2,557 - - - - - - - -
    #DIV/0!`. The owner decides what the cell publishes. An idea, not a plan: a spreadsheet
    error text could count as a value word, so the row keeps its values while the cell itself
    lexes as `Unreadable`. A reviewed reading of the same cell can also give a number, since the
    reading `0.0%` gives a reviewed `Amount` of 0.0 (the note "What a reviewed reading can still
    do", in its bullet on a confusable letter).
- **Constructor checks the kit does not make** (November 23, 2026, step 2, S2-B). Design section
  2.1 says that the checks a kit type makes at construction are the ones its block shows, and no
  others. Those checks guard what enters the kit from outside: an adapter's words, pages and
  documents, a record file's ids, and a table module's columns. A relation between two fields
  that one kit function computes belongs to that function and its tests. A constructor that
  checked `Label.squash` or `Amount.printed` would copy the label reader and the lexer into the
  types, and the type modules would import them in a cycle. The blocks state the facts below, and
  no constructor checks them. The verifier's log of fix round 2 and the third Codex review of S2-B
  found them. Each value was built again in a scratch copy of `aec4c6c` on Python 3.12.15, and
  each constructor accepted it.
  - The adapters of step 4 meet the word facts. On an OCR page, `Page` accepts a word with
    `bold=True` and a word with no confidence (the note "What an OCR word carries"). Standards
    sweep B made `WordRef`, `Page`, `Document` and `ReviewedReading` refuse a hash that is not a
    `Sha256`, so they no longer accept the hash `"unknown"`. A subclass of `WordRef` with the
    same four fields as a ref on the page compares unequal to that ref, so `Page` holds both
    words.
  - The record lint meets the record ids, at the step that builds the first record loader
    (`docs/plans/step-05.md`, shape 17). `Dash` accepts an empty `rule_id`, and
    `Unreadable` accepts an empty `accepted_by`.
  - `parse_label` of S2-C and its tests keep the label facts. `Label` accepts a `squash` that is
    not its `norm` without spaces, a `line_no` that is not in `printed`, and a `text` that is not
    drawn from `printed`.
  - `lex_cell` of S2-D, `apply_reading` of S2-E and their tests keep the cell facts. The cell
    constructors accept a direct `Amount` of 65.8 from the text `85.8`, a `ZERO` `Dash` from
    `85.8` and a `NotApplicable` from `85.8`, the digit disagreement of QCASH-Q22. `Amount` also
    accepts `Decimal("NaN")`. The step 2 plan has the number reader of S2-D build a `Decimal`
    from digit text, so it cannot return NaN.
  - `Finding` accepts a `subject` with no colon, where the block gives the form
    `<doc sha8>:<table>:<row key or label>`. Each function that makes a finding builds its
    subject, and no step checks the form.

  One idea is for the owner to decide, and no plan holds it. A direct `Amount` could refuse, at
  construction, a `printed` whose ASCII digits differ from the digits of its `text` less the
  digits of its `marks`. Clause C1b of step 2 says "An `Amount`'s digits are the digits of its
  words, always". The check would make that clause a fact of the type, and not only of the
  lexer's tests. A reviewed `Amount` could not make the same check, because its text may hold a
  confusable letter, such as the `o` of `1o4.o`.
- **What a reviewed reading can still do, for the owner and the plan of the step that builds
  decision 13** (November 23,
  2026, step 2, S2-E fix round, found in the Codex review of `ce55ea9a`. Re-addressed November
  27, 2026, by decision 18 of design section 16). Each case below was
  run in a scratch copy of `f479ede`, and the fix round changed none of them. The owner decided
  the direction of the rule on November 23, 2026 (design section 16, decision 13), and
  confirmed the exact rule of section 16.2 the same day (section 16.3).
  - `apply_reading` alone accepts a reading of another cell that prints the same text on the
    same page (Codex finding 4). On a row of `2918 2918`, a reading whose box holds the first
    cell gives `None` from `reading_for` for the second cell, and `apply_reading` of it to the
    second cell gives a reviewed `Amount` of 291.8 on the second cell's word. A cell holds word
    refs with no boxes, so `apply_reading` cannot see the reading's box. `reading_for` binds a
    reading to its box, so step 5's `assemble` calls it first, with the words of the cut page,
    and gives `apply_reading` only the reading it returns.
  - The reading check compares digits only. So a reading can move a printed decimal point. The
    cell `29.18`, a direct `Amount` of 29.18 in a money column, read as `291.8` gives 291.8. It
    can drop a printed sign, since `(29.1)` read as `29.1` gives 29.1, and add one, since `29.1`
    read as `(29.1)` or `-29.1` gives -29.1. Design section 3.1 allows a reading to place a
    separator and a sign that extraction lost. Whether a reading may change one that the cell
    already prints is the owner's decision. A reading can also join two printed numbers by
    dropping a printed decimal point (Codex review of `2e0f4eca`, finding 2). The cell
    `110,626,142.01 92.31`, a balance and the percentage beside it (VAL-Q15), is `Unreadable`
    with the reason `two_tokens`. The reading `1106261420192.31` gives a reviewed `Amount` of
    that value, and the reading `110626142.01` gives `reading_refused`. A rerun at `f82950e`
    printed `reading '1106261420192.31' -> Amount 1106261420192.31 reviewed` and
    `reading '110626142.01' -> reading_refused`. This case falls under the same decision.
  - An `Unreadable` cell that also holds a small raised footnote digit keeps that digit in its
    text, so a reading must carry it. On a text layer, `2918` then a raised `1` in a one-decimal
    column gives `Unreadable` `2918 1` with the reason `decimals`. The readings `291.8` and
    `2918` give `reading_refused`, and `2918.1` and `291.81` give reviewed amounts, so the cell
    reads only as a number that ends in 1. `Unreadable` has no marks field. That plan
    decides whether the cut stage keeps a raised mark out of an unreadable cell.
  - A glyph of `seen` that is not an ASCII digit and not one of the nine pinned confusables
    counts as nothing, so a reading can skip it (found in the verification lanes of fix round
    2, run in a scratch copy of `64560f3`). For the OCR cell `29l8`, where OCR returned a
    lower-case L for a 1, the reading `29.8` gives a reviewed `Amount` of 29.8, and `291.8` gives
    `reading_refused`. For `¹,234` and `①,234`, the reading `234` gives a reviewed `Amount` of
    234, and `1,234` gives `reading_refused`. The confusable glyphs are a pinned closed list
    (`test_confusable_glyphs_are_pinned`, design section 3.1) with no `l` or `I` for 1, so a
    change is the owner's decision under hard rule 6 of `CLAUDE.md`. An idea, not a plan: a
    stricter rule would refuse a reading when `seen` holds a letter that is not a pinned
    confusable.
  - A confusable letter anywhere in the cell's text supplies a digit, in a word that holds no
    digit and on a text layer as well as on OCR (Codex review of `2e0f4eca`, finding 1). In a
    money column the cell `408,491,218 NET PROFITS TAX` is `Unreadable` with the reason
    `not_a_number`. The reading `408491218` gives `reading_refused`, and the reading
    `4084912180` gives a reviewed `Amount` of 4084912180, because the `O` of `PROFITS` reads as
    0. The cell `TOTAL TAX REVENUE *` read as `0` gives a reviewed `Amount` of 0. A rerun at
    `f82950e` on both sources printed `reading '408491218' -> reading_refused`,
    `reading '4084912180' -> Amount 4084912180 reviewed` and, for `TOTAL TAX REVENUE *`,
    `reading '0' -> Amount 0 reviewed`. The code follows design section 3.1 as written ("D, d,
    O, o, Q and q as 0 ... and every other glyph as nothing"), so this is a question about the
    design's rule and not a defect of `records.py`. Such a cell exists only when the cut puts
    label words into a value cell. VAL probes 35 and 40 (VAL section 3.2.1) are these two texts
    in a money column, and each lexes as `Unreadable not_a_number`. VAL section 3.1 lists them
    as a footnote mark and as an amount fused to a label in the collections reports. Codex
    states that on page 2 of the April 2024 City collections statement
    (`collections/monthly-city/2024_04.pdf`) `TOTAL TAX REVENUE *` is a row label, and that the
    first amount to its right is `4,160,607,459`. That is Codex's statement, not checked here.
    The owner decides the rule. Ideas, not a plan: a confusable letter could count only inside a
    word that also holds a digit, or only on an OCR page, or a reading could be refused when
    `seen` holds a letter that is not a pinned confusable. When that plan writes the loader
    for readings, it should run a tighter rule against the old repository's reviewed readings
    before the owner adopts it. The Codex review of S2-E at `73d428e2` (finding 1) found the same
    rule at work on a cell that is cut correctly and sits on a text layer. Page 1 of the July
    2020 School report (`collections/monthly-school/2020_07.pdf`) prints `#DIV/0!` in the
    percent column of two rows (the note "What the step 2 rules do on real pages", in its bullet
    on a spreadsheet error). In a percent column the one-word cell `#DIV/0!` is `Unreadable` with
    the reason `not_a_number`. The reading `0.0%` gives a reviewed `Amount` of 0.0, because the
    `D` reads as 0 and the token prints one 0. The reading `0` gives `reading_refused`, and a
    null reading is accepted. A run at `73d428e2`, with the cell built by `page_from_text`,
    printed `('Amount', "Decimal('0.0')", 'r1', None)` for `0.0%`, `reading_refused` for `0`
    and `('Unreadable', 'None', None, 'r1')` for the null reading. The word holds the digit 0,
    so the idea of counting a confusable only inside a word with a digit would still take
    `0.0%`. The other two ideas would refuse it, since the page is a text layer and `I` and `V`
    are not pinned confusables. That is read from the rule and not run.
- **The City's feed lists QCMR reports back to 2006, a note for the step 7 plan** (November 24,
  2026, step 3, S3-E). Read in a browser on November 23, 2026, the City's feed
  `https://api.phila.gov/phila/document-finder/v1/151831` has a category titled "Quarterly City
  Managers Report" with 99 documents, back to December 31, 2006 (step 3 plan, fact 4). The
  catalog entry of step 3 starts at September 30, 2021 (`first_period_end`), so the fetch asks
  for none of the older ones. Step 7 indexes the owner's whole reports from FY2008 to FY2021.
- **The City refuses a client without a browser's User-Agent, a note for the step 13 plan**
  (November 24, 2026, step 3, S3-E). On November 23, 2026, `curl` asked for the feed as
  `datadesk/0.1` and as `datadesk/0.1 (+https://github.com/Wissahickon-Analytics/phillyledger)`,
  and both got HTTP 403 from `awselb/2.0` behind CloudFront. A browser got the feed (step 3 plan,
  facts 6 and 11). The owner's answer for a run that is his is the string the old repo sends (answer A,
  `publisher_http.py:199`). The step 3 plan also records that the agents that build this repo do
  not send that string themselves, and that the City's permission is the owner's statement, which
  no session has checked. At step 3 the City's files came through a real browser and the saved
  folder, and no `datadesk` command sent the City a request. The live `Http` adapter waits for
  step 13.
- **The FY2027 Q1 report waits for OCR, a note for the step 7 plan** (November 24, 2026, step 3,
  S3-E). The City's report for September 30, 2026 is saved as `qcmr-2026-09-30.pdf` in
  `/Users/nhand/DataProjects/phillyledger-held/qcmr-city`, with sha
  `640068cb7a8a5d6c621f0ac6a0b2e16df6c290fc1036ea95f2260057be58f365`, 1,072,165 bytes and 92 pages.
  Its cover has no text a program can read (QPOS-Q38), so `confirm_period` returns
  `period_unreadable`, and `plan_fetch` rejects it and neither stores nor indexes it (step 3 plan,
  fact 14). Other pages differ. Under `pdftotext -layout`, page 2 prints only shifted glyph codes,
  and page 10 prints its title lines and amounts that way and its row labels as text. Page 6 prints
  "For the Period Ending September 30, 2026", and page 50 prints a table of performance measures.
  The step 3 planning session read pages 1, 2 and 10 with pdfplumber, and the step 3 cleanup read
  pages 1, 2, 6, 10 and 50 with `pdftotext`. No run has sorted the other 87 pages, so no run says
  which pages need OCR. The owner chose to let it wait until a later step can read its cover
  (answer D). Step 7 adds `datadesk ocr --spend` (design section 15), and Textract calls need the
  owner's go-ahead (hard rule 8 of `CLAUDE.md`). Step 4 ports no font repair, because none of the
  20 archived files prints a font code (`docs/plans/step-04.md`, facts 1 and 2, answer 1). This
  file does: pdfplumber 0.11.10 gives a `(cid:N)` code on 86 of its 92 pages. The old repo's
  `repair_cid_words`, run page by page on November 25, 2026, picks offset 29 on 56 of them and
  leaves no code, the P-1 grid pages 35 and 36 among them. It refuses the other 30, the cover
  among them, which has 5 words and one vocabulary hit where the rule wants three. With 29 added
  to every code the cover reads "FOR THE PERIOD ENDING SEPTEMBER 30, 2026". Page 86, set in
  Calibri, gives no words at that offset (fact 7). So the cover may need a font map and no OCR,
  and one offset for each page is not the rule. The plan of the step that takes this report
  designs the repair, and hard rule 4 applies to it.
- **A loader builds each sha with `Sha256`, a note for the plan of the step that builds the TOML
  loaders** (November 25, 2026, standards sweep B). Standards sweep B gave a file's sha the type
  `Sha256`, whose constructor raises `ValueError` for anything but 64 lowercase hex characters,
  and `WordRef`, `Page`, `Document` and `ReviewedReading` refuse a sha that is not one. The
  record files that `load_records` reads (design section 3.2) cite shas as text, so a loader
  builds each with `Sha256` and turns its `ValueError` into a finding, as `gather_repo` turns one
  from `parse_index` into `index_unreadable`. The `PdfReader` adapter of step 4 does not build
  a hash. `parse` hands it the job's doc sha, already a `Sha256` (design sections 4 and 4.4).
  Step 4 turns text into a sha in two places, the `<sha>` word of `datadesk fixture <sha>
  <pages>` and `decode_document` in `core/codec.py`. Each builds it with `Sha256`, since the
  kit's constructors refuse plain text. This note replaces "The kit checks a hash for presence
  only", on which sweep B acted.
- **An empty lane for a caption printed over no values, a note for the step 8 plan** (November
  27, 2026, S5-B). Step 2 of `bind_columns` in design section 3.1 adds an empty lane for a
  required caption that a page prints over no values (QCASH-Q35). S5-B left it out, since no
  P-1 page prints the case and where the lane goes needs a real page. Until it is built, lanes
  meet, so such a column can take the next lane's values with no finding, as a required
  `BUDGET ESTIMATE` printed over no value takes the `200` under `REVISED` in Codex's probe 3 of
  pull request 55. The plan of the step that parses the first page that prints it,
  most likely the cash pages of step 8, builds it on a word fixture of that page.
- **The archive prints no font code in the cash pages, a note for the step 8 plan** (November
  25, 2026, the step 4 plan). QCASH-Q14 and VAL-Q05 describe `E(cid:121)PENSES` in the cash pages
  of FY2023 Q1 and Q2, and design section 3.2 has `split_grids` match `(cid:N)` in that caption.
  They were read from the old repo's cut copies. No page of the 20 archived files, FY2022 Q1 to
  FY2026 Q4, gives a word that holds `(cid:` (`docs/plans/step-04.md`, facts 1 and 2). Step 8
  reads the archived cash pages before it keeps that branch. The OCR reading `ANO` in the same
  quirk is another matter.
- **The adapter does not turn sideways text, a note for the step that first meets it** (November
  25, 2026, the step 4 plan). The old backend finds a page whose glyphs mostly run sideways and
  turns its words and boxes upright (`dominant_sideways_turn` in old `pdfplumber_backend.py`,
  line 40). Step 4 does not port it, because the 20 P-1 grid pages have rotation 90 and read
  upright through pdfplumber (`docs/plans/step-04.md`, fact 3 and shape 4). The plan of the first
  step whose pages need the turn ports it and adds it to the tool string.
- **Word boxes and `render` use other frames off the origin, a note for the plan of the first
  step that renders or runs OCR on a page outside the 20 grid pages** (November 27, 2026, the
  step 4 cleanup, from pull requests 49 and 51). When a page's media box is off the origin or its
  crop box is smaller, its word boxes are in another frame than `render`. On page 39 of
  `qcmr-2022-03-31.pdf`, the box of word 530, `62`, holds only white pixels in the reader's 72 dpi
  render, and Codex counted 51 such pages across the 20 reports. A `/CropBox [50 50 562 742]`
  page reads as 612 by 792 and renders as 512 by 692. On page 39 of `qcmr-2021-09-30.pdf`, bbox
  `(-8.39, -8.39, 783.6, 603.6)`, `crops` cuts the band of another row. The 20 grid pages have
  both boxes at the origin.
- **What step 5 leaves for the step 6 plan** (November 27, 2026, the step 5 plan). Fact, shape
  and answer numbers are those of `docs/plans/step-05.md`.
  - Two rows that shrink as new rows first print, at `2025-09-30` (S5-E, from the Fable read
    of pull request 59). `Managing Director's Office` prints 634 positions as its month-end
    actual at `2025-06-30` and 493 at `2025-09-30`, and 716 then 558 adopted. Its prior-year
    total is 568 at `2025-06-30` and 634 at `2025-09-30`.
    In the same edition `Office of Public Safety` (108 actual, 161
    adopted) and `Citizens Police Oversight Commission` (16 and 30) first print, each with a
    prior-year total of 0. `Mayor's Office-Comm. Empowerment & Opp.` goes from 86 to 61 actual
    and from 109 to 80 adopted, as `Mayor's Office-Neighborhood Comm. Act. Ctrs.` first prints
    with 28 and 38 and a prior-year total of 0. That is the pattern of `Commerce` in FY2024, but
    no grid or commentary page of the 20 editions prints a note on it, and the counts do not
    net. The owner was asked about
    `Commerce` alone (decision 21). Whether either row is an entity seam is his call.
- **What the release rows of step 6 leave for later steps** (November 30, 2026, S6-E).
  - The inputs of `bound_by`, for the step 7 plan. `to_release_rows` writes `caption` for every
    cell, since no HEADER_ILLEGIBLE note and no `TablePages` record exists for FY2022 to FY2026.
    `Column.caption` holds the caption of a table's first page alone, so it cannot tell a page
    bound by position from one bound by caption. Step 7 has the first note and record, and
    passes `to_release_rows` what each page was bound by.
  - A cell that is not an `Amount`, for the plans of steps 7 and 9. `to_release_rows` raises
    `ValueError` for one to publish, since every P-1 cell is an `Amount`. The step that first
    publishes a dash, a not-applicable mark, a blank or an accepted `Unreadable` gives its row a
    shape: `value` None, `printed`, `mark_meaning`, and a `box` for a cell with no words.
    `proof_of` gives such a cell no proof.
  - What a withheld record covers, for the plan of the first dataset with two tables or two
    table instances. A record names rows, columns and editions and no table, so it withholds the
    cell in each table of the dataset that has the row and the column.
  - Two editions with one period end, for the step 11 plan. `select_canonical` reads an
    edition's period end from its `edition_id` and raises `ValueError` for two rows of one subject
    and window whose editions end on one day, such as two stages of one period.
  - The year of a `month` window's `value_year` is undecided, for the plan of the step that first
    publishes a `month` column.
- **What the release plan of step 6 leaves for later steps** (December 1, 2026, S6-H).
  - The notes of a scope, for the step 7 plan. `plan_release` builds each table's scope with
    `scope_for` and no notes, since none exists yet. A CUTOFF note moves `actual_through`
    (QCASH-Q41), so the step that first has one passes the notes to `plan_release`.
  - The carry-forward and `Withdrawal`, for the step 13 plan. `plan_release` keeps the previous
    rows of every edition it does not release, whether its gate failed or `checked` lacks it, less
    the cells its dataset withholds. A `Withdrawal` (design section 18.3) is the one way to remove
    the rest. The `registry` dataset of design section 7.2 waits for step 13 too.
  - A kept edition's check results, for the step 13 plan. A release's checks file holds the
    results of the editions that release writes, and `PreviousRelease` holds no checks file, so a
    kept edition's results are in the release that last wrote its rows and in no later one.
  - The order of release ids, for the step 13 plan. `plan_release` blocks a release whose id is
    the previous release's, and not one whose id is older. Text order is not the order of ids,
    since "2026.12.01.10" sorts before "2026.12.01.2".
- **What step 5 leaves for the step 7 plan** (November 27, 2026, the step 5 plan).
  - A group caption binds by the band between two drawn rules (shape 4). A scanned page has no
    rule, so a column with a `group` cannot bind there. Step 7 reads the scans and decides what
    bounds a group on them.
  - In seven text-layer editions, a digit that leads a row, as in `5 First Judicial District`,
    is half of a sideways page number in the left margin (fact 9). QPOS-Q10 lists leading
    numbers in older editions, such as `24 First Judicial District`, and leaves their origin
    open. Step 7 checks whether they are the same thing.
  - The P-1 captions of step 5 are written as FY2022 to FY2026 print them (shape 5). Older
    editions may print other forms.
  - The positions row schema and the registry hold FY2022 to FY2026 alone (S5-D). A row that
    some of those 20 editions do not print has periods that start at FY2022 Q1 or later, so an
    older edition has no row for Streets, Commerce, Aviation, City Representative, the Office of
    Arts and Culture or the Office of Children and Families. QPOS section 3 gives the
    Streets eras (QPOS-Q12) and the City Rep. / Commerce row (QPOS-Q13). `Fleet Management` is
    an alias of one FY2022 file and no name, and the alias years of `Streets` and `Commerce`
    start at FY2022. Step 7 widens each with its paired fixtures.
  - Two `TablePages` records of one file and table (S5-E). `declared_run` raises `ValueError`
    for them, since the file prints the table on one run of pages, so the records loader of
    step 7 refuses such a pair as a finding before `parse` runs.
  - A HEADER_ILLEGIBLE note joins the used set of `parse` when it names a page of its file,
    whether or not that page is in the table's run (S5-E). So a note on a wrong page is never
    `unused_record`. Step 7 decides whether `parse` counts only the pages it cut.
  - The confidence floor of `assemble` reads only a cell that lexes as an `Amount`, since a
    reading cannot apply to a `Dash` or a `NotApplicable` (S5-C). So an OCR dash or N/A under
    the floor publishes as it lexes, and a ZERO dash publishes 0. The first OCR pages show
    whether a low-confidence dash hides a digit.
- **Two spellings that the registry lint must read with the row periods, a note for the step
  13 plan** (November 28, 2026, S5-D). Rule 1 of `lint_registry` in design section 7.2 blocks a
  label that two entities claim in one table and period. In Table P-1, `Streets` is the name of
  `phl_dept_streets` in every year and an alias of `phl_group_streets_sanitation` in FY2022 to
  FY2025, and `Commerce` is the same for `phl_dept_commerce` and `phl_group_commerce_aviation`
  in FY2022 and FY2023. No edition's schema holds both rows of a pair, so the lint reads the
  rows' periods before it calls the label claimed twice.
- **A table line's label in one file, a note for the step 9 plan** (November 28, 2026, the S5-D
  fix round). MSCH-Q23: June 2020 prints the School PILOT row as `MISCELLANEOUS NON TAX
  REVENUES`. `docs/evidence/coverage.tsv`, line 205, has the PILOT `RowDef` carry that label
  bound to the file's sha, and design section 6.1 named a `label_editions` field of the rows file
  for it. Step 5 built no such field, so `load_row_schema` refuses it and section 6.1 names
  `periods` and `absent_editions` alone. The step 9 plan gives the field its shape and its test,
  in design sections 3.2 and 6.1.
- **The catalog rule on `Quantity`, a note for the plan of the step that builds the last
  table** (November 27, 2026, the step 5 plan). Design section 11.2 has the catalog test require
  that every `Quantity` member is used by at least one table. With one table it cannot hold, so
  step 5 leaves it out (`docs/plans/step-05.md`, shape 19).
- **A City column's caption regex starts at the first line of its caption, a note for the step
  9 plan** (November 28, 2026, S5-C, finding 1 of `.codex-review/step-05-fix-15096a0d.md`).
  `Binding.captions` reads a column's lane words from the first header line that its caption
  regex matches (design section 2.1). On page 1 of the May 2015 City report
  (`../gov-budget-data/data/phila/collections/monthly-city/2015_05.pdf`), the first lane prints
  `JULY, 2013`, `TO`, `JUNE, 2014` and `FINAL` on four header lines. Bound over the page's first
  eight lines at `15096a0`, the regex `FINAL` gives `prior_year_final` the caption `FINAL`, and
  `JULY.*FINAL` gives `JULY, 2013 TO JUNE, 2014 FINAL`. Section 5.3 now gives `JULY.*FINAL`. On
  page 1 of the January 2015 report (`2015_01.pdf`), `JULY,` and `JUNE,` print left of the first
  value lane, so `bind_columns` refuses `JULY.*FINAL` with `lane_unclaimed`, where `FINAL` reads
  `FINAL` (finding 1 of `.codex-review/step-05-fix-3413bbda.md`). The step 9 plan writes each
  City column's regex to match on the first printed line of its caption, and checks the
  captions on its word fixtures.
- **The catalog rule on a row override's row, a note for the step 8 plan** (November 28, 2026,
  S5-F). Design section 11.2 has the catalog test require that every `RowMeasure` names a
  declared row and column. `catalog_problems` in `tests/test_table_catalog.py` reads the
  `MeasureSet` alone, so it checks the column and that two overrides of one column disagree on a
  key part, and not that a row of the table's schema or grammar carries an override's `match`.
  P-1 has no override. The first ones are those of O-3 on `metric=positions` and of the cash
  lifecycle rows (design section 2.2), so the step 8 plan gives the rule the row keys it reads.
- **How the kit finds columns does not hold on City and School pages, a note for the step 9
  plan** (November 28, 2026, from the interrogation of that day; pull request 55 holds its
  history). `lanes_from_values` builds the lanes from the right edges of the value cells. It was
  run over the old repo's copies of the reports, with the kit's reader and no table module, the
  body taken from the first full row to the last. A page counts as right when it gets the printed
  number of lanes and every full row is cut one value to a cell. That holds on 135 of 606 monthly
  City pages and 44 of 161 monthly School pages. On the rest the lane count is another one, so
  the cut stops. On none of the 767 pages does it give the printed lane count with a wrong cell.
  Two causes were shown. A centered dash placeholder ends several points left of its column's
  right edge and seeds a lane of its own (City `2014_07.pdf` page 1, School `2016_12.pdf` page
  1). A `$` word between the amounts ends the run of value words, so only the rightmost columns
  seed lanes (realty transfer `2013_03.pdf` page 1 and `2020_06.pdf` page 2).

  Three other ways were tried on the same pages. Page-wide whitespace gaps of 8 points over the
  amount lines, the old repo's rule (`tables/column_detection.py`), cut the 40 P-1 grids as the
  kit does and are right on 545 of 606 City pages and 116 of 161 School pages. On 6 City pages
  they put a dash placeholder in the neighbouring cell with no finding (`2021_08.pdf` page 3, row
  `INTEREST INCOME`), and on School `2018_01.pdf` page 1 they merge two columns that stand 4.75
  points apart, so the cut stops. Lanes from the captions miscut every P-1 grid in three of four
  variants while `bind_columns` reports no finding, and 69 of 606 City pages print rows under no
  caption. No City or School table page has a vertical rule.

  Split amounts are real. School `2016_11.pdf` page 1 prints `6 4,725,923` as two words, and
  seven School files (`2016_04`, `2016_10`, `2016_11`, `2017_02`, `2017_05`, `2018_04`,
  `2018_05`) print 81 broken amounts such as `650,4 94,000`. None of the 143 monthly City files
  prints one through the kit's reader. The kit stops on the split page. Rule R2, which split
  close numbers only where other rows showed an edge, was built and taken off on the owner's
  word. It read one built page two ways, 100 million apart, on a shift of one point, and it put
  two printed columns of School `2015_04.pdf` page 1 in one cell. The built page of VAL row 36,
  `1 37,332,523` with a blank Budget, which the kit cuts into Budget 1 and Actual 37,332,523 with
  no finding, stays a follow-up of pull request 55 for this step.

  The step 9 plan settles how lanes and cells are found for City and School on word fixtures of
  real pages, before a table module is written. The files named here are the old repo's copies
  under `../gov-budget-data/data/phila/collections/`, and some are cut from the publisher's
  files, so the plan probes the archived bytes first.
- **The cross-edition checks, a note for the step 8 plan** (November 28, 2026, from the hub's
  arithmetic pass over the 20 parsed P-1 tables at `6848f2e`; pull request 59 holds the run.
  Updated November 30, 2026, S6-D). The owner moved the cross-edition checks of
  `core/checks/series.py` to step 8, with the first cross-table check (decision 24). A `CellSel`
  names a table, a row and a column and no file, so the kit's closed check types change for a
  check that compares two editions, with their pin test and the design (hard rule 6). The first
  such check on P-1 reports 16 known differences (`docs/plans/step-06.md`, fact 6). The four
  FY2023 editions (`2022-09-30`, `2022-12-31`, `2023-03-31` and `2023-06-30`) print the prior
  year of `Managing Director's Office`, the FY2022 year-end actual, as 324 General and 439 Total.
  The `2022-06-30` edition prints its month-end actual as 311 General and 426 Total. `TOTAL ALL
  FUNDS` carries the same 13: 21,055 against 21,042 General, and 26,432 against 26,419 Total. The
  numbers were recounted from the word fixtures. On the other 2,690 of the 2,706 cells compared,
  the prior-year block of an edition equals the month-end actual block of the June edition before
  it. 44 rows had no row of the same key in that June edition and were not compared. Both June
  2022 values publish, each canonical in its own window (`docs/plans/step-06.md`, shape 10), and
  the check is WARN (section 8.1), so it reports them and blocks no edition.
- **The acknowledgment loader, a note for the step 7 plan** (November 30, 2026, S6-D). Design
  section 8.4 keeps one file of acknowledgments for each edition at
  `datadesk/data/acks/<dataset>/<edition id>.toml`, and an edition id holds colons, as
  `qcmr:2008-12-31:none` does. Windows refuses a colon in a file name, so the loader's plan
  names the files in a form with no colon, such as the fixture stem
  `qcmr_2008_12_31` that `_fixture_stem` in `shell/cli.py` writes. The loader and `load_records`
  are built at step 7 with the first record, and `check_all` matches against no acknowledgment
  until then. `RepoSnapshot` gains the records, and `parse_context` and `check_all` both read the
  readings of a file from them, since `verify_cell_provenance` applies the reading that a cell
  names and a reading the records lack is a `provenance_mismatch`.
- **`verify_cell_provenance` applies no dash rule and no confidence floor, a note for the plans
  of steps 7 and 9** (November 30, 2026, S6-D). It lexes a cell's words and applies the reading
  the cell names, and `assemble` also gives a dash the meaning of the `DashRule` that covers it
  and makes an OCR `Amount` with a word under the floor `Unreadable`. So a cell that a dash rule
  or the floor changed is a `provenance_mismatch`. No P-1 cell of FY2022 to FY2026 is either.
  Step 7 reads the first OCR pages and step 9 has the first dash rule (August 2026), and each
  extends the function before its first such cell, with its signature in design section 3.2
  (68-16, pull request 68).
- **The step 5 follow-ups that belong to a later step, for the plans of steps 6, 7, 8, 9, 10
  and 13** (November 28, 2026, the step 5 cleanup). 31 of the 58 items kept in
  `docs/followups.md`, under "Follow-ups after step 5", name a later step's plan. Each step's
  Plan run reads its own there, by id:
  - step 6: F064, F069 and F084;
  - step 7: F007, F027, F028, F029, F038, F039, F055, F065, F066, F074, F075, F076 and F078;
  - step 8: F031, F049, F080, F081 and F082;
  - step 9: F015, F022, F025, F026 and F042;
  - step 10: F019 and F030;
  - step 13: F051, F054 and F057.
- **What an acknowledgment record must hold for the gate, a note for the step 7 plan**
  (November 30, 2026, S6-C). The example record of design section 8.4 has no `operands`, and
  `match_acknowledgments` compares them. An expectation with no operands mismatches the failure
  its key names, since a failure always has its total. So the loader reads each operand as section 8.4
  writes it: the `str` of the row key, the column, and the printed `Decimal` in fixed point or the
  `CellKind` value, with the total first and the parts sorted. A record whose parts are in
  another order mismatches. The loader can sort them or refuse them, and `propose_rekey` writes
  them from the failure. Two failures in scope with one key raise `ValueError`, and follow-up 3
  of pull request 65 gives a report two results of one key when two check sets share a table
  name. The step that first declares a check set for each table instance settles that first.
- **The public address of the release bucket, a note for the step 13 plan** (December 2, 2026,
  the step 6 cleanup, 73-25). Release `2026.12.02` is in the private release bucket. Decision 22
  and design section 4.5 leave its public address to step 13, with the reader.
- **The step 6 follow-ups for the step 7 plan** (December 2, 2026, the step 6 cleanup). The owner
  kept each as a note for this plan. An id such as 68-2 is follow-up 2 of pull request 68.
  - A printed number read as blank passes the gate, since provenance reads only the cells that have
    words, and coverage blocks only when every result of a check lacks an operand. This note is
    first because step 7 reads scans, where a missed number is real. Codex's review of the cleanup
    plan ran it, and the cleanup ran it again at its head with the same counts. With Finance's
    `actual_total` of `2026-06-30`, printed as 133 on page 33, made blank, the gate passed with 288
    results that pass and 3 that lack an operand. The planner then stops with `ValueError`, since
    `to_release_rows` raises for a cell to publish that is not an `Amount` (design section 3.2). A
    key that one side alone holds, in an edition both releases hold, is `key_changed`, which blocks
    until the diff is accepted. So nothing publishes without the number today, but the gate does not
    say so, and the stop is an exception and not a finding. Release `2026.12.02` is not affected,
    since every one of its 5,476 results passed. The FY2010 editions print twelve cells that are
    truly blank (`QPOS.md`, line 215), so the plan must tell the two apart. The fix changes what a
    gate blocks (68-2, pull request 68).
  - `FailureKey` orders by its fields, and its `row` and `column` may be None, so sorting a key with
    a None row against one with a `RowKey` raises `TypeError`. The engine never makes a None row,
    and keys that a loader reads from records could hold one (65-9, pull request 65).
  - An operand of an `ExpectedFailure` names its row, column and value and no table, and the parts
    are sorted, so a swap of two values between tables at one row and column keeps a cover. A
    matcher that compares only the sorted values still passes
    `test_operands_that_change_by_amounts_that_cancel_reopen_the_failure`, and the comment in design
    section 2.1 that a changed operand reopens the failure is false for the swap across tables. On
    November 30, 2026 the owner chose to keep it a follow-up. Step 7 writes the first records and
    their operand form, and can name the table there (67-1, pull request 67).
  - A finding's scope matches by the eight characters of sha that open its subject, so two documents
    whose shas share them block each other's gates. The 20 positions fixtures have 20 distinct
    prefixes (67-3, pull request 67).
  - `Acknowledgment` accepts an empty id, and the failure it covers then writes `""` as its
    acknowledgment in the checks file, as an open failure does (67-5, pull request 67).
  - No test shows that `render_text` leaves a covered WARN failure out. With only the double-covered
    failures settled, every test outside `tests/test_gates.py` still passes (67-10, pull request
    67).
  - `AckKind` is a closed list that no test pins, and design section 11.4 leaves it out of
    `test_closed_lists_are_pinned`. Step 7's TOML records name its values (67-11, pull request 67).
  - An operand that is a dash a rule reads as zero is written `"0"`, since the engine gives it the
    value 0. Neither the `ExpectedFailure` docstring nor the note "What an acknowledgment record
    must hold for the gate" says so, so a record that writes `"dash"` for that cell would mismatch
    (67-12, pull request 67).
  - `apply_reading` holds a reviewed reading to the cell's file, page and text, and never to its box
    or its word source, so a reading made for another box or another source layer can authorize a
    value. Step 6 passes no reading, so this waits for step 7's records (68-4, pull request 68).
  - No test reaches four paths of `core/release/provenance.py`: a reading that does not apply,
    `accepted_by`, a `Dash`, `NotApplicable` or `Text` cell with words, and the naming of a cell
    that is not an `Amount`. C5 stands on `Amount` cells, and step 7 brings the readings, dashes and
    scans that reach them (68-13, pull request 68).
  - `proof_of` matches a covered failure by its key alone, so a gate built from another report gives
    `acknowledged` to a failure whose residual changed. Step 6 matches no acknowledgment, and step 7
    writes the first (69-3, pull request 69).
  - A withheld record that covers every kept row of an edition puts those keys in the diff's
    `removed`, which never blocks, where the deviation says a dropped kept row needs acceptance. A
    record over all 630 rows of `2026-06-30`, with that edition not checked, gave a plan with 630
    removed and no finding (72-4, pull request 72).
  - A carried edition is listed as blocked only while it is in `checked`. `2026-06-30`, blocked in
    one run, was listed with its 630 kept rows, and the next run without it kept the 630 rows and
    listed no blocked edition (72-5, pull request 72).
  - `shell/cli.py` holds 436 lines against an estimate of 246, counted as design section 12 counts.
    Each of the five commands repeats the settings load and the `except` clauses that print through
    `hide_keys`, and one runner for them would cut most of the difference. `fetch`, `fixture` and
    `crops` still inline the `gather_repo` match that `_snapshot` holds. Step 7 adds a command to
    this file (73-1, pull request 73).
  - `extract_words` reads each PDF with `store.get` outside `retried`, so one transient archive read
    stops `check` and a release plan, where design section 9 tries an effect three times (73-10,
    pull request 73).
  - `fixture` and `crops` do not catch `IntegrityError`, so wrong bytes under a PDF key print a
    traceback, through `hide_keys`, where design section 9 gives a message (73-14, pull request 73).
  - `release --publish` plans again and publishes that plan in one run, so nothing holds the
    published bytes to the plan the owner read. `--accept-diff` holds the diff's sha, which covers
    keys, values and entities and no label or period (`diff.py`, lines 178 to 188), so the data
    files' printed shas are the one way to compare the two runs, by eye (73-20, pull request 73).
  - A blocked plan prints a value of the previous release as Parquet reads it and the new value
    plain, as `125.000000 entity phl_dept_other -> 125 entity ...`, since `_state` in
    `shell/report.py` uses `format(value, "f")` (73-21, pull request 73).
- **The step 6 follow-ups for the step 8 plan** (December 2, 2026, the step 6 cleanup). The owner
  kept each as a note for this plan. An id such as 68-2 is follow-up 2 of pull request 68.
  - The catalog's operand rule reads `MeasureSet.columns` alone and ignores row overrides. P-1 has
    none. F080 tracks the related catalog gap for step 8 (64-2, pull request 64).
  - A `CellsEqual` may share an id with any other relation, so a `FailureKey` can collide when the
    two name one total cell. A `CellsEqual` with the id `fund_split_actual` on Finance's
    `actual_total`, added to P-1's checks, gave two results with one key (64-7, pull request 64).
  - The catalog's operand rule compares a check's operands with `Derived.of`, and never its relation
    with `Derived.how`. A `RowDifference` whose result is a `Derived(How.RATIO, ...)` with the same
    operands passes (64-8, pull request 64).
  - Coverage matches a result to a check by id and table alone (`_answers` in `coverage.py`), so a
    passing `CellsEqual` with the id of a row check hides that check's `check_all_missing`. With
    P-1's `over_under` blanked, a `CellsEqual` named `variance` removed the one coverage finding
    (65-2, pull request 65).
  - Two check sets with one table name each run on both instance tables, so per-fund declarations
    give each fund's row two results with one key. Two copies of P-1's set over two fund instances
    gave 1,164 results over 582 keys (65-3, pull request 65).
  - A `CellsEqual` whose left and right name one cell passes, with the total as its own part, and
    gives no finding (65-5, pull request 65).
  - Two `CellsEqual` checks with one id and one first left cell share a `FailureKey`, and the gate
    then raises `ValueError` ("two failures in scope share a key"). This ties to 64-7. Design
    section 8.4 step 1 says the engine gives each instance its own key (67-7, pull request 67).
  - Mutants survive that no Table P-1 input tells apart, in `rows.py`, `vintage.py` and `proof.py`:
    a dropped `quantity`, a constant derived window, `how` and dims, a group key without its table,
    `value_year` on windows P-1 lacks, and an open `MISSING_TOTAL`. Pull request 69 counted nine.
    Rebuilt at the cleanup's head, seven of these pass every test outside `tests/test_gates.py`
    (69-12, pull request 69).
- **The step 6 follow-ups for the step 13 plan** (December 2, 2026, the step 6 cleanup). The owner
  kept each as a note for this plan. An id such as 68-2 is follow-up 2 of pull request 68.
  - A truncated CSV loses rows with no error. `decode_csv` of two rows cut after the last comma
    gives one row, and cut after the first data row's last comma gives none. `load_previous_release`
    reads the Parquet file, so it does not meet this (70-2, pull request 70).
  - No test holds the decoders to the field types. The tests compare with `==`, and a `StrEnum`
    equals its text, so a decoder that reads any one of `version`, `window`, `row_kind`,
    `entity_status`, `reading`, `word_source`, `proof` or `bound_by` as plain text passes every test
    outside `tests/test_gates.py` (70-7, pull request 70).
  - `VocabularyProblem.vocabulary` is a bare `str` for a closed list of six, where `CLAUDE.md`
    (Code) asks for a `StrEnum` (70-8, pull request 70).
  - `parse_manifest` reports a repeated key without its place, as `an object gives a key twice:
    ['format', 'path', 'role', 'sha256', 'size', 'size']`, where design section 3.3 says "ValueError
    naming where" (70-10, pull request 70).
  - `encode.py` imports from `phillyledger.manifest`, so Python runs `phillyledger/__init__.py`
    first. That file is one docstring today, and design section 12.2 gives it "public re-exports",
    which live in `api.py`, the reader's shell. Once it re-exports them, `datadesk.core` loads the
    reader's shell at import, and no import contract sees it. With that import added, all 10
    contracts are kept (70-15, pull request 70).
- **Codex's review of the design after step 6, a note for the step 7 plan** (December 3, 2026,
  the derived-period fix). A finding number is one of `docs/reviews/codex-2026-12-03.md`.
  - Finding 2. A check set that names no table gives no result, and every gate passes. With
    P-1's six checks declared against `qcmr_position` and Aviation's FY2026 Q4 actual total
    changed from 845 to 846, the plan of the 20 tables gave 20 passing gates and 0 results.
    `check_coverage` looks for an unevaluated check only among the tables a check set matches.
  - Finding 3. An indexed edition that is never parsed is neither released nor listed as
    withheld. With the last parsed document dropped, `plan_release` gave `20 indexed, 19
    checked, 19 passed, 11074 rows, withheld editions ()`. It is related to 72-5.
  - Finding 4. A grid's own `PERIOD ENDING` line and fiscal-year heading are never checked.
    With FY2026 Q4 page 34 printing `JUNE 30, 2025`, or `FISCAL YEAR 2027` as its current
    heading, the gate, labeled-cell and published hash tests passed. It is related to F079.
  - `test_a_month_end_row_ends_on_the_day_its_page_prints` holds the four MONTH END ACTUAL
    columns to the day each page prints, over the 20 fixtures. It is a test and no check of the
    gate, so finding 4 stays open.
  - The older editions of `p1_ten_columns` take the variance's period from the same declaration,
    `dated_by="actual_total"` (decision 27).
- **The short forms of the rows file, a note for the step 7 plan** (December 3, 2026, the first
  pull request of `docs/plans/rows-short-forms.md`).
  - Each short form gives the long form's value before `schema_for` runs, so a seam that the long
    form can say, the short form can say. The plan's section "What step 7's seams need" goes
    through the seams of QPOS-Q12 to QPOS-Q14: Streets in two spans keeps `periods`, a group
    row keeps its key and takes `since` and `until`, and a department that starts or ends inside
    the range takes `since` or `until`.
  - `tests/golden/qcmr_positions_rows_at_9c9b203.toml` is the rows file before the short forms,
    and `test_the_short_rows_file_equals_the_long_file_it_replaces` holds the two to one value.
    The first change to the rows file after the short-forms stack, such as step 7's wider
    periods, deletes the copy and that test, whose work is then done.
    `test_no_row_writes_out_what_a_short_form_says` and the loader tests stay.
  - A row with a `parent` and no `within` sits within its parent, so a row that does not sit
    within its parent can no longer be written. The kit closes a row's blocks at its `within`
    or else its `parent` either way (`checkedtables/rows.py`, line 329). What differs is line
    396: with no `within` a row is a candidate anywhere, and with one only inside the open
    block. If a P-1 edition of FY2008 to FY2021 prints Civilian or Uniform outside its
    department's block, the step 7 plan adds a way to say so.
  - Design section 3.2 lists `load_records` in `core/records.py` as a pure loader of TOML text.
    The owner chose pydantic for the three TOML loaders of `datadesk`, those of the rows, the
    registry and the catalog, and the rows loader reads in `datadesk.shell.loaders`. The step 7
    plan says where `load_records` lives and what reads its TOML.
- **Two cash balances of one edition share a subject, a note for the step 8 plan** (December 3,
  2026, the derived-period fix, finding 9 of `docs/reviews/codex-2026-12-03.md`). In the
  prototype's cash meanings, July's opening balance and the annual opening balance are one
  subject, and so are June's closing balance and the annual closing balance
  (`docs/prototype/vocab/tables.py`, lines 238 to 242). `select_canonical` groups each pair and
  raises `ValueError: two rows of one subject are of editions that end on one day:
  qcmr:2024-09-30:none`. Both are printed cells of one edition, so step 8 needs a canonical rule
  that keeps both.
- **The periods of the collections' derived columns, a note for the step 9 plan** (December 3,
  2026, the derived-period fix). The prototype declares three kinds in `collections_city` and
  `collections_school`, over both eras (`docs/plans/derived-period.md`, "The rule").
  - `remaining` (4), "Necessary to Meet Budget Estimates", is the budget less the fiscal year to
    date of its year. That it names `fytd` is the planning hub's reading of decision 27, which
    the step's plan confirms on the page. A fiscal year and a fiscal year to date that both end
    on June 30 are two periods, so it names its operand in every era.
  - `pct` (4), "Pct. of Budget Collected", is a percent of budget.
  - `increase` (4) and `month_increase` (2) are changes across periods.
  - Asked "The other columns of two periods (71 in later tables, none built): date a change at
    its later period, and a percent of budget by its actual. This is what the old rule already
    gave for 65 of them.", in one message that also held a proposed `CLAUDE.md` sentence and a
    call on the manifest, the owner answered "Go on all three" on December 3, 2026 (decision
    28). That this dates a change at its later period
    and a percent of budget by its actual is the planning hub's reading and not his words.
- **What is left of finding 10, a note for the plans of steps 10 and 12** (December 3, 2026,
  the derived-period fix). Finding 10 of `docs/reviews/codex-2026-12-03.md`: seven
  declarations of the prototype gave no release row, since the writer refused a column derived
  from a derived column. The writer no longer refuses one, since `dated_as` follows a derived
  operand to a stated column.
  - The six changes between two years' shares of `wage_residency_summary` (step 10) each name an
    operand. `ending_net_available` of `supp_capital_activity` (step 12) needs none, since its
    operands all cover one fiscal year.
  - The changes across periods of the tax families (44) and `supp_revenues` `increase` (1) name
    an operand too (`docs/plans/derived-period.md`, "The rule").
  - Asked "The other columns of two periods (71 in later tables, none built): date a change at
    its later period, and a percent of budget by its actual. This is what the old rule already
    gave for 65 of them.", in one message that also held a proposed `CLAUDE.md` sentence and a
    call on the manifest, the owner answered "Go on all three" on December 3, 2026 (decision
    28). That this dates a change at its later period
    and a percent of budget by its actual is the planning hub's reading and not his words.
- **Budget in Brief's changes across periods, a note for the step 11 plan** (December 3, 2026,
  the derived-period fix). The prototype declares nine changes across periods in Budget in
  Brief: `bib_history` `budget_increase` (3), `estimate_increase` in the era `five` and
  `prior_increase`, and `increase` and `percent` of `bib_fund_summary` and
  `bib_revenue_schedule` (4) (`docs/plans/derived-period.md`, "The rule").
  - `prior_increase` of the seven-column books is a budget less an actual of two years. The
    FY2027 books print the FY2026 adopted obligations less the FY2025 actual obligations
    (`docs/evidence/dossiers/BIB.md`, the seven-column era), and the prototype's sample scope
    puts it a year earlier. The Plan session of the fix read it as a change, outside decision
    27.
  - Asked "The other columns of two periods (71 in later tables, none built): date a change at
    its later period, and a percent of budget by its actual. This is what the old rule already
    gave for 65 of them.", in one message that also held a proposed `CLAUDE.md` sentence and a
    call on the manifest, the owner answered "Go on all three" on December 3, 2026 (decision
    28). That this dates a change at its later period
    and a percent of budget by its actual is the planning hub's reading and not his words.
- **Codex's review of the design after step 6, a note for the step 13 plan** (December 3, 2026,
  the derived-period fix). A finding number is one of `docs/reviews/codex-2026-12-03.md`.
  - Finding 6. The executor puts the manifest first among the files it writes, so an
    interrupted upload leaves a release id whose folder holds a manifest and no data files. In
    the fake store, with three failed tries on the new checks Parquet, the new id held exactly
    `SHA256SUMS` and `manifest.json`, and `latest.json` still named the earlier release. Design
    section 9 says the pointer is written last "so nothing is half committed".
  - Finding 11. Sections 3.2 and 4.1 disagree on whether `watch` downloads a PDF. Section 3.2
    says the executor downloads and hashes the URLs due for a recheck, and section 4.1 says
    "`watch` downloads no PDF". Step 13's plan settles which operation reads the bytes, when a recheck
    is recorded and how the new sha reaches the pull request.
  - Finding 12. The reader sketch of section 4 parses a release's manifest with no check of a
    pinned sha, then trusts the shas of the files it names. The reader needs to check the
    manifest's bytes against a pin, and its read path needs the vocabulary check.
  - Finding 13. `ArticleFigure.cells` names a cell by dataset, edition, row and column, where a
    release key also has the table and its instance, so two rows that differ by fund give two
    release keys and one article key. `Withdrawal.archive_bytes` is a `Holding`, `whole` or
    `excerpt`, which cannot name one of two shas of one edition.
  - Whether `releases/2026.12.02/` stays in the bucket when it opens to the public. The
    corrected release leaves the folder in place (`docs/plans/derived-period.md`, "The pin, and
    the corrected release").
- **QSMR labels and variances, a note for the step 14 plan** (December 3, 2026, the
  derived-period fix).
  - Finding 14 of `docs/reviews/codex-2026-12-03.md`. The release drops `line_no`: `rows.py`
    writes `_without_line_no(row.label)`, and `ReleaseRow` has no `line_no` field, so a vendor
    number or a numeric first word leaves the published label. The review's run gave `C01234
    ACME` as `ACME` and `2023 SERVICES` as `SERVICES`. Three design sentences disagree on
    whether it is published: section 5.5 says the 2016 number is "published as
    `Label.line_no`" and that a 2023 printed label "still carries every word", and section 17.3
    says of CF-3 that "The printed label keeps every word".
  - The four QSMR columns of the second and third rows of "The rule" in
    `docs/plans/derived-period.md`. `qsmr_positions` `variance_operating`,
    `variance_categorical` and `variance_total` are the prototype's declaration, adopted less
    actual, and that decision 27 covers them is the planning hub's reading. The dossier says of
    the District's P-1 "Difference is filled minus projected", and that the FY2016 Q2 table
    "extracts scrambled" (`docs/evidence/dossiers/QSMR.md`). Step 14 reads a rendered heading
    and row before it chooses the operands or the one that dates them.
    `qsmr_operating/of_2016` `pct_of_budget` is a percent of budget.
  - Asked "The other columns of two periods (71 in later tables, none built): date a change at
    its later period, and a percent of budget by its actual. This is what the old rule already
    gave for 65 of them.", in one message that also held a proposed `CLAUDE.md` sentence and a
    call on the manifest, the owner answered "Go on all three" on December 3, 2026 (decision
    28). That this dates a change at its later period
    and a percent of budget by its actual is the planning hub's reading and not his words.

# Follow-ups

Confirmed findings that did not block their pull request, by step
(`docs/plans/README.md`, "What blocks a pull request"). The owner picks the ones a cleanup pull
request fixes. No session reads this file unless its task names it. A note or an entry named
by its title is in `docs/plan-notes.md`, `docs/progress.md` or `docs/deviations/`.

- **Follow-ups after step 1** (November 22, 2026). The step 1 run found these and did not fix
  them.
  - Nothing tests a gate's own settings. In scratch copies of the S1-D head, each of
    `--collect-only` in pytest's `addopts`, a root `conftest.py` hook that skips every test,
    `"*.py"` in ruff's `extend-exclude` and `"**"` in ty's `exclude` made its gate pass on a plant
    it had failed, with `uv run pytest` exiting 0. The `verify-step` audit for weakened checks
    reads each diff for these settings.
  - Only the gates behind C2, C3 and C4 have a planted test. The ruff check, ruff format and ty
    gates failed on a plant only in temporary pull requests at S1-A: runs 45077882205 (`F401`),
    45077856003 (a file to reformat) and 45077874284 (`invalid-assignment`).
  - A checkout with `core.autocrlf=true` fails `test_ci_runs_every_gate`, because Git writes
    `ci.yml` with CRLF line endings and the test compares bytes (see "`ci.yml` is pinned").
    `git -c core.autocrlf=true cat-file --filters HEAD:.github/workflows/ci.yml | file -` prints
    `CRLF line terminators`. A `.gitattributes` rule that keeps the file LF would fix it at the
    cause.
  - CI does not pin uv. `setup-uv` found no version in `pyproject.toml` and installed the latest,
    uv 0.13.9, where the lock was written with 0.13.6.
  - Codex reviewed the stack once, at `76aa7250`, before the last fix round. Verifier lanes checked
    the socket audit hook, the shape test's new annotation and inheritance handling, and
    `test_source_folders_are_packages`, and Codex did not review them. The owner landed the stack on
    November 23, 2026 without a second pass.
  - `.claude/skills/codex-review/run.sh` takes the reference repository's path from the parent of
    the checkout. From a worktree under `.claude/worktrees/`, it names a
    `.claude/worktrees/gov-budget-data` that does not exist.
  - The import contracts, the purity scan and the shape test name specific modules, calls and forms.
    Appendix C of `docs/plans/step-01.md` lists the limits found, and the note "The pure
    packages can still reach effects the gates do not name" in `docs/plan-notes.md` records the
    owner's choice of an allow-list.
- **Follow-ups after step 2** (November 23, 2026). The step 2 run found these and did not fix
  them.
  - Nothing ties the module table of design section 11.1 to `PURE_IMPORTS`. A pin can hold a pair
    from a module that the table does not list, and every test still passes. The Codex review of
    S2-A showed it with `from decimal import Decimal` in `words.py` and `decimal.Decimal` pinned,
    while the table said `none`. Until a test reads the table, the audit of each pull request
    checks it by hand against the modules in `PURE_IMPORTS`.
  - `package_sources` in `tests/test_purity.py` finds each pure package with `find_spec`, as it
    has since step 1. With a foreign `PYTHONPATH`, or an editable install that points at another
    checkout, it reads that checkout's sources. Every test imports the kit by name, so under that
    path the whole suite reads the other checkout, and the purity test agrees with the rest. The
    Codex review of S2-A at `c103b016` showed it with `PYTHONPATH` set to a sibling worktree's
    kit, where `test_pure_imports_are_pinned` failed on that worktree's imports.
  - `test_scan_reports_each_banned_form` checks each banned form against the live `PURE_IMPORTS`.
    Once a pin holds a name that a banned form imports, the scan accepts the form and the test
    fails. The third Codex review of S2-A, at `cd433543`, showed it with
    `collections.defaultdict` pinned for `checkedtables` in memory. Its command printed `scan: []`
    and `AssertionError: from collections import defaultdict` on Python 3.12.15. Both pins are
    empty, so no pin names one today. A later pull request that pins a name that one of the banned
    forms imports, such as `collections.defaultdict`, must also edit that form.
  - `page_from_text` splits lines at `\n` only and words at an ASCII space only. So a block with
    `\r\n` line ends keeps `\r` in its words and in the `#ocr` line, which then reads as text
    layer, and a non-breaking space stays inside a word. The Codex review of S2-C found both at
    `8846f05c`, and a rerun of its command at `7c1eb0b` printed `text_layer ['#ocr\r', 'Taxes',
    '1,234\r']` for `#ocr\r\nTaxes 1,234\r\n` and `['Taxes\xa01,234'] False` for
    `Taxes\u00a01,234`. The second is what a page test of `normalize_space` needs.
    `test_page_lines_carry_the_source_and_the_text` builds `CASH\xa0FLOW` so that `Line.text`
    must collapse the space. With words split at any whitespace in a scratch copy, the 80 kit
    tests still passed, and that space never reached `Line.text`.
  - `test_hypothesis_profile_is_derandomized` in `tests/test_workspace.py` asserts the name of the
    active Hypothesis profile. Hypothesis renames the active profile when a run sets
    `--hypothesis-verbosity=verbose`, so that one diagnostic flag fails the test. The third Codex
    review of S2-B found it at `aec4c6c8`. In a scratch copy of that head, pytest with the flag
    failed the test on the name `phillyledger-with-verbose-verbosity`, and the same run without
    the flag passed.
  - `pytest_unconfigure` in the root `conftest.py` removes the Hypothesis home with
    `shutil.rmtree(home, ignore_errors=True)`, so a failed cleanup is silent. The third Codex
    review of S2-B found it at `aec4c6c8`. Its command, which patches `os.lstat` to raise
    `PermissionError`, printed `cleanup failed: True teardown returned normally` in a scratch copy
    of that head.
  - `normalize_label` turns a combining accent into a space. So the decomposed spelling of
    "Crédit" gives `cre dit`, with the squash `credit` of the unaccented word, where the composed
    spelling gives `crédit`. The third Codex review of S2-C found it at `0df73f36` (finding 4 of
    `.codex-review/step-02-pr-0df73f36.md`). A rerun of its command in a scratch worktree at that
    head printed `'Cre\u0301dit' 'cre dit' 'credit'` and `'Cr\xe9dit' 'cr\xe9dit' 'cr\xe9dit'`.
    No page is known to print one. No step owns it, and the first step to meet a decomposed label
    decides.
  - `split_line_prefix` compiles the table's prefix pattern. For a pattern that Python itself
    warns about, such as `[[]` (a `FutureWarning`, "Possible nested set"), Python's warnings
    machinery reads the source file of `text.py` to format the warning and writes a
    `__warningregistry__` dictionary into the module. The kit does no I/O of its own here, and no
    table would declare such a pattern, but a table module that did would see the warning in its
    tests. The fourth Codex review of S2-C found it at `7d1aa59d` (finding 1 of
    `.codex-review/step-02-pr-7d1aa59d.md`). A rerun of its command in a scratch worktree at that
    head printed the warning at `text.py:140`, then `registry before: False`,
    `prefix: [ remainder: Revenue` and `read text.py: True registry after: dict`. Turning
    warnings into errors for the tests of the pure packages would catch it. That is an idea, not
    a plan.
  - In Python `[^\W\d_]` matches a superscript digit. So `normalize_space` closes the hyphen of
    `"\u00b9 - \u00b2"`, and `parse_label` takes the `2` of `"Total \u00b9 2"` as a mark. The
    fourth Codex review of S2-C found it at `7d1aa59d` (finding 4). A rerun of its command in a
    scratch worktree at that head printed `'\u00b9-\u00b2'` and
    `Total \u00b9 2 'Total \u00b9' ('2',)`, with the superscripts written here as escapes. Both
    inputs are made up.
  - A small raised digit after a `$` word, with no number word before it, reads as the amount.
    The raised-digit rule measures a digit against the word just before it, which must hold a
    digit, so `$` and a raised `1` give `Amount 1`, with the `$` at full size or small. The S2-D
    fix round 3 searched raised layouts at `fae7e17` and at its own head and found this one
    still reading a raised digit into the number. A raised `*1`, a superscript then a digit, a
    digit then a superscript or two marks, a digit then `)` or `%`, two digits, a raised
    superscript word, a raised digit before a full-size mark word, and a `$` word, a number and
    a raised footnote all keep the digit out of the number at that head. A full-size digit
    before a raised mark word joins the number through join shape 2, as it does with no mark.
    No page is known to print a `$` and a raised digit alone, and no step owns the form.
  - `apply_reading`'s message for a word that is not on the reading's file and page has no test
    that reads the message. The S2-E fix round 2 found it.
  - `pages()` in `packages/checkedtables/tests/test_lines.py` draws, for each word index, the
    word or its children and never both. So `test_every_word_lands_in_exactly_one_line` passes
    when `group_lines` drops a parent word whose child is on the page. The Codex review of S2-C
    at `d3dbb428` found it (finding 1). `Page` accepts a parent with its children (the
    entry "the constructor checks are the ones the design blocks show" of
    `docs/deviations/step-02.md`). At
    `f82950e`, a page of the word `1,234` and its children `1,` and `234` builds, and
    `group_lines` keeps all three words. In a scratch copy with `group_lines` changed to drop
    such a parent, the same page gave only the two children, and the property and the other 11
    tests of `test_lines.py` passed. Pull request #27 (`step-02/f-test-gaps`) closes it.
    `pages()` may now draw a word with its children, and
    `test_every_word_lands_in_exactly_one_line` gains the example `PARENT_WITH_CHILDREN`, the
    word `TAX434,605,553` with `TAX` and `434,605,553`. With `group_lines` changed in a scratch
    copy to drop each word with no child whose index a child on the page shares, the property
    fails with its examples and without them, and so do the ten breaks of the S2-C verifier.
  - A label whose words are `Sheriff` ending in a non-breaking space and then `2` gives the
    norm `sheriff 2` with no mark, where `Sheriff 2` gives `sheriff` with the mark `2`. The
    bare-digit form needs exactly one whitespace character before the digit. The input is
    constructed. The Codex review of S2-C at `d3dbb428` found it (finding 3), and a rerun of
    `parse_label` at `f82950e` printed `norm 'sheriff 2' marks ()` and
    `norm 'sheriff' marks ('2',)`.
  - No test states the value of an OCR amount in a fixed-decimal column. A lexer that rounds
    every OCR `Amount` in a one-decimal column to a whole number passes every test of
    `test_lex.py`, `test_val_probe.py`, `tests/test_evidence.py` and `test_records.py`. A run at
    `b52a993a` with that lexer, patched in memory, printed `89 passed`, and the patch changed 9
    values on the way. The same patch without its test of the source fails 5 tests, so the gap
    is the OCR source and not the one-decimal column. The property
    `test_amount_digits_are_the_digits_of_its_words` and `test_lexer_round_trip`, the two named
    proofs of clause C1b, both pass under it. The lexer at the head is right: it reads `65.8` on
    an OCR page in the one-decimal column as `Amount` 65.8. The Codex review of S2-D at
    `4fa19584` found a narrower form (finding 1), a patch that also asked for a confidence on the
    word, which `lex.py` never reads. The review of the run's decision trail found this wider
    one. Eight cash editions name a Textract word source in a reviewed record, FY2007 Q3 among
    them (the table in section 1 of `docs/evidence/dossiers/QCASH.md`), and the tests' own cash
    column is the one-decimal column of VAL-Q35, so this is a path the cash parser of step 8
    reads. Close the gap before then, with an OCR draw in a fixed-decimal column in both
    properties. Pull request #27 (`step-02/f-test-gaps`) closes it. Both properties now also lex
    each cell in the column that declares its printed decimals, on both sources.
    `test_amount_digits_are_the_digits_of_its_words` also draws printed numbers and gives each
    OCR word a confidence of None or 0 to 100. The plain test
    `test_an_ocr_amount_keeps_the_decimals_it_prints` reads `65.8` in the one-decimal column and
    `828,904.89` in a two-decimal column on an OCR page. Three lexers patched in memory each fail
    all three tests: one that rounds every OCR `Amount` in a one-decimal column, one that does so
    only when the first word has a confidence, and one that rounds every OCR `Amount` in a
    two-decimal column. Each passes the 89 tests of the old run at `2638173a`. The Codex review
    of this pull request at `5a443450` found three more gaps here, and the fix round closes them.
    `test_lexer_round_trip` gains the OCR example `828,904.89`, because its only two-decimal
    example, `-0.00`, reads the same after rounding. The lexer that rounds the cents and keeps
    the exponent, so that `828,904.89` reads as `828905.00`, now fails the round trip as well.
    `fixed_column` keeps the drawn column's kind and percent-sign rule, and
    `test_a_bare_percent_keeps_the_decimals_its_column_declares` reads a bare `74.98` in a
    two-decimal percent column (SUPOP-Q12). A lexer that rounds that bare percent to `75.00`
    fails it and the digits property. The digits property draws `bold` as False or None for OCR
    words, and `test_a_style_free_ocr_word_below_full_confidence_keeps_its_decimals` reads `5.6`
    at confidence `99.21337127685547` with no bold and no size. By Codex's account, FY2007 Q4
    cash carries that word. A lexer that rounds such a word in the one-decimal column to `6.0`
    fails that test, and the digits property through its new example `5.6`. At `5a443450` every
    test passed under the percent and the style-free lexers. The Codex review at `e2d91c9d`
    found two more, and the second fix round closes them.
    `test_a_bare_percent_above_one_hundred_is_read` reads a bare `116.17` in a two-decimal
    percent column (SUPOP-Q12), as page 86 of the FY2023 supplemental report prints it. A lexer
    that returns `Unreadable` above 100 in such a column fails it.
    `test_an_ocr_word_under_the_confidence_floor_keeps_its_decimals` reads `65.8` in the
    one-decimal column from an OCR word with no size and the confidence `60.890262603759766`,
    under the floor of 95 that assembly applies. A lexer that rounds such a word to `66.0`
    fails it. At `e2d91c9d` every test passed under both lexers.
  - `transliteration_ok` counts a footnote digit, because it sees text only. The Codex review of
    S2-D at `4fa19584` found it (finding 2). At `73d428e2`, `transliteration_ok("2.8 1*", "2.8")`
    is false and `transliteration_ok("2.8 1*", "2.81")` is true. `apply_reading` removes the mark
    words that end an `Amount` before the check, so the cell of `2.8` and a small raised `1*`
    accepts the reading `2.8` and keeps the mark `1*`, and refuses `2.81` with `reading_refused`.
    The S2-E verifier ran the same at `73d428e2` (`/tmp/swarm-s2-e/worker-7/verify-fix3-c.log`),
    and so did a run of ours. Any other caller of `transliteration_ok`, such as the loader of
    step 5, must remove the marks itself (the note "The loader's digit check and a footnoted
    reading disagree").
  - The SUPCAP-Q34 test lexes `N/A` in a money column, where the page prints `N/A*` in a year
    column. The Codex review of S2-D at `4fa19584` found it (finding 3). Page 93 of the FY2023
    supplemental report (`supplemental-report/FY23.pdf`) prints `N/A*` under Budget Year and five
    dashes in the money columns. Run read-only on it, `pdftotext -f 93 -l 93 -layout` 26.07.0
    prints the line `N/A* - - - - -` under the heading line that starts `Budget Year Available`.
    At `73d428e2`, `N/A*` is `Unreadable` with the reason `not_a_number` in a money column and
    `Text` in a year column, and `N/A` is `NotApplicable` and `Text`. This is for the step 12
    plan.
  - The last child that `split_numeric_runs` returns can end past its parent's right edge by a
    float error. The Codex review of S2-D at `4fa19584` found it (finding 4). At `73d428e2`, for
    the word `TAX434,605,553` in the box (10.02, 10, 65.04, 20), the run printed the children
    `TAX` and `434,605,553`, the parent edge 65.04 and the child edge 65.04000000000002, and
    `contains` is false at a slack of 0 and true at 1.0. An idea, not a plan: the first and last
    child keep the parent's own outer edges.
  - In `lex_cell`, the test `len(texts) == 1` before the `N/A` check changes no result, since a
    cell of two or more words joins with a space and so never equals `N/A` or `NA`. The S2-D
    verifier found it at `4fa19584`. At `73d428e2`, the two-word cells `N/A` and an empty word,
    `N/` and `A`, `N` and `A`, and `NA` and an empty word join to texts that are not `N/A` or
    `NA`, and each lexes as `Unreadable` in a money column.
  - Every successful application in `test_records.py` uses the id `r1`, so its tests pass when
    `apply_reading` writes one constant id. The Codex review of S2-E at `73d428e2` found it
    (finding 2), with an in-memory mutant that left all 37 tests passing. At `73d428e2`, a record
    with the id `cash-fy07-q3` on the OCR cell `2918` in the one-decimal column gives that id as
    `Amount.review_id` for the reading `291.8` and as `Unreadable.accepted_by` for a null reading.
    Pull request #27 (`step-02/f-test-gaps`) closes it with
    `test_a_reviewed_cell_names_the_record_that_was_applied`, which applies records of the ids
    `cash-fy07-q3` and `cash-fy08-q1` to that cell. With `apply_reading` patched in memory to
    write `r1` in place of the reading's id, that test fails. Both records go to a cell that is
    `Unreadable`, which the Codex review at `5a443450` found. So
    `test_a_reviewed_amount_names_the_record_that_was_applied` applies the record `cash-fy07-q4`
    to the OCR `Amount` `65.8`, with the reading `65.8` and with none. With `apply_reading`
    patched in memory to write `r1` only when its input cell is an `Amount`, that test fails. At
    `5a443450` every test passed under that patch. The Codex review at `e2d91c9d` found that the
    test read `65.8` as a person's reading of FY2007 Q4 cash, where page 1 prints `85.8` and
    `65.8` is the OCR error of QCASH-Q22. The second fix round gives it the made-up OCR
    `Amount` `291.8` and the record `second-record`, cites no report and keeps every assertion,
    and the same patch still fails it. That review also found that no test asked `reading_for`
    to pick a record that is not the first.
    `test_a_cell_takes_the_record_boxed_on_it_and_not_the_first_record` boxes `29.18` on the
    left and `291.8` on the right of two OCR cells that print `2918`, and each cell gets its own
    record's value and id. With `reading_for` patched in memory to return `readings[0]`, that
    test fails. At `e2d91c9d` every test passed under that patch.
  - The signed-value property of `test_records.py` compares the value and the exponent, which are
    equal for `Decimal("-0.0")` and `Decimal("0.0")`. The Codex review of S2-E at `73d428e2` found
    it (finding 3), with an in-memory mutant that dropped the sign of a reviewed zero and left all
    37 tests passing. At `73d428e2`, `(0.0)` read as `(0.0)` in the one-decimal cash column gives
    `Decimal("-0.0")`, whose `as_tuple()` is `DecimalTuple(sign=1, digits=(0,), exponent=-1)`, and
    the run printed `True` for its equality with `Decimal("0.0")`. Comparing `as_tuple()` would
    catch a lost sign, as `test_lexer_round_trip` does. Codex states that page 1 of the FY2010 Q2
    cash report (`qcmr/cash/FY10_Q2.pdf`) prints `(0.0)` in `Total Current Revenue`. That is
    Codex's statement, not checked here. Pull request #27 (`step-02/f-test-gaps`) closes it.
    `test_a_reviewed_amount_keeps_the_digits_seen` now compares `as_tuple()` and gains the
    example `0.0` read as `(0.0)`, since the words it draws hold no parenthesis, and
    `test_a_reviewed_zero_keeps_its_sign` reads `(0.0)` as `(0.0)`. With `apply_reading` patched
    in memory so that a reviewed zero loses its sign, both tests fail.
- **Follow-ups after step 3** (November 25, 2026). Step 3's five pull requests, 32, 33, 35, 36
  and 37, found these and did not fix them. Each was checked against `d3b0666`, the head of
  stack 34. The sorted list marked these 21 to keep, and the owner chose the 15 it marked to fix
  for the cleanup pull request ("Your 15 picks").
  - `test_index_refuses_one_sha_twice` uses two editions, so a guard that refuses a repeated sha
    only across editions still passes it (pull request 32).
  - The watch tests never index a URL as a version's second URL or on a superseded version, so
    two mutants of `_request` in `watch.py` survive (pull request 33).
  - No test holds the "and nothing more" of the title rule. With `search` in place of
    `fullmatch`, 48 title, listing and watch tests pass (pull request 33).
  - The HTTP test of `plan_fetch` cannot tell a bad status from a missing sha. With
    `status != 200` removed from the guard, both of its cases pass (pull request 35).
  - The tests of `confirm_period` allow a confirmation by the end date alone, though the rule
    compares the whole period, start included (pull request 35).
  - Rule 3 of `plan_fetch` has no test at a held URL. With the `superseded_sha_relisted` check and
    the known-URL check swapped, 156 tests pass (pull request 35).
  - The fixed branch `fetch/index` has no test, and no step 3 code reads it. With `BRANCH`
    changed, `uv run pytest packages/datadesk/tests tests` gives 297 passed and 7 skipped. The
    title is held, since `main` prints it. With `TITLE` changed,
    `test_main_runs_the_fetch_from_the_working_directory_and_prints_the_plan` fails (plan shape
    10, pull request 35).
  - No test fails when the S3 client reads `~/.aws/config` and `~/.aws/credentials`. The
    ambient-profile test plants its files only through the two variables (pull request 36).
  - No test fails when botocore's own retries come back. With the `retries` line dropped, a put
    answered 500 sent three requests (pull request 36).
  - The client's `use_arn_region` and `s3_disable_multiregion_access_points` values change no put
    in any probe, and no test fails without them (pull request 36).
  - No test compares an inventory row's `sha256` with its `browser_sha256`. All 20 agree at the
    head by the read-back run (pull request 37).
  - No test compares a valid value of the index's `holding`, `printed_period`, `via`, `urls`,
    `title` or `listed_at` with the evidence. The inventory tests parse the index, so a value
    outside its type fails them. With the first line's `holding` set to `invalid`, 3 fail and 1
    passes. With it set to `excerpt`, or its `via` set to `manual`, all four pass. They read only
    the inventory's `edition`, `sha256` and `checked`, so they pass with its `bytes`, `pages`,
    `page1_period`, `url` and `browser_sha256` set to any text (pull request 37).
  - The purity test misses `Counter()` at module scope, because its list of mutable constructors
    holds `list`, `dict`, `set` and `bytearray` alone (pull request 32).
  - A category with the entry's title whose `documents` is not a list is skipped with no finding
    when a readable category with that title is beside it (pull request 33).
  - A retitled revision such as "Quarterly City Managers Report Revised - June 30, 2025" reads as
    `unrelated` with no finding. The old repo's `test_qcmr.py:165` read it as the winning
    revision, and step 13's gap rule cannot see it, because the quarter is already indexed (pull
    request 33). Of the kept items, this is the one that could change what gets published, since
    a revised report would be missed with no finding. Step 13's plan should read it.
  - An empty digest gives the store key `pdf//.pdf` (pull request 35).
  - `qcmr_period` reads digits that are not ASCII and the year 0001, where the title rule wants
    `[1-9]\d{3}` (pull request 35).
  - A 412 with no body is read as `EffectError`, so `put_immutable` does not read the object back
    (pull request 36).
  - A service message with a newline prints two stderr lines (pull request 36).
  - `https://?q=1` passes the saved-folder URL rule, which the design states as a scheme and no
    whitespace (pull request 36).
  - An endpoint with no scheme ends `main` in a `ValueError` traceback from inside `s3_store`. It
    prints no key (pull request 36).
- **Follow-ups after step 4** (November 27, 2026). Step 4's five pull requests, 46, 47, 49, 50
  and 51, found these and did not fix them. The owner was sent the step's 55 follow-ups with a
  proposed sort and answered "Take the sort", which kept these 24. The step 4 cleanup closed 20
  others (`docs/plans/step-04-cleanup.md`).
  - `DirCache.get` and `keys` disagree. On a case-insensitive file system, `get` reads an
    upper-case name that `keys` skips. `keys` lists a folder named by a key, and `get` of it
    raises `EffectError` (47-1).
  - `WordJob` accepts a `cache_key` built for another page set, and the positive constructor test
    passes one (47-2).
  - `test_a_word_key_changes_with_the_format_number` patches the planner's copy of `FORMAT`. It
    passes when `parse_plan.py` holds its own `FORMAT = 1` (47-5).
  - The cache contract passes when `DirCache.put` writes straight onto the key's file, with no
    rename (47-6).
  - A failed put leaves its `.part` file. `uuid4()` runs outside the `try`, so an `OSError` from
    it would not become `EffectError` (47-7).
  - Deeply nested JSON makes `decode_document` raise `RecursionError`, not `ValueError` (47-13).
  - `word_key` writes its JSON with `ensure_ascii`, so a tool string with a high then a low
    surrogate gets the key of the one character they stand for. The adapter's tool string is
    ASCII (47-14).
  - `words` refuses `/Rotate 90.0` and `render` draws it. `/Rotate true` gives rotation 1,
    `/Rotate -90` gives 270, and a rotation of 45 passes. Design section 4 says pdfplumber gives
    `/Rotate` as written (49-2).
  - The median test cannot tell the median from the largest or the first glyph's size. Glyphs at
    10.5, 12 and 11 in one word would (49-7).
  - `words` of a PDF with no page returns a `Document` with no pages, where `page1_text` and
    `render` raise (49-8).
  - Two overlapping runs of `fixture` for two versions of one edition can both succeed, and the
    older one replaces the newer one's file. The sha check runs before the PDF is read, and the
    replace is unconditional (50-1).
  - `zip(targets, document.pages, strict=True)` in `fixture_command` checks only the count. A
    cache entry copied under the wrong key writes page 36's words into `..._p35.py` (50-2).
  - `root = Path.cwd()` in `fixture` runs before the `try` that design section 9 says covers
    building the ports, so a vanished working directory raises `FileNotFoundError` out of `main`.
    `crops` reads it inside its `try` (50-4).
  - The stage part of a fixture's name has no test. A mutant that drops it passed (50-7).
  - The refusal of a fixture file that holds no `SHA` line has no test. A mutant that lets such a
    file be overwritten passed (50-8).
  - Two versions of one edition in one crop file write the same image names, and the later one
    wins (51-2).
  - A `crops` run that stops on a label, or one with fewer rows, leaves the `rows/` files and
    `sheet.png` of an earlier run in place (51-3).
  - A caption longer than the contact sheet is cut off. A page 612 points wide gives a sheet 1,700
    pixels wide. The captions of the 20 grid pages fit their 2,200 pixels (51-4).
  - Two runs of `crops` at once share one temporary file name, the choice the design makes for
    `fetch` and `fixture` too (51-5).
  - A `crops` run with an empty word cache reads each PDF from the store twice, once to extract
    and once to draw (51-6).
  - An interior department passes as a page's first row in the C4 tests. The owner chose to keep
    it a follow-up on November 26, 2026, and again on November 27, 2026. His look at the contact
    sheet and Codex's `pdftotext` match of both boundary rows on 20 of 20 pages stand for it
    (51-8).
  - Two bands of one sha can trade files and every test passes (51-9).
  - No test holds the sheet back for a row with values and no `crop_label`. With
    `and row.crop_label` removed from `crops_command`, 82 tests pass (51-11).
  - No test holds `CropsStopped` for a checkout that cannot be read. With a `RuntimeError` there,
    82 tests pass (51-12).
- **Follow-ups after step 5** (November 28, 2026). Step 5's six pull requests, 54, 55, 57, 58, 59
  and 60, found these and did not fix them. On November 28, 2026 the owner was shown the 92 items on
  a page with a proposed pick for each, answered "Go with your recommendations" and changed no pick,
  which kept these 58. The step 5 cleanup closed 18 others (`docs/plans/step-05-cleanup.md`).
  - `test_only_the_54_pinned_words_leave_the_lines_of_the_step_2_rule` in `tests/test_p1_pages.py`
    takes each pinned word's ref from `page.words[index]` of the fixture itself, so two refs swapped
    inside a fixture file still pass (F002, pull request 54).
  - `Box` in `checkedtables/refs.py` refuses an inverted or NaN edge and takes an infinite one,
    since `Box.__post_init__` checks only `x0 <= x1` and `top <= bottom`. So two lines can share a
    bottom, which the `group_lines` docstring and design section 3.1 say cannot happen (F005, pull
    request 54).
  - When a page prints two lanes whose captions both match the actual column's regex, such as two
    lanes of `Prior Year Actual`, `bind_columns` gives the second one to `actual` once `prior` takes
    the first, with no finding. The binding rules of `columns.py` are unchanged since pull request
    57 (F011, pull request 55).
  - `Layout` in `checkedtables/pipeline.py` has no `__post_init__` and takes two eras of one name,
    and `cut_pages` compares eras by name, so two such eras look like one (F013, pull request 55).
  - `_value_words` in `checkedtables/lines.py` stops at a `$` word, so a row that prints `$` in two
    columns, such as `Parks 120 $ 30`, seeds a lane for its last cell only, and the cut stops with
    `columns_tie`. The note "Split amounts and `$` words" of `docs/plan-notes.md` names this cause on
    realty transfer pages, for step 10 (F015, pull request 55). Closed by S10-C: a `$` before a
    value opens that value's cell and ends no run.
  - No test covers a later grid page whose header lost a caption. With `cut_pages` changed to ignore
    a `choose_era` finding after the first page, `test_pipeline.py` and the P-1 tests still pass.
    Only a first page that lost a caption is tested (F016, pull request 55).
  - The Center City heading on page 1 of the March 2013 Realty Transfer Tax report lists ZIP codes
    and ends in `92)`, so it counts as a value line and seeds 11 lanes for an 8-column grid. This is
    for the step 10 plan, and the note "A heading of ZIP codes has values, for the step 10 plan"
    carries it (F019, pull request 55). Closed by S10-D: the lanes of a transfer table come from its
    vertical rules.
  - On a built page from VAL row 36 with a blank Budget cell, the cut reads `1 37,332,523` as Budget
    1 and Actual 37,332,523 with no finding, where the page means 137,332,523. No archived page is
    known to print it. The note "Split amounts and `$` words" of `docs/plan-notes.md` names it
    (F022, pull request 55).
  - `assemble` takes the document sha from the first word of the cut with `next()` and no default
    (`assemble.py`, line 93), so a hand-built `CutPages` with no word raises `StopIteration`.
    `cut_pages` never builds one (F023, pull request 57).
  - `misplaced` in `packages/checkedtables/tests/ink.py` names each stray by page, printed label and
    quoted word, so two equal strays in rows of one printed label on one page are told apart only by
    their order. Clause C2 stands on this helper (F024, pull requests 57 and 59).
  - An unknown line leaves its block of rows open, so `PRIOR YEARS` after an `UNKNOWN NEW TAX`
    heading keys under real estate, where MSCH-Q18 says such a heading clears the parent.
    `match_rows` leaves the blocks as they are on an unmatched row (`rows.py`, lines 321 to 324).
    The `unknown_row` finding still blocks. This is for the step 9 plan (F025, pull request 57).
    Closed by S9-D: such a heading closes every open block.
  - Under `UNIQUE_PREFIX`, `TOTAL U&O TAX COLLECTIONS &` matches a School total by prefix, so its
    `SETTLEMENTS` line never joins it and is a BLOCK `unknown_row`. This is for the step 9 plan
    (F026, pull request 57). Closed by S9-D: the line that ends the label joins it.
  - The design gives two outcomes for a low-confidence OCR dash. The assemble note of section 3.1
    says the confidence floor reads no `Dash`, and section 9 blocks every OCR value under the floor.
    An OCR dash at confidence 10.0 under a ZERO rule publishes 0 with no finding. No P-1 word has an
    OCR confidence. This is for the step 7 plan, and the last bullet of the note "What step 5 leaves
    for the step 7 plan" carries the dash case (F027, pull request 57).
  - An OCR `12` at confidence 94.9 keeps its `Amount` when its reading is refused or stale, since
    `_read` in `assemble.py` returns the cell unchanged with the finding. The BLOCK finding still
    fails the gate. This is for the step 7 plan (F028, pull request 57).
  - A BIRT row inside Professional Services matches both the child and the sector, since a `RowDef`
    cannot say "only outside a block", so Other Services is a BLOCK `ambiguous_row` (BSALES-Q26).
    This is for the step 10 plan (F030, pull request 57). Closed by S10-C: the row bound to the
    innermost open block wins.
  - The `truncated_label` warning in `rows.py` quotes the first alias that the print starts, so its
    text follows the order of the aliases, not the label printed. The row key is right either way
    (F032, pull request 57).
  - No test notices if only a row's parent, never its within, opens a block (`rows.py`, line 301).
    With `(row.parent,)` in place of `(row.parent, row.within)`, the whole suite gave 1,027 passed
    and 9 skipped at `70280a6` (F034, pull request 57).
  - No test notices if a row's home is always its parent and never its within (`rows.py`, line 329),
    since P-1 rows give within and parent the same key. With `home = row.parent`, the whole suite
    gave 1,027 passed and 9 skipped at `70280a6` (F035, pull request 57).
  - No test notices if a row's home is always its within and never its parent (`rows.py`, line 329).
    With `home = row.within`, the whole suite gave 1,027 passed and 9 skipped at `70280a6` (F036,
    pull request 57).
  - No test notices if an unknown row stops clearing the row before it for `follows` (`rows.py`,
    line 324, QCASH-Q27). With the `unknown_row` branch keeping the previous key, the whole suite
    gave 1,027 passed and 9 skipped at `70280a6` (F037, pull request 57).
  - No test notices if `assemble` lexes every cell with the source of the cut's first page
    (`assemble.py`, line 102). With `source = cut.pages[0].source`, the whole suite gave 1,027
    passed and 9 skipped at `70280a6`. A run that mixes a text page and an OCR page would lex one of
    them under the other's rules. This is for the step 7 plan (F038, pull request 57).
  - No test notices if the confidence floor of `_read` in `assemble.py` needs every OCR word of a
    cell under it, not any (line 183). With `all(` in place of `any(`, the whole suite gave 1,027
    passed and 9 skipped at `70280a6`. This is for the step 7 plan (F039, pull request 57).
  - A label-only line joins the row below even when that row matches alone. `Parks and` over `Zoo`
    files Zoo's numbers under `parks_and_zoo` with no finding when Zoo is optional, where ENT-Q54 in
    `docs/evidence/coverage.tsv`, line 134, says the join is tried only when the parts do not match.
    `match_rows` (`rows.py`, lines 312 to 318) joins whenever the label-only line has no candidate
    (F041, pull request 57).
  - `Binding.captions` reads a lane's words from the first header line that the caption regex
    matches, so words printed above it drop out, as on a made-up City page and on page 1 of the May
    2015 City report under the pattern `FINAL`. No test holds a City caption, so the suite passes
    with the sketch pattern `FINAL` or `JULY.*FINAL`. This is for the step 9 plan, whose note "A
    City column's caption regex starts at the first line of its caption" asks it to check the
    captions on its word fixtures (F042, pull request 57). Closed by S9-D: each pattern of the City
    table starts at the first line of its caption, and the 143 saved reports bind.
  - Section 8.7 of `docs/principles.md` asks for a run of a hand-written loader and a strict
    pydantic loader on the same TOML before the choice between them is made. The step 5 loaders were
    written by hand and that run was not made, since pydantic is not in the uv cache and installing
    it is a download (F050, pull request 58). Closed on December 3, 2026: the run was made on the
    branch `compare/rows-loader-pydantic` at head `63cc330`, and the owner chose pydantic
    (`docs/deviations/step-06.md`, "The rows loader reads with pydantic, in the shell").
  - With only the alias file loaded, `labels_for` gives `('Fleet Management',)` for an id that no
    file defines, though its docstring says the result is empty for an id the registry lacks.
    `core/registry/resolve.py` reads aliases without checking that the entity exists. This is for
    the step 13 plan (F051, pull request 58).
  - A drop pattern that is not a valid regex, such as `drop = ['[']`, loads in `load_row_schema`,
    and `slice_body` then raises `re.error`. `core/rowschemas.py` compiles only its own `_FORM`
    regex (F052, pull request 58).
  - The findings of `core/registry/load.py` and `core/rowschemas.py` come out in input order, so two
    file orders give two finding orders, and a two-row schema's findings are not sorted, against
    design section 10 (F053, pull request 58).
  - A `[[group]]` with names loads, and `labels_for` gives `('Streets',)` in `collections_city`,
    against design section 7.2, which keeps groups nameless. This is for the step 13 plan (F054,
    pull request 58).
  - Design section 7.2 says a group has no name "since no page names it", but QPOS-Q13 prints a
    combined `City Rep. / Commerce` row in four FY2008 editions. This is for the step 7 plan (F055,
    pull request 58).
  - `Refused` in `core/registry/load.py` builds from one WARN finding, where design section 3.2 says
    every one is BLOCK. `Refused.__post_init__` checks only that a finding is present (F056, pull
    request 58).
  - The `Creative Philadelphia` alias, held in two FY2025 files, equals a name of its own entity
    from FY2026. Rule 3 of `lint_registry` in design section 7.2 blocks such an alias unless the
    lint compares an alias with the names of its own years. This is for the step 13 plan. Its note
    "Two spellings that the registry lint must read with the row periods" names `Streets` and
    `Commerce`, not this one (F057, pull request 58).
  - `department_spellings` in `tests/test_registry_data.py` cuts each regex escape before it looks,
    so a row key holding `\Police` passes the C3b tests, since `\P` reads as an escape and is cut
    (F059, pull request 58).
  - `test_the_positions_schema_spells_no_department` holds every registry id to
    `phl_[a-z0-9]+(_[a-z0-9]+)*`, even an unreferenced fund's (`tests/test_registry_data.py`, line
    35), and design section 7.2 gained that sentence. That is a naming rule for the whole registry,
    more than C3b asks, so a later step with ids of another prefix changes both (F062, pull request
    58).
  - `parse` never compares the document's sha with `ctx.version.sha256`, so the December 2022 report
    parsed with the September 2022 context gives `Parsed`, and its table would carry the September
    period. `ParseContext` checks its records' shas against its version, not the document's
    (`core/context.py`, lines 58 to 65). This is for the step 6 plan (F064, pull request 59).
  - `illegible_pages` in `core/records.py` never looks for a note's printed text, so a
    HEADER_ILLEGIBLE note whose text no page holds empties the ten captions of FY2026 Q4. The rows
    and cells stay the same. This is for the step 7 plan (F065, pull request 59).
  - A HEADER_ILLEGIBLE note joins the used set when it names any page of its file, in the run or
    not, so a note on a wrong page is never `unused_record`. This is for the step 7 plan, and the
    note "What step 5 leaves for the step 7 plan" holds it (F066, pull request 59).
  - `_is_p1` in `qcmr_positions.py` looks for `TABLE P-1` as a substring of the band, so a band that
    prints `TABLE P-10` passes, and `parse` gives 63 rows on FY2026 Q4 with both P-1 words changed
    (F067, pull request 59).
  - `_named` in `packages/checkedtables/tests/ink.py` does not read the middle part of a finding's
    subject, so an `unknown_row` finding renamed to `wrong_table` still places its six refs. Every
    finding of `parse` names `qcmr_positions` (F068, pull request 59).
  - `Parsed` accepts the cut of another report. `replace(parsed(September 2022),
    cuts=parsed(December 2022).cuts)` builds, since `CutPages` holds no sha and
    `Parsed.__post_init__` (`core/context.py`, line 124) checks only the counts. This is for the
    step 6 plan (F069, pull request 59).
  - `declared_run` in `core/records.py` raises `ValueError` for two `TablePages` records of one
    table (line 134), where a records loader should refuse the pair as a finding first. This is for
    the step 7 plan, and the note "What step 5 leaves for the step 7 plan" asks its records loader
    to refuse such a pair (F074, pull request 59).
  - `period_of` builds whole months through `fiscal_period`, so it ends every window on the last day
    of a month. All 20 editions end on a quarter's last day, so an edition that ended mid-month
    would get the whole month (F077, pull request 60).
  - `test_the_ten_positions_columns_have_ten_descriptions` in `tests/test_table_catalog.py` asserts
    `seen == 60` (line 188), so a 21st indexed QCMR edition fails it even with ten descriptions
    everywhere. This is for the step 7 plan (F078, pull request 60).
  - `period_of` reads the edition's listed period and never `version.printed_period`, so a December
    cover under a September listing would date `actual_total` 2021-09-30. On all 20 archived
    editions the printed period equals the listed one (F079, pull request 60).
  - `tests/test_table_catalog.py` builds its scopes from indexed editions only, so an era with no
    indexed edition gives 0 scopes and no problems, and two optional columns are never checked
    absent together (F083, pull request 60).
  - `core/measures.py` keeps a subject's `dims` as a tuple in the order given, so one fund and one
    residency in opposite orders give two subjects and two descriptions. Every P-1 column has one
    dimension. This is for the step 6 plan (F084, pull request 60).
  - `Subject` is declared with `order=True`, and comparing `quantity=None` with `Quantity.ACCRUALS`
    raises `TypeError`, so subjects cannot always be sorted. Nothing outside `measures.py` uses
    `Subject` (F085, pull request 60).
  - Six weakened versions of the catalog rules each give 17 passed: the description rule on stated
    columns alone, the first scope alone, a catalog test that asserts nothing, the group regex never
    compiled, the excludes regex never compiled, and the fund rule on the columns alone.
    `catalog_problems` is unchanged since the Fable read that ran them (F090, pull request 60).
  - `docs/prototype/vocab/test_vocab.py`, lines 240 to 242, requires every `Window`, `Version` and
    `How` member to be used. The `Quantity` rule is kept for the last table (the note "The catalog
    rule on `Quantity`"), and the other three are recorded nowhere in `docs/design.md`,
    `docs/deviations/step-05.md` or `docs/plan-notes.md` (F091, pull request 60).
- **Follow-ups after step 6** (December 2, 2026). Step 6's nine pull requests, 64, 65 and 67 to 73,
  found these and did not fix them. On December 2, 2026 the owner was shown the 138 on one page with
  a pick for each, and answered "Yes to both" and changed no pick, which kept 43 of these. The last
  is the third part of 67-8, kept by the plan's rule. The step 6 cleanup
  (`docs/plans/cleanup-step-06.md`) fixed, closed or noted the others. An id such as 68-3 is
  follow-up 3 of pull request 68.
  - A `FirstPresent` whose columns are none of them printed resolves to its last column in the
    catalog rules (`column_of` in `tests/test_table_catalog.py`), so the catalog passes it. Design
    section 8.2 needs the last candidate to be a required column (64-1, pull request 64).
  - `PerOperand(Decimal("Infinity"))` builds and gives an infinite bound, so every finite residual
    passes. The old repo's `tables/checks.py:100` refuses it. P-1 uses `EXACT` (64-4, pull request
    64).
  - `test_a_first_present_operand_reads_the_first_column_the_scope_prints` in
    `tests/test_table_catalog.py` still passes when the resolver returns the first column, whichever
    columns are printed. P-1 has no optional column, so a test needs a planted one (64-11, pull
    request 64).
  - `test_the_catalog_rules_read_the_checks_of_each_era_and_period` still passes when each
    `checks_for` call gets the period of the scope before it. It asserts that the complaint appears,
    not that each call got its own scope's period (64-12, pull request 64).
  - The engine drops an N/A part of a `PlusIfPrinted` term even when `na_excluded` does not list it,
    so the sum passes without it. The `ColumnSum` docstring in `dsl.py` (VAL-Q25) calls such a part
    a missing operand. Design section 8.2 item 3 drops it, and the engine follows 8.2 (65-4, pull
    request 65).
  - `evaluate` returns results in print order, while design section 10 says results sort by
    `FailureKey`. `run_checks` sorts them (65-7, pull request 65).
  - Read literally, design section 8.2 means `Absolute(0)` and `PerOperand(0)` never pass, even on a
    zero residual, and the engine is built as written. A `RowSum` with residual 0 fails under each
    (65-10, pull request 65).
  - `run_checks` imports `check_coverage` inside its body, since `coverage.py` imports the engine's
    types (65-11, pull request 65).
  - `checks/engine.py` holds 373 lines against its estimate of 270, counted as design section 12
    counts (65-12, pull request 65).
  - A `Ratio` rounds its quotient to 28 significant digits before it compares, so a result printed
    to more digits can fail when the exact quotient passes. A probe of 1 over 3 printed to 31 digits
    gave `FAIL`. Seen only on synthetic input (65-13, pull request 65).
  - A `ColumnSum` whose selector names no row of the table, with a total of 0, passes with residual
    0, no part and no finding (65-15, pull request 65).
  - `test_no_report_row_holds_an_operands_value` builds no `MISSING_OPERAND` result, so a report row
    that writes the total's value in place of a missing residual still passes every kit test (67-4,
    pull request 67).
  - In `render_text`, a check whose id is `findings` shares the group that holds the findings, so
    its failures and the findings print under one heading (67-13, pull request 67).
  - `verify_cell_provenance` compares a cell with its words by value, so `-0` or `0.00` in place of
    a printed `0` gives no finding (68-3, pull request 68).
  - `verify_cell_provenance`, called alone, does not check the table's sha against the document's.
    On the `check_all` path `ParsedDocument` checks it (68-5, pull request 68).
  - `check_all` given one parse twice multiplies the report, 1,164 results over 291 keys for the
    June 2026 edition, and the gate still passes (68-7, pull request 68).
  - `gather_repo` reads a rows folder it cannot list as empty. After `chmod 0` on it, the snapshot
    builds with no row schema and no finding, and `run_parse_job` later raises `KeyError:
    'qcmr_positions'` (68-8, pull request 68).
  - In `gather_repo`, one unreadable row schema file hides the findings of its readable siblings.
    Its docstring and design section 4 say every finding comes at once (68-9, pull request 68).
  - `gather_repo` ends its four-part `match` in `case _`, with no `assert_never`, so a new outcome
    of a loader still passes `ty`. `docs/progress.md` says why it waits (68-10, pull request 68).
  - A withheld record that names an edition of another series passes the index check of `_unused` in
    `core/checks/run.py`, since the index holds the editions of every series. Such a record matches
    no cell and gives no `unused_record` finding (69-1, pull request 69).
  - A release row takes its `page` from `Row.page` and its `box` from the cell's words, and nothing
    checks that the two agree. A `Row.page` changed from 33 to 34 passes the gate and publishes page
    34 with the box of page 33 (69-2, pull request 69).
  - Design section 3.2 says `select_canonical` raises `ValueError` for two rows of one group whose
    editions end on one day. A newer row in the group hides the tie (69-4, pull request 69).
  - A malformed `dataset` table, as in `dataset = 0`, hides the source catalog's missing-field
    findings (69-5, pull request 69).
  - The two files disagree on an `is_canonical` that is not a bool. `replace(ROW, is_canonical=1)`
    reads back `True` from the CSV and `False` from Parquet (70-3, pull request 70).
  - A `bool` given for an `int` field is handled two ways. `encode_csv` writes `page=True` and
    `decode_csv` refuses it, `encode_parquet` writes it as 1, and `render_manifest` writes
    `format_version=True`, which `parse_manifest` refuses (70-4, pull request 70).
  - A `datetime` given for a date field is handled two ways. `encode_csv` writes the date, and
    `encode_parquet` raises `TypeError` (70-5, pull request 70).
  - Two `FileEntry` paths, `p.parquet` and `./p.parquet`, can name one file with two shas, and both
    render and parse (70-9, pull request 70).
  - `ReleaseInputs` compares whole `EditionKey`s, so two checked editions with one published
    `edition_id` and other start dates pass it. For Table P-1 the plan then stops on the
    `ValueError` of `select_canonical` for a tie (72-6, pull request 72).
  - `_decimal_text` in `core/release/encode.py` is right only for a value `_fitted` has quantized,
    and on `Decimal("2000")` it gives "2". Its caller fits first, so no file is wrong (72-12, pull
    request 72).
  - `tests/test_positions_checks.py` and `packages/datadesk/tests/core/editions.py` each build a
    parsed document from the word fixtures (72-13, pull request 72).
  - The release key is written twice, as `_key` in `encode.py` and `key_of` in `diff.py`. They agree
    (72-19, pull request 72).
  - `shell/run_release.py` holds 121 lines against its estimate of 75, and `shell/report.py` 174
    against 140, counted as design section 12 counts (73-2, pull request 73).
  - A writer that loses the pointer race leaves its files in the release bucket under its id and in
    the archive bucket under `staged/`, named by no pointer, and the id cannot be planned again.
    Nothing removes them (73-3, pull request 73).
  - `load_previous_release` reads neither the CSV nor the checks file, so a changed CSV in the
    bucket is found only by a reader's `shasum -c` (73-4, pull request 73).
  - The canary's helper `packages/datadesk/tests/shell/canary.py` imports helpers from
    `test_fetch_command.py`, a test module (73-5, pull request 73).
  - The canary's release holds no withheld cell, so `withheld` in the golden manifest is empty. The
    36 cells of decision 23 are held by the 20-table tests (73-6, pull request 73).
  - `given` checks at run time what one `Deps` type per command would check in `ty` (73-7, pull
    request 73).
  - `load_previous_release` reads the rows under the manifest's `release_id` and never compares it
    with the pointer's. A valid manifest copied under another id and named by the pointer with its
    right sha loads the other release's rows (73-9, pull request 73).
  - When the last try of the pointer's put writes but loses its reply, `run_release` raises
    `EffectError` though the pointer names the release. A last read could tell a done move from an
    unknown one (73-11, pull request 73).
  - The printed plan gives a withheld record's count of editions, not the editions (73-12, pull
    request 73).
  - A pointer of `{}` makes `load_previous_release` raise `KeyError`, and one of `[]` `TypeError`,
    where its docstring gives `ValueError` (73-15, pull request 73).
  - The cases `release_id` and `accept_diff` of `test_no_line_either_command_prints_holds_a_key`
    give the release store's `head` an error that holds both keys, so they still pass when `release`
    skips its argument checks. At the cleanup's head every test in `packages/datadesk/tests/shell`
    passes with both checks skipped (73-18, pull request 73).
  - The `Gate.mismatched` docstring leaves out that a refusal comes first, and no test holds that
    an expectation with an occurrence key that differs from its failure is refused and not
    mismatched. The cleanup fixed the other two sentences of this item (the third part of 67-8,
    pull request 67).
- **Follow-ups from Codex's review of the design after step 6** (December 3, 2026,
  `docs/reviews/codex-2026-12-03.md`). Codex labels finding 7 hard rule 3 and finding 8 hard
  rule 8. The review session confirmed both, and reads neither as a break of the rule as
  written.
  - Finding 7. `bound_of` in `checks/dsl.py` computes `increment * (1 + n_parts) / 2` in the
    caller's decimal context. With one set of arguments,
    `bound_of(PerOperand(Decimal("0.1234")), 3)` returned `0.24` under precision 2, setting
    `Inexact` and `Rounded` in the caller, and `0.2468` under precision 28. The engine gives it a
    context of its own in normal evaluation.
  - Finding 8. A typer usage error prints its arguments before any `hide_keys` applies. With
    `DATADESK_R2_SECRET_ACCESS_KEY=AUDIT_ONLY_PLACEHOLDER`,
    `main(["check", "AUDIT_ONLY_PLACEHOLDER"])` exited 2 and printed `Error: Got unexpected extra
    argument(s) (AUDIT_ONLY_PLACEHOLDER)`. A secret reaches it only when it is typed as an
    argument. The sentence of `CLAUDE.md` on typer's traceback printing now says that a line
    passes through `hide_keys` once a command has loaded its settings.
- **Follow-ups after step 7** (December 11, 2026). Step 7's pull requests, 82, 83 and 85 to 91,
  found these and did not fix them. The owner picks the ones a cleanup pull request fixes. An id
  such as 86-14 is follow-up 14 of pull request 86. Pull request 90 numbers no follow-up, so its ids
  count its list in order. Where one follow-up was carried by a later pull request, both ids are
  given.
  - `test_the_saved_folder_gives_the_56_older_reports_once` compares the committed lines with the
    lines the replay plans to add, not with the index it writes. Codex made the rendered index write
    64 zeros for March 2014's sha, and the three L1 tests passed. From Codex's read of the fix,
    under rule 2 (82-1, pull request 82).
  - A record of a superseded version is never checked by `check_all`, which reads the records of
    each edition's current file. No such record exists (82-2, pull request 82).
  - `load_records` accepts a records file whose stem names no edition, such as `qcmr_2007_99_99`, or
    that sits under another series' folder, and such a record waits forever. At fetch its scan is
    refused as `period_unreadable`, which shows it (82-3, pull request 82).
  - `Capture.edition` builds a fiscal quarter for any series. A capture of a monthly series needs
    its own rule, which step 13's Wayback lookups bring (82-4, pull request 82).
  - Until S7-D's word jobs use them, each of the 26 scans' gates holds `unused_record` for its word
    source, beside its failed parse (82-5, pull request 82). Closed by pull requests 86 and 88: at
    the head of pull request 91, `datadesk check` gives no `unused_record` on any gate.
  - `_scanned` (`core/fetch.py`) lets a whole-file OCR record with a compared source skip the cover
    too, where item 7 of the plan defines a scan with no compared source. No committed record has a
    compared source (82-6, pull request 82). Closed by pull request 85, which lists "**Follow-up 6
    of pull request 82.** `_scanned` in `datadesk/core/fetch.py` lets a word source skip the cover
    only when it has no compared source, as shape 7 defines a scan."
  - A fetch can index a different, cover-confirmed file for an edition whose scan record waits, and
    the next `gather_repo` then refuses the checkout as `records_wrong_edition`. The fetch should
    hold the new index and the records to that rule before it writes (82-7, pull request 82).
  - A new version of a scan cannot enter. Its record is `records_wrong_edition` while the index
    holds the older version, and with no record its fetch is `period_unreadable` (82-8, pull request
    82).
  - `check_all` counts a record as used within one dataset, so a record that one dataset's parse
    used is `unused_record` in another dataset of the same file. It matters when a second QCMR
    dataset lands (82-9, pull request 82).
  - `load_records` refuses two word sources of one file even when their pages do not overlap, where
    design section 6.1 keys a word source by the document's sha and the page (82-10, pull request
    82).
  - The first unreadable records file hides the findings of the others, where design section 4
    promises every finding of the checkout (82-11, pull request 82).
  - `Capture` accepts a capture address whose captured URL has no host (82-12, pull request 82).
  - The inventory's `browser_sha256` for the Wayback row holds the saved file's sha256, though no
    browser fetched that file. The plan's witness for it is its SHA-1 against the capture index's
    digest (82-13, pull request 82).
  - Design section 2.2 keeps the acknowledgments in `data/acks/<dataset>/<stem>.toml`, and section
    8.4 in `<edition id>.toml`. The plan names the stem, and S7-G settles it (82-14, pull request
    82). Closed by pull request 89: design sections 2.2 and 8.4 both name `<stem>.toml`.
  - Docstrings of `core/domain.py` are now false for the new lines. "At fetch the two are equal
    unless a PRINTED_PERIOD note confirms another period" and "as `confirm_period` confirmed it at
    fetch" miss the 26 scans' null periods, and "The listing's title for the file, as printed"
    misses the capture's title, which no listing prints (call 1). Design section 2.2 says `listing
    title, verbatim` too (82-15, pull request 82).
  - The docstring of `shell/loaders/findings.py` still names three TOML loaders and three prefixes.
    `loaders/records.py` is a fourth, with the prefix `records` (82-16, pull request 82).
  - `docs/deviations/step-07.md` says the two tests after
    `test_load_records_refuses_a_word_source_it_cannot_use` show each refusal. The wrong-edition
    refusals are in the fourth test after it, and the missing folder is in `test_gather.py` (82-17,
    pull request 82).
  - `plan_watch` asks for a capture once for each listing of its source. Two listings of `qcmr` give
    two requests for FY2009 Q4. No command passes two listings today. It matters for the step that
    gives a source several listing pages (RTT-Q01) (82-18, pull request 82).
  - `test_a_page_with_two_turned_glyphs_reads_as_it_is_shown` holds only the first three words of
    its page. Codex made the adapter drop each word whose first glyph runs up the page, and both
    cases still passed, with `['TABLE', 'P-1', 'QUARTERLY', '3', '6']` read as `['TABLE', 'P-1',
    'QUARTERLY']`. The held test of the four real pages still matches the reader at `f0dfe48` in
    full (83-1, pull request 83).
  - `_turn` counts a steep slant as a quarter turn. A portrait page whose one string is drawn at 60
    degrees reads as rotation 90 at 792 by 612, where the same string drawn upright reads as 0 at
    612 by 792. Every page of the 76 indexed reports that turns has a majority of exact quarter
    turns (83-2, pull request 83).
  - A `/Rotate` that is an integer but not a multiple of 90 splits the frame on a page that turns.
    With `/Rotate 45` on the suite's sideways page, `words` gives rotation 135 at 612 by 792 with
    one glyph to a word, while `render` turns pdfium's image to 792 by 612. No page of the 77 saved
    files has such a `/Rotate`. The smallest fix refuses it in `_frame`. Step 4's follow-up 49-2 is
    the same input (83-3, pull request 83).
  - `_frame`'s docstring says that every glyph but two of the sideways P-1 pages runs up the page.
    FY2014 Q4 page 47 has 2,185 such glyphs and 3 upright ones, and page 48 also has 3 (83-4, pull
    request 83).
  - Auditing (City Controller's Office) prints 124, 1 and 125 as its June 30, 2019 count in FY2019
    Q4 and 124, 0 and 124 as its prior year in FY2020 Q1, and TOTAL ALL FUNDS moves by 1 with it.
    Both publish under their editions. The cross-edition check of design section 6.4 would flag it
    (85-1, pull request 85).
  - `_title_findings` compares the printed date as text, `JUNE 30, 2026`. A scan whose OCR reads
    `JUNE 30. 2009` gives `period_mismatch`, which S7-F may meet (85-2, pull request 85).
  - The P-1 parser holds 181 lines against design section 12's estimate of 90, 34 more than at S7-B
    (`docs/progress.md`) (85-3, pull request 85).
  - Design section 5.1 says each grid page's title "must print `PERIOD ENDING` with the edition's
    period end", and its next sentence says a page that prints no date gives no finding of its own.
    With both grid dates taken off FY2026 Q4, the gate passes and its 630 rows publish under
    2026-06-30. Codex marked it blocking under rule 5; the pull request made it a follow-up, since
    the sentence states a parse rule, not a published value, label or period. The cleanup cuts "must
    print" to what the code holds (85-4, pull request 85).
  - `_PERIOD_ENDING` matches `PERIOD` in capitals alone, so a page that prints `FOR THE Period
    ENDING JUNE 30, 2025` gives no date and no finding, and the gate of FY2026 Q4 passes.
    `_FISCAL_YEAR` takes the first four digits, so `FISCAL YEAR 20260` reads as 2026. All 100 grid
    pages print one matching date and two matching headings (85-5, pull request 85).
  - `phl_group_streets_sanitation` lists `phl_dept_streets` and `phl_dept_streets_sanitation` as its
    members, while call 1 makes the 519 Transportation positions of FY2017 Q4 a department of their
    own. So the registry does not show that Transportation joins the group in FY2018. No release
    file holds a group's members yet, but design section 7.2 publishes the registry as its own
    dataset (85-7, pull request 85). Closed by decision 33, as the pull request's own text says:
    "**Settled by the owner's answer to call 1:** with one Streets department, `phl_dept_streets` is
    the member that holds the 519, so no work remains once S7-F applies the answer." Pull request 88
    applied it: "`phl_dept_streets_transportation` is gone."
  - `test_a_label_drops_the_margin_digits_and_keeps_its_mark` reads the 20 newer editions alone,
    while QPOS-Q10 in `docs/evidence/coverage.tsv` now claims every grid page from FY2014 Q3. A
    mutant of `parse_label` that keeps a one-word prefix released `2 Sheriff` and `5 Streets -
    Sanitation` on FY2015 Q1 page 44 with the label tests passing (85-8, pull request 85).
  - Design section 3.2, rule 6 of `plan_fetch`, still says a record that gives a file "to OCR with
    no pages named" skips the cover. Section 6.3 and `_scanned` add "with no compared source" (85-9,
    pull request 85).
  - The docstring of `_title_findings` says every grid page of the 50 text editions prints `JUNE 30,
    2026`. FY2014 Q3 page 43 prints `MARCH 31, 2014`, so June 2026 is an example (85-10, pull
    request 85).
  - ENT-Q64 in `docs/evidence/coverage.tsv` still says any printed Streets form of FY2014 to FY2017
    is `unknown_row`, beside QPOS-Q12's new sentence that `Streets - Sanitation` and `Streets -
    Transportation` are rows of their own (85-11, pull request 85).
  - The rows file's comment on the FY2018 Planning rows cites no dossier id. ENT-Q40 records that
    page (`CLAUDE.md`, Code) (85-12, pull request 85).
  - Under call 1, decision 32 covers six cells this head releases: the prior year of `Streets -
    Transportation` in FY2014 Q3 and Q4, 525, 0 and 525, held under
    `dept=phl_dept_streets_transportation` with `value_year` 2013. They equal the June 30, 2013
    count of `Streets` as the old pipeline read the FY2013 Q4 scan. S7-F adds the record if call 1
    stands (85-13, pull request 85). Closed by decision 33, as the pull request's own text says:
    "**Settled by the owner's answer to call 1:** with one Streets department, the six cells are the
    department's own prior year and no record leaves them out. S7-F still confirms the 525 when it
    reads the FY2013 Q4 scan." Pull request 88 confirmed it: "FY2013 Q4 page 45 prints 525 as the
    Streets `actual_total` of June 30, 2013, a Textract word at confidence 99.9".
  - Design section 5.1 says step 7 built `_title_findings` "as shown", while the sketch's messages
    are `f"prints {dates}"` and `f"prints {headings}"` and the code's are `"the title prints ...,
    not ..."` and `"the headings print fiscal years ..., not ..."` (85-14, pull request 85).
  - The command's spend test passes when `ocr --spend` spends only the first planned page (rule 2,
    L3, found in the fix diff). The command test archives the first envelope before it runs, and the
    two-file test calls `run_ocr` directly. With `cli.py` changed to pass `plan.ocr_missing[:1]`,
    the five changed test modules still pass. The command passes the whole of `plan.ocr_missing`
    today (86-1, pull request 86).
  - `CLAUDE.md` says the approved contract run "calls Textract once", while the executor tries a
    call up to three times while it raises `EffectError` (design section 4.3). One page, up to three
    tries (86-2, pull request 86).
  - Two `ocr --spend` runs planned before either writes can each ask for the same page. The
    create-only put keeps one envelope, and both calls are paid. Design section 4.3 says a page
    whose envelope exists is never asked for again, which holds for runs in turn (86-3, pull request
    86).
  - Two calls at once on one `TextractOcr` can return each other's body, since each call keeps the
    last body of the client's `before-parse` event. The command calls the adapter one page at a time
    (86-4, pull request 86).
  - `check_all` counts an OCR word source as used from the records alone, so an OCR record of a file
    read from its text layer would count as used. No record does this (86-5, pull request 86).
  - `datadesk crops` reads the text layer and draws with no turn, so a scan's page comes out on its
    side (FY2009 Q4 page 34: `'TABLE P-1': no line`). Shape 4 asks every crop to use the page's
    frame (86-6 and 90-8, pull requests 86 and 90). The crops and labeled pages of pull request 90
    were drawn by scratch scripts that call `PdfPlumberReader.render` with the records' turn.
  - `render` reports a page's size from its boxes, so a PDF whose crop box is smaller than its media
    box would give the envelope a size other than the image's. All 52 declared pages draw at the
    size they report (86-7, pull request 86).
  - `datadesk fixture` reads a scan's page from the word cache when it holds the page, so it writes
    a fixture after the envelope is gone, where its docstring says `KeyError` (86-8, pull request
    86).
  - `Turn` is an `IntEnum`, where `CLAUDE.md` asks for a `StrEnum` for closed lists. Call 8 of the
    pull request (86-9, pull request 86).
  - Two `TablePages` records of one file for two tables that name one page with two turns give two
    OCR pages of one number, and `merged_document` raises `ValueError` where a loader finding would
    be clearer. No record does this (86-10, pull request 86).
  - `parse_snapshot`'s `list` and `decode_ocr`'s reads are not tried again. `extract_words` tries
    its reads three times from S8-F (73-10 of pull request 73) (86-11, pull request 86).
  - `Page` refuses `bold` on an OCR page and not `size`. Textract gives no size, and the adapter
    sets none (86-12, pull request 86).
  - `render` refuses a turn on a page with glyphs as `EffectError`, which the port says may be tried
    again. `run_ocr` does not try a draw again, and no record turns a text page (86-13, pull request
    86).
  - A scan that waits skips the check that its withheld cells are printed. S7-I's `not_parsed`
    should keep `ocr_missing` apart in the same way (86-14, pull request 86).
  - `core/ocr.py` holds 119 lines against its estimate of 90, and `shell/cli.py` 498 against 246, 67
    more than at S7-C (`docs/progress.md`) (86-15, pull request 86).
  - Design section 15, step 6's text, still says `OcrNeeded` and `plan_ocr` wait for steps 7 and 8.
    It is history, and section 3.2 says neither is built (86-16, pull request 86).
  - `ocr --spend` prints each `wrote` line only after the last page, so a run that stops partway
    prints none of the envelopes it wrote, and no line counts the calls that `retried` made. A rerun
    plans only the pages still missing. The paid run's record comes from a listing of the bucket
    (86-17, pull request 86).
  - `CLAUDE.md` says `datadesk fixture` reads the archived PDF. For a scan's page it reads the
    envelope and never the PDF, and design section 11's paragraph on fixtures has the same gap
    (86-18, pull request 86). Pull request 87 put the envelope in `CLAUDE.md`'s line, and the
    design's paragraph still has the gap.
  - Design section 2.2 says "a turn is never silently passed over". A `[[table_pages]]` record with
    a turn, on a file with no OCR word source, loads and sends nothing to OCR. No record does this
    (86-19, pull request 86).
  - Each of the 48 turned pages draws 3,301 pixels wide for 792 points, since pdfium rounds
    3,300.0000000000005 up, and the decoder multiplies Textract's fractions by 792. So an x is short
    by one part in 3,301, at most 0.24 points at the right edge. The envelope holds no pixel size
    and no sha256 of the PNG sent, and an envelope is written once (86-20, pull request 86).
  - L5 still passes when an `Unreadable` OCR cell takes a reading that turns a letter into a digit
    (rule 2, found by Codex's read of the fix diff). With `apply_reading` calling `digits_kept` for
    OCR cells that lex as `Unreadable`, the L5 tests and their neighbours give 141 passed. Decision
    34 has since let a reading read a lone `O` or `o` as 0, so an L5 test through `assemble` needs
    a letter the rule still refuses, such as `O5` or a lone `B` (87-1, pull request 87).
  - Clause 8 on an OCR page has no test that fails without it (rule 2, found by the Fable read).
    With `confirms` in `apply_reading` made false, the kit and core tests give 975 passed, and the
    whole suite 1,817 passed. A test of an OCR join such as `1 37,332,523` would hold it, or the
    branch could wait for step 8 (87-2, pull request 87).
  - A null reading on a total withholds its edition, against decision 31. `checks/engine.py` gives a
    total with no value `rule.missing_total`. On FY2026 Q4 a null reading on `TOTAL ALL FUNDS` gives
    a failed gate and `ReleaseBlocked`. S7-F must settle this before it records a null reading on a
    total (87-3, pull request 87). Closed by pull request 88: "**Decision 31 in the engine.** A null
    reading on a total gave `MISSING_TOTAL`, which stopped its edition (follow-up 3 of pull request
    87). The engine now gives `MISSING_OPERAND` when a total's cell is `Unreadable`."
  - A lone `O` or `o` for a printed zero takes only a null reading, since clause 2 of section 16.2
    starts a number's body with an ASCII digit. Three cells print one: FY2008 Q1 page 40 Civil
    Service Commission `actual_other`, page 41 Register of Wills `adopted_other`, and FY2008 Q2 page
    40 Register of Wills `adopted_other`. This is the owner's call, before S7-F records them (87-4,
    pull request 87). Closed by decision 34, the owner's "Yes" to "Should a checked reading be
    allowed to read a lone O as 0?", which pull request 88 applied: "Clause 2 of design section 16.2
    now reads a `seen` of one `O` or one `o` alone as 0 ... Three readings use it."
  - A null row can be the canonical row of its subject. `vintage.py` picks the canonical row by
    period end and reads no value. A null reading in a `prior_*` or `adopted_*` cell of a Q4 scan
    makes the Q4 row canonical with no value, while Q1 to Q3 print the number. This is a publishing
    call before S7-I, read from the code and not run (87-5 and 88-4, pull requests 87 and 88). Pull
    request 88 counts 28 such null readings, all in FY2008 Q2, where FY2008 Q1 prints a number, so
    no null row publishes while FY2008 Q2 is withheld. Pull request 91 holds that with a test.
  - Design section 5.1 has three lines the diff did not bring up to date: `_LINE_NO` still reads
    `r"(?:\d{1,2}|I)"`; its note on the FY2010 blank variance cells says `MISSING_OPERAND` "never
    blocks", where they now block as `blank_cell` unless a note names them; and its comment `#
    scans, with a note only` beside `illegible_pages` is narrower than the code (87-6 and 88-11,
    pull requests 87 and 88). The `_LINE_NO` line also lacks the lone dash that pull request 88
    added.
  - The loader and the cell test clause 1 on different texts. `load_records` tests a reading against
    its whole `seen`, and `apply_reading` tests an `Amount` less its mark words. So a record that
    reads `$ 2.8 1` as `2.8` is refused at load and would apply to the cell, and `2.81` loads and is
    refused at the cell. No cut cell of the 52 scanned pages lexes with a mark. `docs/plan-notes.md`
    leaves it to step 8 (87-7, pull request 87).
  - A reading may add a sign to a cell that prints none (`29.1` read as `(29.1)`), as design section
    3.1 allows, and an `Unreadable` cell keeps a raised footnote digit in its text. Both are in the
    same note (87-8, pull request 87).
  - Two OCR words that overlap across the page never share a line, so a stacked word on a later scan
    would open a line of its own. No body line of the 52 pages splits (87-9, pull request 87).
  - No test reaches provenance for a `Dash`, `NotApplicable` or `Text` cell with words (the rest of
    68-13) (87-10, pull request 87).
  - Module sizes: `core/release/rows.py` 306 (estimate 180), `shell/cli.py` 566 (246),
    `shell/report.py` 217 (140), `assemble.py` 167 (140), `lex.py` 248 (230) and `lines.py` 133
    (120) (87-11, pull request 87).
  - A `HEADER_ILLEGIBLE` note whose `printed` is a space, or a fragment such as `inan`, still names
    its page, since the test is a substring. On a page whose two groups trade places, such a note
    binds by position and the swap passes the gate. The loader could refuse a blank `printed`
    (87-12, pull request 87).
  - A parse result whose table holds a `Blank` where the cut holds a word passes `check_all` and
    publishes a null row, since provenance returns early for a cell with no refs. Only a hand-edited
    parse shows it. Provenance could hold a `Blank` to a lane with no word (87-13, pull request 87).
  - A `BLANK_CELL` note with an empty reason loads and passes the gate, while a reading with one is
    refused. Hard rule 4 asks for a reason (87-14, pull request 87).
  - One `BLANK_CELL` note clears every blank cell of its column on its page that prints the same
    label, such as the two `Civilian` rows of FY2026 Q4 page 33 (call 6) (87-15, pull request 87).
  - A low-confidence OCR dash or `N/A` cannot take a null reading: `assemble` offers the reading to
    the mark before the floor. No cell of the 52 pages lexes as either (87-16, pull request 87).
  - Four scan cells with a word under the floor are `Unreadable` with `not_a_number`, not
    `low_confidence`: `O` on FY2008 Q1 pages 40 and 41, and `12B` and `o` on FY2008 Q2 pages 39 and
    40. `floored` keeps an `Unreadable` cell's own reason (87-17, pull request 87).
  - `run_fetch` still passes no notes to `plan_fetch`, though the note loader now exists (section
    4.2) (87-18, pull request 87).
  - The sheet test checks the ids a sheet returns, not what the PNG draws, so a sheet that drops its
    last crop passes (87-19, pull request 87).
  - `datadesk readings` reads each PDF once, with no retry, where section 9 asks for up to three
    attempts on an S3 effect error (87-20, pull request 87).
  - `_found_in` joins words with a trailing space, so a group regex anchored with `$` never matches
    on a page with no rule (87-21, pull request 87).
  - Two lanes with one caption in one group on a page with no rule bind one column, and the second
    is `column_unbound` (87-22, pull request 87).
  - `test_each_word_fixture_regenerates_byte_identical` covers the 116 text fixtures only. The 52
    OCR fixtures were written once, in `2a464c6` (87-23, pull request 87).
  - FY2008 Q2 City Planning Commission `adopted_total` confirms 63. FY2008 Q1 prints 53 for the same
    adopted cell, the row prints 49 + 4, and the first glyph has the filled shape that the null
    records call "5 or 6". It reads as a null reading. Of the 354 prior-year and adopted cells the
    two editions share, it is the only value that differs (88-1, pull request 88). Pull request 88
    says its first three "are of FY2008 Q2 alone, which decision 5 withholds, and settle at your
    look at its sheet." Closed by decision 36: the confirming reading goes, and the owner's
    correction reads the cell as 53 (`docs/plans/fy2008-q2-readings.md`).
  - The seven "other digits" reasons. Each disputed glyph is filled like the 33, and Textract's
    number ties its row in all seven (442 + 144 = 586, 2,425 + 78 = 2,503, 7,508 + 166 = 7,674, 54 +
    2 = 56, among them). The true reason is that the crop cannot be read with confidence. District
    Attorney `prior_total`'s reason names the last digit, and the first is the one in doubt (88-2,
    pull request 88).
  - Which FY2008 Q2 cells are null follows the eye, not the page. 15 of the 40 nulls are on words at
    or above the floor, 213 other such words with a 5, 6 or 8 on the same two pages have no reading,
    and eight confirmations that hold a 5, 6 or 8 carry the same doubt. No null was chosen to tie a
    sum (88-3, pull request 88).
  - `label_printed` on a scan is Textract's words. `Hith` for `Hlth` in 190 release rows, and no
    dash in `Streets Sanitation` (14 editions), `District Attorney Total` (13), `Police Total` (24)
    and `Fire Total` (26), where the pages print one. Design section 2.2 defines the field as "the
    label's words", so the code holds to it. Whether a scan's label should carry the page's spelling
    is the owner's call (88-5 and 90-6, pull requests 88 and 90). Pull request 90 lists the released
    spellings: `Sherlff` in FY2008 Q1, `Off. of Behavioral Hith/Mental Retard. Svcs.` in 13
    editions, `District Attorney Total` without the hyphen in 7, and `Off. of Supportive Housing` in
    17 where the page prints `Off.of`.
  - City Representative's 12 prior-year zeros of FY2009 Q1 to Q4 release, dated June 30, 2008, when
    P-1 printed only the combined `City Rep. / Commerce` row. Decision 23 withheld Aviation's like
    zeros. The owner's call under decision 32 (88-6, pull request 88).
  - C5's wrong-record test uses one quarter-turned scan. A planted branch that ignores the record of
    an upright scan passes it. The parser reads no turn (88-7, pull request 88).
  - The registry spelling test compares normalized text, so an official name that no grid prints,
    such as `PERSONNEL`, passes (88-8, pull request 88).
  - Three moves between rows with no page note: Clerk of Quarter Sessions into the First Judicial
    District at FY2011 Q2, the Mayor's offices of Arts and Culture and of the Inspector General at
    FY2010 Q1, and Capital Program Office at FY2010 Q1. Each row keeps its own entity and prints its
    own prior year, so no key, entity or withheld record changes (88-9, pull request 88).
  - The 12 `BLANK_CELL` reasons say a person saw the blank. The Build agent saw it, and the cells
    are blank on the page (88-10, pull request 88).
  - `lex.py` holds 251 lines against 230 and `checks/engine.py` 374 against 270 (`docs/progress.md`)
    (88-12, pull request 88).
  - For S7-H: the four FY2013 editions print prior-year Other counts that differ from FY2012 Q4's
    actuals in 27 rows, such as Human Services 48 against 830. Their sums tie, so it reads as the
    City's restatement (88-13, pull request 88). Corrected on December 29, 2026: it is no
    restatement, and the rows are 30. Each of the 30 counts is the one of June 30, 2011, a year
    early, and every General Fund count is the one of June 30, 2012. A restatement would not give
    the count of a year before in every row and leave the General Fund alone (QPOS-Q41).
  - C2's test holds no exact set of results for each named null cell (rule 2, found in the fix
    diff). It requires at least one result that reads the null cell and each such result
    `missing_operand`. With the District Attorney's `civilian_plus_uniform` result for `prior_total`
    dropped, it still passes. The `all_funds_total` sum of TOTAL ALL FUNDS' adopted total does not
    read `adopted_other`, and set to `pass` in memory it leaves the test passing too (89-1, pull
    request 89).
  - An acks folder whose dataset the catalog lacks is read and never matched, so its acknowledgments
    stop no gate. A stale acknowledgment under `qcmr_postions` gave a passing gate with no finding
    (89-2, pull request 89).
  - `proof_of` compares an operand's `Decimal`, so a gate whose total printed `9` gives
    `acknowledged` to a report that prints `9.0`, where `match_acknowledgments` reports a mismatch
    (89-3, pull request 89).
  - `load_legacy_acks` reads an old residual through a float: `-8.9999999999999999` reads as `-9.0`,
    and `.nan` reads as `NaN` and later raises `InvalidOperation` (89-4, pull request 89).
  - An old record's cut page 0 resolves to the last page of the run (`table.pages[n - 1]`), and a
    negative page raises `IndexError` (89-5, pull request 89).
  - `render_acks` writes strings with `json.dumps`, so a reviewer name outside the Basic
    Multilingual Plane becomes a surrogate pair that `load_acks` refuses as `acks_not_toml` (89-6,
    pull request 89).
  - QPOS-Q17 says the sums of FY2008 Q2's two null totals are `missing_operand`, where
    `fund_split_prior` of TOTAL ALL FUNDS has no instance, since all three of its cells are null
    readings (89-7, pull request 89).
  - No test pins Fire's `civilian_plus_uniform` PASS of FY2008 Q2 (2,425 = 2,315 + 110), the
    evidence that settles the old pipeline's twelfth residual (89-8, pull request 89).
  - `test_each_held_report_passes_its_gate_but_fy2008_q2` skips the 50 text editions as well when
    the R2 settings are absent, where the test it replaced checked them offline (89-9, pull request
    89). Since decision 36 the test is `test_each_held_report_passes_its_gate`.
  - `datadesk acks migrate` reads the positions file's record shape alone. The old cash and
    collections files give `legacy_bad_value` and `legacy_wrong_type`, and design section 8.4 speaks
    of 215 records (89-10, pull request 89). S9-D reads the collections file.
  - A check set that matches no table and holds a `CellsEqual` that ran gives the message "none of
    its checks ran" (89-11, pull request 89).
  - Decision 35's row says "S7-G's crops show the digits as Textract read them". For City Planning
    Commission's 63 the build says it cannot tell a 5 from a 6. The sentence sits after the mark, so
    it is not given as his words. Cut it at the cleanup (89-12, pull request 89). Closed by the
    pull request of `docs/plans/fy2008-q2-readings.md`, which cuts the sentence.
  - `CLAUDE.md` and design section 8.4 now say a person reviews each proposal against the page, and
    section 9 says the owner acknowledges after reading the page, while the six files name `S7-G` as
    reviewer (call 1) (89-13, pull request 89).
  - Calls 1 to 4 are not recorded in `docs/deviations/step-07.md` as choices of the build (89-14,
    pull request 89).
  - No test runs `datadesk acks migrate` through `main`, as the other commands' tests do (89-15,
    pull request 89).
  - Two loose sentences: design section 5.1 says the six acknowledgments key on `all_funds_total`
    and a `fund_split_*` check, where FY2008 Q2's keys on `fund_split_actual` alone, and the
    deviations say "the four of FY2008 Q1, Q3 and Q4", where three acknowledgments cover four
    failures each (89-16, pull request 89).
  - urllib3 probes IPv6 at import, which gives a pytest-socket warning in shell tests. It was there
    before this pull request (89-17, pull request 89).
  - `shell/cli.py` holds 619 lines against 246, `shell/gather.py` 158 against 110 and
    `core/checks/run.py` 172 against 150 (89-18, pull request 89).
  - The mechanism table of design section 13 has not followed `coverage.tsv` since S7-E. QPOS-Q17 is
    now `DATA:ReviewedReading` and QPOS-Q20 `run_checks` (89-19, pull request 89).
  - 67-1 stays open: the operands of an expectation name no table. The step 8 plan takes it up
    (89-20, pull request 89).
  - Three checks of the evidence files are looser than the files (rule 2): the `same_value` prints
    check accepts the old or the new text, so `O` passes for Civil Service, where the page prints
    `0`; the bracket check accepts any set of digits that holds the old and new texts, so `[59]`
    passes for Atwater Kent's `[56]`, and widening `[56]` to `[568]` passes too; and a crop's
    `band_box`, `zoom_box` and `turn` are unchecked, so boxes set to `1,1,5,5` and a scan crop's
    turn of 90 set to 0 pass. In the 61 committed lines each band and zoom box holds its cell box
    (90-1, pull request 90).
  - The released test builds its rows with `rows_of`, not `plan_release`. S7-I's pinned release
    files must hold none of the 48 older withheld cells. Nested under it: no test holds the Fire
    line's `note` and `read_by` to the owner's reading; restoring the agent's note and `read_by`
    passes (90-2, pull request 90). The first half closed by pull request 91:
    `test_no_file_of_the_plan_of_the_76_tables_holds_a_withheld_cell_or_a_row_of_fy2008_q2` reads
    the rows of the Parquet and CSV files of `plan_release`. The Fire line's half stays open.
  - A resolved line's `entity_id` is never read (90-3, pull request 90).
  - Design section 8.3 says the baseline holds "each old `value_text` as printed". It holds the old
    release's text, misreads included, as Fire's 2,426 shows (90-4, pull request 90).
  - A withheld line in FY2008 Q2 would escape both P1 tests, since that edition does not release.
    None exists (90-5, pull request 90).
  - The rows file cannot swap two departments in one edition, since the schema refuses a key used
    twice. A test of a one-edition swap would need another way in (90-7, pull request 90).
  - `test_an_edition_that_waits_for_ocr_is_left_out_and_the_others_release` parses each job's file
    but not its word keys. A mutant of the OCR key selection that drops a page number from every
    later scan once one scan lacks it blocks five more editions, and the test still passes. The
    test should parse each job from its own `word_keys`, as `run_parse` does. From Codex's read of
    the fix, under rule 2 (91-1, pull request 91).
  - A superseded file's parse passes its gate when the index's current file has no parse, so its
    rows would release in place of the current file's. No index holds a superseding version, and
    `plan_parse` plans current versions only (91-2, pull request 91).
  - `core/checks/run.py` holds 202 lines against 150, and `shell/report.py` 218 against 140
    (91-4, pull request 91).
  - `BlockedEdition` carries no reason, so the reason FY2008 Q2 is withheld lives in a dataset
    note. A reason on the manifest's withheld entry would change the manifest's shape, which the
    reader of step 13 reads (91-5, pull request 91).
  - `docs/plan-notes.md` says S7-I moved 67-3 to the step 8 notes, and 72-4 and 73-21 to the step
    13 notes, by shape 14 of `docs/plans/step-07.md`. Shape 14 places 67-1, 73-10, 73-14, 73-20
    and 73-1 only, and `docs/deviations/step-07.md` says the build placed the other three. From
    the Fable read (91-6, pull request 91).
  - `docs/deviations/step-07.md` says `render_plan` prints each note "after the dataset's counts".
    It prints every dataset's notes after every dataset's counts, which is the same with one
    dataset. From the Fable read (91-7, pull request 91).
- **Follow-ups of the FY2008 Q2 readings** (December 11, 2026). Pull request 93, which builds
  `docs/plans/fy2008-q2-readings.md`, found these and did not fix them. An id such as 93-4 is
  follow-up 4 of pull request 93. The first two are under rule 2 and were found after the fix
  round.
  - `test_an_unused_correction_is_an_unused_record` gives `unused_records` the used ids itself.
    With `check_all` counting every reading and correction of the edition as used, an orphan
    correction planted on FY2008 Q2 leaves its gate passed, and 73 tests of the three files that
    hold R6 still pass. The test should reach `unused_record` through the edition's check. From
    Codex's read of the fix, under rule 2 (93-1, pull request 93).
  - `test_the_sheet_draws_a_correction_with_its_reader` compares whole sheets after a change of
    each caption field, and a change of `read_by` changes the sheet's width. With "read by <name>"
    cut from the drawn caption after the width is set, the six tests of
    `test_readings_command.py` pass. From Codex's read of the fix, under rule 2 (93-2, pull
    request 93).
  - `correction_ok` compares the two numbers alone, so a reading may add a `%` or a `$`: `63` to
    `53%`, `$53` and `$53%` pass, and a count cell takes `53%` as 53. No record does this (93-3,
    pull request 93).
  - The records loader gives a file's readings and corrections by kind, in the order the file
    first names each kind. Design section 2.2 says "[[reading]], then [[correction]]" and the
    `EditionRecords` docstring "in file order", and a file that names a correction first holds to
    neither. The order sets the sheet's order alone (93-4, pull request 93).
  - Design section 2.2 lists the fields of `EditionRecords` as `word_sources`, `readings`,
    `dash_rules`, `notes` and `table_pages`, and the code's are `word_sources`, `table_pages`,
    `notes` and `readings`. From before pull request 93 (93-5, pull request 93).
  - The crop test accepts a `band_box` and a `zoom_box` that miss the cell, as 90-1 found of the
    other lines. City Planning Commission's corrected line passes with both at `1,1,5,5` (93-6,
    pull request 93).
  - Design section 8.3 says "No row is written for a cell that is not an `Amount` yet", and the
    release writes a row for a blank cell and for a null reading, 40 of them in FY2008 Q2. From
    before pull request 93 (93-7, pull request 93).
  - The comment above `CORRECTIONS` in `packages/checkedtables/tests/test_lex.py` restates the
    loop below it (93-8, pull request 93).
  - `docs/deviations/step-07.md` says "Four of R7's five tests fail" with `unproven_correction`
    out of `check_all`. R7 names six tests, and four fail and two pass. From the Fable read (93-9,
    pull request 93).
  - Words the pull request left behind. The docstring of `correction_ok` says `seen` is less the
    mark words, which holds where `apply_reading` calls it and not in the loader. Design section
    8.3 and `core/release/proof.py` say `ocr_arithmetic` is an OCR value "with no reviewed
    reading", and the code tests `Reading.DIRECT`. `CLAUDE.md` says `datadesk readings` draws the
    pages a `[[reading]]` names, and it draws a correction's page too. Shape 6 of the plan says a
    corrected row has "the reading's number as `value`", and the release multiplies it by the
    measure's scale. From the Fable read and the fix round (93-10, pull request 93).
  - A cell that prints a mark word can take no correction: `correction_ok("63 *", "53")` is false,
    so the loader refuses the record before `apply_reading` drops the mark. It fails closed, and
    no known page needs it. From the Fable read (93-12, pull request 93).
  - FY2008 Q2 publishes 42 values as `unchecked`. 38 of them are direct OCR reads, and 20 of
    those print a 5, a 6 or an 8. Of its 446 `ocr_arithmetic` values, 171 print one. The plan's
    sixth call and 88-3 cover them. From the Fable read, recounted by the Build session (93-13,
    pull request 93).
  - `core/checks/run.py` holds 233 lines against 150, `core/release/plan.py` 305 against 210,
    `shell/loaders/records.py` 227 against 97 and `shell/report.py` 227 against 140 (93-14, pull
    request 93).
- **Follow-ups of the Budget in Brief obligation history** (December 14, 2026). Pull requests 97,
  98 and 100, BH-C to BH-E of `docs/plans/bib-obligation-history.md`, found these and did not fix
  them, and BH-F carries them here. An id such as 97-4 is follow-up 4 of pull request 97, and an
  id such as F-1 is BH-F's. The first seven are under rule 2.
  - H6's new rule loses two cases the old test caught. With Board of Ethics given the parent
    Aviation from FY2027, or Disposal given both parents in FY2026, the H6 tests pass. A fix holds
    every active parent of every filed entity to the rule and refuses overlapping parent years.
    From Codex's read of the fix, under rule 2 (97-1, pull request 97).
  - H7 accepts swapped change columns, since the three print one caption and the test takes their
    order from the binding it tests. H9's differences in BH-D catch the swap, and so does H15's
    labeled test. From Codex's read of the fix, under rule 2 (97-2, pull request 97).
  - H7 does not check the caption the binding keeps: with `prior_adopted` matching only
    "Obligations", the kept caption is "Obligations" and the H7 tests pass. From Codex's read of
    the fix, under rule 2 (97-3, pull request 97).
  - For a line it names, H12 compares the printed text and not the parsed amount, so a named cell
    whose amount changes and whose text does not passes H12. H13 fails on it. From Codex's read of
    the fix, under rule 2 (98-1, pull request 98).
  - H10 asks that the owner see a 200 dpi crop of each failure, and the notes and
    acknowledgments still name the BH-D and BH-E builds as the readers. The nine block crops went
    to him on December 13, 2026, and `docs/evidence/crops/bib_history.tsv` names the 17 pages of
    every blank-cell note and acknowledgment for his reading before the release. Under rule 2 in
    kind (98-5, pull request 98).
  - No test held that the Commerce correction of FY2014 p73 is the owner's. BH-F's
    `test_the_corrected_cell_is_the_owner_s_reading` now holds `read_by = "owner"` and
    `read_on = 2026-12-14`, and fails with `read_by = "Textract"`, so this one is closed. From
    Codex's read of the correction, under rule 2 (100-1, pull request 100).
  - No test holds Legal Services' dated parents, Finance through FY2012 and the Managing
    Director's Office from FY2013 (FY2014 p75 note (2)). With the old undated parent back, the
    scans, names, rows, checks and registry tests pass. From Codex's read of the fix, under rule 2
    (100-3, pull request 100).
  - The `CAPTIONS` comment in the H7 test says every column prints a year. Only the stated columns
    print one (97-4, pull request 97).
  - `link_departments` raises `KeyError` on the Water grammar of design section 5.2, whose valued
    opener is keyed `("category", "label")`. It matters to the first supplemental-table caller
    (97-5, pull request 97).
  - Losing the final title silently drops the end of the table. Without the word "History" on
    FY2027 p88, the parse is `Parsed` on pages 81 to 87 with no grand total and no BLOCK. No held
    book does this (97-6, pull request 97).
  - The BIB-Q33 coverage entry got ahead of its test in BH-C. H16, which pins the measures,
    landed in BH-D (97-7, pull request 97).
  - `BIB.md` says that from FY2016 each page number prints 3 below its place in the file, where
    the offset is 14, 8, 4, 4 and 2 in FY2016 to FY2020. It also says each column prints a year,
    where only the stated columns do (97-8, pull request 97).
  - `test_each_word_fixture_regenerates_byte_identical` now skips unless
    `DATADESK_HELD_BIB_PDFS` is set too, where design section 11.1 says it skips only when
    `DATADESK_HELD_PDFS` is unset (97-9, pull request 97).
  - BH-D's notes would have turned the BH-C blank-cell test red. Pull request 98 made the test
    parse with no notes and kept its assertion, so this one is closed (97-10, pull request 97).
  - The alias file's header was false for four headings that resolve to Unknown in the scans.
    Pull request 100 rewrote the header, so this one is closed (97-11, pull request 97).
  - `bib_history_departments.tsv` files FY2009's "City Representative/Commerce" as "the group of
    the two", and `groups.toml` gives that group three members, Aviation the third (97-12, pull
    request 97).
  - A sentence of pull request 97's text said BH-D's `RowDifference` must leave heading rows
    out. It need not, and the sentence was cut (97-13, pull request 97).
  - An acknowledgment with an empty `reviewed_by` loads (98-2, pull request 98).
  - `test_no_withheld_reason_prints_a_cell_it_withholds` misses an amount followed by a comma,
    since its lookahead `(?![\d,])` takes the comma as part of the number. The committed reasons
    leak nothing (98-3, pull request 98).
  - No test holds the two FY2009 notes' heading to page 77, and the old wording passes every
    test (98-4, pull request 98).
  - The ten withheld records of pull request 98 have no entry in `docs/deviations/step-11.md`,
    as step 7 recorded its two (98-6, pull request 98).
  - "The ten seams" is false of the data, in `docs/progress.md` and in the name
    `test_the_withheld_cells_are_the_prior_years_of_the_ten_seams`: the catalog held ten records
    of six seams (98-7, pull request 98).
  - The FY2009 general-fund acknowledgment says the adopted budget "prints every digit", and
    4,031,712,000 ends in three zeros. The true ground is that the budget is the sum of the
    departments' Totals (98-8, pull request 98).
  - The docstring of `_Note` in `shell/loaders/records.py` says a blank cell's note "names its
    row", and 13 of the 20 blank-cell notes of pull request 98 name none (98-9, pull request 98).
  - The FY2022 withheld record's reason says note (3) of the FY2021 book "files" FY2020 under
    Office of Education. The note says the office was formerly known as that, and the FY2020
    book's p79 is firmer (98-10, pull request 98).
  - A question for the owner: the old ids that name another entity than the new key are mapped
    in test code (`RENAMED` and `PAGED` in `tests/test_bib_history_names.py`), not as resolved
    lines, where H13 asks for a line for each difference (98-11, pull request 98).
  - `correction_ok("63%", "53")` holds, so a correction may drop a percent sign. Section 16.4
    says a correction changes look-alike digits or drops a lead point "and nothing else" (100-2,
    pull request 100).
  - Fact 10 of the plan names two failures of FY2012's grand total, and there are three, which
    `SCAN_FAILURES` pins (100-4, pull request 100).
  - BH-D's note in `docs/progress.md` still says the scans stop `datadesk check`, and BH-E's note
    after it says what holds now (100-5, pull request 100).
  - H14's row in the plan names ten of the sixteen tests in `tests/test_bib_history_scans.py`
    (100-6, pull request 100).
  - `docs/deviations/step-11.md` says "Seven aliases join for spellings only the scans print".
    Five of the seven print in FY2009 or FY2010 as that year's name (100-7, pull request 100).
  - The comment above `SEAMS` in `tests/test_bib_history_rows.py` says each side is a text book,
    and five seams now take a scan's page (100-8, pull request 100).
  - The owner's general rule of decision 41 reaches cells outside pull request 100, such as the
    40 null readings of FY2008 Q2. Each needs its own crop and his reading (100-9, pull request
    100).
  - R3 of `docs/plans/fy2008-q2-readings.md` still names
    `test_a_correction_of_an_unreadable_cell_is_refused`, which BH-E replaced with
    `test_a_correction_of_an_unreadable_cell_gives_a_corrected_amount`. From the hub session
    (F-1).
  - That test turns "6.3", unreadable for its decimals in a count column, into the fractional
    count 5.3. It sits beside 100-2's percent sign as a case section 16.4 does not name. From the
    hub session (F-2).
  - `datadesk crops` draws no row band on a scan. It reads the text layer alone, so a scan row
    with a `page_label` stops with "no line" (FY2012 p82, "Total, General Fund", December 14,
    2026), and the scans' rows of `docs/evidence/crops/bib_history.tsv` name their page alone. It
    could read the archived OCR envelope, as `datadesk fixture` does (F-3).
  - `parsed_rows` in `tests/test_bib_history_names.py` repeats `rows_of` of
    `tests/test_positions_release.py` with no cell withheld. A parameter of `rows_of` would join
    the two (F-4).
  - Follow-up 100-8 above says "five seams now take a scan's page". `SEAMS` has three seams with
    a scan year, on five pages (F-5, the Fable read of pull request 101).
  - The comment above `RESTATED` in `tests/test_bib_history_release_plan.py` cites fact 11, which
    counts 261 rows for FY2026. The pin, 263, is the baseline's count (F-6).
  - The comment above `parsed_rows` in `tests/test_bib_history_names.py` says the release
    withholds Sanitation's cells. It withholds 25 of the 30 labeled on FY2026 p85 and 10 of the
    35 on FY2027 p88 (F-7).
  - No test of pull request 101 reads `SHA256SUMS` of the two-dataset plan. The read-back of
    release `2026.12.14` checked it (F-8).
  - `docs/evidence/crops/bib_history.tsv` fills `row` with `first` on the 15 rows with no
    `page_label`, and labels two grand-total rows, where `CropRow.row` is documented as a
    department row that is no total. `datadesk crops` accepts both (F-9).
- **Follow-ups that the 40 blank cells of FY2008 Q2 settle** (December 15, 2026). The pull
  request of `docs/plans/fy2008-q2-blank-cells.md` (decision 42) settles these earlier
  follow-ups for FY2008 Q2, or in part.
  - 87-5 and 88-4: no cell of FY2008 Q2 holds a null reading, so none of its 28 prior-year and
    adopted null rows can be a canonical row with no value. `vintage.py` did not change, so a
    null reading in such a cell of another edition would raise it again.
  - 88-2: each of the 40 reasons spells the sum that gives the cell its value, or names the
    three other reports of FY2008 with their pages and the figure, and
    `test_each_reason_of_the_forty_spells_a_passing_sum_or_the_three_other_reports` holds each.
  - 93-7, for FY2008 Q2: its 40 rows of a null reading are gone. The 12 blank rows of FY2010
    still contradict design section 8.3's "No row is written for a cell that is not an `Amount`
    yet".
  - 93-13: no row of FY2008 Q2 is `unchecked`. Its 600 are 393 `ocr_arithmetic`, 95
    `arithmetic` and 112 `acknowledged`. The direct cells that print a 5, a 6 or an 8 are 88-3's.
  - 100-9, for FY2008 Q2: the 40 cells take values, seven of them as his corrections, and he
    looks at the edition's sheet before the release.
  - 93-6 and the third check of 90-1:
    `test_each_resolved_line_names_one_crop_of_its_page_in_the_city_s_file` requires each crop's
    `band_box` and `zoom_box` to hold its `cell_box` and its `turn` to be the records' turn, and
    `test_a_crop_that_misses_its_cell_is_refused` refuses both boxes at `1,1,5,5` and a turn of
    90 set to 0. The first two checks of 90-1 stand.
  - 89-7 and the first half of 89-16: the QPOS-Q17 line of `coverage.tsv` no longer speaks of
    `missing_operand`, and FY2008 Q2's acknowledgment keys on `all_funds_total` and the
    `fund_split_*` checks, as design section 5.1 says.
  - 88-3 stands in part. No cell of FY2008 Q2 is null, and each of the 40 has a record whose
    reason names its ground. 194 other cells of the table whose words hold a 5, a 6 or an 8 are
    `direct` with no record, and a passing check reads each. A tie does not prove digits
    (design section 8.3), and the confirming readings that hold one did not change.
- **What the 43 signed cells leave** (December 21, 2026, decision 49,
  `docs/plans/signed-scan-cells.md`). The owner signed P09, P42 and P44 later that day (decision
  50). The follow-up on P40, P41 and P48 of FY2008 Q1's Table O-3 is closed: he signed them on
  December 22, 2026 (decision 54), and the sums that read them pass.
  - Closed by `panel-fy2008/d-records`: P07, City Treasurer's projection against adopted in Table
    O-2 of FY2008 Q2 (Textract `.`), and P08, Human Relations Commission's (`+`). The panel reads
    each as 0 and grades it `proven`.
  - 100-2 changes: section 16.4 no longer says a correction changes look-alike digits or drops
    a lead point "and nothing else" (decision 49). `correction_ok("63%", "53")` still holds,
    and `correction_ok("63%", "63")` does not.
- **What the FY2008 cash cells leave** (December 21, 2026, decision 50,
  `docs/plans/fy2008-cash.md`).
  - Three cash cells take the panel's records, each `uncertain` (entry 180 of
    `docs/deviations/step-08.md`). The owner had left them blank, all of FY2008 Q1: A009,
    Sales Tax in October (Textract 11.8, the old release 11.6), A013, Business Privilege Tax in March
    (23.6 in both), and A063, Debt Service-Long Term in April (3.6 in both). Astra could not decide
    between a 6 and an 8 in A009 and A063, and the sums pass with either value of A013. A cleaner
    copy of the report would settle them, or the figure in another report.
  - The other two he signed, A056 and A107, and the May cell of Locally Generated Non-tax in FY2008
    Q2 are untested readings since December 22, 2026 (decision 51), and A054 is `arithmetic` with
    A056 in.
  - Closed by `panel/d-release`: A015, Business Privilege Tax in October of FY2008 Q1, is
    `arithmetic` with A009 in (entry 181).
  - Follow-ups 2, 3 and 10 of pull request 119 are closed: two corrections in one sum no longer prove
    each other, a text that reads as no number needs an exact pass or its kept digits, and design
    section 16.4 says what a pass under a tolerance proves (shape 0).
- **What the untested readings leave** (December 22, 2026, decision 51,
  `docs/plans/untested-readings.md`). Follow-ups 1, 3, 4, 5 and 7 of pull request 120 are closed
  here. Its follow-ups 2 and 6 stand.
  - Closed by `panel/d-release`: the docstrings that list the kinds of reading in
    `checkedtables/checks/engine.py`, `core/release/provenance.py` and `core/release/rows.py` name
    the untested reading and the panel's.
  - A111, the FY2008 Q2 twin of A030, still says "The crop shows 3.810.1 as drawn". Codex's review
    of December 22, 2026, after the owner's yes, found A030's claim, and the hub allowed the
    rewording of A030 alone (entry 130 of `docs/deviations/step-08.md`). A111's line leaves both
    separators open, so the test holds its claim only because `3[.,]810[.,]1` covers 3.810.1.
  - `datadesk crops` cannot read `docs/evidence/crops/qcmr_resolved.tsv`, whose header is not the one
    it asks for, so a new row of that file is drawn by hand.
- **What the 45 signed cells leave** (December 23, 2026, decision 54,
  `docs/plans/fy2008-q1-o3-cells.md`). The reviews of pull request 123 found the first five, and
  its build and runs the rest.
  - Nothing in the release tells a reader which signed cells have ink that a blind read left open.
    For 38 of the 45, `ink` of `docs/evidence/signed/fy2008_q1_o3_cells.tsv` says `unsettled`. Their
    rows say `reviewed` or `corrected` and `arithmetic`, as the other 7 do. Clause 9 of design
    section 16.6 gives a signed cell no grade, and whether the panel reads one again is the last of
    the four things that section leaves open.
  - Entry 144 of `docs/deviations/step-08.md` does not say what the reworded reasons drop. At
    `f09d0e1` the reason of each of the 45 told of a blind read, and three gave its other number: P40
    6,820,986, P41 24,600,108 and P48 6,722,009. No reason tells of one now, and the git history alone
    keeps those sentences.
  - Entry 145 and the plan's fourth call name three cells that a `WARN` sum alone reads, F020, F021
    and F032. There are five, with the corrections F017 and F025, as fact 5 of the plan and
    `test_every_sum_that_reads_a_signed_cell_passes_exactly` say.
  - Row 54 of design section 16 does not say that the owner's message of decision 52, that he cannot
    "reliably weigh in" on tricky cells, came after his yes to the 45, on the same day.
  - `docs/deviations/step-08.md` says that the eight he did not sign "that day" kept their null
    readings. He signed P09, P42 and P44 later that day (decision 50).
  - Two cells of FY2008 Q2's Table O-3 look misread. Sheriff's overtime actual of FY2007 is read as
    2,936,803, where FY2008 Q1 and ten later reports have 2,938,803, and that report's own citywide
    overtime sum in `actual_fy1` is off by 2,000. Civil Service Commission's overtime actual of
    FY2005 is read as 716, where FY2008 Q1 and two later reports have 718. Closed by
    `panel-fy2008/d-records`: the panel gives 2,938,803 and 718, each `agreed`.
  - `run_parse` decodes the words of a file again for each table it parses, 551 jobs over 95 files.
  - `test_each_untested_cell_passes_its_row_and_its_column_at_both_values` keys results before it
    compares them, so a result given twice would not show.
- **What the panel's blind reads leave** (December 23, 2026, decision 52,
  `docs/plans/panel-readings.md`). Codex's review of pull request 124 found each.
  - 124-8: `Printed.faint` of `tests/test_panel_reads.py` takes an OCR confidence of 0 as 100, so a
    number read at 0 would count as sure when the held test draws the score cells again. The review
    found no such number in the fixtures.
  - 124-10: `collect` takes a key that gives one cell two numbers. It then writes that cell's read
    twice, and the file no longer loads. Found by the read of the fix.
  - 124-11: The rows of design section 12.3 add up to 25 lines more than the totals of section 12.4,
    10 in the core and 15 in the shell, as they did before this piece. Found by the read of the fix.
- **What the panel rule and its score page leave** (December 23, 2026, pull request 125,
  `docs/plans/panel-readings.md`). Codex's review found each.
  - The rule reads a point before three digits as a comma in a column of whole numbers, and
    `ink_text` does not. So `docs/evidence/panel/reads/ink.tsv` holds `none` for the 20 score cells
    whose text has such a point. The mend would move those 20 rows, then the score page, and so his
    approval, so piece 3 of `docs/queue.md` leaves it (`docs/plans/panel-fy2008.md`).
  - The share of the uncertain cells on the score page is rounded in the caller's decimal context.
    Under another rounding mode a share that is not exact can differ in its last digit. The share
    of the page, 99 of 99, is exact.
  - When a model has no read file, `datadesk panel score` and `datadesk panel decide` name only the
    models with no file. They leave out a model whose file is empty and a classifier with no file,
    where design section 4.2 says that each names every reader whose reads are missing.
  - The score page treats every `Decision` that is not `Decided` as a `NoCandidate`, with no
    `assert_never`. If `Decision` takes a third member, `ty check` still passes.
  - The page counts the cells with one same wrong value from every model by the text that names each,
    which holds eight characters of the file's sha256. Two cells that differ only after those
    characters would count as one. The text of each of the 600 score cells is different. Found by the
    read of the fix.
- **What the panel's grades leave** (December 23, 2026, decision 52, `docs/plans/panel-readings.md`).
  Codex's review of pull request 126 found the first four.
  - The note on uncertain rows takes its two counts from the read files and the records as they are,
    and the approval names the page alone, which gives neither count (decision 58). When a read file
    changes after his yes, the note can give another count, and only the tests catch it.
  - A row that a held edition keeps from an earlier release takes the other candidates of its record
    as it is now, so after a changed reading it can list its own value. The fix comes before a
    release that changes a panel reading. Piece 3 of `docs/queue.md` changes none that is published.
  - An edition kept from an earlier release has no line in the checks file, so the note that names
    each failing sum that reads an uncertain row leaves out its sums (decision 57). Such an edition
    keeps its uncertain rows, and their `ack_ids` still name the records.
  - `approval_problem` counts any words in `approval.tsv` as a yes, even "No". The root writes the
    file only after the owner's yes.
  - A `panel_proven` cell with no record raises `KeyError` in `refused_panel_readings`, so the gate
    gives no report. No parse gives such a cell.
  - The panel has not read 204 of the 269 cells that the owner signed. He wrote on December 23, 2026
    that he "was probably just signing off on whatever was presented" (decision 55). A blind read of
    the 204 would list where the panel differs, and clause 9 keeps his record until he says
    otherwise. It is offered to him and in no piece of `docs/queue.md`.
- **What the headings and the second batch leave** (December 24, 2026, pull request 128,
  `docs/plans/panel-fy2008.md`). Codex's review found each.
  - `collect` writes a new read over the held one of the same cell and run, and does not ask whether
    `runs.tsv` lists the call that gave the held one. So a key damaged to give a cell of a finished
    call to a new call replaces a finished read.
  - `EditionNote` compares the words of a heading note by their spaces, so it takes `FISCAL  2008`,
    with two spaces, for a `printed` of three words.
  - `before_the_panel` puts back a null reading that `batch_cells.tsv` names only where the cell
    still has a record. When the records file has lost that record, the cell comes back with none and
    nothing is refused.
  - `collect` compares the prompt of a call's folder when it collects. A prompt that was changed
    during the call and then put back does not show.
- **What the reads of the second batch leave** (December 24, 2026, `docs/plans/panel-fy2008.md`).
  - A safeguard of Opus 5.6 stopped 1 of 86 calls, twice, over crops of printed numbers. The other
    run of Opus read the same 19 cells. It can stop a call of a later batch too, and decision 56
    covers the one call alone.
  - `claude_answer` checks which model wrote the last message and takes the text of the `result`
    event, and it does not compare the two. No log of the 86 calls differs.
- **What the records of the second and third batches leave** (December 24, 2026,
  `docs/plans/panel-fy2008.md`).
  - The raw logs of the panel's calls are in a git-ignored folder on the owner's computer and
    nowhere else. Git holds the reads that `collect` took from them. Archive the logs.
  - The check of the failing sums cost 277 Codex credits and read all five numbers that the sums
    point to as held. A plan for another table should pick the cells of its second pass straight
    from the sums. Nothing of FY2008 Q2 is read again.
  - Answered on December 24, 2026: whether one run of each model does as well as two. By the
    reviewers' reruns the first read of each model settles about as many cells of FY2008 Q2 and
    loses one proven number of 166.
  - A number whose every digit some reader read, and that no reader read whole, is no candidate.
    22,978, the year-to-date actual of total positions in Table O-3 of FY2008 Q2, is one. Allowing
    it would change hard rule 4, so it needs the owner. The last point of the entry below tells what
    Table P-1 says of it.
  - A second classifier, and one read of each model, wait for the plan of Table O-2 of FY2008 Q1
    (`docs/plan-notes.md`, "Two changes to the panel rule").
- **What the review of Tables O-2 and O-3 of FY2008 Q2 leaves** (December 26, 2026, pull request 131,
  `docs/plans/panel-fy2008.md`). Codex's review of the second fix round found the first, after the
  last round that the rules allow, so the run stopped and asked the owner. Codex's first review found
  the next four, and the root ran each again. The final read of the whole diff found the last three.
  - `test_each_panel_row_has_the_grade_the_value_and_the_words_of_its_record` finds a released row
    by its document, table, row key and column, and leaves out `table_instance`. With one row given
    a made-up instance, it and every other test of the release pass. The field is empty in all 3,360
    rows that release `2026.12.27` adds, as it is for a table printed once. Done in
    `fy2008-q1-o2/b-rows`: the test compares it too, and another test plants such a row.
  - `is_read_again` knows the Zoning Board's cell of Table O-2 by its address alone, so a later
    reading of that cell by the owner would be passed over. With one of 167,440 in the records in
    memory, `datadesk panel decide` still printed a panel record of 157,440 for the cell. No
    such reading exists. The fix comes before one does, since clause 9 of section 16.6 lets his
    record win. Done in `fy2008-q1-o2/b-rows`: `is_read_again` asks for the cell's record too.
  - `docs/evidence/panel/batch_2.md` leaves out one sum that failed before the second pass, the Free
    Library's `projection_vs_adopted` in Table O-2. It was off by 20 with the records of batch 2 and
    passes now. The page lists the other five of that table and all 17 of Table O-3.
  - The note on failing sums reads `Outcome.FAIL` alone. So it leaves out a `WARN` sum that reads an
    uncertain cell and has no printed total, as a run on a made-up edition showed. Neither table
    has such a sum, by a count of their results.
  - The comment on the Q4 form in `tests/test_held_reports.py` cites no dossier id. It is
    `QOBL-Q28`.
  - Clause 6 of section 16.6 counts the classifier's consent as part of the support of a value that
    the reads give. The rule counts support first and asks for the consent after it, as the approved
    page says and the paragraph on decision 58 now does. Read word for word, the clause would grade
    0 of the 255 `uncertain` records of the two tables `agreed`. With both batches decided again
    that way, no value changes and two cells trade `proven` and `agreed`. The score page quotes the
    clause, so a new wording waits for the owner's next approval of a page.
  - CI could run the tests in shards. In run 51718347417 the job on Python 3.12 was cancelled at its
    30 minutes with no failure, and the job on 3.14 passed 3,098 tests in 1,375 seconds. The limit
    is 60 now. The slowest files on 3.14 were `test_qcmr_release_plan.py` at 256 seconds,
    `test_gates.py` at 217, `test_panel_release.py` at 149, `test_positions_release_plan.py` at 102
    and `test_panel_sums.py` at 57.
  - A record's reason tells how the sums stood when the rule decided its cell, and clause 7 of
    section 16.6 does not say so. In 469 of the 807 records that no joint choice wrote, the reason
    says that a sum fails or misses an operand with the record's value, and that sum passes in the
    finished table. A line on that waits for the owner's next approval of a page, with the wording
    of clause 6.
  - `uncertain_reading` does not test that an uncertain cell explains its sum. Every failing sum
    that reads a cell of the batches reads an uncertain one, since `_last_passes` takes the grade of
    each settled cell in it. In 10 of the 13 failing `BLOCK` sums of Table O-3 no combination of the
    listed candidates closes the residual. The guard is that something has read each sure number of
    the sum again.
  - Table P-1 of the same report tells more about two totals of positions in Table O-3. On page 40
    it prints 29,346 and 27,592 for all funds. Each is its number for the other funds and the
    General Fund's total without the Board of Ethics, 23,978 + 5,368 and 22,978 + 4,614. So the City
    printed 23,978 as the adopted total, and the year-to-date actual is almost surely 22,978, where
    the table holds 22,918, `uncertain`. No reader read 22,978 whole, so the rule cannot take it. The
    owner could give the reading himself.
- **What the review of the rows of Table O-2 of FY2008 Q1 leaves** (December 26, 2026, pull request
  132, `docs/plans/fy2008-q1-o2.md`).
  - No record of a person can give a value to a cell where OCR read no word. `load_records` compares
    the number of a `[[reading]]`, a `[[correction]]` and an `[[untested]]` with `seen`, and refuses
    each one when `seen` is empty. Clause 9 of section 16.6 lets the owner's own record win, and for
    such a cell no kind of record can hold it yet. A `[[reading]]` of `--` is the one exception, in
    the fund statements of the five scanned books (decision 72).
  - `Children & Youth (Child Wellare)` in `data/rows/qcmr_obligations.toml` is a label of every
    edition to June 30, 2017, and it belongs to one file. Page 20 of FY2008 Q2 prints `Welfare`, and
    OCR read `Wellare` there and on no other page of Table O-2. As an edition label of that file, as
    `Provention` is of FY2008 Q1, it could bind no row of another report.
  - The reads of batch 4, Table O-2 of FY2008 Q1, are not on `main`. The branch
    `fy2008-q1-o2/c-batch` holds them at `b5f5255`: batch 4 drawn, 360 cells, and 2,154 reads of 359
    of them in 114 calls, with no record. The owner left the table unpublished (decision 59). Keep
    the branch, so that no one pays for those reads again. The next scanned piece takes the same
    numbers, batch 4 and calls from b79, since `main` ends at batch 3 and call b78. The branch's
    calls are b79 to b97, so the two cannot be merged as they are. Whoever takes the table up starts
    from three facts. Six rows pass the bound of `choose_together`, and Public Property has
    1,980,991,584 combinations. A count of the failing sums by parts gave the answer of the code on
    batches 2 and 3 and on two of the six rows, and it is a change for him to approve. And in 15 of
    the 21 row equations of the shaded rows no combination of the reads adds up, so a new read needs
    a clearer image first.
  - The note in `docs/plan-notes.md` on a second classifier and one read of each model is answered.
    "The two changes" of `docs/plans/fy2008-q1-o2.md` leaves out both.
  - `test_page_writes_and_returns_what_the_checkout_holds` compares the figures line by line, and the
    page up to its last list, the four figures of Table O-3. So two mutants get past it: a figures
    file with other line ends, and a page that loses that list. The fixtures lack some reports of
    those four figures. The whole figures file is held by the held test of the figures, and the whole
    page by `test_the_batch_page_is_rebuilt_from_the_read_files`, each past `page_command` itself.
- **What the review of the two reports of 2006 leaves** (December 28, 2026, pull requests 133 and
  134, `docs/plans/fy2007.md`). Codex's review of pull request 134 found the first three, its read of
  the fix round the last three, and the builds the others.
  - `blind_reads` in `core/panel/sums.py` finds the reads of a model by the reader that `runs.tsv`
    names, and never looks at the model on the same line. So an acknowledgment would credit
    `gpt-6.3-astra` with a read that the file gives to another model. The committed files agree, and
    `test_runs_names_the_model_and_the_prompt_of_each_read` pins the model of each call.
  - When a call of Astra is missing, `datadesk panel sums` rightly holds the sum, but its line says
    that neither Astra's two reads nor those of the other two models and OCR give the number as
    held. In a run without one call the other five reads did give it. The line should name the
    missing call.
  - `docs/evidence/panel/batch_4.md` says that the rule picked a value for every cell of the batch
    and graded it. It graded 611 of the 865, and the other 254 keep what the scan gave, as the
    page's own table shows. `batch_2.md`, which the owner reads, has the same sentence, and there 45
    of the 863 cells keep the scan's number. The sentence is in `core/panel/page.py`, so a fix
    prints both pages again.
  - The two reports of 2006 print some adopted positions of Table O-3 differently. The whole General
    Fund has 23,776 in September and 23,768 in December, and the five departments that differ add up
    to the 8. `docs/evidence/panel/other_figures.tsv` lists each figure. No released row changes.
  - Four actuals of FY2006 stand alone in the report for September 30, 2006, all of them positions
    in Table O-3. The Mayor's Office of Community Empowerment and Opportunity has 0 where the other
    reports print 21, Streets' Sanitation 1,272 for 1,263, the Capital Program Office 13 for 14 and
    the whole General Fund 22,819 for 22,832. The three differences by department add up to the 13
    of the total, so they are likely the City's own later correction and no misreading. No released
    row changes.
  - `test_fy2007_changes_no_other_records_file` pins every records file but those of the four FY2007
    reports, as they were at `5979db7`. It has to go once piece 5b lands, or the next change of
    another records file fails it. Closed by `fy2007-q34/b-reads`, which removes it.
  - The notes on the failing sums of the FY2007 reports that read no `uncertain` number are written
    by hand in `catalog.toml`, and `test_notes_name_each_sum_of_fy2007_that_fails` holds them to the
    checks. A release could write them itself, as it does for a sum that reads one.
  - Hard rule 4 of `CLAUDE.md` and clause 4 of section 16.6 say that a cash number read with no
    decimal mark gets its point before the last digit. The code leaves two kinds of read alone, a
    single digit and a whole number that commas group, such as 1,234 (section 16.6, below the
    clauses). No published number turns on it. The words are the owner's (decision 63), so an
    addition waits for his next yes to a change of that rule.
  - "The draw" of `docs/plans/fy2007.md` says that a cash number with no point is `doubted`. The four
    of 2006 were under the floor, so batch 4 holds them as cells of the rule.
  - "The release" of the same plan says that piece 5b takes `is_canonical` from each row of 2006 that
    a report of 2007 prints again. It does so only where the edition of 2007 passes its gate and is
    released.
- **What the report of September 30, 2026 leaves** (December 29, 2026, `docs/plans/fy2027-q1.md`).
  - The withheld record of Table P-1 names one edition and no file. When the City posts the report
    again, compare its 64 cells of `prior_other` and `prior_total` with June's report, and drop the
    record when they agree. The report of December 31, 2026 should print the same block, so it needs
    the same comparison before its release.
  - `Unassigned` of Table O-2 has an open period from July 1, 2026. FY2026 printed the line in its
    first two reports alone, so the first report of FY2027 that drops it ends the period.
  - One held test fails, and it fails on `main` at `d6de0f7` too.
    `test_the_gates_of_the_twelve_editions_pass_with_the_signed_cells` expects no failing check in
    Table O-2 of FY2008 Q1. Since pull request 132 bound its rows, four checks under Human Services
    fail, the ones that `tests/test_obligations_checks.py` pins in CI. The table is unpublished
    (decision 59), so no value depends on it. The test needs a decision, and this piece left it.
  - A font whose `ToUnicode` is the name `Identity-H` and not a map reads each code as the character
    of that number. `datadesk glyphs` still lists its printed codes as unnamed, since the font has no
    entries. A file built for the check showed it, and no published value depends on it.
  - A composite glyph whose instructions end early still takes a name. `_parts` of `core/glyphs.py`
    checks each part and stops before the instructions that the last part may declare. A wrong name
    takes two files that are cut in the same place, and the report has no such glyph.
  - `datadesk glyphs` does not list a printed code whose own map gives an empty text or `(cid:N)`. It
    lists a code that the map lacks. The report has no such entry.
  - The four reports of FY2013 print a year-old count in Table P-1 too, and the release holds it. In
    30 of the 62 rows, `prior_other` is the count of June 30, 2011 and not of June 30, 2012, and
    `prior_total` adds it to the General Fund count of June 30, 2012. Page 40 of the report for
    September 30, 2012 gives Human Services 48 and 852, and page 39 of the report for June 30, 2012
    gives 830 and 1,634. That is 240 released cells of the editions `qcmr:2012-09-30:none` to
    `qcmr:2013-06-30:none`, and 60 of them are canonical. Of the other released reports with an
    earlier June report to compare, none has more than two rows that differ from it. To withhold the
    240 removes released rows, so a plan must list them first. Closed by decision 64 and
    `fy2007-q34/a2-counts`: a withheld record names the 240, and
    `docs/evidence/fy2013-counts/removed.tsv` lists them.
- **What the review of the two reports of 2007 leaves** (December 29, 2026, pull requests 139 to 144,
  `docs/plans/fy2007.md`).
  - `test_no_code_design_section_or_coverage_row_names_a_compared_source` holds phrases of the retired
    comparison, and one deleted sentence of `core/fetch.py`, "A record that compares OCR with another
    source says the file has a second source of its words", passes it when it comes back alone (pull
    request 143, rule 2, clause 17). The code and the documents name no compared source. On December
    29, 2026 the owner put it on this list.
  - No test of `tests/test_positions_release_plan.py` fails when the 20-edition release is rebuilt from
    today's catalog and not from the one of its day (pull request 140, rule 2). The rebuilds take the
    earlier catalog, as `docs/progress.md` says.
  - Two tables of one file may name one page with two turns, and `load_records` accepts it.
    `ocr_pages` then lists the page once for each turn, so `datadesk ocr --spend` would pay for it
    twice. Without the `other_turns` of `qcmr_cash_balances` in the records of March 31, 2007, the
    report has 19 page jobs in place of 18, with page 71 at 0 and at 180. The committed records
    agree, and `test_each_fy2007_page_has_one_ocr_job` holds the four reports of FY2007 to one job a
    page. The loader should refuse the two turns.
  - In Table O-2 of June 30, 2007 the rule gives Human Relations' adopted budget as 2,156,625. The
    three reports before it print 2,156,825, OCR reads that on June's page, and both reads of one
    model allow it. The rule's number wins on one sum whose other numbers are `uncertain` too, since
    clause 6 of design section 16.6 counts the sums that pass before the other reports.
    `docs/evidence/fy2007/release.md` lists the five cells where June's number is not that of the
    other reports. A change of the clause needs the owner's yes.
  - `select_canonical` marks the newest report and does not look at the grade. In 279 of the 1,910 rows
    of `docs/evidence/fy2007/superseded.tsv` the mark goes to a number that is `panel_uncertain`, and
    in 277 of those the older row is not.
  - QCASH-Q22 and QCASH-Q23 say that the annual wage tax of June 30, 2007 prints 1,185.9. The panel
    reads 1,165.9, `uncertain`, and so does the planner (`docs/plan-notes.md`, "The FY2007 reports").
  - `release_with_2007` of `tests/test_qcmr_release_plan.py` plans with the catalog of the day before
    decision 64, so `test_release_adds_the_listed_editions` passes when the withheld record of FY2013
    takes June 2007's rows of Table P-1 out too (pull request 144, rule 2, clause 13). The review and
    the root each planned the release with today's catalog, and all 9,550 rows are there.
  - `test_batch_5_is_the_second_pass` and `test_batch_7_is_the_second_pass` compare the cells with
    their other reports left out, so a line of `batch_cells.tsv` that lost them passes (pull request
    144, rule 2, clause 8). The review compared the 379 cells of batch 7 with the reports, and none
    differs.
  - `start_from_reads` takes a value that all the reads it is given agree on, and does not ask for six.
    With three reads of `2.0` it gives 2.0. The shell refuses a cell with a read missing, and each cell
    of the committed batches has all six.
  - The bound test of `packages/datadesk/tests/core/test_panel_batch.py` has no row with one small set
    of linked cells before a set past the bound. A `choose_together` that measures each set just before
    it tries it would pass (Codex's read of the fix of pull request 144).
  - The docstring of `decide_batch` says that a row past the bound gives `TooMany`. The bound holds for
    one set of linked cells and not for a whole row, as design section 4.2 says.
- **What the last read of the reports of 2007 leaves** (December 29, 2026, pull request 144).
  - The panel rule cannot take a speck before a number for anything but a minus. In the cash table of
    March 31, 2007 (page 72) OCR and all six model reads gave -11.0 where the page prints a speck and
    11.0, so the owner corrected it (decision 69). A rule that takes such a dash for an open glyph
    needs his yes.
  - `caption_printed` holds a caption as OCR read it, as `label_printed` does: `FY os ACTUAL` on 102 rows
    of Table O-2 of June 30, 2007, and `Targot Budget` and `Targot Budget Plan` on 468 rows of Table O-3
    of March 31. The other choice is the caption that the parser matched.
  - `test_a_correction_may_drop_the_minus_of_an_amount_and_change_nothing_else` corrects a cell that is
    `Unreadable` until the correction, so it never reaches the sign check of `_renumbered` for an
    `Amount`. It still passes when the exception that decision 69 added there is gone, and only
    `test_the_owner_reads_the_speck_of_march_2007_as_no_minus` fails.
  - That exception also takes the opposite number when a cell already holds a correction to it, so a
    second correction could add a minus back. Design section 16.4 lets a correction only drop one.
    `reading_for` refuses two corrections of one cell as `duplicate_reading`, so no row is affected.
- **What the pull requests of step 9 leave** (December 30, 2026, S9-B to S9-E). S9-E checked those of
  the three lower layers against the merged code of step 9. Its own are the last seven: four from the
  review of pull request 148, one from the last read of the whole step, and two that stood only in
  that pull request's text.
  - `collections_period` refuses a caption whose year is on a line of its own, "MONTH OF DECEMBER"
    over "2014", as `period_unreadable`. The dossier lists that form, and none of the 292 saved reports
    prints it.
  - It also refuses "MONTH OF MAY, 2017" and "October 31,2018" on a page with no fiscal year, though
    each names its year.
  - A sentence in capitals above the heading, with no small letter before FISCAL YEAR TO DATE, can name
    the month. No report prints one.
  - A comment of `core/fetch.py` says that only the City prints its date on a line of its own. The
    School's September 2018 does too.
  - A listing row with no title takes the title of a later row. No saved listing has such a row.
  - The inventory tests pass when an older file of a month becomes the current one, or when one of the
    seven reports after the inventory is missing. `assert_each_month_is_indexed_once` looks only at the
    months of the inventory.
  - Three comments of the collections test fixtures describe a page and name no quirk id. Two are in
    the listing rows, and one heads `packages/datadesk/tests/core/fixtures/collections_captions.py`.
  - `docs/deviations/step-09.md`, "A label keeps each mark that its page prints", says that the test's
    layout cuts 283 reports. At that commit it cuts 282: 147 of the City and 135 of the School.
  - Design section 5.3 says that a label painted without spaces keeps its own marks. When its copy joins
    the two words that a hyphen parts, as ALL NONTAXES under ALLNON-TAXES, the hyphen is lost. No report
    prints one.
  - The tests of the stacking window pass when `STACKED_LABELS` ends on December 31, 2015, a month too
    late. The window in the code is right.
  - The tests of `core/release/provenance.py` pass when a `Dash` is not checked at all.
  - `test_positions_release.py` tests the release row of an N/A with `#DIV/0!` and never with N/A.
  - `cut_pages` reads a later page that prints some captions and no full row of them by position, with
    no finding. No saved report prints one.
  - The design lists the fields of `EditionRecords` in another order than the code.
  - The comparisons with the old release accept any amount where a report was replaced. The three
    replaced Junes of the City and the School's `file_replaced` lines settle a cell by its place, and
    the tests count the cells that differ.
  - No test holds the warning on the percents of the City's August 2021, 47 of which do not agree with
    their amounts (MCITY-Q65).
  - `july_month_is_fytd` holds the month to the year to date and leaves out the year before. ASSET SALES
    of the City's July 2019 prints 973,090 and 70,490 there. Four other rows of the City's Julys differ
    too, and none of the School's.
  - `total_alone` puts an N/A that the sum leaves out back among its parts, so a total that would fail is
    `missing_operand`. No cell is affected.
  - The registry accepts the beverage tax's first name, Sweetened Beverage Tax, for all of fiscal 2017.
    Reports print it from July to December 2016 only.
  - Design section 5.3 says that `caption_year_findings` checks the printed years against the calendar
    basis before FY2022. That holds for the month alone. A year to date prints its fiscal year in every
    report. The code is right.
  - `caption_year_findings` says that it blocks a column under the heading of another. It tells a year
    to date from any other column, and not the two pairs of a June close from each other. In memory, June
    2025 of either table passes with (WITH ACCRUALS) taken away, and four columns get two captions. The
    six June closes of each table print the two headings apart.
  - `docs/evidence/dossiers/MCITY.md`, lines A12 and A13, holds two counts of the 143 inventoried
    reports that no longer hold. The percent fails on 78 of 8,138 rows and not 79 of 8,139, and the
    change in the year to date on 653 of 8,885 cells and not 645 of 8,880. MCITY-Q57 counts 9,174 and
    8,790 cells, and the run now compares 9,205 and 8,828.
  - The comparisons with the old release accept a wrong amount in a cell that an `old_runs_together`
    line settles, when its digits stand in the old text in the same order. With the 7 of `7, 500,000`
    dropped in November 2016, both School comparisons pass at 500,000. The resolved file gives the
    7,500,000 of the page.
  - They also pass when the current and the prior row of a tax change places in
    `data/rows/collections_school.toml`. They pair the rows in page order and compare words of the
    labels, and never the row's key with the old `entity_qualifier`. The review compared all 2,094 pairs,
    and each has the cohort that the old release gives it.
  - A cut inside FISCAL passes the heading check. Design section 5.3 says that a cut in FISCAL YEAR TO
    DATE is BLOCK `heading_mismatch`, but `caption_year_findings` looks for YEAR TO DATE alone, so `FI
    SCAL YEAR TO DATE 2027` would be published. No saved report prints it.
  - No test fails when the dataset's note about amounts that a footnote puts elsewhere (MSCH-Q46) is
    taken out of `data/catalog.toml`.
  - No published note counts the rows with no value whose cell prints a dash or an N/A. There are 8,609
    in the City's dataset and 799 in the School's.
  - Design section 5.3 says that the hotel fund prints under TOTAL HOTEL FUND after September 2024.
    June 2025 prints HOTEL TAX for it (MCITY-Q28). The key and the published label are right.
  - `docs/deviations/step-09.md`, "The hotel fund and the beverage tax each have one key", says that
    no check changes. The two keys add three comparisons between months, and all three pass.
- **What the pull requests of step 10 leave** (December 30, 2026, S10-B to S10-E). The first eight
  are of S10-B, the next seven are from the review of S10-C, five from the review of S10-D, and the
  rest are of S10-E and the last read.
  - An unrelated file on a page of wage or realty transfer reports can be taken for the report. The
    title rule reads any title that opens with a month, and both series read page 1 the same way, so
    a transfer report listed on the wage page would be indexed as wage. The parse would then find no
    table and stop the gate. None of the 29 saved pages has one (WAGE-Q08, RTT-Q02).
  - The test of the 29 listing pages passes when the two odd slugs, the wage page of 2016 and the
    realty transfer page of 2015, are replaced by the usual form. The catalog has both right.
  - The inventory test compares no upload stamp, no first day of an edition and no printed period. A
    wrong stamp would change which BIRT report is canonical.
  - No test shows that a file name with another year leaves a BIRT title's year alone (BSALES-Q02).
  - The two Wayback captures of the wage tax must print their month on page 1, and no test fails when
    that check is skipped for captures (WAGE-Q11).
  - The test of the four captures compares a set, so a fifth capture of the same report passes.
  - The search for a held copy follows a symbolic link, and it stops at a folder named like a PDF. The
    check of listed files refuses links.
  - `listed_at` is a plain string with a rule of 14 digits, and the type rules ask for a type of its
    own.
  - `tests/test_tax_vintages.py` calls `select_canonical` itself (clauses C1 and C2). With
    `plan_release` changed to return its rows with no canonical mark, all of it passes. The test to
    write counts the planned release's 2,800 canonical BIRT rows and 31 canonical sales rows of
    FY2019.
  - The comparison of BIRT and sales with the old release, and their labeled pages, read printed text
    (clause P1). With net income scaled by 1,000, the dash of the entity counts read as zero, or the
    sales share taken of the entities, every test passes. The test to write compares `value`, the
    dash's meaning and the share's operand (BSALES-Q38, BSALES-Q39).
  - `plan_release` ranks a kept row by the upload stamp of the edition checked now. When the City
    replaces a BIRT file and the new file is blocked, the kept rows of the old file rank by the new
    file's stamp and can take the canonical mark of a year, and no row diff shows it. An edition that
    is not in `checked` raises `KeyError`, where design section 9 says that it keeps its rows. The fix
    ranks a kept row by the stamp of the file it came from.
  - A BIRT page that lost its prior accounts column passes its gate with 245 cells. `_halves_fit` in
    `core/tables/birt.py` looks at `total_prior` alone. A page of two years has 280 cells and a page
    of one year 140.
  - No test fails when a BIRT page with no Period line is given the years of another page
    (BSALES-Q21). The code blocks it.
  - No test holds that a sales page with no column of numbers gives a finding.
  - No test reads `docs/evidence/resolved/sales_sector.tsv`. With the file gone, every comparison with
    the old release still passes, since it compares no year of a growth rate (clause P1).
  - `test_the_two_zone_totals_print_the_same_in_every_column` counts the ties of each page and does
    not ask which row and column each one reads (clause C3). A rule that ties the Unclassified lines in
    place of the totals for one column passes it. The rule ties the two totals on all 1,086 columns.
  - `mark_of` in `tests/test_tax_names.py` reduces a number to "number", so two swapped percents pass
    the comparison where the old release has no cell (clause P1). That covers 292 cells. The review
    read each against the page's words, and the root compared each published value with its text.
  - A transfer page that prints one zone passes when another page of the report prints the other zone
    of the same form. No held report does this.
  - `_caption_findings` in `core/tables/rtt.py` raises `IndexError` on a fiscal year caption with no
    year, where the design asks for a finding, and passes a caption with a year of the 1900s. No held
    report prints either.
  - The transfer parser picks a form by the identity of its `Era`, so an equal copy gives no table and
    no finding. The catalog passes the original.
  - A tax of wage by industry whose caption names another month than the first tax's passes its
    gate. `parse` in `core/tables/wage_industry.py` reads the window from the first caption, and
    holds only the year of the other three. With the `Jan 2012` of January 2014 made `Feb 2012`,
    the amount of January 2012 publishes under that caption. The review found no such caption in
    the 108 reports that a note does not correct.
  - A page that prints the head of a table of wage by industry and no line below it raises
    `ValueError` in `_lanes`, where design section 9 asks for `Failed` with a finding. No held
    report prints one.
  - The comparison of realty transfer with the old release holds a cell that the old release leaves
    out to its own number alone, and not to its unit or its year (clause P1). That covers 818 cells.
    It also takes zero for two dashes of the voided line, in February and March 2020, which must
    have no value (RTT-Q39). The root read the planned release: each column of each table has one unit
    and one year, and none of the voided line's dashes has a value.
  - The files of `docs/evidence/resolved/` cite one page for each cause, and the tests ask that this
    page show it. The other pages of a cause are counted and not listed. Its growth of the year
    before stands on 284 pages of the wage reports.
  - Wage by industry gives the same three months two canonical values, one as a quarter and one as a
    fiscal year to date (from the last read of the step). In ten first quarters 525 of 540 lines
    differ. The total of July to September 2021 is 467,408,483 in its own report, as a quarter, and
    503,854,178 in the report of September 2024, as a year to date. Both are printed, since the City
    restates the taxpayer database. Realty transfer has at least 12 such cells, a fiscal year beside
    a year to date of June. No note of either dataset says so, and each needs a sentence.
  - The generated note on uncertain rows in `core/release/plan.py` says that "the sums rank these rows
    first". No sum reads the 95 growths of the wage report of December 2023, and each of their
    records says so. The note needs words for rows that no sum reads. All six reads of the models
    give the digits that OCR read, and each rate follows from the taxes beside it (WAGE-Q15). Since
    step 11 the note also counts two percents of the fund statements that no sum reads.
  - The realty transfer note does not say that 464 printed subjects have no canonical row. They are the
    classes of 2020 and 2024 that a later report prints in a column of an earlier year.
  - `docs/evidence/step-10/acks.tsv` lists the acknowledgments of the other families and not the two of
    `wage_industry` for March 2022.
- **What the pull requests of step 11 leave** (January 1, 2027, S11-B to S11-D). The first seven
  are from the two Codex reads of S11-B, the next is of the S11-C build, the next seven are from
  the Codex read of S11-C, and the last four are from that of S11-D.
  - The comparison with the old release does not check the released value of a cell that only the new
    tables have (clause P2), and no test holds the released keys of the fund summary.
    `test_no_source_has_two_keys_for_one_budget_year` reads those of the schedules alone. The review
    gave every blank the value 0, and each comparison passed.
  - When a line splits, its old key and its new ones are all canonical for the year between. FY2026's
    pensions of 734,423 for the General Fund are one line of its own book and two of the FY2027 book,
    613,391 and 121,032. A reader who adds canonical rows counts them twice. This is for the reader
    of step 13.
  - The catalog's rule that no text column is published reads the description of each column and not
    that of a row which overrides it (`tests/test_table_catalog.py`). No table overrides a text
    column.
  - BIB-Q13's entry in `coverage.tsv` names a layout that no page shows and no test reads, the unit
    on a line of its own. In our words each of the 1,028 statement pages, the FY2011 scan's too,
    prints it beside FISCAL and the year.
  - The message of `ambiguous_fund` says that the banner's name names each fund, also when only its
    number does. No two funds of the registry share a number in one year.
  - The comment on the years of the captions in `core/tables/bib_common.py` cites BIB-Q24, which is
    the numbered notes at a page's foot.
  - Section 6.1 of the design says that the wrapped label of a schedule joins three upper lines. The
    expression has three forms, and the pages print four wordings of them.
  - The panel rule takes no percent from a model's read, so the `-97.4%` of FY2015 page 69, which all
    six reads give, has no value, and two percents that OCR read under the floor are `uncertain`.
    Whether the rule may take one is for the owner (`CLAUDE.md`, stop 7).
  - No test fails when one of the seven dashes of decision 72 stops counting as unsure (clause P8).
    `faint_dash` counts each as unsure.
  - The comparison with the old release accepts any number in the five Aviation federal subtotals of
    FY2011 to FY2015, which the old release leaves out. `mark_of` compares them as "number". Their
    actuals are 1,934, 2,897, 1,333, 4,493 and 2,528, and all five are right.
  - `import_saved` does not itself refuse a page with the ordinary `OCR_CONFIG`. Its one caller
    passes `plan.to_import` alone.
  - Design section 3.2 gives `unproven_corrections` four arguments. The fifth, `dashes`, defaults to
    none, and a call without it accepts a proof that reads an unsure dash. `check_all` passes all
    five.
  - `verify_cell_provenance` accepts a record of a dash in a column whose `ocr_dashes` does not list
    it. `assemble` refuses such a record first.
  - `datadesk ocr` ends with "run again with --spend" also when only saved pages wait, which
    `--spend` does not read.
  - The comment over `OF_THE_BOOKS` in `tests/test_bib_history_scans.py` repeats its line.
  - No test fails when a sum of the funds that fails stops blocking (clause C1).
    `test_a_cell_fails_without_its_acknowledgment` takes away an acknowledgment of
    `schedule_feeds_summary` alone. Without their acknowledgments all 26 failures block.
  - A `CellsEqual` leaves out the empty place of an optional column that the page does not print, as
    it leaves out a blank cell, so a comparison that reads one passes on its other parts and proves
    them. Before S11-D it missed its operand. No comparison of a released dataset or of step 11
    reads such a column.
  - `funds_sum_to_all_funds` takes its lines from the funds. A line that all funds prints and no fund
    does is not compared. In FY2024 the sum of the obligations fails in that case.
  - The comment over `FUND_IDS` in `tests/test_bib_cross.py` cites no quirk. It is BIB-Q14.

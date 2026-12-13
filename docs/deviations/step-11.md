# Step 11: deviations from the design

What step 11 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact, shape and answer numbers refer
to `docs/plans/bib-obligation-history.md`.

- **The row grammar is built ahead of step 8** (December 12, 2026, BH-A). Design section 18.4
  built `grammar.py` at step 8, for O-2. The Budget in Brief obligation history is an open table
  (shape 6), so BH-A builds it now, with the names, fields and signature of sections 2.1 and
  3.1. Section 3.1.1 left gaps, and the build took the smallest choice for each. A pattern
  matches at the start of the label's text, ignoring case, and a rule whose style the row
  contradicts does not match. The level above a slot is the innermost open level outer to it.
  An opener of a slot that is not open closes the deeper open slots as rule 2 does, and a closer
  of such a slot closes them and joins the level above it. A value-less row that continues its
  slot makes no row and gets a WARN `continued_heading`. A key reads its slots before the row
  closes anything, and an opener reads the slots open after it opens, so a heading that opens a
  new category is never keyed by the department it closed. A rule with no key part keys by every
  open slot, and a row whose key names a closed slot gets a BLOCK `unkeyed_row`. Under
  `Occurrences`, a row keyed while its block is closed is numbered alone. The first row of a
  repeated key keeps it and each later row makes no row, so the keys of a match are unique, as
  section 11.2's property says. `RowGrammar` refuses more declaration bugs than the design's
  check did, and `initial` refuses a slot the grammar lacks.
  `uv run pytest packages/checkedtables/tests/test_grammar.py` runs one test for each rule and
  choice, and a Hypothesis test of keys and parents under `Unique()`. Design sections 2.1,
  3.1.1, 11.2, 11.4 and 18.4.
- **The fetch plan's two plain-text values get their types** (December 12, 2026, BH-B). Shape 5
  gives `StoreObject.dest_key` the type `StoreKey`, a `str` subclass whose constructor checks
  `pdf/<2 hex>/<64 hex>.pdf`. It also checks that the two characters of the folder are the
  sha's first two, since `pdf_key` builds every key from the sha alone and a key whose folder
  differs is no archive key. `Rejection.reason` becomes `HttpFailure | PeriodRefusal |
  Refusal`. The plan listed five codes for `Refusal`. `plan_fetch` also passes on the code of
  any finding `add_versions` returns, and `index_problem` gives four more: `versions_out_of_order`,
  `supersedes_outside_edition`, `two_current_versions` and `broken_chain`. So they join
  `Refusal`, which keeps the conversion from a finding's code total and the body unchanged. By
  a reading of `plan_fetch`, none of the four arises from an index that `ArchiveIndex`
  accepted, and no run produced one. `test_each_rejection_holds_its_typed_reason_and_the_body_prints_its_code`
  shows the body still prints `http_404` and each code. Sections 3.2 and 11.4.
- **Budget in Brief editions** (December 12, 2026, BH-B). `bib_title` reads the fiscal year
  and the stage from the listing title alone, and `bib_period` the fiscal year that page 1
  prints. `UNSTAGED` is now returned, by `bib_title`. A run of `fetch_command` for `bib` on a
  saved folder of the 19 adopted books, copied from the old repo, indexed the 19, each
  `whole` and `publisher`, rejected the 16 proposed links as `http_404`, and added nothing on a
  second run. `datadesk fetch bib --saved` on the City's files, saved through Chrome on
  December 12, 2026, wrote the same index bytes. The five scans of FY2011 to FY2015 each have a `[[word_source]]` record, so
  their lines hold no printed period. Sections 3.2 and 6.3.

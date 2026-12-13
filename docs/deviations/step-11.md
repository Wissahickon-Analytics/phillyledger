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

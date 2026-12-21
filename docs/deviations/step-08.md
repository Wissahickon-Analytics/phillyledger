# Step 8: deviations from the design

What step 8 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact, shape and answer numbers refer
to `docs/plans/step-08.md`.

- **FY2007 and `compare_sources` leave step 8** (December 15, 2026, the Plan run, decision 43). The
  check asked for exactly three source disagreements in FY07 Q4. The old repo's cut and its Textract
  response give 140 under the design's rule, no FY2007 report is archived (fact 11), and none of the
  76 indexed editions needs a second source (fact 13). The owner accepted moving both to a later
  piece of work, which `docs/plan-notes.md` describes. Sections 3.2, 15 and 16.
- **Two Textract runs, and a faint zero that a sum proves** (December 15, 2026, the Plan run,
  decisions 44 and 45). Decision 45 narrows decision 8. S8-G builds it, and changes sections 3.2 and
  8.3 then. Section 16.
- **A `CellsEqual` keeps the key of its first left cell, and a shared key is refused** (S8-A,
  64-7, 65-5, 67-7). Shape 8 asks for a key that holds both cells. `FailureKey` holds one table,
  row and column, and the checks parquets that `tests/test_positions_release_plan.py` and
  `tests/test_bib_history_release_plan.py` pin and every acknowledgment hold it, so a wider key
  would change a pinned data file. The build keeps
  the key and refuses each check whose results could share one: `CheckSet` refuses a
  `CellsEqual` with an empty side or a cell named twice, a `CellsEqual` id that is also a
  relation's, and two `CellsEqual` of one id and one first left cell, and `run_checks` refuses
  the same across its sets and two sets of one table (65-3). Coverage matches a result to its
  check by id and relation (65-2). The tests in `test_check_dsl.py`, `test_check_engine.py`,
  `test_check_coverage.py` and `tests/test_positions_checks.py` fail on `main`, and the root
  tests keep the pinned shas. Sections 2.1 and 3.1.
- **A sparse column is a kit closed list** (S8-A, fact 12). The plan names no file for it. The
  kit gains `Density`, DENSE or SPARSE, and `ColumnSpec.density` and `Column.density` carry it,
  so `blank_cells` and the engine read it from the table. A blank cell of a SPARSE column needs
  no note, and a `RowSum` or a `ColumnSum` leaves it out. A blank cell of a DENSE column still
  stops its edition. The pin test and the field snapshot change with it (hard rule 6). Sections
  2.1, 3.1, 3.2 and 11.4.
- **A first row lost to the header is a finding of `cut_pages`** (S8-A, F029). The plan put it in
  `rows.py`, which never sees the header. `cut_pages` gives a BLOCK `row_in_header` for a page
  whose last header line ends in a value, unless `positional` names the page. A probe of 298
  real pages found none, and `datadesk check` still passes its 95 gates. A line of footnote marks alone gets no candidate in `match_rows` (F031). Section 3.1.
- **A finding names its file by the whole sha** (S8-A, 67-3). `Finding` gains
  `doc_sha256: Sha256 | None`, which its constructor holds to the sha8 its subject opens with.
  `match_acknowledgments` scopes a finding by it, so a file whose sha opens with the gate's
  eight characters no longer stops that gate. `only_run` takes the sha and the table in place of
  a subject, and `bib_common.join_wrapped_headings` takes them too. Sections 2.1 and 3.1.
- **An acknowledged operand names its table** (S8-A, 67-1). `ExpectedFailure.operands` holds
  (table, row key, column, value). The nine files of `data/acks/` were rewritten with the table
  of each expectation's failure, and `datadesk check` passes its 95 gates with them. A swap of two
  values between tables at one row and column now reopens the failure. Section 2.1.
- **Every record but a word source names its table** (S8-A, shape 8). `EditionNote`,
  `ReviewedReading` and `CorrectedReading` gain `table`, and the 464 notes, readings and
  corrections on `main` name theirs. The plan named `[[note]]` and `[[reading]]`. A correction is
  a reading of a cell, so it names its table too, and the kit's `assemble` applies the readings
  of its own table alone. A word source names none, since the file is read once for all its
  tables, and it is used when a parse of any table of the file used it. `load_records` takes the
  names of the `TABLES` entries and refuses another as `records_unknown_table`, and a gate counts
  the records of its dataset's tables alone. Sections 2.1, 2.2 and 3.2.
- **A table of a scan waits for its own pages** (S8-A, shape 8). `plan_parse` reads the pages of
  each table's own `[[table_pages]]` record, so a page with no envelope makes its table alone
  `Waiting`, and a table of a scan that declares no page gets no job and is `not_parsed`. Section
  3.2.
- **The catalog rules read each edition's declared rows** (S8-A, F080, 64-2, 64-8, shape 11).
  Every `RowMeasure` names a declared row, and on each row an override meets the description,
  operand, unit and check rules run on the specs that `measure_for` gives there. A
  `RowDifference` must derive a `DIFFERENCE` and a `Ratio` a `RATIO`. `MeasureSpec.repeats` names
  the monthly column an annual column prints again, which alone lets the two share a description,
  under an exact BLOCK check that holds them equal. The `select_canonical` half of shape 11 waits
  for S8-G. On `main` the rules find nothing in the inputs of F080, 64-2 and 64-8 but the
  dating of F080's misspelt ratio, and each now fails with its own problem. Sections 2.2 and
  11.2.

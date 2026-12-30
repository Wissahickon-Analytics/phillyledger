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
- **The captions choose O-2's form, and its rows are a closed schema** (S8-B, fact 14, shape 6).
  The design had `year_end` in FY2026 Q4 alone and O-2 as a grammar. The year-end form is every
  Q4 from FY2011, so `choose_era` takes `nine` where "YEAR TO DATE" prints and `year_end` where
  it does not, and the date bounds only say where each may print. The rows file lists each
  department with its years, and each component row under its department with its own, so no
  rule reads a font (FY2020 Q3 and Q4 print no bold).
  `test_the_captions_choose_the_form_of_table_o2` parses FY2017 Q3's pages under Q4's title as
  of Q4, and Q4's under Q3's title as of Q3, and each keeps its form with no finding. Sections
  6.1 and 7.1.
- **A caption holds the words printed over its column alone** (S8-B, the fix round). The kit
  took every header word that overlapped a lane, so the release of the 50 text editions
  published `ORIGINAL ADOPTED BUDGET BUDGET` in 742 rows of 8 editions, from a `BUDGET` that
  FY2014 Q3 prints 1.4 points into the adopted budget's lane, and split the heading `CURRENT
  PROJECTION (OVER) UNDER` between the projection's two differences. A word over two lanes is
  now in the one it overlaps most, and the two differences take that heading as their group.
  `YEAR TO DATE`, `FULL YEAR` and `FISCAL YEAR` join no caption: the rule between the projection
  and its differences starts under `FULL YEAR`, so its band would give that heading to three of
  its five columns. `test_each_column_of_table_o2_publishes_the_words_printed_over_it` holds the
  captions of all 103 pages, and `test_positions_release_plan.py`,
  `test_bib_history_release_plan.py` and the canary pass with no pin edited. Sections 2.1 and
  6.1.
- **A label's small "(1)" two spaces away seeds no lane** (S8-B, QOBL-Q48). The brief's file
  list holds no kit file. O-2 of FY2021 Q1 to Q3 prints "(1)" 6.8 points after "Planning &
  Development", at size 5.16 against 6.48, past the median word height that joins a mark to its
  label, and each page stopped with `lane_unclaimed`. `columns.py` now leaves out a run of one
  "(N)" word set smaller than a lettered word before it. A value prints in its label's size, so
  a value "(1)" keeps its lane. P-1 and the Budget in Brief parse as before:
  `test_positions_release_plan.py` and `test_bib_history_release_plan.py` pass with no pin
  edited. Section 3.1.
- **A name names its tables** (S8-B, shape 7, F049). `Dated` gains `tables`, empty for every
  table, and the loader reads it on a name alone, so a code or a parent with `tables` is
  refused. Three departments take O-2's spelling as their name in O-2 and keep P-1's
  abbreviation as an alias of P-1: Community Empowerment, the Neighborhood Community Action
  Centers and Behavioral Health. The Art Museum is "Art Museum Subsidy" in O-2 and "Art Museum"
  elsewhere. Of F049's other four, O-2 never prints the Capital Program Office or the Water Rate
  Board, and Human Services and Housing print a spelling that normalizes to P-1's. Section 7.2.
- **`Commerce` and `Streets` reach O-2 by aliases, and their names keep their years** (S8-B,
  85-6). Shape 7 lets the year limits hold in P-1 alone. The build keeps them on the names and
  gives O-2 two aliases, since O-2's `Streets` of FY2017 to FY2025 is the group: FY2017 Q1
  adopts 125,560,192 for the one row that FY2016 Q4 prints as two, 92,288,259 and 33,118,461.
  A name freed of its years would have keyed that row as the department. Section 7.2.
- **The canary serves P-1's pages alone** (S8-B). The canary's reader serves the P-1 pages of
  two editions, so O-2 would stop both and change the golden manifest, which the brief holds
  unchanged. `packages/datadesk/tests/shell/canary.py` drops the dataset `qcmr_obligations` from
  the catalog it writes, and the canary tests parse the other tables alone. S8-J, which owns
  the canary, gives it O-2's pages.
- **Twelve blank cells of O-2 are notes** (S8-B, a choice of the build). FY2016 Q1 to Q3 print
  no number under either "Projection (Over) Under" column of Office of Innovation and
  Technology-911 and Office of Sustainability, while each prints its adopted budget, target and
  projection equal. Each of the 12 cells has a `blank_cell` note with its page, and publishes no
  value, though the row's own numbers would give 0. Section 8.
- **The captions choose O-3's form, and its rows are blocks of a closed schema** (S8-C, facts 19
  and 20, shape 5). The design had O-3 as a grammar with `citywide_end` and `drop_footnotes`,
  whose `_NOTE_START` misses a note line that opens with no mark (FY2026 Q3, page 32). The rows
  file lists each section with its years, and `block_schema` gives each a heading and three
  metric rows keyed `section` and `metric`. A typed reader takes the notes out of the body
  before the cut: the heading is the longest run of value-less lines above Full-Time Positions
  that a name matches, and every other value-less line is a note. The form is `in_year` where
  "YEAR TO DATE" prints and `year_end` where it does not. `test_the_captions_choose_the_form_of_table_o3`
  parses FY2025 Q4's pages under FY2025 Q3's title and FY2026 Q3's under Q4's, and each keeps
  its form with no finding. Sections 6.1, 6.2 and 7.1.
- **O-3 prints all three prior years** (S8-C). Section 6.1 had FY-3 and FY-2 optional. All 50
  text editions print the three, so each is required, and a prior column must print the year it
  is of, as a page's headings must print the edition's fiscal year: both are BLOCK
  `heading_mismatch` findings of the O-3 module, which reads the years its captions print.
  `title_findings` lends O-3 its date check alone, now `period_findings`, which reads the
  month in either case, since O-3 of twelve editions from FY2021 Q3 to FY2025 Q1 prints
  "March 31, 2021" where O-2 prints "MARCH 31, 2021". Section 6.1.
- **A sub-block that the registry does not name is a line of its department** (S8-C, a choice of
  the build). The First Judicial District's courts, Human Services' and Public Health's
  divisions, the bases of the Managing Director, OIT and Public Safety, and Streets' two
  divisions of FY2016 and FY2017 are keyed `line=<slug>|section=<department>`, with O-2's
  slugs where O-2 prints the same component. A sub-block that is an entity, such as OIT-911,
  keys by its entity. Section 7.1.
- **A row override carries its own column's spec** (S8-C, follow-up 4 of pull request 105).
  `RowMeasure` refuses a spec of another column, as `MeasureSpec` refuses a self-repeat, so
  `measure_for` can no longer describe an `adopted_other` cell as the general fund's budget. The
  probe of the follow-up now raises `ValueError`. Section 2.2.
- **The catalog rules date each column that an override derives** (S8-C, follow-up 5 of pull
  request 105). An override that made `adopted_general` a difference with no dating operand
  passed the rules while `dated_as` raised on its row. `measure_problems` now dates every
  column that an era's spec or an override derives, on each row the overrides meet. The rules
  live in `tests/test_table_catalog.py`, so no design section changes.
- **The canary serves no O-3 page** (S8-C). As for O-2, `canary.py` drops
  `qcmr_personal_services` from the catalog it writes, so the golden manifest holds. S8-J gives
  it O-3's pages.
- **A row relation's blank sparse total is a missing total** (S8-D, follow-up 2 of pull request
  105). A `RowSum` or `RowDifference` whose total was a blank cell of a sparse column gave
  `MISSING_OPERAND` over valued parts, and a sparse blank needs no note, so the edition passed
  with no value in that total. Now it gives `MISSING_TOTAL` when the parts give a value other than
  zero, as a `ColumnSum` does, and `MISSING_OPERAND` when they give zero.
  `test_a_row_total_blank_in_a_sparse_column_over_valued_parts_is_a_missing_total` failed at
  `3a2ce98`. No table before the cash pages declares a sparse column. Section 8.2 item 5.
- **A caption row that ends in a value closes its header** (S8-D, follow-up 1 of pull request
  105). Page 2 of every cash edition prints `July 31 Aug 31 ... June 30` right above General, so
  its last header line ends in a value and `cut_pages` gave BLOCK `row_in_header` on all 50. A
  last header line that prints the caption of every column of the era is now the caption row.
  No P-1, O-2, O-3 or Budget in Brief page has such a line, so their cuts do not change, and
  `test_a_first_row_lost_to_the_header_is_a_finding` still holds. The rule needs no field, so
  `Layout` keeps its shape. Section 3.1, the sketch of `cut_pages`.
- **A cutoff note belongs to its table, and the release reads it** (S8-D, shape 4, follow-up 3
  of pull request 105, F076, F081). `scope_for` matched a CUTOFF note by its file alone, so two
  cash tables of one file could not each have one. It now reads the note of its own file and
  table. `EditionNote` refuses a CUTOFF value that is no `YYYY-MM`, so the loader gives
  records_bad_value, and the loader gives records_two_cutoffs for two notes of one file and
  table. Only the cash parsers, whose measures read `actual_through`, add the note's id to their
  used set. `ReleaseInputs` holds the notes, and `plan_release` dates each table by them, as
  `check_all` does. Sections 2.2 and 3.2.
- **A pass proves a correction only when the value OCR read fails it** (S8-D, shape 9, 93-11).
  `unproven_correction` took any `PASS` as proof. Under `PerOperand(0.1)` a last-place 5 and 6
  can both pass, so a check now runs again with `seen_value`, the number of the cell's OCR text
  with the cell's own sign, in place of the corrected value, and proves the correction only when
  it fails there under its strict bound. The kit gains `seen_value` in `checkedtables.records`.
  `test_a_pass_proves_a_corrected_part_only_when_the_value_ocr_read_fails_it` and its total
  twin fail in five cases under the old rule. P-1 declares `EXACT`, so its ten corrections of
  FY2008 Q2 stay proven. The text cash editions hold no correction; S8-G's scans will. Sections
  3.2 and 16.4.
- **A children sum leaves out a sparse blank too** (S8-D). Shape 8 had a `RowSum` and a
  `ColumnSum` leave out a blank cell of a sparse column, and a `ChildrenSum` read it as a missing
  operand. Total Current Revenue and Current Year Appropriation add their children in the
  accrual, voucher and encumbrance columns, where most lines print nothing, so every such sum
  went unchecked. `_children_sums` now leaves the blank out as `_term_parts` does.
  `test_a_children_sum_leaves_out_a_blank_child_of_a_sparse_column` failed at `6de7d26`. No
  table before the cash pages declares a sparse column. Section 8.2 item 3.
- **Only a breakdown sits within its parent by default** (S8-D). The rows loader gave every row
  with a `parent` and no `within` its parent as `within`, so the row matched only below its
  parent's line. A cash line prints above the subtotal it adds into, as Payroll above Current
  Year Appropriation, so every line of the four cash tables went unmatched. Now only a breakdown,
  such as Civilian under Police - Total, takes its parent as `within`. Every row with a parent in
  the files before the cash pages is a breakdown, so none of them changes.
  `test_any_other_row_with_a_parent_and_no_within_matches_where_it_prints` failed at `32ffa36`.
  Section 5.1.
- **Page 1 splits at three lines into three grids** (S8-D, shapes 1 and 3, fact 6). The design cut
  page 1 at `REVENUES` and the expense words, into two groups. The captions of a grid print above
  its first words, so the revenue grid ends at TOTAL CASH RECEIPTS and the expense grid at TOTAL
  DISBURSEMENTS. `split_grids(lines, doc_sha256, table)` returns `Grids`, three groups of lines:
  revenue through TOTAL CASH RECEIPTS, expense through TOTAL DISBURSEMENTS, and the four balance
  lines with the expense captions over them. It matches the words as printed, since no text
  edition prints `E(cid:` or `ANO` (fact 7). `test_no_ink_is_lost_on_the_100_pages` holds that
  every word of page 1 lies in one grid, and only the expense captions in two. Sections 6.2 and 12.
- **Page 2 is found by its rows, and its finder names the file** (S8-D, QCASH-Q38).
  `find_balance_page(pages, run, doc_sha256)` accepts the page after page 1 only when it prints a
  General line with values, the month captions above it and a TOTAL FUND EQUITY line with values
  below. The title is never read. The design's signature had no sha for the finding's subject.
  `test_page_2_is_found_by_its_rows_when_its_caption_is_damaged` and
  `test_a_page_without_the_balance_rows_is_not_page_2` show both sides. Section 6.2.
- **The rows file names Current Year Appropriation** (S8-D, fact 7). The design gave it an
  unlabeled `RowDef`. Every page seen prints its label. Section 6.2.
- **The wage tax's two memo lines add into nothing** (S8-D, QCASH-Q28, Q30, Q31). The design made
  them breakdowns with a children sum. FY2015 Q1 prints the gross line `City, PICA Wage, Earnings,
  NP` and the City's net line with no `Tax to PICA` between, so no sum of the two holds on every
  page. They are `memo` rows, `presence = "optional"`, which publish and add into no check. The
  City's net line is in every edition but FY2025 Q2, which prints the gross line alone, so its
  rows file names that file in `absent_editions`, and 14 of its sums are acknowledged.
- **A month opens within 0.1 of the month before's close** (S8-D, fact 9). `opens_at_last_close`
  takes the table's `PerOperand(0.1)`, whose bound for one cell is 0.1, strict. Two numbers of
  one decimal must then be equal, and three closing balances print three decimals: December in
  FY2021 Q2 (861.974) and FY2023 Q2 (1067.614), and January in FY2023 Q2 (1085.164). `EXACT`
  failed those three.
- **A lane that holds only marks holds no cell** (S8-D, fact 9, QCASH-Q52). The Sales Tax line
  prints a backtick right of its accrual in 11 editions, where it touches the accrual's cell and
  reads as a mark. In FY2025 Q3 the line prints no accrual, so the backtick falls alone in the Not
  Accrued lane, and `lex_cell` read it as `Unreadable`, which only a null reading clears. Such a
  reading would fail the pinned `test_the_notes_count_the_blank_and_the_corrected_rows`, which
  counts every null reading of a QCMR records file. `cut_line` now makes the words of a lane that
  are all mark words stray, so the cell is `Blank`, and `stray_findings` gives the backtick a
  WARN `stray_word`, whose message now says "in no cell". A dense column's cell still stops its
  edition as `blank_cell`. `test_a_lane_that_holds_only_marks_holds_no_cell_and_its_marks_are_stray`
  failed at `f18a0cf`, and every other kit test passes unchanged. Section 3.1.
- **`budget_basis` says what each grid adds to its cash** (S8-D, F082). The definition read
  "cash plus accruals". Page 1 of FY2025 Q2 prints Total Current Revenue's estimate as Total plus
  Accrued plus Not Accrued (6,229.6 + 1.7 + 35.9 = 6,267.2), and the expense grid's estimate is
  Total plus vouchers payable and encumbrances, as `estimate_adds_total_and_accruals` declares in
  both grids. `DEFINITIONS` now names both. The text reaches only the manifest's vocabulary, so
  `tests/golden/canary_manifest.json` and the vocabulary pin of `tests/test_positions_release.py`
  change, and `tests/test_positions_release_plan.py` and `tests/test_bib_history_release_plan.py`
  pass unchanged. Section 2.2.
- **A cell selector names its file** (S8-E, shape 10). A `CellSel` names no file, so a
  `CellsEqual` runs once in each file and cannot compare one cell of two editions. The kit gains
  `FileCellSel`, which names the file by its sha256 as `Table.doc_sha256` and `FailureKey` do,
  and `CellsEqual` takes `CellRef = CellSel | FileCellSel`. One of `FileCellSel` cells runs once,
  on the files it names, keyed on the file of its first left cell. One that mixes the two is
  refused, since it would run both ways at once. `test_library_shape.py` pins `CellRef`, and
  `test_cells_equal_of_file_cells_compares_one_cell_of_two_files_once` shows the key. Sections
  2.1, 8.2 and 11.4.
- **`same_subject_agrees` compares the facts no edition restates** (S8-E, the Build session's
  answer of December 16, 2026). Section 6.4 said that two editions which print the same row and
  the same subject should print the same value. The relation now compares actuals and adopted and
  proposed budgets alone, never a projection, a target or a revised budget, which each edition
  restates on purpose. On the fixtures every subject would give 2,791 differences among 13,096
  cells on O-2's 50 editions and 5,325 among 16,822 on the cash pages, against 228 among 6,548
  and 508 among 10,087 for the facts. On O-3's nine fixture editions every subject would give 123
  among 3,018, against 24 among 2,592. P-1 and the
  Budget in Brief print no restated subject, so their counts do not move. Sections 3.2 and 6.4.
- **Each later edition is compared with the earliest that prints the subject** (S8-E). The
  four FY2023 editions print the June 30, 2022 counts of Managing Director's Office and TOTAL ALL
  FUNDS 13 higher than the June 2022 edition (decision 24). Comparing neighbours finds 4 of the
  16, since each FY2023 edition after the first agrees with the one before it. The earliest
  edition finds all 16, among 5,949 cells compared on the 20 P-1 editions of FY2022 to FY2026:
  2,706 actuals against a later prior-year column, of which 2,690 agree, 609 prior columns
  against an earlier prior column, and 2,634 adopted budgets across a year's quarters. Section
  6.4.
- **A comparison allows the later table's declared rounding** (S8-E, a choice of the build).
  Each check takes the default tolerance of the later table's `checks_for`: `EXACT` for P-1,
  O-2, O-3 and the Budget in Brief, and `PerOperand(0.1)` for the cash tables. Three cash
  closings print three decimals (fact 9). Section 3.2.
- **`cross_edition_checks` takes the notes, and `compare_editions` reads the checked editions**
  (S8-E). The cash months are dated by CUTOFF notes through `scope_for`, so the function takes
  the records' notes. `compare_editions(checked, notes)` gives one `SeriesReport` for each
  dataset, and `check_command` gives a `CheckRun` of the checked editions and those reports. No
  edition's report holds a comparison, so none reaches a proof, a checks file or a gate, and
  `datadesk check` at the head passes the same 245 gates as at `8febcab`. Sections 3.2, 4.5 and
  6.4.
- **The cash family's cross-table check runs once an edition** (S8-E, follow-up 10(a) of pull
  request 109). Section 3.2 had `checks_for_document` add "the family's cross-table checks", but it
  reads one parse's tables and each cash table is its own parse. `TableEntry.cross_checks` names
  `qcmr_cash.cross_checks` for the four tables, and `cross_checks_for` runs it once on all the
  edition's tables. `closing_is_general` passes at WARN in all 600 months of the 50 text editions.
  Its passes reach the proofs of the cells they read, as O-3's WARN `parent_is_sub_blocks` passes
  do, so the three cash files change: the checks file holds 8,992 results, from 8,392, and the 1,200
  cells it reads, each month's closing and General, gain its id in `check_ids`. No cell's proof kind
  moves, and the rows file keeps its 32,387 rows. Sections 2.2, 3.2 and 8.1.
- **The dataset notes say what the release's checks compare** (S8-E, a choice of the build).
  Each of the five dataset notes read "Every check compares cells within one edition, and no
  check compares a value across editions.", which S8-E makes false. Each now reads "Every check
  of the release compares cells within one edition. Comparisons across editions run at WARN and
  decide nothing." The note reaches the manifest, so `tests/golden/canary_manifest.json` was
  written again from the canary, and only that line changed.
- **`suggest` keeps a candidate that holds in two editions and in more than it fails in** (S8-E,
  shape 16). Section 3.1 had it try the six relation classes. It tries four shapes, no `Ratio` and
  no `CellsEqual`, and the rule is new. A first build that kept each month's column sum on its own
  suggested that the revenue grid's subtotal rows add to Total Cash Receipts in ten month columns, a
  sum that fails in editions with no page fault. The one-column candidates of a parent, or of a
  total and a kind of row, now join in one check that must meet the same rule. On the 50 cash
  editions it finds 17, and
  `test_suggest_fails_only_where_the_declared_checks_find_a_page_fault_as_the_engine_counts` holds
  each failure to a page fault. Section 3.1.
- **`promotions` and `datadesk suggest` wait for step 13** (S8-E, a choice of the build). Shape
  16 made a `datadesk suggest` command optional. The build gives none, since `render_chain` runs
  in tests and no step before 13 reads its output. `promotions` comes with `suggest --promote`.
  A new import contract, "no check or release runs suggest", keeps every `datadesk` module from
  importing `checkedtables.suggest`. Sections 3.1, 12 and 12.5.
- **The 26 scans declare their cash and O-2 pages** (S8-F, shape 12). Each of the 26 scan record
  files gains five `[[table_pages]]` records after its Table P-1 record: `qcmr_obligations` on the
  two pages before the first page of O-3, `qcmr_cash_revenue`, `qcmr_cash_expense` and
  `qcmr_cash_lifecycle` on cash page 1, and `qcmr_cash_balances` on the page after it. They
  declare 104 pages, four a scan. The build drew each page at 300 dpi with its record's turn, as
  `run_ocr` draws it, beside the page before and the page after each run. It read on each drawn
  page that the page stands upright and prints its table's title, and every page of the plan's
  list holds. The O-2 pages of FY2011 Q4, FY2012 Q4 and FY2013 Q4 print the upright year-end
  form, and every page of FY2008 Q1 and Q2 stands upright, so they take turn 0. Every other page
  lies on its side and takes turn 90. No run needs two turns, so no scan has two O-2 records, and
  no declared page has a glyph. `datadesk ocr` prints exactly the 104 pages. Section 2.2.
- **The contract test reads Table P-1's first page** (S8-F, a choice of the build).
  `first_declared_page` took the first page that any record declares. With the new records that
  is page 23 of FY2008 Q1, an O-2 page with no envelope, so the approved run would have paid for
  it. It now reads Table P-1's records alone and gives page 40, whose response is archived.
  Section 11.5.
- **`extract_words` tries a read again, and `fixture` and `crops` stop with one line** (S8-F,
  shape 12, 73-10 and 73-14). `extract_words` reads the archive through `retried`, three tries
  while a read raises `EffectError`. `fixture` and `crops` print an `IntegrityError` through
  `hide_keys` as one line and exit 1, where they printed a traceback. Section 9 already gave both
  rules, so only the comment of `extract_words` in section 4.4 changes.
- **The cash grids of the scans take three legacy eras** (S8-G). FY2008 Q1 to FY2010 Q4 print a
  revenue grid with Under (Over) and a budget column (`legacy`), an expense grid with V.P.,
  Encumbrances, Mergers and a budget column (`with_mergers`), and balance lines with a year
  total (`with_year`), each told by its own captions (C1b). The scans read "Mergers" as
  "mergere" on one page (QCASH-Q26). The legacy budget columns mean the revised budget (a call
  the owner may overturn), and Under (Over) is that budget less the total and the accruals. Each
  grid's era covers 2007-07-01 to 2010-06-30, so a text edition that printed Mergers stops with
  `era_out_of_range` in place of `era_not_found`. These scans print the month captions and
  Total once, over the revenue grid, so where no line of the expense captions prints every
  month, `split_grids` opens the expense grid and the balance lines with the revenue caption
  row, cut after its Total. Sections 3.2 and 6.
- **A column group may print stacked over two header lines** (S8-G, follow-up 3 of pull request
  106). `bind_columns` looks for a group that no single header line prints in each pair of lines
  that follow each other, as the scans of Table O-2 print "CURRENT PROJECTION" over "(OVER)
  UNDER". 25 of the 26 scans then bind both differences. Section 3.1, step 3a.
- **The balances record of a scan names cash page 1 too** (S8-G, follow-up 11 of pull request
  109). Page 1's printed cutoff dates the months of page 2, and a scan's parse reads only the
  pages its table declares, so each `qcmr_cash_balances` record runs from cash page 1 to page 2.
  The OCR pages that the cash tables wait on are 182 in place of 156, and the 104 pages without
  an envelope are unchanged. FY2013 Q4 prints June 30, 2013 on page 1 and May 31, 2013 on page
  2, and page 2's General of June, 434.3, equals page 1's closing balance of June, so page 1's
  cutoff dates page 2, and page 2's own cutoff is a WARN `cutoff_differs` (follow-up 14 of pull
  request 109). Section 5.
- **Page 2 must print all twelve month captions** (S8-G, follow-up 4 of pull request 109).
  `find_balance_page` held the captions above General to July 31 and June 30 alone. Section 5.
- **A damaged printed cutoff is a finding** (S8-G, follow-up 3 of pull request 109 and follow-up
  1 of pull request 111). A month name that no calendar holds, such as "Decemher", or a day
  such as "32," gives a BLOCK `heading_mismatch` that names no day, and a CUTOFF note's value of
  year 0 or of December 9999 is `records_bad_value`, since `scope_for` could not date either.
  Sections 5 and 9.
- **Eight scans print a cutoff other than the quarter's end** (S8-G, fact 4, shape 4). FY2008 Q4,
  FY2009 Q1, Q3 and Q4, FY2010 Q1, Q2 and Q3, and FY2012 Q1 each carry one CUTOFF note for each
  of the four cash tables, 32 in all, with the page and the printed words, read on the page drawn
  at 200 dpi. A month printed without its day means its last day, and without its year the
  edition's fiscal year. Section 5.
- **The pinned rule** (S8-G, shape 13, decision 46, which replaced decision 45). `CellRecords`
  gains `pinned_floor`, and `floored` keeps a cell under the floor of 95 whose words read as a
  number, zero or not, as an `Amount` in a table whose `TableEntry.pinned_floor` says so: Table
  O-2 and the four cash tables, at a least confidence of 0, since decision 46 sets none.
  `assemble` and `verify_cell_provenance` apply it alike. `check_all` gives, through
  `unpinned_values`, a BLOCK `unpinned_value` on its row's page for each such cell that no
  `PASS` of a `BLOCK` check with a bound of zero pins: the check reads it, and every other cell
  it reads is sure, read, corrected or pinned the same way. A `WARN` check, a missing operand, a
  rounded check and an acknowledged failure pin nothing. Words that read as no number, such as
  `O` or `7,4`, stay `Unreadable`, and Table P-1 keeps its floor. A pinned cell keeps `Reading.DIRECT`, and its release row
  matches a sure word's in every column: a run that plants Art Museum Subsidy's year to date
  actual of FY2017 Q3 at confidence 80 and at 99 writes the same row, proof `ocr_arithmetic`
  and check ids `departments_add_up,ytd_variance`, since no release column holds a confidence.
  The build adds no column to tell them apart, a call the owner may overturn. The tests in
  `tests/test_qcmr_obligations.py` and `tests/test_qcmr_cash.py` plant values under the floor in
  text editions: a value alone pinned, a wrong value that fails and stops its edition, example
  9's two values that pass only together and stay unpinned, a chain of two checks, a check that
  misses an operand, and a value that only a `WARN` or rounded check reads. Sections 2.1, 2.2,
  3.1, 3.2 and 9.
- **A lane may drift down a skewed scan** (S8-G, risk 4). `lanes_from_values` let an edge join
  the open lane only within the median height of its first edge, so on the skewed scan of FY2013
  Q2, whose projection difference runs from 628.2 down page 19 to 634.6 against a height of 5.86,
  the lower edges opened a lane of their own and the page failed `lane_unclaimed`. An edge now
  joins within the height of the lane's last edge and within twice the height of its first, so
  lanes only ever join and none grows wider than twice the height. A spy on `datadesk check`
  compared the two rules on all 1,208 pages it cuts, of every table: only pages 19 and 20 of
  FY2013 Q2's Table O-2 change. Two tests fail on the old rule:
  `test_a_column_that_drifts_down_a_skewed_page_is_one_lane_no_wider_than_twice_the_height` and
  `test_each_column_of_the_skewed_scan_of_fy2013_q2_is_one_lane`.
  Section 3.1.
- **Every row of the scans' Table O-2 binds but FY2008 Q1's shaded rows** (S8-G, decision 46's
  "bind the rows first"). The registry gains 14 O-2 spellings of the scans, such as "Hero Award"
  and "Sinking Fund (Debt Service)", each held to the years that the registry's name does not
  bind, and 16 OCR-damaged
  labels, each with the shas of its editions and what the page prints, read on the page drawn at
  200 dpi. The O-2 dossier names no quirk for that damage; QPOS-Q09 is the same damage in Table
  P-1. The rows file gains the departments that print only in the scans, the periods of the
  departments the first scans do not print, FY2008's combined City Rep. / Commerce (QOBL-Q53),
  five Streets divisions, Community Based Prevention Services, Anticipated Workforce Savings and
  three provisions of the total in FY2013, and drops the scans' legend line, "Depts. with forecast
  deficits greater than 1% ...". Three components print under another name before a year: the
  Office of the Exec. Administrator (FY2008 to FY2013) and the Office of Court Administrator,
  Contract Admin. & Program Evaluation (FY2008 to FY2012) and Performance Management &
  Accountability, and Chronic Disease (FY2009 Q2 to Q4, 300,000 adopted) and Chronic Disease
  Control (from FY2012 Q3, 2,950,411 adopted). No page says each pair is one line. The first
  prior year actuals of the two new names, 24,196,169 and 1,338,609, are not the last
  projections of the old, 22,107,250 and 1,830,180, and the two Chronic Disease names print two
  years apart at ten times the size. So each is a row of its own, a call the owner may overturn.
  FY2008 Q1 shades the rows of seven departments with a forecast deficit. OCR reads no word of
  the labels of six, Historical Commission, Human Services, whose line holds no word at all,
  Managing Director (MDO), Office of Supportive Housing, Police and Public Property, so they and
  Human Services' five divisions stay `missing_row` until a record says what the page prints.
  OCR reads "Information Mayors Office" of the seventh, which prints Information Services,
  Mayor's Office of, and an alias of that edition binds it, the sixteenth of the damaged labels.
  Prisons' label joined the words of Police's shade until the line rule of the last entry. The
  IAFF provision of FY2013 Q3 prints "Award under appeal" over the four columns left of the
  adopted budget, which the cut reads as two text cells. FY2008 Q2's
  O-2 page 20 prints a blurred FISCAL YEAR 2008 that OCR reads as 2003, so its
  `heading_mismatch` stays: a HEADER_MISPRINT note would say the page prints a wrong year,
  which it does not. No text edition's row changes (the release dry run of the build).
  `test_every_o2_row_of_the_scans_binds_but_fy2008_q1s_shaded_rows_with_no_label` holds it.
- **A word that ends a little past its lane is that lane's** (S8-G). `cut_line` put a word in
  the first lane that holds its right edge. A lane ends at the rightmost edge of the cells that
  seed it, and a row whose last word holds a letter seeds none, so such a row's cells can end a
  little past their lanes. The Pension row of Table O-2 on page 18 of FY2012 Q1 ends in an OCR
  "o", and its year to date target, `(7,841,215)`, ends 0.38 points past its lane. It fell in
  the actual's lane, the actual's word fell in the variance's, and the target read as blank. A
  word now goes to the first lane whose right edge it is at, before or past by no more than one
  glyph of the word, its width over its count of characters. A spy on `datadesk check` measured
  every word near a lane's edge on the 1,208 pages it cuts: 26 words end 0.01 to 0.48 points
  past an edge, all on the scans of Table O-2, and the next, the stray backtick of FY2025 Q3's
  cash page, ends 3.64 past against its width of 1.71. A rule for a parenthesised number alone
  would move 5 of the 26, since 21 print no parentheses. A second spy cut each of the 34,075 lines
  by both rules: 22 lines change, all on the scans of Table O-2 of FY2008 Q1 and Q2, FY2009 Q1
  to Q4 and FY2012 Q1, and no line of a text edition. Twenty are the rows where a blank cell sat
  beside a two-word unreadable cell, and the other two are FY2008 Q1's line that joined Prisons'
  label to the words of Police's shade and a line of its page 23 that binds no row. FY2012 Q1's
  Table O-2 gate now passes. The other rows now hold the values OCR read where they held a
  blank, and some of those values fail a check or wait for a reading. Two tests fail on the old
  rule: `test_a_word_that_ends_past_its_lane_by_up_to_one_of_its_glyphs_is_in_that_lane` and
  `test_the_pension_row_of_fy2012_q1_holds_each_word_in_the_column_printed_over_it`. Section 3.1.
- **A word that only grazes a line on a scan opens a line of its own** (S8-G). `_ocr_lines` let a
  word join a line whose last word's span met its own by any amount. FY2008 Q1 shades the row of
  each department with a forecast deficit, and on page 24 OCR reads no label on Police's shaded
  row, so the first word of its shade, `¥1,403,612,984`, 7.31 points tall, met the line that
  Prisons' label opened just below it by 0.18 of the label's 5.88 points. It joined that line,
  and Prisons' nine values, which follow it left to right, fell to a line with no label. So
  Prisons bound with the two words of Police's shade, and the reading queue of FY2008 Q1 named
  nine cells of Prisons whose boxes are on Police's row. Two spans now meet when they share more
  than a tenth of the shorter one's height. A spy over the 195 OCR pages of the word cache found
  86,093 joins: two share under a tenth, this one at 0.030 and a margin page number "-9-" that
  grazed Public Property's label on page 21 of FY2008 Q3 at 0.032, and the next shares 0.130.
  Under the new rule only those two pages change: Prisons holds the nine values printed on its
  line, and "-9-" joins the line above, Infectious Disease Control, where it is the same dropped
  prefix, so FY2008 Q3's rows and findings are unchanged. No text page changes, since a text
  layer takes the text rule. Two tests fail on the old rule:
  `test_a_tall_word_that_grazes_a_label_by_a_tenth_of_its_height_opens_its_own_ocr_line` and
  `test_the_prisons_row_of_fy2008_q1_holds_the_words_printed_on_its_line`. Section 3.1.
- **Both balances of a legacy year publish, and the month is canonical** (S8-G, shape 11). The
  scans of FY2008 to FY2010 print the year's opening and closing balance under Total, July's
  opening and June's closing again, and part one gave each Total cell `MeasureSpec.repeats`. The
  two cells of one edition are one subject in one window, so `select_canonical` raised "two rows
  of one subject are of editions that end on one day" on six pairs of FY2008 Q4, FY2009 Q4 and
  FY2010 Q3, and `datadesk release` stopped. It now takes `repeats`, the column each annual cell
  prints again by its table, row key and column. Of the newest edition's rows of a group, a row
  whose cell repeats the column of another row of its edition is left unmarked, so both publish
  and the monthly cell is canonical. Any other two rows of one edition and one group, and rows of
  two editions that end on one day, still raise. `plan_release` builds the map with `measure_for`
  from the measures of each table that an edition of `checked` parsed, passed or not, so the
  measure stays the one place that names a repeat. The key holds no edition, and a row kept from
  the previous release publishes its table, row key and column, so it finds its cell in its own
  edition's parse or in another edition's. When no edition of the index parses the table, a tie
  of kept rows raises as before. The design gave the rule and not its mechanism, so the map is a
  call the owner may overturn. The test
  `test_a_legacy_year_publishes_both_balances_and_marks_the_month_fresh_or_kept` plans FY2008 Q3
  and Q4, then keeps Q4's rows once beside Q3 alone and once beside Q4's own failing parse. A
  dry run of `datadesk release 2026.12.18` now finishes, and its files of `qcmr_cash` and
  `qcmr_obligations` are byte for byte those of a scratch probe that kept the monthly row of each
  of the six pairs. Sections 2.2, 3.2 and 6.4.
- **`budget_basis` names Mergers** (S8-G, follow-up 13 of pull request 109). The scans of
  FY2008 to FY2010 print the expense grid's budget as Total plus vouchers payable, encumbrances
  and Mergers, as `budget_adds_total_and_accruals` declares there, and Mergers carries values in
  FY2008 (page 68 of FY2008 Q3: Employee Benefits -62.2). The definition now ends "and any amount
  printed as Mergers". The revenue grid needs no change: its legacy budget is Total plus Accrued
  plus Under (Over), and Under (Over) is the gap between the budget and the year as the budget
  counts it, not a part of that count. The text reaches only the manifest's vocabulary, so
  `tests/golden/canary_manifest.json` and the vocabulary pin of `tests/test_positions_release.py`
  change with it, and the data files of every dataset keep their shas. Section 2.2.
- **A February caption of a leap year names its month, not its day** (S8-G, a choice of the
  build that the owner may overturn). In FY2008 and FY2012 the scans print "Feb 28" where
  February ends on the 29th: on both cash pages of FY2008 Q1 and Q2 and FY2012 Q1 to Q4, and on
  page 2 of FY2008 Q3 and Q4, whose page 1 prints "Feb 29". The text editions of FY2016, FY2020
  and FY2024 print "Feb 29" on both pages. `_MONTH_CAPTIONS` accepts both days since S8-D, and
  the build dates the column's cells by the calendar month its caption names, as it dates every
  month column, whatever day the caption prints, and keeps the printed caption in
  `caption_printed`. So no published value or period changes. A probe of FY2008 Q4's planned
  release gives page 70's General "Feb 28", 270.3, `point`, period end 2008-02-29, and page
  69's CLOSING BALANCE "Feb 29", 270.3, the same period end, and `closing_is_general` passes on
  that month, so page 2's "Feb 28" balance is page 1's "Feb 29" close. The other choice is to
  date such a column at the day its caption prints.
  `test_a_february_caption_of_a_leap_year_dates_its_month_at_the_month_end` holds it. Section 6.
- **The 26 scans declare their O-3 pages** (S8-H, shape 12). Each of the 26 scan record files
  gains one `qcmr_personal_services` `[[table_pages]]` record after its O-2 record, on the
  plan's run of Table O-3: 323 pages, 11 to 17 a scan, the longest FY2012 Q4's pages 20 to 36.
  The build checked each held City file's sha256 against its record, drew each page of a run and
  the page before and after it at 200 dpi at each of the four turns, as `PdfPlumberReader.render`
  draws it, and ran Tesseract on the top of each drawing. On every page of a run Tesseract read
  the title of Table O-3 at the record's turn and at none of the other three, and the drawn pages,
  read by eye, stand upright and print Table O-3, the Personal Services Summary of the General
  Fund, for the edition's period. The page before each run is Table O-2 and the page after it
  Table O-4. Every page of FY2008 Q1 and Q2 stands upright and takes turn 0. Every other run
  lies on its side and takes turn 90, the year-end runs of FY2011 Q4, FY2012 Q4 and FY2013 Q4
  too, though their O-2 and O-4 pages stand upright. No run needs two turns, and no declared page
  has a glyph. `datadesk ocr` prints exactly the 323 pages and none of the 195 whose responses
  are archived. Section 2.2.
- **Table O-3 takes the pinned rule** (S8-H, a choice of the build that the owner may overturn,
  not his answer). Decision 46 named Table O-2 and the four cash tables. The build gives Table
  O-3's `TableEntry` the same `pinned_floor` of 0, since its numbers under the floor are whole
  positions and dollars that its exact checks can pin, as O-2's are: each printed difference in
  its row, and each metric of TOTAL GENERAL FUND as the sum over the departments, both `BLOCK`.
  The sum of a department's sub-blocks is a `WARN` check and pins nothing. The other choice is
  to leave Table O-3 under the floor of 95, so that each of its faint numbers needs a reading.
  No text edition changes: a text page refuses an OCR confidence, so `pinnable` never keeps a
  cell of one and `floored` returns it as it is, and the nine fixture editions parse the same
  with and without the pinned floor. The tests in `tests/test_qcmr_personal_services.py` plant
  a faint value that a passing exact check pins, a wrong one that stops its edition, and one
  that only the `WARN` sum reads. Sections 2.2, 3.2, 9 and 16 (decision 46).
- **A scan's O-3 columns bind by caption length** (S8-H). A scan draws no rule, so a column
  binds the lane whose caption matches it longest, as Table O-2's do on the scans. The two
  differences take the short captions `Adopted` and `Target` under their group's caption, and
  the budgets the long ones. OCR reads `Target` as `Targot` on the scans of FY2008 Q1 and Q2,
  `Category` as `Catogory`, `O-3` as `0-3`, `0.3` or `D-3`, and the slash of `Department /
  Category` as `I`, and the header words take each. FY2008 Q4, FY2009 Q4 and FY2010 Q4 print
  the in-year form, with its year to date, and the year-end form starts at FY2011 Q4 (step 8,
  fact 19). All 323 declared pages bind every column of their form. The nine text fixtures keep
  their lanes and counts. Section 6.2.
- **`(Original|Current) Target Budget` is the target** (S8-H, a choice of the build that the
  owner may overturn). Eight scans from FY2011 Q2 to FY2013 Q4 print the full year's target as
  `Original Target Budget` or `Current Target Budget`, where the other scans and the text
  editions print `Target Budget`. The build binds all three to the column `target`, one measure,
  since each sits in the same place between the adopted budget and the projection and the two
  differences subtract from it. The other choice is a column of its own for each, which would
  publish the scans' targets under another description. Section 6.2.
- **A target that prints its qualifier takes an era of its own** (S8-H fix round, finding 1 of the
  Codex review). The eight scans print `Original` or `Current` on a header line above `Target`.
  `Binding.captions` reads a caption from the lowest header line from which its regex still
  matches, so the optional qualifier of the target's one regex was dropped from 1,186 release rows
  that print `Original` and 711 that print `Current`, and no one regex can need the qualifier and
  also match `Target Budget` alone. Each form gains a second era, `in_year_qualified` and
  `year_end_qualified`, which the header's `Original` or `Current` chooses and whose target needs
  it; `in_year` and `year_end` exclude those words. A dump of the 26 scans before and after
  differs in the eight scans' era names and target captions alone, and the 50 text editions' rows,
  eras and captions stay byte for byte. Sections 6.1 and 6.2.
- **An OCR mark after a label seeds no lane** (S8-H). The scans of FY2008 Q1 to FY2009 Q4 print
  `Full-Time Positions (1)` once each, and Textract gives the `(1)` no size, so the size rule of
  QOBL-Q48 could not tell it from a value and it seeded a lane. In `checkedtables.columns` a run
  of one `(N)` on a page with no sizes is a mark when it starts less than twice the line's
  median word height after a lettered word: the eight print it 6.6 to 7.4 points off, 1.18 to
  1.55 heights. `parse_label` also splits `(Note N)`, as FY2012 Q4 prints `Full-Time Positions
  (Note 1)`. No fixture lane of the other tables moves. Section 4 (QOBL-Q24).
- **A scan's margin page number is a line prefix** (S8-H, risk 6). OCR reads the sideways page
  number as `-20-` on a row, as `-24-` on a line of its own, or as `I`, so `_LINE_NO` takes the
  dashes and the `I`. Over the 26 scans 289 such words sit in the left margin, and taking them
  away changes no number, no row and no finding but a label's subject. Section 6.2.
- **The rows and names of Table O-3 from FY2008 Q1** (S8-H, fact 21). The rows file gains the
  departments that only the scans print (Camp William Penn, Capital Program Office, City Rep. /
  Commerce of FY2008, Clerk of Quarter Sessions, Fairmount Park, Housing and Community
  Development, Recreation) and the old sub-blocks of Human Services and Public Health, each with
  the years it prints. Through FY2013 Sanitation prints as a department of its own, the entity
  `phl_dept_streets_sanitation` that Table O-2 of the scans uses, and Streets as the sum of five
  divisions in italics, `BREAKDOWN` lines under `phl_dept_streets`, so `departments_add_up` adds
  Streets and Sanitation and `parent_is_sub_blocks` sums the five at `WARN`. `(See footnote
  above)` prints under the Overtime row of three divisions, and of Sanitation in FY2012 Q4; it
  is a note. The names the scans print take aliases with their years, and three OCR
  misspellings take aliases scoped to the one file that prints each: `Office of Housing &
  Community Dov.` in FY2008 Q1, `Sherlff` in FY2011 Q2 and `Board of L & 1 Review` in FY2012 Q3,
  each checked on a 200 dpi crop. Section 7.2.
- **A table line takes an edition label** (S8-H, ENT-Q06). A row of a rows file that holds the
  table's own labels may hold `[[row.edition_labels]]`, each a `label` and the shas of the files
  it holds in, and `schema_for` adds it to the row's labels in those files alone, as an
  `[[alias]]` with `editions` does for an entity. The change is one value type, `EditionLabel`,
  one field of `SchemaLabels`, three lines of `schema_for` and a private model of the rows
  loader, which refuses an edition label that names no file and one on a row that names an
  entity. Table O-3 uses it for `Early Childhood, Youth & Women's Hith.`: the 17 scans whose
  words print it are named by sha, and crops at 200 dpi of four of them show `Hlth.`. Taking the
  label away stops FY2008 Q1 on `unknown_row` again. Sections 3.2, 5.1, 6.1 and 13.
- **Textract's misreadings of the three metric labels are labels of every block** (S8-H). The
  metric labels come from `_METRICS` in `qcmr_personal_services`, not from the rows file, so an
  edition label cannot reach them. FY2008 Q2 prints `Full-Time Positions`, `Class 100 Total
  Oblig./Approp.` and `Class 100 Overtime Oblig./Approp.` in faint ink, and Textract reads
  `Fuß-Time Positions`, `Full-Timo Positions`, `Ful-Time Positions`, `Fuß-Tlme Positions`,
  `Obilg.`, `Obtig.` and `Overtimo`; FY2014 Q2 prints `Approp.` on page 35 and Textract reads
  `Aporop.`. Each is a further label of its metric, with a comment naming the two scans, as S8-G
  did for `Flax Cash Payments`, and is listed with follow-up 13 of pull request 112. A held test
  reads the words of all 76 editions and pins the pages of the scans that print each spelling;
  the cached words show none in a text edition. Section 6.2.
- **A title's comma that OCR reads as a point prints the period end** (S8-H, QOBL-Q04). On
  pages 25, 27 and 33 of FY2008 Q1 Textract reads `SEPTEMBER 30, 2007` as `SEPTEMBER 30. 2007`.
  `period_findings` reads a point between the day and a four-digit year as the comma, and every
  other date still stops its page; Table O-2 shares the rule and only gains. Section 6.2.
- **FY2013 Q1's Non-Rep/Exempt Compensation Package is a section of its own** (S8-H, a choice of
  the build that the owner may overturn). Page 36, drawn at 200 dpi, prints the package as a
  block above TOTAL GENERAL FUND: its heading and one row, Class 100 Total Oblig./Approp., zero
  in eight columns, 3,400,000 projected and (3,400,000) in both differences, with no positions
  and no overtime row. TOTAL GENERAL FUND adds it: with it the departments' projection sums to
  1,338,136,186, the total's, and every Class 100 sum of `departments_add_up` passes, where
  without it three would fail by 3,400,000. The build gives it Table O-2's line,
  `line=non_rep_exempt_compensation_package`, for FY2013 Q1 alone, and `block_schema` gives it
  the Class 100 row alone, so its heading opens a block at Class 100 Total and Zoning keeps one
  Class 100 row. The other choice is to read the block as a note, which leaves TOTAL GENERAL
  FUND 3,400,000 over its departments in three columns, each needing an acknowledgment.
  Section 6.2.
- **One scan's Table O-3 stays blocked on its words** (S8-H, hard rule 4). Round A left 18 scans
  blocked on words. This round binds what the words say: `Hith.` in 17 scans as an edition
  label, the metric misreadings of FY2008 Q2 and FY2014 Q2 as further labels, FY2008 Q1's
  `30.` in its title, and FY2013 Q1's package as a block of its own, each in an entry above.
  All 26 scans now build Table O-3, and the 50 text editions parse to the same rows, cells and
  findings as at `d5d8349`. FY2008 Q2 still stops on `heading_mismatch`: on pages 26, 27 and 31
  the page prints `FY 05 / FY 06 / FY 07` over the prior years' actuals, as a 200 dpi drawing
  shows, and Textract reads `FY 08` for `FY 06`, a wrong digit that no spelling binds. It waits
  for the owner. Every scan's gate also stops on cells that need a reading, which this round
  does not write. Section 6.2.
- **The scans' Table O-3 takes readings and blank notes** (S8-H, hard rule 4). Round C queued
  1,712 cells of the 25 scans that parse: each number under the floor that no exact check pins,
  each cell Textract read as no number, and each blank cell. Haiku readers read each cell blind,
  from a crop with no OCR text, and an Opus reader took a blind second look at each cell they
  could not settle or read with other digits. Round D decides each cell by rule and writes 1,173
  readings, 80 null readings and 29 `BLANK_CELL` notes, and 430 cells take no record, since a
  passing exact check pins Textract's value once the others are in (decision 46). A reading
  records the crop's number only when a reader saw Textract's very text, or a lone o for 0
  (decision 34). A null reading's reason says what the readers saw and names a blind reader's
  differing number. No correction is written. A passing check proves four FY2008 Q1 cells at
  Textract's value though a first reader wrote other digits: Mural Arts' Class 100 year-to-date
  target 148,596 (read 148,598), Homeless Services' overtime year-to-date actual 196,372
  (186,372), Public Health's Administration & Support positions variance 1 (7) and Revenue's
  Class 100 target 12,826,474 (12,828,474). FY2008 Q2 takes none, since its headings stop its
  parse. Sections 2 and 9.
- **A number read with a point in Table O-3 is a null reading** (S8-H, a choice of the build
  that the owner may overturn). Table O-3 prints whole numbers. Outside FY2008 Q1, eleven cells
  read with a point in a comma's place: in three the readers read a point where Textract read a
  comma (FY2011 Q1's `6.604` and `350.988`, FY2011 Q2's `2,642.223`), and in eight Textract and
  the readers both read a point (six in FY2011 Q1, two in FY2014 Q1). A reading of the point
  form publishes a value a thousand times too small: before this rule, FY2011 Q1's difference
  checks failed by exactly the comma form less the point form. A reading of the comma form
  records what no reader saw, so it would be a correction. The build writes a null reading with
  the comma form in its reason, so the cell publishes no value until the owner corrects it
  (decision 36). The other choice is a correction of each now. Sections 2 and 9.
- **The City's own sums in Table O-3 of the scans take acknowledgments** (S8-H, a choice of the
  build that the owner may overturn). With the readings in, 64 exact `BLOCK` checks fail in 19
  of the 25 scans: 30 citywide sums and 34 printed differences. Each was drawn at 200 dpi, and
  each takes one acknowledgment of kind `source_arithmetic`, reviewed by S8-H, in
  `data/acks/qcmr_personal_services/`, as S8-C and S8-G wrote theirs. Five groups, 28 failures,
  share a root: Streets' General Support prints 145,666 as its overtime target less projection
  from FY2008 Q1 to FY2009 Q4 while its projection moves, Early Childhood prints 46,747 as its
  overtime variance in FY2011 Q1 to Q3, Law prints 2,673,618 and 4,127,977 as its Class 100
  differences in FY2012 Q1 to Q3, and TOTAL GENERAL FUND's overtime variance is 1,066 off in
  FY2011 Q2 and Q3 and its overtime difference 3,000 off in FY2014 Q1. The other 36 have
  residuals of 1 to 4 with every operand sure. Before blaming the City, the build tried each
  one-digit change of each operand, kept those that close every failing check reading the cell
  and break no passing one, and drew the 20 such digits at four times their size: each prints
  clearly. In 11 no such change exists. The other choice is to leave each open for the owner.
  All 25 gates pass. Section 8.
- **What stays open on the scans' Table O-3** (S8-H). No exact sum of the 25 is left failing.
  Over them, 76 of 3,126 sums of a parent over its sub-blocks miss at `WARN`, among them
  Streets' 145,666 in seven editions, Human Services' Class 100 in FY2011 Q1 and Q2, where
  Children & Youth prints 268,930,087 as the prior year's actual and FY2011 Q3 prints 56,241,981,
  and Public Health's Class 100 from FY2012 Q4 to FY2014 Q2, whose prior years' actuals miss by
  the 1,902,842 that FY2015 Q4 misses too. 32 of
  798 citywide sums and 60 of 16,657 differences miss an operand, a blank or a null reading. 25
  null readings name a number with which a `BLOCK` check reading the cell passes and none fails,
  among them eight of the eleven comma forms above, FY2008 Q1's `B` for 8 and Streets' overtime
  year-to-date target 13,563 where Textract read 13,553; the pull request lists each as a
  correction the owner may make. FY2008 Q2 still stops on its headings and holds no record of Table O-3. Sections 8
  and 17.
- **FY2010 Q4's cash publishes without its Under (Over) column** (S8-H2, decision 47). One
  `[[dataset.withheld]]` record of `qcmr_cash` names the column `under_over` on the 16 lines of
  the revenue grid of page 70: the 11 that print a value and the 5 under Total Current Revenue
  that print none. The owner was shown 11 cells. A blank cell still publishes a row with no value
  (`to_release_rows`), so naming the 11 alone would leave 5 rows of the column in the release,
  and his answer leaves out the column. Only the revenue grid has a column named `under_over`,
  so `Withheld` needs no table and keeps its type. Decision 23 still parses and checks a withheld
  cell, so the ten sums of `budget_adds_total_and_accruals` that the column fails still block the
  gate. Each takes one acknowledgment of kind `source_arithmetic`, reviewed by S8-H2, in
  `data/acks/qcmr_cash/qcmr_2010_06_30.toml`: the printed parts do not add to Current Revenues.
  The other operands of those sums, Total, Accrued and Current Revenues, then publish marked as
  acknowledged. He was not shown that consequence, so the acknowledgments and the 5 blank cells
  are calls of the build that the owner may overturn. No way inside decision 23 does without the
  acknowledgments, since the checks are declared from the era and the period, not the edition.
  The record decides what is written and not the gate: taken away, the gate still passes and
  the 16 cells publish under the acknowledgments, so the catalog's pin and the release test hold
  it. Under `all_vintages` FY2010 Q4 is the newest edition of the subjects it shares with FY2010
  Q3, so it takes their canonical mark. `datadesk check` passes 318 of 323 gates. A dry run of
  release 2026.12.19 writes `qcmr_cash` at 74 editions, with FY2010 Q4's 691 rows and no row of
  `under_over`. The other four datasets' files keep their shas at `38322dc`, 502 rows of FY2010
  Q3 lose the canonical mark, and with FY2010 Q4 taken out and the marks chosen again,
  `qcmr_cash.csv`, its parquet and its checks file are byte for byte the ones at `38322dc`.
  Section 16.
- **P1's differences take rules as well as cell lines** (S8-I). The precedent holds each difference
  with the old release in one cell line. Round A counted 1,949 parsed cells of the three tables that
  differ from the old release, 2,300 that only it holds and 100,940 that only ours holds. Nearly all
  come from a few causes, such as a table the old release lacks (87,511 cells), an opening balance
  dated to the month before (887) or the old FY2014 Q2 cash being the March 31, 2014 report (266),
  so one line for each would hide the cause. `resolved/qcmr_rules.tsv` holds 100 rules of thirteen
  kinds, and each still checks every cell it covers. The old side takes each cell's year from the
  old release's own tag, so the year-end editions of O-2 and FY2026 Q4 of O-3 that file a prior
  year's actual under the current year (fact 18) each take a `prior_year_filed_current` rule. The
  279 cell lines keep the precedent's five kinds, and decision 47's 11 cells are `withheld`; the
  blind reads of the entry below fill the other 268. P1 passes on the word fixtures and on Table O-3
  of all 76 held editions. It fails on a dropped cell, an extra cell, a right number under a wrong
  period, two departments swapped in FY2017 Q1 and each shape of rule broken, and on the same four
  breaks made in a copy of the data files. Section 8.3.
- **A provisional description is settled by a line of evidence** (S8-I, shape 17). Section 8.3
  gains `descriptions/qcmr.tsv`, one line for each of the 16 provisional columns of the QCMR
  tables, with the page, the caption and its box, the meaning, the sum on the page and the rows it
  holds on. Its test parses each page from its word fixture, runs each sum through the check
  engine at the table's own bound and holds the meaning to `measures.py`. It passes on the 16
  lines, and fails on a sum that does not hold, a meaning or a sum that is not the declared
  measure, a missing column, a wrong caption or box, form or file, and on the declared Under
  (Over) and legacy budget each changed in a copy of the code. Section 8.3.
- **Blind reads fill P1's lines and rules, a null reading claims no relation to Textract's text,
  and labeled files tie the three tables** (S8-I). A null reading accepts its cell as unreadable
  (decision 31), so the test no longer holds its read to Textract's text, which 19 of the 177 reads
  do not hold. It holds what a null reading claims: no published
  value, a reviewed reading with no value that names the cell, and a read. `old_misread` must hold
  ours and neither the old text nor its number. A pilot of 50 crops found Haiku naming single
  digits on the FY2008 scans that the old release and Textract both contradict, so Opus read again
  the 75 cash cells of FY2008 Q1 and Q2 where Haiku's read missed a text, and its read is the
  record there (`agent opus 2026-12-20`); Haiku's is the record elsewhere. The 279 lines are 177
  `null_reading`, 89 `old_misread`, 2 `same_value` and 11 `withheld`. The 63 lines of FY2023 Q1 take
  `old_misread`, a choice of the build the owner may overturn for round B's sixth kind,
  `other_version` (fact 10). 91 of the 96 rules with a crop take Haiku's read. Opus read the other
  five again: three whose boxes cut words, now fixed, and the two `decimal_mark` rules of balances
  and lifecycle, which both readers read with a point where the OCR words print a comma. Sonnet
  read 17 labeled pages, and 1,478 of their 1,542 cells tie to a released cell, its period and its
  value, and 64 blanks to a caption of the page's other grid. Three cells stay out: FICA's
  `(2,800.000)` on page 18 of FY2012 Q4, where what the point means is the owner's call, and
  Atwater Kent's Class 100 Total of FY 05 and FY 07 on page 25 of FY2008 Q1, whose Opus second
  read (`27[689],40[89]` and `250,[689][689]7`) holds ours, 279,409 and 250,997. The tie found
  two published captions that drop a word the page prints: `31` for July 31 in eight cash grids of
  the labeled pages and 2,113 release rows in all, and `Budget Revenues` under `Revised`. Section
  8.3.
- **A cash caption takes the word its lane cuts off** (S8-I fix round). The first lane starts at
  the left edge of its values, so the lane over July held `31` alone, and the legacy budget's
  caption starts at `Budget`, below the `Revised` that FY2009 Q1 to Q4 print over it.
  `core/tables/qcmr_cash.py` now gives the first month the `July` printed right before its `31`,
  and the legacy budget the `Revised` printed alone over its lane on the line above. The labeled
  tie holds every published caption to the page with no list of cut captions, and the caption
  test of the 50 text editions holds `July 31` over each of their 200 first months. Section 8.3.
- **P2 holds five FY2008 gates by name** (S8-J, decision 48). P2 asked for 323 passing gates. The
  lead's `datadesk check` at `ee11d47` passes 318, and the five that stop are all in the scans of
  FY2008 Q1 and Q2: cash and Table O-2 of both, and Table O-3 of FY2008 Q2. The owner agreed to
  start S8-J with the check changed to 318 of 323 and the five named as held. The hub had
  recommended it as decision 35 did at step 7, with the two scans read in a piece of their own
  afterward (`docs/plan-notes.md`). `test_every_edition_of_every_dataset_releases` in
  `tests/test_qcmr_release_plan.py` holds the exact set of 323 gates, so it fails if a sixth gate
  stops or one of the five passes. Sections 15 and 16.
- **Each new dataset says why its FY2008 editions are left out** (S8-J, a choice of the build).
  The catalog of `qcmr_cash`, `qcmr_obligations` and `qcmr_personal_services` held only the note
  on comparisons within one edition, so a reader of the manifest saw the held editions missing
  with no reason. Each now has one note that names its held editions and what stops them, in the
  form of the note on FY2008 Q2's Table P-1 that pull request 93 removed: the unread cells of the
  cash scans, the 11 unbound rows of FY2008 Q1's Table O-2 and the year 2003 that its FY2008 Q2
  headings read as, and the `FY 08` and the 62 open sums of FY2008 Q2's Table O-3. Each count is
  the lead's `datadesk check` at `ee11d47`. `test_every_edition_of_every_dataset_releases`
  requires the note of each held edition. The release plan prints the notes, so the owner may
  rewrite or drop them before the release. No word of `vocab.py` was needed. Design section 16,
  decision 48.
- **The canary serves the three tables** (S8-J). The canary released Table P-1 alone, and
  `UNSERVED_TABLES` kept the cash, O-2 and O-3 tables out of its parse and its catalog. It now
  parses every table of FY2026 Q3 and Q4 from word fixtures and releases four datasets. The seven
  pages of Table O-3 in FY2026 Q4, 23 to 29, are new fixtures that `datadesk fixture` wrote from
  the archived PDF; they parse as the year-end form with 244 rows and no finding, and
  `CANARY_RUN` keeps them out of the runs whose counts the O-3 suites pin. The golden manifest was
  rebuilt on purpose with the command in `docs/progress.md`. The test of a withheld record of an
  edition the index lacks now holds it to the gates of its own dataset: cash and P-1 stop and
  the release leaves them out, and the blocked-release test adds a record to O-2 and O-3 so that
  no dataset has a row. Design section 15, clause C3 of step 6.
- **P1 holds each prior-year rule to every cell of its region** (S8-J, a gap of rule 2). A
  `prior_year_filed_current` rule passed once it claimed one cell, so ours could date one prior
  actual as the old release wrongly dates it, as the Police line of FY2017 Q4's Table O-2 would
  be, and P1 would hold. `held_to_the_old_release` now requires each such rule inside the
  coverage to claim every cell of its region that both sides hold.
  `test_p1_fails_on_a_prior_year_actual_dated_as_the_old_release_dates_it` dates that cell
  FY2017 and finds it unclaimed, with no problem from the comparison. The rule of FY2026 Q4's
  Table O-3 claims all 549 cells of its canary fixtures. Design section 15, clause P1.
- **Follow-up 69-12, the mutants that Table P-1 could not tell apart** (S8-J). Each of the nine,
  rebuilt one at a time at `3574ded` and run against the release plan tests,
  `tests/test_qcmr_cash.py`, `tests/test_qcmr_names.py` and `tests/test_qcmr_release_plan.py`,
  with the code restored after each. Five fail a test. A stated row with no `quantity`, and a
  subject without its quantity, fail `test_the_release_rows_keep_the_printed_cutoff` in
  `tests/test_qcmr_cash.py`. A constant derived window fails `tests/test_positions_release.py`
  in its first form, `FISCAL_YEAR`, and as `QUARTER`. A fiscal `value_year` for every window, and
  a calendar one for the fiscal year to date, fail
  `test_every_cell_of_the_three_tables_matches_the_old_release`. The other four pass, and no
  input of the corpus tells them apart, so no test was forced: every derived column that a table
  declares is a difference with no dims, so a constant `how` of difference and dropped derived
  dims change nothing; no group of `select_canonical` holds rows of two tables or instances in
  any dataset of the fixture corpus, whose instances are all empty; and no passing gate of the
  fixture corpus holds an open `MISSING_TOTAL`. The plan said the new tables tell each listed
  mutant apart, and they tell five apart. The design does not change.
- **The notes on the held FY2008 editions say only what the checks show** (December 21, 2026,
  after the stack landed). The cash note said every result of some checks needs an unread cell,
  but 7 of FY2008 Q1's 13 `receipts_add_up` results, and 9 of FY2008 Q2's, miss only blank cells
  (follow-up 11 of pull request 116). The Table O-3 note counted 62 failing sums with no
  acknowledgment, where 79 fail with none, 62 at BLOCK and 17 at WARN (follow-up 12). On
  December 21, 2026 the hub asked the owner "Should the first release of the three tables go out
  as built once the three manifest notes are reworded?", and he answered "Yes, reword the notes".
  The new words of the two notes are the hub's, and they stay a call the owner may overturn
  (entry 53). A recount at `128d6ff` gives 12 and 11 `check_all_missing` findings in the two cash
  gates, 86 and 83 null readings of their cash cells, and the 7 and the 9 `receipts_add_up`
  results. It gives FY2008 Q2's Table O-3 79 failures, none covered: 62 at BLOCK (13
  `departments_add_up`, 14 `projection_vs_adopted`, 15 `projection_vs_target`, 20
  `ytd_variance`) and 17 `parent_is_sub_blocks` at WARN. `CASH_HELD` and the golden manifest,
  rebuilt with the command of `docs/progress.md`, carry the new words. The note of
  `qcmr_obligations` stays. The design does not change.
- **A correction reads any number a sum proves, or keeps the digits OCR saw** (December 21,
  2026, decision 49, `docs/plans/signed-scan-cells.md`). The owner signed 43 of the 51 proposed
  cells of Tables O-2 and O-3, and 34 of them fell outside both of decision 36's rules (fact 1
  of the plan). `correction_ok` now takes one number word, or one glyph alone, read as another
  number with the sign the word prints, and never confirms what OCR read. `keeps_digits` tells
  a correction that changes no digit, and the gate lets such a cell go with no passing sum in a
  column that declares its decimals, where `assemble` now refuses a correction whose decimals
  are not its column's. A failing `WARN` sum stops a corrected part only when no exact pass
  proves it. The 38 corrections and 5 readings replace their null readings, and the
  acknowledgment `qcmr-obligations-fy2009-q2-total-general-fund-ytd-variance` covers the
  variance total that P04's 0 lets run, one off as its target total is. The held run at the
  head of the build gives 23 of the 24 gates of the 12 editions passing, O-2 of FY2008 Q1
  stopping with the 30 findings it has at `6cfc661`, every result that reads a signed cell at
  bound 0, and the proofs `acknowledged` for P04, `unchecked` for P45 and P46 and `arithmetic`
  for the other 40. The manifest note on corrected rows takes the words of shape 6. Design
  sections 2.1, 3.1, 3.2, 3.3, 9, 12.1 and 16.4.

- **A proof of a correction refutes the scan's value and stands alone** (December 21, 2026,
  shape 0 of `docs/plans/fy2008-cash.md`). The gate tried each corrected cell alone with the
  value OCR read, so two corrections that one sum reads could prove each other: 63 read as 53
  and 10 read as 20 under a total of 73 gave no finding. It also took a text that reads as no
  number to fail every check, so any `PASS` proved such a cell, which `3.810.1` read as 3,810.2
  shows under a cash sum's tolerance. Now one `PASS` must refute the value OCR read and read no
  other corrected cell that needs a sum. A text that reads as no number needs a `PASS` with a
  bound of zero or a correction that keeps its digits. A wider rule, which lets a proof read a
  cell that an exact pass of its own proves, waits until a cell needs it. Each of the 49
  corrections already in the records keeps its proof
  (`test_the_gates_of_the_twelve_editions_pass_with_the_signed_cells`, and the gates of Table
  P-1 and the obligation history). This settles follow-ups 2, 3 and 10 of pull request 119.
  Design sections 3.2, 9 and 16.4.
- **One test of Table P-1 changes its row for the rule above** (December 21, 2026).
  `test_a_reviewed_amount_that_no_passing_check_reads_stops_nothing` nulls two readings of
  FY2008 Q2, which left two corrected prior totals, Board of Pensions on page 39 and TOTAL ALL
  FUNDS on page 40, with one sum, `all_funds_total`, that reads both. The new rule stops both, so
  before the edit `uv run pytest -q tests/test_positions_checks.py` gave 1 failed and 43 passed.
  The hub agreed to two edits. The test keeps every assertion and now reads `actual_other` of the
  Zoning Code Commission with `zoning_code_commission_actual_general` and
  `city_council_actual_other` nulled. Run under the gate of `69ad904` and under the new one, that
  setup passed both times, with the cell a reviewed `Amount` and `MISSING_OPERAND` the only
  outcome that reads it. `test_two_corrected_totals_that_only_one_sum_reads_do_not_prove_each_other`
  keeps the old setup and requires the two findings. The plan's list of files gains
  `tests/test_positions_checks.py`. The design does not change.
- **A part no reader could read stops a sum that adds it if printed** (December 21, 2026, shape 1
  of `docs/plans/fy2008-cash.md`). `PlusIfPrinted` left out every part with no value, so an
  `Unreadable` part was left out as a blank one is, and the sum ran over a page value that no
  reader could read. With the two totals of shape 2 and the null readings of FY2008 Q1 and Q2,
  that gave four false failures, of 68.0, 4.7, 46.3 and 7.9, each the size of the part (fact 4 of
  the plan). Such a part is now a missing operand, as it is under `Plus`. A blank part and an N/A
  part are left out as before. Design sections 2.1 and 8.2, item 3.
- **A cash total leaves out a line that prints nothing** (December 21, 2026, shape 2 of
  `docs/plans/fy2008-cash.md`). `receipts_add_up` and `disbursements_add_up` summed the children
  of TOTAL CASH RECEIPTS and TOTAL DISBURSEMENTS, so a month in which one line prints nothing was
  never checked. Each is now a `ColumnSum` that adds the current year's line with `Plus` and the
  lines under it with `PlusIfPrinted`, under the same id, columns, tolerance and severity. Over
  the 74 cash editions published before this change, 14 results of `disbursements_add_up` and 120
  of `receipts_add_up` go from `MISSING_OPERAND` to `PASS`, all in the ten scans from FY2008 Q3
  to FY2010 Q4. The 948 and 842 that passed are equal in every field, and none fails
  (`test_the_two_totals_run_where_a_line_prints_nothing`). The design names neither check, so it
  does not change.
- **The plan miscounted the rows that gain a check id** (December 21, 2026, clause F15 of
  `docs/plans/fy2008-cash.md`). The clause said that 402 rows of the ten published scans differ in
  `check_ids` and that 40 of them differ in `proof`. The plan's probe counted rows by the exact set
  of fields that changed, and its log gives `"check_ids": 402` and `"proof | check_ids": 40`, two
  sets that share no row. So 442 rows gain an id and 40 of them also change their proof. Over the
  74 editions of the fixtures the build counted `{False: 402, True: 40}`, by whether the proof
  changes. The hub agreed to correct the two sentences during the build. The code and the design do
  not change.
- **Two cells the owner signed keep their null readings** (December 21, 2026, decision 50). He
  signed A056 as 5.8 and A107 as 27.6, where Textract read 5.6 and 27.0. Each sum that reads
  either cell passes with his value and with Textract's, so the gate would stop each correction as
  unproven (fact 5 of `docs/plans/fy2008-cash.md`). They wait for a rule for a reading no sum can
  test, which has a plan of its own. Design section 16, decision 50.
- **A `corrected` line of the QCMR tables stands on its record** (December 21, 2026, shape 6 of
  `docs/plans/fy2008-cash.md`). A line of that kind had to hold the old text and the new in its
  read, and no line had the kind. The blind read of A020 holds 48.8 where the owner reads 46.8, so
  that test could not hold it. The line now names a record of its cell that gives its value, and
  its read stays the blind reader's. Of the 164 null lines of the cells that gain a value, 144 go,
  19 are `corrected` and A067 is an `old_misread`
  (`test_a_corrected_line_stands_on_its_record`,
  `test_the_lines_of_the_signed_cells_keep_their_blind_reads`). Design section 8.3.
- **A signed reading that no sum can test is a record of its own** (December 22, 2026, decision 51,
  `docs/plans/untested-readings.md`, UR). The kit gains `UntestedReading`, `Reading.UNTESTED` and
  `untested_ok`, a records file `[[untested]]`, and the gate `refused_untested_readings`, which
  stops such a cell unless each sum that reads it passes with his value and with the scan's. A
  field on a correction would have let a correction go without its proof. A056 publishes 5.8, A107
  27.6 and the May cell of Locally Generated Non-tax 17.6, each marked `untested` with the proof
  `unchecked` (`test_the_rows_of_the_untested_cells_carry_their_mark`). On the real pages each of
  their six sums has the residuals of the plan's fact 1 at both values
  (`test_each_untested_cell_passes_its_row_and_its_column_at_both_values`). The mark is needed
  because a value that fits its sums is not proven by them. Two rules that would take a correction
  on its fit were tried on 30,511 cells of the 50 text editions, one exact sum that the scan's value
  misses and every sum exact. Given a value 0.1 wrong they accept 9.31% and 8.10% of 61,022 trials,
  and 0.2 wrong 1.62% and 0.47% (a run of December 21, 2026, from the note that `docs/plan-notes.md`
  held for this plan). Design sections 2.1, 2.2, 3.1, 3.2, 3.3, 8.3, 9, 12 and 16.5, with decision
  51.
- **A proof of a correction reads no untested cell** (December 22, 2026, shape 2 of
  `docs/plans/untested-readings.md`). The scan's value could stand in an untested cell, so a sum
  that reads one could pass with the scan's value in both. No correction of the two editions loses
  its proof (`test_no_correction_of_the_two_editions_is_unproven`). Design sections 3.2 and 16.4.
- **The note on corrected rows says "gave" where it said "read on the page"** (December 22, 2026,
  shape 4 of `docs/plans/untested-readings.md`). Seven corrected rows of release `2026.12.23` rest on
  their sum and his sign-off, and their records do not say that the crop shows the value (A129,
  A136, A144, A152, A153, A156 and P44). The note changes in each dataset that holds a corrected
  row. Design section 3.3.
- **Five reasons no longer claim the crop** (December 22, 2026, shape 6 of
  `docs/plans/untested-readings.md`). The reasons of A020, A024, A060, A102 and A109 opened "The
  crop shows" his value, where the blind read on file holds the scan's digit or leaves it open.
  `test_a_reason_claims_the_crop_only_where_the_blind_read_holds_the_value` fails on those five
  as they stood, on A030 as it stood (entry 130) and on no other record. The design does not
  change.
- **A054's reason names the sum that A056 completes** (December 22, 2026, a hub finding made after
  the owner's yes). It said "No sum that reads it runs, since each misses another cell." With A056
  at 5.8 its row runs and passes, so the sentence was false. A run gives the sum and the residual
  that replace it. `test_a_reason_says_no_sum_runs_only_where_none_does` fails on A054 alone with
  the old sentence in place. No sum that reads A015, whose reason holds the same sentence, runs. The
  design does not change.

- **A panel reads a scanned cell, and one go covers a queue** (December 22, 2026, decisions 52 and
  53). The owner said he could not weigh in reliably on the tricky cells, and asked whether the
  work could run with fewer sign-offs. The hub proposed both rules in chat, and he asked for them
  written up as one pull request. No run shows either rule: the panel piece's plan measures the
  first, and the first run under the standing go tries the second. Hard rules 4, 7 and 9 and "How
  work runs here" of `CLAUDE.md` change, with `docs/plans/README.md`,
  `docs/working-with-claude-code.md` and the `codex-review` skill. `docs/queue.md` is new. Design
  sections 16.6 and 16.7 are new, and entries 132 to 141 below list what the write-up adds to the
  lines he saw. Sections 4.2, 4.5, 8.3, 9 and 13, the VAL dossier and the docstring of
  `reading_sheet` each gain a sentence where they named the owner or barred a digit picked by a
  sum. A rebased verdict now carries over on `git patch-id --verbatim`: a run in a scratch
  repository gave one plain id to patches that write `"Other Tax"` and `"OtherTax"`, and two ids
  with `--verbatim`.

## The calls the owner may overturn, in one list

This list holds every call of step 8 that the owner may overturn, as the tree stands at the head of
S8-J. It draws on the text of pull requests 105 to 115 and S8-J, the plan's own list
(`docs/plans/step-08.md`, "Calls the owner may overturn"), the entries above, and the note "What
S8-I leaves for S8-J" that `docs/plan-notes.md` held until this list took it in. Pull request 105
makes no call. A call that two sources name is one entry, and the entry names both. A release file
here is a data file of a dataset (`.csv`, `.parquet` or `.checks.parquet`) or `manifest.json`.

Each entry gives the call and the page or quirk it rests on, its pull request, the choice that was
built, what overturning it changes, and where to look. The entries are numbered once across the
three groups. Counts come from the committed files at `ee11d47` where a file holds them, and S8-J
changes none of those files but the catalog's notes. The note at the end lists each number that
rests on a pull request's text or a hand-over note alone. The sheets and crops are out of git, in
the four folders that "The sheets" names.

### 1. Calls that change what the release holds

#### The cash pages, `qcmr_cash`

1. **Page 1's printed cutoff dates both cash pages** (fact 4). FY2013 Q4 prints June 30, 2013 on
   page 80 and May 31, 2013 on page 81, and page 81's June General, 434.3, is page 80's June
   closing balance. The build dates page 2 by page 1's cutoff, so June publishes as actual on page
   81, and page 2's own cutoff gives a WARN `cutoff_differs`. The plan asked S8-G to stop if the
   two balances differed, and
   `test_page_two_of_fy2013_q4_prints_page_one_s_june_closing_as_its_general_balance` shows that
   they agree. FY2010 Q4's page 71 prints an `Estimate` heading over its later months while page
   70 says `Actual through June`, so its twelve June balance rows publish as actual, and no
   warning names the heading. Eight scans print a last month of actuals other than the quarter's,
   such as FY2008 Q4's "Actual as of May 2008" on page 69, and 32 CUTOFF notes, four in each, date
   their grids by it. Overturning the call changes the kind and period of page 2's months in those
   editions. From the plan's list, pull request 109 (call 7) and pull request 114 (follow-up 7).
   See pages 80 and 81 of FY2013 Q4 and pages 70 and 71 of FY2010 Q4.

2. **Four cells that print three decimals publish as printed** (fact 9). They are the closing
   balances of December in FY2021 Q2 (861.974, page 74) and FY2023 Q2 (1,067.614, page 71),
   January in FY2023 Q2 (1,085.164), and Total Current Revenue of February in FY2025 Q4 (348.697,
   page 82). The build keeps each value as printed, as the old release does. For the three
   closings, `opens_at_last_close` uses the table's `PerOperand(0.1)` in place of `EXACT`.
   Overturning the call changes these 4 cells. From the plan's list and pull request 109 (call 6).

3. **The backtick beside Sales Tax is a mark and never a digit** (QCASH-Q52, fact 9). Eleven
   editions print it right of Sales Tax's accrual. A number it touches publishes without it, and
   the printed text keeps it. In FY2025 Q3 it falls alone in the Not Accrued lane of page 84, so it
   is a WARN `stray_word` and the cell publishes blank. Overturning the call changes Sales Tax's
   accrual in those editions and one blank cell of FY2025 Q3. From the plan's list and pull request
   109 (call 1). See rule 86 of `rules.tsv` in the S8-I sheets.

4. **A blank cell of a sparse column publishes as a row with no value, and no person reviews it**
   (fact 12). The accrual, Not Accrued, voucher, encumbrance, Mergers, Under (Over), budget and
   estimate columns are SPARSE in `core/tables/qcmr_cash.py`, so a blank there needs no note. On
   page 87 of FY2014 Q3, Real Estate Tax prints a Total of 533.2, no accrual and an estimate of
   533.2, so its Accrued row publishes with no value. S8-I's round A counted 3,103 blank rows among
   the 48,133 rows of `qcmr_cash`. Overturning the call drops those rows or asks a review of each.
   From the plan's list.

5. **The gross wage line and Tax to PICA are memo rows** (QCASH-Q28, Q30, Q31). FY2015 Q1 page 81
   prints the gross and net lines with no Tax to PICA, so no sum of the two holds on every page.
   The build publishes both as optional rows of their own that add into no total, and no sum ties
   them to the net line. FY2025 Q2 is in `absent_editions` for the City's net line. Overturning the
   call changes the parent and the checks of those rows. From the plan's list and pull request 109
   (call 5).

6. **The wage tax's entity names the net line.** "Total Wage, Earnings, Net Profits" carries
   `phl_tax_wage_earnings_net_profits` in 774 rows, and it is the City's share, net of PICA. The
   gross line has no entity, so a join on that entity across datasets could mix net and gross.
   Overturning the call changes the `entity_id` of those rows or gives the gross line one. Pull
   request 109 (follow-up 16) leaves the meaning to step 10's tax families.

7. **Lines that print no value are dropped as page furniture.** "Other fund balance adjustments"
   prints with no value on page 1 of all 50 text editions, 32 of them with a lone ".", and a lone
   "." line prints on page 2 of 17 editions, such as FY2017 Q2 page 86. None publishes. Overturning
   the call adds rows with no value. Pull request 109 (call 4).

8. **An unexplained line of nine numbers publishes nothing.** FY2021 Q1 page 71 prints `5.979
   5.452 7.861 5.424 5.452 5.452 5.979 5.627 47.225` between TOTAL CASH RECEIPTS and the expense
   captions. The build keeps it as header, with no finding. Overturning the call publishes it as a
   row, or gives it a WARN that changes no file (follow-up 15). Pull request 109 (call 3).

9. **FY2013's provision for labor obligations is an expense row of its own.** TOTAL DISBURSEMENTS
   adds it, and the build asks it for no estimate. The QCASH dossier names no quirk for it.
   Overturning the call changes those rows' key and parent. Pull request 112 (call 10).

10. **The legacy budget columns mean the revised budget, and Under (Over) is that budget less the
    total and the accruals** (QCASH-Q26, the `legacy` and `with_mergers` forms of FY2008 Q1 to
    FY2010 Q4). Every legacy budget row publishes `version=revised`, under the caption `Budget` in
    FY2008, `Revised` in FY2009 and `Current` in FY2010. L4's sum on page 69 of FY2008 Q4 holds,
    and no sum shows which version of the budget it is, so L4 passes with `revised` or `adopted`
    alike (follow-up 2 of pull request 115). Overturning the call changes the version of every
    legacy budget row of the revenue and expense grids. Pull request 112 (call 12) and pull request
    115 (follow-up 2). See lines 5 and 14 of `docs/evidence/descriptions/qcmr.tsv`.

11. **Both balances of a legacy year publish, and the month is canonical** (shape 11). The scans
    of FY2008 to FY2010 print the year's opening and closing balance again under Total. Both
    publish, and `select_canonical` marks the monthly cell canonical, by a required `repeats` map
    keyed by table, row key and column and built from every checked edition. A tie of two editions
    that end on one day keeps its error. Overturning the call changes `is_canonical` on six pairs of
    FY2008 Q4, FY2009 Q4 and FY2010 Q3, or drops the annual copies. Pull request 112 (call 11).

12. **A February column is dated at the month's end, whatever day its caption prints.** The scans
    print "Feb 28" where February ends on the 29th, on both cash pages of FY2008 Q1 and Q2 and
    FY2012 Q1 to Q4, and on page 2 of FY2008 Q3 and Q4, whose page 1 prints "Feb 29". FY2008 Q4's
    page 70 General "Feb 28", 270.3, dates 2008-02-29, as does page 69's CLOSING BALANCE "Feb 29",
    270.3, and `closing_is_general` passes there. In 2017 and 2025, 120 rows print "Feb 29" in years
    with no such day, and those date February 28. `caption_printed` keeps the printed day in every
    case. Overturning the call dates each such column at the day it prints. Pull request 112 (call
    14) and pull request 109 (follow-up 9).

13. **2,183 cash rows publish the whole caption the page prints.** `31` becomes `July 31` in 2,113
    rows of 63 editions (revenue 847, expense 840, balances 314, lifecycle 112), and FY2009's
    `Budget Revenues` becomes `Revised Budget Revenues` in 70 rows of FY2009 Q1 to Q4. All 3,321
    first-month rows now read `July 31`. Only `caption_printed` changes. Overturning the call gives
    back the lane's own words, as at `f76a15d`. Pull request 115 (call 1).

14. **FY2008 Q4's Under (Over) of the wage tax reads (29.2).** On page 69 the blind reader wrote
    `?`, and the reading keeps Textract's 9 by comparing the glyph with the page's 9s and 8s. No
    check pins it. Overturning the call makes it a null reading, and the cell publishes no value.
    Pull request 112 (call 7). See cell 5 of `qcmr_2008_06_30.png` in S8-G's reading sheets.

15. **`closing_is_general` passes reach the cash proofs.** Page 1's CLOSING BALANCE equals page 2's
    General at WARN in each month, and each pass adds its id to `check_ids` of the two cells it
    reads. That gave 1,200 cells of the 50 text editions its id, and the checks file 8,992 results
    in place of 8,392. No cell's proof kind moves. Overturning the call changes `check_ids` and the
    checks file. Pull request 110 (call 2).

16. **FY2010 Q4's ten revenue sums take acknowledgments** (decision 47). Decision 23 still checks a
    withheld cell, so the ten `budget_adds_total_and_accruals` sums of page 70 take ten
    `source_arithmetic` acknowledgments, reviewed by S8-H2, in
    `data/acks/qcmr_cash/qcmr_2010_06_30.toml`. Total, Accrued and Current Revenues then publish
    marked acknowledged, a consequence he was not shown. Each acknowledged residual, with the three
    published operands, gives back the Under (Over) figure the page prints. For Property Taxes,
    398.9 less 409.8 plus 21.8 is 10.9 (follow-up 6). Two reasons group thousands with a comma the
    page does not print (follow-up 8). Overturning the call leaves FY2010 Q4's cash held, 691 rows.
    Pull request 114 (call 1). See `fy2010-q4-cash-page70-marked.png`.

17. **The withheld record names FY2010 Q4's 5 blank Under (Over) cells too.** He was shown 11
    cells. A blank cell still publishes a row with no value, so the record names 16, and no row of
    the column publishes. Overturning the call publishes 5 rows with no value. Pull request 114 (call
    2). See `fy2010-q4-cash-page70-last-columns.png`.

18. **The withheld record's reason quotes six figures, and the manifest publishes it.** It names
    the printed (1.1), (12.5) and (35.1) and the caption's 0.6, 18.0 and 40.1, which no page
    prints. No earlier withheld reason carries a figure. Overturning the call gives a reason with no
    figures, in `manifest.json` alone. The test pin `UNDER_OVER_REASON` moves with it. Pull request
    114 (call 3).

19. **The 33 cash acknowledgments of fact 8.** S8-D wrote them from the pages, all
    `source_arithmetic`, in 10 files of `data/acks/qcmr_cash/`, 24 of `lines_add_up` and 9 of
    `estimate_adds_total_and_accruals`. FY2025 Q2's 14 come first (`qcmr_2024_12_31.toml`), and its
    residual of 1,975.4 is the net wage line the page does not print. Overturning one reopens its
    failure, which stops its edition. Pull request 109 (call 8).

#### Table O-2, `qcmr_obligations`

20. **Twelve blank cells publish no value.** FY2016 Q1 to Q3 print no number under either
    "Projection (Over) Under" column of Office of Innovation and Technology-911 and Office of
    Sustainability, while each prints its adopted budget, target and projection equal. Each of the
    12 cells has a `blank_cell` note. With the blanks left out the departments add to TOTAL GENERAL
    FUND exactly (FY2016 Q3, `projection_vs_target`, -14,616,379 both ways). Overturning the call
    publishes 0 in each. Pull request 106 (call 1).

21. **Captions leave out the outer headings.** `YEAR TO DATE`, `FULL YEAR` and `FISCAL YEAR` join
    no caption, since the drawn rule would give `FULL YEAR` to three of its five columns. So
    `ytd_actual` publishes `ACTUAL`, and only its window tells it from an annual actual. The two
    differences publish `CURRENT PROJECTION (OVER) UNDER ADOPTED BUDGET` and `... TARGET`, with the
    mark `(11)` kept in FY2026 Q1 to Q3. Overturning the call changes `caption_printed` of those
    columns. Pull request 106 (call 2).

22. **`Streets` of FY2017 to FY2025 is the group, and FY2026's `Sanitation (9)` the department**
    (decision 33 by analogy). FY2017 Q1 adopts 125,560,192 for the one row that FY2016 Q4 prints as
    Streets-Sanitation and Streets-Transportation. So one printed line's FY2025 figures sit under two
    keys. FY2025 Q4 projects 112,339,290 under `phl_group_streets_sanitation`, and FY2026 Q1 prints
    a FY2025 actual of 122,113,339 under `phl_dept_streets_sanitation`. Overturning the call re-keys
    those rows. Pull request 106 (call 3).

23. **Three Finance reserve entities hold across their renames.** Federal Grant Reserve (FY2018 to
    FY2021), Recession Reserve, then Recession and Inflation Reserve (FY2022 to FY2024), and Federal
    Reserve, four printed labels in FY2025 and FY2026. The identity rests on budgets that carry from
    one edition to the next. Overturning the call splits or joins their `entity_id`. Pull request 106
    (call 4).

24. **Departments are ITEM rows and components BREAKDOWN rows with no entity of their own.**
    "Unassigned" (FY2026 Q1 and Q2) is `line=unassigned` under the total. Overturning the call
    changes the rows' kind or key. Pull request 106 (call 5).

25. **In FY2026 the Citizens Police Oversight Commission is its own department beside the Managing
    Director's old row for it** (risk 5). Each printed row keeps an entity of its own, so no row is
    dropped or added to another. Overturning the call joins or drops one of them. From the plan's
    list and pull request 106.

26. **Three renamed pairs stay separate rows.** Office of the Exec. Administrator (FY2008 to
    FY2013) and Office of Court Administrator; Contract Admin. & Program Evaluation (FY2008 to
    FY2012) and Performance Management & Accountability; Chronic Disease (FY2009 Q2 to Q4, 300,000
    adopted) and Chronic Disease Control (from FY2012 Q3, 2,950,411 adopted). No page says a pair is
    one line, and the first prior-year actuals of the two new names, 24,196,169 and 1,338,609, are
    not the last projections of the old, 22,107,250 and 1,830,180. Overturning the call joins each
    pair under one key. Pull request 112 (call 2).

27. **FY2008's City Rep. / Commerce binds as one combined department** (QOBL-Q53). Overturning the
    call splits it. Pull request 112 (call 3).

28. **Anticipated Workforce Savings is a line under Employee Benefits, FY2010 to FY2013.**
    Overturning the call moves the line. Pull request 112 (call 4). See
    `data/rows/qcmr_obligations.toml`.

29. **Three kit rules change only the scans' pages.** A lane may drift down a skewed page (FY2013
    Q2). A word that ends up to one glyph past its lane is that lane's, as Pension's year-to-date
    target `(7,841,215)` on FY2012 Q1 page 18, which ends 0.38 points past and fell in the actual's
    lane before. A word that shares no more than a tenth of a line's height opens a line of its own.
    Spies over the 1,208 pages that `datadesk check` cuts show no text edition's line changes.
    Overturning the call moves words between lanes and lines on those scans. Pull request 112 (call
    6).

30. **A pinned value publishes as a sure one** (decision 46). A value under the floor of 95 that a
    passing exact check pins publishes exactly as a word read at 99 would, and no column tells them
    apart. One example, inferred from the word fixture and the passing gate, is on FY2012 Q1 page
    18. Board of Ethics prints 143,920 as its year-to-date target and actual, Textract read the
    variance 0 at confidence 72.3, and no record covers it. Overturning the call adds a column to
    `qcmr_obligations` and `qcmr_cash`. Pull request 112 (call 1).

31. **The six O-2 acknowledgments of fact 15.** S8-B wrote them, all `source_arithmetic`, four in
    FY2014 Q3 and two in FY2018 Q3, in `data/acks/qcmr_obligations/qcmr_2014_03_31.toml` and
    `qcmr_2018_03_31.toml`. A person checks each against its page before a release. Overturning one
    stops its edition. Pull request 106 (call 6).

32. **S8-G's 86 acknowledgments cover 122 failures of the City's own sums.** In
    `data/acks/qcmr_obligations/`, 69 sit in 18 files (65 `source_arithmetic`, 4
    `source_omission`, 86 failures), and in `data/acks/qcmr_cash/`, 17 sit in 10 files (15
    `source_arithmetic`, 2 `layout_exception`, 36 failures). The two `layout_exception` are FY2010
    Q4's 12 expense budget sums on page 70 and FY2011 Q4's nine revenue estimates on page 58. Two
    roots join four editions each, Employee Benefits' 24,027,400 in FY2009 and Human Services' five
    lines in FY2013. FY2009 Q1 omits Chronic Disease, which Q2 and Q3 print. Five of the 86 sit in
    gates that do not publish, three of FY2008 Q1's Table O-2 (entry 58) and two of FY2008 Q2's cash.
    Overturning one reopens its failure. Pull request 112 (call 8).

#### Table O-3, `qcmr_personal_services`

33. **A sub-block that the registry does not name is a line of its department.** The courts of the
    First Judicial District, the divisions of Human Services and Public Health, the bases of the
    Managing Director, OIT and Public Safety, and Streets' two divisions of FY2016 and FY2017 key as
    `line=<slug>|section=<department>`, with O-2's slugs where O-2 prints the same component. A
    sub-block that is an entity, such as OIT-911, keys by its entity. Overturning the call re-keys
    those rows. Pull request 108 (call 2).

34. **Sanitation and Transportation of FY2016 and FY2017 are lines of the Streets group.** They key
    as `line=sanitation|section=phl_group_streets_sanitation` and `line=transportation|...`, while
    the registry names `phl_dept_streets_sanitation` and `phl_dept_streets` for those years (decision
    33), and FY2016 Q1 prints under them the prior actuals that FY2015 Q4 prints under those two
    entities. The Fable read of pull request 108 would overturn it and key them by their entities,
    with the group as parent, as OIT-911 is. Re-keyed, O-3 gains 12 comparisons and none differs.
    Pull request 108 (call 4 and follow-up 2) and pull request 110.

35. **The canonical rows count a department twice across a reorganization.** FY2024 positions of
    the canonical departments add to 22,360 against a printed citywide 20,865, since Streets' 1,495
    is canonical under `phl_group_streets_sanitation` (FY2025 Q4, page 27) and again under
    `phl_dept_streets_sanitation` (FY2026 Q3, page 32). Education, Children and Families, and
    Community Schools and Pre-K overlap too. Each printed value is intact. A fix needs a publishing
    call on predecessor cells, as Table P-1 had under decisions 23 and 32, and it changes the marks
    or the withheld cells of `qcmr_personal_services`. Pull request 108 (follow-up 1).

36. **A block's printed heading and its mark reach no release row.** `label_printed` holds a metric
    label on every row, so none of FY2015 Q1's 2,310 rows prints "Office of Supportive Housing", and
    FY2026 Q3's "Sanitation *" loses its star. The 22 sub-block keys with no entity are named only
    by their slugs. Overturning the call publishes the heading's words and marks. Pull request 108
    (follow-up 3).

37. **One entity names two scopes across O-2 and O-3.** O-2 keys "Managing Director-Base", "Office
    of Innovation and Technology-Base" and "Office of Public Safety-Base" as the department, while
    O-3 keys each base as `line=base|section=<department>` and the department as the whole office,
    as Table P-1 does. A join on `entity_id` pairs a base with a whole. Overturning the call re-keys
    O-2's three base rows. Pull request 108 (follow-up 4).

38. **The two projection differences publish the group words before their own caption.** They read
    "Departmental Projection (Over) Under" and then their caption, as O-2's do. Overturning the call
    shortens `caption_printed`. Pull request 108 (call 8).

39. **Table O-3 takes the pinned rule** (decision 46 named O-2 and cash alone). Its numbers under the
    floor are whole positions and dollars that its exact `BLOCK` checks pin, each printed difference
    and each citywide sum. 430 of the 1,712 cells queued for a reading took no record for this
    reason. Overturning the call leaves O-3 under the floor of 95, so each faint number needs a
    reading. Pull request 113 (call 1).

40. **`Original Target Budget` and `Current Target Budget` are the target.** Eight scans print the
    qualifier, `Original` in FY2011 Q2 to FY2012 Q1 and FY2013 Q1, `Current` in FY2013 Q2 to Q4. The
    build binds all three captions to the column `target`, and each target row publishes the whole
    caption, in 1,186 rows that print `Original` and 711 that print `Current`. Overturning the call
    gives each its own column and description. Pull request 113 (call 2).

41. **FY2013 Q1's Non-Rep/Exempt Compensation Package is a section of its own.** Page 36 prints it
    as a block above TOTAL GENERAL FUND with one row, Class 100 Total, 3,400,000 projected. With it
    the departments' projection sums to 1,338,136,186, the total's, and without it three Class 100
    sums fail by 3,400,000. Overturning the call reads the block as a note, and three sums each need
    an acknowledgment. Pull request 113 (call 3).

42. **A number read with a point in a comma's place is a null reading.** Table O-3 prints whole
    numbers, and a reading of the point form publishes a value a thousand times too small. Outside
    FY2008 Q1, eleven cells read so. In three only the readers read a point, and in eight Textract
    did too. FY2008 Q1's cells that Textract read with a point take the rule as well. Each publishes
    no value, with the comma form in its reason. Overturning the call writes a correction of each
    now, so each publishes. "The proposed corrections" below counts them. Pull request 113 (call 4).

43. **Five FY2008 Q1 cells are pinned at Textract's value though a reader read them otherwise.**
    Mural Arts' Class 100 year-to-date target 148,596 (read 148,598), Homeless Services' overtime
    year-to-date actual 196,372 (186,372), Public Health Administration & Support's positions
    variance 1 (7), Revenue's Class 100 target 12,826,474 (12,828,474), and Traffic Engineering's
    Class 100 target 2,439,821, which two readers read with a point. FY2008 Q1's Table O-3
    publishes, so these do. Overturning the call gives each a null reading. No sheet draws them,
    since a pinned cell holds no record. Pull request 113 (follow-up 3).

44. **The 44 O-3 acknowledgments of fact 21.** S8-C wrote them, all `source_arithmetic`, in 12
    files. 14 are citywide sums and 30 are printed differences (14 `projection_vs_adopted`, 4
    `projection_vs_target`, 12 `ytd_variance`). Six of their editions have no CI fixture. A person
    checks each against its page before a release. Pull request 108 (call 11).

45. **S8-H's 64 acknowledgments of the scans' Table O-3.** All are `source_arithmetic`, in 19 files
    of `data/acks/qcmr_personal_services/`. 30 are `departments_add_up`, 18 `ytd_variance`, 12
    `projection_vs_target` and 4 `projection_vs_adopted`. Five roots hold 28 failures, among them
    Streets' General Support's 145,666 from FY2008 Q1 to FY2009 Q4 and Law's 2,673,618 and
    4,127,977 on FY2012 Q2 page 28. The other 36 have residuals of 1 to 4 with every operand sure.
    No CI test takes one of the 64 away. Overturning one reopens its failure. Pull request 113
    (call 5).

#### Across the three datasets

46. **A total that misses its own parts publishes as printed, with an acknowledgment**
    (decision 41). Step 8 holds 243 acknowledgments with 279 expects across the three datasets,
    and entries 16, 19, 31, 32, 44 and 45 give them by pull request. Each publishes its cells marked
    acknowledged. Overturning the call leaves each failing edition held. From the plan's list.

47. **Each dataset is `all_vintages`, and its catalog notes are the build's.** So the newest
    edition that prints a subject holds its canonical mark. FY2010 Q4 took it from 502 rows of
    FY2010 Q3. Overturning the call changes `is_canonical` across the dataset. Pull requests 106
    (call 7), 108 (call 12) and 109 (call 9).

48. **`UNAUDITED ACTUAL` is the same column as the year-end actual, with its printed caption kept**
    (QOBL-Q30). In Table O-3 the column is `actual_fy1` in both forms, not the prototype's
    `unaudited_actual`, since the caption prints "Unaudited Actual" in some first quarters and
    "Actual" in others. Overturning the call gives it a column of its own. From the plan's list and
    pull request 108 (call 3).

49. **The archive's file of FY2023 Q1 publishes, and not the version the old release read**
    (fact 10). Its cash differs from the old release in 63 cells. On page 73 the Budget
    Stabilization Fund's June prints 65.1 where the old release has 40.1. Overturning the call
    publishes the other version's numbers. From the plan's list. See
    `cells_2022_09_30_cash_balances_a.png` and the three other FY2023 Q1 sheets.

50. **The meanings that L4's sums leave open.** No page shows what a merger is or whether `mergers`
    is the budget less the other three, what a voucher payable is, whether `accrued` is an accrual,
    what `not_accrued` counts, or which year the year-end form's `prior_actual` is (FY2016 Q4 page
    24 prints `FY 2015 ACTUAL`, published as the year before). Entry 10 holds the budget's version.
    Overturning a meaning changes the measure of that column's rows and the manifest's vocabulary.
    From `docs/plan-notes.md` and pull request 115. See `docs/evidence/descriptions/qcmr.tsv`.

51. **`budget_basis` says what each grid adds to its cash.** It reads "The amount as the budget
    counts it: for revenue, cash plus accruals and any amount printed as Not Accrued, and for
    obligations, cash plus vouchers payable and encumbrances", and since S8-G "and any amount printed
    as Mergers", which follow-up 13 of pull request 109 asked for. FY2025 Q2 prints 6,229.6 + 1.7 +
    35.9 = 6,267.2 for revenue. The text reaches `manifest.json` alone. Pull request 109 (call 10)
    and pull request 112 (call 13).

52. **The dataset note reads "Every check of the release compares cells within one edition.
    Comparisons across editions run at WARN and decide nothing."** It reaches every dataset's entry
    in `manifest.json`. The Fable read would reword it before a public release. Pull request 110
    (call 3).

53. **Each new dataset's manifest says why its FY2008 editions are left out** (decision 48). The
    catalog gives `qcmr_cash`, `qcmr_obligations` and `qcmr_personal_services` one note each, which
    `manifest.json` publishes and `datadesk release` prints. The plan left the words open, so S8-J
    built them as a choice a later release can replace. The cash and Table O-3 notes were reworded
    on December 21, 2026 (the last entry above this list). Cash: "FY2008 Q1 and Q2, the editions
    qcmr:2007-09-30:none and qcmr:2007-12-31:none, are withheld, so this release holds no row of
    them. Their cash pages are scans in which no reader could read many cells, and some of their
    checks have no result that holds every cell it needs, so those checks test nothing. They wait
    for a review." Table O-2: "FY2008 Q1 and Q2, the editions qcmr:2007-09-30:none and
    qcmr:2007-12-31:none, are withheld, so this release holds no row of them. The words of the scan
    of FY2008 Q1 bind none of 11 rows of Table O-2, among them Police and Human Services. In the
    scan of FY2008 Q2 the words read the fiscal year of the headings on page 20 as 2003, and three
    of its sums fail that no acknowledgment covers. They wait for a review." Table O-3: "FY2008 Q2,
    the edition qcmr:2007-12-31:none, is withheld, so this release holds no row of it. On pages 26,
    27 and 31 of its scan the words read FY 08 over the actual of fiscal year 2006, and 62 of its
    sums and differences fail at BLOCK, the level that stops an edition, with no acknowledgment for
    any of them. It waits for a review." Overturning the call rewords or drops a note, in
    `manifest.json` alone. S8-J. See `packages/datadesk/src/datadesk/data/catalog.toml`.

### 2. Calls already settled or moot

54. **The five gates that `datadesk check` holds** (decision 48). At `ee11d47` the cash of FY2008 Q1
    and Q2 stops on 12 and 11 `check_all_missing` findings, each a check whose every result misses
    an operand, since the records hold 86 and 83 null readings of its cells. FY2008 Q1's Table O-2
    stops on 11 rows it does not bind (six departments, among them Police and Human Services, and
    Human Services' five lines), 10 lines of pages 23 and 24 that match no row, and the eight blank
    cells of 'Information Mayors Office' on page 24. FY2008 Q2's Table O-2 stops on page 20's
    heading, which Textract reads as fiscal year 2003, and on three open sums (entry 56). FY2008
    Q2's Table O-3 stops on `FY 08` read for `FY 06` on pages 26, 27 and 31, on 62 open sums, 13 of
    them totals on page 32, and on 555 cells that no record reads. Settled by decision 48, to
    release without the five, and a later piece of work reads the two scans. `docs/plan-notes.md`
    says what each gate needs. Entries 55 to 63 wait with them.

55. **FY2010 Q4's ten open revenue sums.** Under (Over) prints the opposite sign to its caption on
    page 70. Settled by decision 47 and pull request 114 (entries 16 to 18). Pull request 112 ("Open
    for the owner", item 1).

56. **FY2008 Q2's three blurred O-2 sums.** Indemnities 25,013,915 against 25,613,915, Fleet's
    year-to-date actual 12,477,904 against 12,477,964, and Space Rentals 14,629,039 against
    14,529,089. Moot under decision 48. Pull request 112 ("Open for the owner", item 2).

57. **A record kind for a named person's reading of a label or heading.** S8-G asked whether to
    leave FY2008 Q1's and Q2's Table O-2 unpublished, as built, or add such a kind. Moot under
    decision 48. Pull request 112.

58. **FY2008 Q1's three O-2 acknowledgments that rest on one blurred glyph.** Art Museum Subsidy's
    target 2,600,000 against a projection of 2,500,000 (page 23), SEPTA Subsidy's year-to-date
    variance 14,600,250 against a target of 14,500,250, and Environmental Protection Services' target
    9,061,455 against a projection of 9,081,455 (page 24), each with a printed difference of 0.
    Moot under decision 48. When the later piece reads the scan, the owner decides whether they stay
    acknowledged or become open sums. Pull request 112 ("Open for the owner", item 3).

59. **Information Services of FY2008 Q1 binds by an alias of that edition alone, and `Woman's` is a
    label of Early Childhood, Youth & Women's Health there.** Moot under decision 48, since FY2008
    Q1's Table O-2 does not publish. Pull request 112 (call 5 and the second half of call 4).

60. **Fourteen FY2008 Q1 and Q2 cells are pinned though the blind reader saw other digits.** One is
    15,000,000 against 18,000,000 (FY2008 Q1, cell 178). Moot under decision 48. Pull request 112
    (follow-up 3).

61. **466 null readings of FY2008 Q1 and Q2 give a general reason.** Each says only that a blind
    reader could not read every glyph on the 1-bit scan, 184 of FY2008 Q1's Table O-2, 229 of FY2008
    Q2's and 53 of FY2008 Q2's cash. Moot under decision 48. Pull request 112 (follow-up 4).

62. **FY2008 Q2's Table O-3 stays blocked on its headings.** Moot under decision 48. Pull request
    113 (follow-up 1).

63. **The 169 null cash readings of FY2008 Q1 (86) and Q2 (83).** The blind read holds the old
    release's text in 161. In 5 more it differs only by a point where the old text has a comma, and
    in 2 it agrees with Textract and not the old release. One holds neither text, PICA Other
    Governments' May of FY2008 Q2, read 27.8 against 27.0 in both. Moot under decision 48. Pull
    request 115. See `cells.tsv` and cell 16 of `cells_2007_12_31_cash_revenue.png`.

64. **The first month's caption `31`.** Settled by S8-I's fix round, `ca952b0`, which publishes
    `July 31` (entry 13). Pull request 109 (call 2) and the proposal in `docs/plan-notes.md`, whose
    bullet is now stale.

65. **Weigh decision 45 again before S8-G.** Settled by decision 46, the pinned rule. Pull request
    111 (follow-up 12).

66. **The owner may look at the contact sheets before the spend.** Moot, since the paid run of
    December 17, 2026 ran on his go, and S8-G parsed every page at its turn. The records still say
    "the S8-F build" read each page and turn. Pull request 111 (call 3).

### 3. Calls that change no release file

67. **Only actuals and adopted or proposed budgets are compared across editions**, each later
    edition against the earliest that prints the subject. Comparisons run at WARN and reach no file.
    Pull request 110 (call 1).

68. **Each comparison takes the later table's declared tolerance**, `PerOperand(0.1)` for cash and
    `EXACT` for the rest. On the lifecycle that gives 148 differences against 152. Pull request 110
    (call 4).

69. **No `datadesk suggest` command before step 13.** Pull request 110 (call 5).

70. **The FY2026 Budget in Brief restates Finance's FY2025 adopted budget.** It prints payments to
    other funds as 2,500,000 and the total as 27,587,281, where the FY2025 book printed 33,506,714
    and 58,593,995. Both gaps are 31,006,714, the Housing Trust payment, which the FY2026 book prints
    as a row of its own. Both publish as printed. Pull request 110 (follow-up 2).

71. **FY2025 Q3 and Q4 restate October 2024 on the cash expense page.** Both print prior-year
    vouchers payable as 241.8 and total disbursements as 733.6, where FY2025 Q2 printed 51.8 and
    543.6. Q2 is the odd one of the three. Each publishes as printed. Pull request 110 (follow-up 3).

72. **Table P-1's 332 differences across its 76 editions.** 300 are actuals and 32 adopted budgets,
    and 240 are the four FY2013 editions against FY2012 Q4, 60 each, all in Other Funds and Total.
    The Fable read found each side's row sums tie. No one has opened the pages. Pull request 110
    (follow-up 4).

73. **76 of 3,126 sums of a parent over its sub-blocks miss at WARN on the 25 scans of Table O-3.**
    Each publishes as printed. Pull request 113 (follow-up 5).

74. **The contract test reads Table P-1's first page**, so the approved run stays free. Pull
    request 111 (call 1).

75. **A pinned test drops the five new `[[table_pages]]` blocks before it hashes FY2008 Q2's
    records file.** Pull request 111 (call 2).

76. **The FY2008 Q2 record tests are scoped to Table P-1's records** (decisions 36 and 42). They pin
    the same ten corrections and 103 readings. Pull request 112 (call 9).

77. **A closed schema and a typed reader of notes read Table O-3**, in place of the kit grammar.
    Pull request 108 (call 1).

78. **O-3 has its own year check, and `period_findings` reads the month in either case.** Pull
    request 108 (call 5).

79. **O-3's FY-3 and FY-2 columns are required.** All 50 text editions print the three prior years.
    Pull request 108 (call 6).

80. **A block's heading is the longest run of value-less lines above Full-Time Positions that names
    a section.** Pull request 108 (call 7).

81. **Nine O-3 fixture editions, so six acknowledgment editions rest on the held test alone.**
    Pull request 108 (call 9).

82. **The `adopted` caption pattern is `Adopted` alone**, to avoid a `columns_tie` with "Target
    Budgt." in FY2014 Q3 to FY2016 Q1. The published caption is still "Adopted Budget". Pull request
    108 (call 10).

83. **The 63 FY2023 Q1 lines are `old_misread`.** The other choice is a sixth kind,
    `other_version`, which changes the closed list of kinds. Pull request 115 (call 2).

84. **The readers.** Haiku is the record for 204 cell lines and 91 rules, Opus for the 75 FY2008
    cash cells and five rules, and Sonnet for the 1,542 labeled cells. The pilot shows Haiku is
    weaker on the FY2008 scans. Pull request 115 (call 3).

85. **Atwater Kent's Class 100 Total of FY 05 and FY 07 on page 25 of FY2008 Q1 stays out of the
    labeled file**, though Opus's second read holds ours, 279,409 and 250,997. Pull request 115 (call
    4).

86. **FICA's cell on page 18 of FY2012 Q4 stays out of the labeled file.** Sonnet read
    `(2,800.000)`, and Textract's word, at confidence 99.6, is `(2,800,000)`, which ours publishes.
    Which glyph the page prints is the owner's call. If he reads a point, that one O-2 value is in
    question. Pull request 115 (call 5).

87. **The labeled files' reader choices.** The balances pages of FY2015 Q3 and FY2022 Q1 take
    Capital Improvement in place of the duplicated group 2, and the Table O-2 pages of FY2021 Q4 and
    FY2022 Q1 take Employee Disability under Finance - Employee Benefits *. From
    `docs/plan-notes.md`.

88. **The two `decimal_mark` rules of balances and lifecycle.** The readers read a point where the
    OCR words print a comma. The owner's look settles it. From `docs/progress.md` (S8-I). See rules
    87 and 89 of `rules.tsv`.

89. **QCASH-Q07 is corrected.** The old FY2014 Q2 cash is the March 2014 report, and the fact of
    the plan that rested on it moves with it. Pull request 115.

90. **S8-H2 ran with no Plan run and no Codex review of the plan**, though its diff changes what
    publishes. Accepting the track is the owner's call. Pull request 114 (follow-up 10).

91. **FY2026 Q4's seven pages of Table O-3 are new word fixtures, for the canary.** `datadesk
    fixture` wrote pages 23 to 29 from the archived PDF. They parse as the year-end form, 244 rows
    with no finding, and `CANARY_RUN` keeps them apart from the runs whose counts the O-3 suites pin.
    Overturning the call serves the canary Table O-3 of FY2026 Q3 alone. S8-J.

### 4. Calls of the 43 signed cells (decision 49)

The plan `docs/plans/signed-scan-cells.md` lists the first six, and the build adds the last two.
Each changes what a release holds, and the first release that holds the 43 follows the one as
built.

92. **The acknowledgment of fact 5.** P04 publishes only with
    `qcmr-obligations-fy2009-q2-total-general-fund-ytd-variance`. Without it P04 keeps its null
    reading and FY2009 Q2 publishes as before. Its reason and its `reviewed_by`,
    `signed-scan-cells` in place of a stage's id, are the build's.

93. **Five of the 43 are readings and not corrections.** P38, P39, P49, P50 and P51 read the
    text Textract read, so each is a `[[reading]]` with `source = "ocr"`, and a correction never
    confirms what OCR read.

94. **The 43 follow the release as built.** They could wait in one release with it.

95. **The decimals test of shape 2 and the declared columns of shape 3.** They let a correction
    that keeps its digits go without a sum, and the owner was not asked about them. A passing
    `BLOCK` check of bound 0 reads 21 of the 24 such cells all the same, and none reads P45, P46
    or P47. Since December 23, 2026 (decision 54) one reads P45 and one reads P46, so 23 of the 24.

96. **A confusable alone.** A correction may read a `B`, a `D` or a `Q` that stands alone as
    the digit it stands for with no sum. Decision 34 covered a lone `O` in a plain reading. P05,
    P11, P14 and P45 read so, and no passing check reads P45. Since December 23, 2026 (decision 54)
    `departments_add_up` of TOTAL GENERAL FUND's Overtime under `actual_fy1` passes and reads it.

97. **The words of the manifest note** on corrected rows, which every release with one prints:
    "Rows whose value a named reader read on the page in place of the scan's words, so printed
    holds those words, reading is corrected and review_id names the record". O-2 counts 10 such
    rows, O-3 28 and Table P-1 10. Entry 123 replaces the words "read on the page in place of".

98. **The reasons of the 43 records are the build's words.** Each says what the crop of its
    sign-off sheet shows, as the build read sheets `signoff_a.png` to `signoff_n.png`, names each
    passing check that reads the cell by check, row and column, says why a failing one does not
    stop it, and quotes the owner's question and answer.

99. **Call 42 stands for the point forms the owner did not see.** Every point form among the 51
    proposals is a signed cell now, and the eight he did not sign print no point in a comma's
    place. Eight null readings of O-2 in FY2008 Q1 and Q2 still hold a point form, such as
    Pension's year-to-date actual `382.387.999` on FY2008 Q1's Table O-2, and each stays a null
    reading. Four more, of FY2008 Q1's Table O-3, are corrections since decision 54.

### 5. Calls of the FY2008 cash cells (decision 50)

`docs/plans/fy2008-cash.md` lists each of these but 101, 112, 113 and 114, which the build adds.

100. **The gate asks more of a correction** (shape 0 of the plan). It refuses none that is in the
    records.

101. **A test of Table P-1 changes its row.** Shape 0 stops the two corrected totals that
    `test_a_reviewed_amount_that_no_passing_check_reads_stops_nothing` left with one sum, so the
    test reads another row with every assertion kept, and a new test requires the two stops. The
    hub agreed to it during the build. Overturning the call takes shape 0 back, since the old
    setup cannot pass under it.

102. **The two cash totals leave out a line that prints nothing, and a line no reader could read
    stops them** (shapes 1 and 2). The owner was not asked about either. They prove A152 and
    A153, two corrected totals of FY2008 Q2, and they change the check ids of 442 cells in ten
    published scans and the proof of 40 of them, 34 from `unchecked` to `ocr_arithmetic` and 6
    from `unchecked` to `arithmetic`. They change no value.

103. **A cash correction is his reading, and its sum proves only that the scan's value is wrong.**
    Between 3 and 13 values of one decimal pass in place of each of the 17 (fact 2). He was told
    that a check proves these cells, and not this limit. For A020, A024, A060, A102, A109, A129
    and A136 the blind read of December 20 holds the scan's digit and not his.

104. **A056 and A107 keep their null readings**, though he signed both. They wait for the rule of
    question 3. Decision 51 is that rule, and both publish as untested readings.

105. **P42 and P44 change a published table.** Table O-3 of FY2008 Q1 is released, so two blank rows
    gain a value: 20,477,836, as the scan read it, and 110,066 where it read 110,086. The crop
    draws P44's tens digit like an 8, and two exact sums give 110,066.

106. **P09 is recorded though its table stays held.** It reaches no release file until Table O-2 of
    FY2008 Q2 passes its gate.

107. **A015 and A054 publish with the proof `unchecked`.** Each is a signed reading that confirms the
    scan, and each sum that reads it misses an open cell. With A056 valued, A054 is `arithmetic`
    (entry 122).

108. **A009, A013 and A063, which he left blank, differ from the old release**, which holds 11.6, 23.6
    and 3.6 for them. The new release holds no value.

109. **Ten signed values differ from the old release.** Each is his reading.

    | Cell | Edition | Old release | His |
    |---|---|---|---|
    | A020 | FY2008 Q1 | 48.8 | 46.8 |
    | A023 | FY2008 Q1 | 16.0 | 18.0 |
    | A024 | FY2008 Q1 | 780.0 | 790.0 |
    | A060 | FY2008 Q1 | 8.3 | 6.3 |
    | A067 | FY2008 Q1 | 334.6 | 334.8 |
    | A075 | FY2008 Q1 | (121.6) | (121.8) |
    | A093 | FY2008 Q2 | 6.0 | 8.0 |
    | A102 | FY2008 Q2 | 98.2 | 96.2 |
    | A109 | FY2008 Q2 | 360.8 | 360.6 |
    | A136 | FY2008 Q2 | 8.3 | 6.3 |

110. **The May cell of Locally Generated Non-tax in FY2008 Q2 publishes 17.8**, as the scan read it,
    while the evidence leans to 17.6 (question 2). Decision 51 publishes 17.6 as an untested
    reading.

111. **Total Current Revenue's Total in FY2008 Q2 stays 3,696.3** with no record of its own, and the
    acknowledgment of the receipts total rests on it.

112. **The words of the two acknowledgments are the build's**, as is their `reviewed_by`,
    `fy2008-cash`, the plan's name. The owner said yes to both by their numbers. The build read each
    operand on a 300 dpi crop of the Total column of page 68 before it wrote them.

113. **The reasons of the 167 records are the build's words.** Each says what the build read on the
    cell's crop of batch 1, and a correction names the sum the signed list names. Five say that the
    crop does not settle a digit (A129, A136, A152, A153 and A156), and A144's and P44's say that it
    draws another digit than his. Entry 121 rewords five that said the crop shows his value, so ten
    say that it does not settle a digit.

114. **The lines of A030 and A129 are `corrected`.** Shape 6 says that the 17 cash corrections are,
    and also that a line takes the first kind its facts bear out, which for both is `same_value`:
    the old number is his and the read is the old text or the new. The build follows the first
    sentence, so each line of a correction names its record. It changes no published value.

### 6. Calls of the untested readings (decision 51)

`docs/plans/untested-readings.md` lists the first nine, and the build adds the rest. The hub gave
the owner three of the nine before his yes: 116, 118 and 123. The other six are his to read before
the release.

115. **The mark is the word `untested` in `reading`, and the proof is `unchecked`.** The row lists
    in `check_ids` the sums that hold with it.

116. **A107's 27.6 is the value that closes its row.** The scan read 27.0, two blind crop reads gave
    27.8, and two more gave 27.6 with the digit marked as a 6 or an 8 (entry 131).

117. **Any sum that fails, or that a blank leaves unevaluated, stops an untested cell**, an
    acknowledged failure too. A correction may be a part of an acknowledged failure (decision 42).

118. **A cell that no sum reads takes no untested reading.** P40, P41 and P48 of FY2008 Q1's
    Table O-3 stay blank for another reason. One result of the edition's 822 reads each,
    `departments_add_up` under `actual_fy1`, and it is exact and misses an operand. The rule
    refuses a cell for either. P40's sum, TOTAL GENERAL FUND's Class 100 Total, has no value in 3
    cells beside it. P41 and P48 are in one sum, TOTAL GENERAL FUND's Overtime, which has no value
    in 9 cells: these two, 6 other parts and the total. He was told "no sum reads them", and the
    hub found otherwise on December 22, 2026, after his yes. Since December 23, 2026 (decision 54)
    the three hold readings he signed, and both sums pass.

119. **No exact sum reads an untested cell**, so the rule serves the tables whose sums are
    rounded, the cash tables today.

120. **One sum reads two untested cells at most.** A107 and the May cell are two in one column.

121. **Five reasons are reworded in the build's words**, those of A020, A024, A060, A102 and A109.
    No release file holds a reason.

122. **A sum that an untested value completes gives its other cells a proof.** A054 goes from
    `unchecked` to `arithmetic`, and Debt Service-Long Term in July of FY2008 Q1 from `unchecked`
    to `ocr_arithmetic`.

123. **The note on corrected rows changes its words in every dataset**: "Rows whose value a named
    reader gave in place of the scan's words, so printed holds those words, reading is corrected
    and review_id names the record".

124. **A054's reason is reworded** (the hub's finding of December 22, 2026). Old: "No sum that reads
    it runs, since each misses another cell." New: "As 6.4, the check months_add_to_total of
    grid=expense|line=materials_equipment in total passes, 0.0 off under a bound of 0.65."

125. **The words of the three records are the build's**, and so are the notes of their evidence
    lines. The line of A056 says that the owner read 5.8, and those of A107 and the May cell say
    that he signed the value, which its row gives.

126. **The reader of the May cell's crop is `agent astra`, December 22, 2026.** The prompt named
    neither value and outlined the cell in red on a 600 dpi crop. `datadesk crops` does not read
    `docs/evidence/crops/qcmr_resolved.tsv`, whose header differs, so the build drew the crop with
    the same renderer from the row's own box. It printed 17.8.

127. **An untested cell whose text reads as no number raises.** It is a ValueError and no finding,
    since the kit never gives one.

128. **The no-sum test covers two sentences.** It holds "No sum that reads it runs" and "no check
    that reads it passes" on every record of the two editions, not on A015 and A054 by name.

129. **One line of a test the plan does not list changes.**
    `test_the_rest_of_the_records_file_of_fy2008_q2_is_as_it_was` of
    `tests/test_positions_checks.py` pins Table P-1's records of the file and drops the blocks of
    the other tables by their kind. It failed because its pattern did not know `[[untested]]`. The
    pattern now takes that kind, a P-1 block of any kind is still kept, and the pinned sha256
    stays. The hub allowed it on December 22, 2026.

130. **A030's reason is reworded** (found by Codex's review on December 22, 2026, after the owner's
    yes, and allowed by the hub). Its line's blind read is `3,810.1`. Old: "The crop shows 3.810.1
    as drawn, under a rule: its first separator shows little or no tail, in a column that prints one
    decimal, and Textract read 3.810.1." New: "The crop does not settle the first separator, a point
    or a comma, under a rule, in a column that prints one decimal. A blind reader read 3,810.1 and
    Textract read 3.810.1."

131. **A107's reason is corrected.** It said "No reader read 27.6 from the ink", and the owner was
    told the same before his yes to decision 51. It was false. Both blind crop reads by Opus 5.6 of
    December 21, 2026 gave 27.6, with the digit marked as a 6 or an 8 (`a_reads.tsv` and
    `b2_reads.tsv` in `.cache/astra-review/opus56/out/` of the main checkout). The hub wrote the
    sentence first, in the plan, though the message of December 21 had shown him both reads. The
    session found it on December 22, when he asked who said what on the three cells. Asked whether to
    correct it before he decides on the release, he answered "Fix it first". No value changes. The
    quotes of what he was told stay as they were, and the plan and decision 51 now say which of them
    were false. One more was: that no reader on file read his value of A020, A060, A102 or A109 from
    the ink. The same two files hold at least one such read of each. No record repeats that claim.

### 7. Calls of the panel reading and the standing go (decisions 52 and 53)

The hub wrote both rules up on December 22, 2026, after the owner's "Yes, write both changes up
as one pull request". He lands them with that pull request. Entry 132 is the ground for clause 7
of design section 16.6. Entries 133 to 140 are the eight places of section 16.7, in its order, and
entry 141 is what section 16.6 adds to the five lines he saw.

132. **Four sentences the hub gave the owner on December 22, 2026 were false.** Each said what a
    reader or a sum read, and each was written by hand. "P40, P41 and P48 of Table O-3 stay blank,
    since no sum reads them": one exact sum reads each, and misses an operand
    (`docs/plans/untested-readings.md`). "In six, the blind read saw a 6 as an 8 or the reverse",
    of seven flagged cells of Table O-3 of FY2008 Q1: that holds for four, F012, F013, F032 and
    F035 (`docs/plans/fy2008-q1-o3-cells.md`). A107's 27.6 is "a value no reader read from the
    ink", and of A020, A060, A102 and A109 "No reader on file read it from the ink alone": entry
    131 gives the reads that show otherwise. A fifth figure, "10 of the 39", could not be
    reproduced (the row of decision 52).
133. **The rule has seven stops where he was shown five.** The sixth, the public release of step
    13, and the seventh, a change to the rules, come from "I would keep three things with you:
    spend, the first public release and the rule itself". The sixth adds an upload to PyPI. The
    seventh adds the page of the panel piece that he approves and the list of what blocks a pull
    request. Stop 4 adds a clause of a check that no test proves, and stop 5 adds a key or entity
    change, which design section 9 gave him already. Overturning one drops or adds a line of the
    list in `CLAUDE.md`.
134. **The root session alone publishes and lands.** It does so at the top head of the piece, which
     in a run is one pull request or one stack, when the gates and CI pass, Codex's report and the
     Fable read leave no finding that blocks, and the dry run's diff is the one the plan lists. It
     passes `--accept-diff` with the sha of that dry run, which the design and the code call the sha
     the owner accepts. No delegate merges.
135. **A question that a plan or a build would have asked him becomes a recorded call**, what a
    printed number means among them, and an acknowledgment of a printed total that does not add,
    which `gpt-6.3-astra` first checks against the page. Hard rule 7 stopped for the first
    before, and design section 9 gave him the second. To overturn it, he names the kinds of
    question that still stop a run.
136. **The second fix round runs without his go**, for a finding under rules 1, 3 and 4 of "What
    blocks a pull request", and for a clause of the check that no test proves. A finding that
    blocks after it stops the run. A light-track piece keeps its one round.
137. **A false sentence in a record's reason is corrected at once in a run**, in a commit of its own
    that changes no value, and Codex reads that commit. The session of pull request 121 asked him
    first, on December 22, 2026, and he answered "Fix it first" (entry 131).
138. **Each confirmed follow-up goes into `docs/followups.md` in the piece's own pull request.** He
    picks the ones to fix from the digest. Before, he chose which ones the file keeps.
139. **A release in a run does not wait for him to check the reading sheets.** The root draws them
    and names them in the digest. Decision 30 had him check each sheet before the release.
140. **The order of `docs/queue.md` is the hub's**: the 45 cells of Table O-3 of FY2008 Q1, the
    panel, what the panel can settle in the FY2008 scans, what else holds the three FY2008
    gates, the FY2007 reports, then steps 9 to 12.
141. **Section 16.6 says more than the five lines he saw, and in one place less.** A value is a
     candidate only when a read gave it or it fits a read at each glyph the read did not leave open,
     and a sum adds none. The rule reads numbers and no heading or row label. The readers are at
     least three models of at least two vendors. The three grades are tested in order, and `proven`
     asks for a sum that stands alone, as section 16.4 does. The thresholds are set on one half of
     the proven cells and scored on the other. A record of his own wins over the panel's, and a cell
     he signed keeps its record and its value and takes no grade. A plan, a pull request and the
     design cite the read files and do not restate them. Four questions stay open for the plan of
     the panel piece, and each goes on the page he approves. The place where it says less: he saw
     "every cell publishes with a grade", and the rule changes no gate, so an edition that another
     finding holds stays held.

### 8. Calls of the 45 cells of Table O-3 of FY2008 Q1 (decision 54)

A run under the standing go built `docs/plans/fy2008-q1-o3-cells.md`, which lists each of these.
The owner may overturn any of them.

142. **Six earlier reasons are reworded**, those of P17, P20, P21, P39, P45 and P46, a choice of the
    run. Each said that a sum "misses an operand and proves nothing", and P45 and P46 that no check
    that reads the cell passes. The 45 let each of those sums run, and it passes, so each reason
    loses the false sentence and names the sum and the day he signed the 45. What he signed on
    December 21 does not change.
    `test_the_six_earlier_reasons_change_by_the_sentences_of_shape_3` holds each to its words before.

143. **A reason names no later report**, a choice of the run. His sign-off rested in part on what
    later reports print. A reason of the 45 holds Textract's text, the sums of its own edition that
    read the cell, and his answer.

144. **No reason says what the crop shows**, a choice of the run. For 38 of the 45 one of Astra's
    reads on file leaves a glyph open or gives another text (`ink` of
    `docs/evidence/signed/fy2008_q1_o3_cells.tsv`), and those reads are out of git. So the 38 rows
    carry no mark of doubt. The value of each is the one he signed. Whether the panel reads a signed
    cell again is an open question of design section 16.6.

145. **F020, F021 and F032 are read by a `WARN` sum alone**, a choice of the run. Each keeps the
    scan's digits, and the sum of its department's parts passes exactly, so its row says
    `arithmetic`, as the release's rule gives it for any passing sum.

### 9. Calls of the panel's blind reads

A run under the standing go builds `docs/plans/panel-readings.md`. These are the calls of its first
pull request that the plan did not settle. None changes a published value. The owner may overturn
any of them.

146. **`collect` takes an answer from the call's log**, a choice of the run. The plan's Codex line
    also wrote the last message to a file with `--output-last-message`. The log holds the same
    message, so the line drops the flag, and no second file can differ from the log. The line runs
    in the batch folder, so it drops `--cd` too.

147. **Opus may ask for a number that its batch lacks**, a choice of the run. In the trial it asked
    for `020.png` to `025.png` after the 19 images, and none exists. The plan refuses a `Read`
    outside the batch folder, and these are inside it and open nothing. So the log check refuses a
    path outside the folder and an image that never opened, and the prompt says where to stop.

148. **A rule cell holds a digit or is one glyph**, a choice of the run. That is how code tells a
    number from a label, as `Award under` and `appeal` in the total columns of Table O-2 of FY2013
    Q3, which a reading leaves null. It gives the plan's 1,058 cells and no other.

149. **A letter that OCR confuses for a digit is a glyph to name**, a choice of the run, by the kit's
    own list (`prints_confusable`). So the classifier reads the `B` of `12B`. A letter off that list,
    as the `a` or `t` that OCR read for a lone zero, leaves the cell with no ink read.

150. **The cut and the grid of the classifier**, a choice of the run. A glyph is a grid of 16 by 24
    points. A page's advance is the middle one of what its clear words give, and a column whose ink
    is all low on the line is dropped as a comma or a point, since the commas of FY2008 Q1 and Q2
    touch the digits beside them. These were set by how often the cut gives OCR's count of digits,
    and never by which digit it named. The cut gives that count for 589 of the 603 cells. In 25 of
    the 589 the scan's marks make no number of the column, as `6.525.771`, so 39 cells have no ink
    read.

151. **The votes keep their order in the file**, a choice of the run. `reads/ink.tsv` gives each
    glyph's digits from the best to the last, as `6:5,8:4`, so the file says how a tie went. A cell
    with no ink read has a line that says `none`.

152. **A contract keeps the checks from the reads**, a choice of the run. The import rule `a read of
    the panel sees no check` stops `core/panel/reads.py` and `core/panel/ink.py` from importing a
    check, a release module or the score cells. Section 12.5.

153. **An OpenAI call names its reasoning effort**, a choice of the run. The line passes
    `-c model_reasoning_effort=xhigh`, the effort of the owner's Codex settings on December 23,
    2026. Without it a change of those settings would change the reader, and neither the log nor
    `runs.tsv` would show it. The 64 calls to Opus named none. The user settings of Claude Code
    said `high` that day, and no log says which effort a call used.

### 10. Calls of the panel rule and its score page

The second pull request of `docs/plans/panel-readings.md` builds the rule. It rewrites clauses 1, 2,
5, 6 and 8 of design section 16.6 and the four open things, as the plan's "The design" says, and
item 9 of the page will show him each one. These are the calls that the plan did not settle. Entries
154 to 166 are choices of the run, and none changes a published value. None of them was made from a
real read: two of the three models had none when the code was written, and every test of a value uses
made-up reads. Entries 167 and 168 came after the first score of the real reads.

154. **`THRESHOLDS` is a constant of the code, and a test holds it to the pick.** It stood at the
    strictest setting until all the reads were in, and now it is the setting half's pick: `models`, 2
    and `open_3`. `datadesk panel score` prints no page while the two differ. Section 16.6.

155. **At `rank` the classifier is no read.** So a setting that asks for its read, `all` or
    `models_ink`, grades no cell `agreed` by its reads at `rank`, and only other reports can. The
    plan gives the settings and not what this pair means. The page says it.

156. **A letter in OCR's text gives no value.** The `B` of `12B` leaves OCR with no read of that
    cell, where the classifier reads the glyph (entry 149). The kit lexes no letter as a digit.

157. **23.6 and 23.60 are one candidate**, shown in the fewest decimals that a read gives it.

158. **A sum is no proof beside a corrected cell that needs one or an unpinned number.** The plan
    names untested and uncertain cells. The gate holds a correction's proof to the same list, so
    `unsure_cells` in `core/checks/run.py` tells it for both. A sum with no printed total counts as
    a failure, as it does at the gate.

159. **Two proven candidates prove neither, and two with support agree on neither.** The cell goes to
    the next grade that holds.

160. **A rounded sum proves a value against the other candidates alone.** Clause 6 says so, and one
    far misread is enough to meet it. Take A013 at the setting `models` with made-up reads. Six
    that give 23.6 grade it `agreed`. When one of the six gives 28.6, both sums fail with that and
    the cell is `proven`, and they would pass with 23.8 too. When it gives 23.8, the cell is
    `uncertain`. A test holds all three. The page says that such a sum can pass with a value that
    no read allows.

161. **At `open_3` and `open_2` a glyph opens to every other digit with that many votes**, and not to
    the second alone. A read that this leaves with more than three open glyphs gives no value, as a
    model's does.

162. **The page counts each digit of a pair, and each run of a model on its own row.** It compares a
    read with the proven value only where both have the same number of digits, and it counts the
    digits it could not compare. A wrong value is every model's when each gave it in one of its two
    reads or more.

163. **`score` and `decide` read the bucket.** The plan says that `batches` and `ink` do. The other
    reports of a cell come from a check of every edition, which reads the words. Section 4.2.

164. **The page finds his readings by their records.** A correction and an untested reading name him
    in `read_by`. A plain reading names no reader, so its reason must say "the owner answered".
    That gives 269 readings, 65 of them on scored cells. His question and answer on the first batch
    are quoted from the same reasons.

165. **A `[[panel]]` record takes the id of the null reading it replaces**, so `review_id` still leads
    to the same cell. A cell with no candidate gets no record. Section 4.2.

166. **The core may import `itertools.product`.** The rule needs every way to fill a read's open
    glyphs, and the score needs the 32 settings. The function has no effect. The pin of
    `tests/test_purity.py` names it, and the list of section 11.1 already holds `itertools`.

167. **The classifier ranks an uncertain cell's candidates before the models do**, a change to the rule
    that the owner approved. Clause 6 and shape 7 had the models first. On the setting half, at the
    setting it picks, 107 cells were `uncertain`. The candidate ranked first was the proven value in
    71 of them with the models first and in 95 with the classifier first. In 34 cells one
    order alone is right, the classifier's in 29 of them. It leads both where OCR misread the
    cell (10 of 10 against 8) and elsewhere (85 of 97 against 63). `gpt-6.3-astra` gave 47 of 170
    printed 6s as an 8, and `gpt-6.2-sol` 54 of 215 and 50 of 204 printed 5s as a 6. No sum ranks a
    score cell, so the change acts where the sums and the other reports leave a tie. The scoring half
    had been counted once under the old order, 59 of 103. Section 16.6, clause 6.

168. **A point before three digits reads as a comma in a column of whole numbers**, a change to the
    rule that the owner approved. On five score cells the scan shows a point where a comma belongs,
    as `24.101`, and every read but one gives that text. The column takes no decimals, so no read
    gave a value and the cell stayed blank. He had signed such readings himself. A column that prints
    decimals, or prints them as they come, keeps its point. `524,` still gives no value. Section 16.6,
    clause 4.

    For both, he was asked on December 23, 2026 "Should I make both changes to the rule before I
    build your score page?" and answered "Yes". The question came with the counts 71 and 95 of 107,
    the pairs 6 and 8 and 5 and 6, that A013 would publish 23.6 and not 23.8 and stay uncertain, the
    six cells that stayed blank with `24.101` as the example, that the thresholds would be picked
    again and the scoring half scored again, and that the page would say that the rule changed after
    a first score. The setting half picks the same thresholds under the changed rule.

### 11. Calls of the panel's grades in the release

The third pull request of `docs/plans/panel-readings.md` carries each grade into the release and
rewrites clause 10 of design section 16.6, as the plan's "The design" says. These are the calls that
the plan did not settle. Entries 169 to 179 are choices of the run, and none changes a published
value. None of them was made from a real read. Entries 180 and 181 hold the first batch, which the
real reads give, and entry 182 is on the score page.

169. **The panel's own records are taken away before the rule runs.** The rule skips a cell with a
    record, so `[[panel]]` records would empty the first batch and change the page. A record keeps
    the id, page, box and `seen` of the null reading it replaced, and `before_the_panel` turns it
    back into that reading for `score`, `decide`, `batches` and `ink`. The gate and the release see
    the records. A test writes made-up records and finds the page, the first batch and the printed
    records unchanged. Section 16.6.

170. **The gate and the rule hold one proof.** The proof of clause 6 moved, unchanged, from
    `core/panel/rule.py` to `proven_alone` in `core/checks/run.py`, and `refused_panel_readings`
    calls it with the record's other candidates. Section 3.2.

171. **A sum beside a proven panel cell proves nothing.** Shape 9 of the plan names uncertain cells
    alone. Clause 6 also excludes a cell "whose own proof is a sum", so both kinds prove no
    correction and no other panel cell, and pin no number under the floor. An agreed cell counts as
    sure, as a reviewed one does. Sections 3.2 and 16.6.

172. **An uncertain row is not published without its other candidates.** `plan_release` gives
    `panel_candidates_missing` when no record has the row's id. That can happen to a row that a held
    edition keeps from an earlier release after its record is gone. A kept row takes the candidates
    of the record that has its id now. Sections 3.2 and 9.

173. **The other candidates stand in the note as the page prints them**, and not in the row's
    dollars, so a reader can compare them with `printed`. The note says so.

174. **A release reads the read files only when a record is graded `uncertain`.** No other note needs
    the share. It stops when a scored cell's read is missing or when the thresholds are not the pick.
    Section 4.5.

175. **Kept rows need the approval too.** `ReleasePlan.panel_rows` counts each panel row of the
    release, those of a held edition among them, so a new page asks him again before any release that
    still holds a panel value. Section 4.5.

176. **`first_batch.tsv` has a `table` column**, since the first batch is of two tables: `table`,
    `row_key`, `column`, `field`, `before` and `after`. The test that reads it also writes its text.

177. **The section as it stood is a file**, `docs/evidence/panel/clauses_before.md`, copied from
    `f09d0e1` and pinned by its sha256, since a test cannot call git. Item 9 compares the words of
    each clause and of the open things, so a line that wraps elsewhere is no change. A test holds
    the clauses it shows to the ones that the section's first paragraph names. Section 16.6.

178. **`checkedtables/lex.py` did not change.** The plan lists it. A panel reading may change any
    glyph, so no test compares its number with the text, and `_read_number` of `records.py` reads it.

179. **The last total of design section 12.4 was stale.** It gave 127 modules and 16,431 lines under
    a grand total of 121 and 16,942. It now adds the QSMR's 13 modules and 1,290 lines to the total
    above it.

180. **A009, A013 and A063 take the panel's records.** The rule gives 11.8, 23.6 and 3.6, each
    `uncertain`, with 11.6, 23.8 and 3.8 listed. `docs/evidence/panel/first_batch.tsv` lists each
    field of a release row that changes: three values from null, and `check_ids` or `proof` on 64
    other rows, whose sums missed one of the three. The old release holds 11.6, 23.6 and 3.6. So
    A009 keeps a cell line, now `corrected`, and the lines and crops of the other two are gone.
    The design's sentence on `corrected` names the panel. Section 8.3.

181. **A015's reason names the sum that now reads it.** It said "No sum that reads it runs, since each
    misses another cell." With 11.8 in A009 its month runs and passes, 0.0 off, and its proof goes
    from `unchecked` to `arithmetic`. That sum rests on A009, which is uncertain, and the reason says
    so. `test_a_reason_says_no_sum_runs_only_where_none_does` fails on A015 alone with the old
    sentence in place.

182. **The score page says four things that the plan did not ask for.** The last read of the piece
    found that the page left them out, and the owner approves the rule from this page alone. It
    gives what each choice of reads does on the second half, how often the classifier's best digits
    give an uncertain value, how the cells came out that turn on the two digits of the first batch,
    and that no reader is asked for a digit outside the box that OCR drew. At 2 reports and
    `open_3` the choices give these counts.

    | Reads | `agreed` | Wrong | `uncertain` | Wrong | Right in all |
    |---|---:|---:|---:|---:|---:|
    | `all` | 178 | 0 | 121 | 18 | 281 |
    | `models_ink` | 181 | 0 | 118 | 18 | 281 |
    | `models_ocr` | 192 | 1 | 107 | 14 | 284 |
    | `models` | 200 | 1 | 99 | 14 | 284 |

    The pick stays `models`, since the setting half makes it and no count of the second half may.
    The sentence on the share of uncertain cells now also says how many of their values are right,
    85 of 99, on the page and in the release's note. No value, grade or threshold changes, and no
    count that the page gave before. Section 4.5.

### 12. Calls of the headings and the second batch

The first pull request of `docs/plans/panel-fy2008.md` made these on December 24, 2026. No grade,
threshold or published value changes. Entries 186, 190 and 192 are choices that the plan left open.

183. **`NoteKind.HEADER_MISREAD` joins the pinned list**, with `reread_headers` in
    `core/records.py` and the finding `header_note_unproven`. Four notes give the headings of pages
    20, 26, 27 and 31 of FY2008 Q2. A run over the two tables before and after gave the same cells,
    readings and results, and only the four `heading_mismatch` findings went. Sections 2.2, 3.2, 9
    and 11.4.

184. **`reread_headers` takes a fourth parameter, the table's `BodyRule`.** The plan gives it the
    notes, the sha and the pages. The header is the lines above the body, and the rule for the body
    is each table's own. Section 3.2.

185. **`load_records` refuses a heading note whose `value` has another count of words than its
    `printed`**, as `records_bad_value`. Each word takes the word at its place, so another count has
    no meaning. Section 3.2.

186. **A heading note is refused in two cases that the plan does not name.** One is a note whose
    `printed` stands twice in the header of its page, since nothing says which one it means. The
    other is a second note on the same words. Section 3.2.

187. **A batch is a pinned list**, `docs/evidence/panel/batch_cells.tsv`, and no longer the cells of
    the gates that pass. So `PanelScans` loses `first_batch` and `columns`, `before_the_panel` takes
    the list and a batch, and `score` and `decide` no longer stop when the owner signs a cell of the
    first batch or its gate stops passing. `decide` prints no record for a cell that he signed.
    `scores.md` keeps its sha256, `cf2a730f`. Sections 4.2, 12.3 and 16.6.

188. **The code that finds the doubted and the freed cells is in the test**, not in `core/panel`.
    Only `rule_cells` and the checks are the product's. The list is written once and read from then
    on, and `test_the_batch_cells_are_the_archive_s` draws it again. Batch 2 came to the plan's 813
    cells: 239 `rule`, 9 `doubted` and 3 `freed` of Table O-2, and 555 `rule` and 7 `doubted` of
    Table O-3.

189. **`batches`, `collect` and `ink` refuse more**, which closes follow-ups 124-4 to 124-7.
    `batches` wants an empty folder, and it ends the name of a call's folder in the first eight hex
    digits of the prompt's sha256, as in `r1_b33_46f3b9a1`. `collect` wants each log to name that
    folder and an Opus log to open nothing but its images and prompt, and it builds every file
    before it writes one. `ink` and `batches` stop when a page has no envelope. Section 4.2.

190. **`collect` replaces a read that the read file holds and `runs.tsv` does not list.** Such a
    read is of a `collect` that stopped before its last file, and its call is taken again. The
    other choice is to stop until someone removes the lines by hand. Section 4.2.

191. **`ink` reads each batch from its own checkout.** The votes of a batch come from the clear
    words of its pages, and a later batch's records change them. Written with made-up records of
    every cell of batch 2 in place, the 603 lines are the same. Sections 4.2 and 16.6.

192. **A new record's id is the edition's stem, `o2` or `o3`, the row and the column**, as
    `qcmr_2007_12_31_o3_streets_sanitation_positions_actual_fy1`. The section or the department
    comes first, without `phl_dept_`, then the line, then the metric. For each cell of batch 2 with
    a null reading the function gives the id that the file has, and the other ids are new and
    unlike. Section 4.2.

193. **`render_panel` raises for a cell that a record already reads.** It takes the null reading of
    a cell when there is one and writes a record without one when there is none. A record with a
    value, or two records of one cell, is a bug of the caller. Section 4.2.
194. **One call of the panel is answered by Opus 5.5.** A safeguard of Opus 5.6 stopped the first run
    of batch 52 on December 24, 2026, and stopped its one repeat after 16 of the 19 images. Claude
    Code gave the repeat to Opus 5.5, and the owner took that answer (decision 56). `model_of` holds
    the one exception. It stands under clause 2 as a paragraph of its own, so the clause keeps the
    words of the page that he approved, whose scores are of Opus 5.6. Section 16.6.

### 13. Calls of the code that decides the second batch

The code of the third pull request of `docs/plans/panel-fy2008.md` was written on December 24, 2026,
on made-up reads, before its author saw a read of batch 2. `decide`, the thresholds and the numbered
clauses of section 16.6 are as they were. Each entry but 195 is a choice that the plan left open.

195. **`decide_batch(edition, cells, thresholds)` takes one edition**, a mapping of its `BatchCell`s
    to their `CellReads`, and returns a `DecidedBatch`: why each doubted number went blank, the
    decisions of each step, and the last decision on each cell. It replaces `decide_cells`, and
    batch 1 comes out with the records it had. Sections 4.2, 12.3 and 16.6.

196. **No round leaves out a cell.** The plan lets a round skip a cell that shares no result with one
    that the last round settled. The code runs the checks on the cell's own rows instead, so every
    cell is decided in every round. With the text of OCR as every read, Table O-2 takes 9 seconds
    and Table O-3 takes 29. A property test holds the steps equal to those of a replay that runs
    every check on the whole edition. Section 16.6.

197. **What contradicts a doubted number** is each `BLOCK` sum that fails with it and reads no rule
    cell of the batch, and the other reports when none prints that number. A value that a read
    allows and that mends any one of them is enough. Each doubted number is judged on the edition
    as the batch found it, and those that go blank go blank together. The sentence that says why
    opens the reason of the record. Section 16.6.

198. **A cell is decided again with its own record left in place**, since `decide` tries each value in
    the cell anyway. A `proven` cell in no failing result takes a new record only when its grade or
    its value changes. Section 16.6.

199. **Any answer but the held value counts as read otherwise**, one with a glyph left open too. So
    the panel reads that number in batch 3, or its sum holds the edition when the panel has read it
    before. Section 16.6.

200. **Batch 3 decides no cell of batch 2 again.** `load_batch_cells` refuses a cell that two batches
    name. If a new value of batch 3 breaks a sum that a settled cell of batch 2 reads,
    `test_no_settled_cell_of_the_records_sits_in_a_failing_result` fails, and so does the gate when
    the sum is of severity `BLOCK`. Section 16.6.

201. **`panel sums` writes the rows of batch 3 and prints the acknowledgments.** The rows are data
    that code alone gives. An acknowledgment changes what a gate lets through, so whoever builds the
    piece puts it in its file. Its `reviewed_by` is `datadesk panel sums`, its reason names the
    calls, and it is printed only when no cell waits for batch 3. An operand with a record of any
    kind, one that prints a dash and a sum with no total are never read as held. Section 4.2.

202. **`sum_checks.tsv` has a `sums` column**, the open sums that asked for each operand. A sum that
    passes once batch 3 is in is then still on the page. Sections 4.2 and 16.6.

203. **Four modules hold the work of one.** The plan puts `decide_batch` and `batch_page` in
    `core/panel/batch.py`, at 300 lines. The order is there with 219, the check of the sums is in
    `core/panel/sums.py` with 134, and the page in `core/panel/page.py` with 156. The two new
    commands are in `shell/run_batch.py`, since `run_panel.py` is at 590 lines. Section 12.3.

204. **`other_figures.tsv` lists a figure when any other report prints another number for it**, with
    each report that prints it, one that agrees too. The plan's test needs only a figure that no
    report agrees with. `panel page` writes the file from every edition, and the page reads it, so
    CI rebuilds the page from the fixtures. Section 4.2.

205. **The test of two swapped rows takes the neighbours that the list can tell apart.** On the
    fixtures 55 pairs of Table O-2 and 135 of Table O-3 each have a column where both figures agree
    with another report and the two numbers differ. Every such pair, swapped, brings lines for both
    rows. The list can miss another pair: the Board of Revision of Taxes and Camp William Penn,
    swapped, bring none. Every pair of columns with a figure that agrees brings lines
    for both. Section 16.6.

206. **The page names each call that another model answered.** `batch_page` takes the lines of
    `runs.tsv` and the calls that the batch list gives. It says which model answered, in place of
    which, and how many cells it read. For batch 2 that is the call of decision 56. This one entry
    was written once the reads were in. Section 16.6.

207. **The open cells of a row are chosen together**, by the first change of decision 57. This rule
    was written on December 24, 2026, after the reads of batch 2 had been seen and its records had
    shown which sums fail. It names no cell and no value. `choose_together` tries every combination
    of the values that the reads of a row's open cells allow, and takes the one that alone leaves
    the fewest results failing. In Table O-2 of FY2008 Q2 it changed 15 of 245 decisions: six cells
    of three rows took another value, all `uncertain` before and after, and nine others rose from
    `uncertain` to `proven` with the value they had, once the rounds ran again. The `BLOCK` sums
    that fail there went from ten to six. It changed none of the 557 decisions of Table O-3, where
    17 fail. A tie anywhere among a row's open cells leaves the whole row, and no row of the two
    tables is held back by one. Section 16.6.

208. **Batches 2 and 3 are decided as one, and one cell with a build's record is read again.** This
    replaces entry 200 but for its refusal of a cell that two batches name. Batch 3 is drawn, voted
    on and decided from the checkout as it stood before batch 2 (`opening_batch`). `is_read_again`
    names the one cell, by decision 57. Its line in `batch_cells.tsv` holds the id of the build's
    record in `before`, so undoing the batch gives that record back. This too was written after the
    reads of batch 2. Sections 4.2 and 16.6.

209. **A failing sum that reads an uncertain cell takes a record of its own kind, and the release
    names it**, by the second change of decision 57. `AckKind.UNCERTAIN_READING` is the fifth member
    of a closed list, and its record says that nobody knows whether a reading or the City's sum is
    wrong. `open_sums` gives it only when each other operand has a record or was read again and the
    sum has a residual. The finding `refused_acknowledgment` holds the kind of every acknowledgment
    to the cells that its failure reads, and every edition of the checkout keeps it. The note also
    names a `WARN` sum that fails with an uncertain cell, since the words of the decision name every
    such sum. `before_the_panel` drops the records that the command wrote, so a batch replays as it
    was decided.
    `test_a_failing_sum_that_reads_a_panel_cell_takes_no_acknowledgment` held each panel cell to the
    rule before this decision. It now holds the `proven` and the `agreed` ones, and another test
    holds the uncertain ones to the new rule. Sections 2.1, 3.2, 4.2, 8.3, 8.4, 9 and 16.6.

210. **The panel reads five sure numbers that the check read as held.** The message above the
    question of decision 57 told the owner that the sums point to five sure numbers, and that the
    panel would read all five again. The check of shape 6 then read each as the tables held it, so
    its rule alone sent none of them on. `is_told_of` names the five, and batch 3 holds them as
    `doubted`. They were named after the reads of batch 2 and the answers of the check had been
    seen. The panel gave each another number, all `uncertain`. The digit classifier alone gave the
    last digit of one, Records' year-to-date actual, with 6 of its 9 votes. Sections 4.2 and 16.6.

211. **Batch 3 is 50 cells, and it let 8 of the 23 failing sums pass.** 34 are sure numbers in
    doubt, 29 that the check read otherwise and the five of entry 210, and 16 are cells that they
    free. 16 of the 50 took a record: the five changed their number and the other 11 did not. No
    number of batch 2 changed when the two were decided as one. 59 of its cells rose from
    `uncertain`, 36 to `proven` and 23 to `agreed`. The 15 sums that still failed, 2 in Table O-2
    and 13 in Table O-3, each read an `uncertain` cell and take a record of entry 209. Entry 215
    leaves the 13. None is the City's own by the check. On December 24, 2026 the owner wrote "We
    can't get the original files. This is the best we can do". The run takes the scans of FY2008 Q1
    and Q2 as the final source for the two reports. An `uncertain` cell with its other readings
    listed, and a failing sum that the release names, are the finished state. Section 16.6.

212. **An operand that is a score cell counts as read by the panel** (`82b9c4c`). `last_reads` gave
    no day to a score cell, so an operand that the check read otherwise and that the panel had read
    in batch 1 held its edition. 13 such operands held 7 of the 15 sums, though the panel had read
    each six times. The owner's words are "after the re-read", and the narrower condition came from
    the root's brief. The root made the change after it had seen the result. Section 16.6.

213. **Batch 3 also holds a freed cell that the panel has read.** Clause 1 of section 16.6 gives the
    rule each number under the floor that no exact sum pins. `third_batch` left such a cell out when
    it was a score cell, since it had reads. Revenue's year-to-date variance of class 100, 213,381
    at 82.6, then had no proof and no grade, and `unpinned_value` stopped the gate of Table O-3. The
    change was made after that result was seen, since the gate stopped on that one cell. It adds
    seven cells to batch 3 and asks no reader for one again. Six keep the scan's number with no
    record. Revenue's takes a record, `uncertain`, with the number it had. No other record changed.
    Sections 4.2 and 16.6.

214. **The test of the City's own sums leaves out the records of uncertain readings.**
    `test_each_acknowledgment_of_the_batch_has_every_operand_read_as_held` asked that no operand of
    any acknowledged sum have a panel record. Entry 209 lets a sum that reads an uncertain cell take
    a record of its own kind, so the test now skips that kind alone. A new plant gives each such
    record the City's kind, and the test refuses every one. Section 16.6.

215. **The classifier may leave more digits open, and `agreed` needs its consent** (decision 58). The
    owner asked whether the panel of models and the classifier is the best way to read these
    digits. Two reviewers, each alone, answered yes, with changes, and the root reran their counts.
    He approved two changes to the rule and a corrected note.
    - `THRESHOLDS` went from `open_3` to `open_2`. The two tie on the setting half, so a tie now
      goes to the setting whose classifier leaves the most digits open.
    - A value that the reads agree on is `agreed` only when the classifier's best digits give it
      too, unless enough other reports print it. That holds at each of the 32 settings.
    - Both changes were chosen after the reads of the scored cells and of batches 2 and 3 had been
      seen. So was a third. With the consent, `models_ink` at `open_3` has 182 `agreed` cells on the
      setting half and the approved setting 180, so the order that picks would have taken it by two
      cells. It scores 281 of 299 on the other half, against 284. It asks the classifier for its
      read, and the consent asks again, so the pick now passes over it and over `all`. The build
      stopped there, and he was asked and said yes. The page tells all of this, and says that
      neither half is an untouched check any more.
    - A cell that loses only the consent keeps the value that its reads agree on. When its
      candidates are ranked afresh, 281 of the 299 scored cells get their proven value, and 284 when
      it keeps the value. He was not shown this choice, so he may overturn it.
    - In Tables O-2 and O-3 of FY2008 Q2 the records went from 166 `proven`, 349 `agreed` and 303
      `uncertain` to 190, 373 and 255, and the failing `BLOCK` sums from 15 to 13. One value
      changed, the Free Library's adopted budget, from 41,531,085 to 41,531,065, which two later
      reports print. No list of cells and no read changed. `DRAWN_BY` holds the rule that drew
      them.
    - `approval.tsv` held one line, his yes of December 23, 2026 to the page whose sha256 begins
      `cf2a730f`. The loader takes one line, so his answers to decision 58 stand in its place.
    - The page said that the three cells of the first batch are blank today and what the release
      would publish after his yes. Release `2026.12.26` publishes them, so the page now says that
      each was blank when the batch was drawn.

    Sections 3.2, 4.2, 12 and 16.6.

### 14. Calls of the rows of Table O-2 of FY2008 Q1

The first pull request of `docs/plans/fy2008-q1-o2.md`, on December 26, 2026. It binds the table's
101 rows, builds the code that its batches need, reads no cell and publishes nothing. The rule, its
thresholds and the numbered clauses of section 16.6 are as they were.

216. **A label, or a cell, where OCR read no word** has a place of its own. `LABEL_UNREAD` is a new
     note kind, with the label and its box, and a null reading whose `seen` is empty is the record of
     a cell. `unread_places` gives the parser a word at each. The pages print a gray shade over seven
     rows, and OCR read no word in 50 of their 63 cells and none of six of their labels. With the six
     notes and 50 readings, the table has no `missing_row`, `unknown_row` or `blank_cell`. Its gate
     still stops, on 1 `check_all_missing`, 29 `unpinned_value`, 11 `unreadable_cell` and 4 failing
     sums, all of Human Services, which `tests/test_obligations_checks.py` now pins. Three tests pin
     the text of the records file, and each pin moved after a run that gave the old sha256 from the
     file less the 56 new blocks. Sections 2.2, 3.2, 3.3 and 9.

217. **Each note's box is the place of the label, and not the line extent in the plan's table.** The
     plan lists where OCR's words of the line sit. The boxes were read on the pages drawn at 300 dpi
     and lie up to three points higher. Section 3.2.

218. **A cell of a row in part unread is shown at its lane, drawn in by one point at each side.** The
     plan draws in the boxes of the null readings alone. Two whole lanes share a side, so a panel
     record on one would also hold the word of the next cell. `scanned_cells` therefore gives a batch
     cell the drawn-in lane too. Section 16.6.

219. **`printed` is null in the row of a cell that OCR read no word in**, and `review_id` names its
     record. Each null row is in one count: a page's blank cell in the blank note, a cell whose words
     nobody could read in the null note, and one with no word in a new note. The plan left the null
     note as it was, so a row with no word and no value would have been in two. No row of release
     `2026.12.27` is of the new kind. Sections 2.2 and 3.3.

220. **The note on uncertain rows and the page of the piece name the rows that OCR read in part**, by
     the empty text of a cell and not by a list of rows. The note gives each printed row's `row_key`
     and `edition_id` and says that no test measures a number that the panel read in one. The page
     counts their cells apart, and says for how many another report's figure is among the candidates.
     Sections 3.3 and 4.2.

221. **A joint choice stops past a million combinations** of one set of linked cells, and picks
     nothing there. `decide_batch` then returns `TooMany`, and `datadesk panel decide` prints the row
     and the count and exits 1. Its message leaves out the bound. Sections 4.2 and 16.6.

222. **The second pass of a later piece asks for no check of the sums**, and batch 5 is decided with
     batch 4. The command draws it only while the piece has one batch, so a piece has two at most.
     `panel sums` prints `unfit <dataset> <edition>: <id>` for each acknowledgment that no longer
     fits, before anything else, and works without it. Sections 4.2 and 16.6.

223. **The two tests of the check's acknowledgments hold the records that the command wrote.**
     `test_each_acknowledgment_of_the_batch_has_every_operand_read_as_held` and the test that rebuilds
     the files read every record of the panel's editions. The three of December 18, 2026 in Table O-2
     of FY2008 Q1 are a person's, and the check of the sums read no operand of theirs. The two tests
     now take the records whose `reviewed_by` is `CHECKED_BY`. All 13 that they held are the
     command's, which an assertion holds by count and by id. A person's record has a test of its own,
     `test_an_acknowledgment_of_a_person_stands_only_while_it_fits`. It asks that each operand be a
     score cell, have a record or be a cell of the batch, which is what `open_sums` asks. Section
     16.6.

224. **`is_read_again` asks for the record of the cell**, so the owner's own reading of the Zoning
     Board's cell stays through a decision. It compares every field with the build's record, so a
     record that differs in its box alone stays too. The plan lets the record be `None`. No caller
     has none, so the type does not allow it. Section 16.6.

225. **The lane of entry 218 is drawn in at the left alone.** The first draw of batch 4 drew it in at
     each side, and the numbers of a column end at the right side of its lane. Measured against the
     same column in the rows beside it, 34 of the 63 cells lost part of the last digit, by 1.0 point
     at most, and 10 more lost part of a closing parenthesis. A reader sees that part in gray, and
     the prompt says not to read gray. No model had read that draw, and the batch was drawn again.
     Two lanes still share no side, and a test holds that a record on each of the 63 boxes reads its
     own cell and no other. The boxes of the null readings are as they were. A box still holds a
     strip of the row above in 43 cells, by 2.3 points at most, and of the row below in 10. The
     strips stay, since the number's own row fills the box. Section 16.6.

226. **The piece is its first pull request alone.** `datadesk panel decide` stopped at a row past the
     bound, and the owner left Table O-2 of FY2008 Q1 unpublished (decision 59). Clauses 9 to 12 of
     the plan are not built, and the reads of batch 4 are not on `main`. The note of
     `qcmr_obligations` on the held edition says why, since the 11 rows that it named bind now.
     Section 16.6.

227. **The first eras of Tables O-2 and O-3 and of the cash tables start on July 1, 2006**, and
     `p1_ten_columns` starts on January 1, 2007. Each table of the reports for September 30 and
     December 31, 2006 prints the captions of its FY2008 form, but for Table P-1, which prints the
     General Fund alone in the columns of Table O-3 (QPOS-Q39). It matches no era, so its gate stops
     on `no_grid_page`. The cash title may print `GENERAL FUND 2007` (QCASH-Q62). Sections 5.1 and
     6.1.

228. **Civic Center and Tax Reform Commission are new departments**, with the ids of the old
     registry. They and four sub-blocks of Table O-3 print in the two reports of 2006 and in no
     report from FY2008 on (QOBL-Q61), so their rows end on June 30, 2007. The rows of the Board of
     Ethics start on July 1, 2007, and `Mayor's Office of Community Services` binds the row of the
     Mayor's Office of Community Empowerment and Opportunity in FY2007 too. No row of the two
     reports is `missing_row` or `unknown_row`
     (`test_the_words_of_the_fixtures_of_2006_bind_every_row`). Section 7.2.

229. **An earlier batch of the panel is drawn from the archive of its day.**
     `without_unread_places` is now `without_later_additions`, which also leaves out of the index
     each file that `_ARCHIVED_FROM` names with a later batch. Without it the two reports of 2006
     would enter the lists of batches 1 to 3, since their Table O-3 prints actuals that FY2008
     repeats. The committed lists, `ink.tsv` and `scores.md` keep every byte, and the 102 held and
     unit tests of the panel passed on December 27, 2026 with none skipped. No numbered clause of
     the rule changes. Section 16.6.

230. **152 `blank_cell` notes rest on the ink of the cell.** Drawn at 200 dpi with a pixel dark
     below 128, 151 of the cells hold no dark pixel and one holds 4, where the least inked number of
     its page holds 42. The least of any printed number of the cash pages and of Table O-3 is 16. The
     measure leaves out the table's vertical rule, which crosses the lane of one cell. 74 of the
     notes are of the cash page of September 30, 2006, 74 of that of December 31, and 4 of the
     overtime row of the Office of Homeless Services on page 33 of the December report. Each note
     gives its two counts.

231. **P1's `ours_lacks` also holds for a FY2007 edition whose gate stops.** The rule could name only
     an edition that the index lacks, and the index now holds the four reports. No cell of theirs was
     compared before, and none is dropped. The gate is the one that `check_all` gives the words of the
     fixtures, so the rule fails as soon as one of the four cash gates passes, or as soon as ours
     holds a cell there. The pull request that reads the cash cells of 2006 then has to compare them.
     Section 8.3.

232. **The records of the two reports of 2007 declared no page in piece 5**, so every dataset of
     theirs stopped on `table_not_found`, and their word source was an `unused_record`. Piece 5b
     declares the pages (entry 249).

233. **Batch 4 is 862 cells, and the plan estimated 270 to 416.** 611 are the rule's. 236 are sure
     numbers that nine failing sums read. Seven of the nine are off by 1 or 2, and four add up every
     department, so one of those brings in a whole column. 15 more are sure numbers of Table O-3 that
     every other report contradicts. The plan named the numbers of a failing sum alone. The draw also
     takes those 15, as batch 2 did, and the owner may leave them out. None of the 862 is there only
     because OCR read no decimal point: the four cash numbers without one are all under the floor, so
     `test_a_cash_number_with_no_point_is_drawn` raises their confidence. All four are on page 86 of
     the December report, where OCR read two more cells of the batch as two words, `366 7` and
     `(15 1)`. Section 16.6.

234. **The blind reads stand for the check of the sums in a later piece** (`docs/plans/fy2007.md`,
     clause 12). `open_sums` takes them as `BlindReads`, which holds a read only when `runs.tsv`
     names its call. The report of batches 2 and 3 keeps its check. The code that takes both reads of
     `gpt-6.3-astra` was written without a look at any read of batch 4. `panel sums` also
     takes every edition of the reports that the piece reads (clause 11), such as Table O-2 of
     December 31, 2006, which has no drawn cell. `panel page` still prints a section only for an
     edition with a drawn cell, and says how a sum of such a piece becomes the City's own. Run before
     and after the change on the piece of batches 2 and 3, both commands gave the same bytes.
     Sections 4.2 and 16.6.

235. **A cash number that a read shows with no decimal mark has its point before the last digit**
     (decision 61). Clause 4 of section 16.6 gains one sentence. On page 86 of the report for
     December 31, 2006 each model reads one closing balance as 3667, and the page's sums pass with
     366.7. `candidates` places the point in the text of each read, OCR's and the classifier's too, in
     the columns of the cash tables alone. Those columns declare their decimals as printed, since a
     few cells print three, such as 861.974, so the code names the tables and not the format. A comma
     in the place of the point, one digit, two words of OCR's and a number whose commas group it
     whole, such as 1,234, stay as they were. The reason of a record says so when no read of its value
     shows the point.
     `datadesk panel score` printed `scores.md` again on December 28, 2026, and a diff of the whole
     page shows the new text of clause 4 and no other change. `approval.tsv` names the new page.
     Decision 63 then cut "whose numbers print one decimal" from the sentence, since those few cells
     print three. The command printed the page once more that day, with that change alone.
     Sections 2.1, 8.4, 13 and 16.6.

236. **P1 compares the two reports of 2006 with the old release, and every cash number is the old
     release's.** The four `ours_lacks` rules of the cash tables now name the two reports of 2007
     alone. Each side holds 1,138 cash cells of 2006. In 1,134 the two hold one number under one key.
     The other four are the legacy subtotal, which the old release files one row down and
     `qcmr_cash_expense-subtotal-filed-below` holds. The two texts differ in the decimal mark alone in
     44 cells, which three decimal-mark rules hold. In four cells of page 86 of the report for
     December 31, 2006, OCR read no mark, as `13` for 1.3, so each takes a `same_value` line. Drawn at
     600 dpi, the page shows a faint point in each of the four, 32.3, 94.8, 1.3 and 2.7, and in 366.7
     of entry 235. The owner had been told on December 28, 2026, before decision 61, that these
     numbers show no mark for the point, and the root then corrected that. Four `old_lacks` rules say
     that the old release holds no Table O-2 or O-3 of the two reports. Section 8.3.

237. **Table O-3 of September 30, 2006 passes with three acknowledgments of the City's own sums.**
     Both blind reads of `gpt-6.3-astra` gave each operand as held. The build also read the pages at
     200 dpi, each operand of the two short sums and the total of the long one. On page 28 the
     Managing Director's year-to-date variance prints (34,797), and its target less its actual is
     (34,796). The total on page 34 is 1 above the sum of its 51 parts. On page 33 the last column of
     General Support's overtime under Streets prints 145,666, and its target less its projection is
     (2,606). Section 16.6.

238. **Two other models and OCR may give a number that Astra misreads** (decision 62). Six more sums
     failed, three of Table O-2 of September 30, 2006 and three of Table O-3 of December 31, 2006.
     Under clause 12 as it stood, both blind reads of `gpt-6.3-astra` had to give each operand as
     held, and three of the six had one or more that Astra misread. The owner's word changed the
     clause. An operand now also counts when both reads of each of the other two models give it and
     OCR's text does too, with no glyph open. `test_the_citys_own_needs_both_reads_of_astra` pinned
     the old clause, and the three tests that clause 12 names now stand in its place. The check of
     batches 2 and 3 decides as before, and its acknowledgments keep every byte.
     Astra misread six numbers: 160,621, 22,387,994, 15,329,160, 4,156,310 and 8,801,924 on page 22
     of the September report, and 208,160 on page 28 of the December one. Drawn at 200 dpi, each
     prints as the other five reads give it, and so do the totals of the three long sums and each
     operand of the three short ones. On page 22 of September the General Fund's year-to-date target is
     2 below its 70 parts, and the Managing Director's variance and that of Indemnities are 1 below
     target less actual. On page 38 of December the target and the variance of class 100 are 1 below
     their 51 parts. On page 37 General Support's overtime under Streets prints 145,666 again, where
     target less projection is (2,536). Sections 4.2 and 16.6.

239. **The notes of a release name each sum of the two reports of 2006 that fails.** A release names
     by itself a failing sum that reads an `uncertain` number (decision 57). None of the eleven here
     does, so `catalog.toml` names them, with their residuals, as the owner was told before decision
     62. Nine are the acknowledged sums. The other two never stopped a gate: the overtime of Streets
     in each report is not the sum of its five parts, of which one is the 145,666 of General Support.
     Section 4.5.

### 15. Calls of the report of September 30, 2026

The plan is `docs/plans/fy2027-q1.md`, piece 5a of `docs/queue.md`.

240. **A font that does not say which characters it draws takes names from a like file.** Eight
     fonts of the report have no map (QPOS-Q38), and the design kept the file out for it. The plan
     adds the `[[glyph_names]]` record, `datadesk.core.glyphs` with the rule of four conditions, and
     the command that prints the records. `PdfReader` gains `fonts` and the `names` of `page1_text`
     and `words`, `WordJob` gains `names`, and `named_tool` puts the sha256 of the names in the tool
     string. A file with no names keeps its word key: `plan_parse` over the 99 indexed files gave
     the same tool string and the same 1,199 jobs before the change and after it. Sections 1.3, 2.2,
     3.2, 4, 4.2, 4.4, 9 to 13 and 15.

241. **The reports of March 31 and June 30, 2026 name 448 codes**, and 21 glyphs of five codes on
     pages 2, 3, 6, 12, 41, 89 and 90 keep `(cid:N)`. None is on the cover or a table page. The
     plan's first run gave 446. It read the fonts that a page lists, and `PdfPlumberReader.fonts`
     also reads those of a form that a page draws. June's page 32 and March's page 35 draw one,
     whose two fonts name the bullet and `g` of `OpenSans`. Page 34, drawn, shows both.

242. **Two records of one file and one font are refused** as `records_two_glyph_names`, with
     `"<sha>:<font>"` as the subject. The plan did not name the case. The reader takes one map for a
     font, so it could not choose between two. Section 3.2.

243. **A font's name is the `BaseFont` of its Type0 dictionary**, subset tag included. Its
     descendant font and its descriptor each hold a name too, and the plan did not say which one
     binds. The three are equal in each of the report's eight fonts. In 76 of the 85 like fonts of
     June and 75 of the 84 of March their tags differ, and the names less the tags are equal, so the
     choice changes no name. Section 2.2.

244. **A name never replaces a text that the font gives**, and a font with a map that lacks a
     printed code takes no record. The reader keeps what pdfminer reads from the `cmap` of the
     font's program, and `datadesk glyphs` lists each printed code that the map lacks. The eight
     fonts of the report have no map and no `cmap`, and the committed records and the words of its
     92 pages are the same before the change and after it. Sections 3.2 and 4.

245. **64 counts of Table P-1 are withheld.** They are the cells of `prior_other` and `prior_total`
     in 32 rows. In 30 of those rows the `Other` count that this report prints for the end of FY2026
     is the one that June's report prints for June 30, 2025. Human Services and the total are 10
     below it. The 63 `prior_general` counts agree with June's report and are published. It is a
     choice of the run, as is the wording of the public reason.
     `test_the_reason_of_the_withheld_cells_is_true_of_each_row` holds that reason to the two
     reports, and `docs/evidence/fy2027-q1/differences.md` lists the 64. Section 4.5.

246. **The notes say how the edition was read, and no row carries a mark for it.** Each row is
     published as `text_layer` and `direct`, and each of the four QCMR datasets gains one note. It
     says that the characters were named by shape from the reports of March 31 and June 30, 2026.
     The 17 table pages print 237 codes that a record names, and each of the two reports names all
     237 by itself. It is a choice of the run. Section 4.5.

247. **Four rows of Table O-2 end, and `Unassigned` has two periods.** The three offices that left
     the Managing Director's Office and the scholarships row end on June 30, 2026. `Unassigned`
     holds from July 1 to December 31, 2025 and again from July 1, 2026. Its period stays open until
     a report drops the line. It is a choice of the run that the two share one key. Section 6.1.

248. **Page 34 is the first commentary page of Table P-1 with a `/Rotate` of 90.** The 16 before it
     have 0. `p1_pages` in `tests/test_word_fixtures.py` names the edition, and the reader and the
     parser needed no change.

### 16. Calls of the two reports of 2007

The plan is `docs/plans/fy2007.md`, piece 5b of `docs/queue.md`.

249. **A page may take a turn of its own.** `TablePages` had one turn for a run of pages, and three
     tables of the two reports hold pages that lie two ways: Table O-3 of each, and the month-end
     cash of March 31, 2007. A second record for the same table is refused
     (`records_two_table_pages`), so a record names each page that differs in `other_turns`. The 590
     OCR page jobs after the change hold the 554 before it, line for line with their keys, and the
     36 new pages. Sections 2.2, 3.2 and 4.

250. **The two reports of 2007 join the panel's archive with batch 6.** `_ARCHIVED_FROM` names them,
     as entry 229 did for the reports of 2006, since their envelopes were archived after batch 5 was
     decided. Drawn over the archive on December 29, 2026, `scores.md`, `score_cells.tsv`, `ink.tsv`
     and the lists of batches 1, 2 and 4 keep every line. Without the two entries `scores.md`
     and `ink.tsv` do too, but 176 of the 600 lines of `score_cells.tsv`, 120 of the 816 of batches 1
     and 2 and 149 of the 862 of batch 4 change. No numbered clause of the rule changes. Section
     16.6.

251. **OCR misreads captions of the two reports.** Table O-3's header takes `Targot`, `Budgot`,
     `Budgl.`, `Catégory` and, for the `O-3` of page 26 of June 30, 2007, two letters of the Arabic
     script. Its overtime row takes `Overlime`. Four `header_misread` notes mend `FY 08` to `FY 06`
     on pages 23, 26, 31 and 32 of March 31, 2007. No such note can mend the two
     pages of Table O-2 of June 30, 2007, where OCR reads `FY 06` as `FY os` and `FY as`, because no
     other page of the run proves the value. The caption's pattern takes both spellings instead, so
     `title_findings` holds no prior year of that table. Its fiscal year and period end are still
     held. On both scanned pages the last digit is filled in, and by eye it may be a 6 or an 8. The
     year rests on the numbers: of the 98 prior actuals that OCR read in both reports 89 are those
     of March's table, where OCR reads `FY 06` on page 22
     (`test_june_2007_prints_the_o2_actuals_of_fy2006_under_a_year_that_ocr_reads_as_letters`). It is
     a choice of the run. Sections 5.1 and 6.1.

252. **Table P-1 of 2007 prints two rows that no later report prints, and no Board of Ethics**
     (QPOS-Q40). Civic Center and Tax Reform Commission end on June 30, 2007, and the Board of Ethics
     starts on July 1, 2007. Each label that OCR got wrong, such as `City Rep. 1 Commerce`,
     `Board of L & 1 Review` and `Behavioral Health Montal Relardation`, is an edition label or an
     alias of the files whose words print it, and each drawn page prints the right spelling. On page 44 of June 30,
     2007 a page number lies over `Register of Wills` and `Revenue`, and OCR read both right. No row
     of the two reports is `missing_row` or `unknown_row`
     (`test_the_words_of_the_fixtures_of_2007_bind_every_row`). Section 7.2.

253. **128 `blank_cell` notes rest on the ink of the cell**, 64 on cash page 71 of each report. Drawn
     at 200 dpi with a pixel dark below 128, none of the 128 cells holds a dark pixel. The least
     inked number of the page holds 22 in March's report and 95 in June's. The measure leaves out the
     sum rule that the page draws under two of the rows, which crosses 7 of the cells in March's
     report and 19 in June's. Each note gives its two counts.

254. **June's cash of 2007 is actual through May** (QCASH-Q63). Page 71 of the report for June 30
     prints `Actuals through May 31` under its title, so each cash table takes its cutoff from a
     `2007-05` note. The flows of June are projected, and June opens on May's actual close
     (`test_june_2007_cash_is_actual_through_may`). Section 6.1.

255. **No gate of 2007 passes with no panel record.** The eight dataset editions stop on numbers
     alone, `unreadable_cell` and `unpinned_value`, and on the checks that such cells leave with no
     operand (`test_the_reports_of_2007_release_no_row`). The fixtures bind every row, and no cell is
     a `blank_cell`. Batch 6 reads them.

256. **240 counts of Table P-1 leave the release** (decision 64, QPOS-Q41). One withheld record names
     `prior_other` and `prior_total` in 30 rows of the four reports of FY2013, as entry 245 did for
     September 30, 2026. The whole `Other` column of the four prints June 30, 2011 under Fiscal Year
     2012. In the other 32 rows the two years have the same count, so those cells stay. The wording of
     the public reason is a choice of the build, and
     `test_the_reason_of_the_withheld_counts_of_fy2013_is_true_of_each_row` holds it to the reports.
     The diff files a row that leaves a kept edition under `key_changed`, so the release that drops
     the 240 is planned only with `--accept-diff`. Section 4.5.

257. **The tests of earlier releases read the catalog without that record.** `before_decision_64` in
     `tests/test_fy2013_counts.py` takes it out, so no pinned file of an earlier release changes, and
     `test_the_release_loses_the_240_counts_of_fy2013_and_no_other_row` ties those files to the
     catalog as it is.

258. **One withheld count keeps its `same_value` line in the resolved file.** The District Attorney's
     total of March 31, 2013 prints 524 with a speck that Textract read as a comma, so the parse and
     the old release print it apart, and a cell has one line. The other 239 take `withheld` lines, from
     a read of the eight drawn pages on December 29, 2026. Section 8.3.

259. **The comparison of two word sources is taken out** (decision 65). A clause of step 8's check
     asked for exactly three source disagreements in the report of June 30, 2007. The text layer of
     the City's file holds no word of its 18 table pages (`docs/evidence/fy2007/text_layer.tsv`), so
     OCR is their one source. `compare` leaves `WordSourcePlan`, `WordJob` and `[[word_source]]`, and
     the loader refuses a record that has it as an unknown field
     (`test_a_word_source_with_a_compared_source_is_refused`). No record had it, and
     `compare_sources` was never built. The 590 OCR page jobs keep their keys, line for line. In
     `coverage.tsv` QCASH-Q22 and Q23 move to the panel's rule, whose `rule_cells` hold the three
     cells. Sections 2.2, 3.2, 6.1, 6.3, 9, 11.3, 12.3, 12.4, 13, 15, 16.2, 17.1 and 18.

260. **Batch 6 is 2,507 cells, and the plan estimated 2,000 to 2,500.** 2,340 are the rule's. Of the
     167 sure numbers in doubt, a failing sum reads 34, every other report contradicts 127, and four
     have both. The last two are there only because OCR read no decimal point: `80` in Other Taxes
     and `47` in Locally Generated Non-Tax, on cash page 71 of March 31. Of the 127, 115 are
     year-to-date actuals of June 30 in Tables O-2 and O-3, for which later reports print another
     actual of the whole year. The plan expected the annual wage tax of June 30, 2007 as a doubted
     cell. OCR read its 1,165.9, and the `m06` and `m11` of the same row, under the floor, so all
     three are the rule's (`test_batch_6_holds_the_annual_wage_tax`). `doubted_in` of
     `tests/test_panel_reads.py` found a table's dataset in a list without Table P-1, and now asks
     for the four cash tables. Section 16.6.

261. **An example word gives way to a digit that has no other.** Each image shows six clear words of
     its page, one for each of 0, 3, 5, 6, 8 and 9. `examples` took the first word not yet taken for
     each digit in turn, and stopped on cash page 71 of March 31, 2007. That page has one clear word
     with an 8, `68.0`, and the 6 had taken it, though `92.6` was left. `examples` now takes the
     first six in reading order that hold all six digits
     (`test_an_example_leaves_its_first_word_to_a_digit_that_has_no_other`). Where the old choice
     gave six words, the new one gives the same six. Section 16.6.

262. **Two repairs of the panel's code, made before a record of batch 6.** Neither changes a clause.
     `beside` cut a table to the columns that a result reads. A blank accrual is no operand, and a
     check of a row gives no result once a column that it names is gone. So a cash row with a blank
     accrual was never tried against `budget_adds_total_and_accruals`, though clause 5 asks for every
     result that reads the cell. It now keeps every column
     (`test_each_kind_of_result_is_found_again_in_tables_cut_to_the_cells_it_reads`). `second_pass`
     gave no cell when no open sum had an unread operand, so class 100 `ytd_variance` of Behavioral
     Health in Table O-3 of June 30, 2007 would have had no reader. It now also gives each cell of
     `rule_cells` that no batch holds
     (`test_the_second_pass_holds_a_rule_cell_that_no_batch_holds_though_no_sum_is_open`), and batch 5
     comes out as it was drawn. Decided again, the 1,432 released panel records keep their value,
     their grade and their other candidates. The reasons of 28 cash records of the two reports of
     2006 now name the budget check too. Sections 4.2 and 16.6.

263. **A cell that the rounds leave starts from the value that its six model reads give** (decision
     67). Clause 6 of section 16.6 gains one sentence. Before it, the cells left were decided one at a
     time, and one whose value failed a sum beside a number that was still wrong went to the
     classifier's votes, though all six reads agreed on it. In the cash table of March 31, 2007 a row
     with 1,742,832 combinations then still failed, past the bound, so the table got no record.
     `_starts` in `core/panel/batch.py` now gives each such cell the value of its reads as
     `uncertain`, all at once, and the rounds run again
     (`test_a_cell_left_by_the_rounds_starts_from_the_value_of_all_six_reads_before_any_guess`,
     `test_every_step_is_decide_s_on_the_records_before_it`). No row of batch 6 is past the bound.
     `datadesk panel score` printed `scores.md` again on December 29, 2026, and a diff of the whole
     page shows the new text of clause 6 and no other change. `approval.tsv` names the new page.
     On the released cash table of December 31, 2006, 13 cells go from `uncertain` to `agreed`, and
     no value changes. `docs/evidence/fy2007/regraded.tsv` lists them, and
     `test_decision_67_regrades_the_13_listed_rows_and_changes_no_other` holds a planned release to
     the list. Section 16.6.

264. **A digit that no clear word holds shows no example.** The draw of batch 7 stopped on page 23 of
     June 30, 2007, whose 81 cells it asks for. Only 17 clear words are left there, and none has an 8.
     `examples` now shows the first clear word not yet taken in the place of such a digit, so an image
     still holds six numbers of its own page, as the prompt says
     (`test_a_digit_that_no_clear_word_holds_leaves_its_place_to_the_first_word_not_taken`). The
     images of every other page keep their words. Section 16.6.

265. **Every table of the two reports of 2007 is released, however many of its numbers are
     uncertain.** The rule has a record for 2,405 cells: 526 `proven`, 1,174 `agreed` and 705
     `uncertain`. One cell of Table O-3 of March 31 has no value, since the readers read `.0` or `,0`
     there and the rule allows no number from either. All eight gates pass. Table O-2 of June 30 is
     the weakest, with 374 of its 918 numbers `uncertain` and 16 failing sums. The approved
     rule publishes such a table with its cells marked (`docs/plans/fy2007.md`), so the build released
     it. `docs/evidence/panel/batch_6.md` lists each uncertain cell with its other candidates. Section
     16.6.

266. **25 acknowledgments cover the failing sums of the two reports**, as `datadesk panel sums`
     printed them. 23 are `uncertain_reading` (decision 57). Two are the City's own, in Table O-3. On
     March 31 the class 100 variance of the whole General Fund is 1 below its target less its actual,
     and on June 30 the last column of General Support's overtime under Streets prints 145,666, as it
     does in the three reports before, where its target less its projection is (65,160). `catalog.toml`
     names the three failing sums of the two reports that read no uncertain number, and the release
     names the others by itself. Sections 4.2 and 4.5.

267. **Table O-2 of June 30, 2007 differs from the three reports before it in five numbers of which
     each report should print the same.** Four are adopted amounts and one is the actual of FY2006.
     The largest is Public Property's adopted 62,585,080, where the three reports print 52,585,088. The
     rule graded all five `uncertain`, and the release holds what the rule gave.
     `docs/evidence/fy2007/release.md` lists them with both figures. Clause 6 of section 16.6 counts a
     sum before the number of another report, and only among values that a read allows.

268. **The Police rows of Table P-1 are published as printed.** In both reports the adopted budget
     under General has 6,524 civilian and 884 uniformed positions, and June's month-end actual has
     6,612 and 812. Each pair is the other way round from the reports after them. The totals add up as
     printed, so no check fails. A note of the dataset gives the numbers. Section 4.5.

269. **P1 compares the cash of the two reports of 2007 with the old release, and the rule kind
     `ours_lacks` is gone.** Its four rules named the two reports alone. Their gates pass, so the
     rules, the kind and its two tests are gone, and a cell that only the old release holds now needs
     a line. Of the 1,151 cash cells that the old release holds, 1,131 have its number. In ten of the
     other 20 it takes a text with no point as whole millions, as 338 for 33.8. In nine it has another
     digit, and it has no number for the last. A new kind, `projection_dated_actual`, holds the 39
     cells of June 2007 that the old release dates actual, since the page prints `Actuals through May
     31`. 69 cell lines and eight rules join. Section 8.3.

270. **A plan of an earlier release leaves out the two reports of 2007.** The pinned files of
     `2026.12.28` and `2026.12.29` stay as they are, so `before_the_reports_of_2007` of
     `tests/test_qcmr_release_plan.py` takes the two out of the plans that are held to them.
     `release_with_2007` is the plan of today. Section 8.3.

271. **`test_fy2007_changes_no_other_records_file` is gone.** It pinned every records file but those of
     the four FY2007 reports, for clause 7 of `docs/plans/fy2007.md`, and `docs/followups.md` said that
     it had to go with this piece. It passed for the last time at `0c3eefe`. Decision 67 then changes
     the reasons of four released records of December 31, 2007, and no value, grade, box or other
     candidate of that file (`docs/evidence/fy2007/release.md`). Section 16.6.

272. **One null reading of Table O-3 stands, by name** (decision 68). Clause C2 of
     `docs/plans/fy2008-q1-o3-cells.md` said that no records file holds one. The cell of March 31, 2007
     of entry 265 has one, on page 35, and hard rule 4 keeps it blank.
     `test_no_reading_of_table_o3_is_null_but_the_one_of_march_2007` names its id, so any other null
     reading of the table still fails. The same decision covers the new sha of the December 31, 2007
     records in `tests/test_fy2008_cash_cells.py`, which the four reasons of entry 271 move. Section
     16.6.

273. **The owner reads 11.0 for Other Funds at April 30, 2007 in the cash table of March 31, 2007, so
     a correction may drop a speck that OCR read as a minus** (decision 69). OCR and all six reads of
     the panel gave -11.0 on page 72. `correction_ok` let no correction change a sign (decision 49), so
     it now also passes a reading that is the number word less the minus that leads it. Such a
     correction does not count as keeping its digits, so it needs a sum that fails with the minus:
     720.8 + 50.0 - 3.0 + 3.8 + 11.0 = 782.6 is exact, and with -11.0 it is 22.0 off. The record takes
     the place of the panel's, whose count of entry 265 falls to 2,404 with 704 `uncertain`, and the
     acknowledgment of that sum goes, so entry 266 has 24, 22 of them `uncertain_reading`. An untested
     reading still keeps the sign. The old repository kept -11.0 and held the City's total to be
     wrong. The reports for December 31, 2006 and June 30, 2007 print 11.0. Clause 10 of
     `docs/plans/fy2007.md` said that the files of 2007 hold no reading by a person, and now names
     this one. `batch_page` names a corrected cell of a batch and counts it in no grade. The old release
     holds -11.0, so the cell takes a line of `docs/evidence/resolved/`. Section 16.4.

### The proposed corrections, and the null readings that name a number

Pull requests 112 and 113 propose 51 values. Each of the 51 cells held a null reading at
`ee11d47`, matched by edition, table, column and Textract's text to the committed records, and
published no value until the owner wrote a correction (decision 36). `proposals.tsv` in the S8-I
sheets lists each with the old release's value. On December 21, 2026 the owner signed 43 of the
51 (decision 49, `docs/plans/signed-scan-cells.md`), which hold 38 corrections and 5 readings of
Textract's text now. The eight he did not sign that day kept their null readings: P07, P08 and P09
of FY2008 Q2's Table O-2, the three below that wait with that gate, and P40, P41, P42, P44 and P48
of FY2008 Q1's Table O-3, five of the 13 that no check proves, each on a 6, an 8 or a 9 in
doubt. As of December 23, 2026, P09, P42 and P44 have values since decision 50, P40, P41 and P48
have them since decision 54, and P07 and P08 alone keep a null reading. On December 24, 2026 the
panel rule read both as 0 and graded them `proven`. The counts below are those of pull requests 112
and 113.

- **Table O-2, 13 cells of S8-G** (follow-up 5 of pull request 112). Ten are a letter or mark read
  for a printed 0 (`,`, `t`, `t`, `D`, `,`, `.`, `+`, `,`, `a`, `Q`), which decision 34 allows only
  for a lone `O` or `o`. One is a 4 that the crop shows as 0 (FY2009 Q2, cell 5). Two are comma
  forms of FY2011 Q1 (`2.853,000` and `11.186,792`). The old release holds six of the 13 and agrees
  with each, at 0. Three are FY2008 Q2's, moot under decision 48, and the old release holds no row
  of the other four. See `cells_2008_12_31_obligations.png`, `cells_2009_06_30_obligations.png`
  and `cells_2012_03_31_obligations.png` in the S8-I sheets, and S8-G's reading sheets of the
  other editions.
- **Table O-3, 25 cells that a check proves** (follow-up 2 of pull request 113). With the proposed
  number, at least one `BLOCK` check that reads the cell passes and none fails. Sixteen are point or
  comma forms, six differ by one digit, and three are a letter or mark, such as FY2008 Q1's `B` for
  8. Two of the six are Streets' overtime year-to-date target 13,563, where Textract read 13,553
  (FY2008 Q1), and the First Judicial District's overtime adopted 256,000, where Textract read
  258,000 (FY2012 Q3). Ten are FY2008 Q1's, which publishes. FY2011 Q1's cell 13 passes its `BLOCK`
  check but leaves its parent sum 655,000 off at WARN.
- **Table O-3, 13 cells that no check proves** (follow-up 4 of pull request 113). Five differ by one
  digit, such as Prisons' overtime 24,600,108 (Textract 24,600,109, both readers). Three are point
  forms and one is a `D` for 0. Four propose Textract's own text where a reader read a point,
  FY2008 Q1's 1,061,797, FY2011 Q1's 6,604 and 350,988, and FY2011 Q2's 2,642,223.
- The old release holds no O-3 of these editions, so it agrees with none of the 38. See S8-H's
  reading sheets of each edition, and the two tables of pull request 113.

FY2013 Q3's page 20 prints the IAFF provision's words "Award under appeal" across two number cells,
and both take a null reading that names no number (cells 1 and 2 of
`cells_2013_03_31_obligations.png`). The 169 null cash readings of FY2008 Q1 and Q2 each carry a
blind read in `cells.tsv` (entry 63), and they wait with those gates.

### The sheets

- `/Users/nhand/DataProjects/phillyledger/.claude/worktrees/g-scans-5d34df/.cache/readings-s8g/`
  holds S8-G's 31 reading sheets, `qcmr_<YYYY_MM_DD>.png` for each of the 26 scans and
  `bib_<YYYY>_06_30_adopted.png` for five books.
- `/Users/nhand/DataProjects/phillyledger/.claude/worktrees/step-08-a-checks/.cache/readings-s8h/`
  holds S8-H's 31 reading sheets of the same names, drawn after its O-3 readings.
- `/Users/nhand/DataProjects/phillyledger/.claude/worktrees/step-08-a-checks/.cache/fy2010-q4-cash/`
  holds `fy2010-q4-cash-page70-last-columns.png` and `fy2010-q4-cash-page70-marked.png`, the two
  drawings of decision 47.
- `/Users/nhand/DataProjects/phillyledger/.claude/worktrees/i-names-c7d225/.cache/s8i-sheets/`
  holds 24 sheets of the 279 cell lines (`cells_<YYYY_MM_DD>_<table>.png`, with `_a` and `_b` when
  tall), the 96 rule crops on `rules_a.png` to `rules_e.png`, and `cells.tsv`, `rules.tsv` and
  `proposals.tsv`.

### Numbers taken from a pull request or a note

Each number below was not recounted from a committed file. The source follows it.

- 434.3, June General of FY2013 Q4, and 270.3 of FY2008 Q4, from `docs/deviations/step-08.md`
  (S8-G).
- 861.974, 1,067.614, 1,085.164 and 348.697, from pull request 109, call 6.
- Eleven editions print the Sales Tax backtick, from `docs/deviations/step-08.md` (S8-D).
- 3,103 blank rows among 48,133, from the S8-I hand-over note, at `f76a15d`.
- 774 rows of the wage tax's entity, from pull request 109, follow-up 16.
- 32 editions with a lone "." and 17 with one on page 2, from pull request 109, call 4.
- 120 rows that print "Feb 29", from pull request 109, follow-up 9.
- 2,183, 2,113, 70 and 3,321 caption rows and the four table counts, from pull request 115.
- 1,200 cells and 8,992 and 8,392 results, from pull request 110, at the 50 text editions.
- 691 rows of FY2010 Q4 and 502 canonical marks of FY2010 Q3, from pull request 114.
- 1,975.4, FY2025 Q2's residual, from pull request 109.
- -14,616,379 and 125,560,192, from pull request 106.
- 112,339,290 and 122,113,339, from pull request 106, call 3.
- 22,360, 20,865 and 1,495, from pull request 108, follow-up 1.
- 2,310 rows of FY2015 Q1 and 22 sub-block keys, from pull request 108, follow-up 3.
- 12 comparisons gained by re-keying, from pull request 110.
- 24,196,169, 1,338,609, 22,107,250, 1,830,180 and 2,950,411, from `docs/deviations/step-08.md`
  (S8-G).
- 1,208 pages cut, from `docs/deviations/step-08.md` (S8-G).
- 1,186 and 711 target rows, from `docs/deviations/step-08.md` (S8-H fix round).
- 1,338,136,186 and 3,400,000, from `docs/deviations/step-08.md` (S8-H).
- 430 of 1,712 queued cells, from pull request 113.
- The five roots, 145,666, 2,673,618 and 4,127,977, from pull request 113.
- 12 and 11 checks with no full set of operands, and the six shaded rows, from pull request 112.
- 14 pinned cells read otherwise, from pull request 112, follow-up 3.
- 161, 5, 2 and 1 of the 169 cash reads, from pull request 115. The 169 is recounted.
- 65.1 against 40.1, from `cells.tsv`, which is out of git. The 63 cells are recounted from
  `docs/evidence/resolved/`.
- The 51 proposals and their kinds, counted from `proposals.tsv`, which is out of git, and matched
  to the committed records.
- 148 against 152 lifecycle differences and every cross-edition count, from pull request 110.
- 76 of 3,126 parent sums, from pull request 113, follow-up 5.
- 204, 91, 75, five and 1,542 reads, from pull request 115.
- 442 cells and 40 proofs of entry 102, from pull request 120. The old values of entry 109 are
  recounted from `docs/evidence/resolved/`.
- Board of Ethics' 0 at 72.3 on FY2012 Q1 page 18, read from the word fixture
  `qcmr_2011_09_30_p18.py`, with no record over its box. That a check pins it is inferred from the
  edition's passing gate.

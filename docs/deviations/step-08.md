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
  fixture corpus holds an open `MISSING_TOTAL`. The design does not change.

## The calls the owner may overturn, in one list

The lead writes this section before the release, from the calls of S8-A to S8-J.

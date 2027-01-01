# Step 11: deviations from the design

What step 11 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact, shape and answer numbers refer
to `docs/plans/bib-obligation-history.md`, and in the entries of S11-B to `docs/plans/step-11.md`.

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
- **A resolution's types and `resolve`** (December 13, 2026, BH-C). `resolve` and the types of
  a `Resolution` land with the obligation history, the first table that resolves a printed
  heading, where section 3.2 had them at step 8. `Resolved.via` is a `MatchedBy`, `NAME` or
  `ALIAS`, and not a `str`, by the type rule. `CODE` and the field `conflict` join with
  `resolve_fund`, the first reader of a fund banner, since no code sets them before. A
  DEPARTMENT also takes the groups' spellings, since the book prints Streets with Sanitation
  as "Streets" in FY2018 to FY2025, as Table P-1 does. `test_resolve_gives_each_result_of_its_rule`
  holds exact on norm, then on squash, no prefix, the years of a name and of an alias, and an
  alias of one file. Section 3.2.
- **`link_departments` keys a row by its department's id** (December 13, 2026, BH-C, shapes 7
  and 10). It moves from `supp_common.py` to a new `core/tables/common.py`, since its first
  caller is no supplemental table, and the import contract "family helpers do not import table
  modules" gains the module. It resolves each heading once and builds the key and the parent of
  each of its rows again with the department's id in place of the heading, so a respelled
  heading keeps its series. Two headings of one book that resolve to one id are BLOCK
  `duplicate_row`, and the second's rows make no row, as `read_grammar` drops a repeated key.
  The obligation history's parse turns each WARN `unknown_department` into a BLOCK and returns
  `Failed`, since its key needs the id, and the catalog gains no `identity_required`.
  `test_a_heading_the_registry_lacks_stops_its_book`,
  `test_a_heading_two_entities_answer_to_is_ambiguous` and
  `test_two_headings_that_resolve_to_one_id_are_a_duplicate_row` plant each case in the FY2027
  book. Sections 5.2, 7.1, 7.3, 12.3, 12.4 and 12.5.
- **A heading row stays in the table, and no cell of it is blank** (December 13, 2026, BH-C).
  A department's heading prints no value, and its HEADING row keeps the block's place and page.
  `blank_cells` and `to_release_rows` pass over a HEADING row, so its cells give no
  `blank_cell` and no release row. Over the 14 text books the gate then sees 8 `blank_cell`
  findings, the 8 cells of fact 8, where the heading rows would add 5,254 more, one for each
  heading and column. No row of Table P-1 is a heading, and the release tests pass unchanged,
  `PINNED_76_DATA_FILES` included. Sections 3.2 and 7.1.
- **A class rule takes a line with values or without** (December 13, 2026, BH-C). Shape 6 gave
  each class rule values. Its rule is `Values.ANY` instead, so a class line that prints no value
  stays a class line whose cells block as blank, where with values required it would open a
  department named "Debt Service". The join of a wrapped heading never takes a line that a
  class rule or a total's rule matches, as either half. Each of the 2,910 class lines of the
  14 text books prints at least one value, and the 58 joins are the wrapped headings. A planted
  value-less "Debt Service" line under FY2027's "Sinking Fund Commission (Debt Service)" is a
  class line with every cell blank. Section 7.1.
- **A rule matches the label's text as printed** (December 13, 2026, BH-C). A class rule's
  pattern is its spellings, escaped and matched whole against `Label.text`, which keeps the
  page's spacing. A spelling with other spacing, as "Pers. Svcs.- Emp.Benefits" with values,
  is BLOCK `unknown_row`, and a registry spelling, not a looser pattern, takes it once a page
  prints it. "Debt Service (Sinking Fund)" and "Sinking Fund Commission (Debt Service)" match
  no class whole, so they are headings. Section 7.1.
- **Classes have no number** (December 13, 2026, BH-C, shape 11). `classes.toml` holds the
  eight classes that the obligation history prints, each named for its spelling, since the book
  prints no class number and "Materials, Supplies & Equip." joins two of the supplemental
  report's. "Advances & Miscellaneous Payments" and "Advances and Other Misc. Payments" are
  dated names of one class (BIB-Q41). Section 7.2.
- **A blank cell's note names its row where the label repeats** (December 13, 2026, BH-D,
  shape 14). `EditionNote` gains `row`, and `blank_cells` matches a note by page, label,
  column and row. A note with no row excuses the cell only where its page prints the label on
  one row of the table, so a note never excuses a row it was not written for. Seven of the
  eight blank cells of the 14 text books need it: FY2009 page 73 prints "Contrib., Indemnities
  & Taxes" on three rows, where fact 8 says two. The 12 notes of Table P-1 name no row and
  still match, since each one's label prints on one row of its page. A note of another kind
  that names a row is records_bad_value.
  `test_a_blank_cell_note_names_its_row_where_the_label_repeats` and
  `test_a_note_of_one_row_excuses_no_other_row_of_its_page` show it. Sections 2.2 and 3.2.
- **The scans' page furniture** (December 13, 2026, BH-E). The FY2011 scan prints each page's
  number between dashes, "-64-" (BIB-Q63), which the page number rule of the text books did
  not take, so the number seeded a sixth lane and page 87 stopped as `lane_unclaimed`. And
  Textract read the title's dash of page 90 as "." (BIB-Q64), which no header word matched,
  so the body started at the subtitle and the page lost its captions. A line of the page number
  between dashes is now furniture, and only a word with a letter or a digit starts the body.
  The 39 scanned pages then cut under `five` with each column under its captions and years,
  and a digest of the 14 text books' cut pages, rows and findings is the same before and
  after. Section 7.1.
- **The scans' headings and class lines** (December 13, 2026, BH-E). The years of a name or
  alias that the Budget in Brief alone prints now take in each scan that prints it (PR 97,
  follow-up 11). Seven aliases join for spellings only the scans print, among them "Streets"
  for the Streets department in FY2014 and "Mayor - Office of Labor Relations" in FY2013 and
  FY2014. "Advances & Other Misc. Payments", under Streets - Sanitation in FY2012 to FY2014, is
  a third dated name of its class (BIB-Q41). Blind readers and the build read each of the 351
  headings on 200 dpi pages, and each matches Textract's words on the normalized label, so no
  alias names an edition's sha. Section 7.2.
- **The scans' cells under the floor, their blanks and one acknowledgment** (December 13, 2026,
  BH-E, decisions 30, 31 and 41. Updated December 14, 2026). Sixteen readings cover 16 of the
  17 cells under the floor of 95, each of which prints what Textract read. FY2014 page 73
  prints Commerce's Personal Services estimate as 1,816,142 with a speck that Textract joined
  to it as a point, ".1,816,142", and one correction by the owner reads it as 1,816,142
  (BIB-Q66, next entry). No reading of the scans is null. The nine blank cells of fact 13 each
  have a note. FY2012's grand total fails three checks, not the two
  of fact 10: its printed estimate is also 1 under the departments' Totals, and one
  acknowledgment expects all three (BIB-Q65). Section 16.2.
- **Two more kinds of difference from the old release** (December 13, 2026, BH-E). The
  resolved file gains `missed`, a printed cell the old release lacks, for FY2014's five grand
  total cells, and `unread`, a cell one side holds with no value, for FY2014's Board of Ethics
  estimate (". 908,942" in the old release). It also gains `corrected`, a cell whose value an
  owner's correction gives, for Commerce's Personal Services estimate in FY2014: its value is
  the old release's 1,816,142, and its printed text, ".1,816,142", is not (decision 41). The
  old id of
  "Streets-Transportation" names the Streets department in FY2015 too, by decision 33.
- **Parks and Recreation's earlier years are withheld** (December 13, 2026, BH-E). By PR 98's
  rule two records withhold Parks and Recreation's FY2009 and FY2010 cells in the FY2011 and
  FY2012 books, 30 cells, since the department took in three departments that the FY2010 book
  prints (BIB-Q67). The Office of Property Assessment, new in FY2012, is not withheld: the
  Board of Revision of Taxes prints beside it in the same books with its own FY2011 estimate,
  as the Housing Trust Fund block was not.
  `test_the_withheld_cells_of_the_scans_are_the_years_parks_and_recreation_took_in` pins the
  two records. Decision 32.
- **A correction may drop one point that OCR read before the first digit** (December 14, 2026,
  BH-E, decision 41). `correction_ok` reads `seen` less one `.` that stands first and directly
  before a digit, and an `Unreadable` cell takes a correction as an `Amount` does, since
  ".1,816,142" lexes as `grouping`. Asked whether Commerce's Personal Services estimate on
  FY2014 page 73 should stay blank, the owner asked to publish 1,816,142. The rule cannot tell
  a speck from a printed point, so the sums prove the cell. Three passing checks read it, the
  estimate's change (1,594,665 + 221,477 = 1,816,142), the budget's change (1,816,142 + 33,912
  = 1,850,054) and Commerce's Total estimate of 2,676,277, and `datadesk check` passes FY2014's
  gate. As a choice of the build, the manifest's note on corrected rows also names a point
  before the first digit, for Table P-1 too. Section 16.4.
- **A fund is found by its banner** (December 31, 2026, S11-B). `resolve_fund` and
  `normalize_printed_code` are built as section 2.2 gives them. The name decides, a code of
  another fund is a `conflict`, and `MatchedBy` gains `CODE`. FY2021 prints one fund's number as
  `011` and as `01-011`, so the part before a hyphen is not read. `funds.toml` holds the
  18 funds that print a statement, and four that only own sources under Revenue from Other Funds.
  `tests/test_registry_data.py` pins both groups. Sections 2.2, 3.2 and 7.2.
- **The fund summary has two eras, and its balances are levels** (December 31, 2026, S11-B). The
  plan had one era, `ruled`, with sparse columns from FY2016. Whether a column is sparse is a
  field of an era, so the books from FY2016 have an era of their own, told apart by the fiscal
  year over the budget column. A statement prints three fund balances. As a choice of the build
  each is a level: the closing one at the June 30 that ends its column's year, and the opening one
  and the same balance adjusted at the June 30 before, as their labels say. Every other line is a
  flow of the year. `test_bib_fund_summary.py` holds both. Section 6.1.
- **A grammar rule may hold only within a slot, and an item may open one** (December 31, 2026,
  S11-B). "Other" under "Federal:" and "Other" under the owner alone are two lines, and
  `RowRule` could not say it. `within` names the slot that must be open, as `RowDef.within` names a
  block. The taxes of the General Fund print an item that starts its own group, so an ITEM that
  opens a slot is the first row of it. A heading that repeats the key of an earlier heading is
  WARN `continued_heading` and makes no row, since an owner's banner prints again at the top of a
  page. The other ways weighed were a pass over the rows after the walk, and one grammar for each
  schedule. `test_grammar.py` has a test of each rule, and the released tables' tests pass
  unchanged. Sections 2.1 and 3.1.1.
- **`grammar_for` reads a page** (December 31, 2026, S11-B). The design chose a grammar for a whole
  book by its word source. FY2021 prints no bold word, and in FY2022 four of the schedule pages print
  none (BIB-Q73), so the page decides. A schedule with one such page is read whole by
  `SCAN_GRAMMAR`, so that no heading changes its level inside a table.
  `test_both_grammars_give_the_same_rows_where_the_page_has_bold` compares the two on all 505
  pages with bold. The list of refining banners has three members. "Licenses & Permits:", which the
  design had on it, prints above lines of its own owner in 12 books and refines none, so the
  grammar drops it. Sections 3.2 and 6.1.
- **The schedules have three eras** (December 31, 2026, S11-B). A dash means no value to FY2018
  and zero from FY2019 (call 2), and the columns are sparse from FY2016. Section 6.1.
- **The recap of the Grants schedule is a cross check** (December 31, 2026, S11-B). The page adds
  up its sources by government over every owner. Those lines hold the owners' money a second time, so
  no `ChildrenSum` can read them, and `recap_checks` declares one check from the lines that a
  schedule prints. The dataset's `cross_checks` is that function until S11-D joins it with
  `bib_cross`. Sections 3.2 and 8.
- **`link_sections` takes any lookup** (December 31, 2026, S11-B). `link_departments` read a
  heading as a department, and under Revenue from Other Funds a heading names a fund. The old
  function calls the new one, and its callers do not change. Section 5.4.
- **A source has one key when its money carries across** (December 31, 2026, S11-B, BIB-Q77). A
  source is keyed by its printed label, which the City rewords. `_RELABELED` and `_ONE_LINE` give
  two wordings one key where the budget of the last book with one is the original budget of the
  first book with the other. Three have no budget to carry, the S.S.I. payments, the aid to needy
  families and the FEMA reimbursements. Labels that no amount joins stay apart. 7,664 original
  budgets equal the budget of the book before. 28 that differ are rows of
  `docs/evidence/step-11/restated.tsv`, and 288 rows of `new-lines.tsv` are the schedules' lines
  that start or stop. As a choice of the
  build "Sales" of the General Fund keeps its key in FY2018, where the page prints it beside "Sales
  (Pension)" and "Sales (Debt Service)". The three add to the one line of FY2017, so the number
  under the key is a part of the tax from then on. Section 7.1.
- **A source keeps its key when its owner changes** (December 31, 2026, S11-B, the fix round,
  BIB-Q77). The key held the id of the owner that each book prints, so 44 lines with money stood
  under two keys in the budgets of FY2009, FY2020 and FY2025, and a reader who added them counted
  each twice. `_OWNER_CHANGES` lists the owner changes by schedule, with the last book of the older
  owner. As a choice of the build all of its lines in such a schedule take the newer id. Three other
  ways were weighed. A pair in `_ONE_LINE` for each line with money would part an owner's other lines
  from its Subtotal. The newer id for every line of Streets in the General Fund's own revenue
  would put its permits and fees under Sanitation, though they moved to the Transportation Fund in
  FY2024. The Subtotal goes with the collection lines, so in the books before that move the number
  under Sanitation's key holds the permits and fees too. A change with no last book would join the Office of Education's grants of FY2026 to the
  Office of Children and Families of FY2021. The aid of other governments to the General Fund for
  Streets has no budget in FY2025, so its estimates of 14 and 27, the actuals of the next book (page
  24 of both), join the two owners there. The Community Development Fund's own revenue budgets
  nothing for Commerce in FY2009 or FY2010, so its two owners stay two. "Prior Year Reimbursements"
  of the Transportation Fund, 25, is "Other" in FY2026, and they have one key too.
  `test_no_source_has_two_keys_for_one_budget_year` reads the 19 books, and
  `test_a_source_whose_owner_is_renamed_is_one_row_of_its_budget_year` runs in CI. Section 7.1.
- **Two line repairs of the schedules join the table of repairs** (December 31, 2026, S11-B, the fix
  round, BIB-Q74). The repair of a word beside an owner's name ran in every book, and the FY2027 book
  alone needs it, so `WORDS_BESIDE_OWNERS` holds it to that book. The join of a wrapped label runs in
  every book, since each of the 14 prints seven or eight of them, and its row says so. Section 6.1.
- **New entities own sources** (December 31, 2026, S11-B). The Clerk of Courts and the Traffic Court
  are courts of the First Judicial District, and the Pennsylvania Intergovernmental Cooperation
  Authority is a department by kind though it is a state authority, since the registry has no kind for
  one. `test_bib_history_rows.py` lists it as an entity of no obligation history. Four names are read by
  a choice of the build. "Office of the Chief Executive Officer" on FY2019 page 50 is the Chief
  Administrative Officer, whose budget of 102 on FY2020 page 48 carries across. "Office of Housing" is
  the Office of Housing and Community Development. The Clerk of Quarter Sessions, to FY2013, and the
  Clerk of Courts, from FY2012, stay two, since the books of FY2012 and FY2013 print both. Commerce
  and the City Representative own one block to FY2012, as their group. Section 7.2.
- **Five printed lines of FY2016 page 55 are dropped** (December 31, 2026, S11-B, BIB-Q69). The page
  prints the last block of page 54 again. Five DROP_LINE notes name the second copy, and the
  subtotal of the schedule adds up with one. Section 6.2.
- **15 sums of the schedules fail as printed, and five acknowledgments cover them** (December 31,
  2026, S11-B, BIB-Q55 and BIB-Q76). `docs/evidence/step-11/failing-sums.tsv` lists the sums, in
  FY2018, FY2022, FY2023 and FY2026. They read 89 cells on eight pages. Two blind reads by
  `gpt-6.3-astra` gave each cell as our words do, so each page prints a wrong sum. An acknowledgment
  covers one cause and not one sum. The two totals that leave out a printed line, FY2022 page 54 and
  FY2023 page 49, are `source_omission` (S11-D, which took them from `source_arithmetic`), and the
  other three are `source_arithmetic`. The four files in `data/acks/bib_fund_statements/` were
  written from the failures of the checks, and
  `test_the_failing_sums_are_the_ones_that_their_pages_print` holds what they cover to the list.
  Section 8.4.
- **A text column needs a description that publishes nothing** (December 31, 2026, S11-B). The
  schedule reference of the fund summary is the first TEXT column of a table. `measure_for` needs a
  description of each column, and a release row holds no text. So the catalog rule of
  `test_table_catalog.py` asks for a `MeasureSpec` of a text column too, and refuses one that is
  published. `test_a_published_text_column_fails_the_catalog_rules` plants one. Section 11.2.
- **Existing tests that changed** (December 31, 2026, S11-B). Pinned lists and counts gain members:
  the tables in `test_table_catalog.py` and `test_gather.py`, the acknowledgment files in
  `test_gather.py`, the datasets in `test_personal_services_checks.py`, `test_obligations_checks.py`
  and `test_september_2026.py`, the funds in `test_registry_data.py`, a department in
  `test_bib_history_rows.py`, the fields of `RowRule` in `test_library_shape.py`, the word fixtures
  in `test_word_fixtures.py` and the editions in `test_qcmr_release_plan.py`, which plans the 14 text
  books and holds the five scans by name. The catalog rule above is stricter, and its helper
  `met_rows` counts each row override once, since the summary has 18 of three rows. No other
  assertion changes.
- **A page record may list its pages, and name what drew them** (December 31, 2026, S11-C). The
  facts here are those of `docs/plans/step-11.md`. The two tables of the fund statements take turns
  in the five scans (fact 3), so `TablePages` takes `pages`, and `declared_run` refuses a record of
  more than one run. The old repo holds a paid response of each of those pages, drawn with PyMuPDF
  (fact 4), so `TablePages` takes `render`, `ocr_pages` gives such a page a config of its own, and
  `datadesk ocr --saved` imports the response. As choices of the build, a PyMuPDF page with a turn
  is refused, `ParsePlan` splits `ocr_missing` into `to_ask` and `to_import` so that `--spend`
  neither lists nor asks for an imported page among its calls, `--saved` with `--spend` is a usage
  error, and every saved response is checked before the first envelope is put.
  `test_the_history_pages_keep_their_keys` shows that the 39 envelopes of the obligation history
  keep their keys. Sections 3.2 and 4.3.
- **A column may list the words that OCR gives a dash** (December 31, 2026, S11-C, decision 71). A
  scan of the Budget in Brief reads most dashes of a fund statement under the floor of 95, and some
  as `:`, `;` or `I`, so `ColumnSpec` takes `ocr_dashes`. On an OCR page a cell whose one word is
  listed is a `Dash`, however sure OCR was, and the release prints what OCR read. The plan put `:`,
  `;` and `I` on the list and kept any dash word under the floor. As a choice of the build the list
  holds `--` too, the four spellings of hard rule 4, and a dash word that it lacks keeps the floor.
  In the probe of the five scans the one such word alone in a cell is a `-` at 82.49 on FY2011 page
  27, a second word that OCR read over the first dash of the page number `-14-`. The new
  `left_by_floor` holds the rule, and `assemble` and `verify_cell_provenance` call it in place of
  `floored`, since a public function of the kit takes four parameters at most.
  `test_a_word_that_its_column_lists_is_a_dash_alone_on_an_ocr_page` and
  `test_a_listed_ocr_word_is_a_dash_over_and_under_the_floor` show it. No released table lists a
  word, and `test_only_the_fund_statements_may_list_the_dashes_of_a_scan` fails if one does.
  Sections 2.1, 3.1, 3.2 and 8.3.
- **No proof leans on a faint dash** (December 31, 2026, S11-C, clause P8). A dash is faint when
  only its column's list makes it one: its word is under the floor, or is no dash as printed, as `:`
  is at any confidence. `faint_dash` tells one from the word, so `Dash` gains no field.
  `unpinned_cells` and `unsure_cells` count it as not sure, as the plan says. `unproven_corrections`
  reads neither, so it takes the faint dashes too, or a sum of three of them would have proved a
  correction. `test_a_faint_dash_pins_no_faint_number` and
  `test_no_correction_and_no_panel_grade_leans_on_a_faint_dash` show it with the numbers of FY2011
  page 70. One gap is left to the tables: a `PlusIfPrinted` or a `PlusLines` sum drops a dash with
  no value and does not name it, and a run with an `I` so dropped pinned a faint `0`. So a table
  that lists such words adds with `Plus`. Sections 3.1, 3.2, 8.3 and 9.
- **The scans have eras of their own** (December 31, 2026, S11-C). `ocr_dashes` is a field of a
  column, so a table lists the words in the eras of the five scans alone, and FY2009 and FY2010 keep
  `ruled`. The other way was one era for all seven books, whose text pages the list could not change
  but would seem to. The fund summary has a second scan era, `ruled_scan_with_no_change_year`, for
  FY2015 page 69, whose box over AMOUNT and % is empty (BIB-Q79). A `HEADER_MISREAD` note cannot
  fill it, since such a note replaces words that OCR read, and `bind_by_position` drops the printed
  captions of a page. The two eras declare the same checks, so `checks_for_document` gives equal
  sets once, where `run_checks` refused the second.
  `test_two_eras_with_the_same_checks_declare_one_set` shows it. Sections 5.1 and 6.1.
- **A `HEADER_MISPRINT` note may correct a fund's name** (December 31, 2026, S11-C). FY2015 page 54
  prints "Gratns Revenue" beside the number 080. An alias would have named the fund on any page of
  the year, and the note names this page. `test_the_fund_of_fy2015_page_54_is_read_by_its_note`
  shows it. OCR's own spellings of a head, which the page does not print, are read in the code and
  take no note (BIB-Q80). Section 2.2.
- **Both fund statements take the pinned floor** (December 31, 2026, S11-C).
  `TableEntry.pinned_floor` is 0 for them, as for Tables O-2 and O-3, so a number under the floor
  stands where an exact check pins it. This is a choice of the build that the plan names. Section
  8.3.
- **C2's labeled Grants page is a page of the General Fund** (December 31, 2026, S11-C). The plan
  asks for a Grants page with the three refining banners. No scan has one: their Grants schedules
  print Federal, State and Other Governments as lines with values, and the banners stand in the
  General Fund's schedule from other governments. `docs/evidence/labeled/bib_revenue_schedule.tsv`
  holds page 31 of FY2011, which prints the three. Section 6.1.
- **The list of dashes measures the ink** (December 31, 2026, S11-C). `scan_dashes.tsv` gives the
  count, the width and the height of the bars of each cell at 200 dpi in place of a word for its
  shape, so a digit cannot pass for a dash by a loose name. As a control the same measure reads each
  number of one digit on those pages, 3,893 cells, and calls none a dash. Section 8.3.
- **The rewordings of FY2011 to FY2015 are read from the scans** (December 31, 2026, S11-C,
  BIB-Q77). S11-B took 11 rewordings of FY2011 to FY2013 from the amounts of the old release. A 170
  dpi crop of both lines shows each as the old release has it, with the money that `_RELABELED`
  names. Five more join: Work Release Board Receipts (300 and 200), "Gaminig Fees" of FY2011 page 28
  (4,000), Airport Security of FY2013 (3,000), Dog Licenses (500) and the aid to needy families,
  which has no budget to carry. Business Privilege of FY2012 is a current and a prior line, and
  Business Income & Receipts of FY2013 is one line with their 369,320, so the three stay apart in
  `new-lines.tsv`, and `TWO_LINES` of the test names the Subtotal and that line. One key for the two
  was weighed: the current and the prior line of FY2012 would still stand beside it. Section 7.1.
- **Fairmount Park and Recreation take the key of Parks and Recreation** (December 31, 2026, S11-C,
  BIB-Q49). The FY2011 book prints the two departments of FY2010 under one name, and seven lines
  carry their money across: Other 200, Other Leases 185 and their Subtotal in the General Fund, and
  in the Grants Revenue Fund one line of 49, and Federal 6,599, State 1,078 and their Subtotal.
  `_OWNER_CHANGES` names Fairmount Park in both funds' own revenue, and Recreation in the Grants
  Revenue Fund's revenue from other governments. To FY2010 the first two schedules print lines of
  both departments, and one id for the two gives `duplicate_key` three times in each of the FY2009
  and FY2010 books. So Recreation keeps its own id there, and the FY2011 and FY2012 books still print
  it in the General Fund. As a
  choice of the build Fairmount Park's rent, which neither book budgets, moves with its other lines,
  as the entry on `_OWNER_CHANGES` says. No other owner changes with its money between FY2010 and
  FY2016 (`test_no_source_has_two_keys_for_one_budget_year`). Section 7.1.
- **The old release reads the scans with another parser** (December 31, 2026, S11-C). The baseline
  takes a scan's cells from `textract_geometric.parquet`, which the old release publishes for these
  five books. Every number that both hold is equal. The old release also holds one that this one
  lacks, the -97.4 of FY2015 page 69, which OCR read as `I -97.4%`. The old release leaves FY2011
  page 32 without its category and FY2015 page 54 under "Gratns Revenue", so `resolved/` has a field
  `instance`. Section 14.
- **Nine sums of the scans fail as printed, and five acknowledgments cover them** (December 31,
  2026, S11-C, BIB-Q82). Two are on FY2012 page 53, two on FY2013 page 24, one on FY2014 page 21 and
  four on FY2015 pages 20, 21 and 22. They read 47 cells. A 170 dpi crop of each and two blind reads
  by `gpt-6.3-astra` give it as our words do, so each page prints a wrong sum. An acknowledgment
  covers one cause. In FY2015 the subtotal of Other Taxes misses by the 36 of the Sales change above
  it, and All Funds' line 30 by the 1 of the General Fund's, which it adds up. The original budget
  that fails on FY2014 page 21 is the budget of FY2013 page 24 printed again, in all seven lines. As
  a choice of the run all five are `source_arithmetic`. The files in
  `data/acks/bib_fund_statements/` were written from the failures of the checks, and
  `test_the_failing_sums_are_the_ones_that_their_pages_print` holds what they cover to
  `failing-sums.tsv`. Section 8.4.
- **The fund statements of the scans are out of batches 1 to 8** (December 31, 2026, S11-C). The
  plan left open how. Six score cells sit in the history of FY2011 and FY2014, and the classifier
  takes its known digits from every page of a file that has a table. With the statement pages in,
  `datadesk panel ink` asked for 785 envelopes before batch 1 in place of 518. `_DECLARED_FROM` in
  `core/panel/cells.py` names the two tables with batch 9, and `without_later_additions` leaves out
  their declared pages and their readings for a batch before it. The other way was to take the
  dataset out of the catalog, which would leave records of a table that no dataset has.
  `test_the_statements_of_the_scans_are_in_no_batch_before_the_ninth` and
  `test_the_lines_of_the_earlier_batches_are_unchanged`. Section 16.6.
- **Batch 9 holds 30 cells** (December 31, 2026, S11-C). The plan counted at most 34 numbers and 2
  percents under the floor, 18 cells with no word and 5 read as `O`. An exact sum pins 30 of the 34
  numbers, so four are left, and the `I -97.4%` of FY2015 page 69 joins. Batches 2, 4 and 6 also
  hold each sure number that a failing sum or every other report contradicts. Here that would add
  71: 47 in the nine failing sums, which the two blind reads hold, and 24 cells of the 12 budgets
  that two books in a row print otherwise, which `restated.tsv` lists with their pages. This is a
  choice of the build, after the plan. Section 16.6.
- **The panel's reads tell the 11 empty cells from the seven dashes** (December 31, 2026, S11-C,
  BIB-Q83). OCR read no word in 18 cells. The plan gives each a record with an empty `seen`, and
  batch 9 was drawn with one at each. All six reads of 11 of them are `blank`, and all six of the
  other seven are `--`. `open-cells.tsv` has the reads, and
  `test_the_six_reads_of_each_cell_of_the_ninth_batch_are_what_its_page_prints` holds them. Each of
  the 11 now has a `BLANK_CELL` note in place of its null reading, as FY2011 page 88 of the history
  has one, so it is a blank cell and not an unreadable one. A sum within a statement that reads one
  is unchecked in either case, and the check that the funds add up leaves it out (S11-D).
  `before_the_panel` puts the null reading back from the note, as `batch_cells.tsv` names it, so the
  batch is drawn again byte for byte. The other way was to keep the 18 null readings, which needs no
  code and publishes an empty cell as one that a record leaves with no value. Section 16.6.
- **Seven cells that OCR read no word in count as the two hyphens they print** (December 31, 2026,
  S11-C, BIB-Q83, decision 72). Five are zero in the fund summary, one on FY2011 page 78 and four on
  FY2013 page 73, and every sum that reads them passes. Two have no value in the schedule of FY2011
  page 59. Each keeps its `[[reading]]` record with an empty `seen`, which now reads `--`, and
  `Dash` gains `review_id`, which names it. So a row tells it from a dash that OCR read (`reading`
  is `reviewed`, `printed` is null) and from a number that a reader gave (`mark_meaning`).
  `unread_places`, the loader, the redraw of batch 9 and the release's note on cells with no word
  stand as they were. Four other ways were weighed. To place the word `--` in the cell, as
  `LABEL_UNREAD` places a label, would publish the row as text that OCR read. A `seen` of `--` would
  be untrue of OCR and would change the redraw. A new note kind opens a closed list, and the cell
  would still have to name its record. `Dash.rule_id` names a rule for what a dash means, and the
  row would read `direct`. `test_a_cell_with_no_word_is_a_dash_by_its_record_alone`. The
  accuracy page, made again, differs in the text of clause 1 alone, so `approval.tsv` records the
  owner's yes to decision 72 for it. Sections 2.1, 3.1 and 16.6.
- **Where a record of a dash is refused** (December 31, 2026, S11-C, decision 72). `assemble`
  refuses one in a column that lists no `--`, and only the two tables of the five scans list it
  (`test_a_dash_is_read_in_no_cell_of_table_o2_that_ocr_read_no_word_in`). `unread_places` refuses
  one on a text layer or over a word of OCR's. The gate reads no file of the panel, so the release
  refuses one whose six reads are not all `--` or whose cell no batch holds, and `datadesk check`
  does not (`test_a_dash_stops_the_release_when_one_read_of_its_cell_gives_no_dash`). The made-up
  checkout of `tests/test_panel_release.py` holds the first batch alone, so it takes the seven back
  to null readings.
- **The panel rule gives 11 of the 30 cells a value** (December 31, 2026, S11-C). The nine zeros are
  0: five `proven` on FY2011 pages 62 and 70, and four `agreed` on FY2012 page 58 and FY2013 page
  50, one of which S11-D proves. The `-100.0%` of FY2011 page 59 and the `0.0%` of FY2014 page 51
  take OCR's value, which OCR read under the floor, and are `uncertain`. The `-97.4%` of FY2015 page
  69 has no value, though all six reads give it: a model's read of a percent is no candidate, and
  OCR's `I -97.4%` is none. `test_the_records_of_the_scanned_books_are_what_decide_prints`. Section
  16.6.
- **What the release says of a cell with no value** (December 31, 2026, S11-C). The plan's call 3
  asks for a note for each table that counts the dashes that OCR read as another mark. One note of
  the dataset gives both counts, 978 and 20. The shared note on a null reading said that a reviewer
  could not read the cell with confidence, which is false of the `-97.4%`, of three City percents of
  July 2021 (MCITY-Q64) and of 14 growths of the wage report of December 2023 (WAGE-Q15). It now
  says that a record leaves the cell with no value. The note on uncertain rows names a row that OCR
  read in part only where the panel read a number in it. `NULL_NOTE` in
  `tests/test_positions_release_plan.py` changes with the first, and no row of a released dataset
  does. Section 4.5.
- **A panel record of a fund statement is named by its fund, its category and its words** (December
  31, 2026, S11-C). `_new_id` in `core/panel/rule.py` leaves `phl_fund_` out and turns the spaces of
  a source's label into underscores. No earlier id changes.
  `test_each_cell_of_the_ninth_batch_with_no_word_has_a_null_reading_of_its_own`. Section 16.6.
- **The dataset has 30 cells fewer than the plan counted** (December 31, 2026, S11-B and S11-C). The
  plan's probe gave 103,092, 50,868 of them in the schedules. The books hold 103,062 and 50,838.
  FY2016 page 55 has 24 fewer, since the second copy of the District Attorney's block is dropped
  (BIB-Q69), and FY2027 page 19 has six fewer, since the `n/a` beside Parks & Recreation stands on
  an owner's line and is no row (BIB-Q74). The five scans have the 27,720 of the plan, on 73 and 194
  pages. `test_every_edition_of_every_dataset_releases` holds the counts of the release to
  `pages.tsv`.
- **Tests that changed with the gates of the scans** (December 31, 2026, S11-C). `STATEMENTS_HELD`
  is gone from `test_qcmr_release_plan.py`, and `test_gather.py` lists the four new acknowledgment
  files. `test_a_scan_blank_cell_with_no_note_stops_its_book` takes out each blank note of the
  history alone, since a book now has blank notes of the statements too, and
  `test_each_cell_that_prints_nothing_stops_its_book_without_its_note` does the same for their 11.
  `test_undoing_a_batch_drawn_before_the_unread_places_drops_them` leaves those 11 notes out of the
  checkout that it cuts by hand, since none stood before batch 9. The five zeros that sums prove move
  the counts that `test_the_counts_of_the_note_are_the_checkout_s` pins for the manifest's note from
  266 of 316 cells to 271 of 321, as earlier batches moved them. In the tests of step 11,
  `test_every_book_passes_its_gate_with_no_finding` takes the place of the test that no scan passes,
  and `test_each_listed_cell_is_published_as_the_panel_left_it_and_no_other_has_a_record` that of
  the test of what stopped each scan. `open-cells.tsv` gains `reads`, `published` and `reading`,
  calls its `read` column `ocr` and loses `finding`. Section 11.2.
- **A `CellsEqual` leaves a blank part out in a column of either density** (December 31, 2026,
  S11-D). The plan left out a blank of a sparse column alone. The columns of the five scans are
  dense, and six of their cells that `funds_sum_to_all_funds` reads print nothing, in FY2011 to
  FY2013. A dense blank with no note already stops its edition, so the check need not miss it a
  second time. An `Unreadable` part still misses, and so does the empty place of an optional column
  that the page does not print, which nothing else stops. A blank total is judged as before. No
  other relation changes.
  `test_cells_equal_leaves_out_a_blank_part_of_a_sparse_or_a_dense_column` holds FY2018's Other
  Sources in both, and
  `test_cells_equal_misses_a_part_in_a_column_that_its_page_does_not_print` the same table with the
  column printed and not. Section 8.2.
- **`bib_cross` is exact, and returns a check set alone** (December 31, 2026, S11-D). The design
  allowed half a thousand for each operand and returned two findings. A schedule with no summary,
  no line or no total, and a book with no statement of all funds, name a cell that no table holds,
  which is `check_not_evaluated`. `test_a_cell_that_no_table_holds_stops_the_gate` plants each. The
  increase is compared too, by the plan. Section 5.4.
- **No pair of keys splits the advances lines** (December 31, 2026, S11-D). The plan put a pair in
  place of `ALL_FUNDS_SPLITS`, to give a fund's one advances line to the second of all funds in
  FY2024. The row keys of S11-B say that already, since the one line has the key of the second, so
  the pair would name one key twice.
  `test_an_amount_moved_between_the_advances_lines_of_fy2024_fails_both` pins the budgets of 13,360
  and 1,074,000 with the funds they add up. Section 5.4.
- **Each fund statement names its own cross checks** (December 31, 2026, S11-D). The plan had both
  entries name one function, joined with `recap_checks`. `bib_cross` may not import
  `bib_revenue_schedule` (section 12.5), and `cross_checks_for` runs each distinct function of an
  edition's tables on all of them. So the summary's entry names `bib_cross.cross_checks` and the
  schedules' entry keeps `recap_checks`. The other way was a function in `catalog.py` that joins the
  two sets, which gives the same results in more code. Section 5.4.
- **Two tests leave the checks between the statements out** (December 31, 2026, S11-D). Batch 9 of the
  panel was drawn before them. One of its cells, the original budget of 0 that FY2012 page 58 prints
  on line 32, is a number that OCR read under the floor and that the sum of the funds now pins, so
  the rule would draw 29 cells and not 30. `drawn_batch_cells` in `tests/test_panel_reads.py` draws
  the batch without those checks, and the file of the batch stays.
  `test_the_failing_sums_are_the_ones_that_their_pages_print` counts the failures inside one
  statement, and `test_the_26_failing_cells_are_the_acknowledged_ones` counts the others.
- **Eight causes cover the 26 failures between the statements** (December 31, 2026, S11-D, BIB-Q56
  and BIB-Q57). An acknowledgment covers one cause. Two causes were already acknowledged: the 2,222
  that FY2022 page 54 leaves out and Procurement's 5 of FY2026. Those two records of S11-B now
  expect the sum of the fund's summary too, and the other six are new. The pages show the cause of
  three: those two, and the 24,798 of HealthChoices that FY2009 page 19 leaves out. For the 218 of
  FY2019, the 339 of FY2022, the 1 of FY2023, the 2,000 of FY2025 and the 5,206 of FY2027 each
  reason says that the pages show no cause. The records of FY2009 and of FY2022 page 54 are
  `source_omission`, since their totals leave out a printed line, and the other six are
  `source_arithmetic`. The old repo calls six of the eight a `source_misprint`, which says more than
  the pages show and is no kind of the closed list. Three reasons name a page of the next book,
  which prints the same budget again. No design section changes.
  `test_the_26_failing_cells_are_the_acknowledged_ones` holds the records to the failures, and
  `test_gather.py` lists the four new files. Section 8.4.
- **The sum of the funds proves one more cell of batch 9** (January 1, 2027, S11-D). The plan had the
  panel rule run once more with the checks between the statements. The reason of nine of its 11
  records now names them, and one grade changes: the original budget of 0 on line 32 of FY2012 page
  58 goes from `agreed` to `proven`. No value changes, and no record of an earlier batch does.
  `datadesk panel decide` printed the records, and `open-cells.tsv` follows them.
  `test_the_records_of_the_scanned_books_are_what_decide_prints` holds all 12 to the archive.
  `test_the_panel_records_are_the_rule_s_and_no_other` runs in CI on the word fixtures of a few
  pages, which add up no book's funds. So it compares the nine reasons without the two sums between
  the statements, and the one grade is the only other difference. The other way was a fixture of
  each fund's page in three books, some 40 more files of about 73 kB. Section 16.6.
- **A zero dash that OCR read is `ocr_arithmetic`** (January 1, 2027, S11-D). `proof_of` gave every
  zero dash in a passing sum `arithmetic`, which section 8.3 denies an OCR value with no reviewed
  reading. That was 4,031 rows of `bib_fund_summary` and no row of another table. They are now
  `ocr_arithmetic`, and the five zeros of decision 72 stay `arithmetic`. `proof_of` takes the words
  of the edition's files, whose pages say whether OCR read a dash, and raises a `KeyError` when they
  lack the page. The other way was a `source` of `Dash`, as `Amount` has. A required one breaks the
  39 places where tests build a dash. One that defaults to the text layer fails six tests of the
  kit, and is untrue of a scan's dash wherever it is left out.
  `test_a_sum_does_not_prove_the_glyph_of_a_dash_that_ocr_read`. Section 8.3.

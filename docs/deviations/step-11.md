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
  first book with the other. Two have no budget to carry, the S.S.I. payments and the FEMA
  reimbursements. The rewordings of FY2011 to FY2013 rest on the amounts of the old release until
  S11-C reads those scans. Labels that no amount joins stay apart. 5,023 original budgets equal the
  budget of the book before. 22 that differ are rows of `docs/evidence/step-11/restated.tsv`, and
  198 rows of `new-lines.tsv` are the schedules' lines that start or stop. As a choice of the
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
  `test_no_source_has_two_keys_for_one_budget_year` reads the 14 books, and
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
  the Office of Housing and Community Development. The Clerk of Courts, from FY2016, and the Clerk of
  Quarter Sessions, to FY2010, stay two. Commerce and the City Representative own one block to
  FY2010, as their group. Section 7.2.
- **Five printed lines of FY2016 page 55 are dropped** (December 31, 2026, S11-B, BIB-Q69). The page
  prints the last block of page 54 again. Five DROP_LINE notes name the second copy, and the
  subtotal of the schedule adds up with one. Section 6.2.
- **15 sums of the schedules fail as printed, and five acknowledgments cover them** (December 31,
  2026, S11-B, BIB-Q55 and BIB-Q76). `docs/evidence/step-11/failing-sums.tsv` lists the sums, in
  FY2018, FY2022, FY2023 and FY2026. They read 89 cells on eight pages. Two blind reads by
  `gpt-6.3-astra` gave each cell as our words do, so each page prints a wrong sum. An acknowledgment
  covers one cause and not one sum. As a choice of the run all five are `source_arithmetic`, though
  `source_omission` also fits the two totals that leave out a line. The four files in
  `data/acks/bib_fund_statements/` were written from the failures of the checks, and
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

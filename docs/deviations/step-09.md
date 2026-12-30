# Step 9: deviations from the design

What step 9 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact numbers refer to
`docs/plans/step-09.md`, and tests are in `packages/datadesk/tests/` unless a path says otherwise.

- **The catalog names a file whose title is wrong** (December 30, 2026, S9-B). The FY2015 and the
  FY2016 School page both list one file as December 2015, and its page 1 prints December 2014
  (MSCH-Q01). A `[[source.mistitled]]` record gives that URL the month it prints, as
  `[[source.capture]]` already names a report that the listing lacks. Without it the FY2015 page
  gives a finding at each fetch and the file is asked for as December 2015, which its page 1
  refuses, so December 2014 is never indexed.
  `test_the_file_that_two_pages_title_december_2015_is_asked_for_once_as_december_2014` in
  `core/test_watch.py` shows one request. Design sections 3.2 and 6.3.
- **One source has a listing page for each fiscal year** (December 30, 2026, S9-B). `listing_url`
  may hold `{fiscal_year}`, and `SourceEntry.listing_urls` gives a page for each year from the
  first edition to the day of the run, so July 1 needs no catalog edit. `FetchRun` holds one
  sha256 for each page. A page that does not answer 200 stops the fetch before any report. The
  design lets the current year's page be missing (`missing_ok`, MCITY-Q56), and that stays with
  `plan_listing_fetches` in step 13. `shell/test_fetch_command.py` fetches two pages, then stops
  on a missing third. Design sections 3.2 and 4.2.
- **A title that its page contradicts is skipped with a warning** (December 30, 2026, S9-B).
  `SkipReason` gets `not_a_month_of_its_page`, for a title that names no month and for a month
  outside the fiscal year in the page's URL. `plan_watch` reports it as it does
  `not_a_quarter_end`, and the other files of the page are still fetched. Its captures are now
  read once for each source, since a source may have several listings. `core/test_listings.py`
  and `core/test_watch.py` show both. Design sections 3.2 and 11.4.
- **A misprinted month is matched from a list** (December 30, 2026, S9-B). The design's
  `match_month` took a month one edit away. SEPTMEBER is two plain edits from September and SEPT
  is five, so it would have read neither of the two misprints that the saved files hold.
  `COLLECTIONS_MONTHS` names both, a new misprint is refused, and `match_month` had no other
  user and is gone. `confirm_period` confirms 285 of the 286 PDFs that the old repo holds, and
  refuses its December 2015 School file, which is December 2014's. Design section 3.2.
- **A report's month comes from its caption, and never from a sentence** (December 30, 2026, S9-B).
  The first "MONTH OF" of page 1 named the month, so a sentence above the heading could name it.
  The caption is now the one that stands before FISCAL YEAR TO DATE, as on 291 of the 292 saved
  files, and City October 2018 prints a date on a line of its own. The 292 files still confirm the
  month in the index. `test_a_sentence_above_the_caption_does_not_name_the_month` in
  `core/test_fetch.py`. Design section 3.2.
- **The core parses HTML** (December 30, 2026, S9-B). `core/listings/phila_documents.py` reads a
  listing page with `HTMLParser` of the standard library, which parses text and opens nothing, so
  `html.parser` joins the closed list of modules that `datadesk.core` imports from. Design section
  11.1.
- **The inventories hold the months that the check counts, in the columns of the QCMR's** (December
  30, 2026, S9-B). The plan asked for the later months too, for the old copy's sha256 and size beside
  the City's, and for a mark on each month whose bytes differ. The seven later files are in the index
  alone. The City's file is not the old repo's copy in nine months: City March and June 2018, June
  2021 and June 2023, and School January and June 2021, June and December 2022 and June 2023. Fact 3
  found seven of them by size, and the City gives no size for the two of 2018. Its March 2018 has 8
  pages where the old copy has 4. `checked` is blank, as in `bib.tsv`, since the owner fills it. Read
  back from the bucket, all 292 files have their indexed sha256. `tests/test_archive_inventory.py`.
- **A layout names how its lanes are found, and whether a table goes on under no caption**
  (December 30, 2026, S9-C). `lanes_from_values` makes a lane of each right edge, and a dash or an
  N/A of a collections page ends up to 5 points right of its numbers (MCITY-Q60; fact 12 says 10).
  `lanes_from_extents` joins the numbers of a column where they overlap. `Uncaptioned.CONTINUE`
  binds a page with no caption to the columns of the page before it (MCITY-Q61). A page with no
  row is a WARN there, where a table that stops gives `column_unbound`. The five released tables
  keep the defaults, and their tests pass unchanged. `test_columns.py` and `test_pipeline.py` of the
  kit. Design sections 2.1 and 3.1.
- **A dash rule's file is on a record around the rule** (December 30, 2026, S9-C). The kit's
  `DashRule` holds no sha256, since `CellRecords` holds one document's rules, so `records_for`
  could not narrow one. `DashRuleRecord` holds the sha and the rule. A sha on the kit's type would
  be a field that the kit never reads. `verify_cell_provenance` takes the rules too.
  `test_a_dash_rule_of_a_records_file_reaches_the_cell_the_check_and_the_provenance`. Design
  sections 2.2 and 3.2.
- **A dash that means zero has a proof** (December 30, 2026, S9-C). Its row gives value 0, the
  rule's id as `review_id`, and the proof of the sums that read it. Any other dash and an N/A give
  no value and proof `unchecked`. `test_a_dash_and_a_not_applicable_cell_give_a_row_with_no_value`
  in `tests/test_positions_release.py`. Design sections 2.3 and 3.2.
- **`dedupe_overprint` looks for other shapes** (December 30, 2026, S9-C). 14 saved City pages
  print twice. None prints an amount inside a label span, the design's third shape, so it is not
  built. Pieces of a number over the whole print on five of the 14 and are dropped (MCITY-Q18).
  `test_each_fixture_page_cuts_the_cells_of_its_labeled_file` in `tests/test_collections_common.py`
  holds 8 of the 14. Design section 5.3.
- **A label keeps each mark that its page prints** (December 30, 2026, S9-C). City January 2017
  paints ALLOTHERLOCALNON-TAXES over the same words with no hyphen, and dropping it lost the
  hyphen. In September and October 2014 and March 2015 the `*` of TOTAL TAX REVENUE stood alone in a
  number lane and was left a stray word. Over the 283 reports that the test's layout cuts, these four
  labels change and no other label or cell does, and no word is stray.
  `test_each_fixture_page_cuts_the_cells_of_its_labeled_file` now compares each label as printed, and
  `test_a_footnote_mark_alone_in_a_number_lane_goes_to_the_label` holds the mark, both in
  `tests/test_collections_common.py`. Design section 5.3.
- **Three more helpers of the two tables** (December 30, 2026, S9-C). `split_welds` and
  `lift_label_words` take a label off the number columns (MCITY-Q62, MSCH-Q40).
  `orphan_findings` names a line of amounts with no label. `match_rows` alone would call it
  `unknown_row` with an empty label, and may first join it to the label above. Design sections 3.2
  and 5.3.
- **A cell may hold a part of a cut word** (December 30, 2026, S9-C, 68-6). The label note rule,
  `verify_cell_provenance` and `to_release_rows` looked a word up by its ref, and the file holds
  the whole word alone. `words_of` adds the parts. `core/test_provenance.py`,
  `core/test_records.py` and `tests/test_positions_release.py`. Design section 3.2.
- **`money_measures` has no `prior_year_budget`** (December 30, 2026, S9-C). No saved page prints
  that column of the design's City era, so an era that declares it raises `KeyError`.
  `test_a_column_that_neither_table_prints_has_no_measure`. Design section 3.2.
- **The fixtures hold one page of each June close** (December 30, 2026, S9-C). The plan lists each
  close page, the 2016 pages with overprint and page 4 of June 2023. The close pages alone are 19,
  which the limit of 48 does not hold. The old repo's June 2023 is not the City's current file (fact
  3). Four 2016 pages with overprint are left out too, each with a shape that a held page prints. The
  run over the 285 files cuts them all.
- **A total may print over no part** (December 30, 2026, S9-D). The page prints many budgets at a
  tax's total and none on its two lines (MCITY-Q32), and every column of the table is sparse, so
  each such total would fail by its whole amount. `ChildrenSum.total_alone` names the columns where
  that total misses its operands instead. The four named are `prior_year_final` and the three
  budgets. A lost part in any other column still fails.
  `test_a_total_over_blank_children_alone_fails_unless_its_column_may_print_it_alone` in
  `test_check_engine.py` of the kit.
  Design sections 2.1 and 8.2.
- **The grand total has its own sum, and each LESS row its own check** (December 30, 2026, S9-D).
  `parts_add_to_totals` cannot hold TOTAL GENERAL FUND AND PICA, which prints over no list, so
  `lines_add_to_general_fund_and_pica` does, as the plan says. One check has one total, so the two
  LESS rows take `less_pica_restates_pica` and `general_fund_less_pica_restates_pica`.
  `city_net_is_gross_less_pica` is new: the page prints the City's three taxes as the gross line
  less PICA's part (MCITY A4). Design section 5.3.
- **The sums leave the increase out for a year** (December 30, 2026, S9-D). From July 2023 to June
  2024 the General Fund's two parking lines print N/A for the increase over a printed year before.
  On page 2 of July 2023 that year is 8,186,599 and 155,937, and the total above holds their
  8,342,536. No list of parts makes the increase there, so the two sums leave the column out, and
  `fytd_increase` still holds each row's. Without this 24 cells that the page prints right would
  need an acknowledgment.
  `test_no_sum_reads_the_increase_while_the_parking_lines_print_none`. Design section 5.3.
- **What is left of the budget may read the estimate** (December 30, 2026, S9-D). The design has the
  revised budget, else the budget. From January to June the page reads the current estimate where it
  prints one. The estimate is that of March, so August 2016 prints last year's, "March 2016", and
  its `remaining` reads the budget on 61 of 61 rows. `budget_columns` gives the order for the month.
  Design sections 3.2 and 5.3.
- **A dash gives way to a number printed off its line** (December 30, 2026, S9-D). The plan asks for
  a record for each of the eight lines of amounts that S9-C left as orphans. Each puts a number
  against a dash of its row, or a dash against its number, and the totals add up with the number. So
  `join_displaced_cells` drops the dash and joins the line, and no record is needed but the one
  `DROP_LINE` note of July 2023 (MCITY-Q29). This changes code of S9-C.
  `test_a_dash_printed_in_the_column_of_a_displaced_number_yields_to_it` in `tests/test_collections_common.py`.
  Design section 5.3.
- **A page may open at a label that its column cuts** (December 30, 2026, S9-D). `starts_known_row`
  takes whole labels, and page 2 of April 2016 opens with TOTAL WAGE,EARNINGS,AND NET PRO
  (MCITY-Q21). `opens_known_row` of `collections_common` takes the start of one too.
  `test_a_page_opens_at_a_label_cut_at_the_width_of_its_column`. Design sections 3.2 and 5.3.
- **Both parking blocks use one key part** (December 30, 2026, S9-D). The dedicated line is
  `block=dedicated_funds|tax=parking_lot` and not `tax=parking`, since the page calls both PARKING
  LOT TAX. Design section 5.3.
- **A column that a report does not print gives no row** (December 30, 2026, S9-D). `Table.columns`
  holds each column of the era. `to_release_rows` raised `ValueError` for one that no page of the
  edition prints, so no City edition could be released. It now passes over it.
  `test_a_column_that_the_report_does_not_print_gives_no_release_row`. Design section 3.2.
- **Records that the plan does not list** (December 30, 2026, S9-D). August 2019 has two
  HEADER_MISPRINT notes for its years. July 2021 has three null readings, for the percents that
  page 2 prints in the dollar column `remaining` (MCITY-Q64). A reading may not move a decimal
  point, so those cells are published with no value. Design section 5.3.
- **An unknown heading closes the block, and a wrapped label takes its last line** (December 30,
  2026, S9-D, F025 and F026). A label with no value that the schema lacks closes every open block in
  `match_rows`, so no row under it takes the key of the block above (MSCH-Q18). A row matched as the
  start of a label takes the next line when that line ends the label and one of the two prints no
  value (MSCH-Q22). `test_rows.py` of the kit. Table O-3 of FY2008 Q1 shows the first rule when a
  heading loses its label: its three lines were duplicates of the department above and the parse
  failed, and now each is a BLOCK `unknown_row`.
  `test_hith_binds_its_heading_in_the_20_scans_whose_words_print_it_and_no_other` says so. Design
  section 3.1.
- **One series check is new, and A15 needs none** (December 30, 2026, S9-D).
  `month_is_the_change_in_the_year_to_date` holds A13. `same_subject_agrees` already compares a
  prior-year column with last year's edition, so it holds A15 (MCITY-Q57 has the counts). Both warn.
  `render_series` prints one count for each relation. Design sections 3.2, 4.5 and 6.4.
- **An old label may be the first line of a label that wraps** (December 30, 2026, S9-D).
  `propose_rekey` matched the whole label. Old records name LESS: TOTAL PICA WAGE, EARNINGS AND,
  the first of two lines. A pattern that no label of the edition matches whole now names each row
  whose label starts with it. `test_an_old_label_that_no_row_prints_whole_is_the_start_of_one` in
  `tests/test_collections_acks.py`. Design section 8.4.
- **Two pairs of old entities are four rows** (December 30, 2026, S9-D). The old release files
  LICENSES & INSPECTIONS with LICENSES AND INSPECTION FEES, and COURT RELATED with COURT RELATED
  COSTS. For FY2019 page 3 of February 2020 prints 69,715,691 and 27,573,534 for the first of each
  pair, and page 3 of January 2020 prints 72,743,517 and 48,801,405 for the second, so each has a
  key of its own. A choice of the build.
  Design section 7.1.
- **The dash rule of August 2026 feeds 24 sums and frees no gate** (December 30, 2026, S9-D). The
  page prints 31 dashes in the two month columns, the two year-to-date columns and the increase.
  Without the rule the gate still passes, and 24 blocking sums miss a part: 19 of
  `parts_add_to_totals` and 5 of `fytd_increase`. With it all 24 pass. Three budgets stay without a
  sum in either case, because the page prints them at the total alone. Each of the 31 dashes is in a
  sum that passes. `test_august_2026_without_its_dash_rule` lists the 24. Plan clause C4.
- **The labeled cells of August 2026 come from poppler** (December 30, 2026, S9-D). The old release
  ends in May 2026. The 79 rows of its four pages in `docs/evidence/labeled/collections_cells.tsv`
  are the words of `pdftotext -bbox-layout`, set in columns by a script, so a second reader of the
  text layer and not pdfplumber gives them.
- **125 acknowledgments cover the City's failures** (December 30, 2026, S9-D). 58 of the 147 reports
  print a total or an increase that does not add. 73 old records are re-keyed as they are, and the
  record of June 2021 covers all eight failures of its report (decision 70). 131 failures had no
  record. One acknowledgment for each of their 51 reports, `collections-city-<month>-other-sums`,
  says what the page prints and by how much it misses. A script wrote them, with each residual
  from the check's own result. `gpt-6.3-astra` had read each number from the page images alone.
  The kind of March 2018 is `source_typo`, because its beverage total is blank for last year's year
  to date. The kind of the others is `source_arithmetic`. Design section 8.4.
- **A held test compares 143 City reports with the old release** (December 30, 2026, S9-D).
  `test_every_cell_of_the_held_city_reports_matches_the_old_release` in `tests/test_held_reports.py`
  holds the count of each line of `docs/evidence/resolved/collections_city.tsv`. The old release read
  the first June reports of 2018, 2021 and 2023, and the City has replaced them, with other values
  and columns. Their rows are the same, and the new rule `file_replaced` settles the 1,843 cells
  that differ. March 2018 was replaced too, and no value of it differs. The held tests of the City
  read the folder that `DATADESK_HELD_CITY_PDFS` names. Plan clause P1.
- **A spreadsheet error gives way to the number above it** (December 30, 2026, S9-D). Page 2 of
  March 2016 prints `#REF!` under 408,491,218, on the last line of a label that wraps (MCITY-Q59).
  A `DROP_LINE` note took the whole line out, so the label was published without NET PROFITS TAX.
  `match_rows` now drops the error where its line ends the label of the row above, and the note is
  gone. Over the 147 reports this changes that one label and no value. The other 11 errors of the
  City stand alone in their cells and stay.
  `test_a_wrapped_label_over_an_error_word_is_published_whole_beside_its_amount`. Design section 3.1.
- **Each caption is published from its first line, and the headings are checked** (December 30,
  2026, S9-D). The kit starts a caption at the line its regex matches, so the month and the year to
  date were both published as `2027`, and a page that turned the two headings round passed.
  `whole_captions` of `collections_common` reads each caption from the line that prints NECESSARY,
  and `caption_year_findings` blocks a column under the heading of another. The kit's `group` was
  the other way. It adds a caption to the measures of one column, no lane's regex can start at a
  heading over two, and a change there reaches the five released datasets. Over the 147 reports no
  value, key, period or row label changes. October 2018 prints a date in place of its month heading,
  and `October 31,2018 FY 2019 2018` is published.
  `test_a_page_that_prints_two_headings_the_other_way_round_is_blocked`. Design sections 3.2 and
  5.3.
- **One function reads both statements** (December 30, 2026, S9-E). The School page has the City
  page's faults and needs the City's steps in the City's order, so the body of the City's `parse` is
  now `read_statement` of `collections_common`, and each table's `parse` is one call. The City's
  tests pass unchanged. Design sections 3.2 and 5.3.
- **The School's captions are whole, and three cut words are mended** (December 30, 2026, S9-E).
  `read_statement` calls `whole_captions`, so a School page that turns its month and year-to-date
  headings round is BLOCK too. The text layer of November 2016 cuts DATE, so its right heading was
  blocked, and it cuts or welds a caption's word in seven other reports (MSCH-Q49). `_CUT_WORDS`
  lists the three words, and a year welded to the next caption is cut off. Joining two words by the
  gap between them was the other way. It needs a measure of the page's usual space and a limit, for
  six reports. Over the 145 reports 15,612 of the 22,011 rows get another `caption_printed` than the
  kit's, and no other field of a row changes. No row of the City changes.
  `test_a_page_that_prints_two_headings_the_other_way_round_is_blocked` and
  `test_each_column_is_published_under_the_whole_caption_that_is_printed_over_it` in
  `tests/test_collections_school.py`. Design section 5.3.
- **A row's key may have one definition for each span** (December 30, 2026, S9-E). To November 2015
  a School tax is a heading over CURRENT YEAR and PRIOR YEARS, and later each line names its tax.
  One `[[row]]` cannot say both, since `within` would name a heading that later pages lack.
  `load_row_schema` now refuses a repeated key only where one edition is in both spans.
  `test_one_key_may_have_a_definition_in_each_of_two_spans` and
  `test_one_key_with_two_definitions_on_one_day_is_refused` in `shell/test_load_rows.py`. Design
  section 3.2.
- **The School's revenue sum leaves out one column and each dash** (December 30, 2026, S9-E). MSCH
  sections 5 and 11 declare it in every money column. In `remaining` it is off in 30 of the 126
  reports by what the miscellaneous line collected, as page 2 of September 2014 and page 1 of
  January 2020 show, so the page does not make that total from its lines (MSCH-Q44). A dash in the
  other lines is left out by `PlusIfPrinted`. The sum holds in all 1,042 results.
  `test_the_sums_hold_every_dollar_the_page_makes_from_its_lines`. Design section 5.3.
- **The School's row checks block** (December 30, 2026, S9-E). The City's `remaining_budget` and
  `percent_collected` warn. Over the 126 reports the School's hold on each of the 1,779 rows that
  print their operands. Design section 5.3.
- **June 2020's line holds two lines** (December 30, 2026, S9-E). Clause N3 keys it to the payment
  in lieu of taxes, and it is. Its year to date is that line's 4,574,002 and the miscellaneous
  line's 4,619, as page 1 of August 2020 prints both for the year (MSCH-Q23). From September 2020
  one line prints for both and has a key of its own, `line=pilot_and_miscellaneous_non_tax`. The old
  release files that line as miscellaneous revenue. Both are choices of the build. Design sections
  5.3 and 7.1.
- **Two gaps are closed** (December 30, 2026, S9-E). Section 17.3 listed the order of a close page's
  columns and the School's stacked labels as unread. The saved pages show both. Design section
  17.3.
- **Eleven School pages are read from their own text and not from OCR** (December 30, 2026, S9-E).
  The plan sends page 1 of the 11 months of fact 15 to OCR. Their text layer holds every digit that
  the page draws, but in several words, welded to the next column or painted twice (MSCH-Q49,
  MSCH-Q25). OCR had 34 numbers under its confidence limit or with points for commas, and it
  missed five dashes. The text gives all of them, and all sums hold but the four that
  May 2018 prints wrong (MSCH-Q50). The two were compared once: all 1,578 numbers have the same
  digits and sign. The 11 paid envelopes stay in the archive bucket, and no record names one.
  The six Use and Occupancy sums of April and November 2016 pass with no acknowledgment.
  `test_each_inventoried_school_edition_parses` and
  `test_the_use_and_occupancy_sums_of_april_and_november_2016_need_no_acknowledgment` in
  `tests/test_held_reports.py`. Design section 5.3.
- **A column may declare that its numbers print in pieces** (December 30, 2026, S9-E). Decision 12
  leaves `12, 345` unreadable, and `docs/plans/step-02.md` leaves the join to a new decision once a
  page prints the form. Seven School months print 90 such amounts. `NumberFormat.pieces` is
  `Pieces.REFUSE` by default, so the 55 inputs of step 2's probe and the released tables read as
  before. The School's columns declare `Pieces.JOIN`. There the words are one number when together
  they are one comma-grouped number and one of them alone is not, so `12 345` stays two words. Each
  joined amount is in a sum that holds or in a percent that agrees. A choice of the build that the
  owner may overturn.
  `test_a_number_in_pieces_reads_as_it_prints_where_its_column_declares_them` in `test_lex.py` of
  the kit. Design sections 2.1 and 3.1.
- **Two columns may touch** (December 30, 2026, S9-E). `lanes_from_extents` joined any two numbers
  that overlap. In five of the 11 months the widest numbers of two columns do. A number now joins a
  column where they share more than 0.3 of the narrower. The 11 pages share at most 0.257 between
  columns, and the other 281 collections reports at least 0.361 within one. No lane, cell or label
  of those 281 moves. `test_two_columns_whose_widest_numbers_touch_are_two_lanes` in
  `test_columns.py` of the kit. Design section 3.1.
- **An amount is cut from the percent welded to it** (December 30, 2026, S9-E). `split_numeric_runs`
  cuts `6,962,27288.46%` after the last whole group of three digits (MSCH-Q49).
  `test_a_percent_fused_to_the_amount_before_it_splits_off` in `test_lex.py` of the kit. Design
  section 3.1.
- **A second print of a label may lack its colon** (December 30, 2026, S9-E). `dedupe_overprint`
  took TAX over `TAX:` for two words, so June and September 2016 printed `TAX TAX:` (MSCH-Q25).
  `test_a_label_printed_again_with_its_colon_apart_or_missing_stays_once` in
  `tests/test_collections_common.py`. Design section 5.3.
- **One dash of August 2026 is zero** (December 30, 2026, S9-E). For the month, the miscellaneous
  line prints a dash, (68,436) for the year before and an increase of 68,436, so the dash is 0
  (MSCH-Q24), and it is published as 0. The dashes of September and October 2026 and of the earlier
  reports keep no value, since the plan names August alone. A choice of the build.
  `test_the_dash_of_august_2026_is_zero_by_its_one_rule`. Design section 5.3.
- **The old release read another file for five months** (December 30, 2026, S9-E). The City has
  replaced the School reports of 2021-01, 2021-06, 2022-06, 2022-12 and 2023-06. January 2021 has
  no other number. December 2022 has 16, resolved as `file_replaced` in
  `docs/evidence/resolved/collections_school.tsv`: what is left and the percent now read the
  revised budget (MSCH-Q48). The three Junes are now closes with accruals.
- **The comparison reads every cell of the old School release** (December 30, 2026, S9-E). The old
  release holds 21,272 cells of 142 reports. The three replaced Junes joined the comparison: 240
  cells print another number, and the close prints no column for 84, which the new rule
  `column_gone` counts. The old release ran 16 cells of April and November 2016 and of May and June
  2017 together with a second print or the column beside them, and 77,500,000 is one of them, where
  the page prints a budget of 7,500,000 for November 2016. `number_in` took the first of two numbers
  in one text, which hid two of the 16, and it now takes neither.
  `test_every_cell_of_the_school_reports_matches_the_old_release`.
- **June 2016's one budget column is the budget** (December 30, 2026, S9-E). The page prints FY2016
  BUDGET ESTIMATE, as the other reports of the year do, so its 15 cells are published as `budget`.
  The old release files them with the current estimates. The column's total is 954,413,000, and May
  2016 prints 937,576,000. A choice of the build. Design section 5.3.
- **The hotel fund and the beverage tax each have one key** (December 30, 2026, S9-E). The key of each
  changed with its form, so 54 figures of the fund and 23 of the tax were canonical under two keys. The
  56 reports of February 2020 to September 2024 now give HOTEL TAX the key `line=total_hotel_fund`, and
  the 18 of July 2016 to December 2017 give the beverage tax `line=total|tax=beverage`. No value, kind,
  parent or check changes. `test_a_line_has_one_key_in_every_report_that_prints_it` in
  `tests/test_collections_city.py`. Design section 5.3.
- **The City's failing sums had one blind read at the release** (December 30, 2026, S10-B). Release
  `2026.12.31` went out when `gpt-6.3-astra` had read each number of those sums once, and the rule asks
  for two reads. The root ran the second blind read on the same day, after the release. Over the 58
  reports and their 125 acknowledgments both reads give each of the 5,993 numbers. Two of them are one
  printed dash that is published as 0. No value and no acknowledgment changes. Design section 16.6.

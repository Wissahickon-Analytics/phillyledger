# Step 10: deviations from the design

What step 10 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact numbers refer to
`docs/plans/step-10.md`, and tests are in `packages/datadesk/tests/` unless a path says otherwise.

- **The catalog names a copy that no address serves** (December 30, 2026, S10-B). The City's address of
  the wage report of June 2024 now serves June 2026 (WAGE-Q10), and no record says where the old
  repo's copy came from. `[[source.held]]` gives its month, its sha256, the City's title and stamp,
  and what is known. No record that was there can say this: a `Capture` needs an address
  of the bytes and a `Mistitled` a listed one. The request asks for `sha256:<sha>`, the saved folder
  answers with its file of that sha, and page 1 must still print the month. The new refusal
  `held_sha_differs` refuses other bytes, whatever answers. The index line says `manual` and holds no
  URL. `test_held_bytes_of_another_sha_are_refused_whatever_their_page_prints` in
  `core/test_fetch.py`. Design sections 2.2, 3.2, 4.2, 6.3 and 11.4.
- **A source may name each of its pages** (December 30, 2026, S10-B). The slugs of the wage pages and
  of the realty transfer pages each have an odd one (WAGE-Q01, RTT-Q01), and realty transfer has no
  page of 2026, so `YEAR_MARK` cannot give them. `other_listing_urls` lists the later pages, oldest
  first. The order matters: a reused address stands on two pages with one stamp and one place, and the
  link read last wins, so the index line gets the newer report's title.
  `test_the_five_tax_sources_read_the_29_listing_pages` and
  `test_each_reused_wage_address_is_asked_for_as_the_newer_of_the_two_reports_it_names` in
  `tests/test_catalog_data.py`. Design section 3.2.
- **A tax title that names no period is skipped with a warning** (December 30, 2026, S10-B).
  `SkipReason` gets `names_no_period`, for the five series. `not_a_month_of_its_page` speaks of a page
  of one fiscal year, and `unrelated` would drop a renamed report with no word. All 185 titles name a
  period, so no saved page gives the warning. `core/test_titles.py`. Design sections 3.2 and 11.4.
- **The key of a report of whole years is its newest year** (December 30, 2026, S10-B). The design keyed
  a BIRT edition by its coverage of tax years. The plan keys BIRT, sales and residency by the newest
  year, which page 1 prints. `test_confirm_period_returns_the_period_that_a_tax_page_prints` in
  `core/test_fetch.py`. Design sections 2.2 and 6.3.
- **The period of the December 2023 scan is not confirmed by a reader** (December 30, 2026, S10-B). The
  evidence table said that the period reader runs on its OCR text (WAGE-Q15). The file goes to OCR
  whole, so the fetch indexes it with no printed period, as it does the QCMR's scans. Its record says
  what page 1 prints, read from the drawn page.
  `test_the_scanned_wage_report_needs_the_record_that_gives_it_to_ocr` in `core/test_fetch.py`. Design
  section 6.3.
- **A `$` opens the cell of the value after it** (December 30, 2026, S10-C, F015). The plan says a
  `$` between two amounts ends no run. That alone put the `$` of `75 $ 3,035,468` in the cell of
  the 75, since the two stand closer than the line is high, as 1,496 `$` of realty transfer and
  207 of sales do. So a `$` also starts a new cell, and the next value joins it however far off it
  stands. The 878 parses of the ten released tables are equal with the old rule and the new one.
  `test_a_dollar_word_between_amounts_keeps_the_run` in
  `packages/checkedtables/tests/test_lines.py`. Design section 3.1.
- **The row bound to the innermost open block wins its label** (December 30, 2026, S10-C, F030).
  `RowDef` keeps its fields. `within` already bound a part to its block, and what was missing is
  that the sector of the same name must not match inside it. Before this such a line always
  blocked as `ambiguous_row`, so no released row can change.
  `test_a_row_bound_to_its_block_matches_only_there` in
  `packages/checkedtables/tests/test_rows.py`. Design section 3.1.
- **Two policies choose one edition for a whole period** (December 30, 2026, S10-C). The rule of
  section 6.4 did not say whether a line that the chosen report lacks may come from another. It may
  not, so a year's lines and their total come from one report. `CURRENT_COLUMN` needs to know which
  column is a report's own, and the sales file of FY2010 to FY2014 binds five reports in one
  edition, so the edition's period cannot say. A table's own columns are those of the latest year
  it prints in the window. `select_canonical` takes `listed_at` and `series_of` as parameters with
  defaults, so no existing test changed. `tests/test_tax_vintages.py`. Design sections 2.2, 3.2
  and 6.4.
- **A table may be missing from a file, and may change its id between editions** (December 30, 2026,
  S10-C). `TableEntry.printed_on` and `TableEntry.series_id`, both None for every released table.
  `test_a_page_whose_title_names_a_table_that_no_parsed_table_holds_blocks` in
  `packages/datadesk/tests/core/test_check_run.py` and
  `test_tables_of_one_series_are_compared_though_each_edition_names_its_own` in
  `tests/test_series_checks.py`. Design sections 2.2 and 3.2.
- **BIRT and sales are read by one function** (December 30, 2026, S10-C). Both print one table on
  each page and must print each year of their title once, so `read_annual` of
  `core/tables/common.py` cuts, matches and assembles a page and holds the years, and each table's
  module gives it an `AnnualTable`. `tests/test_sector_taxes.py`. Design sections 5.2 and 12.
- **The first column of a yearly tax page starts where the labels end** (December 30, 2026, S10-C).
  `caption_printed` lost words that the page prints over ten columns, such as the `#` of
  `# Entities`. Section 2.1 asks that a column's regex match on the first printed line of its
  caption, and several matched a later one. The `#` stands up to 47 points left of the numbers that
  give the first lane, so `lanes_from_labels` starts that lane at the end of the widest label. No
  word changes its cell. The box of a blank cell is its lane's, so it starts further left on 39 rows
  that print no count. The growth rates of sales take the heading over them as their group.
  `test_each_fixture_page_cuts_the_cells_of_its_labeled_file` in `tests/test_sector_taxes.py` and in
  `tests/test_wage_residency.py`. Design section 5.2.
- **The right half of a BIRT page is optional** (December 30, 2026, S10-C, BSALES-Q54). The table of
  eras gave `two_halves` no optional column. The files of 2008 to 2018, 2009 to 2019 and 2018 to 2022
  hold an odd count of years, and the last page of each prints one half. `COLUMNS` of
  `tests/test_sector_taxes.py` holds a page of each kind to its columns. Design section 6.1.
- **The right half of a BIRT page of one year reads the left half in its row sum** (December 30,
  2026, S10-C). `taxes_add_to_total_prior` finds no column on the last page of three files, and a
  declared sum that reads nothing stops the gate. An era for each kind of page would give one file
  two check sets of one table name, which `run_checks` refuses. So each operand is a
  `FirstPresent` of the right column and the left one, and on such a page the sum repeats
  `taxes_add_to_total`. `test_each_fixture_page_passes_its_sums_with_no_finding` in
  `tests/test_sector_taxes.py`.
- **`datadesk acks migrate` moves no record of the tax families** (December 30, 2026, S10-C).
  `load_legacy_acks` refuses their old file, `config/layouts/collections-tax-details.yml`, as
  `legacy_bad_value`: it finds no fiscal quarter and no month in the id
  `collections_wage_tax_residency_2020_12`. No clause asks for a change to that shared loader. Each
  acknowledgment is written from the failure of the new check, and `docs/evidence/step-10/acks.tsv`
  lists each of the 14 old records beside the failure that has its residual. Design section 8.4.
- **A table may name the cells that no page prints** (December 30, 2026, S10-C, BSALES-Q38). No
  sales page prints a count of entities on the total or the FAMIS line, or a share on the FAMIS
  line, and 10 of 14 leave the count of the Motor Vehicle Sales Tax empty. `blank_cells` stopped
  each one. A `BLANK_CELL` note for each would be 52 records, and a sparse column would hide a
  count that the words miss, which no sum reads. `test_a_page_that_loses_a_count_blocks` in
  `tests/test_sector_taxes.py`. Design section 3.2.
- **The FAMIS percent line is below the body** (December 30, 2026, S10-C, BSALES-Q32). The plan
  withholds its row. Its percents stand in the columns of dollars, where the lexer refuses them,
  so to read a row that nothing publishes would open those columns to a percent. No check reads
  the line, and the old release held none of it.
- **The growth rates of 24 sales lines do not follow from the tax beside them** (December 30, 2026,
  S10-C, a choice of the build). On Total Retail and its 11 store types the report of FY2018
  prints the 48 rates of FY2017's report again, and 12 rates of FY2017's own report miss its tax
  columns. The kit has no relation for a growth (section 17), so no check says so. They are
  published as printed, with a note of the dataset. The other choice is to withhold the 60 cells.
- **Residency is two tables with a parse each, and does not use `read_annual`** (December 30, 2026,
  S10-C). Each page names every year of its file, and `read_annual` gives a page one year. The year
  of a column is part of its name, as of the edition's newest year, and the years printed over the
  columns are held to it. `test_a_page_whose_columns_are_of_other_years_blocks` in
  `tests/test_wage_residency.py`. Design section 6.1.
- **A page that is not the summary is held to the detail's columns** (December 30, 2026, S10-C,
  WAGE-Q51, Q54). The titles say no more than that one page is the Summary Page, so a page of a
  title not yet seen blocks and is not passed over. The 2023 file has no other page, so it passes
  with its summary alone. `test_the_2023_report_of_residency_passes_with_its_summary_alone` and
  `test_the_2022_report_of_residency_blocks_when_its_detail_page_gives_no_table` in
  `packages/datadesk/tests/core/test_check_run.py`. Design sections 6.1 and 13.
- **A difference may name a part of its operands** (December 30, 2026, S10-C, call 12). The summary
  prints the change in the nonresident dollars and no nonresident dollars, so the column is a
  difference of the combined tax with `dims` of nonresident. `Derived.dims` was for shares alone.
  `test_a_change_of_the_summary_is_a_part_of_the_change_in_the_combined_total` in
  `tests/test_wage_residency.py`. Design section 2.2.
- **The changes of a share are checked** (December 30, 2026, S10-C). Section 17.3 counted eight
  columns of the residency summary that no relation reads. `RowDifference` reads four of them, to
  a tenth of a point and rounding, and all 742 pass. The four changes in dollars stay unchecked.
  Design section 17.3.
- **A share of the detail that is not the ratio of its dollars is reported and does not hold the
  edition** (December 30, 2026, S10-C, a choice of the build). On two industry lines the shares of
  2020 are up to 0.2 points from the dollars beside them, in all three files that print them: 12
  cells. The `Ratio` runs at `WARN`, as that of `collections_city` does. The other choice is
  `BLOCK` with 12 more acknowledgments, which the plan does not count. A note of the dataset names
  the two lines. `test_the_shares_of_two_lines_of_2020_are_not_those_of_their_dollars` in
  `tests/test_wage_residency.py`.
- **The six transfer tables share one rows file** (December 30, 2026, S10-D). The forms print the
  same lines, so `data/rows/rtt.toml` serves all six, and `parse_context` takes the rows of a
  table's dataset beside those of the table. Weighed: six files that differ in one word, and a new
  field of `TableEntry`. No released dataset shares a rows file's name with another table.
  `tests/test_rtt.py`. Design sections 3.2 and 7.1.
- **The lanes of a transfer table come from its vertical rules** (December 30, 2026, S10-D, F019).
  A rule stands on each side of every column in all 252 zones. Lanes seeded from the body took the
  ZIP codes that head Center City for columns, and an `n/a` that prints at the left of its column
  moved one. `test_each_fixture_page_cuts_the_cells_of_its_labeled_file` in `tests/test_rtt.py`.
  Design section 3.2.
- **A wrong caption takes a `HEADER_MISPRINT` note** (December 30, 2026, S10-D, RTT-Q24). The plan
  names `PRINTED_PERIOD`, which gives a file another period than its listing and which the fetch
  reads. A caption with a wrong year is what `HEADER_MISPRINT` says. The notes number 13, on seven
  reports, where risk 7 of the plan names four. The other three are December 2018 and March and
  December 2019. Each note names the amounts of other reports that prove its year.
  `test_the_wrong_years_over_the_year_to_date_of_august_2020_need_their_notes` in
  `tests/test_rtt.py`. Design section 3.2.
- **`split_zones` returns no finding** (December 30, 2026, S10-D). The page it cuts knows its form
  only after the cut, so `parse` gives the finding of a page that names none. A page with no zone
  and no list of top transactions gives it too. Design section 3.2.
- **A 25th sum of realty transfer takes an acknowledgment** (December 30, 2026, S10-D). Fact 14 of the
  plan counts 24 and calls a miss of a few dollars rounding. The dollar sums take the kit's bound of
  half a dollar for each amount, as those of the other tax tables do, and under it Total
  Residential of June 2016 fails. Page 3 prints it as 32,017,942 under Difference, 2 over its three
  lines. Weighed: a flat bound under 3 for the sums of a section, which would pass a digit misread
  by 2 dollars in any of them. The counts are exact.
  `test_three_amounts_may_miss_their_total_by_1_dollar_and_not_by_2` in `tests/test_rtt.py`.
- **Two of the 13 old realty transfer residuals are of another sum** (December 30, 2026, S10-D). For
  the location table on page 1, the old release has 66,632 for the prior tax of December 2021 and
  2,321 for the change in tax of September 2022. Each is the total less every line. Ours are the
  total less its two subtotals and Unclassified, 66,631 and 2,323, and rounding makes up the rest.
  `docs/evidence/step-10/acks.tsv` gives ours beside each old record.
- **A prior year of realty transfer meets 3,571 earlier cells** (December 30, 2026, S10-D). Fact 10 of
  the plan has 2,305 equal and 221 that differ. `compare_editions` finds 3,308 and 263, since a zone
  has one name in every form, so a month of 2020 meets the grid of 2019. 173 of the 263 are in the
  five reports from September 2024. The report of March 2018 prints the tax of July 2016 to
  March 2017 for Industrial and for Office Bldgs, hotels and garages each on the other's line. The
  three quarterly reports of those months add to what March 2017's own report prints. Both are
  published as printed, and the report of March 2017 is the canonical one.
  `test_last_years_cells_meet_this_years_prior_columns` in `tests/test_held_reports.py`.
- **The repeated quarter is 1,064 checks, not 1,176** (December 30, 2026, S10-D). Fact 8 of the plan
  counts the 112 cells of the voided lines too, whose dashes keep no value and which no check reads.
- **`dedupe_overprint` drops a piece that has letters, and keeps a mark that a joined label and its
  copy both print** (December 30, 2026, S10-E, WAGE-Q43). It moved to `core/tables/common.py` as the
  plan says. Page 3 of January 2016 lost the `&` of `Nursing & Personal Care Facilities`, as a piece
  of the joined `Nursing&Personal` that is dropped too. So no word is a piece of a joined label. The
  plan binds that page's total to the label `Total from Taxpayer p y Database (TIPS)`, which the
  page does not show, so the `p` and the `y` over `Taxpayer` are pieces like any other. The 804
  cached pages of the City and School collections give the same words with the old rule and the new
  one. `test_a_piece_of_a_label_is_dropped_and_a_mark_under_a_joined_one_stays` in
  `tests/test_wage_industry.py`. Design section 5.3.
- **`period_kind` takes no notes** (December 30, 2026, S10-E). It gives no way to say which note it
  used, and an unused note blocks. So `parse` corrects the captions of the four taxes from the
  `HEADER_MISPRINT` notes of the page first, gives `period_kind` the first one, and holds the year
  over each. Such a note names the whole caption, as `Oct-Dec 2023` for `Oct-Dec 2022`.
  `test_a_note_corrects_the_caption_that_the_window_is_read_from` in `tests/test_wage_industry.py`.
  Design section 3.2.
- **Four more tables print wrong captions over their taxes** (December 30, 2026, S10-E, WAGE-Q31, a
  choice of the build). The dossier names the scan of December 2023 alone. Table 2 of December 2022
  prints `Oct-Dec 2023` to `2020` and Table 2 of December 2025 `Oct-Dec 2026` to `2023`, each year
  one too late. Table 3 of August and of September 2014 is titled `Calendar Year to Date` and prints
  the month, as `Aug 2014`. The FAMIS totals stand under the right captions in other reports, and
  each note quotes them. So the cells publish under the window and the years of the title and the
  file.
- **The four sums of March 2022 are acknowledged as the City's own split of U of Penn** (December 30,
  2026, S10-E, WAGE-Q46, a choice of the build). In both tables the lines of Education fall short of
  its total, and the lines of Health and Social Services exceed theirs by as much: 15,976,557 for the
  year to date, and 10,242,534 and 10,242,533 for the quarter. Each page notes that U of Penn's
  revenues are "allocated between college and hospital based on historical data". So each reason
  quotes the note and calls two different splits the likely cause, since the page does not say so.
  One record holds the two sums of a table.
  `test_the_acknowledgments_cover_the_four_sums_that_fail_and_no_other` in `tests/test_wage_names.py`.
- **A growth is dated by the taxes it divides, not by its own caption** (December 30, 2026, S10-E, a
  choice of the build). 47 tables print the three growth years one too early, such as the three
  tables of April 2016, and 15 more print a wrong year over the annual growth or the difference.
  Each of the 64,800 growths of the 300 tables was computed from the taxes beside it. Each is what
  taxes within half a dollar of the printed ones give. In four the printed taxes themselves give
  another tenth, as in Unclassified Accounts of March 2021, which prints 1682.4% where they give
  1,682.34%. The dataset says in a note that a growth follows from its taxes. The other choice is a
  note for each caption.
- **The parser reads the heading over the three growths** (December 30, 2026, S10-E). `ColumnSpec.group`
  is the kit's way to put a heading over several columns in each caption, and it reads none of the
  300 tables right. It needs rules that bound the heading's own columns. 220 pages rule off all nine
  columns together, 78 the labels alone, and the two pages of the scan have no rules. So 235 captions
  take `3-Yr Annualized Difference` too, and 65 tables stop. The parser takes the words over the
  lanes of the growths instead, and the kit stays as it is. The change moves the 900 captions of
  growths and nothing else. `test_each_fixture_page_cuts_the_cells_of_its_labeled_file` in
  `tests/test_wage_industry.py`. Design section 6.1.
- **`July-September` over `Jul - Sep 2021` is a quarter** (December 30, 2026, S10-E, WAGE-Q20,
  WAGE-Q24, a choice of the build). Table 1 of September 2021 names months and no year to date, and
  its captions do not say FYTD. September 2024 prints the same title over FYTD 2025, and there it is
  the fiscal year to date. The two windows hold the same three months, so the amounts are the same.
  The other choice is to call it a year to date, against its captions.
- **The parser cuts apart captions that a page prints with no space between them** (December 31, 2026,
  S10-E, found by the root). Table 3 of September 2014 prints `2012(September` and `14-11)(September`,
  and three captions published garbled. The captions of the other 299 tables do not change.
  `test_captions_that_the_page_prints_with_no_space_between_them_are_read_apart` in
  `tests/test_wage_industry.py`.
- **The tests of the wage reports have files of their own** (December 30, 2026, S10-E). The plan puts
  clause P1 in `tests/test_tax_names.py` and N1 in `tests/test_held_reports.py`. Three layers were
  written at once, so both are in `tests/test_wage_names.py`, under the names of the plan.
- **P1 holds the value, unit and year of each release row, for wage by industry and realty transfer**
  (December 31, 2026, S10-E, from the review). The test compared printed text alone, so it missed
  37,584 cells of wage by industry and 4,336 of realty transfer that the old release gives another
  year. It dates each growth by its report and a quarter after June by its calendar year. It also
  gives no value to 153 dashes that we publish as zero, and it holds the 1,176 quarter totals of the
  monthly grid, which we leave out. `docs/evidence/resolved/wage_industry.tsv` and `rtt.tsv` list
  each cause with its count, in a new column `field`. The old release gives every cell of a column of
  a table one year. So a baseline takes one line for each table, `value_year`, with the year of each
  column. Its number is always the one its text prints, so no value is stored. Weighed: a year beside
  each of the 170,276 cells.
  The second round added the unit: 9,380 counts of realty transfer are `transactions` here and
  `count` there, and every other unit is the same. It also holds a dash to zero and a cell that the
  old release leaves out to its own print, and the page that a cause cites must show the cause.
  `test_every_cell_of_the_archived_reports_matches_the_old_release` in `tests/test_wage_names.py` and
  `test_every_cell_of_the_archived_transfer_reports_matches_the_old_release` in
  `tests/test_tax_names.py`.
- **The panel reads 109 growths of the scan of December 2023** (December 31, 2026, S10-E, WAGE-Q15,
  from the review). OCR read 95 of them under the floor of confidence and read the point of 14 as a
  comma. The build gave each a record with no value, and hard rule 4 gives them to the panel, so
  batch 8 holds the 109. The rule publishes the 95 as uncertain and leaves the 14 blank. It takes no
  value from a model's read of a percent, since `parse_read` knows no percent sign, so each of the 95
  stands on OCR's read alone. A change of that is a change of the rule, which is the owner's (stop 7
  of the standing go), and a later release can replace each record under its id.
  Batches 4 and 6 also hold each sure number that every other report prints otherwise. Batch 8 leaves
  out the 384 taxes that this would add, since later reports restate the taxes (WAGE-Q47) and every
  sum of the scan passes. The other choice is to read those too, in 20 more calls for each model and
  run. The batch has no page of its own, since `panel page` would list each restated tax as a figure
  that another report prints otherwise, and the records give each grade.
  `test_the_eighth_batch_is_each_growth_that_ocr_left_unread` in `tests/test_panel_reads.py`, and
  `test_the_records_of_december_2023_are_what_decide_prints` in `tests/test_panel_release.py`.
  Design section 16.6.
- **A panel record's id names the window of its table** (December 31, 2026, S10-E). The report of
  December 2023 prints one row in two windows, so two records took one id. No table of an earlier
  batch has a window, so no earlier id changes. `_new_id` in `core/panel/rule.py`, and
  `test_the_panel_records_are_the_rule_s_and_no_other` in `tests/test_panel_release.py`.

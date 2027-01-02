# Step 12: deviations from the design

What step 12 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact numbers refer to
`docs/plans/step-12.md`.

- **No supplemental report is indexed by hand** (January 1, 2027, S12-B). The design had FY2003 to
  FY2006 come from held copies and the City's old `/reports/pdfs/` address, and had FY2007 to FY2009
  not found. Feed `151831` lists all 23 reports, FY2003 to FY2025 (fact 1), so the source
  `supplemental` is one catalog entry like that of the Budget in Brief. The quirks SUPCAP-Q02 and
  SUPOP-Q38, years that the old repo lacks, are facts of that repo and lose their lines in
  `coverage.tsv`. `test_supplemental_title_reads_the_23_titles` reads the feed's titles. Design
  sections 6.3, 13, 15, 16, 16.1, 17.3 and 18.
- **A supplemental title in a new form warns** (January 1, 2027, S12-B). A title that opens with the
  report's name and does not end in one `FY<YYYY>` is `NAMES_NO_PERIOD`, whose skip `plan_watch`
  reports, and not `UNRELATED`, which is silent. The reason was of tax pages alone. No member is
  added. `supplemental_period` reads the cover, and shares with `bib_period` the rule that all the
  years of page 1 must be one. Design section 3.2.
- **Capital statements print a fund banner** (January 1, 2027, S12-B). SUPCAP-Q12 said that they
  print none. A banner stands over every title of the 11 held copies (fact 4), and the list of
  statements reads the fund of each capital activity and prior year statement from it. No section of the design names
  the quirk.
- **The list of statements is written by a module of the tests** (January 1, 2027, S12-B). Step 11
  kept no script for its `pages.tsv`, and this list is made twice: on the held copies, and again on
  the City's files. So `tests/supp_reports.py` writes `files.tsv` and `pages.tsv`, and
  `test_the_list_is_what_the_contents_page_says` reads the archived reports with the same functions.
  It uses no table parser, since the later layers hold their parsers to the list. A run on the 11
  held copies gives the 512 published statements of fact 3, and 126 encumbrance statements. Three
  differences from the contents pages stand, all as printed: FY2015 pages 36 and 82, and FY2025
  page 81 (SUPOP-Q48 to Q50). No design section changes.
- **The City's files are archived, and the 11 held copies are theirs** (January 1, 2027, S12-B). The
  plan was written from held copies and left open whether they were the City's files.
  `docs/evidence/step-12/files.tsv` gives both shas of each, and `test_the_index_holds_the_23_reports`
  holds the index to it. Design section 16.1.
- **The list of statements holds 1,069 published ones, and five reports are pinned** (January 1,
  2027, S12-B). The 12 new reports add 557. The list gains one fund, the Parks &
  Recreation Program Facilities Fund of FY2012, and files a page that prints no captions when its
  schedule and its title are those of the page before (FY2019 page 82, SUPOP-Q72). What the City
  prints otherwise in FY2006, FY2013, FY2015, FY2019 and FY2025 is pinned in `PRINTED_SO`.
  `test_the_list_is_what_the_contents_page_says` now runs once for each report, since the whole takes
  about four minutes. No design section changes.
- **Five facts of the plan do not hold for the 12 new reports** (January 1, 2027, S12-B). The capital
  subtotal leaves out the reporting year in FY2006 and FY2016 too. Merged is subtracted in the prior
  years' activity of FY2019, and not added as from FY2015. The Grants agency statement of FY2018 has
  six columns. U+2010 is a minus in four amounts, and not in percents alone. More captions name a
  wrong year than those of FY2022. `docs/evidence/step-12/eras.md` has the pages, and the layer that
  reads each table takes it from there. The eras of design section 6.1 change with that layer.
- **FY2010 Water needs no grammar of its own** (January 1, 2027, S12-C). Design section 5.2 had a
  rule for a bold line with values, `_BOLD_PARENT`, in `GRAMMAR_WATER_FY2010`. The bold lines of
  page 77 are its banner and its three category headings, and none holds a value (fact 9). So one
  grammar reads all 14 statements, and the third clause of the step's check is settled by the three
  checks that fail on two printed increases. `test_fy2010_water_fails_three_checks_on_two_cells` and
  `test_the_bold_lines_of_fy2010_water_are_headings_above_their_rows`. Sections 5.2, 6.1, 11.3, 13,
  17.1 and 17.4. SUPOP-Q21 is a fact of the old repo and loses its line in `coverage.tsv`.
- **A statement's schedule names its table** (January 1, 2027, S12-C). The design kept the schedule
  as evidence and split a report by its titles, and four titles of the held reports name another
  table (fact 5, SUPOP-Q47). `test_the_schedule_names_the_table_and_the_title_does_not`. The plan
  gives the revenue table one layout. It has two eras, since FY2010 page 82 prints no "Original" and
  no "Final" (SUPOP-Q53), and one caption pattern for both forms publishes the caption of every
  other page without the word. No page of FY2010 prints `Prior Year`, so that caption leaves the design.
  Sections 5.2 and 6.1.
- **A revenue row keeps each heading over it** (January 1, 2027, S12-C). Its key had `category`,
  `department` and `label`. It gains `tax_group`, `tax`, `source_group` and `source`, as the plan
  asks. `source` is a call of the build, for "Philadelphia Gas Works:" on FY2010 page 22, which
  stands under "Other Governments:". A name that the registry lacks is BLOCK and not WARN, since
  the key needs its id. Sections 5.2 and 7.1.
- **A dash is zero in a money column** (January 1, 2027, S12-C). SUPOP-Q24 said that it has no
  value, from the old repo and not from a page. On the 14 statements of FY2010, 518 of 520 sums hold
  exactly, and 168 of those add a dash as zero.
  `test_a_dash_is_zero_in_a_money_column_and_no_value_in_the_percent`. Section 5.2.
- **The gate holds a file to the statements its record lists** (January 1, 2027, S12-C). Design
  section 18.3 gave `ExpectedTables` the instances of the contents page, and the plan names each by
  its schedule and fund. A `Table` holds no schedule, so `TableEntry.listed_as` takes the table and
  its cut, whose header prints it. `instances` also lists a statement that a page prints and the
  contents page leaves out, as in FY2025 (SUPOP-Q50). A table that is the same statement as an
  earlier one blocks as unlisted. No finding named it before.
  `test_a_missing_statement_and_an_unlisted_one_block`, `test_a_statement_read_twice_is_listed_once`
  and `test_no_released_table_is_listed`. Sections 2.2, 3.2, 5.2 and 18.3.
- **Four acknowledgments cover the twelve failures of FY2010** (January 1, 2027, S12-C, a choice of
  the run). Each names one cause. Three increases of the General Fund print a dash where their
  actuals differ, which three totals over them add as zero. Its total of other funds is 86,590,851.15
  over its parts, and its grand total carries both faults. The fourth is a total of Water that leaves
  out Witness and Jury Fees, 1,427.00. The first three are `source_arithmetic` and the fourth is
  `source_omission`. `test_each_old_difference_is_settled` finds the six differences of records 14 to
  19 of the old repo among them. No design section changes but the count in 5.2.
- **Three counts of the plan change** (January 1, 2027, S12-C). FY2010 prints 502 valued rows of net
  revenue, not 503 (fact 17), and 3,002 printed cells, not 3,003 (the table of fact 3). The one more
  of each is the heading of page 53 with its lone dash (SUPOP-Q56). Of the 14 grand totals, 4 add
  category totals alone, 3 add category totals and rows, and 7 add rows alone, not 4, 2 and 8 (fact
  14). `test_every_grand_total_adds_its_category_totals`. No design section changes.
- **A percent column with no budget to divide by warns** (January 1, 2027, S12-C, decision 73).
  `check_all_missing` blocked every check whose results on a table all miss an operand. FY2010 page
  73, the Wage Tax Reduction Fund, prints a dash for every budget and every percent, and that one
  finding stopped the edition. `Ratio` gains `zero_bases`, the columns that must be zero beside its
  denominator. The finding is now WARN for a `Ratio` that names some, when each row prints a dash for
  it and all of those budgets are zero, and BLOCK in every other case. The net revenue names the
  original and the final budget, and no other check names any, so no released table can take the
  warning. The dashes of the budgets are zero by the column's rule, so the check looks at the value
  and not at the kind of cell. Only a heading that prints nothing in the check's columns is passed
  over, since a budget beside a heading is a budget too.
  `test_a_ratio_whose_every_row_is_a_dash_over_a_zero_budget_warns` and the four tests after it, and
  `test_an_original_budget_on_page_73_blocks_though_every_sum_holds`. A gate carries its BLOCK
  findings alone, so its text does not print the warning. Decision 74 adds a second case, below.
  `test_the_statements_whose_dashes_for_percents_warn_are_the_ones_listed` names each table that
  takes the warning. Sections 3, 5.2 and 8.2.
- **U+2010 is a dash, and a minus where it touches a number** (January 1, 2027, S12-D). Decision 15
  adopted the dash, and the kit refused it until now: FY2013 to FY2019 and FY2021 print it in place
  of "-". A U+2010 that stands under 0.5 of a point before a number, in the cell of a column that
  reads a number, is its minus. That is call 5 of the plan, a choice of the run. Eleven value cells
  print one (SUPOP-Q77), and no id, label or caption changes. `test_released_fixtures_read_as_before`
  pins the lines and the lanes of every word fixture of the thirteen released datasets, and the 989
  pins are equal before and after. Written with U+2010 as "-" in every word, 38 of them change.
  `tests/test_supp_hyphen.py` reads the two percents of FY2021 pages 15 and 18. Design sections 3.1,
  16 (decision 15) and 16.3.
- **A statement that prints no grand total blocks** (January 1, 2027, S12-D). A page whose schedule is
  not read falls out of its statement, and the rows that stay can still add up where no total is
  left to miss one. `no_grand_total` names such a statement.
  `test_a_statement_that_prints_no_grand_total_blocks`. One of the 298 statements prints none, FY2019
  page 62 (SUPOP-Q83). Section 5.2.
- **A record can say that a statement prints no grand total** (January 1, 2027, S12-D, a choice of
  the run). FY2019 page 62 stops at "Total Taxes", so its `no_grand_total` is a fact of the page, and
  no acknowledgment can cover a finding. `ExpectedTables` gains `no_total`, a statement and its
  reason as in `absent`. The gate drops the finding for a statement that it names. It blocks with
  `grand_total_printed` when a page prints the total after all, and the constructor refuses a
  statement that the record does not list, so the record cannot go stale.
  `test_a_statement_whose_record_says_it_prints_no_grand_total_passes` and
  `test_a_record_of_no_grand_total_blocks_where_the_page_prints_one`. The finding now names its
  statement by schedule and fund, as the two findings of the list do. Sections 5.2 and 18.3.
- **Two lists of one table of one file are refused** (January 1, 2027, S12-D). Two `expected_tables`
  records of one sha and one table made each other's statements unlisted. The loader now gives
  `records_two_expected_tables`. Section 3.2.
- **A folio out of step names both statements** (January 1, 2027, S12-D). One of the two is wrong, and
  the finding of `tests/supp_reports.py` named only the later. The texts that `PRINTED_SO` pins change
  with it. `test_the_list_and_the_contents_page_are_compared_both_ways`. No design section changes.
- **Nothing lifts a Sub-Total label** (January 1, 2027, S12-D). The design's `lift_subtotal_labels`
  was to move a "Sub-Total" that stands right of a source's label to the line below. No page of the
  23 reports prints one so. Two other faults stand behind what the old repo saw. On FY2017 page 17
  and page 19 of FY2006 and FY2007 each label stands one line over its values (SUPOP-Q18), and on
  three pages of FY2020 and FY2022 to FY2025 one label lies under another (SUPOP-Q84).
  `statement_lines` reads both, and warns.
  `test_a_page_is_read_as_it_is_labeled` holds FY2017 page 17 cell for cell. Sections 5.2, 6.1, 12
  and 13.
- **`split_statements` and `caption_findings` give back more** (January 1, 2027, S12-D). The first
  adds a WARN `repeated_page` for FY2015 page 82, which prints page 81 again and is read once. The
  second adds the ids of the HEADER_MISPRINT notes that it used, for FY2007 page 52 and FY2014 page
  47 (SUPOP-Q73). Section 5.2.
- **The lanes of a statement come from two readings** (January 1, 2027, S12-D). Right edges alone
  gave the General Fund of FY2015 more lanes than columns, since its dashes end left of its amounts
  (SUPOP-Q81). `statement_lanes` takes the spans of the numbers where the right edges do not give one
  lane to each column. `test_supp_years.py` reads a page of each kind. Section 5.2.
- **The grammar gains four kinds of line and two rules on headings** (January 1, 2027, S12-D).
  The four are a source with no department, a category with its
  own amount, a department with no category, and a department's line left of the open department
  (SUPOP-Q87, Q88 and Q92). A Sub-Total names its department where no heading does, or where the
  heading is another department's (SUPOP-Q90 and Q93). Each has a test on its page in
  `test_supp_years.py`. Sections 5.2 and 6.1.
- **A money column takes the decimals it prints** (January 1, 2027, S12-D). It asked for cents, and
  five amounts of the Housing Trust fund print none (SUPOP-Q85). Section 5.2.
- **`with_rows` is shared** (January 1, 2027, S12-D). A blank cell beside a label that wraps had no
  one line, and `lane_box` raised for it on four pages (FY2013 page 62, FY2020 page 53, FY2021 page 51 and
  FY2025 page 60), which would have stopped a release. The cut now keeps the joined lines, as that of
  the collections does, with the same function, moved to `core/tables/common.py`.
  `test_a_blank_cell_beside_a_label_that_wraps_has_its_lane_across_both_lines`. Sections 5.2 and 5.3.
- **A lane does not end halfway to the next** (January 1, 2027, S12-D). The "of" of "Percent of Final
  Budget Collected" stands mostly over the next lane on 14 statements. A lane that ends halfway to
  the next leaves columns unbound on about half of the statements, so the lanes stand, and
  `cut_statement` reads the captions again ("A caption is every word that its column prints", below).
  No design section changes.
- **The calls of the build about what a page means** (January 1, 2027, S12-D, choices of the run). The
  owner may overturn each. "Mayor's Office:" over the sources of "Managing Director Sub-Total" is the
  Managing Director (SUPOP-Q93). "Federal" on FY2011 page 52 is published under its category with no
  department, though FY2012 gives its amount to Revenue (SUPOP-Q87). "Chief Administrative Office" on
  FY2017 page 19 is a source of the Board of Revision of Taxes, as the page has it, though FY2018 prints
  its amount under a heading of that name. Of two labels in one place the one on top is published
  (SUPOP-Q84). A blank cell is published as null (SUPOP-Q99). "Recreation & Fairmount Park" is Parks &
  Recreation.
- **`restated.tsv` groups three causes** (January 1, 2027, S12-D). 1,255 prior actuals of the 22 pairs of
  reports do not stand on the same key with the same amount. 731 of them are a row that one report
  lacks and the other prints with no amount. They are one line for each report. The 114 lines of the
  Grants Revenue fund that gained their sources in FY2008 (SUPOP-Q92) are one line, and the 74 that
  print the prior actual of the report before again are one line for each fund. Each of those lines
  has the count and a hash of its sorted list, and the other 336 have a line each.
  `test_last_years_column_is_the_report_before`. No prior actual is redated or left out. No design
  section changes.
- **`old_release.tsv` has one line for a rule and one for a page that one release lacks** (January 1,
  2027, S12-D). Release `2026.08.02` holds ten of the 23 reports. Its 26,862 cells of net revenue
  have our values and years, but that a dash has no value there. It puts the 1,790 cells of the
  General Fund of FY2003 in the table of the revenues by source, and the comparison takes them from
  there. It holds nothing of the
  Water, Aviation and Water Residual funds of FY2020 to FY2023, and it reads FY2015 page 82, which
  prints page 81 again. In FY2015 and FY2021 it leaves out dashes that are U+2010. Each of those
  is one line with a count and a hash, and every other difference has a line of its own.
  `test_every_cell_matches_the_old_release`. No design section changes.
- **65 acknowledgments cover the 162 failures of 15 reports** (January 1, 2027, S12-D, a choice of
  the run). Each covers one cause, and its reason names the page, the sum and the difference. Two
  blind reads gave every number that the failures read as our words do. Of the 65, 32 are a cell
  that is blank, repeated or misplaced, 18 are a total that leaves out a line, and 15 are a sum that
  does not add. Causes that come back have a `root`: from FY2018 on, the total of other governments
  of the Grants Revenue fund leaves out Planning & Development, and the grand total counts it. An
  amount that no page explains is named so, as the 23,000.00 of FY2009 page 24. FY2003 to FY2005,
  FY2007, FY2008, FY2012 and FY2014 need none. No design section changes.
- **A percent column warns where nothing was collected** (January 1, 2027, S12-D, decision 74).
  FY2012 page 76 prints a budget of 136,000.00 and a dash for its actual and its percent, on its one
  line and its total (SUPOP-Q94), and the rule of decision 73 blocked the report. `check_all_missing`
  is now WARN also where every row prints a dash for the ratio, its numerator is zero, and its
  denominator and its `zero_bases` have a value. One case must hold in every row. The kit's public
  shape does not change, and no check of a released dataset names `zero_bases`.
  `test_a_ratio_whose_every_row_is_a_dash_with_nothing_collected_warns`, the two tests after it and
  `test_page_76_of_fy2012_warns_while_nothing_is_collected`.
  `test_an_original_budget_on_page_73_blocks_though_every_sum_holds` changed. It put an original
  budget on FY2010 page 73 and collected nothing, which now warns, so its page collects 1.00 too.
  Sections 2.1, 3.1, 5.2 and 8.2.
- **One old difference has another amount** (January 1, 2027, S12-D). The 15 records of the old repo
  for net revenue in FY2015 and FY2020 to FY2024 hold 19 differences, and an acknowledgment covers
  each of the 19. Record 8 says 6,885,366.96 for the prior actuals of FY2024 page 53, where ours is
  6,895,171.96. The sum of that record left out the 9,805.00 of the Mayor's Office on page 51.
  `old_records.tsv` gains the column `note` for it. `test_each_old_difference_is_settled`. No design
  section changes.
- **`percents.tsv` names each percent that is not its ratio** (January 1, 2027, S12-D). The percents
  are checked at WARN (call 12 of the plan), so a gate passes over them. 175 printed percents are not
  the actual over the final budget, and the file has a line for each. 110 print 0.00 beside an actual
  and a budget. 34 are a ratio that ends in 5 after the last printed digit, which the page rounds away
  from zero and the check counts as a miss, since a residual must stay under half a step. 19 are the
  percents of fiscal 2020 on FY2021 page 78. Nine totals print the sum of the percents over them, and
  three cells print an amount. The 454 that print 0.00 with no final budget are one line for each
  report, with their count and a hash. None is a reading of ours, and each is published as printed
  (SUPOP-Q100). `test_each_percent_that_is_not_its_ratio_is_listed`. No design section changes.
- **The columns and the checks of six tables have a module of their own** (January 1, 2027, S12-E).
  The design's 12.4 gave each module its columns. The three revenue tables print the same six and the
  three activity tables the same nine, so `supp_columns.py` holds both sets with their measures and
  checks. `supp_common.py` gains the steps from a statement to its table, in `StatementLayout`,
  `ReadStatement` and `StatementTable`, which the net revenue uses too. Each of its 298 tables has the
  cells it had. Sections 5.2, 12.4 and 12.5.
- **An activity statement has four eras and not one** (January 1, 2027, S12-E). The design had `seven`
  with two optional columns. Two more forms print fewer columns: the summary to FY2007 has five, and
  the Grants Revenue agencies of FY2018 have six (SUPOP-Q75). A check set names its columns for an
  era, so `CheckSet` gains `eras`, and a check of a column that the era does not print is not declared
  for it. `test_a_statement_is_read_as_it_is_labeled`. Sections 2.3, 5.2 and 6.1.
- **The kit reads `ERR` as it reads `#DIV/0!`** (January 1, 2027, S12-E). Six percents print it, all
  of agency statements of FY2003 to FY2009 (SUPOP-Q106). Each is `NotApplicable` with its text, as
  decision 15 has it. Section 3.1.
- **A class key holds no `class_group`** (January 1, 2027, S12-E). The plan keyed "Pension
  Contributions" by "100 Personal Services:" over it. Every report also prints the class as "100
  Pension Contributions" with no heading, in another statement or under another agency, so the group
  in the key would give one class two keys. The heading itself keeps `class_group`. Section 7.1.
- **One more agency is numbered** (January 1, 2027, S12-E). The plan knew "Zoning Code Commission" of
  FY2010 page 32. "Health" stands twice on FY2009 page 78 (SUPOP-Q114). A row that prints once under
  either takes no number. `test_the_agencies_that_a_statement_prints_twice_are_the_ones_listed`.
  Section 5.2.
- **The debt service of the Aviation fund has keys of its own** (January 2, 2027, S12-E, a choice of
  the run). FY2015 to FY2017 print "Director of Finance:" twice, and a failing subtotal of FY2016
  page 84 had a number in its key, which no acknowledgment may target. The second block holds only
  class 700, so its rows take `class_group=700 debt service` and the first block has the keys of every
  other report. The agency stays the one that the page prints. Three other ways were weighed: a unit
  that no page prints, a number on the second block alone, which still could not be acknowledged, and
  the Sinking Fund Commission, which the reports around these print over the same three classes.
  `test_the_debt_service_of_an_agency_printed_twice_has_keys_of_its_own` and
  `test_a_second_block_with_another_class_keeps_its_number`. Sections 5.2 and 7.1.
- **The banner's last "Fund" ends its name** (January 1, 2027, S12-E). `split_statements` took the
  words before the first, which read "General Fund - Budget Stabilization Reserve Fund" of FY2024 page
  33 as the General Fund. No banner of the net revenue prints the word twice, and none of its
  statements changes. Section 5.2.
- **A row with no label has a line** (January 1, 2027, S12-E). `lane_box` found the line of a blank
  cell by the words of the row's label, and a total of these tables can print none. It is now the line
  of the row's other cells. Rows with a label take the line that they took.
  `test_a_blank_cell_of_a_total_with_no_label_is_released_with_the_box_of_its_line`. No design section
  changes.
- **A caption is every word that its column prints** (January 2, 2027, S12-E). The kit gives each word
  of a caption to the lane that holds most of it, and a caption can be wider than its lane
  (SUPOP-Q57). That gave "Adjs" to the expenditures of the Water fund on FY2021 page 75 and lost an
  "of" or a "to" of other statements. The kit also dropped the "Total" over every "Obligations", since
  it reads a caption from the lowest line where its pattern matches. `cut_statement` now reads the
  lines under "(Amounts in USD)" again. Words less than half their height apart go together to the
  lane that holds most of them, and what stands left of the lanes is over the labels. So every word
  of those lines is in one caption or over the labels. A word over the next lane follows its own
  caption by 0.42 of its height at most (FY2003 page 11), and two captions stand 0.61 apart or more
  (FY2019 page 62). A page that does not say "(Amounts in USD)" blocks. The change is in the module
  and not in the kit, whose rule gives the captions of released datasets.
  `test_every_caption_names_its_period` and `test_a_page_in_another_unit_blocks`. Section 5.2.
- **The calls of the build about the five tables** (January 1, 2027, S12-E, choices of the run). Each
  is a choice that a later release can replace.
  - Amounts beside an agency's heading are an item of the agency, whether its subtotal adds them
    (City Treasurer, page 85 of FY2024 and FY2025) or not (Board of Building Standards, page 28 of
    FY2010 and FY2011).
  - FY2021 page 56 prints a class with no name. Its key is `line=unlabeled`, though page 52 gives
    the class 800 that amount more than the agencies' named classes add to.
  - The one agency of the HealthChoices and Water Residual funds is named in the reports that print
    no name, and the Director of Finance is named over his office in the Grants Revenue fund and in
    the Wage Tax Reduction fund.
  - "Total General Fund" of FY2020 page 11 has the key of the General Fund, and the two lines under it
    have `fund_group=general_fund`.
  - The appropriations of FY2018 page 43 are published as printed, 76,469,380.68, with no note, since
    no check fails on them (SUPOP-Q79).
  - Health of FY2003 and FY2009 is the Department of Public Health, Streets is the group that the net
    revenue uses, and each older name of an office is the office of today. `names.tsv` lists every one.
- **18 acknowledgments cover the 56 failures of the five tables** (January 2, 2027, S12-E, choices of
  the run). Each failure is a sum or a difference that the page does not give, in 11 of the 23
  reports: FY2009 8, FY2010 1, FY2011 9, FY2012 3, FY2016 6, FY2017 6, FY2018 2, FY2020 6, FY2021 2,
  FY2022 3 and FY2023 10. Each acknowledgment covers one cause and its reason names the page and the
  difference. Nine are a cell that is blank, repeated or of another line, six are a total that leaves
  out a line, and three are a sum that does not add. Two blind reads gave each of the 583 cells that
  the failures read as our words do. Three causes come back in a second report and have a `root`. The
  amounts beside "Board of Building Standards" on page 28 of FY2010 and FY2011 are those of class 500
  of the First Judicial District, and the checks count them as its own class. SUPOP-Q119 is
  new, for the causes that no quirk had. Section 5.2.
- **FY2012 stays blocked** (January 2, 2027, S12-E). `check_all_missing` stops `percent_obligated` of
  the Parks & Recreation programs fund on pages 77 and 78, where nothing was spent and every percent
  is a dash (SUPOP-Q94). The check names no `zero_bases`, and no acknowledgment takes the finding. The
  owner has the question. `test_each_table_passes_alone_in_every_report` fails for that report alone.
- **Cell counts of the plan change** (January 1, 2027, S12-E). The throwaway parse of fact 3 joined
  no split number, and 32 of its 55 counts for these tables hold. The largest changes are the
  agencies of FY2021, 4,211 and not 4,122, and of FY2025, 4,265 and not 4,205. The agencies of
  FY2010 print 4,369 and not 4,382, where stray dashes are left out (SUPOP-Q107). No design section
  changes.
- **`fund_totals.tsv` lists each total of a fund that two statements of one report print
  differently** (January 2, 2027, S12-E). The statements by class and by agency, the summaries and the
  revenues by source print 5,111 amounts that a fund's own statement prints too, and 107 differ
  (SUPOP-Q117). The file has both pages and both amounts of each, and each is published as printed.
  `test_two_statements_print_one_total_of_a_fund_but_where_listed`. No design section changes.
- **`other_percents.tsv` names each percent of the five tables that is not its ratio** (January 1,
  2027, S12-E). 142 of 16,356 are not, and the file has a line for each with what the page prints in
  its place: 92 print 0.00, 20 are rounded away from zero at a half, 16 are the sum of the percents
  over them, seven are the share of the original budget, four are the percent of the report before
  and three are the share that is left (SUPOP-Q118). Three more lines are a percent beside a heading
  with no amount (SUPOP-Q109). Each is published as printed.
  `test_each_percent_that_is_not_its_ratio_is_listed` of S12-D read every table of a report, so it
  now passes over the five. `test_each_percent_that_its_row_does_not_give_is_listed`. No design
  section changes.
- **A dash after an amount is the next column's where that prints nothing else** (January 2, 2027,
  S12-E). The comparison with the old release found it: the dash of the encumbrances of Procurement
  stands beside its final appropriation on FY2009 page 82 and FY2010 page 80, and the cell was
  published as blank (SUPOP-Q107).
  `test_a_dash_after_an_amount_is_the_next_columns_where_that_prints_nothing`. Section 5.2.
- **"Office of Director of Finance:" is a unit wherever it stands alone** (January 2, 2027, S12-E, a
  choice of the run). FY2012 page 58 prints it with no "Provision for Other Grants:" after it, and so
  does FY2009 page 75, the Wage Tax Reduction fund. Their classes were keyed by the agency alone. The
  same printed name has the same key in every report now. The one total of FY2012 stays the agency's, as every other report has one. Keeping the
  agency alone for that year was weighed: what stands under the name is the class 900 that the
  provision holds in the other reports, but the page does not say so.
  `test_the_finance_office_of_the_grants_fund_is_a_unit_where_it_stands_alone`. Section 5.2.
- **`old_release.tsv` covers the other five tables** (January 2, 2027, S12-E). Release `2026.08.02`
  holds them for the same ten reports, 50,840 cells in all. No amount of the two releases differs.
  Each difference is a dash, a unit, a fund, or a cell or a row that one of the two lacks. Five causes
  hold all but 226 of the 14,851 cells: a dash that we publish as zero, a percent with no unit, a
  blank that we publish as null, and the first amount or the row of a total with no label, which the
  old release leaves out. The comparison of S12-D read a blank that we publish as a cell that is not
  there. `test_a_published_blank_is_not_a_cell_that_is_not_there` holds the two apart now.
  `test_every_cell_matches_the_old_release`. No design section changes.
- **`key_changes.tsv` says where a class or an agency starts or ends** (January 2, 2027, S12-E). The
  three activity tables print no prior year, so one report is compared with the next by its keys. The
  file has 332 lines for the 22 pairs of reports. 267 are keys that one report prints and its
  neighbor does not. 65 are a key that moves, merges or splits, and each names the key that the
  other report has. `test_the_keys_that_change_are_the_ones_listed`, and
  `test_no_key_repeats_but_the_ones_listed` lists each row with an occurrence number. No design
  section changes.
- **`restated.tsv` covers the other two tables with a prior year** (January 2, 2027, S12-E). The
  revenues by source gain six lines and the summary of net revenues 31. Each amount that changes is
  named by the statement of the fund that changed, or by what the summary of the year before leaves
  out. `test_last_years_column_is_the_report_before`. No design section changes.
- **Twelve more differences of the old repo are settled** (January 2, 2027, S12-E). Seven of its
  records of the operating tables are not of the net revenue. Five of the twelve differences are
  acknowledged, and five are of the statements of encumbrances, which are not published. Record 3 has
  the last two, on FY2021 page 76. The FAMIS column adds up in our run. The other took the original
  appropriation plus the adjustments for the final one, and 17 of the 56 rows do not add up so (fact
  13 of the plan). `old_records.tsv` has 37 lines for the 28 records of these tables.
  `test_an_old_difference_is_settled_as_the_run_shows_it`. No design section changes.
- **The dataset has nine notes** (January 2, 2027, S12-E, a choice of the run). They say what a dash, a
  blank and a prior actual mean, what the reports print that is not published, and which printed
  numbers do not agree. Their counts are those of the evidence files, and `test_supp_notes.py` holds
  the two together. The FAMIS and adjustments columns of FY2021 are left out, since no page says what
  they hold (SUPOP-Q15). No design section changes.
- **Each total that a page prints is held to a row** (January 2, 2027, S12-E). The test of S12-D took
  a statement's categories from the rows that the parser kept, so a category total that the parser
  lost could pass. `test_each_total_that_a_page_prints_is_a_row_but_where_listed` reads the lines of
  the pages instead. 5,686 of them read as a total. The list has the 33 that are no total of a table, by
  cause. No design section changes.
- **Six misspelled names hold in the reports that print them alone** (January 2, 2027, S12-E). Four
  are of the net revenue, one is "Communtiy Development" over the agencies of FY2019 to FY2025
  (SUPOP-Q34), and one is "Office of Emergency Support and Services" of FY2006 page 46. A seventh
  report that prints one will block. `test_a_misspelled_name_holds_in_the_reports_that_print_it_alone`.
  No design section changes.
- **A Sub-Total with no source over it blocks** (January 2, 2027, S12-E). `_headed` raised an
  `IndexError` for it. It now gives `sub_total_without_sources`. No page of the 23 reports has one.
  `test_a_sub_total_with_no_source_over_it_blocks`. Section 5.2.
- **The value field of this dataset holds seven digits after the point** (January 2, 2027, S12-E, a
  choice of the run). Page 39 of FY2023 and of FY2024 prints the percent of the Interest Earnings of the
  Special Gasoline Tax Fund as 118.9588109 and 161.2443492 (SUPOP-Q120). A release's value field held
  six and rounds none, so the dry run stopped. `DatasetSpec.value_places` sets the digits for one
  dataset and is six by default, so the files of the 13 released datasets keep their bytes. A reader
  who joins the Parquet files of two datasets may have to cast the field. Three other ways were
  weighed. Seven digits for every dataset changes the bytes of every released file. Six digits rounds
  a printed number. Withholding the two cells also withholds two sound percents of the County Liquid
  Fuels Fund, because a withheld record names no fund and both funds print that row.
  `test_a_value_field_of_seven_places_holds_a_seventh_digit_and_refuses_an_eighth` and
  `test_two_cells_alone_need_more_digits_than_the_other_datasets_hold`. Sections 3.2 and 10.
- **The private release leaves FY2012 out while its gate is red** (January 2, 2027, S12-E). The dry run
  on top of release `2027.01.01` adds 178,995 rows of the other 22 reports, changes no row, and lists
  FY2012 as blocked (decision 7). `docs/evidence/step-12/release-operating.md` has the counts, and
  `test_every_edition_of_every_dataset_releases` holds the plan to them. Nothing is published. No
  design section changes.

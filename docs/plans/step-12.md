# Step 12: the supplemental reports

Piece 9 of `docs/queue.md`, on the full track, under the standing go and the lighter review rule of
December 29, 2026. The step's check, as design section 15 words it: "the 32 records are re-keyed or
replaced (FY23 p93 by the declared reporting-year `Except`). Every grand total has the category
totals as children. FY2010 Water passes `sections_add_up` or shows which side its bold line sits
on." Its head adds: a catalog entry and a title rule on the feed, six operating and three capital
tables, acceptance "per statement, not per family", and "the first difficult edition of the
operating statement (about 430 rows) is finished, with review, before the others start".

The plan was written on `main` at `d7525991`, with release `2027.01.01` live (thirteen datasets),
and revised on January 1, 2027 for Codex's review. Every number below was measured unless the
sentence says guess. The City's files were not downloaded then, so the probes read the saved feed
and the 11 copies that the old repo holds, with this repo's `PdfPlumberReader` and `page_lines`. A
throwaway parse cut the statements by their titles and bound each value to a column by its right
edge. Where a total has no label it took the shortest run of rows above that adds up, which only a
probe may do.
Scripts and prints are in `.cache/step-12/probe/`, outside git (`p01` to `p29`).

**What waited for the City's files.** Each fact below is of a held copy. S12-B then saved the City's
files. The 11 held copies are theirs, byte for byte, and `docs/evidence/step-12/eras.md` has what
the other 12 print (FY2006 to FY2009, FY2011 to FY2014, FY2016 to FY2019). Where it differs from a
fact, a relation or an era below, it wins.

**Two pieces, two releases, two datasets.** The report has two halves that share no row and no
check: Exhibit I, the operating funds, and Exhibit II, the capital budget. One piece would hold back
the operating tables until capital, the least known half, passes. Three pieces, with the revenue
statement first, would publish a dataset with one of its six tables. So piece 9a is one stack, S12-A
to S12-E, with release one, and piece 9b is S12-F, cut from `main` once 9a has landed, with release
two (call 1).

**FY2010 first, with a review of its own.** S12-C reads the Statement of Net Revenue of FY2010 and
no other report, and S12-D starts after Codex's review of S12-C. S12-D, the same table in the other
22 reports, could join S12-E, the other five tables, and save one review. The plan keeps them apart:
the sums of the revenue statement from FY2015 are not measured (fact 10), and the other tables build
on the helpers that those sums may still change.

## What the look found

1. **The feed lists all 23 reports** (probe 1). The group "Supplemental Report of Revenues and
   Obligations" of feed `151831`, as `phillyledger-held/qcmr-city/feed.json` saved it, holds 23
   documents, FY2003 to FY2025 with no gap, each titled `Supplemental Report of Revenues and
   Obligations FY<YYYY>`. So no year is indexed by hand, and design section 16.1 is out of date.
2. **The 11 held copies have a text layer** (probe 2): FY2003 to FY2005, FY2010, FY2015 and FY2020
   to FY2025, 111 to 128 pages, no `(cid:` word. Only pages of the City's seal, and the letter on
   page 9 of FY2010, have no word, so no page needs OCR. Their shas are in `p02_dump.txt`. Every
   cover prints `Fiscal Year Ended June 30, <YYYY>`, and `page1_text` gives it whole with the right
   year on 11 of 11. `bib_period` and `qcmr_period` refuse all 11 (probe 16).
3. **A report prints eleven kinds of statement, and nine are published** (probes 3, 9 and 25).
   Printed cells of the nine, dashes included, by the throwaway parse:

   | Table | FY03 | FY04 | FY05 | FY10 | FY15 | FY20 | FY21 | FY22 | FY23 | FY24 | FY25 |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | summary of net revenues (I-A) | 84 | 84 | 85 | 102 | 96 | 108 | 96 | 96 | 102 | 108 | 98 |
   | revenues by major source (I-D-1) | 198 | 198 | 198 | 198 | 204 | 222 | 210 | 210 | 222 | 222 | 221 |
   | net revenue, each fund (`-1`) | 2,657 | 2,696 | 2,554 | 3,003 | 2,845 | 2,933 | 2,927 | 2,919 | 2,957 | 2,981 | 2,915 |
   | summary of activity (I-B) | 71 | 71 | 71 | 119 | 112 | 111 | 112 | 112 | 119 | 126 | 126 |
   | fund by class (`-2`) | 575 | 568 | 534 | 584 | 602 | 601 | 623 | 623 | 629 | 657 | 647 |
   | agency by class (`-3`) | 4,099 | 4,139 | 4,336 | 4,382 | 4,115 | 4,159 | 4,122 | 4,057 | 4,088 | 4,229 | 4,205 |
   | capital summary (II-A) | 145 | 125 | 133 | 95 | 120 | 125 | 131 | 136 | 136 | 141 | 151 |
   | capital activity (II-A-1, II-A-3) | 5,401 | 5,522 | 5,711 | 4,907 | 3,589 | 5,202 | 5,094 | 5,693 | 5,451 | 5,821 | 6,008 |
   | prior years' activity (II-A-2, II-A-4) | 2,784 | 2,175 | 2,072 | 1,373 | 1,904 | 2,660 | 2,883 | 2,994 | 3,062 | 2,758 | 2,707 |

   That is 175,682 cells in 512 statements: 88,473 operating and 87,209 capital. The two encumbrance
   statements and the NOTE blocks of non-budgeted obligations are not published (SUPCAP-Q42).
4. **Funds.** A revenue statement prints for 11 funds in FY2003 to FY2005 and for 13 to 15 later.
   The Water fund is "Water Operating Fund" on its revenue page of FY2010 and "Water Fund" on the
   next page. "Communtiy Development Fund" heads the agency statement of FY2020 to FY2025
   (SUPOP-Q34). The capital statements do print a fund banner, against SUPCAP-Q12: "Capital Projects
   Funds", "Capital Improvement Fund(s)", and the Industrial and Commercial Development Fund.
5. **Titles lie, and the contents page does not** (probes 3 and 19). FY2003 prints "Statement of Net
   Revenues by Major Source" over Schedule I-D-2, the General Fund's full statement, pages 13 to 21
   (1,790 cells). FY2003 page 52, FY2004 page 53 and FY2005 page 51 print the agency statement's
   title over Schedule I-J-4, which is the encumbrance statement. FY2022 pages 88 to 98 print
   "STATEMENT OF 2021 CAPITAL BUDGET ACTIVITY" above "JUNE 30, 2022". FY2015 page 82 is page 81
   again, every word but the folio. Every report has a contents page that lists each schedule by
   fund, title and folio. It lists every published statement of the 11 reports, and it gives the
   right table for the four whose printed title names another. Two or three statements share a page
   only in FY2003 to FY2005 (SUPOP-Q03).
6. **Revenue captions** (probes 8 and 17). The 273 pages of the three revenue tables print nine
   caption forms, and none prints `Prior Year`. `Budget`, `Actual`, `Collected` and `(Decrease)` are
   on every page. `Original` and `Final` are on all but FY2010 page 82. The year before stands over
   the prior column as `Fiscal 2009`, as `FISCAL 2014` on 7 pages, and bare on 5 (FY2023 page 79).
7. **Other columns.** The activity summary has five to FY2005 and seven from FY2010. The two
   activity tables have seven, but the Water fund's agency statement of FY2021, pages 75 and 76,
   adds "FAMIS" and "Fd BAL/AP Adjs" (SUPOP-Q15). Capital activity has nine. FY2015 pages 92 to 98
   print a project number before them (`15030B`, SUPCAP-Q14), and page 112 of the same report does
   not. A percent prints bare to FY2010 and mostly with `%` later.
8. **Glyphs the kit does not read today** (probes 5, 6, 14 and 29, run in this worktree).
   - A lone U+2010 is the dash of FY2015 and FY2021, in 5,262 cells. `lex.py` and `lines.py` refuse
     it, though decision 15 is marked built. It is a minus in two cells, both percents of FY2021:
     `‐2.75` on page 15 and `‐435.43%` on page 18. The reader gives the glyph and the number as two
     words with no gap, and actual over final budget gives each. 257 more stand as close to a
     number, in schedule ids and the dates of captions (`Schedule I ‐ D ‐ 2`).
   - A mark is glued to an amount in the capital statements of FY2003 to FY2005 (17,
     `(1,006,627.00)(b)`) and once on FY2004 page 29 (`86,569.00***`).
   - Page 11 of FY2025 splits six bold amounts into pieces, two of them percents.
   - `N/A*` is the budget year of a capital summary row of dashes from FY2015. `parse_label` takes
     the `2` of `12-CENTER CITY TRAFFIC SIGNALS - PHASE 2` as a mark. On a landscape page the
     folio's digits stand in the margin and fall on value rows (FY2010 page 92).
   - A heading can end in a lone dash and hold no value (`Mayor's Office- Mural Arts -`, FY2010 page
     53), a cell can be blank with no dash, and a line of dashes can have no label (page 27). Page
     51 prints a leaked line, `type orig final thisyr per 45,618.00 dif`.
9. **FY2010 Water** (page 77, copy `b1fa884e`). Its only bold lines are the header and the three
   category headings, which hold no value and sit above their rows. No valued line is bold, so
   `_BOLD_PARENT` of design section 5.2 matches nothing. With the ordinary grammar every section
   adds up in four money columns. Two printed increases are wrong by 1,427.00, the Witness and Jury
   Fees row. The one of "Total Locally Generated Non-Tax Revenue", 31,838,826.21, fails its sum and
   its difference. The one of "Total Net Revenues", 3,266,306.10, fails its difference and passes
   its sum, since it adds the wrong one (records 15 and 19).
10. **The revenue statement's sums** (probe 10). In FY2003 to FY2010 every section adds up but two
    increases of FY2010, on pages 77 and 24, and the last line of the General Fund in FY2003 to
    FY2005, where the probe counts a wrapped total twice. From FY2015 the probe does not follow the
    lifted labels (SUPOP-Q18), so those sums are not measured.
11. **The activity tables' sums** (probe 12). FY2003 to FY2010 have no failing sum once facts 5 and
    8 are read. Later leads: a subtotal that prints a dash under 828,904.89 and 392,126.37 of
    encumbrances (page 25 of FY2022 and FY2023, SUPOP-Q28), Grants in five reports, Community
    Development in three, HealthChoices in FY2020, and the Car Rental Tax Fund of FY2021 (page 63),
    which prints obligations of `0.00` beside 7,000,000.00 spent. FY2020 page 11 prints a "Total
    Operating Funds" that leaves out the General Fund, in five columns.
12. **Capital** (probes 11 and 13). The summary's subtotal of the Capital Projects Funds adds every
    budget year in FY2003 to FY2015 and in FY2025. In FY2020 to FY2024 it leaves out the reporting
    year's row in four columns, so the `Except` is declared for five reports. FY2021 still misses by
    5,949.17 in three columns (record 31). The subtotals of capital activity from FY2015 are not
    measured.
13. **The 32 old records pin 43 differences** (probe 7): 25 in 21 records of the revenue statement,
    6 in 4 of agency by class, 1 in the activity summary, 2 in 2 of capital activity, 4 in 2 of the
    capital summary, and 5 in 2 of the encumbrance statement, which is not published. The probe
    finds 24 of the 30 records on published tables again. The `Except` explains record 32, and
    record 3 of FY2021 page 76 goes. With nine columns the 12 agency totals of pages 75 and 76 add
    up in all eight money columns, so its 365,040,550.73 was a page left out. Its 9,158.34 was
    original plus adjustments against final, which is no relation of the page: it misses on 17 of 56
    rows. Records 1, 2, 12 and 13 wait for the build.
14. **Grand totals' children** (probes 10 and 12, FY2010). Of the 14 "Total Net Revenue" lines, 4
    add category totals alone, 2 add category totals and rows, and 8 add no category total, since a
    small fund prints none. Of the 13 agency "Totals", 2 add agency totals alone, 6 class rows alone
    and 5 both. So a grand total's children are each category's total where the page prints one and
    its rows where it prints none.
15. **Last year's column** (probe 23, the summary of net revenues, by what each row is). The prior
    actual equals the actual of the report before on 11 of 14 rows of FY2004, 15 of 16 of FY2021,
    and every row of FY2005 and FY2022 to FY2025 that the report before prints. FY2004 restates
    three rows by ten cents. FY2021 prints 8,575,022,781.57 for the wrong total of fact 11, which is
    that total with the General Fund added. The General Fund is not restated: FY2020's "Total
    General Fund", 4,867,869,075.21, is FY2021's prior actual for "General".
16. **The old release** `2026.08.02` holds ten reports, FY2003 to FY2024, as 137,410 cells of the
    same nine tables (probe 15). It has no prior years' activity from FY2015 on and no FY2025.
17. **The first difficult edition** is the Statement of Net Revenue of FY2010: 14 statements on 25
    pages, 503 valued rows, six of the 32 records and the page of the third clause.

## How the tables are read

**Captions.** A layout is picked for each statement by the captions that its first page prints,
never by its year. The revenue tables have one, whose signature is `Budget`, `Actual`, `Collected`
and `Decrease`. Its two budget columns are original then final, and FY2010 page 82, which names
neither, agrees with the summary's two budgets of its fund. Of the two `Actual` columns, the one
left of `Collected` is the report's year and the one right of it is the year before. Each year over
a column must be the report's, or one less over the prior column. The rule holds on all 273 pages
(fact 6). The activity summary has `five` and `seven`, the agency statement `seven` and `nine`
(FAMIS), and capital activity `nine` and `ten` (the project number).

**Row keys.** The fund is in the instance. The old keys kept one heading above a row, and the new
ones keep each heading that stands open. The table counts the keys that repeat in the 11 reports
(probe 18). It leaves totals out, since the probe does not settle which heading an unlabeled total
closes. A total takes the key of that heading.

| Table | Key | Old | New | Where one still repeats |
| --- | --- | --- | --- | --- |
| net revenue; by source | `category`, then `tax_group` and `tax`, or `department` and `source_group` (`Federal:`, `State:`, `Other Revenue:`), then `label` | 109 | 0 | FY2015 page 82, every row, since it is page 81 again |
| agency by class | `agency`, `unit`, `class_group` (`100 Personal Services:`), `class` | 86 | 3 | FY2010 page 32 (2), FY2015 page 79 |
| fund by class | `class_group`, `class` | 0 | 0 | |
| the two summaries | `fund_group`, `label` | 0 | 0 | |
| capital summary | `fund_group`, `budget_year` | 19 | 4 | FY2015 page 91, which prints 2006 to 2009 twice |
| capital activity | `agency`, `category`, `project` | 18 | 4 | FY2005 page 67, FY2022 page 93, FY2023 page 98, FY2025 page 103 |
| prior years' activity | `agency`, `category`, `project`, `budget_year` | 3 | 1 | FY2024 page 120 |

A page that prints the words of the page before again is read once, with a WARN. The last line of
"Mayor's Office of Transportation" on FY2015 page 79 prints a class for its label and is the
agency's total: the fund's `Totals` is the sum without it. FY2010 page 32 prints "Zoning Code
Commission" over two agencies. Its two keys and the nine of capital take the kit's `Occurrences`,
which numbers the rows of a key that repeats and leaves every other key as it was. An acknowledgment
cannot name a numbered key, and no failure of the probes is on one of these rows.

**The General Fund of FY2020.** "Total General Fund" takes the key that "General" has in every other
report. FY2020's "General" and "Budget Stabilization Reserve" are its two children, each with a key
of its own that no other held report has.

**A dash is zero in every money column of every table and era.** Both dossiers say that it has no
value (SUPOP-Q24, SUPCAP-Q28), from the old repo's `CASES.md` and not from a page. The pages say
zero (probe 27, blanks counted apart):

| Table | Sums with no dash that hold | Hold with a dash as zero | Miss with a dash as zero |
| --- | --- | --- | --- |
| net revenue and by source | 3,625 | 1,664 | 149, all net revenue from FY2015 (fact 10) |
| the two summaries | 308 | 41 | 0 |
| fund by class | 527 | 298 | 12 |
| agency by class | 4,424 | 2,638 | 61 |
| capital summary | 42 | 84 | 1 |
| capital activity | 946 | 1,258 | 21 |
| prior years' activity | 2,625 | 1,737 | 14 |

To FY2010 3,170 sums hold with a dash as zero and 10 miss. From FY2015 4,550 hold and 248 miss. No
sum passes only because a dash has no value: the engine then gives `MISSING_OPERAND`, so 7,720 sums
would prove nothing. A blank cell has no value and is no part of a sum, so its columns are `SPARSE`.
Two departures:
- **A dash for a total over rows with values stays the pinned failure**, `MISSING_TOTAL` (SUPOP-Q24,
  Q28). Read as zero it would be a `FAIL` and publish 0 (probe 24). So each such total, the two of
  fact 11 among the held copies, takes a `[[dash_rule]]` of no value and an acknowledgment. A dash
  for a difference gets no such rule, since the relation would then be `MISSING_OPERAND` and block
  nothing. It stays zero, fails, and is acknowledged.
- **A dash in a percent column is no value.** Of 1,204, 807 stand where no final budget is, 326
  where the share is zero and 71 where it has a value, such as 3,060 percent.

**Relations across a row**, exact and BLOCK, by table and layout (probes 13, 21 and 26):

| Table and layout | Relation | Rows that hold | Rows that miss |
| --- | --- | --- | --- |
| the three revenue tables | increase = actual - prior actual | 5,715 | 48, all of net revenue |
| activity summary, `five` and `seven` | obligations = encumbrances + expenditures | 176 | 0 |
| fund by class | the same | 921 | 2 |
| agency by class, `seven` | the same | 6,381 | 3 |
| the last three, where the column prints | unencumbered = final - obligations | 7,598 | 0 |
| agency by class, `nine` | both, and expenditures = FAMIS + adjustments | 56 each | 0 |
| capital summary | obligations = expenditures + encumbrances | 285 | 0 |
| capital summary to FY2024 | merged = available - obligations, the sign turned from FY2015 | 257 | 0 |
| capital activity, `nine` and `ten` | final = original + adjustments; net available = final - not financed; obligations = encumbrances + expenditures; ending = net available - obligations | 23,008 to FY2024 | 20 of FY2025, net available |
| prior years' activity | ending = beginning - expenditures - merged, plus merged from FY2015 | 2,097 to FY2010, 4,610 later | 17, all later |

The 20 misses on FY2021 page 78 are one fault: on all 22 rows the page prints the percent and the
increase of FY2020 page 80 again. In FY2025 the capital summary's first column adds up to
5,547,110,000.00, the final authorizations of Schedule II-A-1, so merged is not checked there, and a
note says so. The percents are ratios at WARN.

**`ExpectedTables`** (design section 18.3). A `[[expected_tables]]` record of a report lists, for
one table, each statement as its schedule and fund, `"I-D-2 phl_fund_general"`, with `absent` and a
reason for one that the contents page lists and the report lacks. `TableEntry` gains `listed_as`,
which names a parsed table in that form. Beside `_no_table`, a listed statement that no parsed table
is gives BLOCK `statement_missing`, and a parsed table that no record lists gives BLOCK
`statement_unlisted`, so a report with no record blocks on each statement it parses. `listed_as` is
None for every table of the thirteen datasets, so no released family changes. The Budget in Brief
(BIB-Q75) is a follow-up. The loader takes a record only of a table that the catalog holds, so S12-B
writes `pages.tsv`, and each table's layer writes its records from it.

## The check, clause by clause

`tests/` is the folder at the root. "Bucket" marks a test that reads the archive bucket, which needs
the R2 variables of `.env` and skips in CI. The last owner of a clause settles it.

| # | Clause | Pull request | Test that proves it |
| --- | --- | --- | --- |
| C1 | The 32 records are re-keyed or replaced, FY2023 page 93 by the `Except` | S12-C (6 records, 6 differences), S12-D (15, 19), S12-E (7, 12), last S12-F (4, 6) | `test_each_old_difference_is_settled` in `tests/test_supp_old_records.py` (bucket): `docs/evidence/step-12/old_records.tsv` has a line for each of the 43 differences, with its record, column, residual and outcome, and the test finds the outcome in the run: a named failure with its acknowledgment, a declared sum that passes, a relation that the page does not print, or no published table. `test_the_file_settles_all_43_differences_of_the_32_records` passes from S12-F |
| | | S12-F | In CI, `test_the_capital_subtotal_of_fy2023_leaves_out_the_reporting_year` on page 93: the check declares `Except` of 2023 on four columns, whose children are the 22 rows of 2022 to 2003, 2001 and 1999, the merged column adds every year, the row of 2023 is published with its five values, and no acknowledgment is used. `test_the_capital_subtotal_of_fy2010_adds_its_own_year` on page 91, with 14 children, 2010 among them |
| C2 | Every grand total has the category totals as children | net revenue: S12-C for FY2010, last S12-D. By source, both summaries, fund by class and agency by class: S12-E. Capital summary, capital activity and prior years' activity, and the whole clause: S12-F | `test_every_grand_total_adds_its_category_totals`, one in each table's test file (bucket), compares the child keys of each statement's grand total with the rule of fact 14, and not the sum alone. S12-C's covers the nine pages of the General Fund of FY2010. In CI each table pins the child keys of one whole statement. For net revenue that is FY2010 page 77, whose grand total has three category totals. `test_a_dropped_category_fails_though_the_values_add_up` sets one of the three to zero, drops it, and the keys no longer match |
| C3 | FY2010 Water passes `sections_add_up` or shows the side of its bold line | S12-C | `test_fy2010_water_fails_three_checks_on_two_cells`, in CI on page 77: `sections_add_up` and `increase_is_actual_less_prior` on 31,838,826.21 and `increase_is_actual_less_prior` on 3,266,306.10, with their operands and the residual -1,427.00. Every other sum and difference passes. `test_the_bold_lines_of_fy2010_water_are_headings_above_their_rows` |
| P1 | A catalog entry, a title rule and a cover rule on the feed | S12-B | `test_supplemental_title_reads_the_23_titles`; `test_supplemental_period_reads_the_cover`, with a cover that matches its edition, one that does not (`period_mismatch`) and one that cannot be read (`period_unreadable`); `test_the_index_holds_the_23_reports` |
| P2 | Acceptance per statement: each of the nine tables passes on its own | S12-C, S12-D, S12-E, last S12-F | `test_each_table_passes_alone_in_every_report` in `tests/test_supp_gates.py` (bucket): each table of each report is checked with its own findings and its own acknowledgments, and passes. A report that waits for OCR is named there |
| P3 | The first difficult edition is finished, with review, before the others start | S12-C | `test_fy2010_revenues_pass_their_gate` (bucket). S12-D starts after Codex's review of S12-C |
| P4 | Every cell is compared with the old release on value, year and unit | S12-C, S12-D, S12-E, last S12-F | `test_every_cell_matches_the_old_release` in `tests/test_supp_names.py` (bucket), against release `2026.08.02` pinned by the sha256 of its manifest, as `tests/test_bib_statement_names.py` does. Cells match one to one by page, row and column, both ways, and every other pair is a line of `old_release.tsv` with its cause |
| P5 | A line has one row key through every report | S12-C, S12-D, S12-E, last S12-F | `test_last_years_column_is_the_report_before` (bucket), by instance and key, for the three revenue tables and the two balances of capital, apart from `restated.tsv`, which starts from fact 15. `test_the_keys_that_change_are_the_ones_listed` (bucket): for the tables with no prior column, `key_changes.tsv` lists each key that appears, ends, splits or merges between two reports that follow each other. `test_no_key_repeats_but_the_ones_listed` holds the table of keys above |
| P6 | Every caption names the period its column is published under | S12-C, S12-D, S12-E, last S12-F | `test_every_caption_names_its_period` (bucket), with a note for the titles of FY2022 pages 88 to 98. In CI: FY2010 pages 77 and 82 and FY2023 page 79; FY2015 pages 92 and 112; FY2021 pages 75, 76 and 63 |
| P7 | Every statement is the one its pages print | S12-B, each table's layer, last S12-F | `test_the_list_is_what_the_contents_page_says` (S12-B, bucket). `test_a_missing_statement_and_an_unlisted_one_block` (S12-C, CI), by fund and by schedule. `test_every_statement_is_on_its_pages` (bucket): fund, schedule and pages equal `pages.tsv` and the records |
| P8 | The released datasets do not change | S12-C, S12-D, S12-E, last S12-F | `test_no_released_table_is_listed` (S12-C, CI) for `ExpectedTables`. `test_released_fixtures_read_as_before`, in CI, with each kit change. The dry run of each release, and the root's comparison of label, period, proof and reading |

## Pull requests

Piece 9a is one GitHub stack, `step-12`, built with `gh stack`, and each layer builds on the one
below. Every `.tsv` is in `docs/evidence/step-12/`. Each layer also updates both dossiers,
`quirks.tsv`, `coverage.tsv`, `docs/design.md`, `docs/deviations/step-12.md` and `docs/progress.md`
where its facts change them, with new quirk ids from SUPOP-Q47 and SUPCAP-Q44.

**Acknowledgments.** Each is written from the failure of the new check, once both blind reads of
`gpt-6.3-astra` confirm the total and each operand on the page, a dash too (decision 62). Its reason
names the sum and its difference. Facts 10 to 13 and the relations above give about 110 failing rows
in the 11 held reports, so about 1,000 reads, and as many again for the 12 not held. All three
counts are guesses until the checks run.

**S12-A, `step-12/a-plan`.** This file.

**S12-B, `step-12/b-archive`. The 23 reports in the archive.** Waits for the go of "Needs his go".
Owns P1 and the list of P7.
- `data/catalog.toml` gains the source `supplemental`. `supplemental_title` in
  `core/listings/titles.py` reads `FY<YYYY>` as the year that ends on June 30. `supplemental_period`
  in `core/fetch.py` reads the cover (fact 2), and `PERIOD_READERS` gains it.
- It reads the saved files before it fetches them, and writes `files.tsv`: the sha of each, the sha
  of the held copy, pages, words, pages with no word, `(cid:` words and turned pages.
- **A scan stays out by the records that the two reports of 2007 used.** Before the fetch its
  `data/records/supplemental/<stem>.toml` gets a `[[word_source]]` with `source = "ocr"`, which also
  lets `_scanned` skip the cover. Each table's layer adds a `[[table_pages]]` for its table. Its
  parse is then `Waiting`, its gate gives BLOCK `ocr_missing` for each page, `plan_release` lists
  the edition under `withheld`, and `datadesk ocr` lists the pages for a later go. `datadesk check`
  exits 1 on it, as on each gate that stops today.
- Then `datadesk fetch supplemental --saved <folder>` archives the files and their index lines.
- `pages.tsv`: every statement of every report with its page, table, fund, schedule and place on a
  stacked page, from the pages, and checked against the report's own contents page.
- Files: `data/catalog.toml`, `data/index.jsonl`, `data/records/supplemental/`,
  `core/listings/titles.py`, `core/fetch.py`, their tests, `tests/test_supp_archive.py`, `CLAUDE.md`
  for the command. Design sections 15, 16.1 and 17.3 and decision 4 take fact 1.

**S12-C, `step-12/c-revenues-fy2010`. The Statement of Net Revenue of FY2010, all 14 statements.**
Owns C3 and P3, and C1, C2, P2 and P4 to P8 for them. It needs no kit change.
- `ExpectedTables`, in `core/records.py`, the loader, `core/tables/catalog.py` and
  `core/checks/run.py`.
- `supp_common`, as design section 5.2 signs it, with the changes that facts 5 to 8 ask for. A
  statement takes its table from its schedule and its columns where its title disagrees. A heading
  may end in a lone dash. A wrapped label is told from a department with no colon by its indent. A
  category banner that a continuation page reprints opens nothing.
- `supp_revenues.parse`, with one grammar, the keys and the captions above. `_BOLD_PARENT`,
  `GRAMMAR_WATER_FY2010` and the `Prior Year` signature leave the design (follow-up 97-5).
- The catalog holds the dataset from here. The other 22 reports do not pass their gates until S12-D,
  and no release is made before S12-E.
- Files: `core/records.py`, `core/checks/run.py`, `core/tables/catalog.py`, `supp_common.py`,
  `supp_revenues.py`, `shell/loaders/records.py`, `data/catalog.toml`, `data/registry/`,
  `data/rows/`, `data/records/supplemental/`, `data/acks/supplemental_operating/`, word fixtures,
  `tests/test_supp_common.py`, `test_supp_revenues.py`, `test_supp_gates.py`, `test_supp_names.py`,
  `test_supp_old_records.py` and the tests that pin the catalog.

**S12-D, `step-12/d-revenues`. The same table in the other 22 reports.** Owns its clauses for them,
and P8 for its kit change. It reads one report from FY2015 on before it writes the rest, and it
reads the reprinted page of FY2015 once.
- Kit: a lone U+2010 is a dash (decision 15). One that touches a number is its minus (call 5), and
  only inside the cell of a column that reads a number: `lex_cell` joins the two, and no word, line,
  label, caption or schedule id changes. A test reads `Schedule I ‐ D ‐ 2` and both percents.
- Files: the kit's `lex.py` and `lines.py` with their tests, and the data, records and tests of
  S12-C.

**S12-E, `step-12/e-operating`. The other five operating tables, and release one.** Owns its clauses
for them, and P8 for release one.
- `supp_by_source`, `supp_summaries` and `supp_activity`. The FAMIS columns are read and not
  published.
- Kit: a mark glued to an amount is a mark (FY2004 page 29). The pieces of a split amount join where
  they touch in one lane. The fixture of FY2025 page 11 pins all six values with the words of each,
  such as `6,5`, `17`, `,4`, `8`, `7,2`, `77`, `.`, `7`, `7`: 6,517,487,277.77, 101.09 and
  453,913,266.86, then 11,711,563,928.91, 92.25 and 1,117,208,746.92. The differences prove the four
  amounts, and the ratios the two percents.
- The notes of `supplemental_operating`: what a dash and a blank mean, the year of each column, the
  two statements that are not published and each report that waits for OCR. `release-operating.md`
  holds the dry run's counts by table and report.
- Files: the three modules, `supp_common.py`, the kit's `lex.py`, a test file for each module, the
  files of S12-C that hold data, and `docs/queue.md`.

**S12-F, `step-12-capital/a-capital`. The three capital tables, and release two.** Piece 9b, cut
from `main` after 9a. It is the last owner of C1, C2, P2 and P4 to P8.
- `supp_capital.parse`, with the relations and the dash rules above and the `Except` in FY2020 to
  FY2024. A label keeps its digits (call 8), the project number is text, and the folio is outside
  the body.
- The notes of `supplemental_capital`: how each balance is dated, what a dash means, the sign of
  merged by era, the first column of FY2025, and the footnote of the `N/A*` row (call 9).
  `release-capital.md` holds the counts.
- Files: the kit's `text.py` with its tests, `supp_capital.py`, `supp_common.py`,
  `core/tables/catalog.py`, the same data folders (with the notes of FY2022 and FY2025 in
  `data/records/supplemental/`), `data/acks/supplemental_capital/`, `tests/test_supp_capital.py`,
  and `docs/queue.md`.

## Risks

- **A held copy is not the City's file, or one of the 12 is a scan.** S12-B compares each sha and
  counts each report's words before any table is built (SUPCAP-Q02, SUPCAP-Q43).
- **The hierarchy is read wrong and still adds up.** Totals with no label, a subtotal named for
  another department (FY2020 page 20, "Managing Director Sub-Total" under "Mayor's Office:"), an
  agency whose name is not printed (FY2021 page 56), and "Department Total" in two funds (SUPOP-Q18,
  SUPOP-Q21). C2's child keys and P4 answer it, and no sum is searched for.
- **The sums of FY2015 on are not measured** for net revenue, for Water and Aviation by agency, or
  for the capital subtotals. They may bring more failures than the 110 guessed above.
- **A kit change reaches every released dataset**, so P8 guards U+2010, the glued mark, the split
  amount and the digit that ends a label (SUPOP-Q32, SUPCAP-Q05).
- **Column eras.** The 12 reports between the held ones move each boundary: the project number, the
  FAMIS pages, the sign of merged, the `Except` and the first column of the FY2025 summary.

## Needs his go

- **One download: 23 files**, saved and archived on January 1, 2027. Source: feed `151831`, group
  "Supplemental Report of Revenues and Obligations", each at the `url` the feed gives,
  `.../media/<stamp>/<file>`: `supplemental-report-FY2003.pdf` to `supplemental-report-FY2022.pdf`,
  and `2023-`, `2024-` and `2025-Supplemental-Report-Final.pdf`. The feed gives no sizes. The 11 held copies are 78 MB, and
  the 12 others are a guess at 1 to 20 MB each. They are saved through Chrome into
  `phillyledger-held/supplemental-city`, with the feed's body and `responses.tsv`.
- **No Textract page** while call 11 stands, and no other spend. The model reads go through `codex
  exec`, which his subscription covers. Nothing changes `../gov-budget-data`, the panel rule, its
  thresholds or a hard rule.
- **What needs the R2 variables of `.env`**, which the standing go covers: S12-B writes the 23 files
  to the archive bucket, each test marked "bucket" reads it, and S12-E and S12-F each publish one
  release, which also needs `DATADESK_R2_RELEASE_BUCKET`.

## Calls the owner may overturn

1. **Two pieces and two datasets**, `supplemental_operating` and `supplemental_capital`.
2. **The encumbrance statements and the NOTE blocks stay unpublished** (SUPCAP-Q42), so records 29
   and 30 are retired with no acknowledgment.
3. **A dash is zero in a money column and no value in a percent column**, against the old release,
   which gave it no value anywhere. A dash for a total over valued rows has no value.
4. **A statement is filed by its schedule and its columns where its title disagrees** (fact 5).
5. **U+2010 that touches a number in a value cell is a minus**, the proposal of design section 16.3,
   which he has not answered. Without it two percents of FY2021 are blank.
6. **The six split amounts of FY2025 page 11 are joined from their own pieces.**
7. **The capital tables carry their fund in the instance**, which design section 7.1 gains.
8. **A bare digit that ends a capital label is part of the name** (decision 17, FY2023 page 107).
9. **The `N/A*` row of the capital summary publishes no row.** Its footnote is a note.
10. **The two FAMIS columns are read and not published** (design section 17.3, SUPOP-Q15).
11. **A report that turns out to be a scan is withheld**, not sent to OCR.
12. **The percents are checked at WARN** and publish as printed, those of FY2021 page 78 too.
13. **A line printed twice under one name is numbered** in print order, and a page printed twice is
    read once.

## What the release changes

Release one adds `supplemental_operating`, a row for each cell of the six operating tables of the 23
reports. By the probe the held reports FY2003, FY2004, FY2005, FY2010, FY2015 and FY2020 to FY2025
give 7,684, 7,756, 7,778, 8,388, 7,974, 8,134, 8,090, 8,017, 8,117, 8,323 and 8,212, or 88,473. At
about 8,100 for each of the 12 others, a guess, it adds about 186,000. Release two adds
`supplemental_capital`: 8,330, 7,822, 7,916, 6,375, 5,613, 7,987, 8,108, 8,823, 8,649, 8,720 and
8,866, or 87,209, and about 182,000 with a guess of 7,900 for each other report.

`release-operating.md` and `release-capital.md` give the build's counts, and the root publishes only
those diffs. Neither release changes or removes a row of the thirteen datasets. Their files run
through the kit changes of S12-D to S12-F, so the root also compares the label, period, proof and
reading columns of each planned row with the current release and finds no change.

S12-B corrects design section 16.1. The feed holds FY2003 to FY2025 (fact 1), so section 17.3 loses
its row of missing years. FY2002 is not in the feed and stays out, since decision 4 runs no search
of the Wayback Machine for this family.

## Codex review

Codex found 13 issues at `0fc24430`, and the root confirmed each. The plan does as Codex asked, but
for these.
- 3: eleven keys take an occurrence number and no further level, since no page prints one.
- 9: no nine-page fixture of the General Fund. A bucket test reads it, and CI pins page 77.
- 10: no era keeps a dash as no value in a money column. In each one sums need it to be zero.

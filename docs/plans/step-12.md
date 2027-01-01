# Step 12: the supplemental reports

Piece 9 of `docs/queue.md`, on the full track, under the standing go and the lighter review rule
of December 29, 2026. The step's check, as design section 15 words it: "the 32 records are
re-keyed or replaced (FY23 p93 by the declared reporting-year `Except`). Every grand total has
the category totals as children. FY2010 Water passes `sections_add_up` or shows which side its
bold line sits on." Its head adds: a catalog entry and a title rule on the feed, six operating
and three capital tables, acceptance "per statement, not per family", and "the first difficult
edition of the operating statement (about 430 rows) is finished, with review, before the others
start".

The plan was written on `main` at `d7525991`, with release `2027.01.01` live (thirteen
datasets). Every number below was measured unless the sentence says guess. The City's files are
not downloaded, so the probes read the 11 copies that the old repo holds, with this repo's
`PdfPlumberReader` and `page_lines`, and the saved feed. A throwaway parse that no pull request
keeps cut the statements by their titles and bound each value to a column by its right edge.
Where a total has no label it took the shortest run of rows above that adds up, which only a
probe may do. Scripts and prints are in `.cache/step-12/probe/`, outside git (`p01` to `p15`).

**What waits for the City's files.** Each fact below is of a held copy. Whether a held copy is
the City's file, and everything about the 12 reports that are not held (FY2006 to FY2009, FY2011
to FY2014, FY2016 to FY2019), a scan among them included, is not measured. S12-B measures it
first and changes this plan's numbers where they differ.

**Two pieces, two releases, two datasets.** The report has two halves that share no row and no
check: Exhibit I, the operating funds, and Exhibit II, the capital budget. The weighing:

| Cut | Data comes out | It costs |
| --- | --- | --- |
| One piece, one release | after four build layers, when the least known tables (capital, half the cells) pass | one dry run, one digest |
| **Two pieces: operating, then capital** | the six operating tables after three build layers; a capital surprise cannot hold them | one more dry run of 6 GB and one more digest |
| Three pieces: the revenue statement alone first | one table after two build layers | two more dry runs, and a dataset that is published with one of its six tables |

The plan takes two (call 1). Piece 9a is one stack, S12-A to S12-D, with release one. Piece 9b is
S12-E, cut from `main` once 9a has landed, with release two. The first difficult edition is met
inside 9a by the order of the stack: S12-C reads the Statement of Net Revenue of FY2010 in its
first commit, and Codex reviews S12-C before S12-D is built.

## What the look found

1. **The feed lists all 23 reports** (probe 1). The group "Supplemental Report of Revenues and
   Obligations" of feed `151831`, as `phillyledger-held/qcmr-city/feed.json` saved it, holds 23
   documents, FY2003 to FY2025 with no gap, each titled `Supplemental Report of Revenues and
   Obligations FY<YYYY>`. So no year is indexed by hand, and design section 16.1 is out of date.
2. **The 11 held copies have a text layer** (probe 2): FY2003 to FY2005, FY2010, FY2015 and
   FY2020 to FY2025, 111 to 128 pages, 29,044 to 33,980 words, no `(cid:` word. The only pages
   with no word are blank ones (FY2003 pages 10 and 54, FY2010 pages 2, 4, 8 and 9, FY2015
   pages 2, 4 and 8). No page needs OCR. Their shas are in `p02_dump.txt`.
3. **A report prints eleven kinds of statement, and nine are published** (probes 3, 4 and 9).
   Printed cells of the nine, dashes included, by the throwaway parse:

   | Table | FY03 | FY04 | FY05 | FY10 | FY15 | FY20 | FY21 | FY22 | FY23 | FY24 | FY25 |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | summary of net revenues (I-A) | 84 | 84 | 85 | 102 | 96 | 108 | 96 | 96 | 102 | 108 | 98 |
   | revenues by major source (I-D-1) | 1,988 | 198 | 198 | 198 | 204 | 222 | 210 | 210 | 222 | 222 | 221 |
   | net revenue, each fund (`-1`) | 867 | 2,696 | 2,554 | 3,003 | 2,977 | 2,933 | 2,927 | 2,919 | 2,957 | 2,981 | 2,915 |
   | summary of activity (I-B) | 71 | 71 | 71 | 119 | 112 | 111 | 112 | 112 | 119 | 126 | 126 |
   | fund by class (`-2`) | 575 | 568 | 534 | 584 | 602 | 601 | 623 | 623 | 629 | 657 | 647 |
   | agency by class (`-3`) | 4,118 | 4,159 | 4,356 | 4,382 | 4,115 | 4,159 | 4,122 | 4,057 | 4,088 | 4,229 | 4,205 |
   | capital summary (II-A) | 145 | 125 | 133 | 95 | 120 | 125 | 131 | 136 | 136 | 141 | 151 |
   | capital activity (II-A-1, II-A-3) | 5,401 | 5,522 | 5,711 | 4,907 | 3,589 | 5,202 | 5,094 | 5,693 | 5,451 | 5,821 | 6,008 |
   | prior years' activity (II-A-2, II-A-4) | 2,784 | 2,175 | 2,072 | 1,373 | 1,904 | 2,660 | 2,883 | 2,994 | 3,062 | 2,758 | 2,707 |

   That is 175,873 cells in 515 statements: 88,664 operating and 87,209 capital. The two
   encumbrance statements and the NOTE blocks of non-budgeted obligations are not published
   (SUPCAP-Q42), as in the old release.
4. **Funds.** A revenue statement prints for 11 funds in FY2003 to FY2005, 14 in FY2010, 13 in
   FY2015 to FY2022, 14 in FY2023 and 15 in FY2024 and FY2025. The Water fund is "Water
   Operating Fund" on its revenue page of FY2010 and "Water Fund" on the next page.
   "Communtiy Development Fund" heads the agency statement of FY2020 to FY2025 (SUPOP-Q34).
   The capital statements do print a fund banner, against SUPCAP-Q12: "Capital Projects
   Funds", "Capital Improvement Fund(s)", and the Industrial and Commercial Development Fund,
   whose activity is one page and whose prior years' statement ends with FY2010.
5. **Titles.** FY2003 prints "Statement of Net Revenues by Major Source" over the General
   Fund's full statement, Schedule I-D-2, pages 13 to 21 (1,790 cells), as over I-D-1. A title
   rule alone files it with the wrong table, as the old release did. FY2022 page 88 prints
   "STATEMENT OF 2021 CAPITAL BUDGET ACTIVITY" above "JUNE 30, 2022". Two or three statements
   share a page only in FY2003 (pages 33 to 40, 52, 53, 59, 60, 64), FY2004 and FY2005, which
   settles SUPOP-Q03 for the held years.
6. **Columns** (probe 8, every caption block of every statement). The three revenue tables
   have six columns in every report. The activity summary has five to FY2005 and seven from
   FY2010. The two activity tables have seven, and pages 75 and 76 of FY2021 add "FAMIS" and
   "Fd BAL/AP Adjs" (SUPOP-Q15). The capital summary has a budget year and five, capital
   activity nine, prior years a budget year and four. FY2015 adds a project number before the
   nine (SUPCAP-Q14), and FY2025 prints `500 501 440 431` above its captions. A percent prints
   bare to FY2010 and with `%` later (FY2022 page 25), and bare again on FY2020 page 78.
7. **Rows.** A revenue statement has four categories, departments under them, `Federal:` and
   `State:` under a department, and sources. A department's total is "Sub-Total" to FY2010 and
   carries the department's name from FY2015 ("Streets Sub-Total", FY2020 page 20). Some totals
   have no label at all (FY2010 page 62). The Grants statement lists budget agencies to FY2005
   and departments with `Federal`, `State` and `Other` rows from FY2010. An agency's total in
   the activity statement is a line of values with no label. From FY2015 some are "Department
   Total", with a "Fringe Benefit Total" in the Water and Aviation statements (FY2020 page 78),
   and capital activity closes an agency with "DEPARTMENT TOTAL" (FY2022 page 88). Prior
   years' activity lists each project's budget years under its name.
8. **Glyphs the kit does not read today** (probes 5, 6 and 14, run in this worktree).
   - A lone U+2010 is the dash of FY2015 (1,108 cells) and FY2021 (4,154). `lex.py` and
     `lines.py` refuse it, though decision 15 is marked built, so FY2021 capital activity
     shows 26 valued lines where its neighbours show about 600.
   - U+2010 stands as a minus in two cells, both percents of FY2021: `‐2.75` on page 15 and
     `‐435.43%` on page 18. The reader gives the glyph and the number as two words with no
     gap, and actual over final budget gives each.
   - A mark is glued to an amount in FY2003 (8, `(1,006,627.00)(b)`), FY2004 (2, one of them
     `86,569.00***` on page 29) and FY2005 (8, `(63,676.22)(B)`), and in no later report.
   - Page 11 of FY2025 splits six bold amounts into pieces (`6,5 17 ,4 8 7,2 77 . 7 7`). All
     digits are there in order, and actual less prior equals the joined increase.
   - `N/A*` is the budget year of the Industrial and Commercial Development Fund's row of the
     capital summary from FY2015, a row of five dashes with a footnote. `parse_label` takes
     the `2` of `12-CENTER CITY TRAFFIC SIGNALS - PHASE 2` as a mark.
   - On a landscape page the folio's digits stand upright in the margin at 4.4 points and fall
     on value rows (FY2010 page 92; 26 such words in that statement).
   - A cell can be blank with no dash (FY2010 page 51, `State 5,000.00 4,999.80 100.00
     4,999.80`), and a line of dashes can have no label (page 27). Page 51 also prints a leaked
     line, `type orig final thisyr per 45,618.00 dif`, and page 28 two values beside an
     agency's name.
9. **FY2010 Water** (page 77, copy `b1fa884e`). Its only bold lines are the header and the three
   category headings. Each heading holds no value and sits above its rows. No valued line is
   bold, so `_BOLD_PARENT` of design section 5.2 matches nothing, and the old "bold parent" was
   a heading above regular rows. With the ordinary grammar every section adds up in four money
   columns. The increase of "Total Locally Generated Non-Tax Revenue" misses by 1,427.00, the
   Witness and Jury Fees row, and "Total Net Revenues" with it (records 15 and 19).
10. **The revenue statement's sums** (probe 10). In FY2003 to FY2010 every section adds up but
    two increases of FY2010: the one of fact 9, and "Total Revenue from Other Funds" on page 24,
    by 86,590,851.15. The probe also misses the General Fund's last line of FY2003 to FY2005,
    by the wrapped total above it, which it counts twice (24,634,000.00 in FY2003). From FY2015
    it does not follow the lifted labels (SUPOP-Q18), so those sums are not measured. Actual
    less prior, which needs no hierarchy, misses on 48 rows of the 11 reports: 10 in FY2010, 2
    in FY2015, 4 in FY2020, 24 in FY2021 (20 of them on page 78, the Aviation fund), 2 in
    FY2022, 1 in FY2023, 3 in FY2024 and 2 in FY2025. Some print a dash for a difference that is
    not zero (FY2010 page 22, 25,000,000.00).
11. **The activity tables' sums** (probe 12). FY2003 and FY2005 have no failing sum. FY2004
    has none once the mark of fact 8 is read, and FY2010 none once the two values beside an
    agency's name are left out. Later leads: the General Fund's page
    25 of FY2022 and FY2023, where a subtotal prints a dash under 828,904.89 and 392,126.37 of
    encumbrances; Grants of FY2020 (page 58), FY2021 (56), FY2022 (56), FY2023 (57) and FY2025
    (54); Community Development of FY2023 to FY2025 (page 61); HealthChoices of FY2020 (pages
    44 and 45); and the Car Rental Tax Fund of FY2021 (page 63), which prints obligations of
    `0.00` beside 7,000,000.00 spent. The Water and Aviation totals are not measured.
12. **Capital** (probes 11 and 13).
    - The summary's subtotal of the Capital Projects Funds adds every budget year in FY2003 to
      FY2015 and in FY2025. In FY2020 to FY2024 it leaves out the reporting year's row in four
      columns, so the `Except` is declared for five reports and not for FY2023 alone. FY2021
      still misses by 5,949.17 in three columns (record 31). The last line is the two
      subtotals added.
    - Capital activity: four identities a row hold all 23,008 times on the full rows of
      FY2003 to FY2024. In FY2025, 20 rows miss net available as final less not financed.
    - Prior years: the ending balance is the beginning less expenditures less merged on all
      2,097 full rows to FY2010. From FY2015 the merged column prints negative and the ending is
      the beginning less expenditures plus merged, on all rows but 7 of FY2021, 5 of FY2024 and
      5 of FY2025. The subtotals of capital activity from FY2015 are not measured.
13. **The 32 old records** (probe 7). 21 are of the revenue statement, 4 of agency by class, 1
    of the activity summary, 2 of capital activity, 2 of the capital summary, and 2 of the
    encumbrance statement, which is not published.

    | Records | Where | The probe |
    | --- | --- | --- |
    | 14 to 19 | revenues, FY2010 pages 21, 22, 24, 77 | all six differences again, to the cent |
    | 6, 20, 21, 22 | revenues, FY2020 pages 51, 52, 53 | the increase again; the prior column of 6 not run |
    | 23, 24, 28 | revenues, FY2021 pages 49, 51 | again |
    | 10, 25 | revenues, FY2022 pages 49, 51 | again |
    | 7, 8, 26, 27 | revenues, FY2023 page 53, FY2024 pages 51 to 53 | the increase again; the prior column of 7 and 8 not run |
    | 11 | revenues, FY2015 page 59 | again, 31,016.47 |
    | 13 | revenues, FY2020 page 23, two budget columns | not run |
    | 9 | agency by class, FY2023 page 57 | again, in three columns |
    | 3 | agency by class, FY2021 page 76, a FAMIS page | not run |
    | 4, 5 | agency by class, page 25 of FY2022 and FY2023 | again (fact 11) |
    | 12 | activity summary, FY2020 page 12 | not run; page 11 also fails its total in five columns |
    | 1, 2 | capital activity, FY2005 pages 75, 84 | not run; the glued marks of fact 8 sit in those sums |
    | 31 | capital summary, FY2021 page 87 | again, 5,949.17 |
    | 32 | capital summary, FY2023 page 93 | gone under the `Except` |
    | 29, 30 | encumbrances, FY2020 and FY2003, page 32 | no published table |

    So 24 of the 30 on published tables still have a failure to explain, the `Except` explains
    record 32, and five wait for the build. The records are leads. Each acknowledgment comes
    from the new check.
14. **Grand totals' children** (probes 10 and 12, FY2010). Of the 14 "Total Net Revenue" lines,
    4 add category totals alone, 2 add category totals and rows, and 8 add no category total,
    since a small fund prints none (FY2003 page 33). Of the 13 agency "Totals", 2 add agency
    totals alone, 6 class rows alone and 5 both. So the clause is read as: a grand total's children
    are each category's total where the page prints one and its rows where it prints none.
15. **Last year's column** (probe 14, the summary of net revenues). The prior actual equals the
    actual of the report before on 11 of 14 lines of FY2004, all 14 of FY2005, 14 of 16 of
    FY2021 and every line of FY2022 to FY2025. FY2004 restates three by ten cents. FY2021
    restates the General Fund by 34,276,000.00, and FY2020 prints a wrong total.
16. **The old release** `2026.08.02` holds ten reports, FY2003 to FY2024, as 137,410 cells of
    the same nine tables (probe 15). It has no prior years' activity from FY2015 on, so about
    16,300 cells of those six reports have nothing to be compared with, and FY2025 has none.
17. **The first difficult edition** is the Statement of Net Revenue of FY2010: 14 statements
    on 25 pages, 503 valued rows, about 290 of them on the General Fund's nine pages, six of
    the 32 records and the page of the third clause. Section 15's "about 430 rows" is the
    dossier's count of that General Fund statement (SUPOP, "Sizes").

## The check, clause by clause

`tests/` is the folder at the root. A test that reads the bucket skips in CI.

| # | Clause | Pull request | Test that proves it |
| --- | --- | --- | --- |
| C1 | The 32 records are re-keyed or replaced, FY2023 page 93 by the `Except` | S12-C (21), S12-D (5 and the 2 unpublished), S12-E (4) | `test_each_old_record_is_settled` in `tests/test_supp_old_records.py` (bucket): `docs/evidence/step-12/old_records.tsv` gives each record its outcome, and the test finds it in the run: an acknowledgment that expects the failure of a named check, a declared sum that passes, or no published table. `test_the_file_settles_all_32` passes from S12-E. `test_the_capital_subtotal_leaves_out_the_reporting_year`, in CI on the fixture of FY2023 page 93, with no acknowledgment |
| C2 | Every grand total has the category totals as children | S12-C, S12-D, S12-E, each for its tables | `test_every_grand_total_adds_its_category_totals` in each table's test file (bucket): in every statement of every report the children of the grand total's `ChildrenSum` are each category's total row where it prints one and its rows where it prints none, and no row of a category that prints a total. In CI on FY2010 pages 24 and 77 and FY2003 page 33 |
| C3 | FY2010 Water passes `sections_add_up` or shows the side of its bold line | S12-C | `test_fy2010_water_sections_add_up`, in CI on the fixture of page 77: the ordinary grammar, every sum of four money columns passes, and the two failures of the increase are the acknowledged ones. `test_the_bold_lines_of_fy2010_water_are_headings_above_their_rows` |
| P1 | A catalog entry and a title rule on the feed | S12-B | `test_supplemental_title_reads_the_23_titles` in `packages/datadesk/tests/core/test_titles.py`, `test_the_index_holds_the_23_reports`, and `test_each_report_prints_its_fiscal_year` (bucket, SUPCAP-Q03) |
| P2 | Acceptance per statement: each table passes on its own | S12-C, S12-D, S12-E | `datadesk check` over the 23 reports passes for each table that the catalog holds at that layer, with the table's gate lines in the pull request |
| P3 | The first difficult edition is finished, with review, before the others start | S12-C | `test_fy2010_revenues_pass_their_gate` (bucket) is the first commit of S12-C, and S12-D is built after Codex's review of S12-C |
| P4 | Every cell is compared with the old release on value, year and unit | S12-C, S12-D, S12-E | `test_every_cell_matches_the_old_release` in `tests/test_supp_names.py` (bucket): old and new cells matched one to one by page, row and column, both ways; every other pair is a line of `docs/evidence/step-12/old_release.tsv` with its cause |
| P5 | A line has one row key through every report | S12-C, S12-D, S12-E | `test_last_years_column_is_the_report_before` (bucket): by instance and row key, each prior actual equals the actual of the report before, and each beginning balance the ending one, apart from `docs/evidence/step-12/restated.tsv`, which starts from fact 15 |
| P6 | Every caption names the period its column is published under | S12-C, S12-D, S12-E | `test_every_caption_names_its_period` (bucket): each caption of each statement against the report's year, with a note for FY2022 page 88 |
| P7 | Every statement is the one its pages print | S12-B, then each table | `test_every_statement_is_on_its_pages` (bucket): each parsed table's fund, schedule and pages equal `docs/evidence/step-12/pages.tsv`, and each report has its lines there |
| P8 | The released datasets do not change | S12-C, S12-D, S12-E | `test_released_fixtures_read_as_before`, in CI, with each kit change. The dry run of each release, and the root's comparison of label, period, proof and reading |

## Pull requests

Piece 9a is one GitHub stack, `step-12`, built with `gh stack`. Each layer builds on the one
below. Piece 9b is one pull request on `main`.

**Acknowledgments.** Each is written from the failure of the new check, once both blind reads
of `gpt-6.3-astra` confirm the total and each operand on the page, a dash too (decision 62). Its
reason names the sum and its difference. They are in `data/acks/supplemental_operating/` and
`data/acks/supplemental_capital/`, a file for each report. The leads of facts 10 to 13 are about
110 failing rows in the 11 held reports, with about 500 operands, so about 1,000 reads, and as
many again for the 12 not held. Both counts are guesses until the checks run. The Codex review
of November 22 counts 223 rows under one capital subtotal, which would need 448 reads alone.

**S12-A, `step-12/a-plan`.** This file.

**S12-B, `step-12/b-archive`. The 23 reports in the archive.** Builds on S12-A and waits for
the go of "Needs his go". Owns P1 and starts P7.
- `data/catalog.toml` gains the source `supplemental`: `document_finder`, the listing of the
  QCMR, the category "Supplemental Report of Revenues and Obligations", first period end June
  30, 2003. `supplemental_title(title) -> EditionKey | SkipReason` in `core/listings/titles.py`
  reads `FY<YYYY>` as the year that ends on June 30.
- After the go, `datadesk fetch supplemental --saved <folder>` archives the 23 files and writes
  their 23 lines of `data/index.jsonl`.
- `docs/evidence/step-12/files.tsv`: for each of the 23, its sha, the sha of the held copy,
  pages, words, pages with no word, `(cid:` words and turned pages. A report with no text layer
  is named there, its dataset withholds it (call 12), and the piece goes on.
- `docs/evidence/step-12/pages.tsv`: every statement of every report with its page, table,
  fund, schedule and place on a stacked page, cut by a script of the pull request.
- Design sections 15, 16.1 and 17.3 and decision 4 take fact 1. `CLAUDE.md` gains the command.
- Files: `data/catalog.toml`, `core/listings/titles.py`, `data/index.jsonl`, its test in
  `packages/datadesk/tests/core/test_titles.py`, `tests/test_supp_archive.py`, `CLAUDE.md`,
  `docs/evidence/step-12/`, `docs/design.md`, `docs/deviations/step-12.md`, `docs/progress.md`.

**S12-C, `step-12/c-revenues`. The Statement of Net Revenue, FY2010 first.** Builds on S12-B.
Owns C3 and P3, and C1, C2, P2 and P4 to P7 for its table.
- Kit, each change with a test on a real line and P8: a lone U+2010 is a dash (decision 15); a
  U+2010 that touches a number is its minus (call 5); a mark glued to an amount is a mark.
- `supp_common`: `Statement`, `split_statements`, `body_start`, `lift_subtotal_labels`,
  `department_banner` and `join_wrapped_labels`, as design section 5.2 signs them. A statement
  is cut at its title, also inside a stacked page, and takes its fund from the banner. A wrapped
  label is told from a department with no colon by its indent (FY2010 page 20, "First Judicial
  District"). A category banner reprinted on a continuation page opens nothing (FY2010 page
  54). Schedule I-D-2 of FY2003 is a revenue statement by its schedule (call 4).
- `supp_revenues.parse` with one grammar. `GRAMMAR_WATER_FY2010` and `_BOLD_PARENT` leave the
  design (fact 9), which closes follow-up 97-5. A total with no label takes a fixed key. The
  row keys are `category`, `department` and `label`, and `data/rows/` holds the spellings that
  are one line.
- Checks: `sections_add_up` and `increase_is_actual_less_prior`, exact and BLOCK, and
  `percent_collected` at WARN. A dash is zero (call 3).
- The funds of fact 4 join `data/registry/funds.toml` with their spellings.
- Files: `packages/checkedtables/src/checkedtables/lex.py`, `lines.py` and their tests,
  `core/tables/supp_common.py`, `supp_revenues.py`, `catalog.py`, `data/catalog.toml`,
  `data/registry/`, `data/rows/`, `data/acks/supplemental_operating/`, word fixtures,
  `tests/test_supp_common.py`, `tests/test_supp_revenues.py`, `tests/test_supp_names.py`,
  `tests/test_supp_old_records.py`, the tests that pin the catalog, `docs/evidence/`
  (`step-12/`, both dossiers, `quirks.tsv`, `coverage.tsv`), `docs/design.md`,
  `docs/deviations/step-12.md`, `docs/plan-notes.md`, `docs/progress.md`.

**S12-D, `step-12/d-operating`. The other five operating tables, and release one.** Builds on
S12-C. Owns P8 for release one, and C1, C2, P2 and P4 to P7 for its tables.
- `supp_by_source`, `supp_summaries` (both summaries, with the five columns of FY2003 to
  FY2005) and `supp_activity` (fund by class and agency by class). The row keys are `agency`
  and `class`, or `label`, with the fund in the instance. The NOTE blocks are not read. The two
  FAMIS columns are read and not published (design section 17.3).
- Checks, exact and BLOCK: each total, obligations as encumbrances plus expenditures, and the
  balance as final less obligations. The percent is WARN.
- The pieces of a split amount join where they touch in one lane (call 6).
- The dataset `supplemental_operating` with its notes: a dash is zero, a blank is no value, each
  amount is of the fiscal year that ends on the report's June 30, the prior actual is of the
  year before, and the two statements that are not published.
- `docs/evidence/step-12/release-operating.md`: the dry run's counts by table and report.
- Files: `core/tables/supp_by_source.py`, `supp_summaries.py`, `supp_activity.py`,
  `supp_common.py`, `catalog.py`, `data/catalog.toml`, `data/rows/`, `data/registry/`,
  `data/acks/supplemental_operating/`, word fixtures, a test file for each module, the files of
  C1 and P4 to P7, `docs/evidence/`, `docs/design.md`, `docs/deviations/step-12.md`,
  `docs/progress.md`, `docs/queue.md`.

**S12-E, `step-12-capital/a-capital`. The three capital tables, and release two.** Piece 9b, cut
from `main` after 9a. Owns C1 and C2 for its tables, and P2 and P4 to P8 for release two.
- `supp_capital.parse` for the three tables. The fund is in the instance (call 7). The row keys
  are `agency`, `category` and `project`, with `budget_year` in the summary and the prior
  years' statement. A label keeps its digits (call 8). The project number of FY2015 is text.
  The folio's digits are outside the body.
- Checks, exact and BLOCK: the four identities of capital activity, the ending balance of prior
  years with the sign of its era (fact 12), each subtotal and total, and the summary's subtotal
  with `Except` of the reporting year in the reports where the page leaves it out.
- The dataset `supplemental_capital` with its notes: how each balance is dated (the start and
  the end of the fiscal year), what a dash means, the sign of the merged column by era, and the
  footnote of the `N/A*` row (call 9).
- Files: `packages/checkedtables/src/checkedtables/text.py` and its tests,
  `core/tables/supp_capital.py`, `supp_common.py`, `catalog.py`, `data/catalog.toml`,
  `data/rows/`, `data/registry/`, `data/acks/supplemental_capital/`, word fixtures,
  `tests/test_supp_capital.py`, the files of C1 and P4 to P7, `docs/evidence/`
  (`release-capital.md` too), `docs/design.md`, `docs/deviations/step-12.md`,
  `docs/progress.md`, `docs/queue.md`.

The six modules have 765 lines in design section 12. The rows of fact 7 and the glyphs of fact
8 are more than it counted, so an overrun is likely and goes in `docs/progress.md`.

## Risks

- **A held copy is not the City's file, or one of the 12 is a scan.** Not measured. S12-B
  compares each sha and counts each report's words before any table is built (SUPCAP-Q02,
  SUPCAP-Q43).
- **A title files a statement under the wrong table.** FY2003 I-D-2 (new quirk SUPOP-Q47), the
  year in a capital title (SUPCAP-Q07, FY2022 page 88, new SUPCAP-Q44), stacked pages
  (SUPOP-Q03, SUPCAP-Q10). P7 pins every statement to its pages.
- **The hierarchy is read wrong and still adds up.** Totals with no label, departments with
  no colon, reprinted banners, a subtotal named for another department (FY2020 page 20,
  "Managing Director Sub-Total" under "Mayor's Office:"), "Department Total" in two funds
  (SUPOP-Q18, SUPOP-Q21, new SUPOP-Q48 to Q50). C2 and P4 answer it, and no sum is searched for.
- **The sums of FY2015 on are not measured** for the revenue statement, for Water and Aviation
  by agency, or for the capital subtotals. S12-C runs FY2010 first, then one late report,
  before it writes the rest.
- **A dash that is not zero.** 48 rows miss actual less prior (fact 10), and a subtotal prints
  a dash over 828,904.89 (fact 11). Each is an acknowledgment that names its difference, never
  a dash read as blank to pass a check (hard rule 2). The 20 rows of FY2021 page 78 may be one
  misprinted column, which the two reads settle.
- **Glyphs** (fact 8): U+2010 (decision 15, SUPOP-Q32), glued marks (new SUPCAP-Q45), split
  amounts (new SUPOP-Q51), the folio's digits (SUPCAP-Q05), blank cells and the leaked line
  (new SUPOP-Q52). A kit change runs through every released dataset, so P8 guards it.
- **Column eras.** The project number of FY2015 (SUPCAP-Q14), the FAMIS pages (SUPOP-Q15), the
  sign of the merged column (new SUPCAP-Q46) and the reporting-year exclusion (new SUPCAP-Q47)
  are declared by report. The 12 reports between the held ones move each boundary.
- **Restatements.** FY2004 and FY2021 restate the year before (fact 15, SUPOP-Q36), so P5
  lists them and `same_subject_agrees` stays WARN.
- **Memory.** A dry run holds 6 GB or more. One heavy job runs at a time.

## Needs his go

- **One download: 23 files.** Source: feed `151831`, group "Supplemental Report of Revenues and
  Obligations", each at the `url` the feed gives, `.../media/<stamp>/<file>`:
  `supplemental-report-FY2003.pdf` to `supplemental-report-FY2022.pdf`, and `2023-`, `2024-`
  and `2025-Supplemental-Report-Final.pdf`. The stamps are October 19, 2020 for FY2003 to FY2007
  and FY2009 to FY2019, March 2 and 3, 2023 for FY2008 and FY2020 to FY2022, then
  `20240228100933`, `20250224160645` and `20260828133324`. The feed gives no sizes. The 11 held
  copies are 78 MB, and the 12 others are a guess at 1 to 20 MB each. They are saved through
  Chrome into `phillyledger-held/supplemental-city`, as the 19 Budget in Brief books were, with
  the feed's body and `responses.tsv`. S12-B and all that builds on it wait for this.
- **No Textract page** while call 12 stands. The 11 held reports have their own words on every
  page that holds a table (fact 2).
- No other spend: model reads go through `codex exec`, which his subscription covers. Nothing
  changes `../gov-budget-data`, which the probes and P4 only read. The panel rule, its
  thresholds and the hard rules do not change.

## Calls the owner may overturn

1. **Two pieces and two datasets**, `supplemental_operating` and `supplemental_capital`, the
   report's own two exhibits. The other cuts are weighed at the top.
2. **The encumbrance statements and the NOTE blocks stay unpublished** (SUPCAP-Q42), so records
   29 and 30 are retired with no acknowledgment.
3. **A dash is zero and a blank is no value**, U+2010 too. The sections add up with it as zero
   (facts 9 and 10). A dash that a sum shows is not zero is acknowledged.
4. **Schedule I-D-2 of FY2003 is published as the Statement of Net Revenue**, by its schedule
   number, though its title says "by Major Source".
5. **U+2010 that touches a number is a minus**, the proposal of design section 16.3, which he
   has not answered. It reads two percents of FY2021 (fact 8), which are blank without it.
6. **The six split amounts of FY2025 page 11 are joined from their own pieces.** No glyph is
   added, and the row's difference proves each. The other choice leaves them blank.
7. **The capital tables carry their fund in the instance**, which design section 7.1 gains.
8. **A bare digit that ends a capital label is part of the name** (decision 17, FY2023 p107).
9. **The `N/A*` row of the capital summary publishes no row.** It holds no amount. Its footnote
   is a note of the dataset.
10. **The two FAMIS columns are read and not published** (design section 17.3, SUPOP-Q15).
11. **`ExpectedTables` is not built.** `pages.tsv` pins every statement, as in step 11. A new
    report stops until its lines are added.
12. **A report that turns out to be a scan is withheld**, not sent to OCR. Its OCR would be a
    later piece with his go for the spend.
13. **The percent columns are checked at WARN** and publish as printed. FY2022 page 25 prints
    `0.00%` for a class that is 100 percent obligated.

## What the release changes

Release one adds `supplemental_operating`, a row for each cell of the six operating tables of
the 23 reports. By the probe the 11 held reports give 88,664 rows. By edition, FY2003, FY2004,
FY2005, FY2010, FY2015 and FY2020 to FY2025: 7,703, 7,776, 7,798, 8,388, 8,106, 8,134, 8,090,
8,017, 8,117, 8,323, 8,212. The 12 others are not measured. At about 8,100 each, which is a
guess, the release adds about 186,000 rows.

Release two adds `supplemental_capital`, a row for each cell of the three capital tables. The
11 held reports give 87,209 rows: 8,330, 7,822, 7,916, 6,375, 5,613, 7,987, 8,108, 8,823, 8,649,
8,720, 8,866. At about 7,900 each for the 12 others, a guess, it adds about 182,000 rows.

`release-operating.md` and `release-capital.md` give the build's counts, and the root publishes
only those diffs. Neither release changes or removes a row of the thirteen datasets of release
`2027.01.01`. S12-C changes kit code that they run through, so the root also compares the
label, period, proof and reading columns of each planned row with the release and finds no
change. The differences from the old release `2026.08.02` are in `old_release.tsv`, by cause.

## Design section 16.1, corrected

S12-B replaces the section's table with what the feed holds (fact 1):

| Fiscal years | Where the City posts it | Held before |
| --- | --- | --- |
| FY2003 to FY2007, FY2009 to FY2019 | the feed, `phila.gov/media/`, uploaded October 19, 2020 | FY2003, FY2004, FY2005, FY2010, FY2015 |
| FY2008, FY2020 to FY2022 | the feed, uploaded March 2 and 3, 2023 | FY2020 to FY2022 |
| FY2023, FY2024, FY2025 | the feed, uploaded February 28, 2024, February 24, 2025 and August 28, 2026 | all three |
| FY2002 | not in the feed; the City's old `/reports/pdfs/` address | no |

All 23 years of the series are in the feed, so FY2007 to FY2009 are no hole, nothing is indexed
by hand, and section 17.3 loses its row. FY2002 stays out: decision 4 runs no search of the
Wayback Machine for this family. Step 12's head in section 15 and decision 4 change to match.

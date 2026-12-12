# Budget in Brief: department obligations by class

This plan takes a Plan run and Codex's review of the plan (`docs/plans/README.md`, "Which track
a step runs on"). Its diff adds published values and changes the kit's public shape, so the
light track does not fit. The work is one of the four tables of step 11 of design section 15,
built ahead of steps 8 to 10. Step 11's check names nothing of this table, so the plan holds
its own check table. Its design changes are recorded in `docs/deviations/step-11.md`.

The table is "General Fund Obligation History", Section IV of the Mayor's Operating Budget in
Brief. It prints, for each department, the dollars obligated in each class of spending, for
three fiscal years. The design calls it `bib_history`.

## The owner's word

The hub session that started this Plan run quoted two messages of the owner. This session did
not see what he was shown with them.

- December 11, 2026: "After this i want to switch to parsing the department budgets by class
  from the budget in brief documents. Going back to 2008 or whenever the first one is".
- December 12, 2026, after release `2026.12.12`: "Yes, plan the Budget in Brief work".

The hub's reading, and not his words: "department budgets by class" is this table, and the
work comes before steps 8, 9 and 10. He gave no reason. His answers to the questions of this
plan are under "Questions for the owner".

## What a look found

Every count comes from runs of this Plan session at `main` `b10bf03`, on the files named. No
file was downloaded, nothing was written to a bucket, and no service was paid.

1. **The City's feed lists 35 books.** The feed that the QCMR uses, saved on November 23, 2026
   as `phillyledger-held/qcmr-city/feed.json`, has a category "Budget in Brief" with 35 links:
   19 adopted books, FY2009 to FY2027, and 16 proposed books, for FY2009, FY2011 to FY2013,
   FY2015 and FY2017 to FY2027. It lists no book before FY2009. A title reads "Mayor's
   Operating Budget in Brief for FY2027 as Approved by Council June 2026" or "... Proposed to
   the Council in March 2026", with "as" and "the" coming and going (BIB-Q02). The adopted
   FY2009 book is titled "Mayor's Operating Budget Summary for FY2009 as Approved by the
   Council May 2008". The proposed FY2011 book is the file `budget-in-brief-FY2011-approved.pdf`
   (BIB-Q03). No title lacks a stage (BIB-Q04).
2. **Nineteen whole adopted books are on this machine.** `../gov-budget-data` holds them under
   `data/phila/budget-in-brief/adopted/`, each beside a sidecar that says the old repo took it
   from the City's address on July 22 or 24, 2026. Each file's sha256 equals its sidecar's, and
   each sidecar's address equals the feed's link. They are 84,787,584 bytes in all. The SHA-1
   of nine of them (FY2018 to FY2026) equals the digest of a Wayback Machine capture of the
   same address. The Wayback Machine's index gave a capture for 21 of the 35 addresses when
   this was counted.

   | Book | The City's file, under `https://www.phila.gov/media/` | Bytes | Pages | sha256 | Table pages | Words |
   |---|---|---|---|---|---|---|
   | FY2009 | `20201020113621/budget-in-brief-FY2009-approved.pdf` | 424,785 | 80 | `3b045669` | 73 to 80 | text |
   | FY2010 | `20201020113608/budget-in-brief-FY2010-approved.pdf` | 476,122 | 114 | `e4b8ed86` | 74 to 81 | text |
   | FY2011 | `20201020113636/budget-in-brief-FY2011-approved-1.pdf` | 8,884,091 | 130 | `60225cf6` | 87 to 94 | scan |
   | FY2012 | `20201019151806/budget-in-brief-FY2012-approved.pdf` | 11,169,096 | 116 | `ef657d10` | 75 to 82 | scan |
   | FY2013 | `20201019151635/budget-in-brief-FY2013-approved.pdf` | 9,385,152 | 119 | `6cfdabd7` | 78 to 85 | scan |
   | FY2014 | `20201019151830/budget-in-brief-FY2014-approved.pdf` | 5,780,322 | 112 | `38969253` | 72 to 79 | scan |
   | FY2015 | `20201019151654/budget-in-brief-FY2015-approved.pdf` | 16,726,649 | 115 | `60f958f0` | 73 to 79 | scan |
   | FY2016 | `20201019151859/budget-in-brief-FY2016-approved.pdf` | 1,298,976 | 116 | `fc143139` | 75 to 81 | text |
   | FY2017 | `20201019151901/budget-in-brief-FY2017-approved.pdf` | 1,084,936 | 120 | `175c6062` | 77 to 84 | text |
   | FY2018 | `20201019151718/budget-in-brief-FY2018-approved.pdf` | 853,170 | 114 | `311a8781` | 73 to 80 | text |
   | FY2019 | `20201019151707/budget-in-brief-FY2019-approved.pdf` | 732,219 | 120 | `e3a23a79` | 75 to 83 | text |
   | FY2020 | `20201020113701/budget-in-brief-FY2020-approved.pdf` | 788,016 | 116 | `4348829e` | 75 to 82 | text |
   | FY2021 | `20210709120156/budget-in-brief-FY2021-approved.pdf` | 14,157,936 | 114 | `f5372797` | 75 to 81 | text |
   | FY2022 | `20210709120158/budget-in-brief-FY2022-approved.pdf` | 3,012,898 | 109 | `e1d1bfaf` | 70 to 76 | text |
   | FY2023 | `20220712100413/Mayors-Operating-Budget-in-Brief-for-FY2023-as-Approved-by-Council-June-2022.pdf` | 2,038,027 | 113 | `e0a47af5` | 74 to 80 | text |
   | FY2024 | `20230720135438/Mayors-Operating-Budget-in-Brief-for-FY2024-as-Approved-by-Council-June-2023.pdf` | 2,278,951 | 118 | `a5942fc5` | 79 to 85 | text |
   | FY2025 | `20240829150436/budget-in-brief-FY2025-approved.pdf` | 1,693,417 | 119 | `ea5246fd` | 78 to 84 | text |
   | FY2026 | `20250728120451/budget-in-brief-FY2026-approved-2.pdf` | 2,230,959 | 120 | `cd108e29` | 78 to 85 | text |
   | FY2027 | `20260715095721/fy2027-budget-in-brief-approvedR.pdf` | 1,771,862 | 123 | `d04593e9` | 81 to 88 | text |

3. **No other whole book is on this machine.** The old repo's other files are cut pages: the
   adopted books of FY2006 to FY2008, of 9, 8 and 8 pages (BIB-Q07), and the proposed books of
   FY2022 to FY2027, of 7 or 8 pages (BIB-Q08). Decision 1 allows whole documents only. The
   cut proposed files of FY2024 to FY2027 print most glyphs as `(cid:N)`, which the City's
   whole files may not.
4. **The table is in the middle of the book.** It runs 7 to 9 pages, 146 pages in the 19
   books, each upright and each titled "General Fund", "Obligation History", "Fiscal Years 2025
   - 2027". The old release read the same page runs, and in the 14 text books they are the
   pages that print "Obligation History". No page prints a unit. The amounts are whole dollars
   (BIB-Q31): the last row of the FY2027 book, page 88, is "Total, General Fund 6,317,878,436
   524,680,564 6,842,559,000 (44,400,904) 6,798,158,096 335,806,904 7,133,965,000".
5. **Three column layouts, told apart by one caption line.** FY2009 to FY2025 print five
   columns under "Actual Increase/ Estimated Increase/ Adopted". FY2026 prints six, under
   "Actual Adopted Increase/ Estimated Increase/ Adopted". FY2027 prints seven, under "Actual
   Increase/ Adopted Increase/ Estimated Increase/ Adopted" (BIB-Q32). Every change column
   prints the same caption, "Increase/ (Decrease)" (BIB-Q33), and each holds the column to its
   right less the column to its left. The FY2027 book's page 81:

   ```text
   Fiscal Year Fiscal Year Fiscal Year Fiscal Year
   2025 2026 2026 2027
   Actual Increase/ Adopted Increase/ Estimated Increase/ Adopted
   Department / Agency Obligations (Decrease) Obligations (Decrease) Obligations (Decrease) Budget
   Board of Ethics
   Personal Services 1,239,258 127,785 1,367,043 18,810 1,385,853 104,215 1,490,068
   ```

6. **The rows are department blocks.** A block is a heading with no values, then one line for
   each class that has money, then "Total". The last row is "Total, General Fund". A book has
   67 to 77 blocks, no block crosses a page, and no page prints "continued". The 14 text books
   print eight classes in nine spellings: Personal Services; Pers. Svcs.-Emp.Benefits;
   Purchase of Services; Materials, Supplies & Equip.; Contrib., Indemnities & Taxes; Payments
   to Other Funds; Advances and Other Misc. Payments or Advances & Miscellaneous Payments
   (BIB-Q41); Debt Service. The old release also read "Advances & Other Misc. Payments" in the
   scans. The classes keep one order in every block.
7. **What breaks the pattern.**
   - A heading can wrap onto a second line, 2 to 7 times a book, such as "Finance-Contribution"
     over "to School District".
   - From FY2016 a name carries a footnote mark, as "Office of Prison Oversight (10)"
     (BIB-Q47), and the numbered notes print under the last block of their page (BIB-Q24).
   - The page number prints under the table, and in the FY2026 book it falls inside a value
     column: "75" at x 302 to 310 on page 78, where the second column's values end at 318.
   - The FY2021 book has no bold word, so a heading cannot be told by its weight.
   - The FY2009 and FY2010 books have a block headed "Debt Service (Sinking Fund)", which
     starts with a class's name.
   - Sub-department blocks print as "Finance-Employee Benefits" from FY2016, and as "Employee
     Benefits" alone in FY2009 and FY2010 (BIB-Q48).
8. **Eight cells are blank.** In the 14 text books six class lines print fewer values than
   columns: four in FY2009 (pages 73, 74, 75 and 77, six cells), one in FY2016 (page 81) and
   one in FY2021 (page 79). Each blank reads as 0 by its row's change columns. The kit blocks a
   blank value cell unless a `BLANK_CELL` note names it.
9. **The sums hold from FY2016 on, and fail 14 times in FY2009 and FY2010.** A sketch summed
   each block to its Total, the Totals to "Total, General Fund", and each change column
   against its neighbours. The 12 text books from FY2016 to FY2027 pass all three. FY2009 fails
   7 and FY2010 fails 7, each by the City's print:
   - FY2009 page 75, District Attorney: the Total's first change prints 1,890,834 where the
     class lines and the columns beside it give 1,668,805, a gap of 222,029 (BIB-Q53).
   - FY2010 page 80, Refunds: "Contrib., Indemnities & Taxes 234,892 9,608 244,500 244,500
     250,000". The second change repeats the estimate, where 250,000 less 244,500 is 5,500
     (BIB-Q54).
   - "Total, General Fund" of FY2009, page 80, is 4 under its departments in three columns,
     and that of FY2010, page 81, misses in four. The dossier's BIB-Q52, a FY2009 total rounded
     to thousands, is not what the page shows.
10. **Five books are scans, with 39 table pages.** FY2011 to FY2015 have no word on any table
    page (BIB-Q36): 8, 8, 8, 8 and 7 pages, all upright and cleanly printed, five columns. The
    old release read 6,476 cells from them through Textract. Read by eye, the FY2012 "Total,
    General Fund" misses its two row differences by 1 dollar each. The old repo caches a
    Textract response for each page, keyed by these same shas.
11. **Two books print one fiscal year's adopted budget.** The FY2026 book's "Fiscal Year 2025
    Adopted Obligations" equals the FY2025 book's budget in 259 of the 261 rows both print. The
    two that differ are Finance's "Payments to Other Funds" and its Total, where 31,006,714
    moved to a new block, "Finance-Payment to Housing Trust Fund". The FY2027 book against the
    FY2026 book agrees in 286 of 290. Rows that only one book prints are the same amounts
    under a new name: the FY2025 book's Streets Total, 107,541,318, is the FY2026 book's
    Sanitation.
12. **The registry knows under half the headings.** The 23 files with words on this machine,
    the cut ones among them, print 151 distinct headings. 66 match a registry label and 85
    match none: the registry spells departments as Table P-1
    does, and it has no sub-department block. The old repo's `config/entities.yml` has an id
    for each, such as `phl_finance_indemnities`.
13. **The old release holds this table.** Release `2026.08.02` of the old repo has 27,008 cells
    of it in 5,226 rows, from these 19 books.
14. **What the code has.** `datadesk fetch <source> --saved`, the listing parser, the index,
    the word sources, the OCR envelopes, the records, the acknowledgments and the release are
    generic over a series. `Stage` has `adopted` and `proposed`, and `SkipReason.UNSTAGED`
    exists. QCMR alone today: `TITLE_RULES` and `PERIOD_READERS`, each with one entry.
    One-line placeholders: `checkedtables/grammar.py`, `core/tables/bib_common.py` and
    `core/tables/bib_history.py`. `core/registry/resolve.py` has `labels_for` alone. The
    registry has no `classes.toml`. `select_canonical` raises for two editions that end on one
    day (`docs/plan-notes.md`).

## Scope

This plan archives and publishes the 19 adopted books of the City's feed, FY2009 to FY2027.
The table then holds actual obligations of FY2007 to FY2025, estimates of FY2008 to FY2026 and
adopted budgets of FY2009 to FY2027.

Left for a later plan, each for a reason a run gave:

- **Proposed books.** No whole one is in hand to probe (fact 3). A proposed and an adopted
  book of one year end on one day, so `select_canonical` needs a rule for the pair (fact 14),
  and both print an estimate of one year as of two dates.
- **Books before FY2009.** The City's feed has none (fact 1). The Wayback Machine holds files
  at the City's old addresses that may be whole books of FY2007 and FY2008, and reading one is
  a download that needs the owner's word. The plan of that work adds each as a
  `[[source.capture]]`, as decision 29 did for one QCMR.
- **The fund summary, the revenue schedules and `bib_cross`**, which stay with step 11.

## The check

Each test is written first and fails at `b10bf03`.

| Clause | What it says | Owner | The test that proves it |
| --- | --- | --- | --- |
| H1 | `read_grammar` follows the nine rules of design section 3.1.1. | BH-A | In `packages/checkedtables/tests/test_grammar.py`, one test for each rule, named for it, such as `test_a_closing_row_is_the_parent_of_its_slot_s_pending_rows` and `test_all_slots_gives_the_grand_total_the_category_totals`. `test_a_bold_rule_on_a_page_with_no_style_blocks` gives `style_unavailable`. `test_keys_are_unique_and_every_parent_exists_under_unique`, a Hypothesis test, holds for any row sequence. |
| H2 | The kit's shape is pinned with the new names. | BH-A | `FIELD_SNAPSHOT` and `test_closed_lists_are_pinned` in `test_library_shape.py` gain the grammar's types, with `Values` and `Style` as closed lists. `test_no_bool_parameters_and_at_most_four` passes with no edit. |
| H3 | A title gives its fiscal year and stage, and nothing else does. | BH-B | In `packages/datadesk/tests/core/test_titles.py`: `test_each_budget_in_brief_title_of_the_feed_gives_its_edition`, over the 35 titles of fact 1 as a literal table, gives 19 adopted and 16 proposed editions, each from July 1 to June 30. `test_the_fy2011_proposed_title_is_proposed_whatever_its_file_is_named` (BIB-Q03). `test_a_title_with_no_stage_is_unstaged` (BIB-Q04). `test_a_budget_in_brief_title_of_another_form_is_unrelated`. |
| H4 | A cover confirms the fiscal year. | BH-B | In `packages/datadesk/tests/core/test_fetch.py`: `test_a_budget_in_brief_cover_gives_its_fiscal_year`, over the 14 covers that have words, quoted as printed, the FY2010 contents page among them. `test_a_cover_with_two_fiscal_years_is_ambiguous` and `test_a_cover_with_no_fiscal_year_is_unreadable`. |
| H5 | The 19 books are archived as the City serves them. | BH-B | The run of "The archive run". `test_the_index_holds_the_19_adopted_books` in `tests/test_catalog_data.py` requires 19 `bib` lines, each `adopted`, `whole` and `publisher`, with the shas of `docs/evidence/inventory/bib.tsv`, and no proposed line. |
| H6 | Every heading is a department of the registry, and every class line a class. | BH-C | In `tests/test_bib_history_rows.py`, on the fixtures of every text book: `test_every_block_of_every_text_book_has_a_department_and_no_two_share_one`, `test_every_class_line_has_one_of_the_eight_classes`, and `test_a_heading_the_registry_lacks_stops_its_book`, which plants one and requires a BLOCK. `test_resolve_gives_each_result_of_its_rule` in `packages/datadesk/tests/core/test_resolve.py` holds exact on norm, then on squash, and no prefix match. |
| H7 | The layout is chosen by the caption line, and each column binds under its captions. | BH-C | `test_each_text_book_has_the_layout_its_caption_line_prints` (12 of `five`, FY2026 `six`, FY2027 `seven`). `test_a_five_column_header_dated_fy2027_is_out_of_range`. `test_each_value_column_prints_its_fiscal_year`, which requires the year words over each bound lane to be the edition's year less 2, less 1 and the year itself. |
| H8 | The page's furniture makes no row and loses none. | BH-C | `test_a_wrapped_heading_is_one_department`, `test_a_footnote_mark_is_kept_off_the_name`, `test_the_notes_and_the_page_number_make_no_row` (on FY2026 page 78, whose page number is in a value lane), `test_the_sinking_fund_heading_is_no_debt_service_line` (FY2009 page 75), and `test_each_text_book_has_as_many_blocks_and_rows_as_its_pages_print`, against counts read from the pages by `pdftotext` and filed in `docs/evidence/labeled/bib_history_counts.tsv`. |
| H9 | Every sum the page prints is declared and evaluated. | BH-D | In `tests/test_bib_history_checks.py`: `test_every_check_evaluates_in_every_text_book` (the class lines to their Total, the Totals to "Total, General Fund", and each change column as the column on its right less the one on its left). `test_the_twelve_books_from_fy2016_pass_every_check_with_no_acknowledgment`. |
| H10 | Each failure of FY2009 and FY2010 is the City's print and has a reviewed acknowledgment. | BH-D | `test_fy2009_and_fy2010_fail_only_where_the_page_fails`, which pins each failing instance by row, column and printed operands, and `test_each_acknowledgment_is_used_and_names_its_page`. The pull request shows the owner a 200 dpi crop of each. |
| H11 | A blank cell has a note and no value. | BH-D | `test_the_eight_blank_cells_each_have_a_note_and_publish_no_value`, and `test_a_blank_cell_with_no_note_stops_its_book` on a copy of the records with one note out. |
| H12 | Two books that print one budget agree, or the difference is named. | BH-D | `test_the_prior_adopted_column_is_the_earlier_book_s_budget` compares the FY2026 book with the FY2025 book and the FY2027 book with the FY2026 book by row key, and requires each difference to be a line of `docs/evidence/resolved/bib_history.tsv` with its two pages. |
| H13 | Every cell matches the old release, or the difference is resolved on the page. | BH-D, then BH-E | `docs/evidence/baseline/bib_history_2026.08.02.tsv` holds the old release's rows of fact 13. In `tests/test_bib_history_names.py`, `test_every_cell_of_the_text_books_is_the_old_release_s_or_is_resolved`, and BH-E widens it to the five scans. A test that skips in CI rebuilds the baseline from the folder `DATADESK_OLD_RELEASE` names. |
| H14 | The five scans are read from archived OCR, and every word under the floor has a reading. | BH-E | In `tests/test_bib_history_scans.py`: `test_every_table_pages_record_of_the_scans_is_used`, `test_the_five_scans_pass_their_gates`, `test_every_reading_of_the_scans_is_used`, and `test_a_scan_with_a_page_s_envelope_gone_waits`. |
| H15 | Labeled fixtures tie a number to its department, class and caption. | BH-F | `docs/evidence/labeled/bib_history.tsv`, read from pages rendered at 200 dpi, covers three blocks on the first and the last table page of FY2009, FY2013 and FY2027, with "Total, General Fund". `test_each_labeled_cell_is_the_parsed_cell` in `tests/test_bib_history_names.py`. |
| H16 | Each column has a description, and no two of a layout share one. | BH-D | `tests/test_table_catalog.py` holds `TABLES` as the two tables, and `test_two_columns_of_one_table_never_share_a_description` covers the three layouts. `test_the_budget_column_is_adopted_in_an_adopted_book` in `packages/datadesk/tests/core/test_measures.py`. |
| H17 | The release plan holds the 19 books and leaves Table P-1 as published. | BH-F | In `tests/test_bib_history_release_plan.py`: `test_the_plan_releases_the_19_books`, `test_the_newest_book_that_prints_a_budget_is_canonical`, `test_a_withheld_cell_reaches_no_file`, and `test_two_runs_give_the_same_bytes`. `test_the_rows_of_qcmr_positions_are_release_2026_12_12` holds the rows and checks files of `qcmr_positions` to their published shas. |

H18 is the one clause no pull request can prove before the owner's go.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| H18 | The new release holds the pinned files and follows `2026.12.12`. | The plan that the `--publish` run printed names `previous 2026.12.12`, the 76 editions of `qcmr_positions` and the 19 of the new dataset, and a diff that adds rows and removes or changes none, whose sha the run was given with `--accept-diff`. A read of both buckets finds the files. BH-F quotes the outputs. |

## Shapes the design leaves open

1. **The edition.** A book is `EditionKey("bib", Period(July 1, June 30), stage)`, the fiscal
   year its budget is for. The FY2027 adopted book is `bib:2027-06-30:adopted`, and its stem is
   `bib_2027_06_30_adopted`.
2. **The catalog entry.** A second `[[source]]` reads the feed the QCMR reads:
   `id = "bib"`, `series = "bib"`, `shape = "document_finder"`, the same `listing_url`,
   `category = "Budget in Brief"` and `first_period_end = 2009-06-30`.
3. **The title rule** (`core/listings/titles.py`). `bib_title(title) -> EditionKey |
   SkipReason` reads "FY<YYYY>" and the stage from the title alone, never from the file name:
   "Approved by" gives `adopted`, "Proposed to" gives `proposed` (BIB-Q02, Q03). A title that
   names the book and no stage is `SkipReason.UNSTAGED` (BIB-Q04). Any other is `UNRELATED`.
   `TITLE_RULES` gains `"bib"`. `plan_watch` drops no stage. The saved folder of "The archive
   run" holds the adopted books alone, so `plan_fetch` rejects the 16 proposed links as it
   rejects any listed file the folder lacks, and the index gains no proposed line.
4. **The period reader** (`core/fetch.py`). `bib_period(page1_text) -> Period |
   PeriodRefusal` reads each "FISCAL YEAR <YYYY>" and "Fiscal <YYYY>" phrase of page 1, in any
   case. All must give one year, else `AMBIGUOUS`. None gives `UNREADABLE`. `PeriodRefusal`
   gains no member, and its `NOT_A_QUARTER_END` is never a book's. The cover of FY2009 prints
   "FOR FISCAL YEAR 2009", and page 1 of FY2010 is a contents page that prints "Fiscal 2010".
   The five scans have no word on page 1, so each has a `[[word_source]]` record that gives
   the file to OCR, which skips `confirm_period` as it does for a scanned QCMR (design section
   6.3).
5. **The grammar** (`core/tables/bib_history.py`). One slot, `dept`. Rules, first match wins:
   - the grand total, the label "Total, General Fund" with values, `closes=AllSlots()`;
   - a block's total, the label "Total" with values, `closes=("dept",)`;
   - one rule for each class, whose pattern is the class's registry labels matched whole, with
     values, and `fixed=(("class", <class id>),)`;
   - the heading, any other label with `Values.ABSENT`, `opens="dept"`.

   No rule needs a style, since FY2021 has no bold (fact 7). Keys are `Unique()`.
   `bib_common.py` holds what the family's three tables will share: the test for a page's
   title lines, and the join of a wrapped heading, a value-less line above another value-less
   line, each a WARN `joined_label`. The body stops at "Total, General Fund" or at the first
   numbered note, and the page number is dropped by its place under the last row.
6. **The row key.** `read_grammar` keys a row by the printed heading. `link_departments` then
   resolves each distinct heading once, sets `KeyedRow.entity`, and writes the department's id
   in place of the heading, so a row's key is `dept=phl_dept_board_of_ethics|class=
   phl_class_personal_services`, a block's Total is `dept=<id>|line=total`, and the last row is
   `line=total_general_fund`. A heading the registry lacks is a BLOCK for this table, by
   `identity_required` of section 7.3, since a key made of a printed spelling would start a
   new series at every respelling. Two headings of one book that resolve to one id are
   `duplicate_row`. Design section 7.1 says `dept` comes "from the running section", and this
   plan makes that the section's entity.
7. **`link_departments` and `resolve`.** Both keep the design's signatures (sections 3.2 and
   5.3). `resolve` and the four types of a `Resolution` join `core/registry/`, as step 8 would
   have built them. `link_departments` goes in a new `core/tables/common.py` and not in
   `supp_common.py`, since the first table to use it is not a supplemental one. The import
   contract "family helpers do not import table modules" gains the module.
8. **Classes.** `data/registry/classes.toml` holds eight `[[class]]` entities, named for what
   the book prints, such as `phl_class_personal_services` and
   `phl_class_employee_benefits`, each with its spellings and their fiscal years. Design
   section 7.2 says "major classes 100 to 900". The book prints no class number, and
   "Materials, Supplies & Equip." joins two of them, so the numbers wait for the supplemental
   report, which prints them. The class is a part of the row key. `Dim` gains no member and
   `ReleaseRow` no field.
9. **Departments.** `departments.toml` gains the sub-department blocks, each an entity with
   its parent, and `aliases/bib_history.toml` holds each spelling that Table P-1 does not
   print. Ids come from the old repo's `config/entities.yml` where it has one. A department
   that changes name or splits follows decisions 23, 32 and 33: one entity where the City
   renamed it, and where a book prints an earlier year's amount of a row that another row
   replaced, the cell is parsed, checked and left out by a `[[dataset.withheld]]` record.
10. **The columns.** The three eras are the prototype's `_bib_history` (design section 2.2,
    `docs/prototype/vocab/tables.py`): `prior_actual`, `prior_adopted`, `estimate`, `budget`,
    and the changes `prior_increase`, `estimate_increase` and `budget_increase`, each a
    `Derived(How.DIFFERENCE)` dated at its later year (decision 28). The budget is
    `Version.ADOPTED` in an adopted book. Each amount is `USD` at scale 1. An era's signature
    is its caption line of fact 5. The three change columns share one caption, so
    `bind_columns` binds them left to right, and the change checks then hold each to its
    neighbours.
11. **The checks.** `checks_for` declares `sections_add_up`, one `ChildrenSum` over every
    value column at both levels, and a `RowDifference` for each change column of the era.
    The cross-edition check stays with step 8 (decision 24). H12 holds the one overlap by a
    test.
12. **The dataset.** `[[dataset]] id = "bib_obligation_history"`, `tables = ["bib_history"]`,
    `vintage = "all_vintages"`. Every column of every book publishes with its book, and the
    newest book that prints a subject is canonical. So the FY2026 adopted budget publishes
    twice, from the FY2026 book and from the FY2027 book, and the FY2027 book's row is
    canonical.

## Pull requests

One GitHub stack on `main`, bottom first. Each pull request gets one Build session on Opus.
BH-B uses none of BH-A's code and stacks on it so that the stack lands whole.

### BH-A, `bib-obligation-history/a-grammar`: the kit's row grammar

- Owns H1 and H2. Builds `Values`, `Style`, `AllSlots`, `RowRule`, `Unique`, `Occurrences`,
  `RowGrammar` and `read_grammar` as design sections 2.1 and 3.1.1 give them.
- Files: `packages/checkedtables/src/checkedtables/grammar.py`, `rows.py` if `RowMatch`
  needs it, `packages/checkedtables/tests/test_grammar.py`, `test_library_shape.py`,
  `docs/design.md` (section 18.4's line that schedules the grammar at step 8),
  `docs/deviations/step-11.md`, `docs/progress.md`.

### BH-B, `bib-obligation-history/b-archive`: the 19 adopted books

- Owns H3, H4 and H5. Builds shapes 1 to 4 and runs "The archive run".
- Files: `core/listings/titles.py`, `core/fetch.py`, `data/catalog.toml`,
  `data/index.jsonl`, `data/records/bib/` (five `[[word_source]]` files), their tests,
  `packages/datadesk/tests/shell/test_fetch_command.py` (its count of index lines),
  `tests/test_catalog_data.py`, `docs/evidence/inventory/bib.tsv`, `docs/design.md`
  (sections 3.2, 4.2 and 6.3), `docs/evidence/coverage.tsv`, `CLAUDE.md` (the held folder),
  `docs/deviations/step-11.md`, `docs/progress.md`.

### BH-C, `bib-obligation-history/c-text-books`: the parser on the 14 text books

- Owns H6, H7 and H8. Builds shapes 5 to 10 but the `TABLES` entry.
- Files: `core/registry/resolve.py`, `core/registry/model.py`, `shell/loaders/registry.py`,
  `core/tables/common.py`, `core/tables/bib_common.py`, `core/tables/bib_history.py`,
  `data/registry/classes.toml`, `data/registry/departments.toml`,
  `data/registry/relations.toml`, `data/registry/aliases/bib_history.toml`, `pyproject.toml`
  (the import contract), the word fixtures of the 107 table pages of the 14 text books, which
  `datadesk fixture` writes from the archive, `tests/test_bib_history_rows.py`, the tests of
  the registry, `docs/evidence/labeled/bib_history_counts.tsv`, `docs/design.md` (sections
  5, 7.1, 7.2 and 12), `docs/evidence/coverage.tsv`, `docs/evidence/dossiers/BIB.md` (the
  three claims fact 9 and fact 4 correct), `docs/deviations/step-11.md`, `docs/progress.md`.

### BH-D, `bib-obligation-history/d-checks`: the sums, the notes and the old release

- Owns H9 to H13 and H16. Builds shapes 11 and 12, the `TABLES` entry, the blank-cell notes
  and the acknowledgments. `datadesk acks migrate` proposes the acknowledgments from the old
  repo's `config/layouts/budget-in-brief.yml`, whose records of the family's other tables it
  prints as unmatched, and the session reviews each proposal against the page.
- Files: `core/tables/bib_history.py`, `core/tables/catalog.py`, `data/catalog.toml`,
  `data/records/bib/`, `data/acks/bib_history/`, `tests/test_bib_history_checks.py`,
  `tests/test_bib_history_names.py`, `tests/test_table_catalog.py`, `tests/test_canary.py`
  and `tests/golden/canary_manifest.json`, `tests/test_positions_release_plan.py` where a
  second dataset moves a pin, `docs/evidence/baseline/bib_history_2026.08.02.tsv`,
  `docs/evidence/resolved/bib_history.tsv`, `docs/design.md`, `docs/deviations/step-11.md`,
  `docs/progress.md`.

### BH-E, `bib-obligation-history/e-scans`: FY2011 to FY2015

- Owns H14 and the scans' half of H13. Writes a `[[table_pages]]` record for each scan with
  the pages of fact 2, runs `datadesk ocr` and, on the owner's go, `datadesk ocr --spend` for
  the 39 pages, then reads each word under the floor from a 200 dpi crop (decision 30).
- Files: `data/records/bib/`, `data/acks/bib_history/`, `data/registry/aliases/bib_history.toml`
  (OCR spellings of a heading, each with its edition's sha), the word fixtures of the 39
  pages, `tests/test_bib_history_scans.py`, `tests/test_bib_history_names.py`,
  `docs/evidence/resolved/bib_history.tsv`, `docs/deviations/step-11.md`, `docs/progress.md`.

### BH-F, `bib-obligation-history/f-release`: the release

- Owns H15, H17 and H18. Draws the reading sheets with `datadesk readings`, runs the dry run
  and, on the owner's go, the release.
- Files: `tests/test_bib_history_release_plan.py`, `tests/test_bib_history_names.py`,
  `docs/evidence/labeled/bib_history.tsv`, `docs/evidence/crops/bib_history.tsv`,
  `docs/design.md` (section 15, by the owner's answer to question 2), `docs/progress.md`,
  `docs/followups.md`, `CLAUDE.md` if a command's text changes.

## What needs the owner's go

Each is asked in the Build session that does it, and none is covered by the go to build.

1. **The archive run (BH-B).** The session saves the 19 files of fact 2 from
   `https://www.phila.gov/media/...` through Chrome, as step 3 did for the QCMR
   (`docs/plans/step-03.md`, "The saved folder"), into
   `~/DataProjects/phillyledger-held/bib-city/` with the feed's body and `responses.tsv`. It
   asks first with the table of fact 2: the address, the file name and the size of each, 85
   MB in all. A saved file whose sha256 differs from the table's is a new upload and goes to
   him before any run. Then `datadesk fetch bib --saved <folder>` writes the 19 files to the
   archive bucket, which needs his go too.
2. **The Textract spend (BH-E).** 39 calls, one for each scanned table page. AWS's public
   price for a page of tables, as this session recalls it and did not check it, is 1.5 cents,
   about 59 cents in all. The Build session quotes the price page before it asks.
3. **The reading sheets and the release (BH-F).** He looks at each scan's sheet before a
   release that holds its readings (decision 30), and the publish needs his go with the
   dry run's diff.
4. **Each landing.**

## Questions for the owner

These were put to him in this session on December 12, 2026. His answers are recorded below
them once he gives them.

1. **Which books.** Recommended: the 19 adopted books, FY2009 to FY2027, with the proposed
   books and the books before FY2009 left for a later plan ("Scope").
2. **The finish test.** Step 11's check in design section 15 says nothing of this table. This
   plan holds the table's own check, and adds one sentence under step 11 that names the plan.
   Only he may change a check (hard rule 2). Recommended: yes.
3. **How the books reach the archive.** Recommended: a Build session saves the City's 19
   files through Chrome, as for the QCMR. The other choices are that he saves them himself, or
   that the copies in `../gov-budget-data` are archived as they are (fact 2).
4. **What is published.** Recommended: a dataset `bib_obligation_history`, in whole dollars
   as printed, every column of every book with its book, and the newest book canonical (shape
   12).

## Calls the owner may overturn

Each is the recommended choice, and a later release can replace it.

- A row's key holds the department's registry id and the class's, and the heading as printed
  is no field of the release (shape 6). A class line publishes its own printed label.
- The eight classes are named for what the book prints, with no class number (shape 8).
- A heading the registry lacks stops its book, where the design's default for a grammar table
  is a warning (shape 6).
- A blank cell publishes no value, though its row's changes give 0 (fact 8).
- Each failing sum of FY2009 and FY2010 publishes as printed with an acknowledgment, as the
  old release did (fact 9).
- The cross-book agreement of fact 11 is a test and no published check, until step 8
  (decision 24).
- A prior-year cell at a department seam is withheld, as decision 32 did for Table P-1.
- The 39 scanned pages get new Textract calls, and the old repo's cached responses are used
  only to compare.

## Risks to probe

- **The change columns bind by order alone.** Three lanes print one caption, and
  `bind_columns` gives each the first unbound candidate (`columns.py`, "Of candidates with the
  same caption and group the first declared binds"). H7's year test and H9's differences are
  what hold a swap.
- **A lane from eight pages of values.** `lanes_from_values` reads the body. The FY2026 page
  number sits in a value lane (fact 7), and the grand total is two digits wider than any row.
- **The heading rule is the last rule.** Any value-less line that is no class and no total
  opens a department, so a note line, a title line or a wrapped half must be cut before
  `read_grammar` (BIB-Q20, Q24, Q25). H8's count test is the guard.
- **A blank operand.** What a `RowDifference` and a `ChildrenSum` give for a cell with a
  `BLANK_CELL` note decides H11's rows, and the sketch could not compute 11 change checks.
- **The FY2010 contents page.** `bib_period` must read "Fiscal 2010" and take no other year
  from a line of contents (shape 4).
- **OCR of a heading.** A scan's heading can come back respelled, and the old release read
  "First Judicial District Personal Services" as one label four times. An OCR spelling is an
  alias with its edition's sha, never a looser match (design section 7.2).
- **The FY2012 total.** Its row differences miss by 1 (fact 10), which is an acknowledgment
  if OCR reads what the eye read.
- **A second dataset.** `tests/test_canary.py`, the golden manifest, `tests/test_table_catalog.py`
  line 283 and the pins of `tests/test_positions_release_plan.py` each assume one. BH-D moves
  them, and H17 holds Table P-1's files to their published shas.
- **Sizes.** `grammar.py` is estimated at 260 lines, `bib_common.py` at 60 and
  `bib_history.py` at 100. Each pull request counts what it adds and says so in
  `docs/progress.md`.

## Notes this plan leaves

- For the plan of the proposed books: the tie of two stages in `select_canonical`, the two
  estimates of one year, and the whole proposed files to save (fact 1).
- For the plan of the books before FY2009: the Wayback Machine's files at the City's old
  addresses.
- For step 8: `read_grammar`, `resolve` and `link_departments` are built here, and
  `cross_edition_checks` is not.
- For step 11: the title rule, the period reader, `bib_common.py` and the 19 archived books
  are built here. Its check stands for the other three tables.

## Codex review

Not yet run.

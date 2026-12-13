# Budget in Brief: department obligations by class

This plan takes a Plan run and Codex's review of the plan (`docs/plans/README.md`, "Which track
a step runs on"). Its diff adds published values and changes the kit's public shape, so the
light track does not fit. The work is one of the four tables of step 11 of design section 15,
built ahead of steps 8 to 10. Step 11's check names nothing of this table, so the plan holds
its own check table. Its design changes are recorded in `docs/deviations/step-11.md`.
Decisions 37 to 40 of design section 16 record the owner's answers to its four questions.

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

On December 12, 2026, after those answers, he sent this session two messages:

- "Are we planning on reconciling the department entities with the departments from the qcmr
  position tables? They are the same entities".
- "Yes, add it". The session had asked him the same thing twice. Its message ended "Do you
  want me to add a test to the plan in pull request 94 that catches one department filed
  under two ids, or leave the plan as it is?" The app's box asked "Add a test to the plan that
  catches one department filed under two ids?" with the buttons "Yes, add it" and "Leave as
  is". The session cannot tell whether he typed his reply or pressed the button.

Before the second message he was shown the session's answer to the first. It said the plan
files both tables under one registry, with the Board of Ethics key of shape 7 as its example.
It gave the heading counts of fact 12 as they stood, 151 headings with 66 known, and the four
seams of fact 11. It said no test caught a respelled department given a second id. The rule
and its tests, in shape 9 and H6, and the counts added to fact 12 are this session's working
out and not his words. So is this reading: his first message settles no seam of shape 9, and
each still goes to him with its pages.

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
   each sidecar's address equals the feed's link. They are 84,787,584 bytes in all. A survey
   read the Wayback Machine's index with `curl`. The SHA-1 of 16 of the 19 equals the digest
   of a capture: of the feed's address for FY2018 to FY2026, and of an older City address for
   FY2009, FY2011, FY2012 and FY2014 to FY2017. The held FY2010, FY2013 and FY2027 books match
   no capture in the survey's files.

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

3. **The old repo holds no other whole book.** Its other files are cut pages: the adopted
   books of FY2006 to FY2008, of 9, 8 and 8 pages (BIB-Q07), and the proposed books of FY2022
   to FY2027, of 7 or 8 pages (BIB-Q08). Decision 1 allows whole documents only. The cut
   proposed files of FY2024 to FY2027 print most glyphs as `(cid:N)`, which the City's whole
   files may not. The survey found one whole proposed book elsewhere on this machine, outside
   both repositories: FY2026, of 1,664,508 bytes, whose SHA-1 equals the digest of a capture
   of the City's address. No session probed it.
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
   one in FY2021 (page 79). Six of the eight are an actual or an estimate and two a budget.
   Nine row differences and eight department sums read one of them. Each blank reads as 0 by
   its row's printed changes, and design section 8 gives such a check `MISSING_OPERAND`,
   "never a failure, never zero". The kit blocks a blank value cell unless a `BLANK_CELL` note
   names it. A class's label prints once in each block, so a page prints it many times:
   FY2009 page 73 prints "Contrib., Indemnities & Taxes" under two departments, and one of the
   two lines has the blank.
9. **The sums hold from FY2016 on, and fail 14 times in FY2009 and FY2010.** A sketch summed
   each block to its Total, the Totals to "Total, General Fund", and each change column
   against its neighbours. The 12 text books from FY2016 to FY2027 pass, apart from the checks
   that read a blank cell. FY2009 fails 7 and FY2010 fails 7, each by the City's print:
   - FY2009 page 75, District Attorney: the Total's first change prints 1,890,834, where its
     class lines add to 1,668,805 and the columns beside it differ by 1,668,805 (BIB-Q53). Two
     failures.
   - FY2009 page 80, "Total, General Fund": three columns print 4 under the sum of the
     departments, and neither change is the difference of the columns beside it. Five
     failures.
   - FY2010 page 80, Refunds: "Contrib., Indemnities & Taxes 234,892 9,608 244,500 244,500
     250,000". The second change repeats the estimate, where 250,000 less 244,500 is 5,500, on
     the class line and on the Total (BIB-Q54). Two failures.
   - FY2010 page 81, "Total, General Fund": three columns miss the sum of the departments, by
     8, by 3,935,121 and by 2, and neither change is the difference of the columns beside it.
     Five failures.

   The dossier's BIB-Q52, a FY2009 total rounded to thousands, is not what the page shows.
10. **Five books are scans, with 39 table pages.** FY2011 to FY2015 have no word on any table
    page (BIB-Q36): 8, 8, 8, 8 and 7 pages, all upright and cleanly printed, five columns. The
    old release read 6,476 cells from them through Textract. Read by eye, the FY2012 "Total,
    General Fund" misses its two row differences by 1 dollar each. The old repo caches a
    Textract response for each page, keyed by these same shas. In the response of FY2011 page
    87, the words under confidence 95 are "-", "L.&I.", "0" and "-64-": one is in a heading
    and one is the page number, so not every such word is in a value cell.
11. **Two books print one fiscal year's adopted budget.** The FY2026 book's "Fiscal Year 2025
    Adopted Obligations" equals the FY2025 book's budget in 259 of the 261 rows both print. The
    two that differ are Finance's "Payments to Other Funds" and its Total, where 31,006,714
    moved to a new block, "Finance-Payment to Housing Trust Fund". The FY2027 book against the
    FY2026 book agrees in 286 of 290. Rows that only one book prints are amounts under a new
    name. The FY2025 book's page 84 prints "Streets (2)" with a budget Total of 107,541,318,
    and the FY2026 book's page 85 prints that amount as the FY2025 adopted Total of
    "Sanitation". The registry has two departments there: `phl_dept_streets`, named Streets to
    FY2013 and from FY2026, and `phl_dept_streets_sanitation`, named Sanitation from FY2026.
    Its one spelling for the years between holds in Table P-1 alone.
12. **The registry knows under half the headings.** The 23 files with words on this machine,
    the cut ones among them, print 151 distinct headings. 66 match a registry label and 85
    match none: the registry spells departments as Table P-1 does, and it has no
    sub-department block. The old repo's `config/entities.yml` has an id for each, such as
    `phl_finance_indemnities`. The row file of Table P-1, `data/rows/qcmr_positions.toml`,
    names 72 departments, which are all the registry has, and none has a parent. The old
    release (the 19 `resolved/budget_in_brief_adopted_fy*` tables of
    `gov-budget-data-2026.08.02.tar.gz`) files this table under 99 ids. 68 are among the 72,
    which leaves out Aviation, the Board of Pensions, Water and the Water, Sewer and Stormwater
    Rate Board. 26 are blocks that it files under another department. One is the General Fund,
    for the last row. Four are departments it files under no other. Two of the four print no
    "Personal Services" amount, the Art Museum and the Sinking Fund Commission. Two print one:
    the Office of Prison Oversight, in the FY2026 and FY2027 books, and
    `phl_dept_streets_transportation`, the heading "Streets-Transportation" of the FY2015 to
    FY2017 books. Decision 33 made "Streets - Transportation" a name of `phl_dept_streets`, so
    that old id, ported as it is, would put one department under two ids. A block shares its
    book with its department's own heading in 334 of 336 cases, and the two others are the
    Disposal block in the FY2026 and FY2027 books. These counts follow the old release's
    filing, which this session did not hold to the pages.
13. **The old release holds this table, with gaps in the scans.** Release `2026.08.02` of the
    old repo has 27,008 cells of it in 5,226 rows, from these 19 books. It has no "Total,
    General Fund" for FY2014, though the old Textract response of page 79 reads one. Nine
    other cells of the scans' rows are absent (four in FY2011, two in FY2012, two in FY2013,
    one in FY2014), and FY2014's Board of Ethics Total has no estimate, with the text
    ". 908,942".
14. **What the code has.**
    - Generic over a series: `datadesk fetch <source> --saved`, the listing parser, the index,
      the word sources, the OCR envelopes, the records and the release. `Stage` has `adopted`
      and `proposed`, and `SkipReason.UNSTAGED` exists.
    - QCMR alone: `TITLE_RULES` and `PERIOD_READERS`, each with one entry.
    - One-line placeholders: `checkedtables/grammar.py`, `core/tables/bib_common.py` and
      `core/tables/bib_history.py`. `core/registry/resolve.py` has `labels_for` alone, and the
      registry has no `classes.toml`.
    - `load_legacy_acks` refuses the old repo's `config/layouts/budget-in-brief.yml` as
      `legacy_wrong_type`: the file lists document ids where the loader wants one pattern, its
      ids have no quarter, and its pages are pages of the whole book.
    - An acknowledgment file is filed by dataset, `data/acks/<dataset>/<stem>.toml`
      (`shell/loaders/acks.py`, line 228, and `core/checks/run.py`, lines 204 to 207).
    - `blank_cells` finds a note by its page, its printed label and its column
      (`core/records.py`, lines 425 to 439), and by no row.
    - `RowKey` wants its parts in ascending order of name, so `class` comes before `dept`.
    - `DatasetSpec` has no `identity_required`, and the catalog's loader refuses the field.
    - `datadesk ocr --spend` calls Textract for every declared page with no envelope, of every
      series (`shell/cli.py`, lines 783 to 788).
    - `core/fetch.py` has two of the plain-text values that wait for the plan that next
      changes their file: `StoreObject.dest_key` and `Rejection.reason` (`docs/progress.md`,
      on the type rules).
    - `select_canonical` raises for two editions that end on one day (`docs/plan-notes.md`).
    - These tests count across every series or dataset: `tests/test_archive_inventory.py`
      (26 word sources), `packages/datadesk/tests/shell/test_gather.py` (26 records files and
      the list of acknowledgment files), `tests/test_word_fixtures.py` (168 fixtures, and one
      held folder to regenerate from), `tests/test_positions_checks.py` (76 editions from
      `check_all`, and the count of readings), `tests/test_qcmr_positions.py` (26 table-page
      records), `tests/test_table_catalog.py` (one table) and `tests/test_canary.py` with its
      golden manifest (one dataset).

## Scope

This plan archives and publishes the 19 adopted books of the City's feed, FY2009 to FY2027.
The table then holds actual obligations of FY2007 to FY2025, estimates of FY2008 to FY2026 and
adopted budgets of FY2009 to FY2027.

Left for a later plan, each for a reason a run gave:

- **Proposed books.** One whole proposed book is in hand, and none was probed (fact 3). A
  proposed and an adopted book of one year end on one day, so `select_canonical` needs a rule
  for the pair (fact 14), and both print an estimate of one year as of two dates.
- **Books before FY2009.** The City's feed has none (fact 1). The Wayback Machine holds files
  at the City's old addresses whose names and dates suggest whole books back to FY2003
  ("Notes this plan leaves"). None was read, since reading one is a download that needs the
  owner's word. The plan of that work adds each as a `[[source.capture]]`, as decision 29 did
  for one QCMR.

The owner chose this scope on December 12, 2026 (decision 37).
- **The fund summary, the revenue schedules and `bib_cross`**, which stay with step 11.

## The check

Each test is written first and fails at `b10bf03`. The owner made these clauses the table's
finish test on December 12, 2026 (decision 38).

| Clause | What it says | Owner | The test that proves it |
| --- | --- | --- | --- |
| H1 | `read_grammar` follows the nine rules of design section 3.1.1. | BH-A | In `packages/checkedtables/tests/test_grammar.py`, one test for each rule, named for it, such as `test_a_closing_row_is_the_parent_of_its_slot_s_pending_rows` and `test_all_slots_gives_the_grand_total_the_category_totals`. `test_a_bold_rule_on_a_page_with_no_style_blocks` gives `style_unavailable`. `test_keys_are_unique_and_every_parent_exists_under_unique`, a Hypothesis test, holds for any row sequence. |
| H2 | The kit's shape is pinned with the new names. | BH-A | `FIELD_SNAPSHOT` and `test_closed_lists_are_pinned` in `test_library_shape.py` gain the grammar's types, with `Values` and `Style` as closed lists. `test_no_bool_parameters_and_at_most_four` passes with no edit. |
| H3 | A title gives its fiscal year and stage, and nothing else does. | BH-B | In `packages/datadesk/tests/core/test_titles.py`: `test_each_budget_in_brief_title_of_the_feed_gives_its_edition`, over the 35 titles of fact 1 as a literal table, gives 19 adopted and 16 proposed editions, each from July 1 to June 30. `test_the_fy2011_proposed_title_is_proposed_whatever_its_file_is_named` (BIB-Q03). `test_a_title_with_no_stage_is_unstaged` (BIB-Q04). `test_a_budget_in_brief_title_of_another_form_is_unrelated`. |
| H4 | A cover confirms the fiscal year. | BH-B | In `packages/datadesk/tests/core/test_fetch.py`: `test_a_budget_in_brief_cover_gives_its_fiscal_year`, over the 14 covers that have words, quoted as printed, the FY2010 contents page among them. `test_a_cover_with_two_fiscal_years_is_ambiguous` and `test_a_cover_with_no_fiscal_year_is_unreadable`. |
| H5 | The 19 books are archived as the City serves them. | BH-B | The run of "The archive run". `test_the_index_holds_the_19_adopted_books` in `tests/test_catalog_data.py` requires 19 `bib` lines, each `adopted`, `whole` and `publisher`, with the shas of `docs/evidence/inventory/bib.tsv`, and no proposed line. |
| H6 | Every heading is the right department of the registry, and every class line a class. | BH-C | In `tests/test_bib_history_rows.py`, on the fixtures of every text book: `test_every_block_of_every_text_book_has_a_department_and_no_two_share_one` and `test_every_class_line_has_one_of_the_eight_classes`. `test_each_heading_is_filed_as_the_labeled_file_says` holds every distinct heading of every book to `docs/evidence/labeled/bib_history_headings.tsv`, a person's list of heading, fiscal years and entity. `test_each_seam_has_a_page_on_either_side` requires, for each seam of shape 9, a fixture of the last book before it and the first after, with the entity each heading takes. `test_a_heading_the_registry_lacks_stops_its_book` plants one and requires a BLOCK. `test_resolve_gives_each_result_of_its_rule` in `packages/datadesk/tests/core/test_resolve.py` holds exact on norm, then on squash, and no prefix match. Four more in `tests/test_bib_history_rows.py` hold one department to one id, by the rule of shape 9. `test_a_department_with_no_parent_is_one_of_table_p_1_or_is_listed` reads the registry: each department with no parent is an entity of `data/rows/qcmr_positions.toml` or a row of `docs/evidence/labeled/bib_history_departments.tsv`, and each row of that file is used. `test_a_block_shares_its_book_with_its_department_or_is_listed` reads the headings file: an entity with a parent is filed in a book only where a heading of that book is filed under its parent, or the departments file lists it for that book. `test_a_listed_department_prints_personal_services_only_where_its_row_says` holds that file's "Personal Services" mark to the rows of the fixtures. `test_a_department_under_a_second_id_is_named` plants a second id for a department of Table P-1, once with no parent and once as a block, and requires the two rules to name it. |
| H7 | The layout is chosen by the caption line, and each column binds under its captions. | BH-C | `test_each_text_book_has_the_layout_its_caption_line_prints` (12 of `five`, FY2026 `six`, FY2027 `seven`). `test_a_five_column_header_dated_fy2027_is_out_of_range`. `test_each_value_column_prints_its_fiscal_year`, which requires the year words over each bound lane to be the edition's year less 2, less 1 and the year itself. |
| H8 | The page's furniture makes no row and loses none. | BH-C | `test_a_wrapped_heading_is_one_department`, `test_a_footnote_mark_is_kept_off_the_name`, `test_the_notes_and_the_page_number_make_no_row` (on FY2026 page 78, whose page number is in a value lane), `test_the_sinking_fund_heading_is_no_debt_service_line` (FY2009 page 75), `test_a_row_s_key_and_its_parent_s_hold_the_department_s_id`, and `test_each_text_book_has_as_many_blocks_and_rows_as_its_pages_print`, against counts read from the pages by `pdftotext` and filed in `docs/evidence/labeled/bib_history_counts.tsv`. |
| H9 | Every sum the page prints is declared, and every instance has the outcome the page gives it. | BH-D | In `tests/test_bib_history_checks.py`: `test_every_text_book_has_an_instance_for_each_total_column_and_change` builds the expected instance keys from the parsed rows alone, one for each department Total and column, one for the grand total and column, and one for each row and change column, and requires `check_all`'s results to have exactly those keys. `test_each_instance_passes_or_is_one_of_the_named_others` requires `PASS` of every instance but the 14 failures of H10 and the 17 that read a blank cell, which are `MISSING_OPERAND` (fact 8: nine row differences and eight department sums). |
| H10 | Each failure of FY2009 and FY2010 is the City's print and has a reviewed acknowledgment. | BH-D | `test_fy2009_and_fy2010_fail_only_where_the_page_fails` pins the 14 failing instances of fact 9 by check, row, column and printed operands. `test_each_acknowledgment_of_the_text_books_is_used_and_names_its_page` reads the committed files of `data/acks/bib_obligation_history/` through `gather_repo` and `check_all`. The pull request shows the owner a 200 dpi crop of each. |
| H11 | A blank cell has a note of its own row and no value. | BH-D | `test_the_eight_blank_cells_each_have_a_note_and_publish_no_value`. `test_a_blank_cell_with_no_note_stops_its_book`, on a copy of the records with one note out. `test_a_note_of_one_row_excuses_no_other_row_of_its_page`, which blanks the same column of the other "Contrib., Indemnities & Taxes" line of FY2009 page 73 and requires `blank_cell`. `test_a_blank_cell_note_names_its_row_where_the_label_repeats` in `packages/datadesk/tests/shell/test_load_records.py`. |
| H12 | Two books that print one budget agree, or the difference is named. | BH-D | `test_the_prior_adopted_column_is_the_earlier_book_s_budget` compares the FY2026 book with the FY2025 book and the FY2027 book with the FY2026 book over the union of their row keys. Each amount that differs, and each row that one book alone prints, must be a line of `docs/evidence/resolved/bib_history.tsv` with its two pages. |
| H13 | Every cell of the 14 text books matches the old release, or the difference is resolved on the page. | BH-D | `docs/evidence/baseline/bib_history_2026.08.02.tsv` holds the old release's rows of fact 13. A test that skips in CI rebuilds it from the folder `DATADESK_OLD_RELEASE` names, after it checks the old manifest's sha and each file's sha against the manifest, as `tests/test_positions_names.py` does. In `tests/test_bib_history_names.py`, `test_every_cell_of_the_text_books_is_the_old_release_s_or_is_resolved` compares the union of old and new cells by edition, department, class and column: the value, and whether there is one. Each difference, a cell that one side lacks included, must be a line of the resolved file with its page. |
| H14 | The five scans are read from archived OCR, their value cells are reviewed, and their rows, sums and old cells hold as the text books' do. | BH-E | In `tests/test_bib_history_scans.py`: `test_every_table_pages_record_of_the_scans_is_used`. `test_every_value_cell_with_a_word_under_the_floor_has_a_reading`, which lists those cells from the archived envelopes' fixtures and the bound lanes, apart from the records. `test_a_scan_with_a_needed_reading_out_stops`. `test_every_reading_of_the_scans_is_used`. `test_a_scan_with_a_page_s_envelope_gone_waits`. `test_each_scan_has_the_five_column_layout_and_its_years` and `test_every_heading_of_the_scans_is_filed_as_the_labeled_file_says`, which hold a heading or a caption that OCR respelled to its evidence. `test_each_instance_of_the_scans_passes_or_is_one_of_the_named_others`, as H9 and H10, with the scans' acknowledgments and blank notes. `test_every_cell_of_the_scans_is_the_old_release_s_or_is_resolved`, as H13, with the gaps of fact 13 each resolved by its page. `test_the_five_scans_pass_their_gates`. |
| H15 | Labeled fixtures tie a number to its department, class and caption, in each layout. | BH-F | `docs/evidence/labeled/bib_history.tsv`, read from pages rendered at 200 dpi, covers three blocks and "Total, General Fund" on the first and the last table page of FY2009, FY2013, FY2026 and FY2027. FY2026 is the one six-column book, and its lines name both FY2025 columns and both changes. `test_each_labeled_cell_is_the_parsed_cell` in `tests/test_bib_history_names.py`. |
| H16 | Each column is described as the page means it. | BH-D | `test_the_three_layouts_have_the_pinned_measures` in `packages/datadesk/tests/core/test_bib_history_measures.py` holds, for an adopted FY2025, FY2026 and FY2027 scope, each column's kind, version, window, period, unit, scale, basis, operands in order and `value_year` to a literal table. `test_the_prior_change_of_fy2027_ends_june_30_2026`. `tests/test_table_catalog.py` holds `TABLES` as the two tables, and `test_two_columns_of_one_table_never_share_a_description` covers the three layouts. |
| H17 | The release plan holds the approved cells of the 19 books and leaves Table P-1 as published. | BH-F | In `tests/test_bib_history_release_plan.py`: `test_the_plan_releases_the_19_books`. `test_the_released_cells_are_the_approved_cells`, which reads the plan's Parquet file and its CSV file back and compares their typed rows with the baseline as H13 and H14 resolved it, less exactly the withheld set. `test_no_rows_file_holds_a_withheld_cell_and_the_manifest_lists_each_record`. `test_the_newest_book_that_prints_a_budget_is_canonical`. `test_the_plan_gives_the_pinned_data_files`, with the shas of the new dataset's data files beside those of `qcmr_positions`, which stay those of release `2026.12.12`. |

H18 is the one clause no pull request can prove before the owner's go.

| Clause | What it says | The run that proves it |
| --- | --- | --- |
| H18 | The new release holds the pinned files and follows `2026.12.12`. | The plan that the `--publish` run printed names `previous 2026.12.12`, the 76 editions of `qcmr_positions` and the 19 of the new dataset, and a diff that adds rows and removes or changes none, whose sha the run was given with `--accept-diff`. Read back as the release of `2026.12.12` was (`docs/progress.md`): the release bucket holds the manifest, `SHA256SUMS` and the data files with the shas H17 pins, `SHA256SUMS` agrees with their bytes, the archive bucket holds the same bytes under `staged/`, and `releases/latest.json` names the release and its manifest's sha, which differs from the dry run's by `created_at` alone. BH-F quotes the outputs. |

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
5. **The two plain-text values of `core/fetch.py`.** BH-B changes the file, so it gives them
   their types (fact 14). `StoreObject.dest_key` becomes a `StoreKey`, a `str` subclass whose
   constructor checks the form `pdf/<2 hex>/<64 hex>.pdf`. `Rejection.reason` becomes
   `HttpFailure(status) | PeriodRefusal | Refusal`, where `Refusal` is a closed list of the
   other codes the file gives today: `content_alias`, `superseded_sha_relisted`,
   `listed_before_current`, `period_mismatch` and `period_unsupported`. The pull request's
   text still prints `http_404` and each code as it does. The pin test and the design change
   with it (hard rule 6). The plain-text values of other files wait for their own files' next
   change.
6. **The grammar** (`core/tables/bib_history.py`). One slot, `dept`. Rules, first match wins:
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
7. **The row key.** `read_grammar` keys a row by the printed heading. `link_departments` then
   resolves each distinct heading once, sets `KeyedRow.entity`, and builds each key again
   with `RowKey.of`, the department's id in place of the heading, and each row's `parent`
   with it. A class line is `class=phl_class_personal_services|dept=phl_dept_board_of_ethics`,
   a block's Total is `dept=<id>|line=total`, and the last row is `line=total_general_fund`.
   Two headings of one book that resolve to one id are `duplicate_row`. Design section 7.1
   says `dept` comes "from the running section", and this plan makes that the section's
   entity, since a key made of a printed spelling would start a new series at every
   respelling.
8. **A heading the registry lacks.** `link_departments` gives WARN for an `Unknown`, as design
   section 5.2 says. `bib_history.parse` returns `Failed` with a BLOCK `unknown_department` for
   each, since its key needs the id. The catalog gains no `identity_required` field.
9. **Departments and their seams.** `departments.toml` gains the sub-department blocks, each
   an entity with its `parents`, and `aliases/bib_history.toml` holds each spelling that Table P-1
   does not print. Ids come from the old repo's `config/entities.yml` where it has one.

   The two tables share one set of departments, so a heading is filed one of three ways. It
   is a department that the row file of Table P-1 names, reached by its name or by an alias.
   Or it is a block: a new entity whose parent is such a department, in a book that also
   prints that department's own heading. Or it is a department that Table P-1 never prints,
   which has no parent. `docs/evidence/labeled/bib_history_departments.tsv`, written by a
   person, lists each department of the third kind, and each block in a book that lacks its
   department's heading. A row gives the entity, the book, the page, the heading, whether any
   book prints a "Personal Services" amount under it, and why no department of Table P-1
   answers to it. Fact 12 says what the old release's filing would put in it: four
   departments of the third kind, two of them with a payroll, and the Disposal block. An id
   of the old repo is ported only as this rule files it. The same spelling under two ids
   needs no new rule: `resolve` gives `Ambiguous`, which is a BLOCK (design section 7.3).

   BH-C files every heading of every book in `docs/evidence/labeled/bib_history_headings.tsv`,
   read from the pages by a person and not from the parser. A seam is a place where a
   department's name or scope changes between two books. Fact 11 gives four to start from:
   Streets and Sanitation at FY2026, "Streets-Disposal" and "Sanitation-Disposal", the Office
   of Children and Families and the Office of Education, and the Housing Trust Fund block.
   Fact 12 gives a fifth, "Streets-Transportation" of the FY2015 to FY2017 books, which
   decision 33 would file under `phl_dept_streets`. For
   each, BH-C shows the owner the page on either side and its filing before the release, as
   decision 33 was asked, since it is a call on what a printed number means. Where a book
   prints an earlier year's amount of a row that another row replaced, the cell is parsed,
   checked and left out by a `[[dataset.withheld]]` record (decisions 23 and 32), which BH-D
   writes in the catalog.
10. **`link_departments` and `resolve`.** Both keep the design's signatures (sections 5.2 and
    3.2). `resolve` and the four types of a `Resolution` join `core/registry/`, as step 8
    would have built them. `link_departments` goes in a new `core/tables/common.py` and not in
    `supp_common.py`, since the first table to use it is not a supplemental one. The import
    contract "family helpers do not import table modules" gains the module.
11. **Classes.** `data/registry/classes.toml` holds eight `[[class]]` entities, named for what
    the book prints, such as `phl_class_personal_services` and
    `phl_class_employee_benefits`, each with its spellings and their fiscal years. Design
    section 7.2 says "major classes 100 to 900". The book prints no class number, and
    "Materials, Supplies & Equip." joins two of them, so the numbers wait for the supplemental
    report, which prints them. The class is a part of the row key. `Dim` gains no member and
    `ReleaseRow` no field.
12. **The columns.** The three eras are the prototype's `_bib_history` (design section 2.2,
    `docs/prototype/vocab/tables.py`): `prior_actual`, `prior_adopted`, `estimate`, `budget`,
    and the changes `prior_increase`, `estimate_increase` and `budget_increase`. Each change is
    a `Derived(How.DIFFERENCE)` of the column on its right and the column on its left, in that
    order, with `dated_by` the column on its right (decision 28). So the FY2027 book's
    `prior_increase`, its FY2026 adopted obligations less its FY2025 actual, ends June 30,
    2026, where the prototype's sample scope puts it a year early (`docs/plan-notes.md`). The
    budget is `Version.ADOPTED` in an adopted book. Each amount is `USD` at scale 1. An era's
    signature is its caption line of fact 5. The three change columns share one caption, so
    `bind_columns` binds them left to right, and the change checks then hold each to its
    neighbours.
13. **The checks.** `checks_for` declares `sections_add_up`, one `ChildrenSum` over every
    column at both levels, and a `RowDifference` for each change column of the era. A check
    that reads a blank cell gives `MISSING_OPERAND` and no failure (fact 8). The cross-edition
    check stays with step 8 (decision 24), and H12 holds the one overlap by a test.
14. **A blank-cell note names its row.** A `[[note]]` of kind `blank_cell` gains `row`, the
    row's key. It is required when the page prints the note's label on more than one row of
    the table, and `blank_cells` then matches the page, the label, the column and the row.
    A note of Table P-1 has none and matches as today. `EditionNote`, the records loader and
    design section 2.2 change in BH-D.
15. **Acknowledgments.** They are filed under the dataset, in
    `data/acks/bib_obligation_history/`, and each names table `bib_history`. `datadesk acks
    migrate` cannot read the old file (fact 14), and this plan does not widen it. BH-D writes
    each acknowledgment from the failing instance, reviewed against a crop of its page. Its
    text lists every record of the old file that names this table, beside the acknowledgment
    that answers it or the reason none does.
16. **The dataset.** `[[dataset]] id = "bib_obligation_history"`, `tables = ["bib_history"]`,
    `vintage = "all_vintages"`. Every column of every book publishes with its book, and the
    newest book that prints a subject is canonical. So the FY2026 adopted budget publishes
    twice, from the FY2026 book and from the FY2027 book, and the FY2027 book's row is
    canonical.

## Pull requests

BH-A and BH-B each open on `main` and build on nothing of the other, so they are not stacked
(`CLAUDE.md`, "Pull requests stack only where one builds on another"). Both write
`docs/progress.md`, `docs/design.md` and `docs/deviations/step-11.md`, so the second to land
takes the first by a rebase. BH-C to BH-F are one GitHub stack on `main`, bottom first, begun
once both have landed: BH-C needs the grammar and the archived files. Each pull request gets
one Build session on Opus.

A test of the QCMR that counts across every series keeps its count by choosing its series or
its dataset, in the first pull request that would move it (fact 14), and the new tests count
the books beside it.

### BH-A, `bib-obligation-history/a-grammar`: the kit's row grammar

- Owns H1 and H2. Builds `Values`, `Style`, `AllSlots`, `RowRule`, `Unique`, `Occurrences`,
  `RowGrammar` and `read_grammar` as design sections 2.1 and 3.1.1 give them.
- Files: `packages/checkedtables/src/checkedtables/grammar.py`, `rows.py` if `RowMatch`
  needs it, `packages/checkedtables/tests/test_grammar.py`, `test_library_shape.py`,
  `docs/design.md` (section 18.4's line that schedules the grammar at step 8),
  `docs/deviations/step-11.md`, `docs/progress.md`.

### BH-B, `bib-obligation-history/b-archive`: the 19 adopted books

- Owns H3, H4 and H5. Builds shapes 1 to 5 and runs "The archive run".
- Files: `core/listings/titles.py`, `core/fetch.py`, `shell/run_fetch.py` and each other
  caller of the two typed values, `data/catalog.toml`, `data/index.jsonl`,
  `data/records/bib/` (five `[[word_source]]` files), their tests,
  `packages/datadesk/tests/shell/test_fetch_command.py` (its count of index lines),
  `tests/test_archive_inventory.py` and `packages/datadesk/tests/shell/test_gather.py` (their
  counts of 26, by series), `tests/test_catalog_data.py`, the pin test of `datadesk`'s closed
  lists (for `Refusal`), `docs/evidence/inventory/bib.tsv`, `docs/design.md` (sections 3.2,
  4.2 and 6.3), `docs/evidence/coverage.tsv`, `CLAUDE.md` (the held folder),
  `docs/deviations/step-11.md`, `docs/progress.md`.

### BH-C, `bib-obligation-history/c-text-books`: the parser on the 14 text books

- Owns H6, H7 and H8. Builds shapes 6 to 12 but the `TABLES` entry and the withheld records.
- Files: `core/registry/resolve.py`, `core/registry/model.py`, `shell/loaders/registry.py`,
  `core/tables/common.py`, `core/tables/bib_common.py`, `core/tables/bib_history.py`,
  `data/registry/classes.toml`, `data/registry/departments.toml`,
  `data/registry/aliases/bib_history.toml`, `pyproject.toml` (the import contract), the word
  fixtures of the 107 table pages of the 14 text books, which `datadesk fixture` writes from the
  archive, `tests/test_word_fixtures.py` (its count of 168 by series, and a second held folder
  to regenerate from), `tests/test_bib_history_rows.py`, the tests of the registry,
  `docs/evidence/labeled/bib_history_counts.tsv`,
  `docs/evidence/labeled/bib_history_headings.tsv`,
  `docs/evidence/labeled/bib_history_departments.tsv`, `docs/design.md` (sections 5, 7.1, 7.2
  and 12), `docs/evidence/coverage.tsv`, `docs/evidence/dossiers/BIB.md` (the claims that
  facts 4 and 9 correct), `docs/deviations/step-11.md`, `docs/progress.md`.

### BH-D, `bib-obligation-history/d-checks`: the sums, the notes and the old release

- Owns H9 to H13 and H16. Builds shapes 13 to 16, the `TABLES` entry, the withheld records of
  shape 9, the blank-cell notes and the acknowledgments of the text books.
- Files: `core/tables/bib_history.py`, `core/tables/catalog.py`, `core/records.py`, the
  module that holds `EditionNote`, `shell/loaders/records.py`, `data/catalog.toml`,
  `data/records/bib/`, `data/acks/bib_obligation_history/`,
  `tests/test_bib_history_checks.py`, `tests/test_bib_history_names.py`,
  `packages/datadesk/tests/core/test_bib_history_measures.py`,
  `packages/datadesk/tests/shell/test_load_records.py`, `tests/test_table_catalog.py`,
  `tests/test_canary.py` and `tests/golden/canary_manifest.json`,
  `tests/test_positions_checks.py` (its 76 editions, by dataset),
  `packages/datadesk/tests/shell/test_gather.py` (its list of acknowledgment files),
  `tests/test_positions_release_plan.py` where a second dataset moves a pin,
  `docs/evidence/baseline/bib_history_2026.08.02.tsv`,
  `docs/evidence/resolved/bib_history.tsv`, `docs/design.md`, `docs/deviations/step-11.md`,
  `docs/progress.md`.

### BH-E, `bib-obligation-history/e-scans`: FY2011 to FY2015

- Owns H14. Writes a `[[table_pages]]` record for each scan with the pages of fact 2, runs
  "The Textract run", reads each value cell that holds a word under the floor from a 200 dpi
  crop (decision 30), and writes the scans' blank-cell notes and acknowledgments.
- Files: `data/records/bib/`, `data/acks/bib_obligation_history/`,
  `data/registry/aliases/bib_history.toml` (OCR spellings of a heading, each with its
  edition's sha), the word fixtures of the 39 pages, `tests/test_bib_history_scans.py`,
  `tests/test_bib_history_names.py`, `tests/test_qcmr_positions.py` (its 26 table-page
  records, by series), `tests/test_positions_checks.py` (its count of readings, by series),
  `tests/test_word_fixtures.py`, `docs/evidence/labeled/bib_history_headings.tsv`,
  `docs/evidence/labeled/bib_history_departments.tsv` (a row for a scan's heading, where the
  rule of shape 9 asks for one), `docs/evidence/resolved/bib_history.tsv`,
  `docs/deviations/step-11.md`, `docs/progress.md`.

### BH-F, `bib-obligation-history/f-release`: the release

- Owns H15, H17 and H18. Draws the reading sheets with `datadesk readings`, runs the dry run
  and, on the owner's go, the release.
- Files: `tests/test_bib_history_release_plan.py`, `tests/test_bib_history_names.py`,
  `docs/evidence/labeled/bib_history.tsv`, `docs/evidence/crops/bib_history.tsv`,
  `docs/progress.md`, `docs/followups.md`, `CLAUDE.md` if a command's text changes.

## What needs the owner's go

Each is asked in the Build session that does it, and none is covered by the go to build. A
worktree has no `.env`, so each command runs as `uv run --env-file
/Users/nhand/DataProjects/phillyledger/.env ...` (`docs/progress.md`, "The archive bucket from
a worktree"), and no session prints a value of it. The archive run, `datadesk fixture`,
`check`, `crops` and `readings` need the four `DATADESK_R2_*` names. The Textract run needs
those and the three `DATADESK_TEXTRACT_*` names. The release needs
`DATADESK_R2_RELEASE_BUCKET` too.

1. **The archive run (BH-B).** The session saves the 19 files of fact 2 from
   `https://www.phila.gov/media/...` through Chrome, as step 3 did for the QCMR
   (`docs/plans/step-03.md`, "The saved folder"), into
   `~/DataProjects/phillyledger-held/bib-city/` with the feed's body and `responses.tsv`. It
   asks first with the table of fact 2: the address, the file name and the size of each, 85
   MB in all. A saved file whose sha256 differs from the table's is a new upload and goes to
   him before any run. Then `datadesk fetch bib --saved <folder>` writes the 19 files to the
   archive bucket, which needs his go too.
2. **The Textract run (BH-E).** `datadesk ocr` with no flag prints the plan and calls
   nothing. The session shows him that plan, which must list the 39 pages of the five scans
   and no other page, since `--spend` runs every page the plan lists (fact 14). His go covers
   two things: 39 paid calls, and 39 envelopes written to the archive bucket under `ocr/`.
   AWS's public price for a page of tables, as this session recalls it and did not check it,
   is 1.5 cents, about 59 cents in all, and the session quotes the price page before it asks.
   `run_ocr` tries a call again when it raises an error, so a failed call can be paid twice,
   and the session reports how many calls ran. After the run, `datadesk ocr` must list no
   page.
3. **The seams (BH-C)**, each with the page on either side, and the departments file with
   the page of each row (shape 9). Both are calls on what a printed name means.
4. **The reading sheets and the release (BH-F).** He looks at each scan's sheet before a
   release that holds its readings (decision 30), and the publish needs his go with the
   dry run's diff.
5. **Each landing.**

## Questions for the owner

The four were put to the owner in this session on December 12, 2026, after pull request 94
opened with the plan as Codex's review left it. Each came as one question with its choices,
and he picked a choice of each. Below is each question as he saw it, each choice with its
text, and the one he chose. He typed nothing with these answers. His two later messages are
under "The owner's word".

1. **Which books.** "Budget in Brief plan (PR 94): which books should the first build cover?
   The City lists 19 adopted books, FY2009 to FY2027, and whole copies of all 19 are on your
   machine. Example of one row, FY2027 book, page 81: Board of Ethics, Personal Services,
   1,239,258 FY2025 actual, 1,385,853 FY2026 estimate, 1,490,068 FY2027 budget."
   - "19 adopted books (Recommended)": "FY2009 to FY2027. Proposed books and anything older
     wait for a later plan."
   - "Add the proposed books": "16 more that the City lists. No whole copy is on hand, and a
     proposed and an adopted book of one year need a tie rule first, so the build grows."
   - "Look for older books too": "The City lists none before FY2009. The Wayback Machine has
     about nine candidate files from 2002 to 2008, about 3.6 MB. Picking this is your OK to
     download those nine to see what they hold."

   He chose "19 adopted books (Recommended)" (decision 37).
2. **The finish test.** "Step 11's finish test in the design says nothing about this table.
   May the plan use its own finish test, 18 clauses, with one sentence added under step 11
   that points to it? Example clause: every department's lines must add to its printed Total
   or the miss is named. FY2009 page 75, District Attorney: the Total's change prints
   1,890,834, its four lines add to 1,668,805."
   - "Yes, use the plan's test (Recommended)": "The plan's clauses H1 to H18 are the finish
     test for this table, and step 11 gains one sentence naming the plan."
   - "No, I'll word it myself": "You write or reword the check in design section 15 before
     any build starts."

   He chose "Yes, use the plan's test (Recommended)" (decision 38).
3. **How the books reach the archive.** "How should the 19 books get into the archive? They
   are 85 MB in all, for example budget-in-brief-FY2009-approved.pdf at 425 KB. A Build
   session would ask you again, with the full list, before it saves or uploads anything."
   - "Session saves via Chrome (Recommended)": "A Build session saves the 19 files from
     phila.gov through Chrome, as was done for the QCMR, and checks each sha256 against the
     copies on hand."
   - "I'll save them myself": "You save the 19 files into a folder and the session archives
     that folder."
   - "Use the old repo's copies": "Archive the 19 copies in gov-budget-data as they are. Each
     was taken from the City's address in July 2026 and matches its recorded sha256."

   He chose "Session saves via Chrome (Recommended)" (decision 39).
4. **What is published.** "What should be published? Recommended: one dataset,
   bib_obligation_history, in whole dollars as printed, with every column of every book.
   Example: Board of Ethics, Personal Services, FY2026 budget is 1,367,043 in the FY2026 book
   (page 78) and again in the FY2027 book (page 81). Both rows are kept and the newer book's
   is marked canonical."
   - "Every column, newest canonical (Recommended)": "All three fiscal years of each book are
     published with their book. Where two books print one number, the newest book's row is the
     canonical one."
   - "Only each book's own budget year": "Publish one fiscal year per book, the adopted
     budget, and drop the prior actual and the estimate columns."

   He chose "Every column, newest canonical (Recommended)" (decision 40).

**Worked out by this session, and not his words.**

- The third choice of question 1 gave a wrong size and one wrong file. The "about 3.6 MB" was
  the sum of the Wayback index's record lengths, which are compressed. The survey's later
  count of the files' own sizes gives 6,181,666 bytes for its nine candidates, and one of the
  nine this session had counted is the adopted FY2009 book at an old address ("Notes this plan
  leaves"). He did not choose it, and no file was downloaded.
- The first choice of question 1 said no whole proposed copy is on hand. The survey later
  found one, FY2026 (fact 3).
- His answer to question 2 makes H1 to H18 this table's check. This session reads hard rule 2
  as holding for them from now on: a build that finds a clause wrong reports it, and he
  changes it.
- His answer to question 3 chose the way and is no go to download. The Build session of BH-B
  asks him with the table of fact 2 before it saves a file, as the question said.
- Everything else in this plan, the shapes, the pull requests and the calls below among it.

## Calls the owner may overturn

Each is the recommended choice, and a later release can replace it.

- A row's key holds the department's registry id and the class's, and the heading as printed
  is no field of the release (shape 7). A class line publishes its own printed label.
- The eight classes are named for what the book prints, with no class number (shape 11).
- A heading the registry lacks stops its book, where the design's default for a grammar table
  is a warning (shape 8).
- A blank cell publishes no value, though its row's changes give 0. The 17 checks that read
  one are `MISSING_OPERAND`, so a value that only those checks read publishes as `unchecked`
  (fact 8).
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
- **Coverage with missing operands.** A check whose every result on a table is
  `MISSING_OPERAND` blocks as `check_all_missing` (design section 8). No book comes near it,
  and H9 pins the 17.
- **The FY2010 contents page.** `bib_period` must read "Fiscal 2010" and take no other year
  from a line of contents (shape 4).
- **OCR of a heading.** A scan's heading can come back respelled, and the old release read
  "First Judicial District Personal Services" as one label four times. An OCR spelling is an
  alias with its edition's sha, never a looser match (design section 7.2). A reading record
  applies to a value cell alone (`records.py`, `_reviewed`), so a heading under the floor is
  held by H14's labeled file and not by a reading.
- **A heading filed under the wrong department.** The rule of shape 9 names a second id for
  one department. It cannot name a heading that an alias gives to another department of
  Table P-1. The labeled file of headings and the seams' pages hold that. The counts of fact
  12 follow the old release's filing, so the departments file may need rows that fact 12 does
  not name.
- **The FY2012 total.** Its row differences miss by 1 (fact 10), which is an acknowledgment
  if OCR reads what the eye read.
- **A second dataset in the release.** `plan_release`, the manifest and the checksum file
  have held one dataset so far. H17 pins both datasets' files.
- **Sizes.** `grammar.py` is estimated at 260 lines, `bib_common.py` at 60 and
  `bib_history.py` at 100. Each pull request counts what it adds and says so in
  `docs/progress.md`.

## Notes this plan leaves

- For the plan of the proposed books: the tie of two stages in `select_canonical`, the two
  estimates of one year, and the whole proposed files to save (fact 1). The survey's note,
  `bib-probe-books-survey.md` in the sessions' shared notes folder, reports more that this
  session did not check: the feed lists no proposed book of FY2010, FY2014 or FY2016, the
  Wayback Machine has a candidate for each, a revised proposal of FY2021 was posted on May 1,
  2020, and a capture of the feed of March 22, 2026 titled the FY2027 proposed file "for
  FY2026 Proposed".
- For the plan of the books before FY2009. The survey read the Wayback Machine's index with
  `curl` and asked it for the headers of one capture of each file below. Each answered as a
  PDF of the size given. None was downloaded, so the fiscal year and the stage of each are the
  survey's guess from the file's name and its captures' dates. The survey also reports a
  FY2002 book that is a page of links to about 60 section files, with no whole file.

  | Guess | Address under `phila.gov/` | Capture | Bytes |
  |---|---|---|---|
  | FY2003 | `pdfs/Budget_in_Brief.pdf` | 2017-11-07 | 831,554 |
  | FY2004 | `reports/pdfs/Budget_in_Brief_Jun04.pdf` | 2025-12-06 | 824,528 |
  | FY2005, proposed | `reports/pdfs/budget_in_brief.pdf` | 2016-12-21 | 1,722,407 |
  | FY2006, adopted | `reports/pdfs/Budget%20in%20Brief.pdf` | 2025-04-18 | 430,704 |
  | FY2006, proposed | `pdfs/budget%20in%20brief.pdf` | 2016-12-21 | 483,795 |
  | FY2007, adopted | `reports/Budget_in_Brief_2007.pdf` | 2017-11-07 | 506,445 |
  | FY2007, proposed | `pdfs/FY_07_Budget_in_Brief.pdf` | 2017-11-07 | 500,968 |
  | FY2008, adopted | `reports/pdfs/08_Adopted_Budget_in_Brief.pdf` | 2017-11-07 | 461,145 |
  | FY2008 | `pdfs/BudgetinBrief_08.pdf` | 2016-12-21 | 420,120 |

  They are 6,181,666 bytes in all. `reports/pdfs/Adopted_Budget_in_Brief.pdf` is the adopted
  FY2009 book: its capture has the held file's SHA-1 and its 424,785 bytes.
- For step 8: `read_grammar`, `resolve` and `link_departments` are built here, and
  `cross_edition_checks` is not. `datadesk acks migrate` reads no file of an annual series.
- For step 11: the title rule, the period reader, `bib_common.py` and the 19 archived books
  are built here. Its check stands for the other three tables.

## Codex review

Codex reviewed this plan at `739916e` on December 12, 2026
(`.codex-review/bib-obligation-history-plan-739916e6.md`). It read the saved feed, the 19
books with their sidecars, the 107 text pages and the 39 cached OCR pages, and the old
release, and it found the scope of 19 adopted books supported. It raised 14 findings. Each was
confirmed by a run of this session or by the quoted lines, and all 14 are kept. After the
review, and unread by Codex: the owner's answers under "Questions for the owner", the
survey's counts in facts 2 and 3, in "Scope" and in "Notes this plan leaves", and the rule
that holds one department to one id, which the owner agreed to after his answers: the counts
added to fact 12, the second paragraph of shape 9, and the last four tests of H6.

| # | Finding | How it was confirmed | What changed |
| --- | --- | --- | --- |
| 1 | `datadesk acks migrate` cannot read the old Budget in Brief file | A run of `load_legacy_acks` on it gave `Refused`, `legacy_wrong_type`, "layouts.0.document_id_pattern: Input should be a valid string" | Fact 14. Shape 15: BH-D writes the acknowledgments from the failing instances and accounts for each old record in its text |
| 2 | The acknowledgments were filed under the table's name | `shell/loaders/acks.py`, line 228, and `core/checks/run.py`, lines 204 to 207, match a file by its dataset | Shape 15 and the file lists name `data/acks/bib_obligation_history/`. H10 reads the committed files through `gather_repo` and `check_all` |
| 3 | Tests that count across every series fail before the pull request that was to move them | The quoted lines of the six tests, each a count of 26, 168 or 76 over the whole repository | Fact 14, the rule above the pull requests, and each test in the file list of the first pull request that moves it |
| 4 | H9 could not pass with the blank cells, and a sum that drops a column could pass | Design section 8: "a required part has no value: `MISSING_OPERAND`, never a failure, never zero". A run of this session found the blank columns: nine row differences and eight department sums read one, where the draft said 11 | Fact 8. H9 pins the expected instance keys and the outcome of each. H9 is this plan's clause, so its new words are what question 2 asks him to approve |
| 5 | H14 promised a reading for every word under the floor, and a reading applies to a value cell alone | `jq` on the old response of FY2011 page 87 gave "-", "L.&I.", "0", "-64-". `records.py`, `_reviewed`, refuses a cell that is no `Amount` or `Unreadable` | Fact 10. H14 lists the value cells apart from the records, tests a needed reading taken out, and holds headings and captions to labeled evidence |
| 6 | The FY2010 grand total misses the departments in three columns, not four | Codex's `awk` over pages 74 to 81, run again here: 33,409,598 is the departments' sum, and three columns miss by 8, 3,935,121 and 2 | Fact 9 names each of the 14 failures: three sums down and four differences across in FY2010 |
| 7 | The row key's parts were out of order, and `identity_required` does not exist | `RowKey.parse` of the draft's example raised "row key names are not strictly ascending". `DatasetSpec` has five fields and none of that name. `link_departments` is in section 5.2 | Shapes 7 and 8: `class` before `dept`, keys and parents built with `RowKey.of`, and the parser raises an unknown heading to a BLOCK itself |
| 8 | A blank-cell note of one department could excuse a blank of another | `core/records.py`, lines 425 to 439, keys a note by page, label and column. FY2009 page 73 prints the label under two departments | Shape 14 and H11: a note names its row where the label repeats, with a test that blanks the other line |
| 9 | H13 had two owners, and the old release has gaps a shared-key comparison would miss | Codex's probe, run again here: FY2014 has no "Total, General Fund" in the old release, nine other cells are absent, and one estimate is null with the text ". 908,942" | Fact 13. H13 is the text books' and BH-D's. The scans' comparison is in H14. Both compare the union of cells, and the baseline's files are checked against the old manifest |
| 10 | H12 and H6 could pass with a heading filed under the wrong department | `departments.toml`, lines 333 to 351: Streets and Sanitation are two entities, and the one spelling between FY2018 and FY2025 is an alias of Table P-1 alone | Fact 11. Shape 9 and H6: a labeled file of every heading, a page on either side of each seam, and the owner's look at each. H12 compares the union of keys. The withheld records are BH-D's |
| 11 | H15 left out the one six-column book | Fact 5, and design section 8: "labeled page fixtures per layout" | H15 adds FY2026 pages 78 and 85, with both FY2025 columns |
| 12 | H16 could pass with a change dated a year early | `docs/plan-notes.md`: the prototype's sample scope puts `prior_increase` a year early. `core/measures.py` lets `dated_by` be either operand | Shape 12 names each change's operands and date. H16 pins the measures of all three layouts and the date of FY2027's first change |
| 13 | H17 and H18 pinned no file of the new dataset, and two equal runs prove only the encoding | `core/release/diff.py`, `_by_key`, keeps a row's value and entity alone. Design section 8 lets the checks file name a withheld cell | H17 compares both files read back with the approved cells and pins the new dataset's shas. H18 follows the readback of `2026.12.12` |
| 14 | BH-B was stacked on a pull request it does not build on, the Textract run had no stated bound, and `core/fetch.py` has two deferred types | `CLAUDE.md`: "Pull requests stack only where one builds on another". `shell/cli.py`, lines 783 to 788, runs every missing page. `core/fetch.py`, lines 53 and 64 | "Pull requests": BH-A and BH-B open on `main`. "What needs the owner's go" names the credentials, the 39 pages and the writes. Shape 5 gives the two types |

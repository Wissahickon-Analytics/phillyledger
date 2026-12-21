# Build step 8 plan

Build step 8 of `docs/design.md` section 15 adds the rest of the Quarterly City Manager's Report:
the General Fund cash flow pages, Table O-2 (obligations by department) and Table O-3 (full-time
positions and Class 100 by department). It covers the 76 editions the index holds, FY2008 Q1 to
FY2026 Q4. It is for the owner, who checks the readings of the scans and decides the release, and
for the Build sessions. Eleven pull requests stack in the order S8-A to S8-J, with S8-H2
between S8-H and S8-I.

The step's check, as the design worded it at `9fa96cc`: "cash eras are chosen by captions in every edition. FY07
Q4 reports exactly three source disagreements, and three readings clear them. Page 2 is found by
its rows in editions with a damaged caption. O-3 citywide sums are exact; `parent_is_sub_blocks`
runs at WARN. O-2's nine columns have nine descriptions. A cash month is actual in the edition
whose cutoff covers it and a projection in the editions before."

On the only copy at hand, FY07 Q4 gives 140 source disagreements and not three (fact 11), and no
FY2007 report is archived. The owner's answer 1 moves that clause and `compare_sources` to a later
piece of work on FY2007, and design section 15 now says so (decision 43). Every other clause is this
step's.

## Track

Full track (`docs/plans/README.md`, "Which track a step runs on"). The step publishes three new
tables.

## What a look found

All of this is from December 15, 2026, at `9fa96cc`, on the archived City files in
`~/DataProjects/phillyledger-held/qcmr-city`. The scripts are throwaway and are not in the
repository. Text editions were read with the repository's own word adapter. The scans' pages were
found with Tesseract and then looked at, so their facts are of the page and not of Textract.

**All three tables**

1. All 76 editions print both cash pages, Table O-2 and Table O-3. 50 are text editions, FY2014 Q3
   to FY2026 Q4, and 26 are scans, FY2008 Q1 to FY2014 Q2. The index holds no FY2007 report.
2. The 26 scans need 427 pages of OCR: 52 of cash, 52 of O-2 and 323 of O-3. The page numbers are
   in "The pages of the 26 scans" below. Table P-1's archived responses cover none of them.
3. Most cells that Textract is unsure of hold a zero. The old repo's responses for its own cuts of
   these editions give 2,417 number words under the floor of 95 (decision 8) on 166 pages. 1,973
   of them are a lone `0` and 199 a lone `O` or `o`. Scaled to 427 pages that is about 4,350
   cells, of which about 330 are neither. Most zeros read well: in O-2 and O-3 the 1,973 are 28% of
   7,089 lone zeros, and 4 read under 50. These are estimates, since the City's files are other
   bytes.

**Cash**

4. The cutoff is printed on page 1 in all 76 editions, as `Projection as of June 30, 2025` or
   `Actual thru December 2008`. The dossier says it is not printed (QCASH-Q41), and the archive
   shows it is. It differs from the quarter's end in eight editions: FY2008 Q4 (May 2008), FY2009
   Q1 (October), Q3 (April) and Q4 (May), FY2010 Q1 (October), Q2 (January) and Q3 (April), and
   FY2012 Q1 (October). The old repo missed FY2012 Q1. It also moved FY2014 Q2, which prints
   `Projection as of December 31, 2013` (QCASH-Q07). Page 2 of FY2013 Q4 prints May 31, 2013 where
   its page 1 prints June 30, 2013.
5. Captions give three layouts. `legacy` is FY2008 Q1 to FY2010 Q4, `middle` FY2011 Q1 to FY2016
   Q4, and `modern`, with `Not Accrued`, from FY2017 Q1. The Accrued caption also prints as `Net
   Accrual / Adjust.`, `Accrued / Adjust.` and `Accrued / Credits`.
6. In the text editions the captions of a grid print above the words `REVENUES` and `EXPENSES AND
   OBLIGATIONS`. So the expense captions sit between TOTAL CASH RECEIPTS and the second words, and
   the design's `split_grids` would give them to the revenue grid.
7. `Current Year Appropriation` is a printed label on every page seen, scans included, against
   QCASH-Q27. The unlabeled line is another one, a subtotal under Prior Year Encumbrances in the
   legacy scans. No page prints `(cid:` and no page 2 lacks its caption. The titles of page 2 in
   FY2023 Q1 and Q2 wrap over two lines.
8. Over the 50 text editions, with a tolerance of 0.05 for each printed part, every identity holds
   but two. Total Current Revenue misses its own parts in 10 cells of nine editions, and its
   estimate misses Total plus the accruals in nine of them. FY2025 Q2 prints the gross wage row
   alone, so 14 of its total cells miss the printed parts (QCASH-Q31). That is 33 failures in 10
   editions: FY2015 Q1 to Q4, FY2016 Q2 to Q4, FY2018 Q2 and Q3, and FY2025 Q2. FY2015 Q4 is not in
   the old acknowledgments. Opening equals the month before's closing, and page 1's closing equals
   page 2's General, in every text edition.
9. Four cells print three decimals: the closing balances of December in FY2021 Q2 (861.974) and
   FY2023 Q2 (1067.614), January in FY2023 Q2 (1085.164), and Total Current Revenue of February in
   FY2025 Q4 (348.697). The Sales Tax row prints a stray backtick in 10 editions, and in FY2025 Q4
   and FY2026 Q4 it touches a number, as `` (0.1)` ``.
10. The old release's FY2023 Q1 cash is of another version of the report. 62 of its values differ
    from the archived file, all in projected months or the sums over them.
11. FY07 Q4 was read from the old repo's cut and its old Textract response. Its text layer is
    itself poor OCR over a scan, which prints `3,702.I`. Under the rule of `compare_sources`, any
    differing character, the two sources disagree in 140 places, and in 36 of them both give a
    clean number. The two misreads that matter, 65.8 for 85.8 and 108.7 for 109.7, each fail a row
    sum and a column sum, so the checks catch them with no second source. The old release
    corrected the annual wage tax to 1,185.9. The page reads 1,165.9 to the planner, and the twelve
    months, the column and the budget line agree with that.
12. Every sparse column leaves cells blank. The text editions hold 2,669 blank cells in the accrual,
    voucher and encumbrance columns, 35 to 64 in each edition, and each row still adds up with the
    blank left out. Today `blank_cells` stops an edition for each one unless a note names it.
13. Only two scans have any words at all, FY2008 Q3 on 12 pages and FY2012 Q1 on one. So FY2007 Q4
    would be the one user of `compare_sources`.

**Table O-2**

14. The nine-column form is Q1 to Q3. The six-column year-end form is every Q4 from FY2011, while
    Q4 of FY2008, FY2009 and FY2010 prints nine. The design says FY2026 Q4 alone. So captions
    choose the form and the quarter does not.
15. Every text edition adds up but for six cells. FY2014 Q3 misses two sums of the First Judicial
    District and two of TOTAL GENERAL FUND, and FY2018 Q3 the year-to-date variance of Register of
    Wills and of the total.
16. Component rows print under the First Judicial District (to FY2016 Q4), Human Services and Public
    Health (to FY2017 Q4) and Finance, Employee Benefits (every edition). The old release lacks
    them. The two editions FY2020 Q3 and Q4 print no bold, so a font cannot tell a component from a
    department. Its label and its parent can.
17. `Streets` and `Commerce` print in years that the registry's name limits exclude, such as FY2017
    on pages 26 and 27 (85-6), and eight departments have only the P-1 abbreviation (F049).
18. The old release's FY2020 Q1 of O-2 is the December 31, 2019 report. It equals the archived Q2.
    It also files the prior-year actual of 15 year-end editions as `YTD (Over) Under Target`, in Q4
    of FY2011 to FY2026 but FY2014, and the first columns of O-3 in FY2026 Q4 the same way.

**Table O-3**

19. All 76 editions print it. Q1 to Q3 have 11 columns. Q4 has 8 from FY2011 and 11 before.
20. A block is a heading with no value and then three metric rows. The 50 text editions hold 2,998
    blocks, and none lacks its heading once lone margin digits are dropped. The heading is the line
    with no value right before `Full-Time Positions`. The notes of FY2026 open with no mark, so the
    design's `_NOTE_START` misses them.
21. The citywide rows equal the sum of the departments in all but 14 of 1,533 sums. The 14 are the
    page's own arithmetic, in six editions: FY2014 Q4, FY2015 Q1, FY2017 Q1 and Q2, FY2018 Q3 and
    FY2022 Q1. Their residuals run from 1 to 1,200,000. The printed differences miss in 30 cells. A
    parent misses its sub-blocks in 30 of 3,369 sums, in First Judicial District and Public Health.
    In FY2008 to FY2013 Sanitation is a department of its own, and Streets is the sum of five other
    divisions (QOBL section 3).
22. The old release holds 40 of the 76 editions: Q4 alone to FY2019, then every quarter. Where
    both hold a text edition they agree but for 22 cells of FY2023 Q2 that the old one lacks.

## The owner's answers

On December 15, 2026 the Plan session put three recommendations in one message and asked: "Do you
accept all three recommendations: moving FY2007 to a later piece, planning both Textract runs, and
accepting zeros that an exact sum proves?" He answered "Yes, accept all three". Design section 16
holds each one with what he was shown.

| # | Answer | Decision |
|---|---|---|
| 1 | FY2007, the FY07 Q4 clause and `compare_sources` leave step 8 for one later piece of work, before step 13. It archives the FY2007 reports, wires the comparison, takes the clause's count from the archived file, and reads all four tables | 43 |
| 2 | The build plans both Textract runs: 104 pages of cash and O-2 (S8-F, about $1.56) and 323 of O-3 (S8-H, about $4.85), at [AWS's listed](https://aws.amazon.com/textract/pricing/) $0.015 a page. He still gives his go at each run (hard rule 8) | 44 |
| 3 | A faint lone `0` counts as read when an exact sum proves it. That leaves 760 readings or more, by the estimate of fact 3, in place of about 4,350 | 45 |

Two limits of answer 3 are this plan's and were not in the message. The word must be exactly `0` with
a confidence of 50 or more, and the letter `O` still needs a reading (decision 34). The message also
said that Textract "is unsure of most lone zeros", which is wrong (fact 3). The counts he was shown
do not rest on it.

**Calls the owner may overturn.** The build makes these, and he reads them before the release.

- The four cells with three decimals publish as printed, as the old release does.
- The backtick beside Sales Tax is a mark and never a digit. A number it touches publishes without
  it, and the printed text keeps it.
- `UNAUDITED ACTUAL`, the prior year's caption in Q1 and Q2 of some years, is the same column as
  `YEAR-END ACTUAL`, with its printed caption kept.
- Page 1's cutoff decides actual or projection for both cash pages, so June 2013 is actual on page 2
  of FY2013 Q4 (fact 4). S8-G first shows that page 2's General balance of June equals page 1's, and
  stops for the owner if it does not.
- The archive's file of FY2023 Q1 publishes, and not the version the old release read (fact 10).
- A blank accrual, voucher or encumbrance cell publishes as a row with no value, as P-1's blank cells
  do, and no person reviews it one by one (fact 12).
- The gross wage row and `Tax to PICA` publish as rows of their own, outside the sum.
- A total that misses its own parts publishes as printed, with an acknowledgment (decision 41).
- In FY2026 the Citizens Police Oversight Commission prints as a department of its own beside the
  Managing Director's old row for it. Each printed row keeps an entity of its own, so no row is
  dropped or added to another.

## Clauses

Root tests are in `tests/`. "The 50" are the text editions and "the 26" the scans.

| # | Clause | Owner | Test that proves it |
|---|---|---|---|
| C1a | Cash eras are chosen by captions, the 50 | S8-D | `test_each_text_edition_takes_its_cash_eras_from_its_captions` in `tests/test_qcmr_cash.py` |
| C1b | The same, the 26 | S8-G | `test_each_scan_takes_its_cash_eras_from_its_captions`, same file |
| C2 | FY07 Q4 reports exactly three source disagreements, and three readings clear them | the FY2007 piece (decision 43) | not this step's |
| C3 | Page 2 is found by its rows in editions with a damaged caption | S8-D | `test_page_2_is_found_by_its_rows_when_its_caption_is_damaged` and `test_a_page_without_the_balance_rows_is_not_page_2` in `tests/test_qcmr_cash.py` |
| C4a | O-3 citywide sums are exact, the 50 | S8-C | `test_the_citywide_rows_are_the_exact_sums_of_the_departments` in `tests/test_personal_services_checks.py`, and `test_each_held_report_gives_table_o3` in `tests/test_held_reports.py` |
| C4b | The same, the 26 | S8-H | the same two tests over the scans |
| C5 | `parent_is_sub_blocks` runs at WARN | S8-C, scans S8-H | `test_a_parent_that_misses_its_sub_blocks_warns_and_stops_nothing` in `tests/test_personal_services_checks.py` |
| C6 | O-2's nine columns have nine descriptions | S8-B | `test_the_nine_columns_of_table_o2_have_nine_descriptions` in `tests/test_qcmr_obligations.py` |
| C7a | A cash month is actual in the edition whose cutoff covers it and a projection in the editions before, the 50 | S8-D | `test_every_cash_month_is_actual_only_up_to_the_printed_cutoff`, `test_the_release_rows_keep_the_printed_cutoff` and `test_a_printed_cutoff_that_no_record_explains_stops_its_edition` in `tests/test_qcmr_cash.py` |
| C7b | The same, the 26, eight of them with a cutoff that is not the quarter's end | S8-G | the same three tests over the scans |
| L1 | From the step's list: O-2 in both layouts | S8-B, scans S8-G | `test_the_captions_choose_the_form_of_table_o2` in `tests/test_qcmr_obligations.py` |
| L2 | From the step's list: `compare_sources` wiring | the FY2007 piece (decision 43) | not this step's |
| L3 | From the step's list: `suggest`, first used on the cash identities | S8-E | `test_suggest_finds_the_listed_cash_identities` in `tests/test_cash_checks.py` |
| L4 | From the step's list: each provisional description is settled by reading one page | S8-I | `test_each_provisional_description_is_settled_by_a_named_page` in `tests/test_evidence.py` |
| L5 | From decision 24: the cross-edition checks, at WARN | S8-E | `test_the_cross_edition_check_reports_the_16_known_differences_of_table_p1` in `tests/test_series_checks.py` |
| P1 | From the head of section 15: every cell is compared with the pinned old release, and every difference is resolved on the page | S8-I | `test_every_cell_of_the_three_tables_matches_the_old_release` and `test_the_baseline_is_the_pinned_old_release` in `tests/test_qcmr_names.py` |
| P2 | From the head of section 15: the whole corpus passes before the release, but the five FY2008 gates that decision 48 holds | S8-J | `test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py`, and the recorded `datadesk check` |

C1's tests require the revenue era and the expense era of each edition, each from its own captions,
and the twelve months of page 2. Each test also swaps the captions of one grid in a copy of a
fixture, holds the edition and the other grid fixed, and requires that grid's era alone to follow.
The scans include the OCR spelling `mergere` (QCASH-Q26).

C3's test takes the caption words out of a copy of page 2 and replaces some of their letters in
another. It also parses FY2023 Q1 and Q2, whose titles wrap. Its second test gives the parser a page
with the caption and other rows, and requires `balance_page_not_found`.

C4's tests run at zero tolerance and require the whole expected set of results, by edition, metric
and column. Over the 50 that is 1,533 citywide sums, the 14 named failures of fact 21 and 1,519
passes, with no missing operand. Each failure has an acknowledgment, and taking one away stops its
edition. The first test reads fixtures and the second every held report (shape 2). S8-H sets the
scans' expected set from the pages, with Streets as its five divisions and Sanitation apart (fact
21), and shows C5's WARN on them.

C7's first test holds all twelve months, on both cash pages, to a table of the printed cutoffs that a
person read. Its second asks the same of the release rows, since `plan_release` passes no notes
today. They include FY2008 Q4, whose June flows are projected and whose June opening balance is an
actual, and page 2 of FY2013 Q4.

P1's first test compares the union of the old and the new cell keys, by edition, row and column. A
key that one side lacks, or a pair that differs, passes only when the table's resolved file holds
it, with both values, the page and what the page prints. The old column is mapped by its printed
caption and never by its tag, since 16 of its tables carry a wrong one (fact 18), and the resolved
file lists each. The test fails on a dropped cell, an extra cell, and a right number under a wrong
period. The second test rebuilds the baseline from the old release under its manifest's sha, and
skips in CI.

## Shapes the design leaves open

The Build sessions skip `how` and `architect`, so this plan names what the design does not. The
pull request that builds a shape records it in `docs/design.md` and in `docs/deviations/step-08.md`
(hard rule 7).

1. **The design is corrected where the archive shows it wrong.** The eras table of section 6 takes
   the spans of facts 5 and 14. Section 6.2 loses the `(cid:N)` branch and the unlabeled Current
   Year Appropriation. The revenue grid ends at TOTAL CASH RECEIPTS, so the captions after it belong
   to the expense grid.
2. **Fixtures.** A QCMR page fixture is about 72 KB. The cash and O-2 pages of every edition get
   one, 307 in all. Table O-3 gets one for every page of 14 text editions at most: the six of fact
   21, and one for each form, caption and sub-block era they miss. The other O-3 pages are read
   whole by `test_each_held_report_gives_table_o3`, which skips in CI, and the owner of the pull
   request records the run. All 774 pages of O-3 would add about 56 MB. The tests that count
   every QCMR fixture, page record and missing response of Table P-1 (`tests/test_scan_lines.py`,
   `tests/test_archive_inventory.py`, `tests/test_qcmr_positions.py`) keep their counts and digest
   under P-1's own inventory, and the new tables get inventories of their own.
3. **Six tables in three datasets.** O-2 is the dataset `qcmr_obligations`, keyed on `dept` and
   `line`, and O-3 is `qcmr_personal_services`, keyed on `section` and `metric` (design section 7.1).
   The dataset `qcmr_cash` holds four tables, as the prototype has them: `qcmr_cash_revenue`,
   `qcmr_cash_expense`, `qcmr_cash_lifecycle` and, on page 2, `qcmr_cash_balances`. Each table has a
   `TableEntry`, a rows file and a parse job, and the three of page 1 share the functions that find
   and cut the page. The pull request that adds a table adds its dataset to `data/catalog.toml` and
   to the tests that pin the catalog, since `check_all` raises `KeyError` without it. Until S8-G and
   S8-H, the scans of a new dataset are withheld by name. The measures come from
   `docs/prototype/vocab/tables.py`, ported and never imported. In O-3 a row override gives
   `metric=positions` its unit and its point in time.
4. **The printed cutoff is checked, and a record explains a difference.** `scope_for` keeps its
   rule: the period's end, or the month of a CUTOFF note. The cash parser reads the printed cutoff
   and gives a BLOCK `heading_mismatch` when it is not the scope's `actual_through`. A note names its
   table, and all four cash tables date their months by the cutoff, so each edition of fact 4 has
   one `[[note]]` record of kind CUTOFF for each of the four, with its page and its printed words.
   `scope_for` reads only the notes of its own table. Today it matches a note by its file alone, and
   two notes of one file raise `ValueError` (follow-up 3 of pull request 105). A note counts as used
   only where a measure reads `actual_through` (F081). The loader refuses two of one file and table,
   and one with no `YYYY-MM` (F076). `plan_release` gets the notes, as `check_all` does.
5. **The heading of an O-3 block.** Lone margin digits are dropped. The heading is the line or the
   wrapped lines with no value right before `Full-Time Positions` that a name of the registry
   matches, and every other line with no value in the body is a note. A block whose heading matches
   nothing is BLOCK `unknown_row`. This replaces `_NOTE_START` as the test of a note.
6. **A component row is told by its parent.** O-2's component rows are listed under their department
   in the rows file, with the years they print. No rule reads a font or an indent (section 17.3).
   The sums of fact 15 are exact.
7. **A name can be limited to a table.** A registry name takes `tables`, as an alias does, and the
   registry loader reads it. The year limits on `Commerce` and `Streets` then hold in P-1 alone
   (85-6). Each of the eight departments of F049 gets the name that O-2 prints as its official name,
   and keeps the P-1 abbreviation as an alias. A release row holds the printed label and the entity
   id and not the official name, so P-1's files keep their bytes.
8. **The check layer takes what rows and several tables need.**
   - A record belongs to a table. `[[note]]` and `[[reading]]` gain `table`, as `[[table_pages]]`
     has, and the records on `main` are rewritten with it. A dataset's gate counts the records of its
     own tables as used or unused, so a cash record no longer fails P-1's gate. A word source is
     used when any table of the file reads it. The loader refuses a record of a table that no
     dataset has.
   - A table waits for its own pages. Today one page with no response makes every table of the scan
     `Waiting`, so a cash page would hold back P-1.
   - A blank cell of a column that the schema declares sparse needs no note, and a `RowSum` or
     `ColumnSum` leaves it out, as `PlusIfPrinted` does for a row. A blank in any other column still
     stops its edition (fact 12).
   - The catalog rule gets the row keys it reads, and runs on a row override and on every
     `RowMeasure` (F080, 64-2). Every `RowMeasure` names a declared row (shape 14 of step 5).
   - A check's relation must fit `Derived.how` (64-8).
   - A `CellsEqual` has an id of its own in its table, two different sides, and a key that holds
     both cells (64-7, 65-5, 67-7). Coverage matches a result to a check by its relation too (65-2).
   - Two check sets of one table name are refused (65-3).
   - An operand of an `ExpectedFailure` names its table. The records on `main` are rewritten in the
     same pull request (67-1). A finding's scope matches the whole sha (67-3).
   - A first row lost to the header is a finding (F029), and a line that holds only footnote marks
     matches no row (F031).
9. **A rounded sum.** Cash prints one decimal, so its sums use `PerOperand(0.1)`, which allows 0.05
   for each number in the sum. Under it two values of one cell can both pass. So a `PASS` proves a
   `corrected` reading only when the value Textract read would fail that same check, with the cell's
   own sign and the strict bound (93-11). Tests take both signs, a total, a part and a residual on
   the bound.
10. **A comparison across editions.** The kit gains a cell selector that names an edition, with its
    pin test and the design in the same pull request (hard rule 6). `cross_edition_checks` compares
    one subject in two editions, such as a year-end actual with the next year's prior year, and
    reports at WARN. A projection is never compared with an actual. `qcmr_cash.cross_checks`
    compares page 1's closing with page 2's General at WARN, as the design says.
11. **Two balances of one subject.** July's opening and the year's opening are one subject in a
    legacy scan, as are June's closing and the year's. Both cells publish. The annual column's
    measure names the monthly column it repeats. That name alone lets two columns share a
    description, and it requires an exact check that holds the two equal. `select_canonical` then
    marks the monthly cell. Any other two rows of one edition and one subject still raise.
12. **The page records of the scans.** S8-F gives each of the 26 record files a `[[table_pages]]`
    table for O-2 and for each cash table, and S8-H one for O-3, with the pages below and a turn read
    from the rendered page. One record has one turn, so the build checks every page of a record by
    eye. `extract_words` reads the store inside `retried` (73-10), and `fixture` and `crops` report
    an `IntegrityError` (73-14).
13. **The zero rule** (decision 45). It works as decision 36's corrections do. `floored` keeps a lone
    `0` of confidence 50 or more as an `Amount` in a table whose catalog entry says so, and
    `assemble` and `verify_cell_provenance` apply it alike. `check_all` then gives a BLOCK
    `unproven_zero` for each such cell that no exact BLOCK check reads and passes, so it needs a
    reading. A WARN check, a missing operand and an acknowledged failure prove nothing. P-1 keeps its
    floor.
14. **Reading marks, and an empty lane, wait for a page.** A record names the marks of its cell
    (87-7, 87-8) only if a cut cell of the new pages holds one. An empty lane (QCASH-Q35) is built
    only if a required caption prints over no value. No text edition prints either. Most likely is
    `Mergers` on a legacy scan. If no scan does, S8-G rewrites the two notes for step 9.
15. **The old release's cells.** `baseline/` gets one file for each printed table with one line for
    each printed row, its cells in column order under their printed captions. One line for each cell,
    as P-1 has, would be about 17 MB.
16. **What `suggest` can find.** It tries sums and differences of adjacent columns, children sums and
    column sums (design section 3.1). On the cash pages that is the twelve months against the total,
    the estimates against the total and the accruals, the revenue and disbursement totals, the
    lifecycle's sums and page 2's fund totals. It cannot find that a month opens with the last
    month's closing, or that page 1 equals page 2. The test lists both kinds.
17. **What settles a description.** `docs/evidence/descriptions/qcmr.tsv` holds one line for each
    column that the prototype marks provisional, with the edition and page read, the printed caption,
    the meaning, and the sum on that page that shows it. The test holds each line's meaning to the
    declared measure.

## Pull requests

One GitHub stack, bottom first. Each pull request also touches `docs/design.md`,
`docs/deviations/step-08.md`, `docs/progress.md` and `docs/plan-notes.md` for what it builds,
`docs/evidence/coverage.tsv` for the quirks it handles, the pins of
`packages/checkedtables/tests/test_library_shape.py` for the kit types and lists it changes,
`tests/test_purity.py` for the outside names its pure modules import, and `CLAUDE.md` when it adds a
command. Paths below drop `packages/` and the `src` folders. Each shows the pinned data files of the
two released datasets unchanged, or stops.

A run that reads the bucket needs the four `DATADESK_R2_*` settings, a spend the three
`DATADESK_TEXTRACT_*`, the release `DATADESK_R2_RELEASE_BUCKET`, and the held tests
`DATADESK_HELD_PDFS`. A worktree has no `.env`, so a run names the main checkout's. A recorded run
shows its count of tests, since a held test with no folder skips.

### S8-A, `step-08/a-checks`: checks and records take several tables of one file

Builds on `main`. `feat(checkedtables): check row overrides and several tables of one file`.

- Files: `checkedtables/checks/`, `checkedtables/rows.py`, `columns.py`, `datadesk/core/vocab.py`,
  `core/tables/catalog.py`, `core/context.py`, `core/rowschemas.py`, `core/measures.py`,
  `core/checks/run.py`, `core/records.py`, `core/parse_plan.py`, `core/acks_migrate.py`,
  `shell/loaders/`, `data/acks/`, `data/records/`, their tests, `tests/test_table_catalog.py`,
  `tests/test_qcmr_positions.py`.
- Builds shape 8, and the named column of shape 11. Closes F007 and F075, two lines of
  `coverage.tsv`. Proves each item with the input its follow-up gives. Proves with records of three
  tables on one file that each gate counts its own, and that a record left unused stops its own
  dataset alone.

### S8-B, `step-08/b-obligations`: Table O-2 of the 50 text editions

Builds on S8-A. `feat(datadesk): parse and check Table O-2 from FY2014 Q3`.

- Files: `datadesk/core/tables/qcmr_obligations.py`, `qcmr_common.py`, `catalog.py`,
  `core/registry/`, `core/vocab.py`, `shell/loaders/registry.py`, `data/catalog.toml`,
  `data/rows/qcmr_obligations.toml`, `data/registry/`, `data/acks/qcmr_obligations/`, 103 word
  fixtures, `tests/test_qcmr_obligations.py`, `tests/test_obligations_checks.py`,
  `tests/test_registry_data.py`, the catalog's tests, the three inventory tests of shape 2.
- Owns C6 and L1. Builds shapes 2, 6 and 7, with the six acknowledgments of fact 15. Proves that no
  ink is lost, that each department seam has paired fixtures, and that a number moved one row or one
  column fails a check.

### S8-C, `step-08/c-personal-services`: Table O-3 of the 50 text editions

Builds on S8-B. `feat(datadesk): parse and check Table O-3 from FY2014 Q3`.

- Files: `datadesk/core/tables/qcmr_personal_services.py`, `catalog.py`, `data/catalog.toml`,
  `data/rows/qcmr_personal_services.toml`, `data/registry/`, `data/acks/qcmr_personal_services/`,
  the fixtures of shape 2, `tests/test_qcmr_personal_services.py`,
  `tests/test_personal_services_checks.py`, `tests/test_held_reports.py`.
- Owns C4a and C5. Builds shape 5 and O-3's half of shape 3. Adds 44 acknowledgments, the 14 sums
  and the 30 differences of fact 21. Proves that a note never becomes a heading, and that a block
  whose heading is taken away stops its edition.
- Runs, recorded: the held test on the 50.

### S8-D, `step-08/d-cash`: the cash pages of the 50 text editions

Builds on S8-C. `feat(datadesk): parse and check the cash flow pages from FY2014 Q3`.

- Files: `datadesk/core/tables/qcmr_cash.py`, `catalog.py`, `core/measures.py`, `core/records.py`,
  `release/plan.py`, `checks/run.py`, `shell/loaders/records.py`, `checkedtables/checks/`,
  `checkedtables/pipeline.py`, `data/catalog.toml`, four files in `data/rows/`, `data/registry/`
  with the taxes that the rows name, `data/acks/qcmr_cash/`, 100 word fixtures,
  `tests/test_qcmr_cash.py`, `tests/test_cash_checks.py`, the catalog's tests.
- Owns C1a, C3 and C7a. Builds shapes 1, 3, 4 and 9, with the 33 acknowledgments of fact 8. Rewrites
  the definition of `budget_basis`, which leaves out Not Accrued (F082). Proves that the backtick
  and a margin digit change no number.
- Lets page 2's caption row, `July 31 Aug 31 ... June 30`, close its header. `cut_pages` gives a
  BLOCK `row_in_header` when a page's last header line ends in a value, and so stops page 2 in
  every text edition where it was found (follow-up 1 of pull request 105).

### S8-E, `step-08/e-series`: checks across editions, and `suggest`

Builds on S8-D. `feat(datadesk): compare one subject across editions and suggest checks`.

- Files: `checkedtables/checks/`, `checkedtables/suggest.py`, `datadesk/core/checks/series.py`,
  `core/tables/qcmr_cash.py`, `checks/run.py`, `shell/report.py`, `shell/cli.py`, their tests,
  `tests/test_cash_checks.py`.
- Owns L3 and L5. Builds shapes 10 and 16. Proves that `suggest` gives no identity that fails on the
  page and adds no check, and that a changed General balance on page 2 gives one WARN. Reports the
  cross-edition differences of the three new tables by count, for the owner.

### S8-F, `step-08/f-ocr`: Textract responses for cash and Table O-2

Builds on S8-E. `feat(datadesk): declare and read the cash and O-2 pages of the 26 scans`.

- Files: `data/records/qcmr/`, `shell/run_parse.py`, `shell/cli.py`, their tests,
  `tests/test_archive_inventory.py`.
- Builds shape 12. Proves that P-1 still parses in the 26 while the new pages wait, and that its 52
  responses are not planned again. Before the spend, the owner agent renders each declared page,
  confirms its title by eye and reads its turn.
- Runs, recorded: `datadesk ocr`, which must print exactly the 104 pages of the list below. Then,
  after the owner's go for the calls and the bucket writes, the same with `--spend`. The pull request
  records the pages that Textract billed, and the count of cells under the floor beside fact 3.

### S8-G, `step-08/g-scans`: cash and Table O-2 of the 26 scans

Builds on S8-F. `feat(datadesk): parse the cash pages and Table O-2 of the scanned editions`.

- Files: `checkedtables/assemble.py`, `lex.py`, `records.py`, `datadesk/core/tables/`,
  `core/vintage.py`, `core/parse_plan.py`, `core/checks/run.py`, `release/provenance.py`,
  `data/catalog.toml`, `data/records/qcmr/`, `data/rows/`, `data/registry/`, `data/acks/`, 104 word
  fixtures, `tests/test_qcmr_cash.py`, `tests/test_qcmr_obligations.py`, `tests/test_cash_checks.py`.
- Owns C1b and C7b. Builds shapes 11, 13 and 14. Proves that a wrong zero stops its edition, that a
  zero in no exact check needs a reading, that every reading and note is used, and that debris in the
  margin of FY2008 Q4 joins no cash row (QCASH-Q16).
- Runs, recorded: `datadesk readings` for the sheets. The owner checks them before the release.

### S8-H, `step-08/h-scans-o3`: Table O-3 of the 26 scans

Builds on S8-G. `feat(datadesk): parse Table O-3 of the scanned editions`.

- Files: as S8-G for O-3, with the fixtures of four scans at most, `tests/test_held_reports.py`.
- Owns C4b. Declares the 323 pages of O-3 itself. Proves the block rule on a scan with Streets'
  italic divisions and with `(See footnote above)` inside a block, and that the prior-year zero of a
  sub-department takes a reading (FY2012 Q4, Chronic Disease Control).
- Runs, recorded: `datadesk ocr`, which must print exactly the 323 pages, the same with `--spend`
  after the owner's go, the held test on the 76, and the reading sheets.

### S8-H2, `step-08/h2-fy2010-q4-cash`: the cash of FY2010 Q4 without its Under (Over) column

Builds on S8-H. `feat(datadesk): withhold the Under (Over) column of FY2010 Q4's cash revenue`.
Added on December 19, 2026 for decision 47, with no Plan run and no Codex review of the plan, by
the hub's choice.

- Files: `data/catalog.toml`, `data/acks/qcmr_cash/qcmr_2010_06_30.toml`,
  `tests/test_cash_checks.py`, `tests/test_qcmr_cash.py`, `tests/test_catalog_data.py`.
- Owns no clause of section 15, and P2 still asks for 323 passing gates. One `[[dataset.withheld]]`
  record of `qcmr_cash` names the 16 cells of Under (Over) on page 70, 11 that print a value and 5
  blank, so no row of the column publishes. Ten `source_arithmetic` acknowledgments cover the ten
  sums of `budget_adds_total_and_accruals` that the column fails, since decision 23 still checks
  a withheld cell (a call of the build the owner may overturn).
- Proves, each by a test:
  - the cash gate of FY2010 Q4 passes, and 24 of the 26 scans pass theirs, with FY2008 Q1 and Q2
    stopped and no open failure: `test_the_cash_scans_pass_with_their_acks_but_fy2008_q1_and_q2`
    in `tests/test_cash_checks.py`;
  - the catalog holds the record: `test_cash_withholds_the_under_over_column_of_fy2010_q4` in
    `tests/test_catalog_data.py`;
  - FY2010 Q4 releases every cash cell but the 16, the manifest lists the record, and with the
    record taken away the 16 cells release, since a withheld record decides what is written and
    not the gate: `test_fy2010_q4_releases_every_cash_cell_but_its_under_over_column` in
    `tests/test_qcmr_cash.py`, and 24 editions in
    `test_the_release_rows_of_the_scans_keep_the_printed_cutoff`;
  - each of the ten acknowledgments taken away stops FY2010 Q4 on its sum alone:
    `test_taking_away_one_under_over_acknowledgment_stops_fy2010_q4`, `tests/test_cash_checks.py`;
  - the record with one more cell that the page does not print stops FY2010 Q4 with
    `unused_record`: `test_an_under_over_record_naming_a_cell_page_70_lacks_stops_fy2010_q4`, same
    file.
- Runs, recorded: `just gates`, `datadesk check` with 318 of 323 gates passing, a dry run of
  `datadesk release`, and the held test on the 76.

### S8-I, `step-08/i-names`: evidence that each number has the right name

Builds on S8-H2. `test(datadesk): hold the three tables to the old release and to labeled pages`.

- Files: `docs/evidence/baseline/`, `resolved/`, `labeled/`, `crops/`, `descriptions/`,
  `datadesk/core/measures.py`, `tests/test_qcmr_names.py`, `tests/test_evidence.py`.
- Owns P1 and L4. Builds shapes 15 and 17. Evidence, and the descriptions it settles. The labeled
  file of each table ties cells of one page of each layout, scans included, to their row labels and
  captions. Shows P1's test failing on two departments swapped in one edition.
- Stops for the owner's look at the rendered pages and the sheets of S8-G and S8-H.

### S8-J, `step-08/j-release`: the release of the three tables

Builds on S8-I. `feat(datadesk): release the QCMR cash, O-2 and O-3 tables`.

- Files: `data/catalog.toml`, `datadesk/core/vocab.py`, `release/`, `tests/test_qcmr_release_plan.py`,
  `tests/test_canary.py`.
- Owns P2. Its test plans a release of the whole corpus and requires 318 passing gates of the 323 in
  five datasets: 76 editions each of P-1, O-2, O-3 and cash, and 19 of the obligation history. The
  five of decision 48 stop and are named as left out: cash and O-2 of FY2008 Q1 and Q2, and O-3 of
  FY2008 Q2. It breaks one edition's gate, and requires that edition of that dataset named as left
  out and every other one released. Closes 69-12, since the new tables give `rows.py`, `vintage.py`
  and `proof.py` inputs that tell each listed mutant apart. Proves that two plans of the release are
  byte-equal. Lists every call the owner may overturn in one place.
- Runs, recorded: `datadesk check` on the archive, with 318 of the 323 gates passing and the five of
  decision 48 stopped, then `datadesk release <id>`, and after the owner's go the same with
  `--publish`.

## The pages of the 26 scans

PDF page numbers, found with Tesseract and checked by eye on contact sheets. Table O-2 is the two
pages before the first page of O-3, and cash page 2 is the page after the one listed. The pages are
on their side in nearly every scan, and S8-F reads each turn.

| Edition | Cash page 1 | O-3 | Edition | Cash page 1 | O-3 |
|---|---|---|---|---|---|
| 2007-09-30 | 71 | 25–35 | 2010-12-31 | 60 | 20–31 |
| 2007-12-31 | 68 | 22–32 | 2011-03-31 | 59 | 20–31 |
| 2008-03-31 | 68 | 22–32 | 2011-06-30 | 58 | 20–31 |
| 2008-06-30 | 69 | 23–33 | 2011-09-30 | 58 | 20–31 |
| 2008-09-30 | 59 | 20–31 | 2011-12-31 | 72 | 23–34 |
| 2008-12-31 | 61 | 20–31 | 2012-03-31 | 72 | 23–34 |
| 2009-03-31 | 58 | 19–30 | 2012-06-30 | 62 | 20–36 |
| 2009-06-30 | 58 | 20–31 | 2012-09-30 | 74 | 23–36 |
| 2009-09-30 | 69 | 23–34 | 2012-12-31 | 66 | 21–34 |
| 2009-12-31 | 68 | 21–32 | 2013-03-31 | 65 | 21–34 |
| 2010-03-31 | 68 | 21–32 | 2013-06-30 | 80 | 25–40 |
| 2010-06-30 | 70 | 21–32 | 2013-09-30 | 59 | 21–32 |
| 2010-09-30 | 72 | 23–34 | 2013-12-31 | 78 | 27–38 |

## Risks to probe

1. **The page list is the spend.** A wrong page costs a call. S8-F and S8-H hold the printed list of
   `datadesk ocr` to the declared pages, page by page, before any call. Each response has a key of
   its own page and turn, so P-1's 52 are found as before.
2. **The estimates of fact 3 are of other bytes.** S8-F and S8-H report the real counts before a
   reading is recorded.
3. **The unlabeled subtotal of the legacy cash pages** (fact 7). Nobody has said what it adds. S8-G
   finds the sum it equals on every page that prints it. If no one sum holds, the line publishes
   nothing and is a question for the owner.
4. **Wide grids on sideways scans.** The legacy cash grids have 16 and 17 columns with no drawn
   rule, and no scanned page with so many has been bound. If captions bind wrongly on any page, S8-G
   stops and looks at all 52 before it writes a second rule.
5. **One office on two rows.** In FY2026 Table O-2 prints `Citizens Police Oversight Commission` and
   `Managing Director-Citizens Police Oversight Com.`, the second with a prior year and no budget.
   If the registry gives both one entity, two rows share a key. S8-B gives each its own.
6. **Margin digits.** The page number of a sideways page joins a row or a label on every table. The
   digits never reach a number in the text editions. S8-G and S8-H show the same for the scans.
7. **A misread above the floor.** A check must catch it. In cash a rounded sum of 12 months passes
   with a last digit that is wrong by a few tenths, so a wrong last digit can publish. P1's
   comparison is the second net, and covers every scanned cash edition.
8. **Old errors that look like ours.** Facts 10, 18 and the old cutoffs of fact 4 all differ from
   the old release on purpose. P1 resolves each on the page.
9. **CI time.** CI runs about 8 minutes today and reads 314 fixtures. The plan adds about 450. S8-D
   and S8-G record the time, and split the job if it passes 15 minutes.
10. **Sizes.** Design section 12 gives `qcmr_cash.py` 225 lines, `qcmr_obligations.py` 120,
    `qcmr_personal_services.py` 170, `suggest.py` 210 and `series.py` 200.

## Notes this plan leaves

Each pull request removes from `docs/plan-notes.md` and `docs/followups.md` what it builds. This is
where each note that names step 8 goes.

| Note | Where |
|---|---|
| F007, F029, F031, F075, F080, 64-2, 64-7, 64-8, 65-2, 65-3, 65-5, 67-1, 67-3, 67-7, "The catalog rule on a row override's row" | S8-A |
| F049, 85-6 | S8-B |
| F076, F081, F082, 93-11, "The notes of a scope", "The archive prints no font code in the cash pages" | S8-D |
| "The cross-edition checks" | S8-E |
| 73-10, 73-14 | S8-F |
| "Margin debris joins a cash row", "Two cash balances of one edition share a subject", 87-2 | S8-G |
| 87-7, 87-8, "An empty lane for a caption printed over no values" | S8-G if a scan prints the case, else a note for step 9 |
| 69-12 | S8-J |
| "The compared source of a word job", the FY2007 reports, clause 7 of the reading rule and clause 8 on a text layer | "The FY2007 reports" in `docs/plan-notes.md`, the note for the FY2007 piece |

One note is new now, "The FY2007 reports, and the comparison of two word sources". One more comes with
S8-J, for step 13. On December 15, 2026 the owner asked whether a page that shows entities over time,
their fiscal years and the gaps would help. The manifest's editions and withheld entries are its
natural source.

## Codex review

Codex reviewed this plan at `3e2c16c9` on December 15, 2026 and raised 16 findings, 11 of them
blocking (`.codex-review/step-08-plan-3e2c16c9.md`, kept out of git). Each was confirmed by a run or
a quote, and the plan above is revised for all of them.

| Finding | What the plan now says |
|---|---|
| 1. FY07 Q4 and `compare_sources` had no owner | The owner moved both to the FY2007 piece (decision 43) |
| 2. Tables came before their datasets | Each table's pull request adds its dataset (shape 3) |
| 3. A cash record failed P-1's gate | A record names its table (shape 8) |
| 4. Tests that count every QCMR fixture would break | P-1 keeps its own inventory (shape 2) |
| 5. A wrong zero could publish, since not every O-3 cell is in an exact check | Each zero needs a check that passes on that cell (shape 13) |
| 6. The rounded correction rule tested one direction | The value Textract read must fail the same check (shape 9) |
| 7. C1 let the expense era follow the year | Each grid's era is tested alone |
| 8. C4 could pass with a sum missing | The whole expected set of sums is required |
| 9. C7 followed one month | All twelve months, both pages and the release rows |
| 10. P1 could miss a cell or keep a wrong column meaning | The union of keys, matched by printed caption |
| 11. S8-J could pass with a dataset absent | P2 requires 318 passing gates of 323, and the five that decision 48 holds by name |
| 12. An official name does not change P-1's files | Shape 7 says so |
| 13. The cash tables, blanks and taxes were not named | Shapes 3 and 8, and S8-D's files |
| 14. Two balances would share a description | The annual column names the one it repeats (shape 11) |
| 15. The tests of `suggest` and of the descriptions proved little | Shapes 16 and 17 |
| 16. The smaller OCR options did not work | Each run declares its own pages (S8-F and S8-H) |

Three things came out of confirming them. The cash pages leave 2,669 cells blank in the text
editions, each of which would have needed a note (fact 12). The old release files O-2's prior-year
actual under the wrong meaning in 15 editions (fact 18). One missing response holds back every table
of a scan (shape 8).

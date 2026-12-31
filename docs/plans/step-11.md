# Step 11: the fund summary, the revenue schedules and the checks between them

Piece 8 of `docs/queue.md`, on the full track, under the standing go and the lighter review rule
of December 29, 2026. The step's check, as design section 15 words it: "the 26 cross-table cells
are acknowledged. FY2011 to FY2015 schedules parse with the scan grammar. The text grammar on a
scan fixture yields `style_unavailable`." The obligation history of the same step was released
on December 14, 2026 (`docs/plans/bib-obligation-history.md`).

The plan was written on `main` at `c87a0fc4`, with release `2026.12.31.2` live (669,199 rows,
twelve datasets). Every number below was measured unless the sentence says guess. The probes
read the 19 adopted books in `phillyledger-held/bib-city` with this repo's `PdfPlumberReader`,
and the five scans' pages from the old repo's saved Textract responses. A throwaway parse that
no pull request keeps cut the pages by the printed column numbers. Scripts and prints are in
`.cache/step-11/probe/`, outside git (`p01` to `p12`).

**One piece, one release.** The cross checks need both tables, and the check's first clause is
theirs. A release of the fund summary alone would add a dry run and a digest and prove no
clause. So the step is one stack of three build layers.

## What the look found

1. **Both tables are in all 19 books, on 1,028 pages.** 288 pages of "SUMMARY OF OPERATING
   BUDGET", one for each fund and one for All Funds, and 740 pages of "SUPPORTING SCHEDULES FOR
   REVENUES", which follow their fund. By book, FY2009 to FY2027, summaries and schedules:
   15+38, 15+39, 15+39, 15+40, 15+39, 14+38, 14+38, 14+37, 14+38, 14+36, 14+35, 15+37, 15+37,
   15+37, 16+38, 17+42, 17+43, 17+43, 17+46. `p02_pages.txt` and `p02b_scan_pages.txt` list each
   page. All Funds is the first statement of FY2009 (page 19) and the last of FY2027 (page 79).
2. **One caption block in every book.** Every one of the 1,028 pages prints the column numbers
   `(1)` to `(9)`, or `(1)` to `(8)` on a schedule, and "(Amounts in Thousands)". The value
   columns are the actual of FY N-2, the original budget and the current estimate of FY N-1,
   the budget of FY N, and "OVER / (UNDER) FY N-1" as an amount and a percent. Three text pages
   print another caption: FY2023 page 70 says "FY 2021" where FY 2022 is due, FY2018 page 21
   prints the amount's caption as two backticks, and FY2025 page 66 prints "FISCAL 2024 *" with
   a note. OCR respells three more (FY2011 page 62, FY2014 page 53, FY2015 page 69). Four
   subtitles misprint a year (FY2024 page 30, FY2025 pages 71 and 74, FY2026 page 18) over
   captions that are right.
3. **The five scans have no word on any statement page.** FY2011 to FY2015 hold 267 statement
   pages (54, 55, 54, 52, 52), all upright. The 39 archived envelopes are the history's pages,
   so none of the 267 has one. That is read from the records, not from a listing of the bucket.
4. **The old repo holds a paid Textract response of every one of those pages.**
   `../gov-budget-data/artifacts/textract_cache/` has one response for each page of each scan,
   under the sha256 of the City's archived file, made by `AnalyzeDocument` with `TABLES` on a
   300 dpi PNG. That is this repo's call. Only the renderer differs, PyMuPDF and not pdfium. On
   the 39 history pages, which both read, the old responses and the archived envelopes hold
   12,017 and 12,016 words. 12,011 have the same text within two points, and 32 pages have the
   same words (`p10_envelopes.py`). The probes of the scans below read those responses.
5. **One count of lines for each book.** A statement prints 32 lines in FY2009 to FY2012, 31
   in FY2013 and FY2014, 33 in FY2015 and FY2016, 30 in FY2017, 29 in FY2018, 28 in FY2019, 29
   in FY2020 to FY2026 and 30 in FY2027. In FY2024 the General Fund and All Funds print two
   advances lines where the other 15 funds print one (BIB-Q41). The books to FY2016 print a
   formula in the label, and "Subtotal (12 thru 17)" is wrong on the page: the line adds lines
   12 to 18, in each of its 655 results. A wrapped label carries its line number on the upper
   line in the early books and on the lower one in the late ones. The General Fund's statement
   of FY2024 prints "Taxes" with a note mark. Whether two books with one count print one set of
   labels was not measured.
6. **18 funds, and the table letter is no key.** The funds are 010, 011, 020, 040, 050, 060,
   070, 080, 090, 100, 110, 120, 130, 140, 150, 160, 170 and 690. Funds 011, 140 and 690 change
   letter between books, and IL, IM, IN and IO each name two to five funds. Nine schedule pages
   print a number that their fund's summary does not: FY2012 page 66, FY2015 page 54, FY2016
   page 56, FY2018 pages 68 and 69, FY2019 pages 69 and 70, FY2025 and FY2026 page 71. The
   title of each names its line.
7. **103,098 cells.** The summaries hold 8,704 value rows and the schedules 8,479, six cells
   each. In the 14 text books: 45,084 numbers, 8,798 percents, 3,707 `n/a`, 17,334 dashes and
   449 blank cells, all 449 in FY2016 to FY2027. The row "Other Sources" of FY2018 page 21 is
   one, seen on the page. FY2009 to FY2017 print `--`, later books `-`.
8. **In the scans, OCR read 4,251 dash cells as something the kit refuses.** Of 3,291 words
   `--`, 3,253 are under the floor of 95 (2,394 of them at 90 or more). 998 more cells came
   back as `:` (962), `I` (35) or `;` (1). The root then looked at the ink of every one of them at
   200 dpi: code found two short bars, or one where they touch, in nearly all, and the root saw
   `--` in the crop of each other one and of each `I` and `;` (`root/ink.py` and its sheets in the
   probe folder). None prints a digit. 257 of the cells are in the schedules. Against that,
   18,755 of 18,789 numbers and 3,255 of 3,257 percents are at or over the floor. Five cells came
   back as `O`, and 23 have no word at all.
9. **Every sum inside a fund summary is exact once a dash and a blank count as nothing.** Ten
   column sums and the row difference "budget less current estimate" give 17,007 results with
   a value in them over the 288 statements. The scans' count each spelling of fact 8 as a dash.
   17,005 have no difference. Two differ by 1, both in the actual of "Subtotal Net Adjustments"
   of FY2015: pages 20 and 21, where 25,441 less 13 less 4 prints as 25,425
   (`p08_summary_sums.txt`). About half of the 17,007, 8,431, read a dash.
10. **A dash is not zero in the old schedules.** In FY2009 to FY2016 the Grants Revenue Fund's
    schedule prints `--` for the actual of each source and a number for the subtotal: FY2009
    page 49 prints `--`, `--` and a subtotal of 315. 175 sums differ in that column alone. From
    FY2017 on the probe's search matched every schedule sum but five, with a dash as zero.
11. **Schedule sums: 1,797 exact and 20 leads.** 8,469 of 8,479 row differences are exact. The
    ten others: FY2018 page 25 (three rows, 10,250 in all) and page 31 (two rows, 1,791 in
    all), FY2026 pages 21 and 23 (three rows, 5 each), FY2012 page 53 (81) and FY2015 page 22
    (36). The 20 sums that the probe's search did not match are in `p09_cross.txt`: the totals
    over those rows, FY2013 page 24 and FY2014 page 21 (off by 1), FY2021 page 23, FY2023 page
    49 (32), and the Aviation and Grants totals of FY2010 to FY2016, whose layout the search
    does not model. Which of the 20 the page proves wrong is not settled.
12. **The cross-table cells are 26 with the increase column, and 16 without it.** Each
    schedule's total against the summary line its title names: 565 schedules, 2,818 cells equal
    and 7 differ. Each All Funds line against the sum of the funds: 2,861 equal and 19 differ,
    with the one advances line of FY2024's other funds set against the second of the two. The
    26 are the old repo's 26, cell for cell, and all are in text books.

    | Book | Check | Cells | Difference | Pages |
    | --- | --- | --- | --- | --- |
    | FY2009 | All Funds, opening, adjusted and closing balance, original budget | 3 | -24,798 | 19, 42 |
    | FY2019 | Special Gasoline Tax, non-tax, actual | 1 | 218 | 41, 42 |
    | FY2022 | Community Development, other governments, actual | 1 | 2,222 | 52, 54 |
    | FY2022 | Acute Care, taxes, budget and increase | 2 | -339 | 61, 62 |
    | FY2023 | HealthChoices, non-tax, budget and increase | 2 | 1 | 40, 41 |
    | FY2025 | All Funds, six lines, current estimate, budget and increase | 12 | 2,000 | 76 |
    | FY2026 | General, non-tax, increase | 1 | 5 | 17, 23 |
    | FY2027 | All Funds, non-tax and other funds, budget and increase | 4 | 5,206 | 79 |

    Design section 5.4 lists four `MEASURES`, without the increase. With four the count is 16.
13. **Bold marks the owner banners, where the page has bold.** In 13 text books a value-less
    line of a schedule is bold when it names an agency or a lettered group, and not bold when
    it is "Federal:", "State:" or "Other Governments:" or the upper line of a wrapped label.
    FY2021 has no bold word on any of its 52 statement pages, and nor do pages 25, 26, 27 and
    67 of FY2022. In the scans the value-less lines are 172 refining banners in those three
    spellings, 40 upper lines of wrapped labels and 680 owner banners. Seven of the 680 are not
    a banner of a text book: "Mayor's Office - Mural Arts Program" and "Mayor's Office of Arts
    & Culture" in FY2012 to FY2014, and "Behavioral Health I Intellectual Disability" on FY2015
    page 51, where OCR read the stroke as a letter.
14. **The kit already blocks a bold rule on a page with no style.**
    `test_a_bold_rule_on_a_page_with_no_style_blocks` passes on `main`.
15. **Last year's budget is this year's original budget.** By fund and label, 7,768 of 8,106
    summary cells equal the budget of the book before. Nine differ on the page: six of FY2012,
    where Water, Aviation and All Funds move 8,800 and 4,400 between pensions and other
    benefits, and three of FY2026, which corrects the 2,000 of fact 12. Twelve more of FY2027
    are the probe's labels and not the page. 317 cells have a label the book before lacks.
16. **The old release holds 47,489 cells of the fund summary and 49,765 of the schedules**, in
    `resolved/budget_in_brief_adopted_fy09` to `fy27` of `2026.08.02`, each with `value`,
    `value_year`, `value_unit` and `source_page`. It holds no dash.

## The check, clause by clause

| # | Clause | Pull request | Test that proves it |
| --- | --- | --- | --- |
| C1 | The 26 cross-table cells are acknowledged | S11-D | `test_the_26_failing_cells_are_the_acknowledged_ones` in `tests/test_bib_cross.py` (reads the bucket, skips in CI): over the 19 books `bib_cross.cross_checks` gives the results of `schedule_feeds_summary` and `funds_sum_to_all_funds` in five measures that `docs/evidence/step-11/pages.tsv` counts (2,825 and 2,880 by the probe), the 26 of fact 12 fail, each has one used acknowledgment, and no other fails. `test_a_cell_fails_without_its_acknowledgment` takes one out. `test_cross_checks_follow_keys` runs in CI on tables built by hand: one result for each schedule, fund line and measure, `two_schedules_one_line` and `cross_table_unmatched` |
| C2 | FY2011 to FY2015 schedules parse with the scan grammar | S11-C | `test_every_schedule_page_of_the_scans_parses_with_the_scan_grammar` in `tests/test_bib_statement_scans.py` (bucket, skips in CI): the 194 schedule pages give no finding and the row counts of `docs/evidence/step-11/pages.tsv`. `test_a_scan_schedule_page_parses_with_the_scan_grammar` runs in CI on the word fixtures of FY2011 page 26, of a Grants page with the three refining banners and of FY2015 page 51 |
| C3 | The text grammar on a scan fixture yields `style_unavailable` | S11-C | `test_the_text_grammar_on_a_scan_page_is_style_unavailable` in `tests/test_bib_revenue_schedule.py`, in CI: `TEXT_GRAMMAR` on the fixture of FY2011 page 26 gives BLOCK `style_unavailable` and `grammar_for` picks `SCAN_GRAMMAR` for it |
| P1 | From the head of section 15: every edition passes its gate | S11-B, S11-C, S11-D | `datadesk check` over the 19 books, each layer for its table, with the gate lines in the pull request |
| P2 | From the head of section 15: every cell is compared with the pinned old release on value, year and unit | S11-B, S11-C | `test_every_cell_matches_the_old_release` in `tests/test_bib_statement_names.py`: each of the 47,489 and 49,765 old cells is matched by page, row and column, and its value times its multiplier, its `value_year` and its `value_unit` equal the new row's value, period and unit, or the cell is a row of `docs/evidence/resolved/bib_fund_summary.tsv` or `bib_revenue_schedule.tsv` with the page that shows the cause. `test_the_baseline_is_the_pinned_old_release` |
| P3 | A line has one row key through every edition | S11-B, S11-C | `test_the_original_budget_is_the_budget_of_the_book_before` in `tests/test_bib_statement_names.py`: by row key, each book's original budget equals the budget of the book before, apart from the rows of `docs/evidence/step-11/restated.tsv`, which starts from the nine of fact 15 |
| P4 | Every caption names the year its column is published under | S11-B, S11-C | `test_every_caption_names_its_period`: the six captions of each of the 1,028 pages against the book's year, with a `HEADER_MISPRINT` note for each text page of fact 2, an alias for each OCR spelling, and no other |
| P5 | The two grammars agree | S11-C | `test_both_grammars_give_the_same_rows_where_the_page_has_bold`: on every schedule page of a text book that holds a bold word, `SCAN_GRAMMAR` and `TEXT_GRAMMAR` give the same keys and kinds |
| P6 | The twelve released datasets do not change | S11-D | The dry run, and the root's comparison of label, period, proof and reading |

## Pull requests

One GitHub stack, `step-11`, built with `gh stack`. Each layer builds on the one below.

**Acknowledgments.** Each is written from the failure of the new check, once both blind reads
of `gpt-6.3-astra` confirm the total and each operand on the page, a dash too. Where it misreads
one, decision 62 decides. The reason names the sum and its difference, and the old record is a
lead only. The 26 cells of C1 have 331 operands: two for each of the seven schedule cells, 15
for each cell of FY2009 and 17 for each of FY2025 and FY2027. The two sums of fact 9 have ten.
The schedule leads of fact 11 have 200 at most, which is a guess. That is about 1,080 reads in
batches of 19.

**S11-A, `step-11/a-plan`.** This file.

**S11-B, `step-11/b-summary`. The scans' words and the fund summary.** Builds on S11-A. Owns
P1 to P4 for `bib_fund_summary`.
- `datadesk ocr --saved <folder>` writes the envelope of each listed page from a saved
  response, under a second config that names the PyMuPDF render, and calls no service (call 1).
  A test holds the imported words of the 39 history pages to the count of fact 4. The records
  of the five scans name the 267 pages and that config.
- The kit reads a scan's dash, once the owner has said yes to the words under "Needs his go": a
  column may list the words that OCR gives a dash, and a dash word under the floor stays a dash
  in such a column. The list is `:`, `;` and `I`, a tuple and no flag (hard rule 5), it holds only
  for a cell with no other word, and no other table sets it. `docs/evidence/step-11/scan_dashes.tsv`
  has a row for each cell so read, with its page, its column, what OCR read and what its ink shows.
  `test_every_scan_dash_is_a_dash_on_the_page` rebuilds the file from the held books, skips in
  CI, and fails on a cell whose ink is no dash or which the file lacks. Such a dash is not sure for a
  pin of decision 46, so a faint number beside one goes to the panel. Both tables take the
  catalog's pinned floor. Design sections 3 and 8.3 and the shape test change with it.
- `bib_fund_summary.parse`: era `ruled`, lanes from the printed column numbers, the line number
  as a code and the schedule reference as text, the line sets in
  `data/rows/bib_fund_summary.toml` with one key for a line through every book. A dash means
  zero (call 2). The money and percent columns of FY2016 on are sparse (call 5).
  `resolve_fund` reads the number, never the letter.
- Checks, all exact and BLOCK: the ten column sums and the row difference of fact 9. The
  percent is a WARN ratio, which no probe ran. Two acknowledgments (FY2015 pages 20 and 21).
- The panel's batch 9 for the table, drawn before any read: by the probe 26 numbers under the
  floor and 11 cells with no word, and the cells read as `O`, five in the two tables.
- Files: `core/ocr.py`, `shell/` for the command, `checkedtables` (`columns.py`, `lex.py`,
  `records.py` and their tests), `core/tables/bib_fund_summary.py`, `bib_common.py`, `catalog.py`,
  `core/registry/resolve.py`, `data/rows/`, `data/records/bib/`, `data/acks/`, `data/registry/`,
  word fixtures, `tests/test_bib_fund_summary.py`, `tests/test_bib_statement_names.py`,
  `tests/test_bib_statement_scans.py`, the pin and catalog tests that count tables,
  `docs/evidence/` (`resolved/bib_fund_summary.tsv`, `labeled/`, `step-11/`, the dossier and
  `quirks.tsv` from BIB-Q65), `docs/design.md`, `docs/deviations/step-11.md`,
  `docs/progress.md`, `CLAUDE.md` (the new command).

**S11-C, `step-11/c-schedules`. The revenue schedules.** Builds on S11-B. Owns C2, C3, P5 and
P1 to P4 for `bib_revenue_schedule`.
- `TEXT_GRAMMAR` with the bold rules of design section 6.1, and `SCAN_GRAMMAR` with
  `SCAN_SUB_BANNERS` of three spellings. `grammar_for` gives the scan grammar to a page with no
  text layer and to a text page with no bold word (fact 13). The upper line of a wrapped label
  joins its row. The instance is the fund and the category that the title names (fact 6).
- A dash means no value to FY2018 and zero from FY2019 (call 2). Checks: the row difference,
  each subtotal and total, and the recap of the Grants schedule. Each lead of fact 11 is
  settled on its page: a layout the grammar reads, or an acknowledgment.
- The panel's batch 9 for the table: by the probe 8 numbers and 2 percents under the floor and
  12 cells with no word. A model's read of a percent gives no value, so those stay blank.
- Files: `core/tables/bib_revenue_schedule.py`, `bib_common.py`, `catalog.py`, `data/rows/`,
  `data/records/bib/`, `data/acks/`, `data/registry/aliases/`, word fixtures,
  `tests/test_bib_revenue_schedule.py`, the three shared test files of S11-B, `docs/evidence/`,
  `docs/design.md`, `docs/deviations/step-11.md`, `docs/progress.md`.

**S11-D, `step-11/d-cross`. The checks between the tables, and the release.** Builds on S11-C.
Owns C1 and P6.
- `bib_cross.cross_checks` as design section 5.4 gives it, with `increase` added to `MEASURES`
  and the FY2024 split in `ALL_FUNDS_SPLITS`. The 26 acknowledgments, in
  `data/acks/bib_cross/`.
- `docs/evidence/step-11/release-diff.md`: the added rows for each dataset and edition, from
  the dry run. The root publishes that diff.
- Files: `core/tables/bib_cross.py`, `core/checks/` where the cross checks are wired,
  `data/acks/`, `tests/test_bib_cross.py`, `docs/evidence/step-11/`, `docs/design.md`,
  `docs/deviations/step-11.md`, `docs/progress.md`, `docs/followups.md`.

## Risks

- **The scans wait for one yes.** Without the rule of "Needs his go" 4,251 cells of the five scans
  are unreadable, and the panel does not read a `--` (clause 1 of section 16.6 leaves out a word
  of two glyphs and no digit). S11-B builds the 14 text books and the import first. If he says
  no, the five scans' editions stay held, and the plan comes back to him with C2.
- **A number that OCR read as a dash.** In the fund summary an exact sum reads every money
  cell, and fact 9 found none. In a scan's schedule a dash is no value, so a sum that reads one
  misses an operand and cannot fail (BIB-Q50). The ink of those 257 cells is their proof (fact 8).
- **The saved responses are another render.** Fact 4 measures the difference on 39 pages, not
  on the 267. The sums of fact 9 passing on the scans is the evidence for those.
- **The probe is not the parser.** Its lanes come from the column numbers and its labels from a
  rough join. The counts of facts 7, 11 and 15 and of the last section are its counts, and the
  build's are the ones that hold. A difference is no finding by itself.
- **Line keys across the line sets** (BIB-Q38, Q39, Q41). 317 cells of fact 15 change label.
  P3 fails on a key that joins the wrong lines.
- **FY2021 and four pages of FY2022 print no bold.** P5 holds the scan grammar to the bold
  evidence, so those pages do not rest on a guess.
- **The fund of number 150** names Philadelphia County Demolition from FY2023 (BIB-Q45).
- **Memory.** One heavy run at a time, through the lock. The gates may run in six shards.

## Needs his go

One thing, and it stops only the scans' part of S11-B and what stands on it.

- **How a scan's dash is read.** Hard rule 4 says that a reading of a scanned cell is a record with
  a page, its readers and a reason, and that the panel rule reads each cell that needs one. A
  list of spellings is neither, so it needs his yes (stop 7). The words for hard rule 4: "One
  exception stands: in the fund summary and the revenue schedules of the Budget in Brief for FY2011
  to FY2015, which are scans, a cell that OCR read as `--`, `:`, `;` or `I` alone is the dash that
  the page prints, however sure OCR was. A list names each such cell with its ink, and a test
  rebuilds it from the pages." The change also narrows the floor of decision 8 for those cells
  (design section 8.3). The root edits `CLAUDE.md` itself, on his direct yes.

Nothing else stops the run while call 1 stands.

- No file is downloaded. No page goes to Textract. Nothing changes `../gov-budget-data`, which
  the import only reads. The panel rule and its thresholds do not change.
- The import of call 1 writes 267 envelopes to the archive bucket. It is no spend and none of
  the seven stops.
- If he overturns call 1: `uv run --env-file .env datadesk ocr --spend` for exactly 267 pages,
  about 4 dollars at step 9's rate of 17 cents for 11 pages. The pages' own words will not do
  because they have none (fact 3). The root runs it only when the command without `--spend`
  lists 267.
- Model reads go through `codex exec` and `claude -p`, which his subscriptions cover.

## Calls the owner may overturn

1. **The scans' words come from the old repo's paid responses.** Same files, same call, and
   the difference of fact 4. New calls would cost about 4 dollars and read the same pages
   again.
2. **A dash is zero in the fund summary, and in the schedules from FY2019.** Fact 9 is the
   proof for the summary: FY2009 page 19 prints `0` in All Funds where each fund prints `--`,
   and 17,005 sums agree. It is no value in the schedules to FY2018 (fact 10, BIB-Q50). The
   old release published no dash. The other choice is no value everywhere, which leaves most
   sums of the small funds and all 19 cross cells of All Funds unchecked.
3. **The release shows what OCR read** in `printed` for each such dash, and one note for each
   table counts them. How they are read is not a call but the question above.
4. **The increase is a cross-checked measure.** The count of the check is 26 only with it.
5. **A blank cell of FY2016 on is published blank**, with no note for each of the 449.
6. **A schedule is keyed by its title**, and its printed number is kept as text.
7. **The 16 proposed books stay out.** No clause needs one.

## What the release changes

The release adds two datasets, `bib_fund_summary` and `bib_revenue_schedule`, each from the 19
adopted books, a row for each cell. By the probe that is 52,224 and 50,874 rows. By edition,
FY2009 to FY2027, the fund summary: 2,880, 2,880, 2,880, 2,880, 2,790, 2,604, 2,772, 2,772,
2,520, 2,436, 2,352, 2,610, 2,610, 2,610, 2,784, 2,868, 2,958, 2,958, 3,060. The schedules:
2,802, 2,796, 2,778, 2,826, 2,808, 2,730, 2,658, 2,664, 2,604, 2,706, 2,616, 2,586, 2,568,
2,550, 2,580, 2,670, 2,628, 2,622, 2,682. `docs/evidence/step-11/release-diff.md` of S11-D
gives the build's counts, and the root publishes only that diff.

It changes and removes no row of the twelve datasets of release `2026.12.31.2`. S11-B changes
kit code that they run through, so the root also compares the label, period, proof and reading
columns of each of their planned rows with the release and finds no change. The differences
from the old release `2026.08.02` are listed in `docs/evidence/resolved/`, each with its page.

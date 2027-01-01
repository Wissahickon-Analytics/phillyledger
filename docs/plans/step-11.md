# Step 11: the fund summary, the revenue schedules and the checks between them

Piece 8 of `docs/queue.md`, on the full track, under the standing go and the lighter review rule
of December 29, 2026. The step's check, as design section 15 words it: "the 26 cross-table cells
are acknowledged. FY2011 to FY2015 schedules parse with the scan grammar. The text grammar on a
scan fixture yields `style_unavailable`." The obligation history of the same step was released
on December 14, 2026 (`docs/plans/bib-obligation-history.md`).

The plan was written on `main` at `c87a0fc4`, with release `2026.12.31.2` live (669,199 rows,
twelve datasets), and revised once for Codex's review, which the last section answers. Every
number below was measured unless the sentence says guess. The probes read the 19 adopted books
in `phillyledger-held/bib-city` with this repo's `PdfPlumberReader`, and the five scans' pages
from the old repo's saved Textract responses. A throwaway parse that no pull request keeps cut
the pages by the printed column numbers. Scripts and prints are in `.cache/step-11/probe/`,
outside git (`p01` to `p20`).

**One piece, one release, one dataset.** The cross checks need both tables, and the check's
first clause is theirs. So the step is one stack of three build layers with one release. The
two tables are one dataset, `bib_fund_statements`, as the four cash tables are `qcmr_cash`.
`check_all` groups the parses by dataset and edition and runs each `TableEntry.cross_checks`
once on the tables of that group (`core/checks/run.py`). So the cross checks, their 26
acknowledgments and their proofs are in the edition's own gate, and no pass over two datasets
is built. Probe 13 ran `run_checks` on hand-made tables of one file: one `CellsEqual` of a set
named `bib_cross` read a fund summary and a schedule, and another read three summaries.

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
   pages (54, 55, 54, 52, 52), 73 of the summary and 194 of the schedules, all upright. The two
   tables interleave: FY2011 prints its summaries on pages 22, 24, 36 and twelve more, and its
   schedules on 14 runs between them. The 39 archived envelopes are the history's pages, so
   none of the 267 has one. That is read from the records, not from a listing of the bucket.
4. **The old repo holds a paid Textract response of every one of those pages.**
   `../gov-budget-data/artifacts/textract_cache/` has one response for each page of each scan,
   under the sha256 of the City's archived file and one config folder, made by `AnalyzeDocument`
   with `TABLES` on a 300 dpi PNG. The folder is
   `a3b7235bd9eb1755dee8d098dd4e98b7f22810abf199d5db66e9ece5495b442f`. That is this repo's call.
   Only the renderer differs, PyMuPDF and not pdfium. On the 39 history pages, which both read,
   the old responses and the archived envelopes hold 12,017 and 12,016 words. 12,011 have the
   same text within two points, and 32 pages have the same words (`p10_envelopes.py`). The
   probes of the scans below read those responses.
5. **One count of lines for each book.** A statement prints 32 lines in FY2009 to FY2012, 31
   in FY2013 and FY2014, 33 in FY2015 and FY2016, 30 in FY2017, 29 in FY2018, 28 in FY2019, 29
   in FY2020 to FY2026 and 30 in FY2027. In FY2024 the General Fund and All Funds print two
   advances lines, 18 and 19, where the other 15 funds print one (BIB-Q41). The books to FY2016
   print a formula in the label, and "Subtotal (12 thru 17)" is wrong on the page: the line adds
   lines 12 to 18, in each of its 655 results. A wrapped label carries its line number on the
   upper line in the early books and on the lower one in the late ones. The General Fund's
   statement of FY2024 prints "Taxes" with a note mark. Whether two books with one count print
   one set of labels was not measured.
6. **18 funds, and the table letter is no key.** The funds are 010, 011, 020, 040, 050, 060,
   070, 080, 090, 100, 110, 120, 130, 140, 150, 160, 170 and 690. Funds 011, 140 and 690 change
   letter between books, and IL, IM, IN and IO each name two to five funds. FY2021 prints fund
   011 as "011" on page 68 and "01-011" on page 69. Nine schedule pages print a number that
   their fund's summary does not: FY2012 page 66, FY2015 page 54, FY2016 page 56, FY2018 pages
   68 and 69, FY2019 pages 69 and 70, FY2025 and FY2026 page 71. The title of each names its
   line.
7. **103,092 cells.** The summaries hold 8,704 value rows and the schedules 8,478, six cells
   each, with the footer of FY2011 page 27 left out, which OCR read as `-14- -` and the first
   count took for a row (probe 16). In the 14 text books: 45,084 numbers, 8,798 percents, 3,707
   `n/a`, 17,334 dashes and 449 blank cells, all 449 in FY2016 to FY2027. The row "Other
   Sources" of FY2018 page 21 is one, seen on the page. The early books print `--` and the late
   ones `-`, and a late book prints both: line 26 of FY2025 page 44 has four `-` and one `--`.
8. **In the scans, OCR read 4,250 dash cells as something the kit refuses.** Of 3,290 dash
   words, 3,252 are under the floor of 95 (2,394 of them at 90 or more). 998 more cells came
   back as `:` (962), `I` (35) or `;` (1). The root then looked at the ink of every one of them at
   200 dpi: code found two short bars, or one where they touch, in nearly all, and the root saw
   `--` in the crop of each other one and of each `I` and `;` (`root/ink.py` and its sheets in the
   probe folder). None prints a digit. 257 of the cells are in the schedules. Against that,
   18,755 of 18,789 numbers and 3,255 of 3,257 percents are at or over the floor. Five cells came
   back as `O`, and 18 have no word at all.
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
11. **Schedule sums: 1,797 exact and 20 leads.** 8,468 of 8,478 row differences are exact. The
    ten others: FY2018 page 25 (three rows, 10,250 in all) and page 31 (two rows, 1,791 in
    all), FY2026 pages 21 and 23 (three rows, 5 each), FY2012 page 53 (81) and FY2015 page 22
    (36). The 20 sums that the probe's search did not match are in `p09_cross.txt`: the totals
    over those rows, FY2013 page 24 and FY2014 page 21 (off by 1), FY2021 page 23, FY2023 page
    49 (32), and the Aviation and Grants totals of FY2010 to FY2016, whose layout the search
    does not model. Which of the 20 the page proves wrong is not settled.
12. **The cross-table cells are 26 with the increase column, and 16 without it.** Each
    schedule's total against the summary line its title names: 565 schedules, 2,818 cells equal
    and 7 differ. Each All Funds line against the sum of the funds: 2,861 equal and 19 differ.
    FY2024's two advances lines are two comparisons. All Funds' line 18 is the General Fund's
    line 18 alone, and its line 19 is the General Fund's line 19 and the one advances line of
    each other fund. So read, all ten cells agree (probe 14). The 26 are the old repo's 26, cell
    for cell, and all are in text books: 3 of FY2009, 1 of FY2019, 3 of FY2022, 2 of FY2023,
    12 of FY2025, 1 of FY2026 and 4 of FY2027. `docs/evidence/step-11/cross_failures.tsv` lists
    each by edition, check, fund, printed line number, measure, page and signed residual in the
    page's thousands, from probe 14. Its labels are the probe's and no key. The 12 of FY2025 are
    six All Funds lines that differ by 2,000 or -2,000 on page 76, the 4 of FY2027 two lines
    that differ by 5,206 and -5,206 on page 79, and the 3 of FY2009 three balances of the
    original budget, each 24,798 under the funds (page 19). Design section 5.4 lists four
    `MEASURES`, without the increase. With four the count is 16.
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
    `value_year`, `value_unit` and `source_page`. Its `value` is the printed number times its
    multiplier, as the new value is. 21,592 of its cells have no value: 20,619 print `-` or `--`
    and 973 one of the scans' spellings. It holds no `n/a` cell (probe 15).

## The check, clause by clause

| # | Clause | Pull request | Test that proves it |
| --- | --- | --- | --- |
| C1 | The 26 cross-table cells are acknowledged | S11-D | `test_the_26_failing_cells_are_the_acknowledged_ones` in `tests/test_bib_cross.py` (reads the bucket, skips in CI): `check_all` over the 19 books gives 2,825 results of `schedule_feeds_summary` and 2,880 of `funds_sum_to_all_funds`, their failures are the 26 tuples of `docs/evidence/step-11/cross_failures.tsv` and no other, one acknowledgment expects each, every acknowledgment is used, and each gate passes. `test_a_cell_fails_without_its_acknowledgment` takes one out, and `check_all` stops that edition. `test_an_acknowledged_cross_cell_is_published_as_acknowledged` reads the proof of the summary cell and of the schedule's total of FY2019 in the planned rows. `test_cross_checks_follow_keys` runs in CI on tables built by hand: one result for each schedule, fund line and measure, `check_not_evaluated` for a schedule with no line, and the two advances lines of FY2024, where an amount moved from one to the other fails both |
| C2 | FY2011 to FY2015 schedules parse with the scan grammar | S11-C | `test_every_schedule_page_of_the_scans_parses_with_the_scan_grammar` in `tests/test_bib_statement_scans.py` (bucket, skips in CI): `grammar_for` gives `SCAN_GRAMMAR` to each of the 194 schedule pages, and they parse with no BLOCK finding into the instances and row counts of `docs/evidence/step-11/pages.tsv`. `test_a_scan_schedule_page_parses_with_the_scan_grammar` runs in CI on the word fixtures of FY2011 pages 26 and 27, of a Grants page with the three refining banners and of FY2015 page 51, and holds each row's owner, refinement, parent and label to `docs/evidence/labeled/` |
| C3 | The text grammar on a scan fixture yields `style_unavailable` | S11-C | `test_the_text_grammar_on_a_scan_page_is_style_unavailable` in `tests/test_bib_revenue_schedule.py`, in CI: `TEXT_GRAMMAR` on the fixture of FY2011 page 26 gives BLOCK `style_unavailable` and `grammar_for` picks `SCAN_GRAMMAR` for it |
| P1 | From the head of section 15: every edition passes its gate | S11-B, S11-C, S11-D | `datadesk check` over the 19 books, with the gate lines in the pull request. In S11-B the 14 text books pass and each scan stops on `not_parsed` alone. From S11-C all 19 pass |
| P2 | From the head of section 15: every cell is compared with the pinned old release on value, year and unit | S11-B, S11-C | `test_every_cell_matches_the_old_release` in `tests/test_bib_statement_names.py`: the old and the new cells are matched one to one by page, fund, row and column, in both directions. In a pair the old `value`, `value_year` and `value_unit` equal the new value, period and unit. Every other pair, every old cell with no new one and every new cell with no old one is under a named cause of `docs/evidence/resolved/bib_fund_summary.tsv` or `bib_revenue_schedule.tsv`, with the page that shows it and a pinned count. Two causes are rules with a count and no row for each cell: a dash that was null and is zero now (17,981 and 3,201 by probe 15), and an `n/a` that the old release left out (5,070 by probe 16). `test_the_baseline_is_the_pinned_old_release` |
| P3 | A line has one row key through every edition | S11-B, S11-C | `test_the_original_budget_is_the_budget_of_the_book_before` in `tests/test_bib_statement_names.py`: by table instance and row key, each book's original budget equals the budget of the book before, apart from the rows of `docs/evidence/step-11/restated.tsv`, which starts from the nine of fact 15. A line that the book before does not print is a row of `docs/evidence/step-11/new-lines.tsv`, and no other is unmatched. `test_one_label_under_two_funds_is_two_lines` runs in CI on tables built by hand |
| P4 | Every caption names the year its column is published under | S11-B, S11-C | `test_every_caption_names_its_period`: the six captions of each of the 1,028 pages against the book's year, with a `HEADER_MISPRINT` note for each text page of fact 2, an alias for each OCR spelling, and no other |
| P5 | The two grammars agree, and a page with no bold takes the scan grammar | S11-B | `test_both_grammars_give_the_same_rows_where_the_page_has_bold`: on every schedule page of a text book that holds a bold word, `SCAN_GRAMMAR` and `TEXT_GRAMMAR` give the same keys, kinds and parents. `test_a_page_with_no_bold_takes_the_scan_grammar`: `grammar_for` gives `SCAN_GRAMMAR` to each schedule page of FY2021 and to pages 25, 26, 27 and 67 of FY2022 and `TEXT_GRAMMAR` to every other, and the rows of those pages are held to `docs/evidence/labeled/` |
| P6 | The twelve released datasets do not change | S11-D | The dry run, and the root's comparison of label, period, proof and reading |
| P7 | Every statement is the one its pages print | S11-B, S11-C | `test_every_statement_is_on_its_pages` in `tests/test_bib_statement_names.py` (bucket, skips in CI): each parsed table's fund, category and pages equal `docs/evidence/step-11/pages.tsv`, which lists each of the 1,028 pages with its table, fund, category, printed schedule number and row count, and each indexed book has its rows there |
| P8 | A dash under the floor proves no faint number | S11-C | `test_a_faint_dash_pins_no_faint_number`, in CI on the fixture of FY2011 page 70 (the bullet of S11-C) |

## Pull requests

One GitHub stack, `step-11`, built with `gh stack`. Each layer builds on the one below.

**Acknowledgments.** Each is written from the failure of the new check, once both blind reads
of `gpt-6.3-astra` confirm the total and each operand on the page, a dash too. Where it misreads
one, decision 62 decides. The reason names the sum and its difference, and the old record is a
lead only. The dataset's are in `data/acks/bib_fund_statements/`, a file for each edition. The
26 cells of C1 have 331 operands: two for each of the seven schedule cells, 15 for each cell of
FY2009 and 17 for each of FY2025 and FY2027. The two sums of fact 9 have ten. The schedule
leads of fact 11 have 200 at most, which is a guess. That is about 1,080 reads in batches of 19.

**S11-A, `step-11/a-plan`.** This file and `docs/evidence/step-11/cross_failures.tsv`.

**S11-B, `step-11/b-text`. Both tables in the 14 text books.** Builds on S11-A. Owns P5, and
P1 to P4 and P7 for the text books. It is not cut by table: pull request 151 read three tables
in 1,126 lines of source and 1,535 of tests.
- The catalog holds the dataset and both tables from here, so the records of S11-C name tables
  that exist. Until S11-C a scan declares no page of them, and its edition stops on
  `not_parsed`.
- `resolve_fund(reg, banner, code, fiscal_year)` and `normalize_printed_code`, with
  `MatchedBy.CODE` and `Resolved.conflict`, as design sections 2.2 and 3.2 give them and no
  code has yet. The name decides, and a code of another fund is the conflict. `funds.toml`
  holds two funds today and gains the 18 of fact 6 with their dated codes (fund 150, BIB-Q45).
  `011` and `01-011` are one code, All Funds prints none, and the table letter is never read.
- `bib_fund_summary.parse`: era `ruled`, lanes from the printed column numbers, the line number
  as a code and the schedule reference as text, the line sets in
  `data/rows/bib_fund_summary.toml` with one key for a line through every book. A dash means
  zero (call 2). Both spellings are read and kept as printed, with a test of the row of fact
  7. The money and percent columns of FY2016 on are sparse (call 5).
- `bib_revenue_schedule.parse`: `TEXT_GRAMMAR` with the bold rules of design section 6.1, and
  `SCAN_GRAMMAR` with `SCAN_SUB_BANNERS` of three spellings. `grammar_for(page: Page) ->
  RowGrammar` gives `TEXT_GRAMMAR` to a page that holds a bold word and `SCAN_GRAMMAR` to any
  other, which is a text page with no bold (fact 13) and, from S11-C, each page of a scan. The
  design's `grammar_for(version, sources)` cannot tell page 24 of FY2022 from page 25, so its
  line in section 3.2 and its sentence in section 6.1 change. The upper line of a wrapped label
  joins its row. The instance is the fund and the category that the title names (fact 6). A
  dash means no value to FY2018 and zero from FY2019 (call 2).
- Checks, all exact and BLOCK. The fund summary has the ten column sums and the row difference
  of fact 9. The schedules have the row difference, each subtotal and total, and the recap of
  the Grants schedule. Each lead of fact 11 in a text book is settled on its page: a layout the
  grammar reads, or an acknowledgment. No check reads a percent. Probe 17 ran the kit's
  `Ratio`, increase over current estimate, on the 853 tables. Every result misses in 46 of
  them, which blocks (FY2009 page 66 prints `n/a` on all 32 rows), and 63 results fail, 53 of
  them over a negative estimate. So both percent columns publish as `unchecked`, as design
  section 17.3 has it, and a note of the dataset says so.
- Files: `core/tables/bib_fund_summary.py`, `bib_revenue_schedule.py`, `bib_common.py`,
  `catalog.py`, `data/catalog.toml`, `core/registry/`, `data/registry/`, `data/rows/`,
  `data/records/bib/` and `data/acks/bib_fund_statements/` of the text books, word fixtures,
  `tests/test_bib_fund_summary.py`, `tests/test_bib_revenue_schedule.py`,
  `tests/test_bib_statement_names.py`, the tests that pin the catalog's tables and datasets,
  `docs/evidence/` (`resolved/`, `labeled/`, `step-11/`, the dossier and `quirks.tsv` from
  BIB-Q68), `docs/design.md`, `docs/deviations/step-11.md`, `docs/plan-notes.md`,
  `docs/progress.md`.

**S11-C, `step-11/c-scans`. The five scans.** Builds on S11-B. Owns C2, C3 and P8, and P1 to P4
and P7 for the scans. It alone waits for the owner's answer under "Needs his go".
- **The page records.** A `[[table_pages]]` record takes two optional fields, checked as
  `other_turns` is. `pages` lists the pages of a table that prints on more than one run,
  ascending from `first` to `last`. `render` is `pymupdf` for a page whose saved response is
  imported, and `ocr_pages` gives such a page a second config, `OCR_CONFIG` with
  `;render=pymupdf`. The Textract adapter refuses any config but `OCR_CONFIG`, so no run pays
  for such a page. The other choice was a record for each run: about 150 records, and a loader
  and a `declared_run` that take several of one table. The five history records are not
  edited. `test_the_history_pages_keep_their_keys` pins their 39 envelope keys in CI, and
  `test_the_scans_declare_73_and_194_pages` holds the new counts by book.
- **The import.** `datadesk ocr --saved <folder>` writes the envelope of each declared
  `pymupdf` page from the old repo's cache and calls no service (call 1). It reads only
  `<folder>/*/<sha>/<config>/page_NNN.json`, with the indexed file's sha and the config folder
  of fact 4, and never the loose `page_NNN.json` files, which name no source. A page with no
  such file, or with two, stops it. It needs the four `DATADESK_R2_*` variables of
  `/Users/nhand/DataProjects/phillyledger/.env`. A test that skips in CI holds the saved words
  of the 39 history pages to the counts of fact 4.
- **The dash rule**, once the owner has said yes to the words under "Needs his go": a column
  may list the words that OCR gives a dash, and a dash word under the floor stays a dash in such
  a column. The list is `:`, `;` and `I`, a tuple and no flag (hard rule 5), it holds only for a
  cell with no other word, and no other table sets it. `docs/evidence/step-11/scan_dashes.tsv`
  has a row for each cell so read, with its page, its column, what OCR read and what its ink
  shows. `test_every_scan_dash_is_a_dash_on_the_page` rebuilds the file from the held books,
  skips in CI, and fails on a cell whose ink is no dash or which the file lacks. Both tables take
  the catalog's pinned floor. Design sections 3 and 8.3 and the shape test change with it.
- **Such a dash proves no faint number** (P8). `unpinned_cells` of `core/checks/run.py` leaves
  a passing check that reads one out of its `exact` list, as it leaves out one that reads an
  unsettled cell, and `_unsure` holds each such dash, so no panel grade and no correction leans
  on one. The test: lines 9 to 11 of FY2011 page 70 print `--` under the increase at 88.25,
  80.40 and 87.53, and line 12 prints `0` at 45.35. Their sum passes and pins nothing, so
  without the row difference of line 12 the `0` is an `unpinned_value`. With it the `0` is
  pinned, since the budget and the estimate of line 12 are over the floor.
- **The scan pages parse.** `grammar_for` gives each schedule page of a scan `SCAN_GRAMMAR`. A
  line of the page number is furniture, as BIB-Q63 has it for the history. The two
  acknowledgments of fact 9, and each lead of fact 11 in a scan.
- **One panel batch, 9, for both tables.** It is drawn once, from the cells that both parsers
  give, before any read: by the probe at most 34 numbers and 2 percents under the floor, 18
  cells with no word and 5 read as `O`. A cell with no word takes a record with an empty `seen`
  and its box (`unread_places`). OCR's read of each percent is a candidate, `-100.0%` on FY2011
  page 59 and `0.0%` on FY2014 page 51, so the rule publishes both as uncertain, as it did 95
  growths in step 10. A cell stays blank only where the rule finds no candidate. The seven cells
  with no word that all six reads give as `--` count as that dash (decision 72). The pins of
  `packages/datadesk/tests/core/test_panel_sums.py` and `test_panel_reads.py` take batch 9,
  and batches 1 to 8 keep their lists.
- Files: `core/records.py`, `shell/loaders/records.py`, `core/ocr.py`, `shell/` for the
  command, `checkedtables` (`columns.py`, `lex.py`, `records.py` and their tests),
  `core/checks/run.py`, `core/panel/`, both parsers, `data/records/bib/` and
  `data/acks/bib_fund_statements/` of the scans, word fixtures,
  `tests/test_bib_statement_scans.py`, `tests/test_bib_history_scans.py`, the tests of S11-B,
  the two pin tests of the panel, `docs/evidence/` (`panel/`, `resolved/`, `labeled/`,
  `step-11/`), `docs/design.md`, `docs/deviations/step-11.md`, `docs/progress.md`, `CLAUDE.md`
  (the new command).

**S11-D, `step-11/d-cross`. The checks between the tables, and the release.** Builds on S11-C.
Owns C1 and P6.
- `bib_cross.cross_checks(tables: Sequence[Table]) -> CheckSet`, the type of
  `TableEntry.cross_checks`, which both entries name. It returns no findings, so design section
  5.4 changes and `cross_checks_for` does not. The kit already blocks what the design's two
  findings held. A schedule with no summary, no line or no total is `check_not_evaluated`
  (probe 13). Two schedules of one fund and category parse as one table, whose pages and
  printed numbers `pages.tsv` lists. The residual is the summary's line less the schedule's
  total, and All Funds' line less the funds. `MEASURES` gains `increase` (call 4).
  `ALL_FUNDS_SPLITS` goes, since it adds both advances lines of All Funds against one key. In
  its place a pair of keys says that a fund with one advances line gives it to All Funds'
  second, which makes the two comparisons of fact 12. A test pins both budgets, 13,360 and
  1,074,000. No total of a schedule to FY2018 prints a dash, so call 2 leaves no comparison
  without a value (probe 20).
- **A blank fund in a sparse column.** `_cells_equal` of `checkedtables/checks/engine.py`
  leaves a blank cell of a sparse column out of the parts of a `CellsEqual`, as a `ColumnSum`
  does, and no other relation changes. Today such a check is `MISSING_OPERAND` and BLOCK
  `check_all_missing` (probe 13), and 247 comparisons of FY2016 to FY2027 read such a cell
  (probe 19). Tests in `test_check_engine.py`: FY2018's Other Sources, which the General Fund
  leaves blank (page 21) and All Funds prints as 119,556 (page 70), passes on the other funds,
  and an `Unreadable` operand still misses. Design section 8.2, item 3.
- The 26 acknowledgments. The panel rule then runs once more, since a cross check that reads a
  panel cell can change its grade. A record that changes is rewritten here and listed in the
  pull request.
- `docs/evidence/step-11/release-diff.md`: the added rows for each edition, from the dry run.
  The root publishes that diff.
- Files: `core/tables/bib_cross.py`, `catalog.py`, `checkedtables/checks/engine.py` and its
  test, `data/acks/bib_fund_statements/`, `data/records/bib/`, `tests/test_bib_cross.py`, the
  two pin tests of the panel, `docs/evidence/` (`step-11/`, `panel/`), `docs/design.md`,
  `docs/deviations/step-11.md`, `docs/progress.md`, `docs/followups.md`.

## Risks

- **The scans wait for one yes.** Without the rule of "Needs his go" 4,250 cells of the five scans
  are unreadable, and the panel does not read a `--` (clause 1 of section 16.6 leaves out a word
  of two glyphs and no digit). S11-B needs no answer. S11-C needs it, and S11-D and the release
  build on S11-C. If he says no, the five scans' editions stay held, and the plan comes back to
  him with C2.
- **A number that OCR read as a dash.** In the fund summary an exact sum reads every money
  cell, and fact 9 found none. In a scan's schedule a dash is no value, so a sum that reads one
  misses an operand and cannot fail (BIB-Q50). The ink of those 257 cells is their proof (fact 8).
- **The saved responses are another render.** Fact 4 measures the difference on 39 pages, not
  on the 267. The sums of fact 9 passing on the scans is the evidence for those.
- **The probe is not the parser.** Its lanes come from the column numbers and its labels from a
  rough join. The counts of facts 7, 11 and 15 and of the last section are its counts, and the
  build's are the ones that hold. A difference is no finding by itself. `cross_failures.tsv` is
  the exception: a 27th failure, a missing one or another residual is a finding.
- **The earlier panel batches.** Tests draw batches 1 to 8 again from today's records, and
  `without_later_additions` leaves out whole files. The five scans were archived before batch
  1, so their new cells need another way out of the earlier lists. No probe ran this.
- **A cross check over a cell that stays blank.** One `CellsEqual` gives one result, so an
  operand that no reader read makes it `check_all_missing`, which blocks. 11 comparisons of
  FY2011 to FY2013 read a cell of no word (probe 19), which the panel must settle.
- **Line keys across the line sets** (BIB-Q38, Q39, Q41). 317 cells of fact 15 change label.
  P3 fails on a key that joins the wrong lines.
- **FY2021 and four pages of FY2022 print no bold.** P5 holds the scan grammar to the bold
  evidence, so those pages do not rest on a guess.
- **Memory.** One heavy run at a time, through the lock. The gates may run in six shards.

## Needs his go

One thing, which stopped only S11-C and what builds on it. He answered it on December 31, 2026:
"Yes, add the dash exception" (decision 71).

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
- If he overturns call 1, the pages go to Textract and their records leave `render` out:
  `uv run --env-file /Users/nhand/DataProjects/phillyledger/.env datadesk ocr --spend` for
  exactly 267 pages, about 4 dollars at step 9's rate of 17 cents for 11 pages. It needs the
  three `DATADESK_TEXTRACT_*` variables too, and his go that names that command and that count,
  which one run uses up (stop 1). The pages' own words will not do because they have none (fact
  3). The root runs it only when the command without `--spend` lists 267.
- Model reads go through `codex exec` and `claude -p`, which his subscriptions cover.

## Calls the owner may overturn

1. **The scans' words come from the old repo's paid responses.** Same files, same call, and
   the difference of fact 4. New calls would cost about 4 dollars and read the same pages
   again.
2. **A dash is zero in the fund summary, and in the schedules from FY2019.** Fact 9 is the
   proof for the summary: FY2009 page 19 prints `0` in All Funds where each fund prints `--`,
   and 17,005 sums agree. It is no value in the schedules to FY2018 (fact 10, BIB-Q50). The
   old release published each dash with no value. The other choice is no value everywhere,
   which leaves most sums of the small funds and all 19 cross cells of All Funds unchecked.
3. **The release shows what OCR read** in `printed` for each such dash, and one note for each
   table counts them. How they are read is not a call but the question above.
4. **The increase is a cross-checked measure.** The count of the check is 26 only with it.
5. **A blank cell of FY2016 on is published blank**, with no note for each of the 449.
6. **A schedule is keyed by its title**, and its printed number is kept as text.
7. **The 16 proposed books stay out.** No clause needs one.
8. **One dataset, `bib_fund_statements`, holds both tables.** The dossier calls the pages the
   fund statements. `bib_operating_budget`, after the pages' title, was the other name. Two
   datasets were the first plan, and no gate checks across two.
9. **A pinned inventory stands in for `ExpectedTables`** (design section 18.3). `pages.tsv` and
   P7 find a lost schedule, a merged one and a page under the wrong fund in the 19 books, and
   fail on a new book until its pages are listed. `ExpectedTables` would stop that book in its
   gate too, and needs a record type, a loader and a gate rule that no code has. It waits for
   step 12, the first open family, with a line in `docs/plan-notes.md`.

## What the release changes

The release adds one dataset, `bib_fund_statements`, from the 19 adopted books: a row for each
cell of its two tables. By the probe that is 103,092 rows, 52,224 of the fund summary and 50,868
of the schedules. By edition, FY2009 to FY2027: 5,682, 5,676, 5,652, 5,706, 5,598, 5,334, 5,430,
5,436, 5,124, 5,142, 4,968, 5,196, 5,178, 5,160, 5,364, 5,538, 5,586, 5,580, 5,742.
`docs/evidence/step-11/release-diff.md` of S11-D gives the build's counts, and the root
publishes only that diff.

It changes and removes no row of the twelve datasets of release `2026.12.31.2`. S11-C and S11-D
change kit code that they run through, so the root also compares the label, period, proof and
reading columns of each of their planned rows with the release and finds no change. The
differences from the old release `2026.08.02` are listed in `docs/evidence/resolved/`, by cause.

## Codex review

Codex reviewed the plan at `f616b15a` (`.codex-review/step-11-plan-f616b15a.md`). The root
reran each of its 17 findings, and all hold. Each is settled where its line says.

1. The opening and C1: one dataset, so the cross checks run in the edition's gate (probe 13).
2. S11-D: `_cells_equal` drops a blank part of a sparse column, and no other relation changes.
3. S11-B: no percent check, since no form passes on every table (probe 17).
4. S11-C: `pages` and `render` on a page record. The catalog holds both tables from S11-B.
5. S11-C: one batch 9 over both tables, with its pin tests. S11-D runs the rule once more.
6. S11-C and P8: `unpinned_cells` and `_unsure`, with the test of FY2011 page 70.
7. S11-C: the rule publishes both percents as uncertain.
8. P2 and fact 16: the old `value` against the new, both ways, each cause with its count.
9. Fact 12 and S11-D: two comparisons, each with its own operands.
10. `docs/evidence/step-11/cross_failures.tsv` holds the 26 tuples, from probe 14.
11. P7 and call 9: a pinned inventory, and not `ExpectedTables`.
12. Facts 7 and 8 and the last section: recounted without the footer (probe 16). C2 holds the
    fixture of FY2011 page 27.
13. S11-B: `grammar_for(page: Page)`. C2 and P5 assert the grammar that each page takes.
14. S11-B and P3: `resolve_fund` as the design gives it, and whole row identities.
15. S11-C and "Needs his go": the environment file, the responses under the file's sha alone,
    and the go that a paid run needs.
16. Fact 7 and S11-B: both spellings, kept as printed, with a test of a row that prints both.
17. S11-B: the new quirks start at BIB-Q68.

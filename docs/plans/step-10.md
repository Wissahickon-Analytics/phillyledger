# Step 10: the five tax families

Piece 7 of `docs/queue.md`, on the full track, under the standing go and the lighter review rule
of December 29, 2026. The step's check, as design section 15 words it: "BIRT canonical years
equal the old split. Sales FY2019 comes from FY2020's prior column. RTT property totals equal
location totals."

The plan was written on `main` at `3df19b1`, with release `2026.12.31` live (484,216 rows, seven
datasets). It was revised once, on December 30, 2026, for Codex's review and for the City's
files, which the root saved that day. The last section answers each finding. Every number below
was measured unless the sentence says guess. The probes read the old repo's 192 copies with this
repo's `PdfPlumberReader` and a throwaway cut that no pull request keeps. Their scripts and
prints are in `.cache/step-10/probe/`, outside git.

**One piece, one release.** The five tables share the archive layer, the two new policies and
the kit fixes. A second piece would add a dry run, a release and a digest, and would get three
small private datasets out a few days sooner. That is work for no reader, so the step is one
stack.

## What the look found

1. **Nothing is archived.** The index holds 392 lines and none of the 192 held files' shas. The
   old repo holds 6 BIRT, 14 sales, 4 residency, 60 realty transfer and 108 wage by industry
   PDFs, 21,994,935 bytes.
2. **The City's files are saved, and they are the held ones.** The City's 29 listing pages name
   185 reports: 108 wage by industry, 60 realty transfer, 4 residency, 6 BIRT and 7 sales.
   Every title names its period. The pages and the 182 files they link are saved in
   `phillyledger-held`. 180 of the files are byte for byte the old repo's copies, so the probes
   read the City's current files. The other two are the sales bundles of FY2006 to FY2009 and
   FY2010 to FY2014, which the old repo holds as nine cut pages with the same words (probe 14).
   Three wage addresses serve two reports each: December 2023, March 2026 and June 2026 now sit
   at the addresses of December 2022, March 2024 and June 2024 (WAGE-Q10, Q11). Only the old
   repo holds those three. Its copies of December 2022 and March 2024 hash to the digests of
   the Wayback captures that their sidecars name. Its copy of June 2024 has no sidecar.
3. **One scan.** Every file has a text layer but the wage report of December 2023: 2 pages, 0
   words on each (WAGE-Q15). The old release read its 972 cells with Textract.
4. **The old release holds all five.** `2026.08.02`, under the manifest sha that the baseline
   tests pin, holds 185,288 cells of 192 editions: BIRT 7,140, sales 1,884, residency 5,988,
   realty transfer 24,476 and wage by industry 145,800. It holds the FAMIS row of wage and
   sales, and no FAMIS zone and no top transactions page of realty transfer.
5. **BIRT.** 6 editions, 27 pages, one page for two tax years, newest first, and one year alone
   on the last page of 3 editions. Every page prints the same 35 labels, with 4 numbers for each
   year (probe 13). The year comes from the `Period: 12/31/YYYY` line, since the Tax Year
   caption is wrong on 2 pages (BSALES-Q18). Clause 1 holds on the held files: by upload stamp,
   the newest edition that prints a year gives 2004 to 2007 from 2004-2017, 2008 from 2008-2018,
   2009 to 2017 from 2009-2019 and 2018 to 2023 from 2018-2023. That is the old split
   (`config/semantics.yml`, `canonical_value_years`). The stamps and the coverage ends are in
   one order.
6. **Sales.** 14 pages, one fiscal year each, FY2006 to FY2018 and FY2020. Three value columns
   through FY2016 and eleven from FY2017 (BSALES-Q35). Three printed row orders: the rentals
   move above Total Retail in FY2017, not in FY2020 as BSALES-Q28 and Q29 say. FY2020 adds two
   rows. Clause 2 holds: FY2019 prints only in FY2020's prior column, on 31 lines. Of the
   prior-year cells with a report of their own, 213 equal it and 19 differ, all in FY2020's
   restated FY2017 and FY2018 columns (BSALES-Q30). The percent, the `$` and the amount are
   separate words, so no fused cell needs a split (BSALES-Q36).
7. **Residency.** 4 editions, 7 pages of 53 lines: summary and detail for 2020 (10 and 16
   columns), for 2021 and 2022 (17 and 18), and a summary alone for 2023 (WAGE-Q52, Q54). By
   upload stamp the newest edition that prints a table gives the summary 2019 from 2021, 2020
   from 2022 and 2021 to 2023 from 2023, and the detail 2019 from 2021 and 2020 to 2022 from
   2022. That is the old rule. So the policy reads coverage for each table, not for each file.
   For each pair of years the summary prints four changes: in nonresident dollars, in the
   nonresident share, in resident dollars and in the resident share. The two dollar changes add
   to the change in the combined total, exactly or off by 1, on 315 of 371 lines. The other 56
   are three total lines that read the totals of fact 14, and all 53 lines of one column: the
   2021 edition's nonresident change of 2020 less 2019, which is no sum or difference of the
   dollars on its pages. Construction prints 1,758,136 there and (4,743,295) in the 2020
   edition (probe 12). Each share change is the difference of its two shares, within 0.1, on
   all 371. The first accounts total of the 2022 detail is blank, and its 22 lines add to
   62,416.
8. **Realty transfer.** 60 editions, 160 pages. 126 pages hold a property zone above a location
   zone, in six forms: 47 quarter, 28 monthly grid, 25 fiscal year to date, 13 monthly
   comparison, 7 calendar year and 6 fiscal year. A file holds one to four forms, each once.
   Every form has 8 value columns but the monthly comparison, which has 14. Clause 3 holds:
   `Total RTT records` of the two zones prints the same in all 1,086 pairs: 863 numbers, 222
   percents and one dash. In the 28 editions with a grid, its quarter total prints again as the
   current pair of the quarterly comparison, in 1,176 cells that all agree (probe 9). Outside
   the voided line the tables print 157 dashes, on 46 pages of 39 files, and a sum or a
   difference of the page gives each of them zero. The voided line prints 1,278 (probe 11). 34
   pages list top transactions (RTT-Q14).
9. **Wage by industry.** 108 editions: 87 monthly reports from January 2014 to March 2021, June
   2021, and 20 quarterly ones to June 2026. The 107 with a text layer hold 298 tables: 88 of a
   month, 97 fiscal year to date, 81 calendar year to date and 32 of a quarter. Every table has
   nine value columns and 54 rows. 93 chart pages hold no table (WAGE-Q22).
10. **Each prior-year column against the report of a year before.** Realty transfer: 2,305 cells
    equal and 221 differ, 163 of them in the five reports from September 2024, after the
    class split (RTT-Q36). Wage by industry, one year back: 1,213 equal and 11,779 differ,
    9,713 of those by under one percent (WAGE-Q47). So a prior-year value proves a key only
    where a family does not restate.
11. **Lines that change their label.** `Residential Wards` becomes `Single/Multi-family Homes`
    in 2020: the prior pair of March 2020, 27,403 and 122,876,249, is the current pair of March
    2019. `Void accounts` becomes `Voided transactions`, and the two pages of one report can
    print one each. The wage total is named TIPS, then PRISM/TIPS, then PRISM. Typos print in
    single editions (`Metal Manaufacturing`, `DNovors`, `Centery City`, `Other Neighborhds`,
    `mixed used`). `Mixed Use` prints under two sections of one zone (RTT-Q32).
12. **A `$` is a word of its own** on 4,238 value lines: 3,466 of realty transfer, 376 of sales,
    371 of residency and 25 of wage. BIRT prints none. So F015 stands before four tables.
13. **`n/a` in lower case** prints in 271 realty transfer cells, all in percent columns. A line
    that ends in one is no value line to the kit, so the row is lost.
14. **The sums and what fails them.** A sum off by 1 to 5 dollars is rounding and takes a bound.
    The rest is 47 cells. 38 are on the pages and sums of the 14 old records, whose residual
    lists may name fewer, and 9 are new.

    | Family | Sum | Cells | Where |
    | --- | --- | --- | --- |
    | Residency | Total is its top-level rows | 12, old | 2020 combined +112,762 on 6 pages, 2019 combined -448 on 4, accounts -11,545 and -11,451 on the 2020 detail |
    | BIRT | Total is its 20 sectors | 2, old | accounts of 2017, 32,956 against 34,487, on page 1 of 2004-2017. Total of 2018, +7,336, on page 3 of 2018-2023 (BSALES-Q41, Q42) |
    | BIRT | net income and gross receipts make Total | 5, new | the Total row of 2018 on that page, +7,336. Real Estate and the Total row of 2016, +42,413, on page 2 of 2008-2018 and of 2009-2019 |
    | Realty transfer | the location total is its two areas and Unclassified | 22, old | page 1 of December 2021, March and September and December 2022, March 2023. Seven are counts off by 1 or 2 (RTT-Q27, Q28, Q30) |
    | Realty transfer | a difference is current less prior, and a section total is its rows | 2, old | General Commercial on page 2 of March 2025 prints its current tax, 9,383,277, as the difference |
    | Wage by industry | an industry is its sub-industries | 4, new | Health and Education of March 2022, 15,976,557 and 10,242,533, equal and opposite (WAGE-Q46) |
    | Sales | Subtotal, Total Retail, the City total, the change | 0 | 47 of 155 are off by 1 or 2 dollars |
15. **Not read.** The scan's own words.

## The check, clause by clause

| # | Clause | Pull request | Test that proves it |
| --- | --- | --- | --- |
| C1 | BIRT canonical years equal the old split | S10-C | `test_birt_canonical_years_equal_the_old_split` in `tests/test_tax_vintages.py`: over the planned rows of the six indexed editions, the canonical stated rows are exactly 2,800, which is 35 lines by 4 measures by 20 tax years, each of the edition that fact 5 names for its year. So 2018-2021 and 2018-2022 hold none. `test_newest_covering_marks_the_newest_upload_that_prints_the_year` in the same file runs in CI, on rows built by hand where the later upload has the earlier coverage end |
| C2 | Sales FY2019 comes from FY2020's prior column | S10-C | `test_sales_fy2019_is_canonical_from_the_prior_column_of_fy2020` in `tests/test_tax_vintages.py`: the canonical stated rows of FY2019 are exactly the 31 lines of the `FY 19 Tax` column of the FY2020 page, the FAMIS memo row among them, and those of FY2017 and FY2018 are the lines of their own reports. `test_every_derived_row_is_canonical_and_dated_by_its_operand`: each growth and difference row of every edition is canonical and dated by its `dated_by` operand, a change at its later year (section 6.4, decision 28). `test_current_column_prefers_the_report_of_the_period`, on rows built by hand |
| C3 | RTT property totals equal location totals | S10-D | `test_the_two_zone_totals_print_the_same_in_every_column` in `tests/test_held_reports.py` (reads the bucket, skips in CI, the owner of the pull request records the run): `rtt.cross_checks` declares one exact tie for each printed column of each form, the percents too. Over the indexed editions the ties are those of `docs/evidence/step-10/rtt-pages.tsv`, which lists each page with its form, its zones and its columns from the page and not from a parse: 1,086 pairs on 126 pages. Each is a PASS with no acknowledgment. In `tests/test_rtt.py`, on fixtures, a changed location total, a changed percent, a page with one zone and a zone with no total row each stop the gate |
| C4 | From step 6 of section 15: `VintagePolicy` gains `NEWEST_COVERING` and `CURRENT_COLUMN` with the datasets that use them | S10-C | `test_closed_lists_are_pinned` in `packages/checkedtables/tests/test_library_shape.py` with three members, and `test_each_tax_dataset_names_its_policy` in `tests/test_catalog_data.py`: BIRT and residency name `newest_covering` and sales `current_column`, and S10-D and S10-E add realty transfer and wage by industry to it. Design sections 2.2, 3.2 and 6.4 change in the same pull request (hard rule 6) |
| P1 | From the head of section 15: every cell is compared with the pinned old release, and every difference is resolved on the page | S10-C, S10-D, S10-E | `test_every_cell_of_the_table_matches_the_old_release` and `test_the_baseline_is_the_pinned_old_release` in `tests/test_tax_names.py`, each table in its own layer |
| P2 | From the head of section 15: the whole corpus passes before the release | S10-E | `test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py`: every edition of the five new datasets passes its gate, and the only gates held are the three that `docs/progress.md` names |
| N1 | Step 9's lesson: a line keeps one row key through every layout | S10-C, S10-D, S10-E | `test_last_years_cells_meet_this_years_prior_columns` in `tests/test_held_reports.py`: `compare_editions` runs on the indexed editions of each family and pairs each prior-period cell with the earlier report's cell of the same row key. The test pins the counts of equal and differing pairs for each family, and the Wholesale pair of FY2018, 25,816,922 in its own report and 25,816,577 in FY2020's, is among the warnings. A prior-period row that meets no earlier cell is a line of `docs/evidence/step-10/new-lines.tsv` with its page |
| N2 | F015: a `$` between two amounts ends no run of value words | S10-C | `test_a_dollar_word_between_amounts_keeps_the_run` in `packages/checkedtables/tests/test_lines.py`, and each sales and residency fixture page cuts its printed count of columns |
| N3 | F019: the Center City heading seeds no lane | S10-D | `test_the_zip_heading_of_march_2013_is_a_heading` in `tests/test_rtt.py`: page 1 cuts 8 lanes |
| N4 | F030: `Other Services` is the child inside Professional Services and the sector outside | S10-C | `test_a_row_bound_to_its_block_matches_only_there` in `packages/checkedtables/tests/test_rows.py`, and a BIRT fixture page whose two `Other Services` lines take the two keys, with no `ambiguous_row` |
| N5 | `docs/plan-notes.md`: a lower-case `n/a` | S10-D | `test_a_lower_case_n_a_is_not_applicable` in `packages/checkedtables/tests/test_lex.py`, and `test_the_unclassified_row_of_august_2020_keeps_its_cells` in `tests/test_rtt.py` |
| N6 | `docs/plan-notes.md`, RTT-Q22: two percents in one cell | S10-D | `test_the_two_percents_of_august_2020_bind_two_columns` in `tests/test_rtt.py`, on page 2. No held line fuses two |
| N7 | Section 8.3: a labeled page for each layout, beside the baseline | S10-C, S10-D, S10-E | `test_each_fixture_page_cuts_the_cells_of_its_labeled_file` in each family's test file, against `docs/evidence/labeled/<dataset>.tsv`: one line for each printed row of a fixture page, with its label, the period of each column group and each value under its caption, written from the page. The pages: BIRT of two years and of one. Sales of FY2016, FY2017 and FY2020. The four residency layouts, with the 2021 summary and the 2022 detail. One page of each realty transfer form, August 2020 and September 2024. One wage table of each window, and the scan |

A test file is in the repo's `tests/` folder unless its path says otherwise.

## Pull requests

One GitHub stack, `step-10`, built with `gh stack`. Each layer builds on the one below. The
three small annual tables share a layer, since the two policies and two of the kit fixes are
theirs. Realty transfer and wage by industry are each a diff of their own size.

**Acknowledgments, in S10-C, S10-D and S10-E.** `datadesk acks migrate` moves none of the 14 old
records. Its loader refuses their tax ids, and mending it is shared code that no clause asks
for. Each acknowledgment is written from the failure of the new check (`ExpectedFailure.of`,
`render_acks`), once both reads of `gpt-6.3-astra` confirm the total and each operand on the
page. Where it misreads one, decision 62 decides, and the reason names the operand.
`docs/evidence/step-10/acks.tsv` lists each old record beside the failure that has its residual.
Each layer reconciles the counts of fact 14 with its failures. The gate already stops an unused
record, a changed operand and two records on one failure. Section 8.4 and
`docs/deviations/step-10.md` record that the tool is not used.

**S10-A, `step-10/a-plan`.** This file.

**S10-B, `step-10/b-archive`. The five series in the archive.** Builds on S10-A.
- Five `[[source]]` entries of shape `phila_documents`, with a title rule for each.
  `wage_industry` and `rtt` name their 13 listing pages each outright, since two slugs are odd
  (RTT-Q01) and realty transfer has no page of 2026 yet. So no address is computed and no
  missing page is asked for. The title alone gives the period, since every title names it and
  several file names are wrong.
- The edition of a wage or realty transfer report is the month it runs through. The edition of
  a BIRT, sales or residency file is its newest year, which page 1 prints, so `confirm_period`
  reads page 1 as today, with a reader for each series (BSALES-Q11, Q17, WAGE-Q14, Q50). The
  older years are no part of the key, and S10-C holds each page to them. The upload stamp is
  `listed_at` (BSALES-Q03, Q10).
- The reused addresses of fact 2. A `[[source.mistitled]]` record gives each of the three the
  edition its file prints. December 2022 and March 2024 are `[[source.capture]]` records, and a
  capture takes the period form of its series, where `Capture.edition` gives a quarter today.
  June 2024 is a `[[source.held]]` record, new here: the period, the copy's sha256, the City's
  title and stamp, and a reason that claims no more than is known. Page 1 prints July to June
  of FY2024, the file was made on February 10, 2025, and the City lists the report as released
  the next day. Its index line says `manual` and holds no address. `url_reused` stays with
  step 13 (section 6.3).
- The bytes. `/Users/nhand/DataProjects/phillyledger-held/` holds the 29 pages and the 182
  files in `wage-industry-city`, `rtt-city`, `wage-residency-city`, `birt-sector-city` and
  `sales-sector-city`, each with its `responses.tsv`. A reused address is saved under its newer
  period. The three reports of the old addresses are copied into `wage-industry-city` from the
  old repo, `data/phila/collections/wage-tax-industry/2022_12.pdf`, `2024_03.pdf` and
  `2024_06.pdf`, which is read and not changed (hard rule 1). Each capture gets a line of
  `responses.tsv`, and the held record finds its copy by sha256. Nothing comes from the
  Wayback Machine.
- The scan. `data/records/wage_industry/` gets an OCR `[[word_source]]` of the whole December
  2023 file, bound to its sha, so the fetch indexes it with no printed period (`core/fetch.py`,
  rule 6).
- `datadesk fetch <source> --saved <folder>` for each, the index lines, and
  `docs/evidence/step-10/inventory.tsv`: each file with its sha and where its bytes came from.
- Tests: `test_each_tax_series_is_indexed_once_for_each_listed_file` in
  `tests/test_archive_inventory.py`, 185 lines. All 185 titles in
  `packages/datadesk/tests/core/test_titles.py`. In `test_listings.py`, on saved pages: an
  address on two pages gives one edition, and a link that names no report is skipped. In
  `test_fetch.py`: the scan is refused without its record and indexed with it, and held bytes
  of another sha are refused.
- Files: `data/catalog.toml`, `data/index.jsonl`, `data/records/`, `core/listings/`,
  `core/catalog.py`, `core/periods.py`, `core/fetch.py`, `core/watch.py`, `shell/run_fetch.py`,
  `shell/adapters/`, `shell/loaders/`, their tests, `docs/evidence/step-10/`, `docs/design.md`,
  `docs/deviations/step-10.md`, `docs/progress.md`, `CLAUDE.md`.

**S10-C, `step-10/c-years`. The two policies, and the tables of whole years.** Builds on S10-B.
- `core/vintage.py`: the two members and their rule, which this layer writes into section 6.4.
  A policy marks stated rows for one `series_id`, window and period at a time, never row by
  row. `NEWEST_COVERING` marks the rows of the newest edition by `listed_at` that prints that
  table and year. `CURRENT_COLUMN` marks the rows of the table whose own column is the
  period, and where none is, the newest edition's that prints it. Every derived row stays
  canonical. `select_canonical` takes each edition's `listed_at`. `test_load_catalog.py` needs
  another name that is no member.
- `TableEntry` gains two fields, None for every released table. `printed_on` gives the pages
  of a file whose titles name the table. `_blocks` of `core/checks/run.py` then calls an empty
  parse `no_table` only where it is None or names a page, and a named page that no parsed
  table holds is `no_table` too. `plan_parse` stays as it is. `series_id` names a table's lines
  across editions: the name without the year for BIRT and sales, `rtt` with the zone for realty
  transfer, and else the table id. `_same_subjects` of `core/checks/series.py` and the two
  policies group by it, and each cell keeps its own table id.
- Kit: `lines.py` reads a `$` between amounts as part of the run (F015), and a `RowDef` may be
  bound to its block (F030, BSALES-Q26). Each is changed with its test and the design.
- `core/tables/birt.py`, `sales.py` and `wage_residency.py`, with their rows in `data/rows/`,
  their measures and the `[[dataset]]` entries. BIRT: one table for each page, the instance its
  leading tax year, a second half that the last page may lack, both years from the `Period`
  line (BSALES-Q17, Q23). Sales: one table for each page, the instance its fiscal year, eras
  `three` and `eleven`, the FAMIS row a memo and its percent withheld (BSALES-Q31, Q32), the
  count in no sum (BSALES-Q33, Q38). The pages of a BIRT or sales file must print each year of
  its title once, and a missing, repeated or other year is a BLOCK finding of the parse.
- Residency: tables `wage_residency_summary` and `wage_residency_detail`, each with eras
  `first` and `rolling`. The 2023 file is a `rolling` summary with no detail page, so
  `summary_only` leaves section 6.1. A label sits on the line above its values. The changes
  mean what fact 7 reads from the page, each dated by its later year. A share change is the
  difference of its two shares. A dollar change of the summary is the nonresident or resident
  part of the change in the combined total, since the summary prints no dollars by residency.
  It is a `Derived` difference of the two combined columns with the residency in its `dims`,
  which section 2.2 then allows on a difference, and no sum reads it (call 12). In the 2020
  detail it is a difference of the detail's own dollars. The blank total of the 2022 detail
  stays blank, with a `BLANK_CELL` note. The `MISSING_TOTAL` of its sum is acknowledged as
  `source_typo`, the kind for a printed cell left blank, apart from the record of the combined
  total on that row.
- The acknowledgments of the 12, 2 and 5 cells of fact 14, the baselines of the three tables
  from the old release, and `docs/evidence/resolved/`.
- Tests beside the clauses: in `packages/datadesk/tests/core/test_check_run.py`, the 2023
  edition passes with its summary alone, and the 2022 edition blocks when its detail page
  gives no table. In `tests/test_tax_vintages.py`, the 2022 edition gives the canonical detail
  of 2020 to 2022. `test_the_total_row_of_the_2022_detail_binds_its_17_values`. The catalog
  test pins the new names and eras, and its scopes give a table an instance.
- Files: `packages/datadesk/src/datadesk/core/vintage.py`, `core/tables/`, `core/checks/`,
  `core/release/`, `core/rowschemas.py`, `core/vocab.py`, `core/measures.py`,
  `core/periods.py`, `shell/run_release.py`, `data/rows/`, `data/records/`, `data/acks/`,
  `data/catalog.toml`, `packages/checkedtables/src/checkedtables/lines.py`, `rows.py`,
  `grammar.py`, `tests/test_table_catalog.py`, the tests the table names,
  `packages/datadesk/tests/fixtures/words/`, `docs/evidence/`, `docs/design.md`,
  `docs/deviations/step-10.md`, `docs/progress.md`, `docs/followups.md`.

**S10-D, `step-10/d-rtt`. Realty transfer.** Builds on S10-C.
- `core/tables/rtt.py`: one table for each printed form, `rtt_monthly_grid`,
  `rtt_monthly_comparison`, `rtt_quarter`, `rtt_fytd`, `rtt_fiscal_year` and
  `rtt_calendar_year`, each with one era, the zone as its instance and `printed_on` from the
  page's title and captions. They are one dataset, `rtt`, as the four cash tables are one.
  `run_checks` refuses two check sets of one table name and scopes a sum by the name, and no
  file prints a form twice, so a name holds one era in a file (probe 10). Weighed: check sets
  for each era in the kit's engine, which every released dataset runs through. A page with a
  zone heading whose form the module cannot name is a BLOCK finding. `split_zones` at the
  property, location and FAMIS headings, rows keyed by section, class and line (RTT-Q19, Q20,
  Q32, Q33). The period of each table comes from its caption and must agree with the
  edition's (RTT-Q41).
- `rtt.cross_checks`: the tie of C3, and the repeated quarter. Where a file prints the grid,
  each line's quarter total there equals the current pair of `rtt_quarter`, exact and BLOCK,
  on every line but the voided one. A grid with no quarterly table stops at
  `check_not_evaluated` (probe 10). The grid's quarter total is `NotPublished`, so a quarter
  has one row and `MeasureSpec.repeats` stays a rule within one table (call 13).
- Kit: `n/a` in lower case joins the not applicable marks (N5).
- Records: a `PRINTED_PERIOD` note for each wrong caption of risk 7, the edition-bound label of
  January 2020 (RTT-Q23), the 24 acknowledged cells, and a `[[dash_rule]]` of zero for each
  file and table whose dashes a sum or a difference of the page proves (call 8). An equality
  of two dashes that keep no value gives no result and stops the gate (probe 10b), so the
  zero difference in the totals of October 2020 needs its rule.
- The baseline, the resolved differences, and the lines of `new-lines.tsv` for the classes of
  2020 and 2024.
- Tests beside the clauses: in `tests/test_rtt.py`, the two pages of March 2013 pass
  `check_all` with the cross checks, a changed quarter total fails the repeat, the voided line
  of August 2020 keeps no value, and the dash in the totals of October 2020 is zero. In
  `tests/test_held_reports.py`, each page is read as the form that `rtt-pages.tsv` gives it,
  and each dash that a rule names is read by a passing sum or difference.
- Files: as S10-C without `core/vintage.py`, and `packages/checkedtables/src/checkedtables/
  lex.py`. Sections 3.2, 6.1, 7.1, 8.1 and 13 of the design take the six tables.

**S10-E, `step-10/e-wage`. Wage by industry, its scan and the release.** Builds on S10-D.
- `core/tables/wage_industry.py`: `period_kind` from the title and the header, the instance a
  window, the FAMIS total a memo row, sub-industries as components of their industry
  (WAGE-Q19 to Q26, Q38 to Q40). `dedupe_overprint` moves from `collections_common.py` to
  `core/tables/common.py` and runs here too (risk 6).
- The scan. The table's catalog entry and the `[[table_pages]]` record of the two pages of
  December 2023 come first, beside S10-B's word source. `datadesk ocr` must then list those 2
  pages and no other, and the root runs `--spend` under his go. A `HEADER_MISPRINT` note for
  the header of its Table 2 (WAGE-Q31). No word confirmed its period at the fetch, so each of
  its tables must print the edition's period in its OCR words. A scanned cell that needs a
  reading takes the panel's rule. If that takes a new batch, this layer owns its pins in
  `tests/test_panel_reads.py` and `tests/test_panel_release.py` and the replay of the earlier
  batches.
- The 4 acknowledged cells, the baseline, the resolved differences, and
  `docs/evidence/step-10/release-diff.md`.
- Files: as S10-D, and `core/tables/collections_common.py`, `docs/queue.md`,
  `docs/plan-notes.md`.

## Risks

1. **The probe is not the cut.** The real cut may count a sum's parts otherwise. The pinned
   tables of the acknowledgment tests show each difference.
2. **The `$` fix runs under every released table.** `lines.py` is shared. The dry run must show
   no changed row, and the root compares the label, period, proof and reading columns.
3. **Labels that end in digits.** `(88-2)`, `76)` and the ZIP list read as values (F019,
   RTT-Q35). The body rule names headings, and class codes stay in the label.
4. **Restated priors in wage by industry.** `same_subject_agrees` would warn on about nine
   cells in ten (fact 10). S10-E counts the warnings and records the number. They block
   nothing.
5. **Titles of wage tables.** Table numbers change their meaning (WAGE-Q23). Nine of the 13
   Table 4 titles that name a quarter by number name the wrong one, and June 2015 prints
   `(Apr,Mar,June)`. The first quarter prints as `Quarter`, as year to date, or as both. So
   `period_kind` reads the words and the header's months, and a title it cannot read is a
   finding (WAGE-Q20, Q26, Q35).
6. **Doubled text.** Page 3 of January 2016 prints two rows twice in one place, `20885659`
   under `20,885,659` (WAGE-Q43). Step 9's dedupe drops those copies. The pieces `p` and `y` in
   the total's label are letters and stay, so that label is bound to its edition.
7. **Wrong captions in realty transfer.** The year to date of August, September and December
   2020 prints `July 2019` for July 2020, and December 2021 prints `2022` and `2021` for 2021
   and 2020. RTT-Q24 names August alone.
8. **Counts off by one.** Seven of the 22 location cells are counts off by 1 or 2. The counts
   take no rounding bound, so each is acknowledged and none is swallowed.
9. **Module sizes.** Section 12 gives the five modules 600 lines. `rtt.py` holds six tables
   and the classes of three eras, so it may pass 150. `docs/progress.md` says so if it does.
10. **Memory.** A `datadesk release` dry run holds 6 GB or more. One heavy run at a time, and
    the gates in shards.

## Needs his go

Nothing is open. On December 30, 2026 the owner answered the root's one question in these
words: "Yes, download them and scan the 2 pages". His go covers two things.

1. **The City's 182 files, with the 29 listing pages.** Done. They are in the five folders
   that S10-B names.
2. **One Textract run of exactly 2 pages**, pages 1 and 2 of the wage report of December 2023,
   about 3 cents, since the 11 pages of step 9 cost 17. Not run yet. `datadesk ocr` lists a
   scan's page only once the catalog holds a table of its series and a `[[table_pages]]` record
   names the page (`core/parse_plan.py`, `core/ocr.py`), so S10-B's head lists none. The run
   comes in S10-E, as soon as the command without `--spend` lists exactly those 2 pages. If it
   lists another count, the run stops and the root asks again. That one run, with its tries,
   uses the go up.

Any other file, page or run needs a new go. Nothing changes `../gov-budget-data`. A worktree
has no `.env`, so each command reads `/Users/nhand/DataProjects/phillyledger/.env`: the four
`DATADESK_R2_*` variables, `DATADESK_R2_RELEASE_BUCKET` for the release and the three
`DATADESK_TEXTRACT_*` for the spend. No value is printed or committed. `datadesk fetch --saved`
writes each file and the index to the archive bucket. Model reads go through `codex exec` and
`claude -p`, which his subscriptions cover. A call billed by use is spend and stops the run
(stop 1).

## Calls the owner may overturn

1. **The archive holds the City's current files, and three that it no longer serves.** The
   bytes of the three come from the old repo. December 2022 and March 2024 are indexed as
   their Wayback captures, on the word of its sidecars: each names a capture and its digest,
   and the copy hashes to it. June 2024 is indexed as `manual`, with no proof of its source.
   Weighed: leave June 2024 out, which drops an edition the old release holds. Weighed for
   all: the held copies as `manual`, which leaves 105 wage files with no URL and nine sales
   pages that are no publisher's file.
2. **A sales bundle is one edition, and each page a table of its fiscal year.** Weighed: an
   edition for each year, which section 6.3 rejects as `content_alias`.
3. **Canonical rows are picked for a table, window and period, not row by row.** So the two rows
   that only FY2020 prints for FY2017 and FY2018 publish and are not canonical. Weighed: row by
   row, which mixes two classifications in one year.
4. **`n/a` means not applicable**, as the old repo read it. Weighed: `Unreadable`, which blanks
   271 cells that print plainly.
5. **The FAMIS zone and the top transactions pages of realty transfer are not published**, as
   in the old release. A later release can add them. The FAMIS rows of wage and sales publish
   as memo rows.
6. **BIRT checks net income and gross receipts against Total**, with 5 new acknowledgments.
   Weighed: the vertical sums alone, as the old repo had them.
7. **Wage by industry checks an industry against its sub-industries**, with 4 new
   acknowledgments. Weighed: no such check, as in the old repo.
8. **A dash of realty transfer is zero only where a sum or a difference of its page proves
   it**, by a rule for that file: the 157 dashes of fact 8. Any other dash keeps no value. The
   voided line keeps none in all 1,278 of its dashes, as RTT-Q39 has it. 28 of those stand in
   16 lines that mix a number and a dash, where the line's own sum or difference would give
   zero. Weighed: zero for those 28, and zero for every dash, which publishes zeros that no
   number supports.
9. **Renamed lines keep one key**: the lines of fact 11, each typo as an alternate label. The
   classes of 2024 are new keys with no tie to the old (RTT-Q36). `Vacant Land`, `Centery City
   Vacant Land` and `Other Vacant Land` of September 2025 take the key of the line they replace
   in place. That one is a guess, since the prior column was restated.
10. **The December 2023 wage report is read by OCR.** Weighed: hold the edition, which drops
    972 cells the old release has.
11. **F022 stays a follow-up.** No held tax page has its shape.
12. **The dollar changes of the residency summary publish as printed, and no sum reads them.**
    Their 742 cells are `unchecked`, as section 17.3 has the percent columns, and a note of the
    dataset names the 2021 column of fact 7 and its page. Weighed: a sum at WARN of the two
    changes against the change in the combined total, which would prove the changes of 315
    lines. An open failure keeps a cell from `acknowledged` (`core/release/proof.py`), so the
    wrong totals of fact 14 would lose that mark on the lines that fail. Weighed: the sum at
    BLOCK, which takes 56 acknowledgments.
13. **The quarter total of the monthly grid is not published.** `rtt_quarter` of the same file
    prints it, and an exact check holds the two equal. Weighed: publish both and let
    `MeasureSpec.repeats` reach across tables, which changes shared code.

## What the release changes

The release adds five datasets: `birt_sector`, `sales_sector`, `wage_residency`, `rtt` and
`wage_industry`, from 185 files: the City's 182 and the three of call 1. It changes and removes
no row of the seven datasets of release `2026.12.31` (484,216 rows), and the dry run must show
that. S10-C and S10-D change kit code those datasets run through, so the root also compares the
label, period, proof and reading columns of each of their planned rows with the release and
finds no change. `docs/evidence/step-10/release-diff.md` of S10-E lists the count of added rows
for each dataset and edition, and the root publishes only that diff. The differences from the
old release `2026.08.02` are listed in `docs/evidence/resolved/`, each with its page.

## Codex review

`.codex-review/step-10-plan-ad239b5e.md` has 16 findings. The root reran each, and all hold.
Where each is answered:

1. S10-B owns the scan's whole-file word source and both tests. S10-E keeps the rest.
2. No path over many pages. An annual file's edition is its newest year, which page 1 prints,
   and S10-C's parse holds each page to the years of the title.
3. `printed_on` in S10-C, with its three tests. The gate reads it, and parse planning still
   plans every table.
4. A table name for each printed form, in S10-D. The engine stays as it is (probe 10).
5. An exact check between two tables, in S10-D and call 13. S10-C to S10-E own the catalog
   test.
6. The tool is not used. Mending its loader is shared code for 14 records ("Acknowledgments").
7. The blank stays, with a note and a record of kind `source_typo`, in S10-C.
   `source_omission` is for a total that leaves out a row.
8. C2 reads stated rows, a second test holds the derived ones, and `select_canonical` changes
   in sections 2.2, 3.2 and 6.4.
9. C1 and C2 pin exact rows and counts, and a hand-built case where the two orders disagree.
10. C3 holds all 1,086 pairs to a list made from the pages, with four tests that must fail.
11. Call 8 and S10-D: zero only where the page proves it, and never on the voided line.
12. `series_id` in S10-C, and N1 runs `compare_editions`.
13. N7 and N4, S10-C and call 12 for the residency changes, which the prototype read wrongly
    (probe 12), and S10-E for the scan's note.
14. "Acknowledgments": both reads for every record. The gate's own rules, which P2 runs, are
    the tests that the finding asks for.
15. S10-B: pages named outright, the title over the file name, one edition for an address on
    two pages. `phila_documents.parse` already reads one link from a row with an icon, and
    `shell/cli.py` does not change, since no missing page is asked for.
16. "Needs his go" and S10-E. The owner's go of December 30 closed both stops.

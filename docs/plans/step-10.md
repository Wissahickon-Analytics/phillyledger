# Step 10: the five tax families

Piece 7 of `docs/queue.md`, on the full track, under the standing go and the lighter review rule
of December 29, 2026. The step's check, as design section 15 words it: "BIRT canonical years
equal the old split. Sales FY2019 comes from FY2020's prior column. RTT property totals equal
location totals."

The plan was written on `main` at `3df19b1`, with release `2026.12.31` live (484,216 rows, seven
datasets). Every number below was measured unless the sentence says guess. The probes read the
old repo's 192 copies with this repo's `PdfPlumberReader` and a throwaway cut that no pull
request keeps. Their scripts and prints are in `.cache/step-10/probe/`, outside git.

**One piece, one release.** The five tables share the archive layer, the two new policies and
the kit fixes. A second piece would add a dry run, a release and a digest, and would get three
small private datasets out a few days sooner. That is work for no reader, so the step is one
stack.

## What the look found

1. **Nothing is archived.** The index holds 392 lines and none of the 192 held files' shas. The
   old repo holds 6 BIRT, 14 sales, 4 residency, 60 realty transfer and 108 wage by industry
   PDFs, 21,994,935 bytes.
2. **Whose bytes the held files are.** All 87 sidecars give the sha of their file. Nine of the 14
   sales files are single pages cut from two City bundles (FY2006 to FY2009, and FY2010 to
   FY2014), so the City publishes 7 sales files and 185 files in all. Two wage reports,
   December 2022 and March 2024, are Wayback captures of URLs the City reused (WAGE-Q10, Q11).
   105 wage files have no sidecar. Whether any held file is still the City's current one was
   not measured, since that needs the listing pages.
3. **One scan.** Every held file has a text layer but the wage report of December 2023: 2 pages,
   0 words on each (WAGE-Q15). The old release read its 972 cells with Textract.
4. **The old release holds all five.** `2026.08.02`, under the manifest sha that the baseline
   tests pin, holds 185,288 cells of 192 editions: BIRT 7,140, sales 1,884, residency 5,988,
   realty transfer 24,476 and wage by industry 145,800. It holds the FAMIS row of wage and
   sales, and no FAMIS zone and no top transactions page of realty transfer.
5. **BIRT.** 6 editions, 27 pages, one page for two tax years, newest first, and one year alone
   on the last page of 3 editions. The same 35 labels print on every page. The year comes from
   the `Period: 12/31/YYYY` line, since the Tax Year caption is wrong on 2 pages (BSALES-Q18).
   Clause 1 holds on the held files: by upload stamp, the newest edition that prints a year
   gives 2004 to 2007 from 2004-2017, 2008 from 2008-2018, 2009 to 2017 from 2009-2019 and 2018
   to 2023 from 2018-2023. That is the old split (`config/semantics.yml`,
   `canonical_value_years`). The stamps and the coverage ends are in one order.
6. **Sales.** 14 pages, one fiscal year each, FY2006 to FY2018 and FY2020. Three value columns
   through FY2016 and eleven from FY2017 (BSALES-Q35). Three printed row orders: the rentals
   move above Total Retail in FY2017, not in FY2020 as BSALES-Q28 and Q29 say. FY2020 adds two
   rows. Clause 2 holds: FY2019 prints only in FY2020's prior column. Of the prior-year cells
   with a report of their own, 213 equal it and 19 differ, all in FY2020's restated FY2017 and
   FY2018 columns (BSALES-Q30). The percent, the `$` and the amount are separate words, so no
   fused cell needs a split (BSALES-Q36).
7. **Residency.** 4 editions, 7 pages: summary and detail for 2020 (10 and 16 columns), for 2021
   and 2022 (17 and 18), and a summary alone for 2023 (WAGE-Q52, Q54). By upload stamp the
   newest edition that prints a table gives the summary 2019 from 2021, 2020 from 2022 and 2021
   to 2023 from 2023, and the detail 2019 from 2021 and 2020 to 2022 from 2022. That is the old
   rule. So the policy reads coverage for each table, not for each file.
8. **Realty transfer.** 60 editions, 160 pages. 126 pages hold a property zone above a location
   zone, in six windows: 47 quarter, 28 monthly grid, 25 fiscal year to date, 13 monthly
   comparison, 7 calendar year and 6 fiscal year. Every form has 8 value columns but the
   monthly comparison, which has 14. Clause 3 holds: `Total RTT records` of the two zones is
   equal in all 863 cells of the count and tax columns, on all 126 pages. 34 pages list top
   transactions (RTT-Q14).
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
    2019. `Void accounts` becomes `Voided transactions`. The wage total is named TIPS, then
    PRISM/TIPS, then PRISM. Typos print in single editions (`Metal Manaufacturing`, `DNovors`,
    `Centery City`, `Other Neighborhds`, `mixed used`). `Mixed Use` prints under two sections of
    one zone (RTT-Q32).
12. **A `$` is a word of its own** on 4,238 value lines: 3,466 of realty transfer, 376 of sales,
    371 of residency and 25 of wage. BIRT prints none. So F015 stands before four tables.
13. **`n/a` in lower case** prints in 271 realty transfer cells, all in percent columns. A line
    that ends in one is no value line to the kit, so the row is lost.
14. **The sums and what fails them.** A sum off by 1 to 5 dollars is rounding and takes a bound.
    The rest is 47 cells. 38 are on the pages and sums of the 14 old records, whose residual
    lists may name fewer, and 9 are new.

    | Family | Sum | Cells | Where |
    | --- | --- | --- | --- |
    | Residency | Total is its top-level rows | 12, old | 2020 combined +112,762 on 6 pages, 2019 combined -448 on 4, accounts -11,545 and -11,451 on the 2020 detail. The 2022 detail cell is the old record's, not the probe's |
    | BIRT | Total is its 20 sectors | 2, old | accounts of 2017, 32,956 against 34,487, on page 1 of 2004-2017. Total of 2018, +7,336, on page 3 of 2018-2023 (BSALES-Q41, Q42) |
    | BIRT | net income and gross receipts make Total | 5, new | the Total row of 2018 on that page, +7,336. Real Estate and the Total row of 2016, +42,413, on page 2 of 2008-2018 and of 2009-2019 |
    | Realty transfer | the location total is its two areas and Unclassified | 22, old | page 1 of December 2021, March and September and December 2022, March 2023. Seven are counts off by 1 or 2 (RTT-Q27, Q28, Q30) |
    | Realty transfer | a difference is current less prior, and a section total is its rows | 2, old | General Commercial on page 2 of March 2025 prints its current tax, 9,383,277, as the difference |
    | Wage by industry | an industry is its sub-industries | 4, new | Health and Education of March 2022, 15,976,557 and 10,242,533, equal and opposite (WAGE-Q46) |
    | Sales | Subtotal, Total Retail, the City total, the change | 0 | 47 of 155 are off by 1 or 2 dollars |
15. **Not read.** The City's listing pages and current bytes, the scan's own words, and the 105
    unsourced wage files' URLs.

## The check, clause by clause

| # | Clause | Pull request | Test that proves it |
| --- | --- | --- | --- |
| C1 | BIRT canonical years equal the old split | S10-C | `test_birt_canonical_years_equal_the_old_split` in `tests/test_tax_vintages.py`: over the planned rows of the six indexed editions, every canonical row of each tax year 2004 to 2023 is of the edition that fact 5 names, and 2018-2021 and 2018-2022 hold none. `test_newest_covering_marks_the_newest_upload_that_prints_the_year` in the same file, on rows built by hand, runs in CI |
| C2 | Sales FY2019 comes from FY2020's prior column | S10-C | `test_sales_fy2019_is_canonical_from_the_prior_column_of_fy2020` in `tests/test_tax_vintages.py`: every canonical row of FY2019 is of the FY2020 page and its one-year-back column, and FY2017 and FY2018 are canonical from their own reports. `test_current_column_prefers_the_report_of_the_period` in the same file, on rows built by hand |
| C3 | RTT property totals equal location totals | S10-D | `test_the_property_total_equals_the_location_total_on_every_page` in `tests/test_held_reports.py` (reads the bucket, skips in CI, the owner of the pull request records the run): `rtt.cross_checks` declares the tie for each count and tax column of each window, and each passes with no acknowledgment. `test_a_changed_location_total_fails_the_tie` in `tests/test_rtt.py`, on a fixture |
| C4 | From step 6 of section 15: `VintagePolicy` gains `NEWEST_COVERING` and `CURRENT_COLUMN` with the datasets that use them | S10-C | `test_closed_lists_are_pinned` in `packages/checkedtables/tests/test_library_shape.py` with three members, and `test_each_tax_dataset_names_its_policy` in `tests/test_catalog_data.py`: BIRT and residency name `newest_covering` and sales `current_column`, and S10-D and S10-E add realty transfer and wage by industry to it. Design sections 2 and 6.4 change in the same pull request (hard rule 6) |
| P1 | From the head of section 15: every cell is compared with the pinned old release, and every difference is resolved on the page | S10-C, S10-D, S10-E | `test_every_cell_of_the_table_matches_the_old_release` and `test_the_baseline_is_the_pinned_old_release` in `tests/test_tax_names.py`, each table in its own layer |
| P2 | From the head of section 15: the whole corpus passes before the release | S10-E | `test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py`: every edition of the five new datasets passes its gate, and the only gates held are the three that `docs/progress.md` names |
| N1 | Step 9's lesson: a line keeps one row key through every layout | S10-C, S10-D, S10-E | `test_each_prior_year_row_is_a_row_of_last_years_report` in `tests/test_held_reports.py`: each row key of a prior-year column is a key of the same table and window a year before, or a line of `docs/evidence/step-10/new-lines.tsv` with its page. It pins the counts of equal and differing cells for each family |
| N2 | F015: a `$` between two amounts ends no run of value words | S10-C | `test_a_dollar_word_between_amounts_keeps_the_run` in `packages/checkedtables/tests/test_lines.py`, and each sales and residency fixture page cuts its printed count of columns |
| N3 | F019: the Center City heading seeds no lane | S10-D | `test_the_zip_heading_of_march_2013_is_a_heading` in `tests/test_rtt.py`: page 1 cuts 8 lanes |
| N4 | F030: `Other Services` is the child inside Professional Services and the sector outside | S10-C | `test_a_row_bound_to_its_block_matches_only_there` in `packages/checkedtables/tests/test_rows.py`, and a BIRT fixture page with no `ambiguous_row` |
| N5 | `docs/plan-notes.md`: a lower-case `n/a` | S10-D | `test_a_lower_case_n_a_is_not_applicable` in `packages/checkedtables/tests/test_lex.py`, and `test_the_unclassified_row_of_august_2020_keeps_its_cells` in `tests/test_rtt.py` |
| N6 | `docs/plan-notes.md`, RTT-Q22: two percents in one cell | S10-D | `test_the_two_percents_of_august_2020_bind_two_columns` in `tests/test_rtt.py`, on page 2. No held line fuses two |

A test file is in the repo's `tests/` folder unless its path says otherwise.

## Pull requests

One GitHub stack, `step-10`, built with `gh stack`. Each layer builds on the one below. The
three small annual tables share a layer, since the two policies and two of the kit fixes are
theirs. Realty transfer and wage by industry are each a diff of their own size.

**S10-A, `step-10/a-plan`.** This file.

**S10-B, `step-10/b-archive`. The five series in the archive.** Builds on S10-A.
- Five `[[source]]` entries of shape `phila_documents`: `wage_industry` and `rtt` with a listing
  page for each year and the two odd slugs (2016 and 2015, RTT-Q01), `wage_residency`,
  `birt_sector` and `sales_sector` with one page each. A title rule for each in
  `core/listings/titles.py`. The period of a BIRT, sales or residency file is its coverage of
  years, read from the title, and the upload stamp is `listed_at` (BSALES-Q03, Q10, WAGE-Q50).
- The two Wayback captures named in the catalog. A file must print the period its listing
  gives (`confirm_period`, WAGE-Q14). A link that does not is a `[[source.mistitled]]` entry,
  as in step 9, and the report it once served is looked for in the Wayback Machine, which
  needs his go for each file beyond the two (WAGE-Q10, Q11, Q13).
- `datadesk fetch <source> --saved <folder>` for each, the index lines, and
  `docs/evidence/step-10/inventory.tsv`: each file with its sha, and whether the held copy has
  the same bytes.
- Tests: `test_each_tax_series_is_indexed_once_for_each_listed_file` in
  `tests/test_archive_inventory.py`, and the title rules in
  `packages/datadesk/tests/core/test_titles.py`.
- Files: `data/catalog.toml`, `data/index.jsonl`, `core/listings/`, `core/catalog.py`,
  `core/fetch.py`, `core/watch.py`, `shell/run_fetch.py`, `shell/loaders/`, their tests,
  `docs/evidence/step-10/`, `docs/design.md`, `docs/deviations/step-10.md`, `docs/progress.md`,
  `CLAUDE.md`.

**S10-C, `step-10/c-years`. The two policies, and the tables of whole years.** Builds on S10-B.
- `core/vintage.py`: the two members and their rule, which this layer writes into section 6.4.
  A policy marks rows for one table, window and period at a time, never row by row, and the
  group leaves the table instance out, since one year sits on other pages in each edition.
  `NEWEST_COVERING` marks the rows of the newest edition by `listed_at` that prints that
  table and year. `CURRENT_COLUMN` marks the rows of the table whose own column is the
  period, and where none is, the newest edition's that prints it. `select_canonical` takes
  each edition's `listed_at`. `test_load_catalog.py` needs another name that is no member.
- Kit: `lines.py` reads a `$` between amounts as part of the run (F015), and a `RowDef` may be
  bound to its block (F030, BSALES-Q26). Each is changed with its test and the design.
- `core/tables/birt.py`, `sales.py` and `wage_residency.py`, with their rows in `data/rows/`,
  their measures and the `[[dataset]]` entries. BIRT: one table for each page, the instance its
  leading tax year, a second half that the last page may lack, both years from the `Period`
  line (BSALES-Q17, Q23). Sales: one table for each page, the instance its fiscal year, eras
  `three` and `eleven`, the FAMIS row a memo and its percent withheld (BSALES-Q31, Q32), the
  count in no sum (BSALES-Q33, Q38). Residency: tables `summary` and `detail`, the three eras,
  a label on the line above its values, and `dated_by` on each change column.
- Acknowledgments: the 12, 2 and 5 cells of fact 14, each with its sum, checked by
  `gpt-6.3-astra` against its page before it goes in. `datadesk acks migrate` proposes the old
  ones from `config/layouts/collections-tax-details.yml`.
- The baselines of the three tables from the old release, and `docs/evidence/resolved/`.
- Files: `packages/datadesk/src/datadesk/core/vintage.py`, `core/tables/`, `core/release/`,
  `core/rowschemas.py`, `core/vocab.py`, `core/measures.py`, `core/periods.py`,
  `core/acks_migrate.py`, `shell/run_release.py`, `data/rows/`, `data/records/`, `data/acks/`,
  `data/catalog.toml`, `packages/checkedtables/src/checkedtables/lines.py`, `rows.py`,
  `grammar.py`, the tests the table names, `packages/datadesk/tests/fixtures/words/`,
  `docs/evidence/`, `docs/design.md`, `docs/deviations/step-10.md`, `docs/progress.md`,
  `docs/followups.md`.

**S10-D, `step-10/d-rtt`. Realty transfer.** Builds on S10-C.
- `core/tables/rtt.py`: `split_zones` at the property, location and FAMIS headings,
  `cross_checks`, the six windows as eras, the instance a zone and a window, rows keyed by
  section, class and line (RTT-Q19, Q20, Q32, Q33). The period of each table comes from its
  caption and must agree with the edition's (RTT-Q41).
- Kit: `n/a` in lower case joins the not applicable marks (N5).
- Records: a `PRINTED_PERIOD` note for each wrong caption of risk 8, the edition-bound label of
  January 2020 (RTT-Q23), a dash rule of zero for each window, and the 24 acknowledged cells.
- The baseline, the resolved differences, and the lines of `new-lines.tsv` for the classes of
  2020 and 2024.
- Files: as S10-C without `core/vintage.py`, and `packages/checkedtables/src/checkedtables/
  lex.py`.

**S10-E, `step-10/e-wage`. Wage by industry, its scan and the release.** Builds on S10-D.
- `core/tables/wage_industry.py`: `period_kind` from the title and the header, the instance a
  window, the FAMIS total a memo row, sub-industries as components of their industry
  (WAGE-Q19 to Q26, Q38 to Q40). `dedupe_overprint` moves from `collections_common.py` to
  `core/tables/common.py` and runs here too (risk 7).
- The scan: an OCR `[[word_source]]` and `[[table_pages]]` for the two pages of December 2023.
  `uv run --env-file .env datadesk ocr` must list those 2 pages and no other. The root runs
  `--spend` under his go for that count (stop 1). A scanned cell that needs a reading takes the
  panel's rule.
- The 4 acknowledged cells, the baseline, the resolved differences, and
  `docs/evidence/step-10/release-diff.md`.
- Files: as S10-D, and `core/tables/collections_common.py`, `core/checks/series.py`,
  `docs/queue.md`, `docs/plan-notes.md`.

## Risks

1. **A file the City replaced, or a URL it reused.** Every count here is of the held copies.
   S10-B's inventory says which differ. A sum that the archived file fails otherwise is read
   on its page, and no clause names a count of records, so none is reworded.
2. **The probe is not the cut.** The real cut may count a sum's parts otherwise. The pinned
   tables of the acknowledgment tests show each difference.
3. **The `$` fix runs under every released table.** `lines.py` is shared. The dry run must show
   no changed row, and the root compares the label, period, proof and reading columns.
4. **Labels that end in digits.** `(88-2)`, `76)` and the ZIP list read as values (F019,
   RTT-Q35). The body rule names headings, and class codes stay in the label.
5. **Restated priors in wage by industry.** `same_subject_agrees` would warn on about nine
   cells in ten (fact 10). S10-E counts the warnings and records the number. They block
   nothing.
6. **Titles of wage tables.** Table numbers change their meaning (WAGE-Q23). Nine of the 13
   Table 4 titles that name a quarter by number name the wrong one, and June 2015 prints
   `(Apr,Mar,June)`. The first quarter prints as `Quarter`, as year to date, or as both. So
   `period_kind` reads the words and the header's months, and a title it cannot read is a
   finding (WAGE-Q20, Q26, Q35).
7. **Doubled text.** Page 3 of January 2016 prints two rows twice in one place, `20885659`
   under `20,885,659` (WAGE-Q43). Step 9's dedupe drops those copies. The pieces `p` and `y` in
   the total's label are letters and stay, so that label is bound to its edition.
8. **Wrong captions in realty transfer.** The year to date of August, September and December
   2020 prints `July 2019` for July 2020, and December 2021 prints `2022` and `2021` for 2021
   and 2020. RTT-Q24 names August alone.
9. **One subject twice in one edition.** The monthly grid's quarter total and the quarterly
   comparison's current pair print the same cells in 28 editions. `MeasureSpec.repeats` names
   the pair, as shape 11 of step 8 does.
10. **Counts off by one.** Seven of the 22 location cells are counts off by 1 or 2. The counts
    take no rounding bound, so each is acknowledged and none is swallowed.
11. **The scan.** If the City's current December 2023 file has words, no page is paid for. If
    `datadesk ocr` lists another count, the root asks again with that count. S10-B indexes the
    file by its listing title, since no word confirms its period. The header of its Table 2 is
    misprinted (WAGE-Q31).
12. **Module sizes.** Section 12 gives the five modules 600 lines. `rtt.py` holds six windows
    and the classes of three eras, so it may pass 150. `docs/progress.md` says so if it does.
13. **Memory.** A `datadesk release` dry run holds 6 GB or more. One heavy run at a time, and
    the gates in shards.

## Needs his go

The root asks all of it in one question, before S10-B.

1. **30 listing pages to read**, through the browser as in step 9: 13 of
   `www.phila.gov/documents/<year>-wage-tax-by-industry/` for 2014 to 2026 (2016 is
   `wage-tax-by-industry/`), 14 of `<year>-realty-transfer-tax-collection/` for 2013 to 2026
   (2015 ends in `-2`, and 2026 may not exist, RTT-Q10),
   `wage-tax-collections-by-resident-and-non-resident/`,
   `business-income-and-receipts-tax-by-sector/` and `annual-sales-tax-collections-reports/`.
2. **One download from `www.phila.gov/media`: 183 files or more.** 6 BIRT (925,649 bytes held),
   4 residency (2,692,587), 60 realty transfer (4,242,235), 106 wage by industry (12,293,538
   with the two captures below) and 7 sales, of which the 5 single years are 1,138,318 bytes
   and the two bundles were never held whole. Any report posted since the copies were taken,
   in July and September 2026, comes too. The root sends the list with each name, URL and size
   once the pages are read.
3. **Two files from the Wayback Machine**, both also held: wage by industry of December 2022
   (capture `20240718150228` of `media/20230616104707/Wage-Tax-industry-report-July-to-
   December.pdf`) and of March 2024 (capture `20250323105439` of
   `media/20241022122308/Wage-Tax-industry-report-July-to-March.pdf`). The City reused both
   URLs. Whether it lost any other file is not known before the pages are read.
4. **Textract: 2 pages**, pages 1 and 2 of the wage report of December 2023, whose text layer
   holds no word. The go names `datadesk ocr --spend` and the count. The price was not looked
   up.
5. **No other spend, and no change to `../gov-budget-data`.** Each model read goes through the
   Codex subscription.

## Calls the owner may overturn

1. **Archive the City's current files.** Weighed: the held copies as `manual`, which leaves 105
   wage files with no URL and nine sales pages that are no publisher's file.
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
8. **A dash in a count or tax cell of realty transfer is zero.** The probe's sums took each
   dash as zero and failed only the 24 cells of fact 14. `Voided transactions` is in no sum,
   so no sum proves its dashes. Weighed: no rule, which leaves each sum that reads a dash
   unevaluated.
9. **Renamed lines keep one key**: the lines of fact 11, each typo as an alternate label. The
   classes of 2024 are new keys with no tie to the old (RTT-Q36). `Vacant Land`, `Centery City
   Vacant Land` and `Other Vacant Land` of September 2025 take the key of the line they replace
   in place. That one is a guess, since the prior column was restated.
10. **The December 2023 wage report is read by OCR.** Weighed: hold the edition, which drops
    972 cells the old release has.
11. **F022 stays a follow-up.** No held tax page has its shape.

## What the release changes

The release adds five datasets: `birt_sector`, `sales_sector`, `wage_residency`, `rtt` and
`wage_industry`, from the 185 files and any later one. It changes and removes no row of the
seven datasets of release `2026.12.31` (484,216 rows), and the dry run must show that. S10-C and
S10-D change kit code those datasets run through, so the root also compares the label, period,
proof and reading columns of each of their planned rows with the release and finds no change.
`docs/evidence/step-10/release-diff.md` of S10-E lists the count of added rows for each dataset
and edition, and the root publishes only that diff. The differences from the old release
`2026.08.02` are listed in `docs/evidence/resolved/`, each with its page.

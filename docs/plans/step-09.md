# Step 9: monthly City and School collections

Piece 6 of `docs/queue.md`, on the full track, under the standing go and the lighter review rule
of December 29, 2026. The step's check, as design section 15 words it: "143 City and 142 School
editions parse. Of the 74 numeric records 73 are re-keyed as they are, that of June 2021 is
rewritten for the report the City now publishes (decision 70), and all are used. August 2026
needs one `DashRule`. Stacked labels join only inside the 2014 window; a test page from 2016 with the same
shape gives an orphan finding."

The plan was written on `main` at `1d7c0cc`, with release `2026.12.30` live, and revised once on
December 30, 2026 for Codex's review, whose answers are the last section, and for the City's
file list, which the root read that day. Every number below was measured unless the sentence
says guess. The probes read the old repo's copies with this repo's `PdfPlumberReader` and a
throwaway cut that no pull request keeps.

## What the look found

1. **The held files.** `../gov-budget-data/data/phila/collections/monthly-city` holds 143 PDFs,
   July 2014 to May 2026 with no month missing, 143 distinct sha256, 15,642,855 bytes.
   `monthly-school` holds 143 PDFs of the same months and 142 distinct sha256, 6,502,472 bytes.
   Its `2015_12.pdf` is byte for byte `2014_12.pdf` (MSCH-Q01). The archive holds none of them.
2. **The City's list.** The City has one page for each series and fiscal year from FY2015. They
   list 293 links to 292 files, July 2014 to October 2026: 147 City and 145 School,
   22,753,285 bytes. Seven are not held: the City reports of July to October 2026 and the School
   reports of August to October 2026, 590,411 bytes. June 2026 is listed for neither series and
   July 2026 not for the School District. The FY2016 School page links December 2014's file
   under December 2015, so the City does not offer the School report of December 2015. Two
   School filenames carry the wrong year, so the listing page's fiscal year gives the month.
3. **Seven held files are not the City's current ones.** The City gives a size for 178 of the 285
   held files. It is the held size for 171 and another for seven: City June 2021 and June 2023,
   School January 2021, June 2021, June 2022, December 2022 and June 2023. Two of the names say
   `Accruals-Final`. The old record of City June 2021 names three cells.
4. **No scan.** All 286 held files read with no error, and every page has 60 words or more. A
   City file has 4 pages, 6 in the window of fact 10, and 5 in `2022_09`, whose page 3 gives no
   row. A School file has 1 page, or 2 in the window. Page sizes run from 612 x 792 to
   3046 x 2354 points, so every tolerance is relative to the glyphs.
5. **The old records.** `collections-monthly.yml` holds 74 `numeric_discrepancy` records of the
   City table with 96 residual cells. 52 of the records, with 69 of the cells, are on the General
   Fund and PICA total. It holds 2 records of the School table with 6 cells, both extraction
   failures (`7,500,000` read as `77,500,000`, MSCH-Q25, Q26). The August 2026 file holds 63
   `uncheckable_source_presentation` records of the City table. Its PDF is one of the seven not
   held, so the dash of August 2026 was not probed.
6. **Each of the 96 cells is left by a sum.** `docs/evidence/step-09/city-old-cells.tsv` lists
   each cell with its page, row, column, residual, sum and parts, measured on the held copies.
   - 17 cells: a subtotal less its lines, `parts_add_to_totals` (the City and PICA wage totals 4
     each, tax revenue 3, governmental 3, local non-tax 2, beverage 1).
   - 9 cells: `less_pica_restates_pica`, on the LESS row of the wage block.
   - 1 cell: `general_fund_is_gfp_less_pica`.
   - 69 cells: the General Fund and PICA total less every line since the GENERAL FUND heading.
     That is the old engine's sum (`tables/totals_coverage.py`, `verified`). 50 of the 69 have a
     line that prints a dash or nothing, which the old engine left out. One, the budget of
     February 2016 (5,700,000), needs the BIRT subtotal in place of its two blank lines. The sum
     of the printed subtotals leaves the old residual in 24 of the 69.

   Under the kit's operand rule 95 of the 96 fail with their old residual. The 96th is the month
   of TOTAL LOCAL NON-TAX REVENUE in June 2020 (-133,469), where SALE OF ASSETS prints a dash.
   That line's year to date is 1,265,714 in May and in June before accruals, so the dash is zero.
7. **The four sums on all 143 editions.** Outside `remaining` they are evaluated 18,945 times and
   fail 139 times where no old record names the cell, in 66 editions: 93 in `increase` and 46 in
   other columns. 118 of the 139 are in an edition that has an old record. The ones read are a
   second failure of a cell that a record names: the wrong prior-year cell of the total in 21
   editions of 2017 to 2019 also fails `general_fund_is_gfp_less_pica`, and its `increase` fails
   the line sum. 18 are in June 2016 and January 2018, where the probe misread a row, and in
   June 2020, which was not traced. In `remaining` the sums fail 66 times more. A block that
   prints its budget on the subtotal alone prints a `remaining` on each line that cannot add to
   the subtotal's: the BIRT lines of February 2020 miss it by the budget, 497,317,000.
8. **A dash is not always zero.** Of the subtotal sums whose only gap is a dash, 1,268 add with
   the dash left out and 13 do not. The BIRT lines print a dash under a printed subtotal of
   451,332,000 in the current estimate of March to June 2015 (MCITY-Q32, Q33). The old release
   publishes a dash with no value (`source_dash_unresolved`, July 2017).
9. **A subtotal stands for its lines in 320 of 1,199 line sums.** BIRT in 117 editions, beverage
   in 94 and local non-tax in 70, all but 6 times in a budget, an estimate or `remaining`.
10. **The stacked window is July 2014 to November 2015, in both tables.** In those 17 editions
    every label prints on a line of its own above its amounts: 1,161 amount-only City lines and
    288 School ones. The dossiers name only some labels (MCITY-Q20, MSCH-Q30).
11. **Real pages after the window print amount-only lines too.** 48 City editions hold 52 and 16
    School editions hold one each. They are cells of a labeled row that print 6 to 8 points off
    its line: on page 4 of January 2016 `11,065,000 605,713` sits above `HOSPITALITY TAX`, whose
    budget and month cells are blank. Joining such a line to the one neighbor row that is blank
    in its lanes takes 43 of the 52 City lines and all 16 School lines. Nine City lines fit
    neither neighbor, `(359,304,205)` of July 2023 among them by a guess (MCITY-Q29).
12. **Lanes.** `lanes_from_values` gives the printed columns on 126 of 607 City pages and 52 of
    161 School pages, since a dash or an `N/A` ends up to 10 points right of its column's
    numbers. Under the extents rule of S9-C every file gives one lane count, 8 to 13, on all its
    pages. Of the rows that fill every lane, 7 School rows on 5 pages have a word out of lane
    order, and no City row has.
13. **69 City pages print rows under no caption** (`docs/plan-notes.md`). Pages 2 to 4 of July
    2024 are three of them. `cut_pages` stops on such a page with `commentary_after_grid`.
14. **Overprint.** City: 33 twins without commas, 22 twins of the same text and 4 welded copies.
    School: 3, 33 and 5. Four City cells keep a twin that drops the decimal point (`134.09%`
    over `13409%`), and June 2016 prints `( (595,089) ,` (MCITY-Q18).
15. **Eleven School pages have a broken text layer.** `2016_02`, `2016_04`, `2016_06`, `2016_09`,
    `2016_10`, `2016_11`, `2017_02`, `2017_05`, `2017_06`, `2018_04` and `2018_05` split or fuse
    their amounts, 206 cells in all. The page image is clean (MSCH-Q25, Q26, Q29).
16. **Eras.** `NET ACCRUALS` prints in the held City reports of June 2020, 2022, 2024 and 2025
    and the School reports of June 2020, 2024 and 2025, each with 13 lanes. The City's current
    files of June 2021 and 2023 may print it too (fact 3). Page 4 of June 2025 prints the City
    close columns in another order than section 5.3. The School page prints two increase columns
    in May 2025 and one in June 2025, so the prototype's School vocabulary is not its close page.
17. **Smaller shapes.** The Dedicated Parking row is absent in June 2023 and printed from July
    2023. The statement prints two LESS PICA rows, one in the wage block and one above TOTAL
    GENERAL FUND. `#DIV/0!` prints nine times, `#VALUE!` twice and `#REF!` once in 7 City
    editions, and `#DIV/0!` twice on the School page of July 2020. January 2018 prints a dash on
    the beverage heading line. The old column index is the lane plus one, and plus two in June
    2022 and September 2025 (MCITY-Q52).
18. **Not read.** The seven files not held, the City's current bytes of any file, the 63 August
    records against their page, and design sections 6.1 and 7.1 for the two tables' row keys.

## The check, clause by clause

| # | Clause | Pull request | Test that proves it |
| --- | --- | --- | --- |
| C1 | 143 City editions parse | S9-D | `test_each_inventoried_city_edition_parses` in `tests/test_held_reports.py` (reads the bucket, skips in CI, the owner of the pull request records the run), `test_each_city_fixture_parses` in `tests/test_collections_city.py`, and `test_the_city_inventory_holds_143_months_each_indexed_once` in `tests/test_archive_inventory.py` (S9-B) |
| C2 | 142 School editions parse | S9-E | the same three for the School table, in `tests/test_collections_school.py`, with 142 |
| C3 | Of the 74 numeric records 73 are re-keyed as they are, that of June 2021 is rewritten for the report the City now publishes (decision 70), and all are used | S9-D | `test_each_of_the_96_old_cells_fails_its_sum_and_its_record_is_used` in `tests/test_held_reports.py`: for each row of `city-old-cells.tsv` the checked edition holds one failure of that sum, row, column and residual, one of the 74 acknowledgments covers it, no two cover one failure, and none of the 74 is unused. In CI, `test_july_2024_uses_its_two_records_and_loses_one_when_a_failure_is_gone` in `tests/test_collections_acks.py`, on fixtures of the four pages |
| C4 | August 2026 needs one `DashRule` | S9-D | `test_august_2026_passes_with_its_one_dash_rule`, which also finds the rule used and no second one, and `test_august_2026_without_its_dash_rule` in `tests/test_collections_city.py`. The second asserts what the page shows: the gate's block, or each sum the rule feeds as `MISSING_OPERAND` |
| C5 | Stacked labels join only inside the 2014 window | S9-C | `test_stacked_labels_join_on_the_page_of_november_2015`, `test_no_label_joins_on_the_page_of_december_2015` and `test_no_label_joins_on_a_stacked_page_dated_june_2014` in `tests/test_collections_common.py` |
| C6 | A test page from 2016 with the same shape gives an orphan finding | S9-C | `test_the_stacked_page_dated_2016_gives_an_orphan_finding_for_each_amount_line` in `tests/test_collections_common.py`: the words of November 2015 under an edition of November 2016, with the displaced-cell join run on them too |
| P1 | From the head of section 15: every cell is compared with the pinned old release, and every difference is resolved on the page | S9-D, S9-E | `test_every_cell_of_the_table_matches_the_old_release` and `test_the_baseline_is_the_pinned_old_release` in `tests/test_collections_names.py`, one table in each layer |
| P2 | From the head of section 15: the whole corpus passes before the release | S9-E | `test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py`: every edition of the two new datasets passes its gate, and the only gates held are the three that `docs/progress.md` names (Table O-2 of FY2008 Q1, Table P-1 of both reports of 2006). The recorded `datadesk check` exits 1 for those three alone |
| N1 | From `docs/plan-notes.md`: how lanes and cells are found is settled on word fixtures of real pages before a table module is written | S9-C | `test_each_fixture_page_cuts_the_cells_of_its_labeled_file` in `tests/test_collections_common.py`: every cell of every fixture page, by row label and printed column, against `docs/evidence/labeled/collections_cells.tsv` |
| N2 | From `docs/plan-notes.md`: a `Dash` and an `N/A` give a release row, and a dash rule reaches the cell | S9-C | `test_a_dash_and_a_not_applicable_cell_give_a_row_with_no_value` in the test file of `core/release/rows.py`, and `test_a_dash_rule_of_a_records_file_reaches_the_cell_the_check_and_the_provenance` in `packages/datadesk/tests/core/test_parse_plan.py`, from `load_records` to `verify_cell_provenance` |
| N3 | From `docs/plan-notes.md`: the June 2020 School page prints the PILOT row under another label (MSCH-Q23) | S9-E | `test_june_2020_keys_the_misprinted_label_to_pilot` in `tests/test_collections_school.py` |

A test file is in the repo's `tests/` folder unless its path says otherwise.

## Pull requests

One GitHub stack, `step-09`, built with `gh stack`. Each layer builds on the one below. There are
four build layers, not three: the School table waits for Textract, has its own columns and
checks, and would put two tables, the records and the release in one diff.

**S9-A, `step-09/a-plan`.** This file and `docs/evidence/step-09/city-old-cells.tsv`.

**S9-B, `step-09/b-archive`. The two series in the archive.** Builds on S9-A.
- `core/listings/phila_documents.py`, the listing parser of design 12.3, with two title rules and
  `confirm_period` for a month. A series has one listing page for each fiscal year, and the
  page's fiscal year gives the month where a filename disagrees (fact 2).
- Two `[[source]]` entries in `data/catalog.toml`, series `collections_city` and
  `collections_school`. An edition is one month, stage `none`.
- After his go the saved folders `phillyledger-held/collections-city` and `collections-school`,
  then `uv run --env-file .env datadesk fetch collections_city --saved <folder>` and the same for
  the School series, and the index lines. The link of December 2015 on the FY2016 School page is
  not indexed, since its file is December 2014's.
- `docs/evidence/inventory/collections_city.tsv` and `collections_school.tsv`: each of the 143
  and 142 months of the old inventory with the held sha256 and size beside the City's, and each
  later month. A month whose bytes differ is marked.
- Files: `packages/datadesk/src/datadesk/core/listings/`, `core/fetch.py`, `core/catalog.py`,
  `core/periods.py`, `shell/run_fetch.py`, `shell/cli.py`, `data/catalog.toml`,
  `data/index.jsonl`, their tests, `tests/test_archive_inventory.py`, `docs/evidence/inventory/`,
  `docs/design.md`, `docs/deviations/step-09.md`, `CLAUDE.md` (the `fetch` line and the held
  folders).

**S9-C, `step-09/c-cut`. How a collections page is cut, and what the kit lacks.** Builds on S9-B.
- `checkedtables.columns.lanes_from_extents(lines) -> tuple[Lane, ...]`. The runs of `_seeds`
  that hold a digit are joined into spans wherever they overlap on x. A run of a dash or an `N/A`
  widens the span it touches within one glyph and makes no lane alone. `Layout` gets the field
  `lanes`, with `lanes_from_values` as its default, so no cut of a released dataset changes.
- `Layout` gets `uncaptioned: Uncaptioned`, `STOP` by default. Under `CONTINUE` a page after a
  grid page that prints rows and no caption takes the columns the page before it bound, by
  position, when its lanes are as many and each right edge is within one glyph of the bound
  lane's. Any other such page is the BLOCK finding `continuation_lanes_differ`. A page with no
  row, as page 3 of September 2022, gives no row and a WARN (fact 13).
- `#DIV/0!` is a value word in `lines.py` and lexes `NotApplicable` with its text kept (decision
  15). `#VALUE!` and `#REF!` lex the same way, which is call 6.
- `checks/dsl.py` gets one term, `PlusLines(rows)`. Each selected row adds each of its children
  that prints a value in the column. Where none of them prints one, the row adds itself. A
  selected row with no child adds as under `PlusIfPrinted`, and an `Unreadable` child is a
  missing operand. Design section 8.1 and the pin test change with it (hard rule 6).
- A `[[dash_rule]]` of a records file reaches the cell: `shell/loaders/records.py`,
  `RecordsFile` and `EditionRecords` in `core/records.py`, `core/parse_plan.py`, which passes
  `()` today, `core/checks/run.py` and `verify_cell_provenance`.
- `core/tables/collections_common.py`: `dedupe_overprint` with the twins of fact 14,
  `attach_stacked_labels(raws)` with the signature of design 5.3, which the table module calls
  only inside `STACKED_LABELS`, `join_displaced_cells(raws)`, `caption_year_findings` and
  `money_measures`. A displaced line joins a neighbor only when that row prints a value of its
  own and is blank in each lane the line fills. A heading or a stacked label never takes it, so
  outside the window an amount-only line under a label stays the BLOCK finding `orphan_amounts`.
- The release row of a `Dash` and of an `N/A` (`value` empty, `printed`, `mark_meaning`) in
  `to_release_rows`. The year of a month stays its calendar year (`core/release/rows.py`).
- Word fixtures of at most 48 pages: the first and last month of the window, December 2015, one
  page with a displaced cell of each table, the 2016 pages with overprint, one page for each lane
  count and caption set, each close page, the four pages of July 2024 and of February 2016,
  page 3 of September 2022, June and July 2023 page 4, one page for each error word, and June
  and July 2020 of the School table. `docs/evidence/labeled/collections_cells.tsv` holds their
  cells, drawn from the old release's `value_text` and corrected on the page where the old
  release is wrong.
- Files: `packages/checkedtables/src/checkedtables/columns.py`, `pipeline.py`, `lines.py`,
  `lex.py`, `checks/dsl.py`, `checks/engine.py`, their tests and the shape and pin tests,
  `packages/datadesk/src/datadesk/core/tables/collections_common.py`, `core/records.py`,
  `core/parse_plan.py`, `core/checks/run.py`, `core/release/rows.py`,
  `core/release/provenance.py`, `shell/loaders/records.py`, their tests,
  `packages/datadesk/tests/fixtures/words/`, `tests/test_collections_common.py`,
  `docs/evidence/labeled/`, `docs/design.md` (sections 2.2, 3.1, 3.2, 5.3 and 8.1),
  `docs/deviations/step-09.md`, `docs/evidence/dossiers/MCITY.md` and `MSCH.md`,
  `docs/evidence/quirks.tsv`, `docs/evidence/coverage.tsv`, `docs/plan-notes.md`.

**S9-D, `step-09/d-city`. The City table and its records.** Builds on S9-C.
- `core/tables/collections_city.py` as section 5.3 gives it, with these changes, each recorded in
  the design and in `docs/deviations/step-09.md`. The eras and the June order are read from every
  close page of the archive. Each caption regex is matched on the first line of its caption
  (F042). `Layout` takes `lanes_from_extents` and `Uncaptioned.CONTINUE`. Each derived column
  names its `dated_by`: `increase`, `remaining` and `pct` by the year-to-date column.
- Its sums. `parts_add_to_totals` on every money column but `remaining`. The General Fund and
  PICA total has no child in the row schema. Its sum is
  `ColumnSum("lines_add_to_general_fund_and_pica", total=_GFP,
  terms=(PlusLines(Keys(_GFP_BLOCKS)),), columns=...)` on the same columns, where `_GFP_BLOCKS`
  are the lowest subtotal of each block and each loose line since the GENERAL FUND heading. The
  two LESS rows are keyed apart, `less_pica_restates_pica` reads each, and
  `general_fund_is_gfp_less_pica` reads the one above TOTAL GENERAL FUND. `remaining_parking` is
  declared from July 2023 only (fact 17).
- `core/checks/series.py`: the monthly delta of the year to date and the prior-year column
  against last year's edition (MCITY A13 and A15), at WARN, before accruals in a close month.
- `core/acks_migrate.py` and `shell/loaders/acks.py` read `collections-monthly.yml`: a
  `document_id_pattern` that is a list, a month id such as `collections_monthly_city_2016_02`,
  and the dataset `collections_city`. `uv run --env-file .env datadesk acks migrate
  /Users/nhand/DataProjects/gov-budget-data/config/layouts/collections-monthly.yml --reviewed-by
  <name>` proposes the 74 files. A record with two cells of one residual, as July 2024 has,
  expects both failures. No School record is proposed.
- Records in `data/records/collections_city/` and `data/acks/`: the `DashRule` of August 2026,
  the `DashRule` of zero for SALE OF ASSETS, month, June 2020 (fact 6), the `DROP_LINE` note of
  July 2023, a record for each orphan line the join leaves, the 74 acknowledgments, and one for
  each failure that no old record names (fact 7). `gpt-6.3-astra` checks each acknowledgment
  against its page before it goes in, through the Codex subscription.
- `docs/evidence/baseline/collections_city_2026.08.02.tsv` from the old release under its
  manifest's sha, and `docs/evidence/resolved/` with each difference and its page. The
  `[[dataset]]` entry, and the table in `TABLES` of `core/tables/catalog.py`.
- F025 and F026 are fixed in `checkedtables/rows.py` with a test each.
- Files: `packages/datadesk/src/datadesk/core/tables/`, `core/rowschemas.py`, `core/vocab.py`,
  `core/checks/series.py`, `core/acks_migrate.py`, `shell/loaders/acks.py`, `data/rows/`,
  `data/records/`, `data/acks/`, `data/registry/`, `data/catalog.toml`,
  `packages/checkedtables/src/checkedtables/rows.py`, the tests the table names,
  `packages/datadesk/tests/fixtures/words/`, `docs/evidence/`, `docs/design.md`,
  `docs/deviations/step-09.md`, `docs/followups.md`, `docs/plan-notes.md`.

**S9-E, `step-09/e-school`. The School table, its OCR and the release.** Builds on S9-D.
- `core/tables/collections_school.py`, declared from its own pages and not from section 5.3 or
  the prototype: the ordinary era with its two increase columns, the close era read from every
  School close page of the archive, the checks of MSCH sections 5 and 11, the label of MSCH-Q23
  bound to its edition, and `dated_by` on each derived column, the month's increase by the month.
- The 11 pages of fact 15, in this order. The table is registered. Each of the 11 records files
  gets an OCR `[[word_source]]` and a `[[table_pages]]` for page 1. `uv run --env-file .env
  datadesk ocr` must list those 11 pages and no other. The root runs `uv run --env-file .env
  datadesk ocr --spend` under his go for that count (stop 1). A scanned cell that needs a
  reading takes the panel's rule. The six Use and Occupancy sums of the two old School records
  must pass on the words read, and no acknowledgment covers them.
- The School `DashRule` of August 2026, the School series checks, the baseline
  `collections_school_2026.08.02.tsv`, the `[[dataset]]` entry and the table in `TABLES`.
- `docs/evidence/step-09/release-diff.md`: the dry run's diff, as "What the release changes"
  says.
- Files: `packages/datadesk/src/datadesk/core/tables/`, `core/rowschemas.py`, `core/vocab.py`,
  `core/checks/series.py`, `data/rows/`, `data/records/`, `data/registry/`, `data/catalog.toml`,
  the tests the table names, `packages/datadesk/tests/fixtures/words/`, `docs/evidence/`,
  `docs/design.md`, `docs/deviations/step-09.md`, `docs/progress.md`, `docs/queue.md`,
  `docs/followups.md`, `docs/plan-notes.md`, `CLAUDE.md`.

## Risks

1. **A file the City replaced.** The 96 cells were measured on the held copies. Seven held files
   are not the City's current ones, and the record of June 2021 names three cells of one
   (fact 3). A record that the archived file does not fail by its residual is not used. Clause
   C3 is never reworded, so the run stops (stop 3). It stopped on December 30, 2026. The archived
   June 2021 leaves two of its three cells by other residuals, and the owner's decision 70
   changed the clause and the two rows of `city-old-cells.tsv`. The other 93 cells keep theirs.
2. **The probe is not the cut.** The real cut may find a failure the probe missed, or count the
   parts of a line sum otherwise. The pinned table of C3 shows each difference.
3. **The August dash.** One `DashRule` must cover what 63 old records covered, on a page not yet
   seen (MCITY-Q33, VAL-Q47). A dash part leaves a sum unevaluated and blocks nothing, so the
   page may show no block without the rule. If the page needs two rules, or no test shows that
   it needs one, clause C4 has no proof and the run stops (stops 3 and 4).
4. **The failures no record names.** About 139, most of them in an edition that has a record.
   Each is read on the page and acknowledged, or it shows a wrong declaration (fact 7).
5. **Displaced cells.** A wrong join publishes a number in the wrong row. The join needs a
   valued neighbor that is blank in each lane of the line, and the block's sums check the
   result. Nine lines already fit no neighbor (fact 11).
6. **A column with no number.** The extents rule gives a column of dashes alone no lane, so its
   caption is not bound and the page blocks (QCASH-Q35). No held page did this.
7. **The 11 School pages.** The count is of the held copies. If `datadesk ocr` lists another
   count for the archived files, the root asks again with that count.
8. **Memory.** A `datadesk release` dry run holds 6 GB or more. One heavy run at a time, and the
   gates in shards.

## Needs his go

The root asks both in one question, before S9-B.

1. **One download: 292 files, 22,753,285 bytes.** Source: `www.phila.gov/media`, the links of
   the City's listing pages of the two series, read through the browser as the 19 books were on
   December 12, 2026. The root sends the list with each name, URL and size
   (`.cache/step-09/listing.tsv`, 293 links), and S9-B commits it as the inventory.
2. **Textract: 11 pages.** Page 1 of the School reports of fact 15, by the two commands of S9-E.
   The go names the command and the count. The price was not looked up.
3. **No other spend, and no change to `../gov-budget-data`.** Each model read goes through the
   Codex subscription. A read that would draw paid credits waits for his go.

Every command reads `.env`: the four `DATADESK_R2_*` variables, `DATADESK_R2_RELEASE_BUCKET` for
the release, and the three `DATADESK_TEXTRACT_*` for `--spend`. No value is printed or committed.

## Calls the owner may overturn

1. **Archive from the City, not from the old repo's copies.** Weighed: archive the held copies as
   `manual`, which needs a new import path and leaves the files with no URL that a run confirms.
2. **The check's counts are the old inventory's months.** C1 and C2 count the 143 and 142 months
   held, each read from the City's current file. The seven later files parse and release too and
   are counted apart. Weighed: count every indexed edition, which makes the design's numbers
   false on the day the City posts a month.
3. **Lanes from extents, chosen by the layout.** Weighed: change `lanes_from_values` for every
   table, which puts the five released datasets at risk for nothing.
4. **A displaced cell joins the valued row that is blank there.** Weighed: one reviewed record
   for each of the 68 lines, and an orphan finding that blocks 64 editions.
5. **The 11 damaged School pages are read by OCR.** Weighed: join split words from the text
   layer, which reads six pages at best, and publish the cells blank.
6. **`#VALUE!` and `#REF!` are not applicable, as decision 15 makes `#DIV/0!`.** Weighed: an
   `Unreadable` cell that a reviewed reading of no value accepts, which records a reading for a
   cell the page prints plainly.
7. **A dash or an `N/A` is a row with no value.** A dash under a `DashRule` of zero publishes 0.
8. **The General Fund and PICA total is checked against its lines, and a line with no value is
   left out.** It is the one sum that leaves all 69 old residuals. Weighed: the sum of the
   printed subtotals, which leaves 24 of them, a dash of zero on every column, which is false
   under the BIRT subtotals of fact 8 and leaves August 2026 needing no rule, and a `DashRule`
   for each edition with a record, which leaves the sums of the other editions unevaluated.
9. **The dash of SALE OF ASSETS in June 2020 is zero.** Two printed year-to-date cells give it.
   Weighed: a subtotal sum that leaves every dash out, which is false under fact 8.
10. **The vertical sums leave `remaining` out.** It is no sum of the page where a block prints
    its budget on the subtotal alone (fact 7). `remaining_parking` and `remaining_budget` still
    read the column. Weighed: keep it as section 5.3 has it, with 66 more acknowledgments, and
    leave `increase` out too, which removes 93 second failures and no check of a first one.
11. **F015 and F022 go to step 10.** They name realty transfer and VAL pages.

## What the release changes

The release adds two datasets, `collections_city` and `collections_school`: 147 City and 145
School editions if each of the seven later files parses. It changes and removes no row of the
five datasets of release `2026.12.30` (359,460 rows), and the dry run must show that. S9-C
changes kit code that those datasets run through, so the root also compares the label, period,
proof and reading columns of each of their planned rows with the release and finds no change.
`docs/evidence/step-09/release-diff.md` of S9-E lists the count of added rows for each dataset
and edition, and the root publishes only that diff. The differences from the old release
`2026.08.02` are listed in `docs/evidence/resolved/`, each with its page.

## Codex review

`.codex-review/step-09-plan-92722858.md` has 15 findings. Each was confirmed, by the root or by
the lines it quotes, and none is dropped. Where each is answered:

1. S9-D owns the migration modules, the full path and `--reviewed-by`.
2. Facts 6 to 9, `PlusLines` and call 8.
3. The dash rule's path in S9-C, and the test of N2.
4. `Uncaptioned.CONTINUE` in S9-C, with July 2024 among the fixtures.
5. `remaining_parking` from July 2023 only.
6. The School table is declared from its own pages, in S9-E.
7. The OCR order of S9-E, where the two School records become no acknowledgment.
8. The year of a month stays its calendar year, and each derived column names `dated_by`.
9. Fact 5, and C3 pins all 96 cells with a test that loses one.
10. The join of S9-C, the design's `attach_stacked_labels(raws)`, and the lower edge in C5.
11. N1 compares every cell of every fixture page with a labeled file.
12. `core/checks/series.py` in S9-D and S9-E.
13. Decision 15, and call 6 for the two other words.
14. P2 names the three held gates, and the root compares four more columns.
15. "Needs his go" names the variables, the commands and the subscription.

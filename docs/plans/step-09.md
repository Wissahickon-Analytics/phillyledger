# Step 9: monthly City and School collections

Piece 6 of `docs/queue.md`, on the full track, under the standing go and the lighter review rule
of December 29, 2026. The step's check, as design section 15 words it: "143 City and 142 School
editions parse. The 74 numeric records are re-keyed and all used. August 2026 needs one
`DashRule`. Stacked labels join only inside the 2014 window; a test page from 2016 with the same
shape gives an orphan finding."

The plan was written on `main` at `1d7c0cc`, with release `2026.12.30` live. Every number below
was measured in the Plan run unless the sentence says guess. The probes read the old repo's
copies with this repo's `PdfPlumberReader`, and they are throwaway scripts that no pull request
keeps.

## What the look found

1. **The files.** `../gov-budget-data/data/phila/collections/monthly-city` holds 143 PDFs, July
   2014 to May 2026 with no month missing, 143 distinct sha256, 15,642,855 bytes.
   `monthly-school` holds 143 PDFs of the same months, 6,502,472 bytes, and 142 distinct sha256.
   The extra School file is `2015_12.pdf`. It is byte for byte `2014_12.pdf` (sha `19234b1f…`,
   MSCH-Q01), so the real School report of December 2015 is not held. The archive holds none of
   these files.
2. **No scan.** All 286 files read with no error. Every one of the 607 City pages and 161 School
   pages has 60 words or more, and no word holds `(cid:`. City: 17 files of 6 pages (July 2014 to
   November 2015), 125 of 4, and `2022_09` of 5, whose page 3 gives no row.
   School: 18 files of 2 pages (July 2014 to December 2015, the duplicate included) and 125 of 1.
   The dossiers say 4 pages and 1 page for every edition. Page sizes run from 612 x 792 to
   3046 x 2354 points, so every tolerance is relative to the glyphs.
3. **The held bytes are the City's, where a run can tell.** The old repo recorded the City's URL
   of 46 editions (July 2024 to May 2026). The Wayback index holds a capture of 18 of those URLs,
   all City files, and the SHA-1 of the held copy is a capture's digest for all 18. No held copy
   differs from a capture. The other 28 have no capture, and the 239 editions before July 2024
   have no recorded URL. Where a file names its producer, as 108 City and 110 School files do,
   it is Excel, Acrobat, PDF Complete, Microsoft Print To PDF or, once, macOS, and never a tool
   that rewrites a PDF.
4. **August 2026 is not held.** The old repo's folders end at May 2026. Its layout file
   `config/layouts/collections-monthly-city-2026-08.yml` names the City file of August 2026 by
   sha `83ad2f82…`, and no file with that sha is in its data folders. So the dash of August 2026
   could not be probed. What the plan knows of it is the old file's 63 records.
5. **The old records.** `collections-monthly.yml` holds 74 `numeric_discrepancy` records of the
   City table with 96 residual cells, 52 of them on the General Fund and PICA total, and 2 of
   the School table (`2016_04` and `2016_11`, both on the Use and Occupancy total). The August
   2026 file holds 63 `uncheckable_source_presentation` records of the City table, and the common
   file holds one of the School table. The 74 of the check are the City's.
6. **The stacked window is July 2014 to November 2015, in both tables.** In those 17 City
   editions every label prints on a line of its own above its amounts: 1,161 amount-only lines,
   each under a line with no amount. The 17 School editions have 288, each the same way. A label
   of two lines puts its second line on the amounts' line. The dossiers name only Grants,
   Community Development and some BIRT labels (MCITY-Q20, MSCH-Q30).
7. **Real pages after the window print amount-only lines too.** 48 City editions (December 2015
   to January 2020, and July 2023) hold 52 of them, and 16 School editions (January 2016 to April
   2017) hold one each. They are cells of a labeled row that print 6
   to 8 points off its line in the five lines the run printed.
   On page 4 of January 2016 the line `11,065,000 605,713` sits above `HOSPITALITY TAX`, whose
   budget and month cells are blank. On the School page of January 2016 the last three cells of
   `LIQUOR SALES TAX: PRIOR` print 7 points below it. A rule that joins such a line to the one
   neighbor row that prints nothing in its lanes takes 43 of the 52 City lines, to the row
   below, and 16 of the 16 School lines, to the row above. Nine City lines fit neither neighbor:
   a `- <amount>` line on page 4 of `2016_03` to `2016_06` and of `2016_08`, a twin without
   commas in July 2017, and three the run did not print. `(359,304,205)` of July 2023
   (MCITY-Q29) should be one of the three, since both its neighbors fill its lane. No dossier
   names the other 67 lines.
8. **Lanes.** `lanes_from_values` as built gives the printed columns on 126 of 607 City pages
   and 52 of 161 School pages, since a dash or an `N/A` ends up to 10 points right of the
   numbers of its column. Under the extents rule of S9-C every one of the 286 files gives one
   lane count on all its pages (City: 9 in 98 files, 10 in 40, 13 in 4, 8 in 1; School:
   10 in 105, 11 in 30, 13 in 3, 9 in 4, 8 in 1). Of the rows that fill every lane, 9,265 City
   rows and 1,932 School rows have their words in lane order, and 7 School rows on 5 pages do
   not. No City row disagrees.
9. **Overprint.** City: 33 twins without commas in 6 files, 22 twins of the same text in 4, and
   4 welded copies in 3. School: 3, 33 and 5. Four City cells keep a twin that drops the decimal
   point (`134.09%` over `13409%`), which the sketch of `dedupe_overprint` does not name
   (MCITY-Q18).
10. **Eleven School pages have a broken text layer.** `2016_02`, `2016_04`, `2016_06`, `2016_09`,
    `2016_10`, `2016_11`, `2017_02`, `2017_05`, `2017_06`, `2018_04` and `2018_05` split or fuse
    their amounts (`638,5` and `11,024`; `6,962,27288.46%`), 206 cells in all. On five of them
    (`2017_02`, `2017_05`, `2017_06`, `2018_04`, `2018_05`) 91 cells hold two amounts of
    different columns under the extents rule, and the kit's rule and a rule of right edges
    give other lane counts again. The page image is clean: a render of
    May 2017 at 110 dpi reads without effort (MSCH-Q25, Q26, Q29).
11. **Eras by captions.** `NET ACCRUALS` prints in the City reports of June 2020, 2022, 2024 and
    2025 and in the School reports of June 2020, 2024 and 2025, each with 13 lanes. Every other
    June prints the ordinary grid. `REVISED` prints in 35 City and 31 School editions. The
    dossiers call every June a close page (MCITY-Q16, MSCH-Q13).
12. **The June close order.** Page 4 of June 2025 prints budget, revised, month, month prior,
    year to date before accruals current then prior, net accruals current then prior, year to
    date current then prior, increase, remaining, percent. The sketch of section 5.3 has another
    order. The other three City Junes were not read.
13. **Error words.** The City pages print `#DIV/0!` nine times, `#VALUE!` twice and `#REF!` once,
    in 7 editions (`2016_03`, `2020_01` to `2020_03`, `2024_11` to `2025_01`). The School page of
    July 2020 prints `#DIV/0!` twice. `has_values` takes none of them for a value
    (`docs/plan-notes.md`).
14. **The old release.** `../gov-budget-data/artifacts/exports` holds 143 City and 143 School
    edition folders. `docs/evidence/baseline/` holds no file of these two tables yet.
15. **Not read.** The City's listing pages of the two series, the June to November 2026 files,
    the 63 August records against their page, and design sections 6.1 and 7.1 for the two
    tables' row keys.

## The check, clause by clause

| # | Clause | Pull request | Test that proves it |
| --- | --- | --- | --- |
| C1 | 143 City editions parse | S9-D | `test_each_inventoried_city_edition_parses` in `tests/test_held_reports.py` (reads the bucket, skips in CI, the owner of the pull request records the run), `test_each_city_fixture_parses` in `tests/test_collections_city.py`, and `test_the_city_inventory_holds_143_editions_each_indexed_once` in `tests/test_archive_inventory.py` (S9-B) |
| C2 | 142 School editions parse | S9-D | the same three for the School table, in `tests/test_collections_school.py`, with 142 |
| C3 | The 74 numeric records are re-keyed and all used | S9-D | `test_the_74_numeric_records_are_rekeyed_and_each_is_used` in `tests/test_collections_acks.py` |
| C4 | August 2026 needs one `DashRule` | S9-D | `test_august_2026_passes_with_its_one_dash_rule` and `test_august_2026_blocks_without_it` in `tests/test_collections_city.py` |
| C5 | Stacked labels join only inside the 2014 window | S9-C | `test_stacked_labels_join_on_the_page_of_november_2015` and `test_no_label_joins_on_the_page_of_december_2015` in `tests/test_collections_common.py` |
| C6 | A test page from 2016 with the same shape gives an orphan finding | S9-C | `test_the_stacked_page_dated_2016_gives_an_orphan_finding_for_each_amount_line` in `tests/test_collections_common.py`: the words of November 2015 under an edition of November 2016 |
| P1 | From the head of section 15: every cell is compared with the pinned old release, and every difference is resolved on the page | S9-D | `test_every_cell_of_the_two_tables_matches_the_old_release` and `test_the_baseline_is_the_pinned_old_release` in `tests/test_collections_names.py` |
| P2 | From the head of section 15: the whole corpus passes before the release | S9-D | `test_every_edition_of_every_dataset_releases` in `tests/test_qcmr_release_plan.py`, and the recorded `datadesk check` |
| N1 | From `docs/plan-notes.md`: how lanes and cells are found is settled on word fixtures of real pages before a table module is written | S9-C | `test_every_fixture_page_binds_the_columns_its_header_prints` in `tests/test_collections_common.py`, over the pages S9-C lists |
| N2 | From `docs/plan-notes.md`: a `Dash` and an `N/A` give a release row, and `verify_cell_provenance` applies a dash rule | S9-C | `test_a_dash_and_a_not_applicable_cell_give_a_row_with_no_value` in the test file of `core/release/rows.py`, and `test_provenance_applies_the_dash_rule` in `packages/datadesk/tests/core/test_provenance.py` |
| N3 | From `docs/plan-notes.md`: the June 2020 School page prints the PILOT row under another label (MSCH-Q23) | S9-D | `test_june_2020_keys_the_misprinted_label_to_pilot` in `tests/test_collections_school.py` |

A test file is in the repo's `tests/` folder unless its path says otherwise.

## Pull requests

One GitHub stack, `step-09`, built with `gh stack`. Each layer builds on the one below.

**S9-A, `step-09/a-plan`.** This file.

**S9-B, `step-09/b-archive`. The two series in the archive.** Builds on S9-A.
- The root first reads the City's listing pages in the browser and saves nothing. It writes the
  list of files, with each name, URL and size, into the one ask of "Needs his go".
- `core/listings/phila_documents.py`, the listing parser of design 12.3, and the branch of
  `core/listings/__init__.py` that now refuses the shape. Two title rules, `collections_city_title`
  and `collections_school_title`, and `confirm_period` for a month. If a series has more than
  one listing page, `fetch_command` reads each where it now reads one.
- Two `[[source]]` entries in `data/catalog.toml`, series `collections_city` and
  `collections_school`. An edition is one month, stage `none`.
- After his go the saved folders `phillyledger-held/collections-city` and `collections-school`,
  then `datadesk fetch collections_city --saved` and the same for the School series, and the
  index lines.
- `docs/evidence/inventory/collections_city.tsv` and `collections_school.tsv`: the sha256, month
  and size of each of the 143 and 142 held files, with the City's sha beside it. A file the City
  now serves with other bytes is listed with both shas and read on the page in S9-D.
- Files: `packages/datadesk/src/datadesk/core/listings/`, `core/fetch.py`, `core/catalog.py`,
  `core/periods.py`, `shell/run_fetch.py`, `shell/cli.py`, `data/catalog.toml`,
  `data/index.jsonl`, their tests, `tests/test_archive_inventory.py`, `docs/evidence/inventory/`,
  `docs/design.md`, `docs/deviations/step-09.md`, `CLAUDE.md` (the `fetch` line and the held
  folders).

**S9-C, `step-09/c-cut`. How a collections page is cut.** Builds on S9-B.
- `checkedtables.columns.lanes_from_extents(lines) -> tuple[Lane, ...]`. A cell run is a run of
  `_seeds`. The runs that hold a digit are joined into spans wherever they overlap on x. A run
  of a dash or an `N/A` widens the span it touches within one glyph and makes no lane alone. A
  lane runs from the right edge of the span before it to its own right edge, so `cut_line`
  stays as it is.
- `Layout` gets one field, `lanes: Callable[[Sequence[Line]], tuple[Lane, ...]]`, with
  `lanes_from_values` as its default, and `cut_pages` calls it. No built table changes its
  layout, so no cut of the five released datasets changes.
- A spreadsheet error word (`#DIV/0!`, `#VALUE!`, `#REF!`) is a value word in `lines.py` and
  lexes `Unreadable`, so its row is a row and the cell blocks until a record reads it. It takes
  a reason the pinned list already has, or a new one with the pin test and the design in this
  pull request (hard rule 6).
- `core/tables/collections_common.py`: `dedupe_overprint` with the twin that drops the point,
  `attach_stacked_labels(raws, period)`, which joins only inside `STACKED_LABELS` and takes every
  word of the label line as the label, `join_displaced_cells(raws)` by the rule of fact 7,
  `caption_year_findings` and `money_measures`. Outside the window an amount-only line that no
  neighbor takes is the BLOCK finding `orphan_amounts`.
- The release row of a `Dash` and of an `N/A` (`value` empty, `printed`, `mark_meaning`) in
  `to_release_rows`, and the dash rule in `verify_cell_provenance`, with the signature of
  design 3.2.
- Word fixtures of at most 40 pages: the first and last month of the window, December 2015,
  one page with a displaced cell of each table, the 2016 pages with overprint, one page for each
  lane count and caption set of fact 8, the four City and three School close pages, July 2023
  page 4, one page for each error word, and June and July 2020 of the School table.
- Files: `packages/checkedtables/src/checkedtables/columns.py`, `pipeline.py`, `lines.py`,
  `lex.py`, their tests and the shape and pin tests,
  `packages/datadesk/src/datadesk/core/tables/collections_common.py`, `core/release/rows.py`,
  `core/release/provenance.py`, their tests, `packages/datadesk/tests/fixtures/words/`,
  `tests/test_collections_common.py`, `docs/design.md` (sections 3.1, 3.2 and 5.3),
  `docs/deviations/step-09.md`, `docs/evidence/dossiers/MCITY.md` and `MSCH.md`,
  `docs/evidence/quirks.tsv`, `docs/evidence/coverage.tsv`, `docs/plan-notes.md`.

**S9-D, `step-09/d-tables`. The two tables, their records and the release.** Builds on S9-C.
- `core/tables/collections_city.py` and `collections_school.py` as section 5.3 gives them, with
  the eras of fact 11, the June order read from all four City close pages, and each caption
  regex matched on the first line of its caption (F042). Their row schemas, with the label of
  MSCH-Q23 bound to its edition, and their vocabulary declarations ported from
  `docs/prototype/vocab/`. F025 and F026 are fixed in `checkedtables/rows.py` with a test each.
- Records in `data/records/` and `data/acks/`: the one City `DashRule` of August 2026 and the
  School one, the `DROP_LINE` note of July 2023, a record for each orphan line the rule leaves,
  a reviewed reading of no value for each error word, and the word source of the 11 School
  pages. `datadesk acks migrate ../gov-budget-data/config/layouts/collections-monthly.yml`
  proposes the acknowledgments of the 74 City and 2 School records. `gpt-6.3-astra` checks each
  against its page before it goes in.
- `docs/evidence/baseline/collections_city_2026.08.02.tsv` and `collections_school_2026.08.02.tsv`
  from the old release under its manifest's sha, and `docs/evidence/resolved/` with each
  difference and the page that settles it.
- Two `[[dataset]]` entries, `collections_city` and `collections_school`, and the two tables in
  `TABLES` of `core/tables/catalog.py`.
- `docs/evidence/step-09/release-diff.md`: the dry run's diff, as "What the release changes"
  says.
- Files: `packages/datadesk/src/datadesk/core/tables/`, `core/rowschemas.py`, `core/vocab.py`,
  `data/rows/`, `data/records/`, `data/acks/`, `data/registry/`, `data/catalog.toml`,
  `packages/checkedtables/src/checkedtables/rows.py`, the tests the table names,
  `packages/datadesk/tests/fixtures/words/`, `docs/evidence/`, `docs/design.md`,
  `docs/deviations/step-09.md`, `docs/progress.md`, `docs/queue.md`, `docs/followups.md`,
  `docs/plan-notes.md`, `CLAUDE.md`.
- If this layer's diff passes 4,000 lines apart from fixtures and data, the root splits it into
  the City table and then the School table with no new plan.

## Risks

1. **The listing's shape is a guess.** The plan did not read the City's pages for these series.
   If they are not document pages that `phila_documents` can parse, S9-B says so before it asks.
2. **A file the City replaced.** Where the City's bytes differ from the held copy, the old
   release's cells and the old records may not hold for it. S9-D reads the page (MCITY-Q53).
3. **A record that finds no failure.** A re-keyed record is used only when the new parse fails
   the same check by the same residual (MCITY-Q40 to Q45). One that is not used is a finding on
   the page, and clause C3 is never reworded (hard rule 2).
4. **The August dash.** One `DashRule` must cover what 63 old records covered, on a page this
   plan did not see (MCITY-Q33, VAL-Q47). If the page needs two rules, the check's word "one"
   fails and the run stops under stop 3.
5. **Displaced cells.** `join_displaced_cells` moves a word to a row by position. A wrong join
   publishes a number in the wrong row. It joins only when exactly one neighbor is blank in
   every lane of the line, and the sums of the row's block check the result. Nine lines already
   fit no neighbor (fact 7).
6. **A column with no number.** The extents rule gives a column that prints only dashes no lane,
   so its caption is not bound and the page blocks (QCASH-Q35). No held page did this.
7. **The 11 School pages.** Without OCR, five of them bind too few columns and their editions
   do not parse, so C2 fails.
8. **Memory.** A `datadesk release` dry run holds 6 GB or more. One heavy run at a time, and the
   gates in shards.

## Needs his go

1. **One download, in one sitting.** Source: the City's listing pages of the two series on
   `phila.gov`, read through the browser as the 19 books were on December 12, 2026. Files: the
   listing pages and every PDF they list. That is the 285 held editions, the School report of
   December 2015 if the City lists it, and each month after May 2026. The held copies are
   15.6 MB for the City and 6.5 MB for the School District, so the whole is about 23 MB. The
   names of the 46 newest follow `City-revenue-collections-<Month>-<Year>-report.pdf` and
   `School-District-revenue-collections-report-<Month>-<Year>.pdf`. The exact names, URLs and
   sizes of the rest are not known until S9-B reads the listing, and the root sends that list
   with the ask. The step needs at least the City and School files of August 2026.
2. **Textract: 11 pages.** Page 1 of the School reports of fact 10. The root asks when S9-D has
   declared them and `datadesk ocr` lists that count (stop 1). The price was not looked up.
3. **No other spend, and no change to `../gov-budget-data`.**

If he wants no download of the old months, the held copies are good enough to archive by hand:
18 of 18 that a run can test are the City's bytes (fact 3). That route still needs the listing
pages for each URL and title, and the files after May 2026.

## Calls the owner may overturn

1. **Archive from the City, not from the old repo's copies.** Every index line so far is `via`
   publisher or wayback with the City's URL and title. Weighed: archive the held copies as
   `manual`, which needs a new import path and leaves 239 files with no URL that a run confirms.
2. **The check's counts are the inventory's.** C1 and C2 count the 143 and 142 held files by
   sha. A month after May 2026, and a real December 2015 School report, parse and release too
   and are counted apart. Weighed: count every indexed edition, which makes the design's numbers
   false on the day the City posts a month.
3. **Lanes from extents, chosen by the layout.** Weighed: change `lanes_from_values` for every
   table, which puts the five released datasets at risk for nothing, and seed the kit's rule
   with numbers alone, which gives page 4 of 20 City editions one lane more than their other
   pages.
4. **A displaced cell joins the row that is blank there.** Weighed: one reviewed record for each
   of the 68 lines, and an orphan finding that blocks 64 editions.
5. **The 11 damaged School pages are read by OCR.** Weighed: join split words and drop
   fragments from the text layer, which reads six pages at best and adds a third join to
   `lex_cell`, and publish the cells blank.
6. **An error word publishes no value.** `#DIV/0!` is printed text and no number, so the cell
   is blank with its printed text kept. Weighed: drop the row's cell with no record.
7. **A dash or an `N/A` is a row with no value.** As `docs/plan-notes.md` gives it. A dash
   under a `DashRule` of zero publishes 0.
8. **F015 and F022 go to step 10.** They name realty transfer and VAL pages. The lane rule of
   S9-C is their base.
9. **`value_year` of a month is its fiscal year.** S9-D reads design 7.1 and decisions 27 and 28
   first and records the choice.

## What the release changes

The release adds two datasets, `collections_city` and `collections_school`. It changes and
removes no row of the five datasets of release `2026.12.30` (359,460 rows), and the dry run must
show that. `docs/evidence/step-09/release-diff.md` of S9-D lists the count of added rows for each
dataset and edition, and the root publishes only that diff. The differences from the old release
`2026.08.02` are listed in `docs/evidence/resolved/`, each with its page.

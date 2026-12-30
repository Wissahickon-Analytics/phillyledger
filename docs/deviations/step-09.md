# Step 9: deviations from the design

What step 9 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact numbers refer to
`docs/plans/step-09.md`, and tests are in `packages/datadesk/tests/` unless a path says otherwise.

- **The catalog names a file whose title is wrong** (December 30, 2026, S9-B). The FY2015 and the
  FY2016 School page both list one file as December 2015, and its page 1 prints December 2014
  (MSCH-Q01). A `[[source.mistitled]]` record gives that URL the month it prints, as
  `[[source.capture]]` already names a report that the listing lacks. Without it the FY2015 page
  gives a finding at each fetch and the file is asked for as December 2015, which its page 1
  refuses, so December 2014 is never indexed.
  `test_the_file_that_two_pages_title_december_2015_is_asked_for_once_as_december_2014` in
  `core/test_watch.py` shows one request. Design sections 3.2 and 6.3.
- **One source has a listing page for each fiscal year** (December 30, 2026, S9-B). `listing_url`
  may hold `{fiscal_year}`, and `SourceEntry.listing_urls` gives a page for each year from the
  first edition to the day of the run, so July 1 needs no catalog edit. `FetchRun` holds one
  sha256 for each page. A page that does not answer 200 stops the fetch before any report. The
  design lets the current year's page be missing (`missing_ok`, MCITY-Q56), and that stays with
  `plan_listing_fetches` in step 13. `shell/test_fetch_command.py` fetches two pages, then stops
  on a missing third. Design sections 3.2 and 4.2.
- **A title that its page contradicts is skipped with a warning** (December 30, 2026, S9-B).
  `SkipReason` gets `not_a_month_of_its_page`, for a title that names no month and for a month
  outside the fiscal year in the page's URL. `plan_watch` reports it as it does
  `not_a_quarter_end`, and the other files of the page are still fetched. Its captures are now
  read once for each source, since a source may have several listings. `core/test_listings.py`
  and `core/test_watch.py` show both. Design sections 3.2 and 11.4.
- **A misprinted month is matched from a list** (December 30, 2026, S9-B). The design's
  `match_month` took a month one edit away. SEPTMEBER is two plain edits from September and SEPT
  is five, so it would have read neither of the two misprints that the saved files hold.
  `COLLECTIONS_MONTHS` names both, a new misprint is refused, and `match_month` had no other
  user and is gone. `confirm_period` confirms 285 of the 286 PDFs that the old repo holds, and
  refuses its December 2015 School file, which is December 2014's. Design section 3.2.
- **A report's month comes from its caption, and never from a sentence** (December 30, 2026, S9-B).
  The first "MONTH OF" of page 1 named the month, so a sentence above the heading could name it.
  The caption is now the one that stands before FISCAL YEAR TO DATE, as on 291 of the 292 saved
  files, and City October 2018 prints a date on a line of its own. The 292 files still confirm the
  month in the index. `test_a_sentence_above_the_caption_does_not_name_the_month` in
  `core/test_fetch.py`. Design section 3.2.
- **The core parses HTML** (December 30, 2026, S9-B). `core/listings/phila_documents.py` reads a
  listing page with `HTMLParser` of the standard library, which parses text and opens nothing, so
  `html.parser` joins the closed list of modules that `datadesk.core` imports from. Design section
  11.1.
- **The inventories hold the months that the check counts, in the columns of the QCMR's** (December
  30, 2026, S9-B). The plan asked for the later months too, for the old copy's sha256 and size beside
  the City's, and for a mark on each month whose bytes differ. The seven later files are in the index
  alone. The City's file is not the old repo's copy in nine months: City March and June 2018, June
  2021 and June 2023, and School January and June 2021, June and December 2022 and June 2023. Fact 3
  found seven of them by size, and the City gives no size for the two of 2018. Its March 2018 has 8
  pages where the old copy has 4. `checked` is blank, as in `bib.tsv`, since the owner fills it. Read
  back from the bucket, all 292 files have their indexed sha256. `tests/test_archive_inventory.py`.
- **A layout names how its lanes are found, and whether a table goes on under no caption**
  (December 30, 2026, S9-C). `lanes_from_values` makes a lane of each right edge, and a dash or an
  N/A of a collections page ends up to 5 points right of its numbers (MCITY-Q60; fact 12 says 10).
  `lanes_from_extents` joins the numbers of a column where they overlap. `Uncaptioned.CONTINUE`
  binds a page with no caption to the columns of the page before it (MCITY-Q61). A page with no
  row is a WARN there, where a table that stops gives `column_unbound`. The five released tables
  keep the defaults, and their tests pass unchanged. `test_columns.py` and `test_pipeline.py` of the
  kit. Design sections 2.1 and 3.1.
- **A dash rule's file is on a record around the rule** (December 30, 2026, S9-C). The kit's
  `DashRule` holds no sha256, since `CellRecords` holds one document's rules, so `records_for`
  could not narrow one. `DashRuleRecord` holds the sha and the rule. A sha on the kit's type would
  be a field that the kit never reads. `verify_cell_provenance` takes the rules too.
  `test_a_dash_rule_of_a_records_file_reaches_the_cell_the_check_and_the_provenance`. Design
  sections 2.2 and 3.2.
- **A dash that means zero has a proof** (December 30, 2026, S9-C). Its row gives value 0, the
  rule's id as `review_id`, and the proof of the sums that read it. Any other dash and an N/A give
  no value and proof `unchecked`. `test_a_dash_and_a_not_applicable_cell_give_a_row_with_no_value`
  in `tests/test_positions_release.py`. Design sections 2.3 and 3.2.
- **`dedupe_overprint` looks for other shapes** (December 30, 2026, S9-C). 14 saved City pages
  print twice. None prints an amount inside a label span, the design's third shape, so it is not
  built. Pieces of a number over the whole print on five of the 14 and are dropped (MCITY-Q18).
  `test_each_fixture_page_cuts_the_cells_of_its_labeled_file` in `tests/test_collections_common.py`
  holds 8 of the 14. Design section 5.3.
- **A label keeps each mark that its page prints** (December 30, 2026, S9-C). City January 2017
  paints ALLOTHERLOCALNON-TAXES over the same words with no hyphen, and dropping it lost the
  hyphen. In September and October 2014 and March 2015 the `*` of TOTAL TAX REVENUE stood alone in a
  number lane and was left a stray word. Over the 283 reports that the test's layout cuts, these four
  labels change and no other label or cell does, and no word is stray.
  `test_each_fixture_page_cuts_the_cells_of_its_labeled_file` now compares each label as printed, and
  `test_a_footnote_mark_alone_in_a_number_lane_goes_to_the_label` holds the mark, both in
  `tests/test_collections_common.py`. Design section 5.3.
- **Three more helpers of the two tables** (December 30, 2026, S9-C). `split_welds` and
  `lift_label_words` take a label off the number columns (MCITY-Q62, MSCH-Q40).
  `orphan_findings` names a line of amounts with no label. `match_rows` alone would call it
  `unknown_row` with an empty label, and may first join it to the label above. Design sections 3.2
  and 5.3.
- **A cell may hold a part of a cut word** (December 30, 2026, S9-C, 68-6). The label note rule,
  `verify_cell_provenance` and `to_release_rows` looked a word up by its ref, and the file holds
  the whole word alone. `words_of` adds the parts. `core/test_provenance.py`,
  `core/test_records.py` and `tests/test_positions_release.py`. Design section 3.2.
- **`money_measures` has no `prior_year_budget`** (December 30, 2026, S9-C). No saved page prints
  that column of the design's City era, so an era that declares it raises `KeyError`.
  `test_a_column_that_neither_table_prints_has_no_measure`. Design section 3.2.
- **The fixtures hold one page of each June close** (December 30, 2026, S9-C). The plan lists each
  close page, the 2016 pages with overprint and page 4 of June 2023. The close pages alone are 19,
  which the limit of 48 does not hold. The old repo's June 2023 is not the City's current file (fact
  3). Four 2016 pages with overprint are left out too, each with a shape that a held page prints. The
  run over the 285 files cuts them all.

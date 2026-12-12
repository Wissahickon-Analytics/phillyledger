# Step 7: deviations from the design

What step 7 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact, shape and answer numbers refer
to `docs/plans/step-07.md`.

- **Four decisions on the older editions** (December 5, 2026, the Plan run). The check of
  step 7 counted 75 editions before FY2026 Q4 and a whole report for FY2009 Q4 were known. The
  City's feed lists no report for June 30, 2009, and the Wayback Machine holds the City's file
  (fact 2). The owner chose "Index it: 76 and 75 (Recommended)" (answer 3, decision 29), so
  the check now reads "76 editions parse and 75 release". In the old repo's Textract responses,
  322 of 16,532 number words are under the confidence floor (fact 12), and design section 9
  has the owner write each reading. He chose "Agent reads, you check (Recommended)" (answer 4,
  decision 30). Decision 13 lets no reading change a digit (fact 20), and for a cell whose
  crop shows other digits than Textract read he chose "No value for that cell (Recommended)"
  (answer 5, decision 31). FY2021 Q1 prints Office of Education's June 30, 2020 counts as the
  prior year of Office of Children and Families (fact 22). Asked about every such cell from
  FY2008 to FY2021, he answered "Leave them out" (answer 6, decision 32), as decision 23 did
  for 36 cells. This pull request changes design sections 15 and 16. The pull requests that
  build these, S7-A, S7-C, S7-E and S7-F, change sections 2.2, 3.2, 4.2, 6.3 and 9.
- **S7-A loads the word source records in the shell and holds them to the index** (December 5,
  2026, S7-A). Shape 1 puts the records in `data/records/<series>/<stem>.toml` and
  `load_records` in `datadesk.shell.loaders.records`. Design section 3.2 gave it
  `load_records(texts)` with a tuple of findings. It now takes the index too and returns
  `RepoRecords | Refused`, because shape 1's refusal needs the index. Once the index holds a
  record's file, or the edition its records file names, the file must be a version of that
  edition, and before then the record waits. The build chose four more refusals: a sha indexed
  under another edition, two word sources of one file, a missing records folder, and an array of
  a kind whose reader has not landed. `RecordsFile` keeps the stem of each file, and
  `EditionKey.stem` replaces `_fixture_stem` of `shell/cli.py`. `EditionRecords` holds
  `word_sources` alone, and each other kind joins with its reader at S7-D, S7-E and S7-G.
  `test_load_records_refuses_a_word_source_it_cannot_use` and the two tests after it show each
  refusal on built texts. Design sections 2.2, 3.2, 4 and 12.3.
- **The catalog names the Wayback capture of FY2009 Q4** (December 5, 2026, S7-A). Shape 2
  gives a `[[source.capture]]` four fields. The build made `Capture` refuse a `period_end` that
  ends no quarter and a `url` that does not give a capture's bytes, and gave it the edition of
  `quarter_ending`, which moved `QUARTER_ENDS` from `listings/titles.py` to `core/periods.py`.
  `plan_watch` asks for a capture only when its edition is on or after the floor and no kept
  link names it. The public CDX index, read with `curl` on December 5, 2026, gives the City's page
  `http://www.phila.gov/finance/reports-Quarterly.html` one capture in December 2010,
  `20101223203003`, which `found_on` names, and gives the PDF's capture `20101001204248` the
  SHA-1 of the saved file. No listing gives the file a title, and the 2010 page lists it under
  "06/31/2009" (fact 2), so the catalog's title is written in the feed's form, "Quarterly City
  Managers Report - June 30, 2009". Design sections 3.2, 4.2 and 6.3.
- **A scan skips its cover only by the records file of its own edition** (December 5, 2026,
  S7-A). Shape 3 lets a new sha that a `WordSourcePlan` gives to OCR whole skip
  `confirm_period`. `plan_fetch` reads the records of the request's edition alone, by its stem,
  so a record filed under another edition cannot index a scan under the listing's edition before
  the loader can see the mistake. `plan_fetch` takes the records as a fourth argument, and
  `run_fetch` passes the snapshot's. The dry run on the saved folder, an in-memory store and a
  copy of the checkout added 56 lines, 26 of them with no printed period, and refused FY2027 Q1
  as `period_unreadable`. Design sections 3.2 and 6.3.
- **The older reports are the City's files** (December 5, 2026, S7-A). Design section 6.3 said
  the whole documents come from the owner's copies, and none of his 55 copies has the City's sha
  (fact 3). The row now says the City's current files and one capture, and the step's list in
  section 15 drops "The owner's" before "whole reports". The check of section 15 is unchanged.
- **The size of the records modules** (December 5, 2026, S7-A). Counted as design section 12
  counts, `shell/loaders/records.py` holds 97 lines and `core/records.py` 102. The estimate of
  `core/records.py` included its TOML loaders, so it gives up the 97 the shell module holds, and
  the totals of section 12.4 keep their lines with one more module.
- **The reader reads a page whose glyphs mostly run sideways in its upright frame** (December 5,
  2026, S7-B). Shape 4 gives the turn for glyphs that run up the page, as on the 40 sideways P-1
  pages (fact 7). The build gives glyphs that run down the page the mirror turn, a quarter turn
  counterclockwise from `/Rotate`, and holds both on built pages. No page of the 76 indexed
  reports has a majority of such glyphs, so no published value rests on that choice. The reader
  builds pdfminer's page again with `/Rotate` set to the frame, which pdfplumber and pdfminer
  both read, and `render` turns pdfium's image to the same frame. So `render` now refuses a
  rotation that is not an integer, as `words` does. `page1_text` keeps its reading, since no page
  1 of the 76 reports has most of its glyphs turned. `WORDS` is 2, and each of the 56 fixtures
  differs from its form at `f0dfe48` in the tool string alone. The old backend's
  `dominant_sideways_turn` asked for 80 percent of the glyphs and turned each box itself, and
  the build follows shape 4 instead.
  `test_no_page_of_an_indexed_qcmr_report_has_near_half_its_glyphs_run_one_way_sideways` finds
  no page of the 76 held reports with between a quarter and three quarters of its glyphs running
  one way sideways. The count that the pull request records gives 0.9 percent as the highest
  share on a page that keeps its `/Rotate`, and 85.4 percent as the lowest on a page that turns.
  Design sections 2.1, 4 and 11.5.
- **The band of Table P-1 is TABLE P-1 in capitals, as whole words** (December 5, 2026, S7-C).
  Shape 5 as planned. Once S7-B reads the sideways pages upright, pages of FY2015 Q1 to FY2017
  Q3 that are not the table print `Table P-1` in their band (fact 9), and `_is_p1` upper-cased
  the band. A band of `TABLE P-10` also passed (F067).
  `test_only_a_band_that_prints_table_p_1_in_capitals_as_whole_words_names_the_table` adds a
  page of each kind to the grid of FY2026 Q4, and `test_each_held_report_parses_whole` parses
  the 50 whole text reports with one run each. Design section 5.1.
- **Each P-1 grid page's title is held to its edition** (December 5, 2026, S7-C). Shape 3's
  rule, in `_title_findings`. The build reads the title from each cut page's header lines and
  chose that a page printing no date, or no FISCAL YEAR heading, gives no finding of its own:
  the cover confirmed the period at fetch, and `period_unconfirmed` covers a file whose cover
  confirmed none. FY2020 Q2 prints `ENDINGDECEMBER` as one word, so no space need follow
  ENDING. All 100 grid pages of the 50 text editions print both the date and the two headings,
  and the tests plant another date and another year on FY2026 Q4, FY2020 Q2 and FY2014 Q3.
  Design section 5.1.
- **The rows file and the registry hold the 50 text editions** (December 5, 2026, S7-C). Shape
  6 for FY2014 Q3 to FY2021 Q4. A row that FY2014 Q3 prints starts open, so a scan has the rows
  of FY2014 Q3 until S7-F narrows them. Ten departments join under the old registry's ids, a
  respelling at a fiscal year's start is a name with years, and the names `Streets` and
  `Commerce` take years (fact 10). No page settles four calls, so the build took the old
  registry's reading (`../gov-budget-data/config/entities.yml`): `Streets - Transportation` is
  a department of its own, `phl_dept_streets_transportation`, and not the Streets department;
  Community Schools and Pre-K, Office of Education and Office of Children and Families are
  three entities, and the Office of Education of FY2020 is the one of FY2025; the Office of
  Planning and Development and Planning & Development, which FY2018 prints side by side, are
  two; and the five departments that end at FY2018 Q4 are each their own. The long copy of the
  rows file at 9c9b203 and its test go, as the short-forms note asked. The four paired-fixture
  tests of clause C6a, the label tests over the 100 grid pages, and
  `test_the_gate_passes_for_each_of_the_30_older_text_editions_with_no_acknowledgment` show
  it. Design sections 5.1 and 7.2.
- **Two withheld records for decision 32** (December 5, 2026, S7-C). In each FY2020 edition
  Office of Education prints the June 30, 2019 counts of Office of Community Schools and Pre-K
  as its prior year, 32, 0 and 32, and in each FY2021 edition Office of Children and Families
  prints the June 30, 2020 counts of Office of Education, 40, 0 and 40 (fact 22). The pages
  show no other such cell: the prior year of Streets in FY2018 is the sum of the two rows the
  group joins, its own scope, and every other new row of FY2014 Q3 to FY2021 Q4 prints a prior
  year of 0. The two records leave out 24 cells. The four tests of
  `tests/test_positions_release.py` that name Community Schools, Children and Families and the
  40 show it. Design section 5.1 is unchanged, since decision 23's records already have the
  shape.
- **A scan skips its cover only with no compared source** (December 5, 2026, S7-C, follow-up 6
  of pull request 82). `_scanned` in `core/fetch.py` let a whole-file OCR record with a
  compared source skip `confirm_period`, and shape 7 defines a scan as a record with no
  compared source. A fifth case of
  `test_a_sha_that_no_word_source_gives_to_ocr_whole_still_needs_its_cover` holds it. Design
  section 6.3.

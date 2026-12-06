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
- **An OCR page's words carry a confidence and no style** (December 5, 2026, S7-D, the plan
  note "What an OCR word carries"). `Page` refused an OCR confidence on a text layer page but
  took an OCR word with no confidence or with `bold` set. Textract gives a confidence for every
  word and reads no font, so `Page` now refuses both. The two property tests that drew such
  words now draw OCR words with a confidence and no style. `test_an_ocr_page_refuses_a_word_with_no_confidence_or_with_a_style`
  shows it. Design section 2.1.
- **The envelope of an archived Textract response and its key** (December 5, 2026, S7-D, shape
  7). A response names no file, page or page size (fact 19), so `ocr_envelope` writes one JSON
  object, keys sorted and in ASCII, with the file's sha, the page, the config, the turn, the
  page's width, height and rotation in the frame of the image, the response as text and the
  sha256 of its bytes. The rotation is beyond the plan's list, so an OCR page's `rotation`
  states its frame as a text page's does. The key is `ocr/<sha>/<page>/<hash>.json`, where the
  hash is the sha256 of the JSON list of the config and the turn, so a corrected turn gives a
  new key and never reuses a response to a sideways image. The config,
  `textract:AnalyzeDocument;FeatureTypes=TABLES;image=png;dpi=300`, names no library version
  and no region: a response is asked for once, so a new pdfium must not orphan the paid
  envelopes, and the region is read only with `--spend`, while the plan is printed without it.
  The adapter keeps the body botocore hands its `before-parse` event, so the sha256 is of the
  bytes Textract sent. The tests of `packages/datadesk/tests/core/test_ocr.py` and
  `test_analyze_asks_for_tables_on_the_png_and_returns_the_bytes_textract_sent` show it.
  Design sections 3.2, 4 and 10.
- **A box in page points, from the image's fractions** (December 5, 2026, S7-D). The page is
  drawn upright before Textract reads it, so a `BoundingBox` is a fraction of the upright
  image, and a word's box is each fraction times the envelope's width or height, which
  `render` gives in the frame it drew. The turn enters through that frame and the size, and no
  box is turned after the read. `test_each_word_block_gives_one_word_in_page_points` holds it
  for any box. Design section 3.2.
- **A scan's words reach the parse through the word cache** (December 5, 2026, S7-D). The plan
  gives each declared page of a scan one cache entry, under `ocr_word_key`, whose tool string
  names the config, the turn and `OCR_WORDS`, and `decode_ocr` fills it from the page's
  envelope once. So `merged_document` joins a scan's pages as it joins a text layer's, and a
  check reads no envelope from the bucket after the first, where decoding on each run would
  read 52 envelopes from R2 each time. An envelope its page refuses is an `IntegrityError`.
  The plan's "one word job for its declared pages" is one entry for each page, so a fixture of
  one page and the parse share it. `test_a_scan_is_read_from_its_archived_responses_alone`
  shows it. Design sections 3.2, 4 and 10.
- **A missing envelope stops its own edition with `ocr_missing`** (December 5, 2026, S7-D,
  shape 7). Design section 4.4 had `run_parse` return `OcrNeeded` and stop every edition, which
  section 4.5 and the Codex review of November 22, 2026 do not allow. `plan_parse` now gives
  each table of such a scan a `ParsedDocument` whose result is the new `Waiting`, and
  `check_all` gives it BLOCK `ocr_missing` for each page with no envelope. Its edition's records
  and the withheld cells that name it are not held to it, since no parser ran that could use
  them, so no `unused_record` of its own stands beside `ocr_missing`. A scan whose words were
  read counts its OCR word source as used. `OcrNeeded`, `OcrPlan` and `plan_ocr` are not built:
  `ocr_missing` is the OCR plan. `test_one_missing_envelope_closes_its_own_edition_s_gate_alone`
  and `test_a_scan_that_waits_for_one_envelope_stops_its_own_gate_alone` show it. Design
  sections 2.2, 3.2, 4.4 and 4.5.
- **A record's turn, and one frame for render** (December 5, 2026, S7-D, shape 4). `TablePages`
  gains `turn`, a new `Turn` of 0, 90, 180 or 270: the clockwise turn from the page as pdfium
  draws it with its `/Rotate` to the page upright. The frame is `/Rotate` plus the turn, so
  FY2011 Q2 pages 34 and 35, which hold `/Rotate 270` and need a quarter turn, draw in frame 0.
  `render` takes the turn and returns `Rendered`, the PNG with the page's size and rotation in
  its frame. A page with glyphs takes its frame from them, and `render` refuses a turn other
  than `Turn.NONE` there, so a turn is never passed over in silence. The records loader reads
  `[[table_pages]]` and refuses two records of one file and table (F074) and a turn of no
  `Turn`. The 26 records hold the pages and turns a helper read by eye from each drawn page on
  December 5, 2026, which equal the plan's pages and facts 5 and 18: 0 for the four pages of
  FY2008 Q1 and Q2 and 90 for the other 48. The render tests of
  `test_pdf_reader_contract.py` and `test_load_records_refuses_a_table_pages_record_it_cannot_use`
  show it. Design sections 2.2, 3.2 and 4.
- **`datadesk ocr`, its settings and `Deps.ocr`** (December 5, 2026, S7-D). `Deps.ocr` is
  `OcrService | None`, built only for `ocr --spend` and read through `given`, so `datadesk ocr`
  without `--spend` builds no client and needs only the archive's variables. The three
  `DATADESK_TEXTRACT_*` variables load in their own `TextractSettings`, and `hide_keys` takes
  every settings a command loaded. The adapter is isolated from AWS_* variables as `s3_store`
  is, and also ignores a configured endpoint. `ocr_command` returns the parse plan, and the
  command prints `ocr_missing` and, with `--spend`, runs `run_ocr`. `ObjectStore` gains `list`
  for the envelopes. A run without `--spend` against the archive bucket planned 52 pages of 26
  files. `test_ocr_without_spend_calls_no_service`,
  `test_ocr_plans_only_declared_pages_that_lack_a_response` and
  `test_the_client_ignores_the_ambient_aws_settings` show it. Design sections 1.4, 4, 4.3 and 9.
- **The paid half of the OCR contract test has its own switch** (December 5, 2026, the S7-D
  fix round). The Textract half of `test_ocr_service_contract.py` ran whenever the seven archive
  and Textract variables were set, so `uv run --env-file .env pytest` could make a paid call and
  write to the archive bucket once `.env` held the Textract keys. It now also skips unless
  `DATADESK_CONTRACT_TEXTRACT_SPEND` is `1`, which the owner's approved run sets on its command
  line (hard rule 8). With the seven set and no switch, the run skipped and named the switch.
  `test_the_textract_half_builds_no_service_unless_the_spend_variable_is_set` shows it. Design
  section 11.5.

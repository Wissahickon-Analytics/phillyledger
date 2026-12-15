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
- **An OCR page's words group into lines along the page's own tilt** (December 10, 2026, S7-E,
  route A). The text rule joins a word to the open line when its bottom is within 0.35 of the
  page's median word height of the bottom of the word that opened the line. The scans' rows tilt by
  up to 4.7 points in a thousand, so that rule split them, and the cut then lost values or bound
  them to the wrong row. Four runs on the 52 pages chose the route. Deskewing the page by one angle
  bound 35 of 52 pages, and 52 with three drops of words by their text, with 1,531 of 1,805 body
  lines whole. Textract's own table cells gave 1,610 of 1,810. Chaining each word to the end of the
  line before it bound 52 with the drops, with 1,617 of 1,648 lines whole, and 18 of 52 without
  them. The built rule needs no drop: `group_lines` keeps the text rule for a text page, and on an
  OCR page it fits one tilt to the page, a pooled least-squares slope of each word's bottom against
  its middle within the text rule's lines, and joins a word to the open line whose last word ends
  within the one tolerance of its start and whose span, less the tilt, overlaps its own. No
  constant is fitted to a page and no word is dropped by its text. On the 52 pages every page binds
  ten columns, and of 1,628 body lines 1,616 are whole rows and 12 print nine values, the twelve
  truly blank variance cells of FY2010 (QPOS-Q21): no row is cut in two. The lines of the 116 text
  fixtures keep their digest at `fdc5604`. Route B, Textract's cells, is the alternative the owner
  may choose instead. `tests/test_scan_lines.py`, the OCR tests of `test_lines.py` and
  `test_each_scanned_p1_page_binds_ten_columns_under_the_captions_its_words_print` show it. Design
  section 3.1.
- **A scan's margin page number in dashes is a line number** (December 10, 2026, S7-E,
  QPOS-Q10). OCR reads the sideways page number as `-23-`, and once as `- 1 2 -`, at the left
  of a row. `BodyRule.prefix` of Table P-1 now also takes a number in dashes before the label,
  so it joins no label and no cell. 24 lines of the 52 pages print one.
  `test_a_scan_s_margin_page_number_in_dashes_joins_no_label_and_no_cell` shows it. Design
  section 5.1.
- **A page with no drawn rule binds a shared caption by its groups' printed order** (December
  10, 2026, S7-E, shape 8). On a page with no rule band `bind_columns` finds where each group's
  caption prints in the header, and the k-th lane of a caption that groups share binds to the
  group that prints k-th from the left. A group printed twice or not at all binds none, and a
  swap gives `columns_out_of_order`. No scan page needs a HEADER_ILLEGIBLE note.
  `to_release_rows` takes the cut, so a row's `bound_by` is its own page's: CAPTION on such a
  page. `test_a_scanned_page_whose_two_groups_trade_places_gives_columns_out_of_order` and the
  binding tests of `test_columns.py` show it. Design sections 2.2 and 3.2.
- **The reading rule of decision 13, for the cases the scans print** (December 10, 2026, S7-E,
  shape 10). `transliteration_ok` now makes clauses 1 to 5 of section 16.2, and gives each
  result of its table. Clause 1 alone is `digits_kept`, and the glyph test of clause 6 is
  `prints_confusable`, two new public names of `lex.py` that the records loader calls.
  `apply_reading` makes clause 6, and clause 8 on an OCR page alone, since the plan leaves
  clause 8 on a text layer to step 8. `assemble` refuses a reading with a point in a count
  column, and any reading but null of a count cell of two number words. Four assertions of
  step 2 tests stated the old rule and now state the new one: a reading that keeps the digits
  but is not one number, such as `29,18` of `2918`, passes `digits_kept` and fails
  `transliteration_ok`; `1B&D` reads as `1860`; `B&D` keeps its digits as `860` and fails the
  rule; and the reviewed-amount property draws only seen texts the rule accepts.
  `test_the_reading_rule_gives_each_result_of_section_16_2` and
  `test_a_count_cell_takes_no_reading_with_a_point` show it. Design sections 3.1 and 16.2.
- **A reading holds to its cell's box and source, and the floor reads every OCR cell**
  (December 10, 2026, S7-E, shape 9). `apply_reading` takes the cell's words and their page's
  source, so a reading of another box or source is stale (68-4). `floored` makes an `Amount`,
  a `Dash` or a `NotApplicable` with an OCR word under the floor `Unreadable` with
  `low_confidence`. `assemble` applies it to every cell that no reading accepts, a refused or
  stale reading included (F027, F028, F039), and `verify_cell_provenance` takes the floor and
  applies it the same way (68-16). Each cell already took its own page's source, and
  `test_each_cell_is_lexed_with_the_source_of_its_own_page` holds it (F038). Design sections
  3.1 and 3.2.
- **A blank value cell stops its gate unless a note names it** (December 10, 2026, S7-E, shape
  9, 68-2). `blank_cells` gives BLOCK `blank_cell` for each cell of a printed column with no
  word, unless a `BLANK_CELL` note names its page, its row's `label_printed` and its column.
  `NoteKind` gains the member, and `label_printed` moves from `rows.py` to `core/records.py` so
  the note and the release row write one label. No text edition prints a blank cell. At the
  head, the four FY2010 scans that match Office of Human Resources each give one, and S7-F
  writes the twelve notes. `test_a_number_made_blank_in_a_copy_of_a_fixture_stops_its_gate`
  shows it. Design sections 2.2, 3.2 and 9.
- **Notes and readings load and reach the parse** (December 10, 2026, S7-E, shape 1). The
  loader reads `[[note]]` and `[[reading]]`. TOML has no null, so a note on no page omits
  `page`, and a null reading omits `reading`. A box is `[x0, top, x1, bottom]` in points. A
  reading that fails clause 1 or clause 6 is `records_bad_value`, and so is a kind that is no
  `NoteKind` and an inverted box. `parse_context` passes the file's notes and readings, and
  `check_all` reads each cell again with the readings. `illegible_pages` takes the run, so a
  HEADER_ILLEGIBLE note names its page only when the page is in the run and prints the note's
  text (F065, F066). `test_load_records_refuses_a_note_or_reading_it_cannot_use` and
  `test_a_null_reading_in_the_records_accepts_its_cell_through_parse_and_provenance` show it.
  Design section 3.2.
- **A blank cell and a null reading publish rows with no value** (December 10, 2026, S7-E,
  shape 9, decision 31). A noted blank cell gives a row with `value` and `printed` null, the
  box of its column's lane across its row's line, reading `direct` and proof `unchecked`. A
  cell that a null reading accepted gives `value` null, `printed` the words read, its
  `review_id`, reading `reviewed` and proof `unchecked`. The dataset's notes in the manifest
  count each kind when a release holds any. A dash, a not-applicable mark, text and an
  unaccepted unreadable cell still raise, so the step 6 test that a blank cell is refused now
  refuses an unreadable cell and a dash.
  `test_a_blank_row_and_a_null_reading_row_pass_the_planner_and_read_back_from_both_formats`
  shows it. Design sections 2.2 and 3.2.
- **`datadesk readings` draws the sheets of decision 30** (December 10, 2026, S7-E, shape 11).
  The command draws each page a reading names once at 200 dpi, turned by its `TablePages`
  record, cuts each box with four points round it, and writes one sheet for each edition, each
  crop above the text seen and the reading. `readings_command` returns each sheet with the ids
  it shows, and `test_the_sheets_hold_each_reading_of_the_records_once_by_edition` holds the
  sheets to the records one to one. Design sections 4 and 9.
- **Tests of earlier steps that state the old rules** (December 10, 2026, S7-E). Three property
  tests of `test_lines.py` drew text and OCR pages and state the text rule, so they now draw
  text pages alone: `test_the_unmoved_words_of_a_line_never_span_more_than_the_tolerance`,
  `test_the_unmoved_words_keep_the_lines_the_step_2_rule_gives_them`, and
  `test_lines_read_left_to_right_and_top_down`, renamed
  `test_the_lines_of_a_text_page_read_left_to_right_and_top_down`. An OCR line follows the
  page's tilt, so its bottoms may differ by more than the tolerance, and it sorts by its words'
  spans and not by its top. The OCR rule has its own property,
  `test_each_word_of_an_ocr_line_starts_at_most_the_tolerance_left_of_the_end_of_the_one_before`,
  and `test_every_word_lands_in_exactly_one_line` and `test_group_lines_ignores_word_order`
  still draw both. Two OCR words that overlap across the page never share a line, so
  `test_a_reading_joins_the_cell_words_in_the_order_given` gives the cell its two stacked words
  in that order itself, and no longer through `group_lines`. Its claim is unchanged.
  `test_a_spec_with_a_group_binds_nothing_without_a_band` stated the rule that shape 8
  replaces, and four tests of a page with no band in `test_columns.py` take its place.
  `test_a_reading_changes_a_cell_and_is_named_in_used` read `1o4` on a text layer, which clause
  6 now refuses, so it reads the cell on an OCR page. The tests of `illegible_pages` give it the
  run, and the loader test of an array with no reader names `dash_rule`, since `note` now has
  one. Design sections 3.1 and 3.2.
- **An unreadable total leaves its sums unchecked** (December 10, 2026, S7-F, decision 31). A
  column total with no value over valued parts was `MISSING_TOTAL`, a failure, whatever its
  cell. So a null reading on a total stopped its edition's release, against decision 31's "its
  edition still releases" (follow-up 3 of pull request 87). The hub told the owner that the
  build would make the code follow decision 31 before any such reading is recorded, and he did
  not say otherwise. The engine now gives `MISSING_OPERAND` when the total's cell is
  `Unreadable`. A dash or a blank total over valued parts is still `MISSING_TOTAL`, a fault of
  the source, and an unreadable cell that no reading accepts still stops its edition at parse.
  S7-F records null readings on totals of FY2008 Q2 alone.
  `test_an_unreadable_column_total_over_valued_parts_is_a_missing_operand` and
  `test_a_null_reading_on_a_total_leaves_its_sums_unchecked_and_its_gate_passing`, which failed
  before the change, show it. Design section 8.2.
- **A lone O reads as 0 through a reading** (December 10, 2026, S7-F, decision 34). Clause 2
  of design section 16.2 asked a number word's first digit glyph to be an ASCII digit, so three
  printed zeros that Textract read as `O` or `o` could take only a null reading. On the owner's
  "Yes", a `seen` that is one `O` or one `o` alone is a number word and reads as 0. `O5`, `l2`,
  a lone `B` and `O O` still fail, and clause 6 still refuses a lone `O` on a publisher's text
  layer. The lexer does not change. `test_the_reading_rule_gives_each_result_of_section_16_2`
  pins seven new rows, and
  `test_a_lone_o_reads_as_zero_through_an_ocr_reading_alone` shows the three refusals.
  Follow-up 4 of pull request 87 is closed by it. Design section 16.2.
- **Streets - Transportation is the Streets department** (December 10, 2026, S7-F, decision 33).
  Pull request 85 made `Streets - Transportation` of FY2014 to FY2017 a department of its own.
  On the owner's "Sure one department", `phl_dept_streets_transportation` is gone, and
  `phl_dept_streets` is named `Streets` in FY2008 to FY2013 and from FY2026 and `Streets -
  Transportation` in FY2014 to FY2017. No withheld record covers its prior-year cells. The
  FY2013 Q4 scan prints 525 as the Streets total of June 30, 2013, on page 45, a word at
  confidence 99.9 that a 200 dpi crop confirms, and FY2014 Q1 to Q4 print 525 as the prior
  year. `test_streets_is_the_department_then_streets_transportation_across_fy2014` pins the ids
  on both sides. Design sections 5.1 and 7.2.
- **The rows and the registry hold the 76 editions** (December 10, 2026, S7-F). Each row's
  period starts at the first of the 76 editions that prints it, and seven rows that only the
  scans print join: Camp William Penn, Capital Program Office, Clerk of Quarter Sessions,
  Fairmount Park, Recreation, Zoning Code Commission and the City Rep. / Commerce group. A
  group had no name in design section 7.2, since no page named one. FY2008 prints `City Rep. /
  Commerce`, so a group may have a name for the years a page prints it. The scans' spellings
  are names with years, as `Personnel` through FY2009 for the Office of Human Resources, and
  four OCR spellings are aliases bound to their files. The `Commerce` alias of the group starts
  in FY2009. Where a department changes its name, its prior-year cells in the next fiscal year
  print its own June count, so the pages bear out the old registry's reading of each
  identity. Design sections 5.1 and 7.2.
- **Two scan seams withhold a prior year** (December 10, 2026, S7-F, decision 32). Commerce's
  prior-year cells in FY2009 Q1 to Q4 print 13, 782 and 795, the June 30, 2008 count of City
  Rep. / Commerce. Parks and Recreation's in FY2011 Q1 to Q4 print 435, 21 and 456, the June
  30, 2010 count of Recreation. No page prints a note. Two `[[dataset.withheld]]` records leave
  the 24 cells out, and two tests read release rows on both sides of each seam. The canary's
  gate now holds 24 `unused_record` findings, not 16. Design section 16, decision 32.
- **The scans' readings and notes** (December 10, 2026, S7-F, decisions 30, 31 and 34). 416
  readings cover every scan cell under the floor of 95 and the cells whose crop disagreed with
  the words: 371 confirm what Textract read, 40 are null, three read a lone `O` as 0, and two
  read `12B` as 128 and `524,` as 524, as clauses 1 to 5 allow. Three agents transcribed all
  1,016 crops blind, and each of the 46 cells where a transcription disagreed or was unsure was
  read again at a larger scale. All 40 null readings are in FY2008 Q2, which decision 5
  withholds. Twelve `BLANK_CELL` notes cover the FY2010 variances that print nothing
  (QPOS-Q21). `test_every_record_of_the_scans_is_used_and_the_gates_of_twenty_scans_pass`
  shows that each record is used. Design section 16, decisions 30 and 31.
- **Tests that held the 50 text editions now hold the 76** (December 10, 2026, S7-F).
  `test_each_edition_parses_with_no_block_finding` becomes C1a's `test_each_edition_parses`,
  and `test_no_ink_is_lost_on_any_grid_page`, the label tests and the alias tests read the 52
  scanned pages too. `test_each_held_report_parses_whole` reads the scans from their archived
  envelopes, and `test_each_held_report_passes_its_gate` keeps the 50 text editions until S7-G
  acknowledges the scans' residuals. The readings command's test checkout holds only the
  readings it writes, since the checked-in readings name the scans' shas, which its index
  lacks. The prefix rule of P-1 takes a lone `-` too, the second read of a margin dash on FY2012
  Q4 page 39 that would otherwise print `- Finance` as the label (QPOS-Q10). Design section 15,
  step 7.
- **Nine of the 12 known residual cells reproduce** (December 11, 2026, S7-G, decision 35). The
  check's second and third sentences now read "Nine of the 12 known residual cells reproduce,
  and the three of FY2008 Q2 whose sums hold a null reading are named. FY2008 Q2 is withheld
  with its open failures, each pinned by a test, until the owner reviews it (decision 5)". The
  12 and the 11 were the old pipeline's reading of the FY2008 Q2 scan, where ink fills 5s into
  6s. Null readings leave three sums unchecked: District Attorney's prior-year total
  (`qcmr_2007_12_31_district_attorney_prior_total`), and TOTAL ALL FUNDS' prior-year total
  (`qcmr_2007_12_31_total_all_funds_prior_total`) and adopted total, whose `adopted_other` is
  null (`qcmr_2007_12_31_total_all_funds_adopted_other`). FY2008 Q2's gate holds four open
  failures and one covered, where the old pipeline gave 11 open. Seven of the 11 sit on a cell
  that a null reading leaves unchecked, and the four that remain are the fund splits of Human
  Services, Mayor and City Planning Commission and Mayor's variance. C2 and C3 of the plan
  change to the new sentences. Design sections 15 and 16.
- **The seven old records give six acknowledgments** (December 11, 2026, S7-G, decision 35).
  `datadesk acks migrate` on the old repo's `qcmr-positions.yml` matches each record by its
  edition, residual, page and label, and one record covers each failure its cell causes: the
  four of FY2008 Q1, Q3 and Q4 cover `all_funds_total` and `fund_split_*` of the actual and
  adopted totals, and the two of FY2011 Q2 and Q3 the actual total's two checks. The District
  Attorney's record and the +10 and -9 of FY2008 Q2's TOTAL ALL FUNDS name no failure, so the
  run lists them as unmatched and no acknowledgment holds them, since one whose residual no
  failure has stops its edition. L4's test becomes
  `test_the_seven_old_records_give_six_acknowledgments_and_name_three_unmatched_residuals`.
  Design sections 5.1 and 8.4.
- **Acknowledgments sit beside the records, not in them** (December 11, 2026, S7-G). No parse
  reads an acknowledgment, and a gate takes those of its own dataset and edition, so
  `RepoSnapshot.acks` holds one `AcksFile` for each file, by dataset and stem, and
  `EditionRecords` has no `acks`. `load_acks` holds each file to the index as `load_records`
  does, with its own codes. Design sections 2.2, 3.2 and 4.
- **An acknowledgment file takes the stem, and its expectation its operands** (December 11,
  2026, S7-G). The file is `data/acks/<dataset>/<stem>.toml`, since an edition id holds colons
  (the note of S6-D). Section 8.4's example now holds `operands`, which the matcher compares,
  and `ExpectedFailure.of` writes them from a failure. A dash that a rule reads as zero is
  `"0"` (67-12). The loader refuses a blank id (67-5), an expectation with no row or column
  (65-9) and a row key with an occurrence part. Design sections 2.1, 3.2 and 8.4.
- **`propose_rekey` reads the checked editions** (December 11, 2026, S7-G). The old cut files
  held a table's pages alone, so cut page n is the table's nth page, and the label pattern
  matches a row of the table. So the function takes the checked editions and gives `Rekeyed`,
  `Unmatched` or `Unchecked`, where the design gave it a report, the index and a page map.
  Design section 8.4.
- **A check set that names no table stops its edition** (December 11, 2026, S7-G, finding 2 of
  `docs/reviews/codex-2026-12-03.md`). With the set's table renamed to `qcmr_position`, the
  edition's gate now blocks with `check_set_unmatched`. A set of `CellsEqual` alone is left
  out, since a cross-table set names no one table. Design section 3.2.
- **`proof_of` matches a covered failure whole** (December 11, 2026, S7-G, 69-3). It matched by
  key, so the gate of another report gave `acknowledged` to a failure whose residual changed.
  It now raises when the gate covers a result the report lacks. Design section 3.1.
- **YAML is read in the shell alone** (December 11, 2026, S7-G). `uv.lock` had no YAML
  reader, so `datadesk` depends on `pyyaml`, and the kit's and the core's import contracts
  forbid `yaml`. `load_legacy_acks` is its one reader. Design sections 3.2 and 12.5.
- **The size of the acknowledgment modules** (December 11, 2026, S7-G). Counted as design
  section 12 counts, `shell/loaders/acks.py` holds 197 lines, which no estimate held, so the
  totals of section 12.4 take it with one more module. `core/acks_migrate.py` holds 145
  (estimate 140). Design section 12.
- **The held reports' gates hold the 76** (December 11, 2026, S7-G).
  `test_each_held_report_passes_its_gate` held the 50 text editions until the scans' residuals
  were acknowledged. It becomes `test_each_held_report_passes_its_gate_but_fy2008_q2`, which
  reads the scans from their archived envelopes as `test_each_held_report_parses_whole` does.
  `test_every_record_of_the_scans_is_used_and_the_gates_of_twenty_scans_pass` becomes
  `..._twenty_five_scans_pass`. Design section 15, step 7.
- **S7-H built the evidence files that hold the older numbers to their names** (December 11,
  2026, S7-H). The plan left their form open. The baseline gains the 3,474 rows of the 56 older
  editions under the pinned manifest. The old release keeps `O`, `12B` and `Q` as the text of
  three cells whose values are 0, 128 and 0, so a literal of the test pairs each with its value.
  Each of the 12 blank variance cells of FY2010 is an empty field (QPOS-Q21). The two keys that
  step 6 mapped by literals take the older editions that print them, and two more join them with
  their editions: City Rep. / Commerce of FY2008, and Streets as Streets - Transportation in
  FY2014 to FY2017 (decision 33). `docs/evidence/resolved/qcmr_positions.tsv` holds the 93 pairs
  that differ: 40 null readings of FY2008 Q2, Fire's adopted General Fund count of FY2008 Q2,
  which the owner read as 2,425 where the old release read 2,426, four equal values printed
  apart, and the 48 cells of decision 32, each with its catalog record's reason. A scan's
  `label_printed` keeps Textract's words, and page 35 of FY2009 Q4 prints `Off.of Supportive
  Housing` where Textract gave two words, so the labeled test maps that one label by a literal.
  The run with `DATADESK_OLD_RELEASE` set rebuilt the baseline byte for byte, and both P1 tests
  pass on 34,740 parsed and 34,092 released cells. Design section 8.3.
- **An indexed edition that no parse gave stops alone** (December 11, 2026, S7-I, shape 13,
  finding 3 of `docs/reviews/codex-2026-12-03.md` and 72-5). `check_all` gave a gate only to an
  edition that a parse gave, so an indexed edition with no parse was neither released nor listed
  as withheld. It now reads the index too. Each current version of a series of the dataset's
  tables is an edition, and each table of that series that no parse of the file names is the
  BLOCK finding `not_parsed`, with the subject `<sha8>:<table>`. Its records and withheld cells
  are not held to it, as for one that waits for OCR.
  `test_an_indexed_edition_with_no_parse_is_left_out_by_name` drops FY2016 Q2's parse and finds
  it named as left out, with the other 74 released. Design sections 3.2 and 4.5.
- **The catalog says why FY2008 Q2 is withheld, and the plan prints it** (December 11, 2026,
  S7-I, shape 13, decision 5). `BlockedEdition` holds no reason, so a second note of
  `qcmr_positions` names the edition, the ink that fills its 5s, 6s and 8s, its 40 cells with no
  value and its four failed checks that no acknowledgment covers. The manifest carries the
  dataset's notes, and `render_plan` now prints each one as `note <dataset>: <text>` after the
  dataset's counts. The canary's golden manifest was rebuilt on purpose for the new note. The
  note's words are a call the owner may overturn. Design section 4.5.
- **Tests of a few editions read them under the 76-edition index** (December 11, 2026, S7-I).
  The tests of steps 5 to 7 that check the 20 editions or another subset give `check_all` the
  checkout, whose index holds 76, so each other edition now comes back with `not_parsed`. A
  helper, `checked_of` in `packages/datadesk/tests/core/editions.py`, asserts that each such
  edition has no parse and holds `not_parsed`, and returns the editions the test parsed. No
  assertion of those tests changed, and
  `test_the_plan_of_the_20_tables_gives_the_pinned_data_files` passes untouched.
- **The plan of the 76 tables is pinned** (December 11, 2026, S7-I, clause C1b). It releases 75
  editions in 45,796 rows: no row of FY2008 Q2, none of the 48 cells of decision 32, 12 blank
  rows of FY2010 and no row of a null reading, since all 40 are in FY2008 Q2. The three data files
  are pinned beside `PINNED_DATA_FILES`, and the 20 editions give the same rows in it as in the
  plan of the 20. An edition that waits for OCR is left out by name and the other 74 release.
  Design section 15, step 7.
- **Step 7's plan notes move to the steps that take them** (December 11, 2026, S7-I, shape 14).
  `docs/plan-notes.md` loses the notes for the step 7 plan that its pull requests built: 72-5,
  finding 3, the variance's `dated_by` of the older editions, the inputs of `bound_by`, a blank
  or an accepted `Unreadable` row, and the short forms of the rows file. Shape 14's items move to
  steps 8, 9 and 13, and the note on FY2027 Q1 stays with no step. Four follow-ups that shape 14
  does not place go where their code next changes: 67-3 to step 8 with the other check gaps,
  68-13 to step 9 with the dash rule, and 72-4 and 73-21 to step 13 with `Withdrawal` and the
  release report. F007, F029 and F075 named the step 7 plan, and no pull request of step 7 built
  them, so they join step 8's list with F076. These placements are calls the owner may overturn.
- **The model Codex reviews with** (December 11, 2026, S7-I). `docs/working-with-claude-code.md`
  named the Astra 6.2 id that `/model` shows. Reviews use `gpt-6.3-astra` at `xhigh` since
  December 11, 2026, and the setup line now names it.
- **A corrected reading changes look-alike digits on a scan** (December 11, 2026, decision 36,
  shapes 1 to 3 of `docs/plans/fy2008-q2-readings.md`). Section 16.2 lets no reading change a
  digit, and the owner read three filled glyphs of FY2008 Q2 as 5s. The kit gains
  `CorrectedReading`, `CellReading`, `Reading.CORRECTED`, `LOOK_ALIKE_DIGITS` (5, 6 and 8) and
  `correction_ok`. `reading_for` and `apply_reading` take a `CellReading`, and an `Amount` names
  a review exactly when its reading is not direct. Three choices of the build: `CellReading` is
  a plain union assignment, as `Cell` and the kit's other unions are, and not the plan's `type`
  statement; `LOOK_ALIKE_DIGITS` has no `Final`, since the purity test pins each outside import
  of the kit and `typing.Final` is not one; and a correction's findings take the subject
  `<sha8>:correction:<id>`. The kit's 488 tests pass, R2's and R3's among them. Design sections
  2.1, 3.1 and 16.4.
- **A correction must be read by a passing sum** (December 11, 2026, decision 36, shapes 4, 5 and
  7). A records file takes `[[correction]]`, and the loader refuses one that fails
  `correction_ok`. `check_all` gives BLOCK `unproven_correction` for a corrected cell that no
  `PASS` reads, or that a `FAIL` or a `MISSING_TOTAL` reads, before any acknowledgment is
  matched. Its message says "no passing check reads" or "a failing check reads". The sheet of
  `datadesk readings` captions a correction "corrected <reading> | read by <name> on <date>".
  Four of R7's five tests fail with `unproven_correction` taken out of `check_all`. Design
  sections 2.2, 3.2 and 9.
- **FY2008 Q2 releases with three corrected cells** (December 11, 2026, decision 36, shapes 6, 8
  and 9). Its records file gains the owner's three corrections and loses City Planning
  Commission's confirming reading, and the catalog loses its note on FY2008 Q2. Each reason says
  what ink fills, quotes his words as what he wrote when shown the cell, and gives the sum its
  row then holds. `datadesk check` passes all 76 gates. The plan of the 76 tables releases 76
  editions in 46,396 rows, and less FY2008 Q2's 600 rows its files are release `2026.12.11`
  byte for byte. The manifest counts the corrected rows, and the null rows' note takes new
  words. Step 7's check gains the sentence of the plan's question 1. The Fire line
  of the resolved evidence file loses its last sentence, "FY2008 Q2 is withheld (decision 5).",
  which is no longer true and is not the owner's words. Design sections 4.5, 8.3, 15 and 17.3.
- **Tests renamed to say what they now prove** (December 11, 2026, decision 36). Each keeps what
  it proved of the other editions and of the withheld cells of decision 32.
  `..._gates_of_twenty_five_scans_pass` becomes `..._gates_of_all_26_scans_pass`,
  `test_the_gate_of_fy2008_q2_stops_no_other_edition` becomes
  `test_the_gates_of_all_76_editions_pass`, `test_no_null_reading_reaches_a_file_of_the_plan_of_the_76_tables`
  becomes `test_the_plan_of_the_76_tables_holds_40_null_readings_and_12_blank_rows`,
  `test_no_file_of_the_plan_of_the_76_tables_holds_a_withheld_cell_or_a_row_of_fy2008_q2` becomes
  `test_no_file_of_the_plan_of_the_76_tables_holds_a_withheld_cell`, and
  `test_each_held_report_passes_its_gate_but_fy2008_q2` becomes
  `test_each_held_report_passes_its_gate`, which now requires that no gate blocks. The plan's
  name `test_the_three_corrections_of_fy2008_q2_are_each_read_by_a_passing_check_and_by_no_failure`
  runs past 100 characters, so its line carries `# noqa: E501`. Design section 15, step 7.
- **Decision 35's row loses a sentence** (December 11, 2026, follow-up 89-12). "S7-G's crops show
  the digits as Textract read them, and the owner reviews the four under decision 5." stood after
  the mark, so it was not his words, and decision 36 has since settled the four. The whole
  sentence goes, and his words stay. Design section 16.
- **A corrected cell may be a part of a covered failing total** (December 15, 2026, decision
  42, shape 1 of `docs/plans/fy2008-q2-blank-cells.md`). With its 40 cells filled, FY2008 Q2's
  two grand totals run and fail by the City's -9 and -4, and three corrected cells are among
  their 53 rows, so decision 36's rule, which flagged a corrected cell that any failing check
  read, stopped the edition. `_unproven` now gives `unproven_correction` for a corrected cell
  that no `PASS` reads, that a `MISSING_TOTAL` or a `WARN` failure reads, or that is the total
  of a failure. A part of a `BLOCK` failure is no finding of its own, since that failure stops
  the gate unless an acknowledgment pins every operand. Four new tests hold the part of a
  failing sum: covered, open, covered with no `PASS`, and of severity `WARN`. With decision 36's
  rule planted back in memory at the head, 12 tests of `tests/test_positions_checks.py` fail,
  `test_the_gates_of_all_76_editions_pass` among them. `core/checks/run.py` holds 235 lines
  against 150, from 233. Design sections 3.2, 9 and 16.4.
- **The 40 blank cells of FY2008 Q2 take values** (December 15, 2026, decision 42, shapes 2 to 4,
  the build `FY08Q2-A`). Each null reading takes the value of the plan's table in place, with
  its id, page and box: 33 stay readings with `reading` equal to `seen`, and seven become the
  owner's corrections with `read_on` December 15, 2026. Each reason spells a passing sum of the
  page, or for six cells names the reports of September 30, 2007, March 31, 2008 and June 30,
  2008, each on the second P-1 page, 41, 40 and 41, where the plan's fact 4 gave both pages of
  each. The acknowledgment is the proposal of `datadesk acks migrate` for the old record, with
  four failures and +10 left unmatched. Before it was written, `FY08Q2-A`, its reviewer,
  compared the proposal with the page: each operand of the two column sums with the words of
  pages 39 and 40, and the printed totals and parts 29,346, 27,592, 23,987, 5,368, 22,982 and
  4,614 with a 300 dpi crop of the row TOTAL ALL FUNDS of page 40, drawn from the City's held
  file. The resolved file keeps nine of the 40 lines, 65 lines in all, and the crop file their
  crops, 33 lines. The five new `same_value` and `old_misread` lines print the value's text,
  since `test_each_resolved_line_prints_what_its_kind_claims` requires it, and their notes give
  the glyphs in `[56]` notation. A run of `c093d01`'s tests on the new data failed 22 where the
  plan's fact 13 counted 23, since
  `test_a_correction_in_a_pass_and_in_a_covered_missing_total_stops_its_edition` passes under
  shape 1 with no edit, as B1 says. `datadesk check` passes all 95 gates, FY2008 Q2 with
  "results 279, failures 4, covered 4", and the plan of the 76 tables gives the plan's three
  shas. Design sections 5.1, 15, 16 and 17.3.

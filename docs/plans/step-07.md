# Build step 7 plan

Build step 7 of `docs/design.md` section 15 takes Table P-1 back from FY2022 Q1 to FY2008 Q1. It
archives 56 older reports, reads 26 of them through Textract, widens the rows file and the
registry to 19 fiscal years, loads the first records and acknowledgments, and releases the
dataset again. It is for the owner, who checks the readings of the scans and decides the
release, and for the Build sessions. Nine pull requests stack in the order S7-A to S7-I.

The step's check, as the design words it: "75 editions parse and 74 release. The 12 known
residual cells reproduce. FY2008 Q2 is withheld with its 11 open failures until the owner
reviews it (decision 5), and every other edition still releases (per-edition gate). Every
`TablePages` record is used. Each entity seam from FY2008 to FY2021 has paired fixtures, as at
step 5." The owner's answer 3 makes its first sentence "76 editions parse and 75 release", and
design section 15 now says so (decision 29). His answer of December 11, 2026 makes its second and third
sentences "Nine of the 12 known residual cells reproduce, and the three of FY2008 Q2 whose sums
hold a null reading are named. FY2008 Q2 is withheld with its open failures, each pinned by a
test, until the owner reviews it (decision 5), and every other edition still releases
(per-edition gate)", and design section 15 now says so (decision 35).

## Track

Full track (`docs/plans/README.md`, "Which track a step runs on"). The step publishes 56 more
editions, changes the reader that every word comes from, and adds the first OCR values.

## What a look found

All of this is from December 4 and 5, 2026, at `f2b2588`. "The saved folder" is
`~/DataProjects/phillyledger-held/qcmr-city`. The scripts are throwaway and are not in the
repository. The planning session ran every count below itself, on the City's bytes or on the
old repo's files. Three things it did not run again, which a delegate read: the page headings
of fact 9, the Textract call of fact 12, and the table and the list of fact 13. The table at
the end of this plan lists the 56 files.

1. **The City posts 55 of the 56 quarters.** The saved feed's category "Quarterly City Managers
   Report" lists one report for each quarter end from September 30, 2007 to June 30, 2021 but
   June 30, 2009. Each title is `Quarterly City Managers Report – <Month> <D>, <YYYY>` with an
   en dash, which `qcmr_title` reads. A browser fetched the 55 with HTTP 200 and hashed them.
   The planning session then saved them through Chrome into the saved folder (answer 1).
   `shasum` of each saved file equals the browser's sha, the 55 hold 254,250,763 bytes, and
   `responses.tsv` lists each under `https://www.phila.gov/media/...`. Python under its own
   client name got HTTP 403 from CloudFront on `www.phila.gov` and `admin.phila.gov`, as curl
   did at step 3.
2. **FY2009 Q4 came from the Wayback Machine.** The City's page
   `phila.gov/finance/reports-Quarterly.html`, as captured on December 23, 2010, links
   `http://www.phila.gov/pdfs/qcmr_081809.pdf` under the date "06/31/2009". Capture
   `20101001204248` of that address is saved as
   `~/DataProjects/phillyledger-held/qcmr-wayback/qcmr-2009-06-30.pdf`. It holds 5,967,135
   bytes, its SHA-1 equals the digest the capture index gives, and it has 65 pages and no word.
   Its cover reads "FOR THE PERIOD ENDING JUNE 30, 2009" and "August 18, 2009 Revised", and
   page 34 prints the P-1 title for June 30, 2009 over ten columns. The session read both from
   rendered images.
3. **The owner's copies are not the City's files.** None of his 55 copies of these quarters has
   the City's sha. His copy of FY2022 Q1 page 35 reads as 1,772 words through the adapter,
   1,727 of them one letter, with rotation 0. The City's file reads as 523 words with rotation
   90. So this plan rests on the City's bytes alone, and step 3's answer 5 still holds: a held
   copy that differs is not indexed.
4. **26 covers cannot be read.** `qcmr_period` on `page1_text` confirms the listing's period on
   30 covers, FY2014 Q3 to FY2021 Q4. It refuses the other 26 as `period_unreadable`. 25 of
   them have no word on page 1, and FY2008 Q3 has four words of a date stamp.
5. **26 editions are scans, FY2008 Q1 to FY2014 Q2.** No P-1 page of theirs has a word.
   Tesseract at 120 dpi reads the title `TABLE P-1 QUARTERLY CITY MANAGERS REPORT DEPARTMENTAL
   FULL TIME POSITIONS SUMMARY ALL FUNDS` on two pages of each, the pages in the table at the
   end. On 12 of the 52 it reads `P-1` as `P-t`, `P41`, `PA`, `Pt`, `P-4` or `P-`. Only page 34
   of FY2009 Q4 was read by eye.
6. **30 editions have a text layer, FY2014 Q3 to FY2021 Q4.** As the code reads them today, 9
   parse (FY2019 Q4 to FY2021 Q4), FY2016 Q1 fails with `several_runs`, and 20 fail with
   `table_not_found`.
7. **Those 20 print the table sideways.** They are FY2014 Q3 to FY2015 Q4 and FY2016 Q2 to
   FY2019 Q3. On the five P-1 pages looked at, every glyph but two has pdfplumber's matrix
   `(0, 1, -1, 0)`, a quarter turn, on a page whose `/Rotate` is 0 or 270. The adapter's
   options give one glyph to a word there. With `/Rotate` set a quarter turn on, 90 for a page
   that holds 0 and 0 for one that holds 270, FY2016 Q2 page 35 and FY2014 Q3 page 43 each
   read as 593 words that start `TABLE P-1 QUARTERLY CITY MANAGERS REPORT`. The P-1 pages of
   FY2016 Q1 and FY2019 Q4 are upright, with two turned glyphs each.
8. **Read upright, with the band in capitals, all 30 parse.** A throwaway shim read each page
   whose glyphs are mostly turned in the frame of fact 7, and `_is_p1` matched `TABLE P-1` in
   capitals alone. Each of the 30 gives `Parsed` from a run of two pages, with ten columns
   bound by caption on all 60 pages and one form of the title, which ends `FOR THE PERIOD
   ENDING <MONTH> <D>, <YYYY>`. The findings are `unknown_row`, 6 to 19 an edition, and
   `missing_row`, 1 to 9. Of 6,818 check results 6,548 pass. The 270 that fail are
   `all_funds_total` in nine columns of each edition, whose parts lack the unknown rows. A
   direct sum over the cut cells holds every identity in all 30.
9. **Other pages print `Table P-1`.** With the shim, 11 editions fail with `several_runs`,
   FY2015 Q1 to FY2017 Q3. Their second run is pages headed TOTAL LEAVE USAGE ANALYSIS or
   DEPARTMENT SERVICE DELIVERY, whose band prints `Table P-1` in mixed case, and `_is_p1`
   upper-cases the band. All 56 fixture pages of FY2022 to FY2026 print `TABLE` in capitals.
10. **The text editions print 73 labels, and 44 of them in all 30.** The rest, by the first and
    last edition that prints each:
    - `Streets - Sanitation` and `Streets - Transportation` to FY2017 Q4, then one `Streets`
      row from FY2018 Q1. FY2018 Q1 prints 1,703 as Streets' prior-year total, the sum of the
      1,184 and 519 that FY2017 Q4 prints as the two rows' quarter-end totals. The registry's
      name `Streets` has no years, so `Streets` resolves to the department there today.
    - `Office of Community Schools and Pre-K` FY2017 Q1 to FY2019 Q4, `Office of Education`
      FY2020 Q1 to Q4, `Office of Children and Families` from FY2021 Q1.
    - `Office of Planning and Development` FY2017 Q1 to FY2018 Q4, and `Planning & Development`
      from FY2018 Q1, so FY2018 prints both.
    - `City Planning Commission`, `Historical Commission`, `L&I-Zoning Board of Adjustment`,
      `Mayor's Office of Transportation & Utilities` and `Youth Commission` end at FY2018 Q4,
      `Office of Housing & Comm. Development` at FY2019 Q4 and `Atwater Kent Museum` at FY2020
      Q4. `Office of Sustainability` starts at FY2016 Q1.
    - Spellings that change: `Office of Supportive Housing` to `Office of Homeless Services`
      at FY2017 Q1, `Labor Relations, Mayor's Office of` to `Labor, Mayor's Office of` at
      FY2017 Q1 and to `Labor` at FY2021 Q1, `Water Rate Board` to `Water,Sewer & Stormwater
      Rate Board` at FY2019 Q1, and the two long names of Community Empowerment and of
      Behavioral Health at FY2021 Q1. `Office of Chief Administrative Officer` prints without
      `the` from FY2018 Q1 to FY2020 Q4.
    - No `Aviation` row prints, and `Commerce` prints 730 positions in other funds in FY2021
      Q4. The registry's name `Commerce` has no years either.
11. **The scans' labels, as the old release read them.** These come from the old pipeline's
    Textract reading of its cut files, so they are leads for S7-F and not facts of the City's
    pages.
    - One `City Rep. / Commerce` row in FY2008 Q1 to Q4, then `City Representative` and
      `Commerce` from FY2009 Q1 (QPOS-Q13).
    - `Fairmount Park` to FY2011 Q4 and `Recreation` to FY2010 Q4, with `Parks and Recreation`
      from FY2011 Q1.
    - `Streets` beside `Streets - Sanitation` to FY2013 Q4, then `Streets - Transportation`
      from FY2014 Q1 (QPOS-Q12).
    - `Personnel` to FY2009 Q4, then `Office of Human Resources`. `Information Services,
      Mayor's Office of` to FY2009 Q4, `Division of Technology` FY2010 to FY2011, then `Office
      of Innovation and Technology`.
    - `Office of Property Assessment` from FY2011 Q2, with a raised `(1)` or `(2)` to FY2012
      Q4. `Human Services (1)` from FY2012 Q1 (QPOS-Q11).
    - Rows that start or end inside the range: `Camp William Penn` and `Clerk of Quarter
      Sessions` to FY2011 Q4, `Capital Program Office, Mayor-` to FY2010 Q4, `Zoning Code
      Commission` FY2008 Q2 to FY2013 Q4, `Youth Commission` and `Mayor's Office of
      Transportation` from FY2009 Q1, and the Mayor's offices of Arts and Culture and of the
      Inspector General from FY2010 Q1.
    - About a dozen rows change spelling at FY2014 Q1, such as `Mayor` to `Mayor's Office`.
    - Parent rows print as `Fire Total` and as `Fire - Total` (QPOS-Q37), and labels carry
      `I`, `23`, `24`, `25`, `26` or `27` in front (QPOS-Q08, Q10) and OCR damage such as
      `Binance` and `Stroets . Sanitation` (QPOS-Q09).
12. **The old Textract responses are of other bytes.** `../gov-budget-data` holds 52 responses
    under `artifacts/textract_cache/qcmr_positions_*`, two for each of the 26 scans. Each is
    keyed by the sha of a two-page cut file, and the cut of FY2009 Q4 shares no page image
    with the Wayback file. They come from `analyze_document` with `FeatureTypes=["TABLES"]` on
    a 300 dpi render. Of their 16,532 number words, 322 have a confidence under 95, 93 under
    90 and 25 under 80. FY2008 Q2 has 62 of the 322 and FY2010 Q2 has 33.
13. **The old records.** `config/layouts/qcmr-positions.yml` of the old repo holds seven
    acknowledgments with 12 residuals, each keyed to a cut file's sha and page (QPOS-Q31):

    | Edition | Row | Residuals |
    |---|---|---|
    | FY2008 Q1 | TOTAL ALL FUNDS | -9 adopted, -3 actual |
    | FY2008 Q2 | District Attorney - Total | +100 prior-year total |
    | FY2008 Q2 | TOTAL ALL FUNDS | +10, -9, -4 |
    | FY2008 Q3 | TOTAL ALL FUNDS | -9, -4 |
    | FY2008 Q4 | TOTAL ALL FUNDS | -9, -6 |
    | FY2011 Q2 | TOTAL ALL FUNDS | -134 actual |
    | FY2011 Q3 | TOTAL ALL FUNDS | -138 actual |

    The 11 open failures of FY2008 Q2 are the old pipeline's count (QPOS-Q19). Its tests name
    eight fund residuals, in City Planning Commission, Fire Total, Human Services, Mayor,
    Procurement, Public Property, Revenue and the Zoning Board, and three variance residuals,
    in City Planning, Mayor and Zoning. They also name a twelfth, Fire's Civilian and Uniform
    against its total (QPOS-Q20).
14. **The old release holds the 56 editions.** Under the manifest that
    `tests/test_positions_names.py` pins, `data/resolved/qcmr_positions_fy*` has 56 files for
    FY2008 to FY2021 with 3,474 rows and 34,728 cells. That is ten cells a row less the 12
    blank variance cells of FY2010 (QPOS-Q21).
15. **What the workspace lacks.** `.env` holds the five `DATADESK_R2_*` names and no Textract
    credential. `uv.lock` holds no YAML reader, and the old records are YAML. `ObjectStore`
    has `put`, `head` and `get` alone.
16. **Tests that count 20.** `tests/test_qcmr_positions.py` line 180,
    `tests/test_positions_release.py` line 314 and `tests/test_table_catalog.py` line 271
    (F078) each pin 20 editions, and `tests/test_held_reports.py` takes its editions from the
    index.
17. **FY2007.** The feed also lists three FY2007 reports, and the 2010 page a fourth. Step 7
    does not index them, and step 8's check names FY07 Q4.
18. **Most scanned grids lie sideways.** A scan's P-1 page holds one image and no glyph, so
    fact 7's rule cannot see it. Tesseract read 48 of the 52 pages upright only after a
    quarter turn, and the four of FY2008 Q1 and Q2 as they lie. Page 34 of FY2009 Q4 renders
    as a portrait page with the table on its side.
19. **A Textract response names no file and no page.** In three of the old responses,
    `DocumentMetadata` is `{"Pages": 1}`, no block holds a page, and each box is a fraction
    of the image, such as `Left` 0.468 and `Top` 0.069 for the word `TABLE`.
20. **The reading rule of decision 13 is not built.** `transliteration_ok("(134)", "134")`
    and `transliteration_ok("12 345", "12345")` are both true at `f2b2588`. Clause 5 of design
    section 16.2 refuses the first and clause 4 the second. Decision 18 moved the rule to the
    first step whose pages print its cases.
21. **One wrong cell can fail two checks.** The old record of the District Attorney's total in
    FY2008 Q2 says that General 424 and Other 111 give 535, that Civilian and Uniform also
    give 535, and that the page prints 635. So `fund_split_prior` and `civilian_plus_uniform`
    both fail by 100 on that one cell.
22. **A row can print another row's prior year.** FY2020 Q4 page 33 prints 40, 0 and 40 as
    the quarter-end counts of `Office of Education`. FY2021 Q1 page 35 prints 40, 0 and 40 as
    the prior year of `Office of Children and Families`, whose quarter-end counts are 3, 0
    and 3. Decision 23 left out 36 such cells of FY2024 and FY2025.
23. **`datadesk crops` cannot make a sheet of readings.** It reads the text layer, takes a
    page's first or last department row, and writes one `sheet.png`.

## The owner's answers

The owner answered six questions in the Plan session, on December 5, 2026.
Each row quotes what he was shown and his words or the option he picked.

| # | What he was shown | His choice |
|---|---|---|
| 1 | A table of two saves. "55 reports, `qcmr-<period end>.pdf`", from "`https://www.phila.gov/media/...`, through Claude in Chrome", "254,250,763 bytes", into "`~/DataProjects/phillyledger-held/qcmr-city`, with 55 rows added to `responses.tsv`". And "`qcmr-2009-06-30.pdf`", from "`https://web.archive.org/web/20101001204248id_/http://www.phila.gov/pdfs/qcmr_081809.pdf`, with `curl`", "5,967,135 bytes", into "`~/DataProjects/phillyledger-held/qcmr-wayback`". Then: "May I save those 56 files?" | "Yes, save all 56" |
| 2 | That Python got HTTP 403 from the City on both hosts, and that sending a browser's name from a script "stays off the table for me whoever asks". Then: "Which way do you want for the City's 55 files: connect Chrome, or run the snippet yourself?" | "Connect Chrome" |
| 3 | "Step 7 plan, question 1 of 2. The City's feed lists no report for June 30, 2009 (FY2009 Q4). The Wayback Machine's copy of the City's file is now saved: 65 scanned pages, cover "FOR THE PERIOD ENDING JUNE 30, 2009", Table P-1 on pages 34 and 35. The design's check for step 7 says "75 editions parse and 74 release", a count made before this file and FY2026 Q4 were known. With it there are 76 whole reports from FY2008 Q1 to FY2026 Q4. What should step 7 do with FY2009 Q4?" The option: "The Wayback file is indexed as a whole document, with its capture address and the way it came. The step's check becomes "76 editions parse and 75 release", recorded in design section 15 with your answer. FY2008 Q2 is still the one edition withheld." | "Index it: 76 and 75 (Recommended)" |
| 4 | "Step 7 plan, question 2 of 2. 26 editions, FY2008 Q1 to FY2014 Q2, are scans that Textract reads. By decision 8, a number word under confidence 95 is unreadable until a reviewed reading record gives its value, and the design says the owner writes that record. In the old repo's Textract responses for these 52 pages, 322 of 16,532 number words are under 95, and 62 of them are in FY2008 Q2. The City's scans may give more or fewer. Who reads those cells?" The option: "The Build agent reads each such cell from a 200 dpi crop and writes the reading record with its page and reason. Each pull request gives you one contact sheet for each edition, crop beside value. A reading is released only after your look at its sheet, and every reading is still held to the exact row and column sums." | "Agent reads, you check (Recommended)" |
| 5 | "Step 7 plan, question 4 of 4, from the Codex review. Decision 13, which you confirmed on November 23, lets a reviewed reading confirm the digits that extraction read, or restore a point, a sign or a pinned look-alike such as o for 0. It refuses a reading that changes a digit, as 65.8 to 85.8. So when the crop of a scanned cell shows other digits than Textract read, no reading can give the cell its number. What should happen to such a cell?" The option: "A null reading accepts the cell as unreadable. It publishes as a row with no value, beside the words Textract read, and the sums that need it go unchecked. Its edition still releases, and the manifest's notes count such cells. A second word source can fill it at a later step." | "No value for that cell (Recommended)" |
| 6 | "Step 7 plan, question 3 of 4, from the Codex review. At a seam, a new row's prior-year cells can print the count of the row it replaced. FY2021 Q1 page 35 prints 40, 0 and 40 as the prior year of Office of Children and Families, whose own quarter-end count is 3. Those are Office of Education's June 30, 2020 counts, on page 33 of FY2020 Q4. Decision 23 left out 36 such cells of FY2024 and FY2025. The older editions have more seams, such as City Rep. / Commerce in FY2009 and Parks and Recreation in FY2011. What should the release do with every such cell from FY2008 to FY2021?" The option: "As decision 23: each such cell is parsed and checked but not written. A catalog record names its rows, columns and editions with the reason, and the manifest lists it. The count still publishes from the June edition, under the row that held it then. Each record is listed in its pull request for your one reading before the release." His first words were "I don't understnd this can you give me more detaik". He was then shown the two rows of fact 22 as a table and both choices in plain words. He asked: "are we still parsing and storing all values, we just aren't releasing prior year values in the specific scenario where entities change?" He was told yes, that a record names each case, that deleting a record publishes its cells again, and that a number the page prints nowhere else is then in no release file. Then: "Leave those cells out, or publish them as printed?" | "Leave them out" |

The other option of question 3 was to leave FY2009 Q4 a gap and keep 75 and 74. The other
options of question 4 were that he reads each cell himself, and a lower floor. Those of
question 5 were to hold the edition, and to let a reading change digits, which would change
decision 13. The other option of question 6 was to publish each such cell as printed. He
had asked for the Wayback search himself, and for a download by Python, which
fact 1 answers.

This pull request records answers 3 to 6 in design section 16 as decisions 29 to 32, and the
check's new first sentence in section 15. S7-E rewords design section 9, where the owner
writes each reading.

He was not asked about the rest of this plan, and reads it with the Codex review. Five of its
choices decide what the release holds or how a number gets there. The archive takes the City's
current files and not his copies (fact 3, shape 2). A scan's period is confirmed by its grid's
title and not by its cover (shape 3). The reader turns a sideways page, and a record turns a
scanned one (shape 4). The scans are read by 52 new Textract calls, which cost money and need
his go at the run (shape 7). The 12 blank cells of FY2010 publish as rows with no value
(shape 9).

## Clauses

Root tests are in `tests/`. "The 76 tables" are those that `table_of` in
`tests/test_qcmr_positions.py` gives from the word fixtures once S7-F lands. FY2008 Q2 is
`qcmr:2007-12-31:none`.

| # | Clause | Owner | Test that proves it |
|---|---|---|---|
| C1a | 76 editions parse | S7-F | `test_each_edition_parses` in `tests/test_qcmr_positions.py`, and `test_each_held_report_parses_whole` in `tests/test_held_reports.py` |
| C1b | 75 editions release | S7-I | `test_the_plan_releases_every_edition_but_fy2008_q2`, `test_an_indexed_edition_with_no_parse_is_left_out_by_name` and `test_an_edition_that_waits_for_ocr_is_left_out_and_the_others_release` in `tests/test_positions_release_plan.py`, and the release run |
| C2 | Nine of the 12 known residual cells reproduce, and the three of FY2008 Q2 whose sums hold a null reading are named (decision 35) | S7-G | `test_nine_known_residual_cells_reproduce_and_three_of_fy2008_q2_are_named` in `tests/test_positions_checks.py` |
| C3 | FY2008 Q2 is withheld with its open failures, each pinned by a test, until the owner reviews it (decision 5) | S7-G | `test_fy2008_q2_is_withheld_with_its_open_failures_each_pinned` in `tests/test_positions_checks.py` |
| C4 | Every other edition still releases (per-edition gate) | S7-G | `test_the_gate_of_fy2008_q2_stops_no_other_edition` in `tests/test_positions_checks.py` |
| C5 | Every `TablePages` record is used | S7-F | `test_every_table_pages_record_is_used`, `test_an_unused_table_pages_record_stops_its_edition` and `test_a_wrong_table_pages_record_fails_its_edition` in `tests/test_qcmr_positions.py` |
| C6a | Each entity seam from FY2014 Q3 to FY2021 has paired fixtures | S7-C | `test_streets_is_two_rows_then_one_group_across_fy2018`, and one test for each other seam of shape 6 that the pages confirm, in `tests/test_qcmr_positions.py` |
| C6b | Each entity seam from FY2008 to FY2014 Q2 has paired fixtures | S7-F | `test_city_rep_and_commerce_are_one_group_then_two_departments_across_fy2009` and `test_streets_is_the_department_then_streets_transportation_across_fy2014`, and one test for each other seam of shape 6 that the pages confirm, same file |
| L1 | From the step's list: the reports are indexed by sha | S7-A | `test_each_inventory_pair_is_indexed_once` and `test_each_edition_is_indexed_under_its_inventory_sha` in `tests/test_archive_inventory.py`, on 76 rows, and `test_the_saved_folder_gives_the_56_older_reports_once` in `packages/datadesk/tests/shell/test_fetch_command.py` |
| L2 | From the step's list: `WordSourcePlan` records for scans | S7-D | `test_a_scan_is_read_from_its_archived_responses_alone` in `packages/datadesk/tests/core/test_parse_plan.py` |
| L3 | From the step's list: `datadesk ocr --spend` for declared pages with no archived response | S7-D | `test_ocr_without_spend_calls_no_service` and `test_ocr_plans_only_declared_pages_that_lack_a_response` in `packages/datadesk/tests/shell/test_run_ocr.py` |
| L4 | From the step's list: the seven records migrated | S7-G | `test_the_seven_old_records_give_six_acknowledgments_and_name_three_unmatched_residuals` in `packages/datadesk/tests/core/test_acks_migrate.py` |
| L5 | From decisions 13 and 18: the reading rule, for the cases the scans print | S7-E | `test_the_reading_rule_gives_each_result_of_section_16_2` in `packages/checkedtables/tests/test_lex.py`, `test_a_count_cell_takes_no_reading_with_a_point` and `test_an_ocr_cell_takes_no_reading_that_drops_its_printed_sign` in `packages/checkedtables/tests/test_assemble.py` |
| P1 | From the head of section 15: every cell is compared with the pinned old release, and every difference is resolved on the page | S7-H | `test_every_parsed_cell_of_the_older_editions_matches_the_old_release` and `test_every_released_cell_of_the_older_editions_matches_the_old_release` in `tests/test_positions_names.py` |

C1a's first test builds a `Document` for each of the 76 editions from the fixtures of its two
grid pages, with the commentary page where one prints. It requires a `Parsed` with one table,
those grid pages as the table's pages and the edition's row count. For every edition but
FY2008 Q2 it requires no BLOCK finding. The second test takes the 76 editions from the index
and parses each whole report of the folder that `DATADESK_HELD_PDFS` names, the scans from
their archived responses. It skips in CI, and the S7-F owner records the run.

C1b's first test plans a release from the 76 tables and requires rows of 75 editions, none of
FY2008 Q2, and FY2008 Q2 named as left out with its reason. The second drops one edition's
whole parse and requires that edition named as left out, on a first release and again after a
release that held it, where its previous rows stay. The third takes one scan's response away
and requires the same of that edition, with the rows of every other edition written
(design section 4.5).

C2's test runs `check_all` on the 76 tables with the committed acknowledgments. For each of
the nine cells of fact 13 that reproduce it requires every failure whose total is that cell,
by check id, residual, printed total and parts and whole-report page, and requires each one
covered. One cell can fail two checks (fact 21), so the nine cells give 17 failures. A sum
over the departments is pinned by its count of parts and their sum, and the acknowledgment
that covers it pins each part. For each of the three cells of FY2008 Q2, District Attorney's
and TOTAL ALL FUNDS' prior-year totals and TOTAL ALL FUNDS' adopted total, it requires no
failure whose total is that cell, names the null reading in its sum by record id, and requires
every result that reads the null cell, as its total or as a part, to be `MISSING_OPERAND`, with
at least one such result (decision 35). C4's test requires,
from the same run, 76 gates of which only FY2008 Q2's does not pass.

C3's test requires that the gate of FY2008 Q2 does not pass, and pins each of its open
failures by check, row, column, residual, page and printed operands: three fund splits and
one variance. It requires the one covered failure, TOTAL ALL FUNDS' actual total -4, with its
acknowledgment, and no finding, unused, mismatched, double-covered or refused acknowledgment.
The 11 of the old clause were the old pipeline's count of its own reading (fact 13). The new
reading gives four, and seven of the 11 sit on a cell that a null reading leaves unchecked.
The owner's answer of December 11, 2026 dropped the count from the clause (decision 35). S7-G
shows the two sets side by side with the page crops, and the four wait for the owner's
review, which decision 5 asks for anyway.

C5's first test parses the 76 and requires the used sets to hold every `TablePages` id in
the checkout. The second gives one edition a second record for a table it lacks and requires
`unused_record` on that edition's gate alone. The third builds a scan's document with a page
before its grid, points the P-1 record at that page, and requires the parse to fail. With the
right record it requires the two declared pages and the record's id. So a parser that
searched for the band and ignored the record fails it (design section 2.2).

C6a and C6b follow step 5's C5. Each test parses a fixture pair on the two sides of one seam
and requires the row key and the entity on both sides. A seam is a quarter where a printed
label starts to name another entity, or where rows merge or split. Shape 6 lists the
candidates. A respelling of one entity is not a seam, and C1a's rule that every label resolves
through the registry covers it.

L1's third test starts from the index of 20 lines and the 26 word source records, runs
`fetch_command` on a saved folder twice, and requires 56 new lines after the first run and
none after the second.

L5's first test holds `transliteration_ok` to every row of the table of design section 16.2
that names clauses 1 to 5.

P1's first test joins the parsed cells of all 56 older editions to the baseline by edition,
mapped row key and column, one to one, FY2008 Q2's 600 values among them. The 12 blank cells
of fact 14 must be `Blank` cells with no old value. Its second test joins the release rows of
the 55 that release, as `test_every_released_cell_matches_the_pinned_old_release` does for the
20. In either test a pair may differ only when `docs/evidence/resolved/qcmr_positions.tsv`
holds it, with both values, the page and what the page prints there. A cell with a null
reading (answer 5) is such a pair.

## Shapes the design leaves open

The Build sessions skip `how` and `architect`, so this plan names what the design does not. The
pull request that builds a shape records it in `docs/design.md` and in
`docs/deviations/step-07.md` (hard rule 7).

1. **Records live in two folders, and a shell loader reads them.**
   `datadesk/data/records/<series>/<stem>.toml` holds an edition's `[[word_source]]`,
   `[[table_pages]]`, `[[note]]` and `[[reading]]` tables, and
   `datadesk/data/acks/<dataset>/<stem>.toml` its `[[acknowledgment]]` tables (design section
   8.4). `<stem>` is the fixture stem, such as `qcmr_2007_12_31`, since an edition id holds
   colons. `load_records` is in `datadesk.shell.loaders.records`, reads with private pydantic
   models and returns `RepoRecords | Refused`, as the other three loaders do. The types,
   `records_for` and `unused_records` stay in `core/records.py`. `RepoSnapshot` gains
   `records`. `parse_context` passes a file its own notes, table pages and readings, and
   `check_all` adds `unused_record` for each record of an edition's files that no parse used.
   Each table's reader lands with its first record, as that module's docstring says, and
   brings its own refusals:
   - S7-A, `[[word_source]]`. A record's sha must be a version of the edition its file
     names, once the index holds that edition. Before then the record waits, since a scan's
     record must exist before its file is indexed (shape 3).
   - S7-D, `[[table_pages]]`. Two records of one file and table (F074), and a turn that is
     not 0, 90, 180 or 270.
   - S7-E, `[[note]]` and `[[reading]]`. A reading whose text fails clause 1 or clause 6 of
     the reading rule (shape 10). A HEADER_ILLEGIBLE note counts as used only for a page that
     `parse` cut and that prints the note's text (F065, F066).
   - S7-G, `[[acknowledgment]]`. An empty id (67-5), an expectation with no row or column
     (65-9), and an expectation whose row key has an occurrence part (design section 3.2).
2. **The archive takes the City's 55 files and one capture.** The catalog's
   `first_period_end` becomes `2007-09-30`. A `[[source.capture]]` table gives a file that the
   listing lacks: `period_end`, `url`, `title` and `found_on`, the page that links it.
   `plan_watch` asks for a capture whose edition has no version, with `listed_at` the 14
   digits of the capture's stamp. `FetchRequest` gains `via`, and the index line of FY2009 Q4
   says `wayback`. `fetch qcmr --saved` reads it from the saved folder, so S7-A copies the
   Wayback file there and lists its address in `responses.tsv`.
3. **A scan's period is confirmed by its grid's title.** `fetch_command` gives `run_fetch`
   the word source records of the snapshot, and `run_fetch` gives them to `plan_fetch`, which
   takes `()` today. A new sha that a `WordSourcePlan` gives to OCR whole, with no pages
   named, skips `confirm_period`, and its index line holds a null `printed_period`. Any other
   file still needs its cover, so FY2027 Q1 stays out (QPOS-Q38). In `qcmr_positions.parse`,
   each grid page must print `PERIOD ENDING` with the edition's period end, and the two
   `FISCAL YEAR` headings must be the edition's fiscal year and the one before. Another date
   is BLOCK `period_mismatch`, another year BLOCK `heading_mismatch`, and a file with a null
   `printed_period` whose grid pages print no date is BLOCK `period_unconfirmed`. The rule
   runs on all 76 editions, which closes finding 4 of `docs/reviews/codex-2026-12-03.md`.
4. **Each page is read in one upright frame.** One function gives a page's frame, and
   `words`, `render`, `Page.rotation`, the Textract call and every crop use it.
   - A page with glyphs. When more than half of them are drawn a quarter turn round the same
     way, the frame is a quarter turn on from the page's `/Rotate` (fact 7). Every other such
     page reads as today. `WORDS` becomes 2, so every word key changes, and the 56 fixtures
     regenerate on purpose with another tool string and the same words and rules.
   - A page with no glyph has no frame of its own (fact 18). Its `TablePages` record gains
     `turn`, the clockwise turn that sets its pages upright, which a person reads from the
     rendered page. A wrong turn gives Textract a page on its side, and the title rule of
     shape 3 then stops the edition.
5. **The band is `TABLE P-1` in capitals, as whole words.** `_is_p1` no longer upper-cases
   the band and no longer takes `TABLE P-10` (F067, fact 9). So no text edition needs a
   `TablePages` record, and the 26 records are the scans'.
6. **Rows, names and seams.** A row that starts or ends inside FY2008 to FY2026 takes
   `since`, `until` or `periods`, as "What step 7's seams need" of
   `docs/plans/rows-short-forms.md` shows. The first change to the rows file deletes
   `tests/golden/qcmr_positions_rows_at_9c9b203.toml` and its test. A name takes fiscal
   years, and a spelling that the scans alone print is an alias with the shas of its files
   (design section 7.2). The seam candidates, from facts 10 and 11:
   - `Streets` is the department in FY2008 to FY2013 and from FY2026 (QPOS-Q12, design
     section 5.1). No row prints the bare label in FY2014 to FY2017, where `Streets -
     Transportation` and `Streets - Sanitation` print. It is `group=streets_with_sanitation`
     in FY2018 to FY2025. S7-F pins the ids on the two sides of FY2013 Q4 and FY2014 Q1, and
     S7-C those of FY2017 Q4 and FY2018 Q1.
   - `Commerce` is `group=commerce_with_aviation` in every edition from FY2009 to FY2023, by
     the footnote the FY2024 editions print (decision 21). In FY2008 the row is `City Rep. /
     Commerce`, a group that the page names, so design section 7.2 loses the sentence that no
     page names a group (F055). The registry's names `Streets` and `Commerce` take years.
   - S7-C also: Community Schools and Pre-K, Education, and Children and Families, FY2019 Q4
     to FY2021 Q1, and the two Planning and Development rows of FY2018.
   - S7-F also: Fairmount Park and Recreation, then Parks and Recreation, FY2010 Q4 to FY2011
     Q4.
   - A prior-year cell that prints the count of the row its row replaced (fact 22) is left
     out by a `[[dataset.withheld]]` record with its reason, as decision 23 did (answer 6).
     Whether a seam is one office that replaces another is a call the owner may overturn, so
     each record is listed for his reading. The pull request that
     adds one tests the release rows of that row's prior year on both sides.

   Whether two labels are one entity is often not printed. The Build takes the old registry's
   reading where no page settles it, lists each such choice in its pull request under "Calls
   the owner may overturn", and records it in `docs/deviations/step-07.md` (`CLAUDE.md`,
   "Fewer stops in a build").
7. **OCR.** A scan has one `WordSourcePlan`, with source `ocr`, no pages and no compared
   source, and one `TablePages` record. `plan_parse` gives such a file one word job for its
   declared pages alone, and `ocr_missing` lists the declared pages with no archived
   response.
   - An edition with a missing response stops alone. Its tables are not parsed, its gate
     holds BLOCK `ocr_missing`, and every other edition parses, checks and releases (design
     sections 4.5 and 18). Design section 4.4 loses the `OcrNeeded` that stopped the run.
   - `datadesk ocr` prints the plan. With `--spend` it renders each page at 300 dpi in its
     frame, calls `AnalyzeDocument` with `TABLES`, as the old repo did, and writes one object
     with `put_immutable` at `ocr/<sha>/<page>/<config-hash>.json` (design section 4).
   - A response names no file, page or size (fact 19). So the object is an envelope that a
     pure function of `core/ocr.py` builds: the file's sha, the page, the config, the turn,
     the page's width and height in points in its frame, the sha256 of the raw response, and
     the raw response as text. `textract_to_document` takes the envelopes. It refuses one
     whose sha, page or config is not its key's, or whose response has another sha256, and it
     gives each WORD block a word with its confidence and its box in page points.
   - `Page` refuses an OCR word with no confidence or with a style (the note "What an OCR
     word carries"). `ObjectStore` gains `list`, and `Deps` gains `ocr`. `load_settings`
     reads `DATADESK_TEXTRACT_ACCESS_KEY_ID`, `DATADESK_TEXTRACT_SECRET_ACCESS_KEY` and
     `DATADESK_TEXTRACT_REGION`, and only `ocr` needs them. `datadesk fixture` writes an OCR
     page's fixture from its archived envelope.
8. **A page with no drawn rule binds a shared caption in printed order.** A scan has no rule
   band. There the k-th occurrence, from the left, of a caption that several groups share,
   such as `General`, binds to the group whose own caption prints k-th from the left. The
   binding follows the printed order of the groups and never the era's, so a page that swaps
   two groups gives `columns_out_of_order` (design section 2.2). `bound_by` stays `caption`
   on such a page, and `to_release_rows` takes what each page was bound by from the cut. A
   page whose captions Textract cannot give gets a HEADER_ILLEGIBLE note and binds by lane
   order. S7-E reports how many of the 52 pages need one.
9. **Blank cells, the floor, and cells with no value.**
   - A value cell with no word is BLOCK `blank_cell` on its edition, unless a note of the new
     kind `BLANK_CELL` names its page, its row's printed label and its column. This closes
     68-2, where a number read as blank passed the gate. `NoteKind` gains the member with its
     pin and its design line (hard rule 6). Fact 14's 12 cells get 12 notes.
   - A cell that a note makes blank publishes as a row with `value` and `printed` null, the
     box of its lane and line, and the proof `unchecked`. The CSV reader gives null for an
     empty field, so an empty `printed` would not read back.
   - A cell with a null reading publishes as a row with `value` null, `printed` the words
     Textract read, `review_id` the reading's id and the proof `unchecked` (answer 5). The
     dataset's notes say how many such rows a release holds, and a test holds the count.
   - `to_release_rows` still raises for a dash and a not-applicable mark, which step 9
     shapes.
   - A cell with any OCR word under the floor is `Unreadable` with `low_confidence`, an OCR
     dash or not-applicable mark included (F027, F039). A reading that is refused or stale
     leaves it `Unreadable` (F028). `verify_cell_provenance` applies the floor as `assemble`
     does (68-16). `apply_reading` holds a reading to the cell's box and word source as well
     as its text (68-4). The source of a cell's rules is its own page's (F038).
10. **The reading rule is decision 13's, for the cases the scans print.** `transliteration_ok`
    takes clauses 1 to 5 of design section 16.2. `apply_reading` takes clause 6, where every
    step 7 reading is on an OCR page, and clause 8, a reading that confirms the number the
    words already read. `load_records` runs clauses 1 and 6, which need only the record's
    text and source. `assemble` knows the column, so it refuses a reading with a point in a
    count column, and a count cell with two number words takes a null reading alone, since
    VAL calls that two cells in one lane. Clause 7, clause 8 on a text layer and the marks
    of an `Unreadable` cell wait for step 8, whose cash pages print them (decision 18).
11. **Readings and their sheets follow answers 4 and 5.** For each cell under the floor the
    Build agent reads a 200 dpi crop and writes a `[[reading]]` with the fields of
    `ReviewedReading`. The reading confirms Textract's digits, restores a sign or a pinned
    look-alike, or is null when the crop shows other digits. A sum that fails on a scan sends
    the agent to the crops of its operands, and a cell that Textract misread at any
    confidence gets a null reading. `datadesk readings <folder>` is a new command, since
    `crops` cannot do it (fact 23). For each reading in the checkout it cuts the reading's
    box from the page in its frame, and it writes one sheet for each edition with the crop,
    the words seen and the value. A test holds the sheets to the records one to one. The
    owner's look at the sheets comes before the release run of S7-I, and that pull request
    records his words, as step 4 recorded his look at the row crops.
12. **Acknowledgments.** The loader reads each expectation as design section 8.4 writes it,
    with `operands`, the total first and the parts sorted, and sorts parts that a record
    gives in another order. A dash read as zero is written `"0"` (67-12). `AckKind` joins
    `test_closed_lists_are_pinned` (67-11). `check_all` matches the acknowledgments of an
    edition's files, `proof_of` takes the gate of its own report (69-3), and a check set that
    matches no table is BLOCK `check_set_unmatched` (finding 2 of the December 3 review).
    `propose_rekey` and `LegacyAck` are in `core/acks_migrate.py`. `datadesk acks migrate
    <file>` reads the old records, runs the new checks and prints the proposed TOML, which
    the pull request shows beside the old records. An old record becomes one acknowledgment
    with an expectation for every failure its cell causes, each with its check id, its
    operands and its page in the whole report. The seven land in six files of
    `data/acks/qcmr_positions/`.
13. **The release accounts for every indexed edition.** `check_all` reads the index. A
    current edition of a dataset's series that no parse gave a table gets a `CheckedEdition`
    whose gate holds BLOCK `not_parsed`, so `plan_release` names it as left out and keeps its
    previous rows (finding 3, 72-5). The dataset's notes in `catalog.toml` name FY2008 Q2 and
    say why (decision 5), and the manifest carries them.
14. **What step 7 leaves for a later step.** Each waits for the step that first needs it, and
    S7-I moves its note in `docs/plan-notes.md`.
    - Step 8: an operand that names its table (67-1), the compared source of a word job, the
      rest of the reading rule (shape 10), the refusal of a second CUTOFF note (F076), the
      FY2007 reports (fact 17), and `datadesk fixture` and `crops` messages for wrong bytes
      (73-14) with the retry of an archive read (73-10).
    - Step 9: the dash rule reader, and the row of a dash or a not-applicable mark.
    - Step 13: the plan that `--publish` holds to (73-20), and one runner for the commands of
      `shell/cli.py` (73-1).
    - No step yet: FY2027 Q1, whose cover needs a font map (QPOS-Q38).

## Pull requests

One GitHub stack, bottom first. Each pull request also touches `docs/design.md`,
`docs/deviations/step-07.md`, `docs/progress.md` and `docs/plan-notes.md` for what it builds,
`docs/evidence/coverage.tsv` for the quirks it handles, the pins of
`packages/checkedtables/tests/test_library_shape.py` for the kit types and lists it changes,
`tests/test_purity.py` for the outside names its pure modules import, and `CLAUDE.md` when it
adds a command. Paths below drop `packages/` and the `src` folders. A test of step 5 or 6 that
holds a claim about the 20 editions of FY2022 to FY2026 (fact 16) keeps that claim under a
named range, and is never loosened. A test that the design asks of every indexed edition
grows with the index.

### S7-A, `step-07/a-archive`: the records file and the 56 older reports

Builds on `main`. `feat(datadesk): archive the QCMR reports of FY2008 to FY2021`.

- Files: `datadesk/core/records.py`, `context.py`, `parse_plan.py`, `checks/run.py`,
  `fetch.py`, `watch.py`, `catalog.py`, `datadesk/shell/loaders/records.py` and its
  `catalog.py`, `datadesk/shell/gather.py`, `run_fetch.py`, `cli.py`, their tests,
  `datadesk/data/catalog.toml`, `data/index.jsonl`, `data/records/qcmr/` with 26
  `[[word_source]]` tables, `docs/evidence/inventory/qcmr.tsv`,
  `tests/test_archive_inventory.py`, `tests/test_held_reports.py`,
  `tests/test_table_catalog.py`.
- Owns L1. Builds shapes 1 to 3 but the title rule. Proves on built texts the refusals of a
  word source, that an unused record stops its own edition alone, that a scan's sha is
  indexed with a null period, and that the same sha with no record is refused as
  `period_unreadable`. The
  catalog test counts three scopes for each of the 76 indexed editions, 228 in all (F078).
  The inventory's 56 new rows hold the shas of the table at the end, and `checked` holds the
  day `shasum` of the saved file equalled that sha.
- Runs, recorded in the pull request, after the owner's go: `datadesk fetch qcmr --saved`,
  which writes 56 PDFs of 260,217,898 bytes to the archive bucket.

### S7-B, `step-07/b-reader`: a sideways page reads upright

Builds on S7-A. `feat(datadesk): read a page whose text is drawn sideways`.

- Files: `datadesk/shell/adapters/pdf_pdfplumber.py`, its tests, the 56 word fixtures, four
  new ones for FY2014 Q3 and FY2016 Q2, `tests/test_word_fixtures.py`.
- Builds the first half of shape 4. Proves that a page of each `/Rotate` of fact 7 reads as
  whole words that start `TABLE P-1`, that its render is upright, and that a page with two
  turned glyphs reads as before. Shows that each of the 56 fixtures differs from `main` in
  its tool string alone, and that
  `test_the_plan_of_the_20_tables_gives_the_pinned_data_files` passes untouched.
- Runs, recorded: the fixture regeneration test on the saved folder.

### S7-C, `step-07/c-text-editions`: FY2014 Q3 to FY2021 Q4

Builds on S7-B. `feat(datadesk): parse and check Table P-1 of FY2014 Q3 to FY2021 Q4`.

- Files: `datadesk/core/tables/qcmr_positions.py`, `data/rows/qcmr_positions.toml`,
  `data/registry/`, `data/catalog.toml`, 60 word fixtures, `tests/test_qcmr_positions.py`,
  `tests/test_p1_pages.py`, `tests/test_registry_data.py`, `tests/test_positions_checks.py`,
  `tests/test_positions_release.py`, `tests/test_rows_short_forms.py`, the golden rows file.
- Owns C6a. Builds shapes 5 and 6 and the title rule of shape 3. Proves on the fixtures: the
  30 editions parse with no BLOCK finding, each with its two grid pages, its row count and
  ten columns bound by caption. No ink is lost on the 60 pages. Every department label
  resolves through the registry. The 30 gates pass with no acknowledgment (fact 8). A page
  of FY2026 Q4 made to print `JUNE 30, 2025`, or `FISCAL YEAR 2027`, stops its gate. No
  release row gives Children and Families the 40 of fact 22. The pinned data files of the 20
  newer editions are unchanged.
- Runs, recorded: `test_each_held_report_parses_whole` on the 50 text reports.

### S7-D, `step-07/d-ocr`: Textract responses for the declared pages

Builds on S7-C. `feat(datadesk): read declared pages of a scan through Textract`.

- Files: `datadesk/core/ocr.py`, `parse_plan.py`, `records.py`, `checks/run.py`,
  `datadesk/shell/adapters/textract.py`, `s3.py`, `pdf_pdfplumber.py`, `ports.py`,
  `settings.py`, `run_ocr.py`, `run_parse.py`, `report.py`, `cli.py`, `loaders/records.py`,
  `checkedtables/words.py`, their tests, `tests/shell/fakes.py`, `data/records/qcmr/` with
  26 `[[table_pages]]` tables.
- Owns L2 and L3. Builds shape 7 and the second half of shape 4. Proves on built envelopes
  that a word's box, text and confidence come from its WORD block, that two envelopes
  swapped under each other's keys are refused, that a second `ocr` run plans nothing, and
  that one missing response closes its own edition's gate alone. Before the spend, the
  owner agent renders each of the 52 declared pages, confirms its title by eye and reads
  its turn, since facts 5 and 18 are Tesseract's. Page 34 of FY2009 Q4 is a test of the
  turn.
- Before the runs, the owner adds the three `DATADESK_TEXTRACT_*` values to `.env`.
- Runs, each recorded and each after the owner's go in that session: the adapter's contract
  test on the first of the 52 pages, whose response is archived, then `datadesk ocr`, which
  must plan 51, with `--spend`. That is 52 paid calls in all. The pull request records the
  page count that Textract billed.

### S7-E, `step-07/e-ocr-pages`: what the kit does with an OCR page

Builds on S7-D. `feat(checkedtables): bind and read a page that has no drawn rule`.

- Files: `checkedtables/columns.py`, `pipeline.py`, `assemble.py`, `records.py`, `lex.py`,
  `datadesk/core/records.py`, `checks/run.py`, `release/provenance.py`, `release/rows.py`,
  `release/encode.py`, `datadesk/shell/loaders/records.py`, `report.py`, `cli.py`, their
  tests, 52 word fixtures of the scans' grid pages, `tests/test_p1_captions.py`,
  `tests/test_positions_release.py`.
- Owns L5. Builds shapes 8 to 10 and the command of shape 11. Proves on built pages each
  case of shape 9, with a number made blank in a copy of a fixture stopping its gate. Proves
  that a blank cell's row and a null reading's row pass the release planner and read back
  from both file formats. Proves on a fixture with no rule that two swapped group captions
  give `columns_out_of_order`. Proves on the 52 fixtures that each page binds ten columns,
  and holds the three groups' columns of each page to their printed places. Reports the
  pages that need a HEADER_ILLEGIBLE note and the count of cells under the floor, edition
  by edition, beside fact 12.

### S7-F, `step-07/f-scans`: FY2008 Q1 to FY2014 Q2

Builds on S7-E. `feat(datadesk): parse Table P-1 of the 26 scanned editions`.

- Files: `datadesk/data/rows/qcmr_positions.toml`, `data/registry/`, `data/catalog.toml`,
  `data/records/qcmr/` with the readings and the notes, `tests/test_qcmr_positions.py`,
  `tests/test_registry_data.py`, `tests/test_held_reports.py`.
- Owns C1a, C5 and C6b. Builds shapes 6 and 11 for the scans. Proves that every reading,
  every note and every word source record is used, that each alias of an OCR spelling names
  its files, and that no ink is lost on the 52 pages.
- Runs, recorded: `datadesk readings` for the sheets, and
  `test_each_held_report_parses_whole` on all 76. The pull request gives the owner the
  sheets and the count of null readings.

### S7-G, `step-07/g-acks`: acknowledgments, and FY2008 Q2 stays closed

Builds on S7-F. `feat(datadesk): load acknowledgments and migrate the seven old records`.

- Files: `datadesk/shell/loaders/acks.py`, `datadesk/core/acks_migrate.py`, `checks/run.py`,
  `release/proof.py`, `cli.py`, `checkedtables/checks/acks.py`, their tests,
  `data/acks/qcmr_positions/`, `tests/test_positions_checks.py`.
- Owns C2, C3, C4 and L4. Builds shape 12. Proves that a covered WARN failure is left out of
  `render_text` (67-10), and that an acknowledgment whose residual no failure has stops its
  edition. Applies decision 35: the seven old records give six acknowledgments, and the
  District Attorney's record and the +10 and -9 of FY2008 Q2's TOTAL ALL FUNDS are named as
  unmatched.
- Runs, recorded: `datadesk acks migrate` on the old repo's file. If `uv.lock` still has no
  YAML reader, the pull request adds one to the shell alone.

### S7-H, `step-07/h-names`: evidence that each older number has the right name

Builds on S7-G. `test(datadesk): hold the older editions to the old release and to labeled pages`.

- Files: `docs/evidence/baseline/`, `docs/evidence/resolved/qcmr_positions.tsv`,
  `docs/evidence/labeled/qcmr_positions.tsv`, `docs/evidence/crops/`,
  `tests/test_positions_names.py`, `tests/test_evidence.py`.
- Owns P1. Tests and evidence alone. The baseline gains the 3,474 rows of fact 14, rebuilt
  from the old release under its pinned manifest. The labeled file gains cells of two scan
  pages and two sideways pages, each tied to its row label and captions. Shows P1's tests
  failing on two departments swapped in one edition, and the first failing on a changed
  value of FY2008 Q2.
- Stops for the owner's look at the four rendered pages and at the reading sheets of S7-F.

### S7-I, `step-07/i-release`: the release of 75 editions

Builds on S7-H. `feat(datadesk): release Table P-1 from FY2008`.

- Files: `datadesk/core/checks/run.py`, `release/plan.py`, `shell/report.py`, their tests,
  `data/catalog.toml`, `tests/test_positions_release_plan.py`, `tests/test_canary.py`,
  `tests/test_catalog_data.py`, `docs/followups.md`.
- Owns C1b. Builds shapes 13 and 14. Pins the new data files.
- Runs, each recorded and each after the owner's go: `datadesk check`, `datadesk release
  <id>` as a plan, and then with `--publish`. Before the last, the owner reads the step's
  "Calls the owner may overturn" in one sitting.
- Sets the step's row in `docs/progress.md`.

## Risks to probe

1. **The City's scans may read worse than the old cuts.** Fact 12 counts other bytes, and the
   City's files of FY2008 are less than half the size of the owner's copies. S7-E reports the
   real count of cells under the floor before S7-F reads any.
2. **Facts 5 and 18 are Tesseract's.** A wrong page or turn in a `TablePages` record costs a
   paid call and fails the title rule of shape 3. S7-D looks at each page first.
3. **The frame rule on pages nobody looked at.** Fact 7 rests on five pages. S7-B counts the
   turned glyphs of every page of the 56 files, and shows that no page sits near one half.
4. **A shared caption on a real scan.** Shape 8 is untried on OCR geometry, and a caption
   word that Textract drops shifts every occurrence after it. If the 52 fixtures show that
   it binds wrongly on any page, S7-E stops and proposes a scan of the 52 real pages before
   it writes a second rule.
5. **Margin digits and wrapped rows on scans.** Fact 11's prefixes may be the sideways page
   number, as on the text pages, or OCR noise (QPOS-Q10). `_LINE_NO` takes one or two digits
   and `I`. S7-F reads the word boxes and says which.
6. **FY2008 Q2 may not give the 11.** C3's paragraph says what happens then.
7. **A digit misread above the floor.** The floor does not see it. Only a sum that fails
   does, and a row whose misread cell is in no failing sum publishes the wrong number.
   Every P-1 cell is in a fund split or a variance and in a column sum, so one wrong digit
   fails at least one. P1's comparison with the old release is the second net.
8. **The release bytes of the 20.** `WORDS` and the registry both change. S7-B, S7-C and S7-F
   each show `PINNED_DATA_FILES` of `tests/test_positions_release_plan.py` unchanged, or
   stop.
9. **Textract is not repeatable.** A response is written once and never asked for again, so
   the fixtures of S7-E come from the archived bytes. The first whole run reads 76 reports
   and 52 envelopes, and S7-I records its time with no budget.
10. **Codex's sandbox has no network.** It cannot reach R2 or Textract, so the owner agents
    record the runs of S7-A, S7-D, S7-F and S7-I, and Codex reads the saved folder and the
    fixtures.
11. **Sizes.** Design section 12 gives `core/ocr.py` 90 lines, `adapters/textract.py` 80,
    `core/acks_migrate.py` 140 and `core/records.py` 370. `shell/cli.py` is at 437 against 246
    and gains three commands. S7-A, S7-D and S7-E are the largest diffs, and the readings of
    S7-F may run to several hundred records.

## Notes this plan leaves

`docs/plan-notes.md` changes with the pull requests. Each removes the parts it builds of the
notes that name the step 7 plan: "What an OCR word carries", "The City's feed lists QCMR
reports back to 2006", "What step 5 leaves for the step 7 plan", "The acknowledgment loader",
"What an acknowledgment record must hold for the gate", "`verify_cell_provenance` applies no
dash rule and no confidence floor", "The loader's digit check and a footnoted reading
disagree", the step 5 and step 6 follow-ups for this plan, the three findings of the December
3 review, and "The short forms of the rows file". New notes: for step 8, the items of shape
14. For step 13, that none of the owner's 55 copies of the QCMR of FY2008 to FY2021 has the
City's sha (fact 3), and that the Wayback Machine holds the City's older uploads at
`phila.gov/finance/pdfs/`, `phila.gov/investor/pdfs/` and `phila.gov/reports/pdfs/`. The note
on FY2027 Q1 stays.

## The 56 files

The sha of each City file is the one a browser computed from the City's address, and `shasum`
of the saved file gives the same. The P-1 pages of a scan are Tesseract's (fact 5), and those
of a text edition are the run that fact 8's parse found. "Sideways" is fact 7.

| Edition | Period end | Pages | Bytes | sha256 | P-1 pages | Read |
|---|---|---:|---:|---|---|---|
| FY2008 Q1 | 2007-09-30 | 87 | 3,918,012 | `7b7bae79629090785261508bdbb8fc931e6b78da077d63595a18606b1b6ba6a2` | 40, 41 | scan |
| FY2008 Q2 | 2007-12-31 | 85 | 3,784,547 | `27abb15278d16ba05605d62eb6b14f8e38646d6039382f6b9b9b8382938f1182` | 39, 40 | scan |
| FY2008 Q3 | 2008-03-31 | 83 | 7,531,967 | `92b13848098414bf4baf88d291373aedc6456ec88b5e1da8d516f8b6b6da82ff` | 39, 40 | scan |
| FY2008 Q4 | 2008-06-30 | 85 | 7,306,201 | `19ccf3400f2f2ca5c7da3b2b08afe72dd6a34c2edd4b04bce17c36c7da78f7b8` | 40, 41 | scan |
| FY2009 Q1 | 2008-09-30 | 66 | 5,541,858 | `0bf39c1f50e23eb372044ff9693d354e463e1c2a0c28aa48ffcf8cbd65725f30` | 34, 35 | scan |
| FY2009 Q2 | 2008-12-31 | 68 | 6,639,020 | `73ee1399b74e6cdd9d5f503683f12adb98e2cae54a9c161248a6fc727dbddb45` | 34, 35 | scan |
| FY2009 Q3 | 2009-03-31 | 65 | 5,371,664 | `74264e52616f265cebecd33bf119997c4c275269551209988511b156b3d925f7` | 33, 34 | scan |
| FY2009 Q4 | 2009-06-30 | 65 | 5,967,135 | `dd05f1236aeb94dd0abd5eec080efee193daf95b175103213da8c1b73ca51d7b` | 34, 35 | scan |
| FY2010 Q1 | 2009-09-30 | 77 | 7,197,481 | `a4e3b3ad4520df538c8fb4679b5de3b2aa9bf016fe78dad73cb0d36cd58f0cb1` | 38, 39 | scan |
| FY2010 Q2 | 2009-12-31 | 76 | 5,782,977 | `51bb34487daa5c9e4f0badb1c9b78e0f83fc6c22d9c4c5724dc92a1d29547b21` | 36, 37 | scan |
| FY2010 Q3 | 2010-03-31 | 76 | 6,899,127 | `7f59b976dee19e5b1d4729f751abb7f283eb10f9a84094001e41ce8a28530845` | 36, 37 | scan |
| FY2010 Q4 | 2010-06-30 | 78 | 7,561,738 | `9c3262df400d83fc6aa10ae22bacf69ea763b4eb903fa38f267295e5a2096787` | 36, 37 | scan |
| FY2011 Q1 | 2010-09-30 | 80 | 9,020,957 | `b701e9ab971463f78596f5af73643181c9e2ee6564c11e2fd841d9001a8bd592` | 38, 39 | scan |
| FY2011 Q2 | 2010-12-31 | 66 | 1,608,800 | `74e24b10f79547bc246c22a7916f30fb8da4b6ef37c31fdb2476e12d7c3a140d` | 34, 35 | scan |
| FY2011 Q3 | 2011-03-31 | 66 | 6,715,388 | `688938f39fc6121afd728ada87e32b25b53252ed781a39100032b067b8519518` | 34, 35 | scan |
| FY2011 Q4 | 2011-06-30 | 65 | 5,702,133 | `d508b540b176e7d5c51d219d6d60a3b5123d38fc652232ecdf6c752740df8770` | 34, 35 | scan |
| FY2012 Q1 | 2011-09-30 | 64 | 5,355,099 | `52d7f3a0dbc4887134643d22e0c9ef4ecb25104c962443271707ebb49aeca40e` | 34, 35 | scan |
| FY2012 Q2 | 2011-12-31 | 80 | 5,450,960 | `b24c7ba1f7ece0fc3f64b9bdcaba5881e300a9f5ee60c0366152384c6b929a8e` | 38, 39 | scan |
| FY2012 Q3 | 2012-03-31 | 80 | 7,325,903 | `c8ddcefa4a1aa00102b8ec52dc2e1469d9bbf4d4e6fff0b52e0e3e762f66e57d` | 38, 39 | scan |
| FY2012 Q4 | 2012-06-30 | 69 | 5,946,313 | `afc6be998f39e141811607e272e3a41de7497560630807dcc7fa78d0316630fa` | 39, 40 | scan |
| FY2013 Q1 | 2012-09-30 | 82 | 14,254,981 | `10207cf4075d143b5d520d90d47fd373a7b1e0dfe780bcf7c6382b77363a818a` | 40, 41 | scan |
| FY2013 Q2 | 2012-12-31 | 72 | 14,530,154 | `ecec6a1828dbeaa9ed903d42228d2c4f6370add8157bd38126aa58cd84686322` | 37, 38 | scan |
| FY2013 Q3 | 2013-03-31 | 72 | 13,890,577 | `0511ea204dbaae70ad978a9d35e7906cd2b50ca603a1b7b308300b631e4a88b7` | 37, 38 | scan |
| FY2013 Q4 | 2013-06-30 | 88 | 2,931,068 | `f60406ba9310ee7d1375af6f917f146a8a7184cd70eacddc7a42dce88fb741ca` | 44, 45 | scan |
| FY2014 Q1 | 2013-09-30 | 66 | 13,081,830 | `7a58c8a8f62ac57e68fb84d2739082d44d66b4e4d565d20362b2d0104a72693d` | 35, 36 | scan |
| FY2014 Q2 | 2013-12-31 | 86 | 14,025,336 | `12624a3187feb3f64e5ab9eec2d3a23a6689fd32a73a3a4916d1ac4d56049d47` | 42, 43 | scan |
| FY2014 Q3 | 2014-03-31 | 94 | 2,458,645 | `0edf29b301d57421afa3f2fbb9b559f44079db62c88f384fcd7b0b193609ad5d` | 43, 44 | text, sideways |
| FY2014 Q4 | 2014-06-30 | 100 | 2,901,243 | `3e3024e503f84a545b3e2d3047eeaf93d2a23ff29f198d18507615fac354fb31` | 47, 48 | text, sideways |
| FY2015 Q1 | 2014-09-30 | 88 | 3,505,394 | `f839cb5eec396569028c220909a5354b87e233eaab07c183c4ed743eab564a88` | 43, 44 | text, sideways |
| FY2015 Q2 | 2014-12-31 | 90 | 3,248,153 | `cf2b58db2fb450ee09004a95dfb3995888b2f57d9f552c97eebd0ee8da5afb2d` | 41, 42 | text, sideways |
| FY2015 Q3 | 2015-03-31 | 92 | 3,604,539 | `eecb5a5bbe1f4d9e3dbf8384d2558e0d0a35e462d5989ab81ecd06a8277db7e7` | 43, 44 | text, sideways |
| FY2015 Q4 | 2015-06-30 | 88 | 2,709,016 | `bf4b2b4c2a09f6adc21aedae6a62afd54aa5eb96a9f9232e9aad0f458d7b6767` | 39, 40 | text, sideways |
| FY2016 Q1 | 2015-09-30 | 72 | 2,748,712 | `20d1a4b071a31d7aa48ac877ef09e18c4ae413b103adcf84852d5e14890a5d22` | 36, 37 | text |
| FY2016 Q2 | 2015-12-31 | 70 | 866,616 | `8953b59d939356316677258d0e6ef486978612dc01d6eeb45b5fc131169a1593` | 35, 36 | text, sideways |
| FY2016 Q3 | 2016-03-31 | 71 | 1,099,644 | `068ba57ffd631b314ef88ffde5501e53f10221f697ab8c14561c152d77436c38` | 35, 36 | text, sideways |
| FY2016 Q4 | 2016-06-30 | 84 | 1,072,644 | `b60e18c1f62ffdbc601d214eda039f6e7aae0a98c52e54b88d25ee719eb9bf2a` | 37, 38 | text, sideways |
| FY2017 Q1 | 2016-09-30 | 88 | 1,073,442 | `a3128e97601cf40508dc4981b51508d355f8582ef30e1c2fc710d4c16660baca` | 41, 42 | text, sideways |
| FY2017 Q2 | 2016-12-31 | 92 | 1,263,622 | `d25f1e2fc586d5e43392ac83168fe700ba9a0f265256a43951a866a5c9377c72` | 43, 44 | text, sideways |
| FY2017 Q3 | 2017-03-31 | 88 | 1,060,850 | `5d9eeb96c7dcc3d44b909779012bb5f0a6191afc779d8df6a890df6596b1f87c` | 43, 44 | text, sideways |
| FY2017 Q4 | 2017-06-30 | 88 | 1,249,906 | `c6155d594945a6fbfb91c1466444c908429e4155037461f9875fa996b448f16e` | 39, 40 | text, sideways |
| FY2018 Q1 | 2017-09-30 | 90 | 1,365,283 | `22adcb2a1defe64298c1433aa52a094f3e94d23d48a61a1a0190c3cbb0933eef` | 41, 42 | text, sideways |
| FY2018 Q2 | 2017-12-31 | 90 | 1,241,601 | `4c21b3dccda9bcd34d1d89809135f529dca487cc83b13b76dcc1775744f1ccf7` | 41, 42 | text, sideways |
| FY2018 Q3 | 2018-03-31 | 92 | 1,216,965 | `4b73cd4ed6884f13eb4850ac6494d69f8782b0bd6a0bd421b7be5a63e466a980` | 39, 40 | text, sideways |
| FY2018 Q4 | 2018-06-30 | 88 | 1,218,271 | `8522f43f78be6420f19498d2093312bb5af9036237e472f82c93a4a2ff3dd3a3` | 37, 38 | text, sideways |
| FY2019 Q1 | 2018-09-30 | 92 | 1,235,795 | `885a841c5cb3dfdc301890771082fec5d78397b98a6a41a3de4df4a996a82d80` | 41, 42 | text, sideways |
| FY2019 Q2 | 2018-12-31 | 92 | 1,209,035 | `1e9aa73d80d3ce9eeda97fa683d2d0bc2a31628d15c98776dd0e83569cedca80` | 39, 40 | text, sideways |
| FY2019 Q3 | 2019-03-31 | 94 | 1,298,256 | `66b1d1e516a24de265a04374af0a694a39a19caea6d6a70dc591909381e07a73` | 39, 40 | text, sideways |
| FY2019 Q4 | 2019-06-30 | 88 | 1,349,025 | `d929bfca211c40c3c83d3db9f592cfab863c7c4a23a446b099d7b6d9bcfb9ca6` | 39, 40 | text |
| FY2020 Q1 | 2019-09-30 | 92 | 727,111 | `869c24bd23afe00ef4f143037df2eb101f3a82ae2388a4a1589ea9fd7dc1e0c7` | 43, 44 | text |
| FY2020 Q2 | 2019-12-31 | 92 | 1,499,156 | `c81dee455fd48cac142aecf3b8ea579c9beadc24095f470e53b6c5b1dbc14a20` | 41, 42 | text |
| FY2020 Q3 | 2020-03-31 | 57 | 8,535,222 | `c3096b5a10c6fbfc24185c9203415fde1e7939bd47051bf57a277109860ded2f` | 34, 35 | text |
| FY2020 Q4 | 2020-06-30 | 74 | 9,693,618 | `21d216a2cea903ac1fa1ae4bc55dbf0fc8bfe8c50d8db11ba944a762e51d39e2` | 32, 33 | text |
| FY2021 Q1 | 2020-09-30 | 77 | 1,650,801 | `6f0ffb2372e3e23432263d0fd0f6e69719fd3c99dc5c018162f2e3a2c83b2c81` | 34, 35 | text |
| FY2021 Q2 | 2020-12-31 | 80 | 1,725,165 | `222473bbbcfeaf15037bd22bc55db5899235da1c6af875c981d72b3ad164cb3c` | 36, 37 | text |
| FY2021 Q3 | 2021-03-31 | 80 | 1,864,394 | `59bf9ca39a9a43218c5e310f4ad5f7caf6ac7ad49c2cfd2657ae633c44748acc` | 36, 37 | text |
| FY2021 Q4 | 2021-06-30 | 77 | 2,184,548 | `3d15787aab67cf4c81f18213067eafadd1ae5c5cabd4bad4c739215c0cde6299` | 33, 34 | text |

## Codex review

Codex reviewed commit `7799641f` on December 5, 2026. Its report is
`.codex-review/step-07-plan-7799641f.md`. It checked the byte count and the sha of all 56
saved files against the table above, and the old release's 3,474 rows and 34,728 cells. It
raised 19 findings, 12 as blocking. Each was checked against the plan's own lines, the
design, the code or a run. All 19 held, and the plan above is revised for each. Findings 8
and 14 led to two more questions for the owner, answers 5 and 6.

| # | Finding | How it was confirmed | What changed |
|---|---|---|---|
| 1 | S7-A could not fetch the scans: the loader refused a record of a sha the index lacks, and the fetch passes no record | `run_fetch.py`, line 73, `plan_fetch(fetched, repo.index, ())`, and the plan's own shapes 1 and 3 | Shape 1: a word source record waits until its edition is indexed. Shape 3: the fetch passes the records. L1 gains a test from the index of 20 lines, run twice |
| 2 | One missing OCR response stopped every edition | Design section 4.5: "An edition that still needs OCR is withheld the same way and the others release", and section 18 | Shape 7: that edition's gate holds `ocr_missing` and the rest go on. Tests in S7-D and in C1b |
| 3 | Nothing accounted for an indexed edition with no parse | `ReleaseInputs` holds `checked`, `datasets` and `previous`, and finding 3 of the December 3 review | Shape 13: `check_all` reads the index and gives such an edition a closed gate. C1b gains a test, on a first release and a later one |
| 4 | The frame rule cannot see a sideways scan, which has no glyph | Tesseract's best turn on the 52 pages: a quarter turn on 48, none on 4. Page 34 of FY2009 Q4 renders on its side | Fact 18. Shape 4: a `TablePages` record gives the turn of its pages, and S7-D reads it by eye |
| 5 | An archived response cannot prove its file, page or page size | Three old responses: `{"Pages": 1}`, no page in any block, boxes as fractions | Fact 19. Shape 7: an envelope binds the response to its file, page, frame and config, and S7-D swaps two |
| 6 | The registry would give the early `Streets` rows the wrong entity | `QPOS.md`, line 100, design section 5.1, and the plan's own fact 11 | Shape 6: the department in FY2008 to FY2013 and from FY2026. C6b pins FY2013 Q4 and FY2014 Q1 |
| 7 | No code makes the owner's reading sheets | `report.py`, line 200: a crop row is `first` or `last`. `cli.py`, line 301, reads the text layer | Fact 23. Shape 11 and S7-E: `datadesk readings`, with a test that holds the sheets to the records one to one |
| 8 | The reading check accepts a dropped sign and a joined pair | A run at `f2b2588`: both calls of fact 20 return true. Design section 16.2, clauses 4 and 5, and decision 18 | Fact 20, shape 10, L5 and S7-E. The owner's answer 5 says what a misread digit gets |
| 9 | An empty `printed` does not read back, and an accepted unreadable cell stops the planner | `encode.py`, `_value_of`: an empty nullable field reads as null. `to_release_rows` raises for a cell that is not an `Amount` | Shape 9: `printed` null for a blank cell, and a row shape for a null reading. S7-E runs both through the planner and both formats |
| 10 | P1 skipped the 600 values of FY2008 Q2, which has no release row | The plan's own P1 and C1b | P1 has two tests, on the parsed cells of all 56 and on the release rows of 55 |
| 11 | A known residual could be covered under the wrong check | `qcmr-positions.yml`, lines 48 to 52 of the old repo: 424 and 111 give 535, and so do Civilian and Uniform | Fact 21, C2, C3 and shape 12: every failure of each cell, by check id, operands and page |
| 12 | C5 passed with a parser that ignores the declared pages | The plan's own C5, and `qcmr_positions.py`, line 157, where the used id and the run are two values | C5 gains a third test, with a wrong record for P-1 itself |
| 13 | Ten bound columns do not show that a shared caption bound rightly | Design section 2.2: "Binding equal fund captions by order would pass a page that swaps two groups" | Shape 8 binds by the groups' printed order. S7-E swaps two group captions and holds each group's columns to their printed places. Risk 4 |
| 14 | The education seam left open who owns a prior-year count | A run on the City's bytes: the two rows of fact 22 | Fact 22 and shape 6. The owner chose to leave such cells out (answer 6) |
| 15 | The loader's refusals had two owners, and one was missing | The plan's own shape 1 and S7-A, and design section 3.2 on an occurrence key | Shape 1 gives each record kind's refusals to the pull request that lands its reader |
| 16 | The catalog test would lose coverage if held to 20 | `tests/test_table_catalog.py`, lines 95 and 271: every indexed version, three scopes each | S7-A owns it and counts 228. The rule for old tests now tells a claim about the 20 from a claim about the index |
| 17 | The paid run was 52 calls in one place and 53 in another | The plan's own answers section and S7-D | S7-D: the contract test's page is the first of the 52, and `ocr` then plans 51 |
| 18 | The note for step 13 said more than fact 3 shows, against decision 4 | Design section 16, decision 4, on held copies of the supplemental reports | The note names the 55 QCMR copies alone |
| 19 | Risk 7 named release `2026.12.02`, whose variance rows the pins no longer equal | `docs/progress.md`, the note on `PINNED_DATA_FILES` | Risk 8 and S7-B name `PINNED_DATA_FILES` |

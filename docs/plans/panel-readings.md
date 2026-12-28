# The panel reading

The plan of piece 2 of `docs/queue.md`, the panel reading of design section 16.6 (decision 52).
A run under the standing go builds it (`CLAUDE.md`, decision 53). It is not a numbered build
step, so it holds its own check table (`docs/plans/README.md`), and `docs/deviations/step-08.md`
records what it changes in the design. It is built on `main` at `b99e22a`. Its release is
compared with release `2026.12.25`.

The owner's goal is to stop reading scanned cells. A panel of readers reads each scanned cell
that has no value, code picks the value from what they read, and the release says how sure each
reading is. He approves the rule and its thresholds once, on a score page. That page is stop 7
of the standing go, and it is the one stop of this piece.

The piece is one stack of three pull requests. All three are built and verified before the
stop. Nothing is published before his answer.

## The counts

Every count here comes from a run of December 23, 2026 at `b99e22a`. `inventory.py` parses and
checks every edition as `datadesk check` does (301 seconds, 2.9 GB) and writes one line for each of
the 150,464 cells of the scanned pages, with its words' confidence, its record and each sum that
reads it. The other scripts read that file. They are out of git, in
`/Users/nhand/DataProjects/phillyledger/.cache/panel-plan/`.

**The cells the rule reads.** A cell is the rule's when it sits on a scanned page, has no record
of the owner's, holds a number or one glyph and not a label, and either has no value or is a
number that `unpinned_values` names (`count2.py`, `count4.py`, `unpinned.py`).

| Dataset | Edition | Gate | Null reading | Reads as no number | Unpinned number | Read in |
|---|---|---|---:|---:|---:|---|
| `qcmr_cash` | FY2008 Q1 | passes | 3 | 0 | 0 | this piece |
| `qcmr_obligations` | FY2008 Q1 | held | 261 | 0 | 0 | piece 3 |
| `qcmr_obligations` | FY2008 Q2 | held | 239 | 0 | 0 | piece 3 |
| `qcmr_personal_services` | FY2008 Q2 | held | 0 | 80 | 475 | piece 3 |
| all | | | 503 | 80 | 475 | 1,058 |

Of the 80, 74 are a lone `o` or `O`. Of the 475, no exact `BLOCK` pass reads 233, and one reads
the other 242 beside another unpinned number, which pins neither (decision 46). Piece 3 holds
1,055 cells and counts them again, since a reading of one can pin another. Two more null readings,
in Table O-2 of FY2013 Q3, hold the label words `Award under` and `appeal`, so they are not the
rule's.

The rule decides three cells in this piece, the ones whose edition already passes its gate. They
are A009, A013 and A063 of decision 50, all on page 71 of the FY2008 Q1 report. He left them
blank when he signed batch 1 on December 21, 2026.

| Cell | Table, row and column | The scan read |
|---|---|---|
| A009 | `qcmr_cash_revenue`, `line=sales_tax`, `m04` | 11.8 |
| A013 | `qcmr_cash_revenue`, `line=business_income_receipts_tax`, `m09` | 23.6 |
| A063 | `qcmr_cash_expense`, `line=debt_service_long_term`, `m10` | 3.6 |

**The cells the panel reads for the score.** 600 scanned cells whose digits an exact sum already
proves, in `docs/evidence/panel/score_cells.tsv`, 301 in the half that sets the thresholds and
299 in the half that scores (`split.py`). They hold 2,496 digits, 231 of them a 6 and 262 an 8,
on 194 pages of 28 files.

| Table | FY2008 Q1 | FY2008 Q2 | The other 26 scans | All |
|---|---:|---:|---:|---:|
| `qcmr_personal_services` | 111 | 100 | 169 | 380 |
| `qcmr_obligations` | 43 | 48 | 32 | 123 |
| `qcmr_positions` | 5 | 38 | 43 | 86 |
| `bib_history` | 0 | 0 | 6 | 6 |
| `qcmr_cash_lifecycle` | 2 | 0 | 3 | 5 |
| all | 161 | 186 | 253 | 600 |

**The calls.** 603 cells in batches of 19 are 32 batches. Each model reads every cell twice.

| Reader | Calls | Reads of a cell | Route |
|---|---:|---:|---|
| `gpt-6.3-astra` | 64 | 1,206 | `codex exec` |
| `gpt-6.2-sol` | 64 | 1,206 | `codex exec -m gpt-6.2-sol` |
| `claude-opus-5-6` | 64 | 1,206 | `claude -p` |
| the digit classifier | 0 | 603 | `datadesk panel ink`, on this machine |
| Textract | 0 | 603 | the archived envelopes, paid for once |

192 model calls in all, none billed by use ("The readers", below). No Textract call and no
`--spend`.

**What the owner sees on the score page.** `docs/evidence/panel/scores.md`, which code writes.

1. The 600 cells by table and edition, and how they were split before any read.
2. The thresholds, the grid they were picked from, and the count behind each pick, all from the
   setting half.
3. For each reader and for the rule, on the scoring half: the cells it got right, the cells
   where its read allowed the right value, and the cells where it was sure and wrong.
4. The rule by grade: how many cells took `agreed` and `uncertain`, and how many of those were
   right. For an uncertain cell, whether the first value was right and whether the right value was
   listed. No score cell takes `proven`, since its sums are kept back. The page gives the share of
   cells whose candidates hold the proven value, under that name. One sentence says that these
   cells were ranked with no sum, that a released uncertain cell is ranked by its sums first, and
   that its share is therefore not measured.
5. The same by pair of digits: 6 and 8, 5 and 6, 8 and 9, 0 and 8, 3 and 8, and the rest.
6. The cells where all three models gave the same wrong value, and what the classifier said.
7. The four open things of section 16.6, each with the run's numbers.
8. The three cells of the first batch: each reader's reads, the candidates, the sums under each, the
   grade, and the value the release would publish or the sum that holds the edition. It says that he
   left them blank on December 21.
9. Each clause of section 16.6 that this piece rewrote, as it stood and as it stands
   (pull request 3 adds this item).
10. One question: does he approve the rule and its thresholds as the page gives them.

**What is published.** Nothing changes before his answer. After his yes, one release adds no
row and removes none. Up to three rows of `qcmr_cash`, edition `qcmr:2007-09-30:none`, go from
no value to the value the rule gives, the three cells above. A cell with no candidate keeps its
null row. If a `BLOCK` sum fails with a cell's value, the edition is held (clause 10): the release
keeps its earlier rows, and none of the three changes.

## The owner's decision

Row 52 of design section 16 holds his words and the five lines he was shown. Two matter most here.
"Scoring: the panel is scored first on cells where an exact sum already proves the digit, so
"uncertain" carries a measured error rate." And "You would approve the rule and its thresholds once,
then read one page of scores per batch." Entry 141 of `docs/deviations/step-08.md` lists where
section 16.6 says more than he saw.

## What a run found

1. **Which cells need the rule.** Of the 150,464 cells, 24,649 are blank and 116,000 are numbers
   read with every word at or over the floor. 5,731 numbers have a word under the floor and no
   record. An exact `BLOCK` sum that passes reads 5,498 of them, and the other 233 are in Table O-3
   of FY2008 Q2. 3,499 cells take their value from a record: 3,230 readings that a build wrote and
   269 records of the owner's (182 readings, 84 corrections, 3 untested readings). 505 cells have a
   null reading, and 80 read as no number and have no record (`count1.py`, `count2.py`).
2. **The proven cells.** A cell is hard when a word of it is under the floor or a record gives
   its value. An exact `BLOCK` pass whose every other cell is sure reads 5,146 hard cells that
   have no correction. The value of 4,685 is one digit, and in 4,422 that digit is a 0. So the
   sample takes every one of the 461 whose value has two or more digits, 75 of the lone digits,
   and the 64 cells with a correction that an exact `BLOCK` pass reads (`split.py`).
3. **Another report.** For 499 of those 5,210 cells another edition prints the same figure from a
   text layer or from words at or over the floor (shape 7). In 498 every such edition prints the
   proven value. In one, an edition prints 520 for a proven 524. 134 of the 600 have one: two or
   more editions print the proven value for 131, and one does for 3 (`split_editions.py`).
4. **The routes work.** One probe of three signed cash cells that no exact sum reads, A001 to
   A003, with the prompt of `.cache/astra-review/batch-1/runs/blind/b01/prompt.md`:
   `gpt-6.3-astra` answered in 50 seconds, `gpt-6.2-sol` in 67 and `claude-opus-5-6` in 16.
   The Codex session files name the two models. `codex login status` prints "Logged in using
   ChatGPT". `claude auth status` gives `authMethod` `claude.ai` and `subscriptionType` `max`.
   No `OPENAI_API_KEY` and no `ANTHROPIC_API_KEY` is set. The prototype's ten batches of 19
   cells took 996 seconds in all. In Codex's `--json` log an opened image is a `tool_call` item
   that names no file, and the session file shows a script that built the path from variables.
   So no Codex log tells which image a reader opened.
5. **No third vendor has a covered route.** No Gemini, Grok or local model command is
   installed, and no key for one is set. A key would be billed by use.
6. **Earlier blind reads, scored again.** `.cache/astra-review/opus56/score.py`, rerun, scores
   60 hard cash cells of FY2008 against batch 1's decisions. Textract was right in 45. Astra's
   crop reads were right in 31 and sure and wrong in 14. From plain crops Opus 5.6 was right in
   45, allowed the right value in 58 and was sure and wrong in 1. From crops with clear digits
   of the same page beside the cell it was right in 49, allowed the right value in all 60 and
   was sure and wrong in none. Its two reads of one cell, one from each layout, gave the same
   text in 50 of 69 cells.
7. **The classifier's simplest method holds up.** `.cache/astra-review/classifier/loo.py`,
   rerun, names each known digit by its nine nearest known digits with its own word left out.
   It is right on .9956 of 11,828 digits and .9838 of 2,716 digits of hard words. On a true 6
   or 8 of Table O-2 it is right on .9253. The prototype's `validation.md` gives its trained
   classifier .9977 of 11,687 and .9911 of 2,582, which this plan did not rerun.
   This piece builds neither. It votes within one report by Hamming distance, and item 3 of the
   page is its first measure.
8. **The three cells.** Six `BLOCK` sums read them, two each: `lines_add_up` or `classes_add_up`
   under a bound of 0.55 and `months_add_to_total` under 0.65. Each misses an operand today.
   They read 67 cells in all. All six pass at the value the scan read, and each pair passes with a
   6 or an 8 in the last place (`three_cells.py`). So no sum tells the two apart. The three are
   projections, which the panel compares with no other report.

## The four open things

- **The third reader and the number of reads.** `gpt-6.2-sol`, since fact 5 leaves no third
  vendor. Each model reads each cell twice, the least that clause 2 allows. The page shows, for
  each model, how often its two reads differ, and the rule's score from the first read of each
  alone.
- **What leaves a glyph open.** A reader's own mark, and the classifier where a second digit
  takes enough of its nine votes. The setting half picks how many votes, or that the
  classifier opens nothing (shape 6). The page shows how many cells lack the proven value among
  their candidates under each choice.
- **A sum that fails with every candidate.** The rule writes no acknowledgment, so a `BLOCK` sum
  that fails with the cell's value holds the edition, as clause 10 says. No null is kept to avoid
  it. The page names each such sum. Piece 3 takes them as section 16.7 says, with Astra's check of
  the page first.
- **The cells he signed.** The panel reads 65 of them, the ones among the 600, for the score
  alone. The other 204 are not read here. A difference changes nothing in the release. The page
  lists each one.

## The shapes

0. **The files.** All under `docs/evidence/panel/`, tab-separated with no quoting. A test pins the
   sha256 of each. `score_cells.tsv` is in this plan's commit, at
   `8f014d7849a99053548fb8cb4417a46511e1bd1e74189246b9e0a5ab2930d46e`.
   - `score_cells.tsv`: `stratum`, `half`, `edition`, `doc_sha256`, `table`, `row_key`, `column`,
     `page`, `box`, `seen`, `value`, `other_reports`, `order`. `other_reports` is `edition=value`
     for each edition that counts (shape 7), joined by `|`.
   - `prompt.md`: the one prompt every model gets.
   - `runs.tsv`: `reader`, `run`, `model`, `batch`, `read_on`, `prompt_sha256`.
   - `reads/astra.tsv`, `reads/sol.tsv`, `reads/opus.tsv`: `doc_sha256`, `table`, `row_key`,
     `column`, `run`, `read`.
   - `reads/ink.tsv`: the same key, then `votes`, the count for each digit at each glyph.
   - `scores.md`: the score page.
   - `first_batch.tsv`: each cell the rule decides, with each field of a release row that
     changes, before and after, as `docs/evidence/signed/fy2008_q1_o3_rows.tsv` does.
   - `approval.tsv`: `approved_on`, `page_sha256`, `words` (shape 12). It exists only after his yes.
1. **The split.** A cell's order is the sha256 of its `doc_sha256`, table, row key and column,
   joined by `|`. Strata: `misread`, `number_fy2008`, `number_later`, `digit_fy2008` and
   `digit_later`, as fact 2 tells them, where `fy2008` is the FY2008 Q1 and Q2 reports. The
   first three are whole, and the lone digits are the first 40 and 35 in order. Within a stratum
   the cells alternate in order, `set` first. No randomness.
2. **A read.** The glyphs of the cell, left to right: digits, a comma, a point, parentheses, a
   minus. `[68]` is one glyph that is one of those characters, and `?` is one glyph that is any
   digit. `blank` is a cell with no number. A read with more than three open glyphs, or with
   any other text, gives no value.
3. **A batch.** `plan_batches(cells, run) -> tuple[Batch, ...]` puts the cells in the order of
   the sha256 of the run and the cell's order, 19 to a batch. A batch folder holds `NNN.png` for
   each cell, `prompt.md` and nothing else. It sits outside the repository, and the key from
   number to cell stays outside it. One image shows the cell's box with a margin, drawn from the
   City's archived file at 300 dpi and enlarged three times, with its number above it and the ink
   outside the box dimmed. Under it are six clear words of the same page, one holding each of 0,
   3, 5, 6, 8 and 9, each read by Textract at 99 or more, with its text beside it (fact 6). Each is
   the first in reading order that is not yet taken. No word of a cell in `score_cells.tsv` or of
   a cell the rule reads is an example, in any report: eight score cells are one word at 99 or
   more. With those left out, every one of the 194 pages still has its six (`examples.py`). The
   image shows no row, no caption and no total.
4. **The classifier.** A port of the nearest-digit method of fact 7, in whole numbers. For a
   report it cuts each word that Textract read at 99 or more into glyphs at the font's advance
   and keeps each digit under the name Textract gave it. It leaves out every word of a cell in
   `score_cells.tsv` and of a cell the rule reads. It cuts a cell's word the same way, scales a
   glyph to a fixed grid of black and white held as one integer, and counts the votes of the
   nine known digits of the same report nearest by Hamming distance, the lesser digit first at
   an equal distance. On equal votes the best digit is the one with the nearest neighbour, then
   the lesser. It names digits alone, and the marks between them are the scan's own. A cell has no
   ink read when its cut gives another count of digits than the scan's text, or when the marks do
   not lex in its column, as in `505,8` for 505.8 (QCASH-Q21). The shell draws and cuts, the
   core counts the votes, and there is no weights file. The 28 files have 495 table pages.
5. **The candidates.** `candidates(reads, column) -> tuple[Candidate, ...]`. A value is a
   candidate when a read gives it or it fits a read at each glyph but the open ones, and it
   lexes as one number of that column. In a column that prints no decimals a point before three
   digits reads as a comma (a change of December 23, "The two changes to the rule"). In a cash table
   a read with no mark for the point has it before its last digit (decision 61). The function takes
   no check result.
6. **The thresholds.** `Thresholds(agreed_reads, reports, ink)`, a frozen value in
   `core/panel/rule.py`.
   - `agreed_reads`: `models`, `models_ocr`, `models_ink` or `all`. Which reads must each give
     the value with no glyph open.
   - `reports`: 1 or 2. How many other reports must print it.
   - `ink`: `rank`, `best`, `open_3` or `open_2`. The classifier only ranks; or its best digit
     at each glyph is a read; or it also leaves a glyph open where a second digit has three, or
     two, of the nine votes.

   `choose_thresholds` runs the 32 settings on the `set` half. It picks the fewest wrong
   `agreed` cells, then the most cells whose candidates hold the proven value, then the most
   `agreed` cells, then the strictest setting: `all` before `models_ink`, `models_ocr` and
   `models`, then `reports` of 2 before 1, then `ink` in the order `rank`, `best`, `open_3`,
   `open_2`. A test rebuilds the pick. The score gives the rule no check result for a score cell:
   clause 8 keeps the exact sums back, and the cash cells' other sums go with them.
7. **The grade.** `decide(cell, reads, results_by_candidate, other_reports, thresholds) ->
   Decision`, pure, as clause 6 states it. Another report counts when an edition other than the
   cell's own prints the same table, row key and fixed subject, as section 6.4 names them, and its
   cell is read direct, from a text layer or from words each at or over the floor. The subject comes
   from the row and the column, so a null cell is matched the same way. Every such edition counts
   and not the earliest alone, held or not, once for each value. A sum that reads an untested or an
   uncertain cell proves nothing. An uncertain cell's candidates rank by the count of results that
   pass with each, then by the count of other reports that print it, then by the classifier's
   votes, then by the count of model reads that give or fit it, then the value the scan read, then
   the lesser number. The classifier stood after the models until December 23 ("The two changes to
   the rule").
8. **The record.** `PanelReading` in the kit, written `[[panel]]`: `id`, `doc_sha256`, `table`,
   `page`, `box`, `seen`, `reading`, `grade`, `others` and `reason`. It is a record of its own, and
   two records of any two kinds on one cell are `duplicate_reading`. `assemble` gives its cell an
   `Amount` whose `Reading` is `PANEL_PROVEN`, `PANEL_AGREED` or `PANEL_UNCERTAIN`. `datadesk panel
   decide` prints the records and writes no file, as `acks migrate` does. A cell with no candidate
   keeps its null reading.
9. **The gate.** `check_all` holds each `panel_proven` cell to clause 6 with the results of its
   own report, and a cell that fails is the `BLOCK` finding `refused_panel_reading`. No
   correction and no panel cell is proven by a sum that reads a `panel_uncertain` cell. A test,
   not the gate, holds `agreed` and `uncertain` to the read files.
10. **The release.** `reading` is `panel_proven`, `panel_agreed` or `panel_uncertain`, `printed`
    holds the scan's words and `review_id` the record. `proof` follows the sums for a proven or
    an agreed cell, as it does for a corrected one, and is `unchecked` for an uncertain cell, as
    for an untested one. The dataset's notes count each grade. The note on uncertain rows gives
    the measured share, says that no sum ranked the cells it was measured on, and lists each row's
    other candidates by `review_id`. `release_command` in the shell takes those candidates from the
    records and the share from the read files, through the function that writes the page. It passes
    both to `plan_release` in `ReleaseInputs`, so a dry run and the published manifest hold the
    same notes. No column is added, so no file of a dataset without a panel row changes a
    byte.
11. **The commands.** `datadesk panel batches <folder>` draws the batch folders of each read
    that the files lack and prints one command line for each call. `datadesk panel collect
    <folder>` holds each answer to shape 2 and to its batch's numbers, and writes the read files
    and `runs.tsv`. `datadesk panel ink` writes `reads/ink.tsv`. `datadesk panel score` prints
    the page. `datadesk panel decide` prints the records. `batches` and `ink` read the bucket.
    No command calls a model.
12. **The approval.** `approval_problem(planned, approval, page_sha256) -> Finding | None`, pure, in
    `core/release/plan.py`. `datadesk release --publish` stops before `run_release` when a row of
    the release has a panel reading and `approval.tsv` is missing or names another page than
    `scores.md`. A dry run prints the finding and is not refused. A test rebuilds the page from the
    read files and the rule, so a change of a threshold makes a page he has not approved. A later
    batch writes its own page.

## The two changes to the rule

The first score of the real reads, on December 23, 2026, showed two faults in the rule, and a change
to it is the owner's (stop 7). Entries 167 and 168 of `docs/deviations/step-08.md` hold what he was
shown, his answer and the counts. The page says that the rule changed after a first score.

1. **The classifier's votes rank before the models' reads** (shape 7, clause 6).
2. **A point before three digits reads as a comma in a column of whole numbers** (shape 5, clause 4).

## The readers

| Reader | Model | Vendor | The call | Why a subscription covers it |
|---|---|---|---|---|
| `astra` | `gpt-6.3-astra` | OpenAI | `codex exec --sandbox read-only --cd <batch> --skip-git-repo-check -m gpt-6.3-astra -i <each image> --output-last-message <out> --json - < prompt.md > <log>` | Codex is signed in with ChatGPT, and no API key is set (fact 4) |
| `sol` | `gpt-6.2-sol` | OpenAI | the same with `-m gpt-6.2-sol` | the same |
| `opus` | `claude-opus-5-6` | Anthropic | `claude -p --model claude-opus-5-6 --tools Read --allowedTools Read --disable-slash-commands --strict-mcp-config --no-session-persistence --output-format stream-json --verbose < prompt.md > <log>`, in the batch folder | Claude Code is signed in with the Max plan, and no API key is set (fact 4) |

The session that builds pull request 1 runs the calls, two or three at a time, since they wait
on the network. At the prototype's 100 seconds a call that is about two hours. `claude -p` never
takes `--bare`, which signs in with an API key alone. No read is typed by hand.

**The log of each run.** `collect` refuses a run with no log, and the call is run again. The
OpenAI readers get the images attached and are told to use no tool, since no Codex log names an
opened file (fact 4). So a log with a `command_execution` or a `tool_call` item is refused. An
Opus log names the file of each `Read`, and it is refused when one is outside the batch folder or
when an image of the batch was not opened.

**The spend guard.** A block is one run of one model, 32 calls. Before each block:

- **Opus.** The app's usage tool shows usage credits off, `claude auth status` gives `authMethod`
  `claude.ai`, and no API key is set. A `claude -p` call then draws on the plan
  (support.claude.com, article 15036540). A result with `is_error` true stops the block.
- **OpenAI.** `codex login status` says ChatGPT, and no API key is set. There is no switch to read.
  The `rate_limits` of the newest Codex session file give the share of the week's limit used and the
  credits the account holds. On December 23 they read 85% used, a reset on December 26, and credits
  held. Credits may pay for a call past the limit, so no Codex call starts at 90% or more, and the
  session reads the share after each call and waits for the reset. A failed turn stops the block.
  Asked on December 23, 2026 "Should I run the 128 OpenAI reads today, with the limit raised from
  90% to 95%?", the owner answered "Sure". The 128 calls ran that day from 86% to 89% and drew no
  credit. His answer covers those calls alone.

Credits on for Claude, or a value the session cannot read, is stop 1.

## The check

| # | Clause of section 16.6 | Pull request | Test |
|---|---|---|---|
| 1 | The cells: a scanned cell with no value or an unpinned number, not signed, not withheld, a number and no label | 1 | `test_the_rule_s_cells_need_a_record_and_have_none_of_the_owner_s`, `test_the_first_batch_is_the_three_cash_cells` |
| 2a | Three models of two vendors, each twice, blind | 1 | `test_each_cell_has_two_reads_of_each_of_the_three_models`, `test_a_batch_folder_holds_numbered_images_and_the_prompt_alone`, `test_the_batches_of_a_run_follow_the_order_of_shape_3`, `test_the_prompt_names_no_cell_no_sum_and_no_report`, `test_no_example_word_is_of_a_score_cell_or_a_rule_cell`, `test_each_drawn_box_is_the_cell_s_or_an_example_s`, `test_a_run_whose_log_shows_another_file_or_a_tool_is_refused` |
| 2b | The classifier scores each glyph from the ink alone, the same on every machine | 1 | `test_the_votes_of_each_pinned_bitmap_are_as_written_ties_included`, `test_the_ink_read_keeps_the_scan_s_marks_or_gives_none`, with a decimal, parentheses and `505,8`, `test_no_known_digit_is_of_a_score_cell_or_a_rule_cell`. Held, skipped in CI: `test_the_ink_file_is_the_command_s` |
| 2c | What OCR read is one more read | 2 | `test_the_scan_s_text_is_a_read` |
| 3 | Each read is a row of a pinned file, and none is in a cache alone | 1 | `test_each_panel_file_has_its_pinned_sha256`, `test_a_read_file_refuses_an_unknown_cell_a_second_read_and_a_bad_read`, `test_runs_names_the_model_and_the_prompt_of_each_read` |
| 4 | A candidate comes from a read. A sum adds none and opens no glyph | 2 | Hypothesis: `test_the_candidates_are_every_value_that_fits_a_read_and_no_other`, against a list built glyph by glyph, `11.[68]` among them, `test_no_check_result_changes_the_candidates` |
| 5 | Every result that reads the cell is run with each candidate. Which other reports count | 2 | `test_each_result_that_reads_the_cell_runs_with_each_candidate`, `test_another_report_counts_when_read_direct_from_text_or_sure_words`, `test_a_null_cell_is_matched_and_an_edition_counts_once` |
| 6 | One grade, the first that holds, and a fixed order for an uncertain cell | 2 | `test_the_first_grade_that_holds_is_the_cell_s`, `test_proven_asks_one_pass_that_stands_alone`, `test_a_rounded_pass_with_two_candidates_proves_neither`, `test_each_tie_of_the_order_is_broken_by_the_next`, `test_agreed_asks_one_candidate_alone_with_support`, Hypothesis: `test_reads_in_any_order_give_the_same_decision` |
| 7a | Code writes each reason | 2 | `test_a_reason_names_its_reads_its_candidates_and_its_results` |
| 7b | A test rebuilds every such reason | 3 | `test_the_panel_records_are_the_rule_s_and_no_other`, which rebuilds every `[[panel]]` record from the read files and the fixtures and compares each field |
| 8a | The proven cells are split in two before any read | 1 | `score_cells.tsv` is in the plan's commits, before any read file. `test_the_score_cells_are_split_as_shape_1_says`. Held: `test_the_score_cells_are_the_proven_cells_of_the_archive` |
| 8b | The thresholds come from one half, and the page scores the other | 2 | `test_the_thresholds_are_the_setting_half_s`, `test_a_tie_of_settings_takes_the_strictest`, Hypothesis: `test_no_read_of_the_scoring_half_moves_a_threshold`, `test_no_sum_reaches_the_rule_on_a_score_cell`, `test_the_score_page_is_rebuilt_from_the_read_files` |
| 8c | The note on uncertain cells gives the measured share | 3 | `test_the_uncertain_note_gives_the_share_of_the_score_page`, `test_the_dry_run_and_the_manifest_hold_the_same_notes` |
| 9a | A cell he signed keeps its record and takes no grade. His record wins | 3 | `test_a_signed_cell_takes_no_panel_record`, `test_a_record_of_the_owner_s_replaces_the_panel_s` |
| 9b | No reading the rule decides is released before he approves | 3 | `test_a_release_with_a_panel_row_is_not_published_without_his_approval_of_its_page`, for a missing file, another page and a dry run. The approval itself is stop 7 |
| 10 | The grade, the scan's words and the other candidates in the release. A gate still holds an edition. The pinned lists | 3 | `test_a_panel_row_has_its_grade_its_printed_words_and_its_record`, `test_the_proof_of_each_grade`, `test_the_notes_count_each_grade_and_list_the_other_candidates`, `test_a_block_sum_that_fails_with_every_candidate_holds_the_edition_and_its_earlier_rows`, from the reads to the release, `test_a_panel_record_applies_to_its_document_box_and_seen_text_alone`, `test_closed_lists_are_pinned` with the three new readings, `test_the_first_batch_changes_three_values_and_no_key` |

## The pull requests

One stack, bottom first. `panel/a-plan` holds this plan and `score_cells.tsv`, and its commits
are the first of pull request 1. The sizes are estimates.

1. **`panel/b-reads`, the reads.** Clauses 1, 2a, 2b, 3 and 8a. New: `core/panel/cells.py` (120
   lines), `core/panel/reads.py` (200), `core/panel/ink.py` (150), `shell/loaders/panel.py` (150),
   `shell/run_panel.py` (350). Changed: `shell/cli.py`, `shell/report.py`. Data:
   `docs/evidence/panel/prompt.md`, `runs.tsv` and the four read files. Tests under
   `packages/datadesk/tests` and `tests/test_panel_reads.py`. `pyproject.toml` for the import
   contracts, `CLAUDE.md` for the three commands, design section 12, `docs/deviations/step-08.md`.
   Its session runs the 192 calls and `datadesk panel ink`.
2. **`panel/c-rule`, the rule and the scores.** Clauses 2c, 4, 5, 6, 7a, 8b. New:
   `core/panel/rule.py` (300) and `core/panel/score.py` (250). Changed: `shell/run_panel.py`,
   `shell/cli.py`. Data: `docs/evidence/panel/scores.md`. Tests. `CLAUDE.md` for the two
   commands, design sections 12 and 16.6, `docs/deviations/step-08.md`.
3. **`panel/d-release`, the grades in the release and the first batch.** Clauses 7b, 8c, 9 and
   10. Kit: `cells.py`, `lex.py`, `records.py`, `assemble.py`, and the docstring of `_evidence` in
   `checks/engine.py`. `core/records.py`, `core/checks/run.py`, `core/release/proof.py`,
   `core/release/rows.py`, `core/release/plan.py`, `shell/loaders/records.py`, `shell/cli.py`,
   `shell/loaders/panel.py`, `shell/report.py`. `data/records/qcmr/qcmr_2007_09_30.toml`, where up
   to three `[[panel]]` records stand where three null readings stood.
   `docs/evidence/panel/first_batch.tsv`, `scores.md` for item 9, and `approval.tsv` after his yes.
   `packages/checkedtables/tests/test_library_shape.py`, `tests/test_panel_release.py` and
   `tests/test_fy2008_cash_cells.py` (call 8). `docs/design.md`, `docs/deviations/step-08.md`,
   `docs/progress.md`, `docs/followups.md`, `docs/queue.md`. It also moves what holds the nulls:
   - The lines of A009 and A013 in `docs/evidence/resolved/qcmr_cash_revenue.tsv` and of A063 in
     `qcmr_cash_expense.tsv`, with their crops, `tests/test_evidence.py` and
     `tests/test_qcmr_names.py`. A line goes where the value is the old release's (11.6, 23.6 and
     3.6), and becomes `corrected`, named by the panel record, where it is not. The blind read of a
     line that stays is unchanged, and the design's sentence on `corrected` names the panel.
   - The `REST` pins of `tests/test_signed_cells.py`, `tests/test_fy2008_q1_o3_cells.py` and
     `tests/test_fy2008_cash_cells.py`, each moved only after a run shows every other block of the
     records file unchanged.
   - A015, whose reason says that no sum that reads it runs. A commit of its own, after the records,
     corrects the sentence, and its proof and the proof counts move.
     `test_a_reason_says_no_sum_runs_only_where_none_does` still catches a false claim, and no
     longer asks that one record make it.

Three and not two: the page of pull request 2 must stand on reads that Codex has reviewed, and
pull request 3 changes the kit's public shape, which a review should read alone.

## The release

Before his answer, nothing. Pull requests 1 and 2 change no file that a release reads.

After his yes one commit adds `approval.tsv` with his words. Codex reads it, and the gates, CI and
the dry run run again at that head. The root then publishes one release on top of `2026.12.25`, with
the next free id, and lands the three pull requests. Its diff adds no row, removes none and changes
no key and no entity. It changes at most three values, each from null: the rows of A009, A013 and
A063. `first_batch.tsv` gives each value, and each other field that changes. `proof` and `check_ids`
may change on the 64 other rows that the six sums of fact 8 read, since those sums now run, and on
no other row. The root compares `reading`, `proof`, `check_ids` and `review_id` of every row with
`2026.12.25` and finds the changes of that file alone.

If a sum holds the edition, the diff is empty and the piece lands with no release.

If he asks for another threshold, the scores, the page, the records, `first_batch.tsv`, the notes
and the release diff are built again. Codex and a Fable delegate read that diff, the gates, CI
and the dry run run at the new head, and he approves the new page first.

## The design

Pull request 2 rewrites section 16.6 where this plan settles it: clause 1 (a cell with no value or
an unpinned number), clause 2 (the third reader, two reads, the classifier's method), clause 5
(which reports count), clause 6 (the order of a tie), clause 8 (the 600 and their strata) and the
four open things. Pull request 3 rewrites clause 10 (the other candidates in the notes) and adds the
three readings to section 2.1, `refused_panel_readings` to section 3.2, the notes and the approval
to section 4.5, the proof of each grade to section 8.3 and the finding to section 9. Each pull
request adds its modules to section 12. No hard rule changes. A change to the panel rule is his to
approve (stop 7), so item 9 of the page shows each rewritten clause, and his yes covers them. Each
pull request records its own design changes and calls in `docs/deviations/step-08.md`. His answer at
the page is recorded in `docs/progress.md` when the piece lands, and the design's row for it comes
with the plan of piece 3.

## Questions for the owner

One, at stop 7, with the page: "Do you approve the panel rule and its thresholds as this page
gives them?"

## Calls the owner may overturn

1. **The rule reads a cell with no value or an unpinned number, and leaves a build's reading
   alone.** 3,230 scanned cells carry a reading that a build recorded before decision 52: 1,277 of
   cash, 1,173 of Table O-3, 408 of P-1, 356 of O-2 and 16 of the Budget in Brief. Clause 1 as
   written takes them in. Reading them would be 340 more calls for each model. They keep their
   records, and no piece is queued for them.
2. **The third reader is a second OpenAI model**, `gpt-6.2-sol` (fact 5).
3. **The score cells are a sample of 600**, not all 5,210, and 536 of them were picked because
   they are hard and their sum has no other faint cell (fact 2).
4. **The classifier is the nearest-digit method and not the prototype's trained one** (fact 7).
   It needs no weights file and no new package. How well it reads is first known on the page.
5. **A reader sees the cell and six clear words of its page, and no row.** With a whole row in
   sight a model can add the row, which an exact table would reward and a cash table would not.
6. **Every other edition that prints the figure counts, when read direct**, from a text layer or
   from sure words. A cell with any record does not count, the panel's own included.
7. **The other candidates of an uncertain row are in the dataset's notes, by `review_id`.** A
   new column would change the bytes of every data file and the tests that hold three published
   releases to their bytes. Piece 3, with hundreds of cells, takes the question again.
8. **The three cash cells are decided here**, so row 3 of `docs/queue.md` keeps only the cells
   of the three held gates. He left the three blank on December 21, and two tests of
   `tests/test_fy2008_cash_cells.py` hold them null. Pull request 3 replaces those two with a
   test that holds each cell to `first_batch.tsv`, by decision 52 and that row of the queue.
9. **The rule writes no acknowledgment**, so a `BLOCK` sum that fails with a cell's value holds
   FY2008 Q1 cash at its earlier rows. Fact 8 makes that unlikely.
10. **Of the cells he signed, only the 65 among the 600 are read again**, for the score.
11. **The whole stack is built before the stop**, the release shape and the three records
    included, and nothing lands before his answer.
12. **The OpenAI readers get attached images and no tool**, so they cannot enlarge one.

## Left out

- A third read of each model, and a third vendor.
- A share of the score cells by production grade, which would need their sums.
- The 1,055 cells of the three held gates, which are piece 3 and piece 4.
- The 204 signed cells outside the 600, and the 3,230 readings of call 1.
- A rank by how closely a sum closes. Clause 6 ranks by the sums that pass.
- The prototype's factor graph, which searches values no reader read (hard rule 4).

## Risks to probe

1. **A model answers out of form**, or skips a number. `collect` refuses the whole batch and
   the call is run again. Pull request 1 reads one batch with each model first.
2. **A Codex reader may call a tool anyway, and no Opus log has been probed for file names.** The
   first batch shows both ("The readers").
3. **A proven value may be wrong** where a sure word of the same sum is misread too and the two
   cancel. The prototype's `validation.md` names one, 10,108,154 of Table O-2 of FY2008 Q2,
   which is not among the 600. Item 6 of the page is where one would show.
4. **A crop with no row may show a neighbour's ink.** The dimmed margin is drawn from the cell's
   own word boxes (shape 3).
5. **The cut of touching glyphs** (shape 4). A cell with no ink read still takes a grade.
6. **A sure word that Textract misread** would mislabel a known digit, or a clear word of
   shape 3. The prototype's classifier named .9988 of 2,600 such digits as Textract did.
7. **The draw of a page may differ by a pixel** between versions of the PDF library, so the held
   test of `ink.tsv` holds under the locked versions alone.
8. **The three new readings change no existing byte.** The pinned shas of
   `tests/test_positions_release_plan.py` and the canary's golden manifest must hold unchanged.
9. **Memory.** `batches` and `ink` draw pages at 300 dpi. They draw one page at a time, and no
    dry run or gate runs beside them (16 GB).
10. **The held test of the score cells** parses the three held gates, whose words may change in
    piece 4. The file is pinned, and a later piece does not move it.

## Verification

The six gates of `just gates` at each head. Its pytest gate may run as six processes by file,
and the pull request then says so. A worktree has no `.env`: the held tests, the `datadesk
panel` commands that read the bucket and each release run are run from the worktree's root with
`--env-file /Users/nhand/DataProjects/phillyledger/.env`. Codex reviews this plan once
(`codex-review plan panel-readings`), then verifies and reviews each pull request
(`codex-review pr panel-readings <base>`) and reads each fix diff. A Fable delegate reads each
whole diff once. The session of pull request 1 records the 192 calls in the pull request, since
Codex's sandbox has no network. The root runs the held tests of clauses 2b and 8a with the
bucket and records them the same way.

## Codex review

Codex reviewed the plan at `b8c9839` (`.codex-review/panel-readings-plan-b8c98394.md`) and gave
fifteen findings. The root confirmed each by a run or a quote. None was dropped.

1. **A null kept to avoid a failure.** Cut. Clause 10 holds, with a test from reads to release.
2. **Two reports counted as one.** `other_reports` names each edition, and shape 7 has the one
   policy. 134 rows of `score_cells.tsv` changed in that column alone, before any read.
3. **A share called proven.** Renamed for what it measures. No replay by production grade.
4. **An image could show the answer.** No score or rule cell is an example, and each run has a log.
5. **No document in `PanelReading`.** Added.
6. **The notes had no input.** The shell passes the candidates and the share to `plan_release`.
7. **Evidence and pins left behind.** Pull request 3 owns them.
8. **A015's reason.** Corrected in a commit of its own.
9. **Approval had no test.** `approval.tsv` and shape 12.
10. **Deviations in one pull request.** Each records its own.
11. **233 for 475.** The inventory comes from `unpinned_values`.
12. **Two owners of a clause.** 7a, 7b and 8a have one each.
13. **Tests an incomplete rule passes.** The full set, each tie and the two-candidate case.
14. **The classifier's evidence was another method's.** Fact 7 says so, and shape 4 fixes the ties
    and the marks.
15. **A threshold changed after the stop.** Everything is built and read again.

The root added the spend guard, and the sentence on what the uncertain share does not measure.

# phillyledger

Checked tables of Philadelphia budget and finance data, extracted from the City's and the School
District's PDFs. Every published number comes from words on a printed page, and every table
carries declared arithmetic checks. This repo replaces parts of `gov-budget-data`. It is built
from scratch, one step at a time, from the design in `docs/design.md`. There is no deadline: a
step is finished when its check passes.

## How work runs here

- Engineering work follows pstack (the `pstack` Claude Code plugin). Substantive work starts with
  `/pstack:poteto-mode`, and its principles apply. The project rules below add to pstack. Where
  they differ, the project rule wins and says so.
- Claude usage is the scarce budget, Fable's most of all, and Codex usage is not. So each model
  has one job, and no long session runs on Fable. Fable plans a step and reads each finished
  diff once. Opus runs each build and writes the code, as `pstack:poteto-agent` delegates. Codex
  reviews each plan, and verifies and reviews each pull request. Model roles live in
  `~/.claude/rules/pstack-models.md`, written by `/pstack:setup-pstack`, never in this file.
- Each build step takes a Plan run, then one Build run for each pull request. This is the full
  track.
  1. **Plan**, in a session on Fable. `/pstack:poteto-mode` turns step N of design section 15
     into `docs/plans/step-NN.md`, in the short format of `docs/plans/README.md`: every clause
     of the step's check with the pull request that owns it and the test that proves it, and
     the pull requests in landing order with the files each touches. Codex reviews the plan
     once (`codex-review plan N`), and the session revises it for each finding it confirms. The
     run stops there.
  2. **Build**, in a session on Opus, one session for each pull request. After the owner's go,
     `/pstack:poteto-mode` runs the Feature playbook on that pull request. One Opus owner
     builds it, and the session runs `just gates`. Codex verifies and reviews it in one pass
     (`codex-review pr N <base>`), and the session confirms or drops each finding. The findings
     that block go to one fix round by a fresh Opus owner, and Codex reads the fix diff
     (`codex-review fix N <reviewed-head>`). Last, a fresh Fable delegate reads the whole diff
     once. The owner decides each landing (hard rule 9).
- **The loop stops.** A pull request gets one Codex review and one fix round, and a second
  round needs the owner's go. `docs/plans/README.md` says which confirmed findings block. Every
  other one is a follow-up, listed in the pull request's text. A false sentence can open the
  fix round and never a second one, and its fix cuts the sentence where it can. In a run under
  the standing go, below, the second round needs no go, a finding under rule 2 goes to it
  too, and a finding that blocks after it stops the run.
- **Fewer stops in a build.** The owner's go to build a step covers each pull request of its
  plan, in order. After the fix round a confirmed finding is a follow-up without asking,
  unless it falls under rule 1, 3 or 4 of "What blocks a pull request". One under rule 2 is
  listed first among the follow-ups. While every release is private, which is until step 13,
  a publishing call that the plan left open does not stop a build. The session builds the
  recommended choice that a later release can replace, lists it in the pull request under
  "Calls the owner may overturn", and records it in `docs/deviations/` as a choice of the
  build. Outside a run under the standing go, the owner reads a step's calls in one sitting
  before its release, and each write to R2, each real release and each landing still need his
  go. Any spend needs it in every case.
- **The standing go.** While every release is private, which is until step 13, the owner may
  give his go once for a queue of pieces and not once at each stop (decision 53).
  `docs/queue.md` holds the queue in his order, each piece a build step or a named plan. He
  starts a run by typing its prompt in a session on Opus (`docs/working-with-claude-code.md`).
  That session is the run's root. It takes one piece at a time through the track above without
  asking: the plan and Codex's review of it, each build, Codex's verification, the fix rounds,
  the Fable read, the release and the landing. A Fable delegate writes each plan and reads each
  finished diff once, Opus owners build, and the root checks each delegate's report against the
  diff and the pull request before it acts on one. The run follows pstack's Autopilot-full
  playbook with three differences: Codex verifies in place of a swarm, the root lands in place
  of the owners, and one piece runs at a time. The project rule wins.
  - **A question becomes a call.** Where a plan or a build would have asked the owner, the run
    takes the recommended choice that a later release can replace, lists it under "Calls the
    owner may overturn" and records it in `docs/deviations/` as a choice of the run. That
    covers what a printed number means, what gets published, and an acknowledgment of a printed
    total that does not add, once each number in it is confirmed against the page, by both reads of
    `gpt-6.3-astra` or, where it misreads one, by both reads of each of the other two models and the
    scan text (decision 62).
  - **The root publishes and lands, and no delegate does.** In a run a piece is one pull
    request or one stack, even where a layer builds on nothing of the one below, so the top
    head holds the whole piece. The root does both at that head, and only when all of these
    hold there.
    1. The six gates and CI pass.
    2. Codex's report on the piece exists and, with the Fable read, leaves no finding that
       blocks. A commit that follows either read counts only as `docs/plans/README.md` says.
    3. The dry run's diff is the one that the plan lists, or that a file of the pull request
       which the plan names lists: each changed or removed row with its value before and
       after, and the count of added rows for each dataset and edition. The diff covers keys,
       values and entities. Where a piece changes a label, a period, a proof or a reading, the
       root also compares those columns of every planned row with the current release, finds
       the changes that the plan lists and no other, and says how in the pull request.

    The root writes that head, the diff's sha and the release id into the pull request's text.
    It publishes with `--accept-diff` set to that sha, so the published diff is the one it
    checked, and then lands the piece's pull requests by squash (hard rule 9). A piece lands
    with no release only when its diff changes no file under `packages/`, or when its dry
    run shows an empty diff. A dry run that differs from the plan in a way that stop 5 does
    not name is a finding that blocks, and it goes to a fix round.
  - **Seven things stop a run.**
    1. Any spend (hard rule 8). His go names the command and its page count. The root runs
       it only when the same command without `--spend` lists that count, and that one run,
       with its tries, uses the go up. A model call that is billed by use is spend. One that
       a subscription already covers is not.
    2. Work that cannot be done without a change to `../gov-budget-data` (hard rule 1).
    3. A check that passes only when it is weakened, skipped or reworded (hard rule 2). The
       run stops at once and sends it to no fix round.
    4. A finding that blocks, or a clause of the piece's check with no test, still open after
       the piece's last fix round.
    5. A dry run that changes or removes a published value which neither the plan nor the
       file it names lists, or that changes a key or an entity. He accepts such a diff by its
       sha, as before.
    6. The public release of step 13, and any upload to PyPI.
    7. The page of the panel piece on which he approves the panel rule and its thresholds
       (design section 16.6, clause 9), and any change to a hard rule, to this bullet, to that
       rule or those thresholds, or to "What blocks a pull request" of `docs/plans/README.md`.

    No other call stops it. A run that cannot go on for another reason, such as a tool that
    fails or a Codex review that cannot run, says so and waits, and it never works around one
    of the seven.
  - **One digest for each piece.** When a piece lands, the root sends the owner one message:
    the release id and the counts of its diff where the piece has a release, the number of
    cells in each grade once the panel piece is built, the calls he may overturn, and the
    follow-ups. He overturns a call by saying so in any session, and the next release replaces
    it. Before step 13 he reads every call made under the standing go in one sitting.
  - **It ends on his word, and at step 13.** A message from him that says stop, or that changes
    what the run does, is followed at once, and his answer to a stop lets the run go on. From
    step 13 on, each release and each landing needs his go again.
- **Codex verifies, and no Claude agent does.** No Claude agent verifies a pull request, reviews
  its comments or reviews a decision trail, and no swarm runs. The Opus owner applies
  `no-comments` and `deslop` to its own diff, and both keep the docstrings that the Code section
  asks for. The plan and the design give the shapes, the names and the signatures, so the
  session marks the Feature playbook's `how` and `architect` steps `skip` and runs no `arena`.
  This differs from pstack, and the project rule wins. `docs/plans/README.md` has the
  measurements behind it.
- Pull requests stack only where one builds on another. From step 3 on, a step's stacked pull
  requests are one GitHub stack, built and kept linear with `gh stack` (`docs/plans/README.md`).
  Contested design goes to `/pstack:interrogate`.
- **Light track.** The owner may start a step on the light track when its diff cannot change a
  published value, the label or period a value is published under, the kit's public shape, or
  the release protocol. `docs/plans/README.md` says which steps qualify. It skips the Plan run.
  The Build session writes the short plan as the first commit of the pull request, and Codex
  does not review the plan or read the fix diff. The rest of the Build run and every hard rule
  below still hold. In a run under the standing go the root applies the same test to each
  piece. A light-track piece there keeps its one fix round, and a finding that blocks, or a
  clause of its check with no test, stops the run when it is still open after it.
- **A list of design choices, in all work.** While it works, a session keeps a running list of the
  taste and design decisions it runs into that were not in the owner's prompt. An entry gives the
  choice, the other options considered and why this one. A choice that a plan or a brief makes
  counts, and one that a rule or a decision of the owner settles does not. Each delegate reports
  its own choices to the session that started it. The session gives the owner the whole list at
  the end of the work, and in a run under the standing go with each piece's digest. It names no
  option that nobody considered, and says so where there was none. The list is kept in
  `.audit/design-choices.md` of the main checkout, which git ignores.
- After steps 6, 13 and 14, Codex also reviews the whole design against the code, the way it
  reviewed the design on November 22, 2026 (`docs/reviews/`).
- Start every session by reading `docs/progress.md`, then the part of `docs/design.md` the work
  needs. Never work from memory of the design. `docs/deviations/`, `docs/plan-notes.md` and
  `docs/followups.md` hold history and notes for single steps. Read one only when the work
  names it.

## Where things are

- `docs/design.md`: the design. Section 15 is the build order with each step's check. Section 12
  lists every module with its job and size estimate; 12.5 has the import rules. Section 16 has
  the owner's decisions, 17 the known gaps, 18 the Codex review.
- `docs/plans/`: one plan per build step.
- `docs/working-with-claude-code.md`: one-time setup and the prompts for each step.
- `docs/progress.md`: step status and the notes every session needs.
- `docs/deviations/step-NN.md`: what each step changed in the design, and why.
- `docs/plan-notes.md`: notes a step left for the plan of a later step.
- `docs/followups.md`: confirmed findings that did not block their pull request.
- `docs/queue.md`: the pieces a run under the standing go takes, in the owner's order.
- `docs/principles.md`: functional core, imperative shell and plan-then-execute, then the rules
  for types, docstrings and the command line (section 8), with sources.
- `docs/evidence/dossiers/<FAMILY>.md`: what the PDFs actually contain. Quirk ids such as
  `QPOS-Q12` refer to these files. `docs/evidence/quirks.tsv` lists every quirk, and
  `docs/evidence/coverage.tsv` says which module handles each one.
- `docs/prototype/vocab/`: a tested prototype of the column vocabulary. Port it at step 5; never
  import from it.
- `docs/reviews/`: outside reviews of the design. `AGENTS.md` points Codex at this file.
- `../gov-budget-data`: the old repo, a read-only reference. Design section 14 says what to port.

## Packages (one uv workspace)

- `packages/checkedtables`: the general kit, from words to checked tables. No I/O and nothing
  about Philadelphia. Goes to PyPI after step 14.
- `packages/phillyledger`: the reader for released data. Goes to PyPI. Built at step 13.
- `packages/datadesk`: everything specific to Philadelphia. Never published. `datadesk.core` is
  pure; `datadesk.shell` holds every effect behind six ports.

## Commands

Step 1 creates these. Keep this list true as tooling changes.

- `uv sync`
- `uv run pytest`
- `uv run ruff check .` and `uv run ruff format --check .`
- `uv run ty check`
- `uv run lint-imports`
- `uv run prek run --all-files`
- `just check`, `just test`, `just fix` and `just gates` wrap the commands above (`Justfile`).
  `just gates` runs the six gates that CI runs, and a test keeps the two lists equal.
- `uv run --env-file .env datadesk fetch <source> --saved <folder>` archives the files of a catalog
  source (`qcmr`, `bib`, `collections_city`, `collections_school`, `wage_industry`, `rtt`,
  `wage_residency`, `birt_sector`, `sales_sector` or `supplemental`) that a folder of saved City
  responses lists, and each Wayback capture and each held copy that the catalog names and the folder
  holds, then writes the index file. `.env` holds the four `DATADESK_R2_*` variables. The command
  sends the City no request.
- `uv run --env-file .env datadesk fixture <sha> <pages>` reads the archived PDF of an indexed
  sha from the bucket and writes a word fixture of each page, as `35,36`, to
  `packages/datadesk/tests/fixtures/words/<series>_<YYYY_MM_DD>_p<n>.py`, with the stage before
  `_p` when it is not `none`. The words of a scan's declared page come from its archived OCR
  envelope. It caches the words in `.cache/words` and only reads the bucket.
- `uv run --env-file .env datadesk glyphs <pdf> --like <sha256>`, with one `--like` for each like
  file, prints the `[[glyph_names]]` records of a saved PDF whose fonts do not say which characters
  they draw, from archived files that name the same glyphs, as the text of its records file. It
  writes no file and only reads the bucket.
- `uv run --env-file .env datadesk crops <tsv> <folder>` reads the archived PDFs of the rows of
  a crop file, such as `docs/evidence/crops/qcmr_positions.tsv`, and writes each page they name
  at 200 dpi to `<folder>/pages/`, the band of each row with a `page_label` to `<folder>/rows/`,
  and `<folder>/sheet.png` once every row has its crop label and values. It caches the words in
  `.cache/words` and only reads the bucket. Keep its images out of git.
- `uv run --env-file .env datadesk readings <folder>` draws each page that a `[[reading]]` of the
  records names at 200 dpi in its upright frame, cuts each reading's box, and writes one sheet
  for each edition, `<folder>/<stem>.png`, each crop above its seen text and its reading. The
  owner checks the sheets before a release that holds a new reading which is not the panel's
  (decisions 30 and 52). In a run under the standing go the root draws them and names them in
  its digest, and the release does not wait for him. It only reads the bucket. Keep its images
  out of git.
- `uv run --env-file .env datadesk panel batches <folder>` draws the cells of the last batch of
  `docs/evidence/panel/batch_cells.tsv` (design section 16.6) for each call that `runs.tsv` beside
  it lacks, and prints the shell line of each call. The three readers of one run share the folder of
  each call. `<folder>` must be outside the checkout and empty. It caches the words in `.cache/words` and only reads the bucket. It calls no
  model, and the spend guard of `docs/plans/panel-readings.md` comes before each block of calls.
  Keep its images out of git.
- `uv run datadesk panel collect <folder>` takes each new answer from the logs in that folder, writes
  the read files and `runs.tsv` under `docs/evidence/panel/`, and exits 1 when it refuses a call. It
  reads Codex's session files for the model and the folder of each call, and no bucket.
- `uv run --env-file .env datadesk panel ink` writes the digit classifier's votes on each cell of each batch to
  `docs/evidence/panel/reads/ink.tsv`. It stops when the archive lacks an OCR envelope. It caches the words in `.cache/words` and only reads the
  bucket.
- `uv run --env-file .env datadesk panel score` prints the page on which the owner approves the
  panel rule, `docs/evidence/panel/scores.md`, from the read files and a check of every edition. It
  exits 1 and names each reader whose reads are missing, and it exits 1 when the thresholds in
  `core/panel/rule.py` are not the ones that the setting half picks. It writes no file, caches the
  words in `.cache/words` and only reads the bucket. The page shows clauses of design section 16.6,
  so an edit of one makes a page that the owner has not approved.
- `uv run --env-file .env datadesk panel decide` prints the record of each cell of the last batch as
  the rule decides it, with those of the second batch when the last is the third and of the fourth
  when it is the fifth, and stops on missing reads as `score` does. It exits 1 when one set
  of linked open cells of a row has more than a million combinations, and names the row. It
  writes no file, caches the words in `.cache/words` and only reads the bucket.
- `uv run --env-file .env datadesk panel sums <folder>` works on the sums that still fail in the
  editions of the panel's last piece, once its last batch has its records. It first prints
  `unfit` and the id of each acknowledgment that no longer fits, and leaves those out. After batch 4
  it adds the cells of batch 5 to `batch_cells.tsv` straight from the sums, with no check. In the
  piece of the second batch its first run draws each operand with no record, and the one cell of
  decision 57, beside the value that the edition holds, and prints the shell line of each call. Run again with every log in `<folder>`, it writes
  `docs/evidence/panel/sum_checks.tsv`. It then adds batch 3 to `batch_cells.tsv`, or, with no cell
  for one, prints each sum that holds its edition and the acknowledgments to put in
  `packages/datadesk/src/datadesk/data/acks/`.
  `<folder>` follows the rule of `batches`. It calls no model, caches the words in `.cache/words`
  and only reads the bucket. Keep its images out of git.
- `uv run --env-file .env datadesk panel page` writes `docs/evidence/panel/other_figures.tsv` and
  prints the page of the last piece, `docs/evidence/panel/batch_2.md` or `batch_4.md`: the grades,
  the uncertain cells, the sums and the figures that other reports print otherwise. It keeps the
  figures of an earlier piece as they are. It caches the words in `.cache/words` and only reads the
  bucket.
- `uv run --env-file .env datadesk ocr` lists the archived OCR envelopes and prints each
  declared page of a scan that has none, with its turn and the key its envelope would take. It
  needs the four `DATADESK_R2_*` variables, only reads the bucket and calls no service. With
  `--spend` it also needs `DATADESK_TEXTRACT_ACCESS_KEY_ID`, `DATADESK_TEXTRACT_SECRET_ACCESS_KEY`
  and `DATADESK_TEXTRACT_REGION` in `.env`, calls Textract once for each page it prints, which
  costs money and needs the owner's go (hard rule 8), and writes each envelope to the archive
  bucket, which needs his go too. With `--saved <folder>` it calls no service and spends nothing.
  It writes the envelope of each listed page whose record has `render = "pymupdf"` from the
  response that the old repo saved in `<folder>`, its `artifacts/textract_cache`, which it only
  reads.
- `DATADESK_CONTRACT_TEXTRACT_SPEND=1 uv run --env-file .env pytest
  packages/datadesk/tests/shell/test_ocr_service_contract.py` is the approved run of the Textract
  half of the OCR contract test. When the first page that Table P-1 declares in the QCMR has no
  envelope, it calls Textract once and writes the envelope to the archive bucket, so it needs the
  owner's go. Without `DATADESK_CONTRACT_TEXTRACT_SPEND=1` that half skips, even with every
  Textract variable set.
- `uv run --env-file .env datadesk check` parses and checks every edition the index holds and
  prints each edition's gate. It exits 1 when one gate does not pass. It caches the words in
  `.cache/words` and only reads the bucket.
- `uv run --env-file .env datadesk acks migrate <file> --reviewed-by <name>` reads the
  `acknowledge_totals` records of an old layout file, such as the old repo's
  `config/layouts/qcmr-positions.yml`, checks every edition as `check` does, and prints the
  acknowledgment files it proposes, one `# <dataset>/<stem>.toml` header above each, then each
  old residual that no failure has and each record of an edition it did not check. It writes no file, caches the words in `.cache/words` and
  only reads the bucket. A person reviews each proposal against the page before it goes in
  `packages/datadesk/src/datadesk/data/acks/`.
- `uv run --env-file .env datadesk release <release id>` checks every edition as `check` does,
  plans a release on top of the one `releases/latest.json` names, and prints the plan. It also
  needs `DATADESK_R2_RELEASE_BUCKET` in `.env`, and it only reads the two buckets. With
  `--publish` it stages the plan in the archive bucket, publishes it to the release bucket and
  moves the pointer. `--accept-diff <sha>` accepts the diff whose sha the plan printed. When the
  release has a row that the panel rule read, each run prints `panel_not_approved` until
  `docs/evidence/panel/approval.tsv` holds the owner's yes to `scores.md` as it is now, and
  `--publish` exits 1 before it writes anything. The file has the header
  `approved_on<TAB>page_sha256<TAB>words` and one line. When a record is graded `uncertain` the
  command also needs every read of the panel, for the share that its note gives.

## Hard rules

1. Never modify `../gov-budget-data`. Read it, quote it and port from it. Never edit, commit,
   branch, stash, reset or check out anything there. A hook blocks it.
2. A step is finished only when every clause of its check in design section 15 passes. Never
   weaken, skip, mark xfail or reword a check to make it pass. A check that looks wrong is a
   finding to report, not a test to change.
3. `checkedtables` and `datadesk.core` are pure: no files, sockets, processes, clock,
   environment, randomness, logging or mutable module state. A problem comes back as a finding,
   not a log line. The purity test enforces this. One exception stands, by decision 26:
   libarrow's own C++ code reads process settings from the environment, and no Python code of
   the core reads them.
4. A number is published only from words on the page. No value repair, and no search for a value
   beyond the glyphs that readers read, or left open, on the page. A reading of a scanned cell is a
   record with a page, its readers and a reason. Until the panel piece is released, a reading is
   recorded as it was before decision 52. From then on the panel rule reads each scanned cell that
   needs a reading (decision 52, design section 16.6). Under it a sum may choose among the values
   that readers read from the page, or settle a glyph that a reader left open, and it supplies no
   other value. A cell that the rule does not settle takes the reading it ranks first, marked
   uncertain, with the other readings listed. A cell that no reader read stays blank, and no value
   that the rule did not settle is published without the mark. One exception stands, by decision
   61: in the cash tables alone, a number read with no decimal mark gets its point before the last
   digit. A second exception stands, by decision 71: in the fund summary and the revenue
   schedules of the Budget in Brief for FY2011 to FY2015, which are scans, a cell that OCR read
   as `--`, `:`, `;` or `I` alone is the dash that the page prints, however sure OCR was. So is a
   cell of those tables in which OCR read no word, when all six panel reads give it as two hyphens
   (decision 72). A list names each such cell with its ink, and a test rebuilds it from the pages.
5. Public functions in `checkedtables` take no `bool` parameters, and its types have no flag
   fields. The shape test enforces this.
6. Closed lists stay closed. Adding a member to a pinned list (check relations, note kinds, the
   readers' refusal codes, the reasons a cell is `Unreadable`, the six vocabulary lists) changes
   the pin test and the design in the same pull request.
7. Following pstack, settle a question by running something when a run can settle it, make the
   reversible choice, and record it. Stop for the owner only on calls no run can settle: what a
   printed number means, what gets published, money, or anything touching `../gov-budget-data`.
   In a run under the standing go, stop only on the seven things that its bullet lists, and
   make, record and list every other call. A design change is recorded in `docs/design.md` and
   in `docs/deviations/step-NN.md` in the same pull request. A publishing call that the plan
   left open waits for the owner's one reading before the release, as "Fewer stops in a build"
   says, or before step 13 when a run under the standing go made it.
8. Credentials (R2, Textract) come from the environment. Never commit or print them. Textract
   calls through `datadesk ocr --spend` need the owner's go-ahead.
9. Agents open pull requests ready for review. The owner decides every landing, in one of two
   ways. In a run under the standing go, the root session lands the pull requests of a queued
   piece by squash, at the verified head with CI passing, once the piece's release is published
   or the standing go says that it needs none. No delegate merges. Outside such a run an agent
   merges a pull request only when the owner tells it to, in that session and for that pull
   request, and only at the verified head with CI passing. That instruction does not carry over
   to a later pull request or session. Agents never push to `main` and never force-push a
   branch they did not create. The one exception is a branch of the step's own GitHub stack:
   the owner of a pull request in that stack, a fix-round owner included, may force-push it
   after a rebase, with a lease on the head it last fetched.
10. A commit message names no model and no tool as an author: no `Co-Authored-By` line of any
    kind and no "Generated with" line. A squash merge takes the pull request title and a blank
    body. Agents never change the git author name or email.

## Code

- Python 3.12 or later. Frozen, slotted dataclasses for values, `StrEnum` for closed lists,
  `Decimal` for every amount, never `float`. A value that is one piece of text with a rule, such
  as `Sha256`, may be a `str` subclass whose constructor checks the rule
  (`docs/principles.md`, section 8.3). Type hints everywhere; `ty check` passes.
- Types say what a value means (`docs/principles.md`, section 8). A value with a rule of its
  own, such as a sha256, has a type of its own, and the one function that builds it checks the
  rule. A result with more than one outcome is a union of named types, never a bare `str` or
  `tuple` that stands for a failure. The caller handles each member and ends with
  `assert_never`, so `ty check` fails when one is missed.
- ruff, line length 100. Start from the rule set in `../gov-budget-data/pyproject.toml`.
- Docstrings (numpy style) on every public module, class, function and method under
  `packages/*/src`, checked by ruff's `D` rules. The first line says what the thing is for. The
  rest says what the signature cannot: what a value means on the printed page, its unit and
  period, the rule it holds, what comes back when the input is bad, and the page or quirk
  behind a choice. Add a `Parameters`, `Returns` or `Raises` section where a name and its type
  leave a question open. A private helper gets a docstring when its name and types do not say
  why it exists. Tests get none: a test's name is its sentence.
- A docstring never repeats its signature, and it is true of the code under it. Inline comments
  still follow pstack's `no-comments`. pstack keeps doc comments on a public API alone. Here
  every docstring this section asks for stays, on internal and private names too. This differs
  from pstack, and the project rule wins.
- A comment that explains a PDF quirk cites its dossier id (`# QPOS-Q12: ...`). The publisher's
  PDFs are an outside source this repo cannot reshape, so these comments stay.
- Build the `datadesk` command line with typer, and import typer only in `datadesk.shell.cli`. A
  command there is a thin typed function. It builds the ports it reads (`fetch` builds `Deps`),
  calls a plain function that tests call directly, and prints. Keep typer's own traceback
  printing off, so that once a command has loaded its settings every line it prints passes
  through `hide_keys` (hard rule 8). Import pydantic only in `datadesk.shell.loaders`. A model
  there is private, and a loader returns the core's dataclasses or `Refused`.
- Keep the names and signatures the design gives. Where the design gives a looser type than the
  type rule asks for, change the design in the same pull request (hard rule 7). If a module
  runs well past its estimate in section 12, say so in progress.md. Docstrings do not count
  against the estimate.
- The type rules date from November 25, 2026. Standards sweep B brought the sha256 and the
  readers' refusals to them. The rest of the code built before then waits for the plan of the
  step that next changes its file, and `docs/progress.md` lists it.

## Tests

- Write the step's check as failing tests first, then the code.
- Core tests run with sockets disabled (pytest-socket) in an empty temporary directory.
- Property tests use Hypothesis.
- CI's tests read real pages only as word fixtures that `datadesk fixture <sha> <pages>` writes
  to `packages/datadesk/tests/fixtures/words/` as Python literals. One test, which skips in CI,
  regenerates them from the held PDFs. Regenerate a fixture only on purpose, and say so in the
  commit.
- The `verify-step` skill is this repo's verification beside the gates: the check clause by
  clause, and the audits pstack's Prove It Works asks for. Codex runs it for every pull request,
  through the `codex-review` skill.

## Writing

Docs, commit messages and pull request text follow pstack's `unslop` and `technical-writing`
skills: plain and direct, no em-dashes. When a choice rests on evidence, cite the page or the
dossier quirk id. Pull request titles are `type(scope): subject`. An entry in
`docs/deviations/` is a few sentences: what changed, why, the run that shows it and the design
section. The pull request holds the history of its rounds.

## Data this repo does not hold

PDFs never go in git. From step 3 they live in the archive bucket on Cloudflare R2, keyed by
sha256. The City's feed and 79 of its QCMR reports, as a browser saved them on November 23,
December 5 and December 27, 2026, and the Wayback Machine's copies of the reports for September 30,
2006 and June 30, 2009 are in
`/Users/nhand/DataProjects/phillyledger-held/qcmr-city`, which `datadesk fetch qcmr --saved` reads.
The archive run of the Budget in Brief saves the feed's body, the 19 adopted books and
`responses.tsv` in `/Users/nhand/DataProjects/phillyledger-held/bib-city`, which `datadesk fetch
bib --saved` reads. The archive run of the monthly collections saves the City's 13 listing pages,
its 147 reports and `responses.tsv` in
`/Users/nhand/DataProjects/phillyledger-held/collections-city`, which `datadesk fetch
collections_city --saved` reads. The School District's 13 pages and 145 reports are in
`/Users/nhand/DataProjects/phillyledger-held/collections-school`, which `datadesk fetch
collections_school --saved` reads. The five tax series of step 10, as saved on December 30, 2026,
are in five folders beside those, each with its listing pages, its reports and `responses.tsv`:
`wage-industry-city` for `wage_industry`, `rtt-city` for `rtt`, `wage-residency-city` for
`wage_residency`, `birt-sector-city` for `birt_sector` and `sales-sector-city` for `sales_sector`.
`wage-industry-city` also holds the old repo's copies of the wage reports of December 2022, March
2024 and June 2024, whose addresses at the City now serve newer reports.

# Build step 6, the cleanup the owner picked

This plan takes a Plan run and Codex's review of the plan (`docs/plans/README.md`, "Which track a
step runs on"). Two of its fixes can change the release protocol (K4) and what a gate blocks
(K3), so the light track does not fit. Design section 15 has no entry for a cleanup, so the plan
holds its own check table. Its design changes are recorded in `docs/deviations/step-06.md`.

Step 6's nine pull requests, 64, 65 and 67 to 73, list 138 follow-ups. An id such as 68-2 is
follow-up 2 of pull request 68, as its text numbers them. On December 2, 2026 the planning
session sorted the 138 on one page and showed the owner the page:

- eight fixes, P1 to P8, which close 16 follow-ups. P1 is the session's own proposal, not one of
  the 138;
- 31 sentences and three tidy-ups, fixed in one batch;
- three records already owed to him;
- ten follow-ups that a later layer or his own reading closed;
- 32 notes for the plans of steps 7, 8 and 13;
- 43 to keep in `docs/followups.md`.

Asked "Do you take my picks for the cleanup, with the short-forms pull request starting from the
pydantic comparison: 'Yes to both' or 'I have changes'?", he answered "Yes to both", and changed
no pick.

Codex's review of this plan then moved five of the 138, as "Codex review" at the end says. One
of P1's seven was already held by a test, two need a test of their own, and two sentences were
already gone. The counts are now 15 follow-ups fixed by a clause, 29 sentences and three
tidy-ups, three records, 13 closed, 32 notes and 43 kept. No pick is added or dropped.

The short forms of the rows file, and the run that compares a hand-written loader with a strict
pydantic loader (`docs/principles.md`, section 8.7, and F050 of `docs/followups.md`), are a later
pull request, after the stack lands. Nothing here changes a TOML file or a loader.

Release `2026.12.02` was published on December 2, 2026 from `613d37d`. No fix here may change a
byte of its three data files, and K1 holds that.

## The pull request

One pull request, `fix(datadesk): close the step 6 follow-ups the owner picked`, on the branch
`step-06/j-cleanup`. Its base is `step-06/i-release` at `613d37d`. It is the tenth layer of stack
66, linked with `gh stack link 64 65 67 68 69 70 71 72 73` and its own number. No lower branch
changes. It makes no call to R2, no request to the City and no release. So `just gates` and each
timing run have the four `DATADESK_CONTRACT_S3_*` variables unset, and the pull request records
that the store's contract ran in memory and its S3 cases skipped. With them set, the contract
suite writes to the bucket they name.

## The check

Each test is written first and fails at `613d37d`, or on the mutant its row names. Each run is
recorded in the pull request.

| Clause | What it says | The test, and the run that proves it |
| --- | --- | --- |
| K1 | The plan of the 20 tables gives the three data files of release `2026.12.02`. | `test_the_plan_of_the_20_tables_gives_the_data_files_of_release_2026_12_02` in `tests/test_positions_release_plan.py`, which requires the three shas below. It fails on each of four mutants: `entity_status` always `linked`, `page` one less, Finance and Law swapped in `label_printed`, and the Commerce key changed at assembly in `2022-06-30`. |
| K2 | A release file with a dimension name outside the vocabulary fails validation, whatever the count and place of its dimensions. | A Hypothesis property in `packages/phillyledger/tests/test_manifest.py`, `test_a_dimension_name_outside_the_vocabulary_is_a_problem_at_any_place`. It fails when `vocabulary_problems` reads `.split("\|", 1)`, and when it matches a prefix of the name. And `test_plan_release_refuses_a_row_with_a_dimension_outside_the_vocabulary`, with the plan's tests: a row with `fund=all\|residency=all\|sector=north` makes `plan_release` raise `ValueError` that names `sector` (design section 3.2). It fails when the planner's `_words` passes on only a row's first two dimensions. |
| K3 | A failed parse blocks its own gate, whatever file its findings name. | `test_a_failed_parse_blocks_its_own_gate_whatever_its_findings_name` in `packages/datadesk/tests/core/test_check_run.py`. `_blocks` gives every `Failed` result one BLOCK finding `parse_failed`, with the document's own subject, after the result's own findings, as it gives `no_table` to a parse with no table. The test has two cases. A failure whose findings name another file gives a gate that does not pass and holds `parse_failed` alone, where at `613d37d` that gate passes. An ordinary failure gives its own BLOCK findings and `parse_failed`. Two assertions that list a failed parse's findings gain the new one: `test_check_run.py` line 44 and `tests/test_positions_checks.py` line 268. |
| K4 | The executor reads back each published file before the pointer moves, and the pointer's put is the last put to the release store. | `test_a_published_file_that_reads_back_short_stops_before_the_pointer_moves` and `test_the_pointer_moves_after_every_public_file` in `packages/datadesk/tests/shell/test_run_release.py`. The first runs once for each file of the plan, with a release store that changes one byte of that file and keeps its length: `run_release` raises `IntegrityError`, and the pointer is as it was before the run, absent on a first release and unchanged on a later one. It fails for an executor that reads back the CSV alone. The second requires a read of every published file from the release store after its put and before the pointer's put, and fails when the pointer moves right after the published manifest. |
| K5 | A checked edition refuses a parse of another version. | `test_a_checked_edition_refuses_a_parse_of_another_version` in `packages/datadesk/tests/core/test_check_run.py`: `CheckedEdition` raises `ValueError` when a member of `parsed` has a `version` that is not the edition's. |
| K6 | The core folder's eight runs in `tests/test_gates.py` no longer carry the small plan tests, and C4's children run the code their gate gives them. | No timing test, since no budget is named. The pull request records the pytest gate's seconds at `613d37d` and at the head, and pytest's collection at both: `packages/datadesk/tests/core/test_release_plan.py` holds 18 tests at the base, the tests that prove C4 stay in it, and each other test, with its parametrized cases, is collected exactly once from the new file. C4's two tests still fail on a clock read on the first-release path and on a set-order mutant. With one line planted in the gate's copy alone, the hash-seed half of C4 sees it. |
| K7 | The purity scan refuses `datetime.utcnow()`. | `BANNED_METHOD_CALLS` in `tests/test_purity.py` gains `utcnow`, and the scan's own cases gain `datetime.utcnow()`. A `utcnow()` planted in a core module fails the purity test. |
| K8 | A session can rebuild the canary's golden manifest. | `docs/progress.md` gives the command. The session runs it and gets `tests/golden/canary_manifest.json` byte for byte. |
| K9 | Each sentence of "The sentences" is cut or corrected, and no code path changes with it. | The run or quote its follow-up gives, repeated at the head. |
| K10 | Each record of "The records" says what the owner was shown and his words, and no more than its source holds. | Read against the pull request text each cites. |
| K11 | Every one of the 138 is in exactly one place: fixed here, closed, a note in `docs/plan-notes.md`, or kept in `docs/followups.md`. | The pull request's text lists the 138 ids, each with the line of the final diff that holds its fix, its note or its kept entry, or with the run or quote that closes it. |
| K12 | A subtotal that is one off in `over_under` fails `civilian_plus_uniform`. | `test_a_subtotal_one_off_in_over_under_fails_its_children_sum` in `tests/test_positions_checks.py`. With the District Attorney subtotal of `2026-06-30` raised from 84 to 85, and its children 44 and 40 as printed, the check fails with a residual of 1. It passes for a `ChildrenSum` that skips `over_under`, which K1 cannot see, since every result of the release passes. |
| K13 | Each labeled record names its fund in `fund_caption`. | A test in `tests/test_positions_names.py` that holds `fund_caption` to the matched column: 36 records each of `General`, `Other` and `Total`, and 12 empty ones for the variance column. It fails when every fund word moves into `group_caption`, which C9 passes today because it joins the two fields. |

The shas of K1, as the session of pull request 73 printed them and as the planning session
hashed the published files on December 2, 2026:

- `qcmr_positions.parquet`: `10eeb21f3efcc61d6d44ccf09e0edfd4c30d9094d7a27b17a68c163ac599d35c`
- `qcmr_positions.csv`: `a2331b51606bb1641164ba9419802985fbc87c8bb10ed52b603e60cf255a8a72`
- `qcmr_positions.checks.parquet`:
  `b157155f22e15517fab51bad204911d5cd4ad812b8572cffa367086dd7ee3293`

What each clause closes:

- K1: 69-11, 71-2, 71-3 and 71-6. K2: 70-1, which Codex's fix read marked rule 2. K3: 68-1.
  K4: 73-19 and 73-8. K5: 72-7. K6: 72-14 and 72-15. K7: 72-8. K8: 73-23. K12: 65-18. K13:
  71-4.
- K3 adds the finding code `parse_failed`. K4 changes the executor of design section 4.5. Both
  go into `docs/design.md` and `docs/deviations/step-06.md` in this pull request (hard rule 7).
  If a pin test holds the codes of `check_all`, the pin changes with them (hard rule 6).

## The sentences

A false sentence is cut, or shortened to what a signature, a test or a run shows. The fix adds no
claim and no list of cases. An item whose fix would need a code change, or would change a
published value, a label, a period, the kit's public shape or a closed list, is not fixed. It
moves to the kept items, and the pull request says why.

| Where | Items |
| --- | --- |
| `docs/design.md` | 65-6 (section 8.2, with the `evaluate` docstring), 67-8 (section 8.4, two sentences, with the `Gate.double_covered` docstring's "It is in no other list"), 68-12 ("The floor is a catalog value per series"), 68-15 (section 12, the `ParseResult` codec), 69-13 (the credit to decision 25 for `fiscal_ytd` and `fiscal_year`, with the `ReleaseRow.value_year` docstring), 70-6 ("Both encoders raise ValueError for the same values", with the `encode.py` module docstring), 72-9 (section 3.2, a key on both sides), 73-13 (section 4.5, what the plan prints), 73-16 (section 4, "before any effect"), 73-24 (section 4.5, the reason for the row-count check, with the `load_previous_release` docstring) |
| `docs/deviations/step-06.md` | 64-5, 68-14, 69-9, 70-12, 71-5 (and its line of 109 columns), 72-17, 73-17 |
| Docstrings | 64-3 (`CheckSet`), 64-9 (`Absolute`), 64-10 (the `qcmr_positions` module), 65-8 (`CellsEqual`), 65-14 (`_context`), 65-16 (`Outcome.MISSING_OPERAND`), 67-6 (the `report.py` module), 69-8 (`_scaled`), 70-11 (the `encode.py` module), 72-18 (`plan_release`, its `Raises`) |
| `docs/progress.md`, `docs/plan-notes.md` | 73-22 (the step 6 row: the contract suite ran on December 1, 2026 and release `2026.12.02` was published on December 2), 73-25 (the step 13 note on the release bucket's public address, and the reason design section 4.2 gives for `fixture` and `crops`) |

Three tidy-ups in tests: 64-6 (three parameters of `test_check_dsl.py` gain a type hint), 67-9
(the inline comment `# change 6`), 71-1 (`as_number` in `tests/test_positions_names.py` uses
`copy_negate()`).

The third part of 67-8 and 65-16 name something a docstring leaves out. Each is added only if a
test at the head holds it. Otherwise it is kept.

## The records

| Item | What the record gains |
| --- | --- |
| 69-7 | Decision 25's row in design section 16 says that one thing the owner was shown was wrong, as decisions 18, 19 and 23 do: "no check, canonical choice or test names it" did not hold, since `tests/test_positions_release.py` at `1450ccd`, line 243, read `value_year` and expected 2026 under `fiscal_year`. The row keeps his three choices and his words, and says nothing of why he chose. |
| 70-14 | Decision 26's row says what he was not shown: under `ARROW_DEFAULT_MEMORY_POOL=jemalloc` libarrow prints one line to stderr, `Unsupported backend 'jemalloc'`, and the bytes stay the same. |
| The calls and the definitions | `docs/deviations/step-06.md` gains one entry, which holds what pull request 73's text holds: on December 1, 2026 the owner read the 60 calls of pull requests 69 to 73 and the 38 vocabulary definitions on one page and answered "Keep all". Each call stays worded as a choice of the build that he read and kept. This plan is the planning session's own record of the rest: the page gave 11 calls in full, 47 as one line each, and the two withheld reasons, the dataset's note and the 38 definitions word for word, and the question was "After reading the page, do you overturn any call or definition before the release: 'Keep all' or 'I have changes'?" |
| The release | The same file records the real release: `2026.12.02`, on his words "Publish 2026.12.02" in the session of pull request 73, with the three shas of K1. |

## The rules, for the owner to read

Each text below is a proposal. The owner agreed to the three defaults on November 30, 2026 for
the rest of step 6, and making them last is his call. The planning session asks him about the
six texts when it shows him this plan. The Build writes a text only with his yes, the pull
request records his words on each, and a text he does not approve is left out.

1. `CLAUDE.md`, "How work runs here", a new bullet after "The loop stops":

   > **Fewer stops in a build.** The owner's go to build a step covers each pull request of its
   > plan, in order. After the fix round a confirmed finding is a follow-up without asking,
   > unless it falls under rule 1, 3 or 4 of "What blocks a pull request". One under rule 2 is
   > listed first among the follow-ups. While every release is private, which is until step 13,
   > a publishing call that the plan left open does not stop a build. The session builds the
   > recommended choice that a later release can replace, lists it in the pull request under
   > "Calls the owner may overturn", and records it in `docs/deviations/` as a choice of the
   > build. The owner reads a step's calls in one sitting before its release. Each write to R2,
   > any spend, each real release and each landing still need his go.

2. `CLAUDE.md`, hard rule 7, one sentence at its end:

   > A publishing call that the plan left open waits for the owner's one reading before the
   > release, as "Fewer stops in a build" says.

3. `CLAUDE.md`, hard rule 3, one sentence at its end (70-13, decision 26):

   > One exception stands, by decision 26: libarrow's own C++ code reads process settings from
   > the environment when the Parquet encoder runs, and no Python code of the core reads them.

4. Every place that says what blocks after the fix round: "rules 1 to 4" becomes "rules 1, 3 and
   4", with the sentence that a rule 2 finding found then is the first of the follow-ups. The
   places are `docs/plans/README.md` ("What blocks a pull request"), the "Fix review" line of
   `.claude/skills/codex-review/SKILL.md`, the two instructions of
   `.claude/skills/codex-review/prompts/fix.md` that name rules 1 to 4, and the sentence of
   `docs/working-with-claude-code.md` that lets "an unproven clause" ask for a second round. The
   session renders one fix prompt with `run.sh` and reads it.

5. `docs/plans/README.md`, "Stacks", one bullet:

   > A stack that `gh stack link` linked on GitHub alone is not tracked in a session's worktree,
   > where `gh stack rebase` answers "current branch is not part of a stack". There a branch
   > takes its parent's new head by `git rebase --onto <new parent head> <old parent head>` and
   > a push with a lease.

6. `docs/plans/README.md`, "What a plan holds", one sentence on the owner's questions:

   > A question covers its whole class, such as the year of every window and not the quarter's
   > alone.

The overlap that S6-G tried, a build that starts on its parent's build head, is not made a rule.

## The kept items and the notes

The session confirms each item at the head, by the run or the quote its follow-up gives, before
it writes the item down. Each entry keeps its id and its pull request.

- **Closed, and dropped once confirmed (13):** 65-1, 65-17, 67-2, 68-11, 69-6, 69-10, 70-16,
  72-1, 72-2, 72-3, 72-10, 72-11, 72-16. One that is still open at the head moves to the kept
  items. Three have their evidence from Codex's review of this plan. For 65-1, the gate test at
  line 194 of `tests/test_positions_checks.py` refuses the December 2025 table given for March
  2026. For 68-11, `docs/design.md` no longer holds `parsed.parsed`, which `d771455` cut. For
  72-11, the row "`ReleasePlan.blobs` holds bytes" is a reviewer's finding against an earlier
  design, kept as history, and the type of section 3.2 has `blobs` on `ReleasePlanned`.
- **`docs/plan-notes.md`, step 7 (19):** 68-2 first, then 65-9, 67-1, 67-3, 67-5, 67-10, 67-11,
  67-12, 68-4, 68-13, 68-16, 69-3, 72-4, 72-5, 73-1, 73-10, 73-14, 73-20, 73-21. The note for
  68-16 exists already, for the plans of steps 7 and 9: it gains the id and keeps both steps.
- **`docs/plan-notes.md`, step 8 (8):** 64-2, 64-7, 64-8, 65-2, 65-3, 65-5, 67-7, 69-12.
- **`docs/plan-notes.md`, step 13 (5):** 70-2, 70-7, 70-8, 70-10, 70-15.
- **`docs/followups.md`, "Follow-ups after step 6" (43):** 64-1, 64-4, 64-11, 64-12, 65-4, 65-7,
  65-10, 65-11, 65-12, 65-13, 65-15, 67-4, 67-13, 68-3, 68-5, 68-6, 68-7, 68-8, 68-9, 68-10,
  69-1, 69-2, 69-4, 69-5, 70-3, 70-4, 70-5, 70-9, 72-6, 72-12, 72-13, 72-19, 73-2, 73-3, 73-4,
  73-5, 73-6, 73-7, 73-9, 73-11, 73-12, 73-15, 73-18.

The note for 68-2 says why it is first. A printed number that is read as blank passes the gate:
provenance reads only the cells that have words, and coverage blocks only when every result of a
check lacks an operand. Codex's review of this plan ran it. With Finance's `actual_total` of
`2026-06-30`, printed as 133 on page 33, made blank, the gate passed with 288 results that pass
and 3 that lack an operand. The planner then stopped: `to_release_rows` raises `ValueError` for a
cell to publish that is not an `Amount` (design section 3.2). And a key that one side alone
holds, in an edition both releases hold, is `key_changed`, which blocks until the diff is
accepted. So nothing publishes without the number today, but the gate does not say so, and the
stop is an exception and not a finding. Release `2026.12.02` is not affected, since every one of
its 5,476 results passed. Step 7 reads scans, where a missed number is real, and the FY2010
editions print twelve cells that are truly blank (`QPOS.md`, line 215), so its plan must tell
the two apart. The fix changes what a gate blocks.

## Files

- Tests: `tests/test_positions_release_plan.py`, `tests/test_positions_checks.py`,
  `packages/phillyledger/tests/test_manifest.py`,
  `packages/datadesk/tests/core/test_check_run.py`,
  `packages/datadesk/tests/shell/test_run_release.py` and its fakes,
  `packages/datadesk/tests/core/test_release_plan.py`, `tests/test_gates.py`, one new root test
  file for the plan tests that move, `tests/test_purity.py`,
  `packages/checkedtables/tests/test_check_dsl.py`, `tests/test_positions_names.py`, and the test
  that holds `# change 6`.
- Source: `datadesk/core/checks/run.py` (K3, K5), `datadesk/shell/run_release.py` (K4), and the
  docstrings that "The sentences" names.
- Docs and rules: `docs/design.md`, `docs/deviations/step-06.md`, `docs/progress.md`,
  `docs/plan-notes.md`, `docs/followups.md`, `docs/plans/README.md`,
  `docs/working-with-claude-code.md`, `CLAUDE.md`, `.claude/skills/codex-review/SKILL.md` and
  `.claude/skills/codex-review/prompts/fix.md`.

No file under `packages/datadesk/src/datadesk/data/`, no word fixture and no golden file changes.

## Risks to probe

1. **K1 must hold as written.** Codex's review of this plan built the three files from the 20
   fixtures and compared them with the copies read back from the release: equal, at 5,432,487,
   98,628 and 6,237 bytes. If the test gives other shas, the session stops and reports the
   first differing row to the owner. It pins no other sha.
2. **K4 adds one read of each published file.** Its first run on R2 is step 7's release. The
   store's contract suite passed `get` on the release bucket on December 1, 2026.
3. **K6 must not weaken C4.** The two mutants of C4 are rerun at the head.
4. **K3 changes a failed parse's report.** No edition of the 20 fails its parse, so K1 still
   holds. The two assertions that K3's row names are the ones known to change. Another test
   that changes is named in the pull request.

## Verification

One Build session on Opus, as `docs/plans/README.md` gives it: one Opus owner, `just gates`,
`codex-review pr cleanup-step-06 step-06/i-release`, one fix round, `codex-review fix
cleanup-step-06 <reviewed-head>`, and one Fable read of the whole diff. The Build starts on the
owner's go, given after he has read this plan and answered on the six texts of "The rules".

This file is `cleanup-step-06.md` and not `step-06-cleanup.md`, as the earlier cleanups were
named, because `run.sh` refuses a plan name that starts with `step`.

## Codex review

Codex reviewed this plan at `c2dc55d` (`.codex-review/cleanup-step-06-plan-c2dc55d1.md`) and
raised eleven findings. The planning session confirmed each by the lines it quotes, and one by a
read of the published CSV, and revised the plan for all eleven.

1. K1's shas cannot see a `ChildrenSum` that skips `over_under`, since every result passes
   either way, nor C1's trust in `table_of`, nor which field of a labeled record holds the fund
   word. K12 and K13 are new, and 65-1 is closed by the gate test that already refuses it.
2. K4's test named the CSV alone. It now runs once for each file of the plan.
3. K2 tested `vocabulary_problems` alone. It gains one case through `plan_release`.
4. The note for 68-2 said a row that vanished counts as removed and never blocks. The planner
   stops on the blank, and a key that one side alone holds blocks as `key_changed`. The planning
   session had told the owner the wrong outcome on December 2, 2026, and corrected it to him
   with this plan.
5. `just gates` writes to R2 when the contract variables are set. They are unset for every run.
6. K3 says when `parse_failed` is given, and names the two assertions that change.
7. K6 compares pytest's collection, so no test is lost in the move.
8. 68-11 and 72-11 were already settled, and `Gate.double_covered` holds 67-8's sentence too.
9. The rule on what blocks after the fix round is also in the fix prompt and the owner's guide.
   The owner's yes on each text is asked, not assumed.
10. Decision 25's record no longer says why he chose, and the record of the calls holds what
    pull request 73's text holds.
11. K11 reconciles each id to the final diff, and 68-16 joins its existing note.

Codex also built the three data files from the 20 fixtures and found them equal to the release,
which settles the risk that K1 could not hold.

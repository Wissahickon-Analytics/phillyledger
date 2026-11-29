# Build step 5, the cleanup the owner picked

This plan runs on the light track (`docs/plans/README.md`), as the step 4 cleanup did, with one
addition: Codex also reads the fix diff. Step 5's six pull requests, 54, 55, 57, 58, 59 and 60,
listed 96 follow-ups, which were checked against `main` at `70280a6` and folded into 92 items,
F001 to F092, each with a proposed pick. On November 28, 2026 the owner was shown the list on a
page, each item with its title, detail, reason and proposed pick, and asked: "Tell me when your
picks are in, or should I go with my recommendations as they stand?" He answered "Go with your
recommendations", and changed no pick on the page. So the picks are the proposed ones: 18 to fix
here, 58 to keep in `docs/followups.md` and 16 to drop.

Of the 18, fourteen are sentences in the design, the deviations, the plan notes or a docstring,
two are records of what the owner was shown, and two are tests. None can change a published
value, a label, a period, the kit's public shape or the release protocol, and no word fixture
changes. No code under `packages/*/src` changes except docstrings.

An id such as F033 is an item of that list. The pull request's text gives each id with its
source, the follow-up of a step 5 pull request it came from.

## The pull request

One pull request, `fix(datadesk): close the step 5 follow-ups the owner picked`, on the branch
`step-05/h-cleanup`. Its base is `main` at `70280a6`. The step 5 stack has landed, so the branch
stands alone. It needs no call to R2 and no request to the City.

## The items

A false sentence is cut, or shortened to what a signature, a test or a run shows. The fix adds no
claim and no list of cases. Each run is recorded in the pull request.

| Item | What closes it | The run that proves it |
| --- | --- | --- |
| F003 | `test_each_p1_page_has_a_fixture_of_its_indexed_sha` in `tests/test_word_fixtures.py` compares each fixture's edition with its period start again, as the step 4 test did (item 50-3 of pull request 52). | In a scratch copy whose index files a fixture's sha under an edition of the same id and another start, the test at `70280a6` passes and the new one fails. |
| F004 | The `group_lines` docstring in `checkedtables/lines.py` stops naming `(1)` as the mark raised from FY2024 Q1. | The word fixtures print `(2)` after `Services` in the four FY2024 editions and `(1)` from FY2025 Q1. |
| F008 | Design section 3.1 and the `group_lines` docstring drop "its own among them". | `MOVED_OPENER` in `test_lines.py`, whose first word its own line does not hold. |
| F012 | Design section 3.1 and the `cut_pages` docstring stop saying that a grid page that lost one signature caption stops the table and is never taken for commentary. | A page that lost its era's only signature caption is a commentary page. |
| F017 | The four docstring sentences of pull request 55's follow-up 8: "never by its place in the row" and "in capitals" in the `qcmr_positions` module docstring, the era and binding of `CutPages` as the first grid page's, and "on its page" in `cut_pages`. | `bind_by_position`, the fund captions of `COLUMNS`, the first page `positional` does not name, and the subject of `no_grid_page`. |
| F018 | The shape 7 entry of `docs/deviations/step-05.md` drops "so no cell holds two amounts". | `Parks 120 1` gives Budget `['120', '1']`, which lexes as `Unreadable`. |
| F033 | A test in `packages/checkedtables/tests/test_assemble.py` with a cell of two words, such as `12 345`, that assembles to `Unreadable` with the reason `two_tokens`. | It fails with `lex_cell(words[:1], ...)` in `assemble.py` and passes at the head. |
| F044 | The `_printed_caption` docstring in `checkedtables/columns.py` stops saying a title over the lane is left out. | A grid titled `General Staff Report` gives `FIRST YEAR General FIRST General`. |
| F047 | Design section 2.1, the S5-C deviation entry "A caption regex matches on the first line of its caption" and the step 9 note "A City column's caption regex starts at the first line of its caption" stop saying no lane word above the matched line is read for that caption. | On the June 2026 P-1 fixture, `prior_other` reads `YEAR END ACTUAL Other`, with `YEAR END` on header line 7 and `Other` matched on line 9. |
| F048 | The same deviation entry says what the owner was shown and his words, in place of "the first of the three choices that the pull request's text gave him". | He was shown "A caption starts at the line its pattern first matches, so words printed above that line are lost. P-1 is right on all 40 pages. I recommend keeping the rule and adding one design sentence that a pattern starts at the first line of its caption." and answered "yes, run all four fixes". |
| F006 | Decision 19 in design section 16 stops saying he was shown the S5-A question in the S5-A Build session. | Pull request 54, follow-up 6. The question it quotes says "My earlier check skipped the commentary pages, which is how the plan got 46", in the voice of the session that wrote the plan. |
| F073 | The `parse` docstring in `qcmr_positions.py` speaks of a page of the run before the grid. | A `TablePages` record of pages 33 to 34 of `2026-06-30` gives no `commentary_page` for page 32. |
| F086 | Design section 3.2, the S5-F entry "How `period_of` dates a window" and the `period_of` docstring stop saying "each `year` years back". | `period_of` adds `stated.year` to the edition's year, so `-1` is the year before. |
| F087 | Design section 5.1 drops the reason "since the purity test refuses a dict display at module level". | `tests/test_purity.py` allows `MappingProxyType({...})` at module level. |
| F092 | Design section 2.2 and the S5-F entry "The 37 definitions" stop saying each line comes from the design's comments and the prototype's captions. The entry's sentence on the answer taken while the owner was away is unchanged. | Six lines have neither source: `window.month`, `window.quarter`, `window.fiscal_year`, `window.calendar_year`, `quantity.expenditures` and `quantity.encumbrances`. |
| F010 | The step 8 note "An empty lane for a caption printed over no values" stops saying such a column is `column_unbound` until the lane is built, and says that lanes meet, so it can take the next lane's values with no finding. | Codex's probe 3 of pull request 55, rerun at the head. |
| F046 | The step 9 note "A City column's caption regex starts at the first line of its caption" gains the January 2015 result. | On page 1 of the January 2015 City report, `JULY.*FINAL` stops the cut with `lane_unclaimed`, and `FINAL` reads `FINAL`. |
| F088 | The note "What step 5 leaves for the step 6 plan" gains a bullet: no test tells two subjects apart by fund, or a budget from an actual. | With the subject built without its dimensions, and with `Kind.ACTUAL` and `Version.NONE` for every column, the whole suite passes. |

An item that cannot close inside its size, or whose fix would change a published value, a label,
a period, the kit's public shape or a closed list, is not fixed. It moves to the kept items, and
the pull request says why.

The six questions still open for the owner are not settled, reworded or answered here: whether
`Office of Education` continues `Office of Children and Families`, whether FY2026 Q1 is an entity
seam for `Managing Director's Office` and `Mayor's Office-Comm. Empowerment & Opp.`, and the four
answers of pull requests 57, 58 and 60 taken while the owner was away. The sentences that record
those four stay as written.

## Follow-ups after step 5

`docs/followups.md` gains the entry "Follow-ups after step 5" in the form of the step 4 entry,
each item with its id and pull request: F002, F005, F007, F011, F013, F015, F016, F019, F022,
F023, F024, F025, F026, F027, F028, F029, F030, F031, F032, F034, F035, F036, F037, F038, F039,
F041, F042, F049, F050, F051, F052, F053, F054, F055, F056, F057, F059, F062, F064, F065, F066,
F067, F068, F069, F074, F075, F076, F077, F078, F079, F080, F081, F082, F083, F084, F085, F090
and F091.

31 of the 58 belong to a later step. The step 4 cleanup put such items in `docs/plan-notes.md`,
which a Plan run reads, since no session reads `docs/followups.md` unless its task names it. Here
each of the 31 stays in the follow-ups entry, which names its step, and one plan note lists them
by step, so each Plan run reads the ones that name it:

- step 6: F064, F069 and F084;
- step 7: F007, F027, F028, F029, F038, F039, F055, F065, F066, F074, F075, F076 and F078;
- step 8: F031, F049, F080, F081 and F082;
- step 9: F015, F022, F025, F026 and F042;
- step 10: F019 and F030;
- step 13: F051, F054 and F057.

The 16 items left are dropped. The pull request's text lists them with the reason for each.

## Notes for later plans

`docs/plan-notes.md` gains, at its end and set like the other notes: the note "The FY2022
year-end of `Managing Director's Office` differs between editions, a note for the step 6 plan",
word for word as it was written and checked, then the note that lists the 31 kept items
by step. F010, F046 and F088 change the notes the table above names.

## Files

- `docs/plans/step-05-cleanup.md`, this plan, as the first commit.
- `docs/design.md`, `docs/deviations/step-05.md`, `docs/followups.md`, `docs/plan-notes.md`.
- Docstrings only in `packages/checkedtables/src/checkedtables/lines.py`, `pipeline.py` and
  `columns.py`, and in `packages/datadesk/src/datadesk/core/tables/qcmr_positions.py` and
  `core/measures.py`.
- `packages/checkedtables/tests/test_assemble.py` and `tests/test_word_fixtures.py`.

## Verification

- `just gates` at the head, the CI run of the pull request, and `git status` clean after both.
- F003 and F033 each fail against the mutant above and pass at the head.
- `shasum -a 256 packages/datadesk/tests/fixtures/words/*.py` equals its value at `70280a6`.
- Codex verifies and reviews the pull request once (`codex-review pr step-05-cleanup main`), and
  reads the fix diff if a fix round runs.

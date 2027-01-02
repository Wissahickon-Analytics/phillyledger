# Build progress

The build order and each step's check are in `docs/design.md` section 15. Update this file in the
same branch as the work: status, the date the check passed, and what every later session needs.
Every session reads this file first, so it stays short.

| Step | What | Status | Branch | Check passed |
|---|---|---|---|---|
| 1 | Workspace, tooling, purity and shape tests | check passed | `step-01/a-workspace`, `step-01/b-import-contracts`, `step-01/c-kit-shape`, `step-01/d-test-isolation` | November 22, 2026, runs 45093444380, 45094817250, 45094829990 and 45092206629 |
| 2 | Kit, words to cells | check passed | `step-02/a-import-pin`, `step-02/b-value-types`, `step-02/c-words-to-lines`, `step-02/d-lexer`, `step-02/e-records` | November 23, 2026, head `73d428e2`, run 45130645501 |
| 3 | Archive for the QCMR from FY2022 | check passed | `step-03/a-index`, `step-03/b-listing`, `step-03/c-fetch-plan`, `step-03/d-shell`, `step-03/e-archive` | November 24, 2026, head `647b868b`, run 45538468977 |
| 4 | Words: PDF adapter, word cache, codec | check passed | `step-04/a-font-code-cells`, `step-04/b-codec-cache`, `step-04/c-words`, `step-04/d-fixtures`, `step-04/e-crops` | November 26, 2026, head `3c3d6df`, run 45927301261, and the owner's words on the row crops |
| 5 | QCMR positions parser, registry, row schemas, column vocabulary | check passed | `step-05/a-raised-marks`, `step-05/b-cut`, `step-05/c-rows`, `step-05/d-registry`, `step-05/e-positions`, `step-05/f-vocabulary` | November 28, 2026, head `6848f2e`, run 46194041311 |
| 6 | Checks, gate and release for positions (first release-quality dataset) | check passed; the store's contract suite ran on the release bucket on December 1, 2026, and release `2026.12.02` was published on December 2, 2026 | `step-06/a-check-dsl`, `step-06/b-engine`, `step-06/c-gate`, `step-06/d-check-all`, `step-06/e-release-rows`, `step-06/f-files`, `step-06/g-names`, `step-06/h-plan`, `step-06/i-release`, `step-06/j-cleanup` | December 2, 2026, head `b10dd07`, run 47025122204 |
| 7 | Older QCMR positions | check passed; release `2026.12.11` was published on December 11, 2026, release `2026.12.12`, which adds FY2008 Q2, on December 12, 2026, and release `2026.12.15`, which gives its 40 blank cells their values, on December 15, 2026 | `step-07/a-archive`, `step-07/b-reader`, `step-07/c-text-editions`, `step-07/d-ocr`, `step-07/e-ocr-pages`, `step-07/f-scans`, `step-07/g-acks`, `step-07/h-names`, `step-07/i-release` | December 11, 2026, head `dafef61`, run 48902311527 |
| 8 | Cash, O-2, O-3, `suggest` | check passed, without the two parts that decision 43 moved to the FY2007 reports and decision 65 retired, and with the five FY2008 gates that decision 48 held, of which one still stops (Table O-2 of FY2008 Q1); the stack landed on December 21, 2026, and release `2026.12.21`, the first with the three tables, was published the same day | `step-08/a-checks`, `step-08/b-obligations`, `step-08/c-personal-services`, `step-08/d-cash`, `step-08/e-series`, `step-08/f-ocr`, `step-08/g-scans`, `step-08/h-scans-o3`, `step-08/h2-fy2010-q4-cash`, `step-08/i-names`, `step-08/j-release`, `step-08/n-fy2008-cash`, `step-08/o-untested-readings`, `step-08/p-o3-fy2008-q1` | December 20, 2026, head `7b83101`, run 50720274371 |
| 9 | Monthly City and School collections | check passed; release `2026.12.31` adds both tables | `step-09/a-plan`, `step-09/b-archive`, `step-09/c-cut`, `step-09/d-city`, `step-09/e-school` | December 30, 2026, pull requests 145, 146, 147 and 148 |
| 10 | Five tax families | check passed; release `2026.12.31.2` adds five datasets | `step-10/a-plan`, `step-10/b-archive`, `step-10/c-years`, `step-10/d-rtt`, `step-10/e-wage` | December 31, 2026, pull requests 150, 151, 152 and 153 |
| 11 | Budget in Brief | check passed; release `2027.01.01` adds `bib_fund_statements`, the fund summaries and the revenue schedules, 103,062 rows, and changes none (`docs/evidence/step-11/release-diff.md`). The obligation history is in release `2026.12.14` (`docs/plans/bib-obligation-history.md`) | `step-11/a-plan`, `step-11/b-text`, `step-11/c-scans`, `step-11/d-cross` | January 1, 2027, pull requests 155, 156 and 157 |
| 12 | Supplemental reports, one statement at a time | in build; the plan is written, and S12-B has the source, its rules, the City's 23 files in the archive and the list of their statements. S12-C reads the 14 revenue statements of FY2010, and their gate passes. S12-D reads the 284 of the other 22 reports, and all 23 pass. S12-E reads the 667 statements of the other five operating tables. 22 reports pass with all six tables, and FY2012 is blocked on two pages | `step-12/a-plan`, `step-12/b-archive`, `step-12/c-revenues-fy2010`, `step-12/d-revenues` | |
| 13 | `watch`, the reader, first full release | not started | | |
| 14 | QSMR, the held-out test of the kit | not started | | |

The step 1 check passed in four `pull_request` runs of `.github/workflows/ci.yml`:

- Clean: run 45093444380 at `d3a9477dad72aa38751277fd2d4f3ee684b49ce1`, the head of
  `step-01/d-test-isolation` after the restack and before the commit that set this row. Every
  gate passed on Python 3.12 and 3.14.
- C2: run 45094817250 at `57b19ab8a77c2756903ea7479706838000c477ce`, with `import boto3` planted
  in `datadesk.core`. The `uv run lint-imports` step failed with `datadesk core is pure BROKEN`.
- C3: run 45094829990 at `b843fa8f426df090c28213c6bf6898d5b83bb935`, with a `bool` parameter
  planted in `checkedtables`. The `uv run pytest` step failed with `AssertionError: planted`.
- C4: run 45092206629 at `71a76f3d16b74a8bb5c604dac03a3c170f7d8636`, with a `socket.socket()`
  call planted in a core test. The `uv run pytest` step failed with `SocketBlockedError`.

The three plant runs came from temporary pull requests 14, 15 and 13, which are closed. Each plant
is one commit on a stack head. C2 ran on `8979428`, the final head of
`step-01/b-import-contracts`, and C3 on `7189a67`, the final head of `step-01/c-kit-shape`. C4
ran on `b4eda02` of `step-01/d-test-isolation`, which has the same patch id as `d3a9477`, the
restacked S1-D head that the clean run used.

## Where the rest is

No session reads these by default. Open one when the work needs it.

- `docs/deviations/step-NN.md`: what each step changed in the design, and why.
- `docs/plan-notes.md`: notes that a step left for the plan of a later step, and gaps in the
  gates that review reads for. The Plan run of a step reads the ones that name it.
- `docs/followups.md`: confirmed findings that did not block their pull request, by step.
- `docs/queue.md`: the pieces a run under the standing go takes, in the owner's order. The root
  of such a run reads it. No other session does.

## Notes for every session

Commands that matter and traps in the tooling. A note belongs here only when every later
session needs it. A note for one later step goes in `docs/plan-notes.md`.

- **What the type rules leave for later steps** (November 25, 2026. Updated November 25, 2026,
  standards sweep B, November 26, 2026, S4-B, and November 30, 2026, S6-D). The owner asked for
  typer, docstrings and the type rules of the book Robust Python. `CLAUDE.md` (Code) and section
  8 of `docs/principles.md` hold them. Standards sweep A brought the code of steps 1 to 3 to the
  typer and docstring rules,
  and ruff checks docstrings in all three packages. Sweep B gave a sha256 the type `Sha256` and
  named the readers' refusals `PeriodRefusal` and `SkipReason`. New code follows the rules. No later
  sweep takes the rest. Asked whether each should wait for the step that next changes its file, the
  owner answered "Yes, wait per step", so each waits for the plan of that step:
  - a URL, a `listed_at` stamp and an edition id. The word cache key (`WordKey`, S4-B), the
    archive's key for a PDF (`StoreKey`, BH-B) and `Rejection.reason` (BH-B) have their types.
    The parse cache is dropped, so no parse cache key needs one (S6-D);
  - the other callers in `datadesk` that tell a union apart with an early `isinstance` return,
    or with a `match` that has no `assert_never`, which
    `rg 'isinstance\(|^\s*match ' packages/datadesk/src` lists. S4-D turned the two in
    `fetch_command` into `match` statements that end in `assert_never`.
  S6-D gave `load_catalog` and `gather_repo` the refusal `Refused`, now of `core/context.py`,
  and each command that calls `gather_repo` ends its `match` in `assert_never`.
  `checkedtables/__init__.py` exports nothing yet, so `Sha256` is imported from
  `checkedtables.refs`.
  S6-F gave `phillyledger.manifest` a `Sha256` of its own with the kit's rule, since the
  reader may not import the kit (shape 12 of `docs/plans/step-06.md`).
- **`uv.lock` and `exclude-newer`** (November 22, 2026, step 1). The owner's uv config and
  `UV_EXCLUDE_NEWER` set `exclude-newer = "1 week"`, and `uv lock` records that span in
  `uv.lock`. A machine without the setting, such as a CI runner, rejects the lock: `uv lock
  --check` exits 1 with "removal of global exclude newer". The root `pyproject.toml` sets the
  same span under `[tool.uv]`, so the lock checks the same everywhere. Change both together.
  `UV_NO_CONFIG=1` and `UV_CONFIG_FILE` also drop that `[tool.uv]` table. Under either,
  `uv lock --check` fails when `UV_EXCLUDE_NEWER` is not set in the environment, and exits 0
  when it is. To test the lock without the owner's config, read the CI run's `uv sync --locked`
  step.
- **Modules that hold only a docstring** (November 22, 2026, step 1, S1-B. Updated November
  25, 2026, standards sweep A). import-linter refuses a contract that names a module that does
  not exist (`Module 'checkedtables.checks' does not exist.`, exit 1), and a wildcard that
  matches nothing keeps its contract with no warning. So the modules that the contracts name
  exist before their code. At the head of sweep A, 36 modules hold only a docstring that gives
  the job design section 12 lists for them: 6 in `checkedtables`, 5 in `phillyledger` and 25 in
  `datadesk.core.tables`. Nine packages hold only a docstring in `__init__.py`. Later steps fill
  them. Deleting any of the 36 modules breaks `uv run lint-imports`, and so does deleting the
  `__init__.py` of `checkedtables.checks`, `datadesk.core`, `datadesk.core.tables`,
  `datadesk.shell` or `phillyledger._shell`. Deleting the `__init__.py` of `checkedtables`,
  `datadesk`, `datadesk.shell.adapters` or `phillyledger` leaves all nine contracts kept.
- **ruff skips Markdown and the word fixtures** (November 22, 2026, step 1. Updated November 26,
  2026, S4-D). ruff 0.17 includes `*.md` by default and formats the Python blocks in it.
  `uv run ruff format --check .` failed on `docs/design.md`, whose code blocks align their
  comments on purpose. The root `pyproject.toml` excludes `*.md`. It also excludes
  `packages/datadesk/tests/fixtures/words`, where ruff found 9,219 errors and 20 files to
  reformat, so no gate rewrites a word fixture. prek's ruff hooks pass `--force-exclude`, so they
  skip the folder too. ty still checks the fixtures: at S4-D, `uv run ty check` took a median of
  0.13 s with the 20 files and 0.11 s without them, over seven runs each.
- **`ci.yml` is pinned** (November 22, 2026, step 1). `test_ci_runs_every_gate` in
  `tests/test_gates.py` fails unless `.github/workflows/ci.yml` equals, byte for byte, a header
  constant plus one step per member of `GATES`. A workflow change edits both files in the same
  pull request. A new gate joins `GATES` and gets its step at the end of `ci.yml`. A scan for
  forbidden strings, tried first, let eight broken workflows pass. The `Kit size report` step is
  not a gate, so it sits in the pinned header, after `Python version`.
- **The shape pins grow with the kit** (November 22, 2026, step 1, S1-C. Updated November 23,
  2026, S2-B, and November 27, 2026, S5-B and S5-C). In `packages/checkedtables/tests/test_library_shape.py`, `FIELD_SNAPSHOT` started
  as `{}` and `test_bool_fields_are_page_facts_only` expected `set()`. S2-B pins the fields of
  its 18 dataclasses, each in the commit that creates the class, and the bool test expected
  `{("Word", "bold")}`. The pull request that adds a kit dataclass adds its fields to
  `FIELD_SNAPSHOT`.
  `kit_dataclasses` counts every dataclass of `checkedtables` that a public name in a public
  module reaches. S5-B created `RawRow`, and the bool test expects `("RawRow", "bold")` beside
  `("Word", "bold")` (decision 20). S5-C created `Column`, and the test expects
  `("Column", "printed")` too.
- **Kit types imported only under `TYPE_CHECKING`** (November 22, 2026, step 1, S1-C). The shape
  test evaluates a parameter's annotation with each name that does not resolve at run time
  standing for an unknown type. So `amount: "Decimal"`, with `Decimal` imported only under
  `TYPE_CHECKING`, neither raises nor counts, `flag: "bool | Decimal"` still counts as a `bool`
  parameter, and the return type is never read. Dataclass fields still go through
  `typing.get_type_hints`. A kit dataclass with the field `amount: "Decimal"` and that import
  fails `test_bool_fields_are_page_facts_only` with `NameError`, so import a field's type at run
  time.
- **`test_closed_lists_are_pinned` pins `Check`, `RowSel`, `NoteKind`, `PeriodRefusal`,
  `SkipReason`, `UnreadableReason` and the six vocabulary lists** (November 22, 2026, step 1,
  S1-C. Updated November 26, 2026, S4-A, November 28, 2026, S5-F, and November 29, 2026,
  S6-A). Each list's pin lands in the pull request that creates the list, in
  `packages/checkedtables/tests/test_library_shape.py` (`CLAUDE.md`, hard rule 6). S3-C
  creates `NoteKind` and writes the test with its pin. Sweep B pins the readers' refusal codes,
  `PeriodRefusal` in `datadesk.core.fetch` and `SkipReason` in `datadesk.core.listings.titles`.
  S4-A pins `UnreadableReason`, the reasons a cell is `Unreadable`, in `checkedtables.kinds`,
  and S5-C adds `low_confidence` to it. S5-F pins the six vocabulary lists of
  `datadesk.core.vocab`, `Kind`, `Version`, `Window`, `How`, `Dim` and `Quantity`, each by its
  values. S6-A pins `Check` and `RowSel` of `checkedtables.checks.dsl`, by class name. The
  `StrEnum` classes that S2-B created, such as `Severity`, are pinned nowhere, because section
  11.4 does not list them.
- **Every test runs with sockets blocked** (November 22, 2026, step 1, S1-D). `--disable-socket`
  and the audit hook in the root `conftest.py` apply to every test, so a later adapter contract
  test that needs the network opts in with the `enable_socket` marker of pytest-socket. The
  marker reopens calls to `socket.socket()`, and an unmarked test after a marked one is blocked
  again. The marker is the only way in. The audit hook reads the marker alone, so a test that
  asks for pytest-socket's `socket_enabled` fixture still fails with `SocketBlockedError`. A name
  that a module binds with `from socket import socket` stays blocked under the marker, because
  the root `conftest.py` installs pytest-socket's block before that import runs. Probed at S1-D,
  under the marker `socket.socket().close()` passes and the early-bound `socket().close()` fails
  with `SocketBlockedError`.
  - pytest-socket 0.8.1 replaces only the names `socket.socket`, `socket.getaddrinfo` and
    `socket.gethostbyname`, and lifts its block before fixture finalizers run. The audit hook
    covers the rest. In a core test, `socket.SocketType()`, `_socket.socket()`,
    `pytest_socket._true_socket()`, a reloaded `socket` module, `_socket.getaddrinfo`,
    `_socket.gethostbyname`, `socket.gethostbyname_ex`, `socket.getnameinfo`, the
    `socket.gethostbyaddr` audit event, and a socket opened after the `yield` of a function- or
    module-scoped fixture each fail with `SocketBlockedError`. `socket.gethostname()` and
    `platform.node()` still work. The probes used unconnected sockets, numeric loopback input
    with numeric flags, and `sys.audit` for `gethostbyaddr`.
  - Two routes still pass. CPython raises no audit event for `_socket.socketpair()`, which makes
    a pair of local sockets, and a subprocess that a test starts opens sockets freely.
  - pytest runs a session-scoped fixture's finalizer inside the last test's protocol, so when
    that test carries `enable_socket`, the finalizer can open a socket even though an unmarked
    test requested the fixture. Probed at S1-D on an unconnected socket, the finalizer opened it
    and the run ended `5 passed`, and with the marker removed it failed with
    `SocketBlockedError` at teardown.
  - A class that a module defines on `socket.socket` keeps the block for the whole session when
    the module is first imported after the root `conftest.py` blocks sockets. `ssl` is one.
    `ssl.SSLSocket` subclasses pytest-socket's guard, so under the marker
    `ssl.create_default_context().wrap_socket(...)` fails with `SocketBlockedError`. With
    `import ssl` at the top of the root `conftest.py`, the same probe passes and the isolation
    tests still pass. Probed at S1-D with the audit hook in place, on an unconnected socket. S3-D
    put `import ssl` at the top of the root `conftest.py` for the S3 contract suite. The probe
    under the marker failed before that line and passed after it (November 24, 2026).
  - Each blocked call also prints the `UserWarning` that `SocketBlockedError` issues when it is
    created, so `uv run pytest` reports seven warnings. Six are the blocked calls in the isolation
    tests. The seventh comes when a shell test imports urllib3 through boto3. urllib3 opens an
    IPv6 socket at import to set `HAS_IPV6`, the block refuses it, and urllib3 catches the error.
    So under pytest urllib3 runs with `HAS_IPV6` false and resolves IPv4 addresses alone
    (November 24, 2026, S3-D).
- **A core test's package- or session-scoped fixture sees the checkout** (November 22, 2026,
  step 1, S1-D). `_empty_module_working_directory` gives each core test module an empty folder,
  but pytest sets up a package- or session-scoped fixture first, so one that a core test requests
  still runs in the checkout. Probed at S1-D, fixtures of session and package scope found
  `pyproject.toml` in the working directory, and one of module scope did not.
- **How step 1 landed** (November 23, 2026). The owner told the agent to merge the four pull
  requests, and they landed in order as squash commits `fa0eb1d` (#1), `fe83e1e` (#6), `db9ccd6`
  (#8) and `c22c101` (#10). After each squash, `main` had the tree of the head that landed, which is
  the base the next pull request was built on. So a merge of `main` into the next branch with
  `-s ours` moved it onto `main` with no force-push and no change to its tree. Each landing checked
  that the branch was at its verified head, that its patch id was unchanged, and that CI passed on
  the head that landed. The push run of CI on `c22c101`, run 45096500670, passed on Python 3.12 and
  3.14. The owner also kept the build's other choices: the byte pin of `ci.yml`,
  `exclude-newer = "1 week"` and the ruff exclusion of `*.md`. Hard rule 9 in `CLAUDE.md` is
  unchanged. During step 1, fresh owner agents force-pushed, with a lease, branches that an earlier
  agent had created, which crosses the rule's letter. Any change to the rule is the owner's to make.
- **Hard rule 9 changed** (November 23, 2026). The rule said agents never merge. The owner told
  agents to merge the four step 1 pull requests, pull request 16 and pull request 12, then asked
  for the rule to match. An agent now merges a pull request only when the owner tells it to, in
  that session and for that pull request, at the verified head with CI passing. The clauses on
  pushing to `main` and on force-pushing are unchanged, so the force-pushes in the note above
  still cross the rule.
- **Hypothesis writes nothing in the checkout** (November 23, 2026, step 2, S2-B). The root
  `conftest.py` registers and loads one profile with `database=None`, `derandomize=True` and
  `deadline=None`, so every machine draws the same examples. A wider search is a command a person
  runs with another profile. Hypothesis 6.170.15 still writes `.hypothesis/constants` under the
  working directory it was imported in, and its pytest plugin starts the writes during
  collection, so `pytest_configure` points it at a temporary folder with
  `set_hypothesis_home_dir` and `pytest_unconfigure` removes the folder. When the folder could
  not be made, teardown has nothing to remove and leaves the first error to show.
  `test_hypothesis_writes_nothing_in_the_workspace` in `tests/test_gates.py` runs a property test
  in a workspace copy and fails when a `.hypothesis` folder appears there.
- **A test imports a fixture module by its path from the checkout root** (November 24, 2026,
  step 3, S3-B). Under `--import-mode=importlib`, pytest names a test module by its path, as
  `packages.datadesk.tests.core.test_watch`, and makes each folder above it a namespace module.
  So a test imports a fixture beside it as
  `from packages.datadesk.tests.core.fixtures.qcmr_feed import FEED`, with no `__init__.py`.
  ty resolves that name because `[tool.ty.environment] root` in the root `pyproject.toml` ends
  with `"."`. Without it, `uv run ty check` fails with `import-not-found`. A relative import
  passes pytest and fails ty the same way. ruff sorts the import with the outside packages. A
  test under the root `tests/` imports the same way, because `pythonpath = ["."]` in
  `[tool.pytest.ini_options]` puts the checkout on `sys.path` (S4-D). Without that line, the
  whole suite collected `tests/test_word_fixtures.py`, and `uv run pytest tests/` failed on it
  with `ModuleNotFoundError: No module named 'packages'`.
- **Rebuilding the canary's golden manifest** (December 2, 2026, the step 6 cleanup).
  `tests/golden/canary_manifest.json` is the manifest of the canary's release. It holds the 38
  definitions and each dataset's notes, so a changed word fails
  `test_the_canary_runs_from_bytes_to_a_release`. After a change made on purpose, this command
  writes the file again from the canary, run in memory with no network and no `.env`:
  `uv run python -c "from pathlib import Path; from tempfile import mkdtemp; from tests.test_canary import GOLDEN, canary, manifest_bytes; GOLDEN.write_bytes(manifest_bytes(canary(Path(mkdtemp()))))"`.
  On December 2, 2026 it gave the committed file byte for byte. Since S8-J the canary serves
  every table of its two editions, so the command no longer parses the served tables alone, and
  on December 20, 2026 it wrote the manifest of the four datasets.
- **A derived column of two periods names `dated_by`** (December 3, 2026, the derived-period
  fix). A derived column is published under the window and period of the stated column that
  `dated_as` gives. A column whose operands are dated in more than one window, year or month
  names the operand that dates it, or the catalog rules and the release writer refuse it
  (decisions 27 and 28, design section 2.2). `tests/test_positions_release_plan.py` holds two
  sets of shas. `PINNED_DATA_FILES` are the three data files that the plan of the 20 tables
  gives, which `test_the_plan_of_the_20_tables_gives_the_pinned_data_files` requires.
  `RELEASE_2026_12_02` are the files of the published release, which
  `test_only_the_variance_s_window_and_period_differ_from_release_2026_12_02` requires of the
  rows with each variance's window and period set back. Counted as design section 12 counts,
  `core/measures.py` holds 198 lines against its estimate of 230, and `core/release/rows.py` 244
  against 180.
- **The rows loader reads with pydantic, in the shell** (December 3, 2026, rows-short-forms A).
  `load_row_schema` is in `datadesk.shell.loaders.rows`. Only `datadesk.shell.loaders` imports
  pydantic, and the rows file takes four short forms (design sections 5.1 and 12.5). Counted as
  design section 12 counts, `shell/loaders/rows.py` holds 179 lines and `core/rowschemas.py` 67.
- **The registry and the catalog read with pydantic, in the shell** (December 4, 2026,
  rows-short-forms B). `load_registry` and `load_catalog` are in `datadesk.shell.loaders`,
  `Refused` is in `core/context.py`, and `datadesk.core` reads no TOML. Counted as design section
  12 counts, `shell/loaders/registry.py` holds 135 lines, `catalog.py` 105, `findings.py` 43 and
  `rows.py` 152, and `core/catalog.py` 67.
- **The records folder** (December 5, 2026, S7-A). `gather_repo` reads every `.toml` file under
  `packages/datadesk/src/datadesk/data/records` (`RECORDS_PATH` in `shell/gather.py`) with
  `load_records`, and refuses a checkout with no such folder as `records_unreadable`, as it does
  the registry and rows folders. So a test that builds a checkout copies `RECORDS_PATH` beside
  `REGISTRY_PATH` and `ROWS_PATH`. Counted as design section 12 counts, `shell/loaders/records.py`
  holds 97 lines, `core/records.py` 102 (estimate 273), `shell/gather.py` 140 (110),
  `core/catalog.py` 91 and `shell/loaders/catalog.py` 122, against the 67 and 105 counted at
  rows-short-forms B. `gather.py` runs 30 past its estimate with the fifth loader's match.
- **The P-1 runs of the 50 text editions** (December 5, 2026, S7-C).
  `packages/datadesk/tests/fixtures/p1.py` holds `RUNS`, the 20 editions of FY2022 to FY2026,
  `OLDER_RUNS`, the 30 of FY2014 Q3 to FY2021 Q4, and `TEXT_RUNS`, all 50. A test of a claim
  about the 20 reads `RUNS`, and `tests/test_positions_release_plan.py` plans the release of the
  20 from it. A test that the design asks of every edition reads `TEXT_RUNS`. Counted as design
  section 12 counts, `core/tables/qcmr_positions.py` holds 181 lines against its estimate of
  90, and 147 at the head of S7-B. The title rule takes 27 of the 34 lines S7-C adds:
  `_title_findings` 24, its two patterns 2 and the import of `MONTHS` 1. ruff's formatter puts
  each of the five parts of `parse`'s findings on a line of its own, 6 more, and the band's
  pattern takes 1. `core/fetch.py` holds 187 (230).
- **The OCR path of the scans** (December 5, 2026, S7-D). Each of the 26 scans has a
  `[[table_pages]]` record beside its `[[word_source]]`, with its two P-1 pages and the turn
  that sets them upright. A scan's words come from the envelope of one Textract response for
  each declared page, at `ocr/<sha>/<page>/<hash>.json` in the archive bucket, and a scan with
  a page that has no envelope stops its own gate with `ocr_missing`. `datadesk ocr` prints the
  pages that lack one, and only `--spend` calls Textract. The 52 envelopes were archived on
  December 10, 2026, so no scan's gate holds `ocr_missing` now. A test that builds a scan writes
  its own records file,
  since the checkout's records name the City's shas. Counted as design section 12 counts:
  `core/ocr.py` 119 lines (estimate 90), `shell/adapters/textract.py` 43 (80),
  `shell/run_ocr.py` 26 (50), `core/records.py` 130 (370 with `shell/loaders/records.py`, which
  holds 132), `core/parse_plan.py` 109 (215), `core/context.py` 117 (80),
  `core/checks/run.py` 151 (150), `shell/run_parse.py` 65 (90), `shell/ports.py` 72 (80),
  `shell/settings.py` 62 (50), `shell/report.py` 186 (140) and `shell/cli.py` 498 (246).
  `core/ocr.py` runs 29 past its estimate: the envelope's ten keys take 14 lines, one to a line
  as ruff's formatter puts them, and its three strict readers 10. `shell/cli.py`
  held 431 at the head of S7-C, and the `ocr` command, `ocr_command`, the OCR fixture path and
  their imports add 67.
- **What the kit does with an OCR page** (December 10, 2026, S7-E). An OCR page's words group into
  lines along the page's tilt, and a page with no drawn rule binds a shared caption by its groups'
  printed order. Each of the 52 scanned P-1 pages binds ten columns, and of its 1,628 body lines
  1,616 are whole rows and 12 are the FY2010 rows that print a blank variance. A value cell with
  no word blocks as `blank_cell` unless a `BLANK_CELL` note names it, and every OCR cell with a
  word under the floor of 95 that no reading accepts is `Unreadable`. The records take `[[note]]`
  and `[[reading]]`, and `datadesk readings <folder>` draws the sheets the owner checks. The scans
  still fail `datadesk check`, with `missing_row`, `unknown_row`, `unreadable_cell` and four
  `blank_cell`, until S7-F writes their rows, registry names, readings and notes. Counted as
  design section 12 counts, against the head of S7-D: `lines.py` 133 (estimate 120, from 90),
  `columns.py` 326 (330, from 267), `lex.py` 248 (230, from 176), `records.py` 140 (140, from
  119), `assemble.py` 167 (140, from 150), `core/records.py` 177 and `shell/loaders/records.py`
  197 (370 together, from 130 and 132), `core/release/rows.py` 306 (180, from 244),
  `core/release/plan.py` 299 (210, from 276), `core/release/provenance.py` 87 (90),
  `core/checks/run.py` 152 (150), `core/parse_plan.py` 109 (215), `core/tables/qcmr_positions.py`
  183 (90), `shell/report.py` 217 (140, from 186) and `shell/cli.py` 566 (246, from 495). The kit
  size report prints `checkedtables: 2696 lines (budget 3,800)`. `rows.py` runs furthest past.
  `_shown` gives each kind of cell its row's printed text, reading, review id, box, source and
  proof, and `_blank_box` finds a blank cell's box from its lane and its row's line on the cut
  page. `lines.py` gains the tilt rule, 43 lines, and `lex.py` clauses 1 to 5, 72. `cli.py` gains
  `readings_command` and its command, 71.
- **The 26 scans parse** (December 10, 2026, S7-F). All 76 editions of Table P-1 parse with
  no BLOCK finding, and `datadesk check` passes 70 gates. Six block on the scans' own sums:
  FY2008 Q1, Q3 and Q4 on TOTAL ALL FUNDS, FY2011 Q2 and Q3 on its actual total, which S7-G
  acknowledges, and FY2008 Q2, which decision 5 withholds, on five checks. The records then held
  416 readings of the scans, 40 of them null and all in FY2008 Q2, and 12 `BLANK_CELL` notes.
  Decision 42 gave the 40 values (note of December 15, 2026). The
  sheets the owner checks are drawn by `datadesk readings` and are not in git. `Streets -
  Transportation` is the Streets department (decision 33), and a lone `O` reads as 0 through a
  reading (decision 34). An unreadable total leaves its sums unchecked (decision 31). Counted as
  design section 12 counts: `lex.py` 251 (estimate 230, from 248) and `checks/engine.py` 374
  (270, from 373).
- **The acknowledgments load** (December 11, 2026, S7-G). `datadesk check` passes 75 gates and
  blocks FY2008 Q2 alone, on four open failures, with TOTAL ALL FUNDS' actual -4 covered. Six
  files in `data/acks/qcmr_positions/` hold one acknowledgment each, for FY2008 Q1 to Q4 and
  FY2011 Q2 and Q3, which `datadesk acks migrate` proposed from the old repo's seven records.
  `RepoSnapshot.acks` holds them, and each gate takes its own edition's. The owner's answer of
  December 11 rewords the check (decision 35): nine of the 12 known residual cells reproduce,
  and the three of FY2008 Q2 whose sums hold a null reading are named. A check set that names
  no table now stops its edition, and `proof_of` matches a covered failure whole. Counted as
  design section 12 counts: `core/acks_migrate.py` 145 (estimate 140), `shell/loaders/acks.py`
  197 (new), `checks/acks.py` 137 (190, from 130), `core/checks/run.py` 172 (150, from 152),
  `core/release/proof.py` 67 (110, from 64), `core/context.py` 118 (80, from 117),
  `core/records.py` 183 (from 177, and 380 with `shell/loaders/records.py` against 370),
  `shell/gather.py` 158 (110, from 140) and `shell/cli.py` 619 (246, from 566). `cli.py` gains
  the `acks` group and `acks_migrate_command`, 53, and `gather.py` the sixth loader, 18.
- **The older numbers hold to their names** (December 11, 2026, S7-H). The baseline holds the old
  release's 4,648 rows of the 76 editions, and the two P1 tests compare 34,740 parsed and 34,092
  released cells with it. At S7-H `docs/evidence/resolved/qcmr_positions.tsv` held the 93 pairs
  that differed, each read on a crop of the City's file: 40 null readings of FY2008 Q2, one cell
  the old release misread, four equal values printed apart, and the 48 withheld cells of
  decision 32. It holds 65 since decision 42 (note of December 15, 2026). Fire's
  adopted General Fund count of FY2008 Q2 prints `2,42` and a filled last glyph, which Textract read
  as 2,425 and the old release as 2,426. The owner read the crop as 2,425 on December 11, 2026:
  "it's 2,425". The same day he looked at the four labeled pages, with the 12 labeled rows boxed,
  and at S7-F's 25 reading sheets of `datadesk readings`, sent to him as images, and said: "the
  pages and sheets match". The labeled file ties 240 cells of eight pages to their labels and
  captions. The crops and the four labeled pages are in `.cache/` and not in git.
- **The plan of the 76 tables** (December 11, 2026, S7-I). `check_all` reads the index, so an
  edition that it holds and no parse gave stops alone with `not_parsed`, and the plan lists it
  as left out. A note of `qcmr_positions` in `catalog.toml` says why FY2008 Q2 is withheld, and
  `render_plan` prints each dataset's notes. At S7-I the plan of the 76 tables released 75
  editions in 45,796 rows, with 12 blank rows of FY2010 and no row of a null reading, since all
  40 were in the withheld FY2008 Q2, and its data files are pinned in
  `tests/test_positions_release_plan.py`. The 20 editions of FY2022 to FY2026 give the
  same rows in it as in the plan of the 20. Dry run of `datadesk release 2026.12.11` on top of
  `2026.12.02`: 34,092 rows added, none removed, and no value, key or entity changed, diff sha
  `f051dbfb`. Counted as design section 12 counts: `core/checks/run.py` 202 (estimate 150, from
  172) and `shell/report.py` 218 (140, from 217).
- **The owner read step 7's calls** (December 11, 2026, S7-I). He was sent one document of the
  58 calls of pull requests 82, 83 and 85 to 91 that he may overturn: 15 that change what the
  release holds, in 11 items with an example each, among them the scanned labels as Textract read
  them, City Representative's 12 prior-year zeros in FY2009, the 456 `acknowledged` cells and the
  48 cells of decision 32; 3 already settled or moot; and 40 that change no release file. Asked
  "Which of these do you overturn, if any?", he answered: "None". All 58 stand as built.
- **Release `2026.12.11`** (December 11, 2026, S7-I). Asked "Should I publish release 2026.12.11
  with diff sha f051dbfb to the release bucket and move the pointer to it now, or hold it?", the
  owner answered "Yes". `datadesk release 2026.12.11 --publish --accept-diff f051dbfb…` ran at
  `dafef61` on top of `2026.12.02` and printed "released 2026.12.11: the pointer names it". Read
  back: the release bucket holds five files under `releases/2026.12.11/`, `manifest.json`
  `9c402b1e`, `SHA256SUMS` `dfaf8328` and the three data files whose shas
  `PINNED_76_DATA_FILES` pins, and `SHA256SUMS` agrees with their bytes. The archive bucket holds
  the same five under `releases/2026.12.11/staged/`. `releases/latest.json` names `2026.12.11`
  and manifest `9c402b1e`, and the five files of `2026.12.02` stay. The release holds 75 editions
  in 45,796 rows and withholds FY2008 Q2. It is the first to publish decision 27: its 1,174
  variance rows of FY2022 to FY2026 are dated by the quarter, where `2026.12.02` dated them by
  the fiscal year.
- **The owner's readings of FY2008 Q2** (December 11, 2026, decision 36). The pull request of
  `docs/plans/fy2008-q2-readings.md` adds `CorrectedReading`, read from `[[correction]]`, and
  gives City Planning Commission's adopted 63, the Mayor's Office's actual 67 and Human
  Services' actual General Fund 1,766 the owner's readings 53, 57 and 1,756. `datadesk check`
  passes all 76 gates, and FY2008 Q2 gives "results 278, failures 1, covered 1". The plan of the
  76 tables releases 76 editions in 46,396 rows, pinned in `PINNED_76_DATA_FILES`. Less FY2008
  Q2's 600 rows it gives the three files of release `2026.12.11`, whose shas
  `RELEASE_2026_12_11` keeps. Dry run of `datadesk release 2026.12.12` on top of `2026.12.11`:
  600 rows added, none removed, and no value, key or entity changed, diff sha `2bda5bf3`.
  Release `2026.12.12` publishes it (next note). Counted as design section 12 counts: `lex.py` 261 (estimate 265, from 251), `records.py`
  208 (210, from 140), `core/checks/run.py` 233 (150, from 202), `core/release/plan.py` 305 (210,
  from 299), `shell/loaders/records.py` 227 (97, from 197), `shell/report.py` 227 (140, from
  218) and `core/records.py` 192 (273, from 183). The kit size report prints 2,788 lines, from
  2,707, against its budget of 3,800.
- **Release `2026.12.12`** (December 12, 2026, pull request 93). `datadesk readings` drew FY2008
  Q2's sheet of 113 crops: 110 of the readings whose sheet the owner saw on December 11, then the
  three corrections. He was sent the three corrections alone, the same at four times the size,
  and the sheet in four parts. He asked "Do those corrections make the values add up now?" and
  was told, from a run of the checks at `eae6b45`, that each correction closes every sum that
  runs on it (49 + 4 = 53, 1,756 + 41 = 1,797, 54 + 3 = 57 and 67 - 57 = 10), that each sum
  misses by 10 as the scan reads the cell, and that the TOTAL ALL FUNDS sums of the three columns
  hold null readings and do not run. Asked "Should I publish release 2026.12.12 with diff
  2bda5bf3 now, or hold it? If any crop reads differently to you, tell me which one.", he
  answered "Yes" and named no crop. `datadesk release 2026.12.12 --publish --accept-diff
  2bda5bf3…` ran at `eae6b45` on top of `2026.12.11` and printed "released 2026.12.12: the
  pointer names it". Read back: the release bucket holds five files under
  `releases/2026.12.12/`, `manifest.json` `852d4813`, `SHA256SUMS` `68298eef` and the three data
  files whose shas `PINNED_76_DATA_FILES` pins, and `SHA256SUMS` agrees with their bytes. The
  archive bucket holds the same bytes under `releases/2026.12.12/staged/`. `releases/latest.json`
  names `2026.12.12` and manifest `852d4813`, and the five files of `2026.12.02` and of
  `2026.12.11` stay. The manifest's sha is not the dry run's `6f593c6a`, since the manifest holds
  its `created_at`. The release holds all 76 editions in 46,396 rows and withholds no edition.
- **The Budget in Brief source** (December 12, 2026, BH-B of
  `docs/plans/bib-obligation-history.md`). The catalog's second source, `bib`, reads the
  "Budget in Brief" category of the QCMR's feed. `bib_title` reads a title as
  `bib:<YYYY>-06-30:<stage>`, and `bib_period` reads the fiscal year that page 1 prints. The
  five scans of FY2011 to FY2015 have `[[word_source]]` records in `data/records/bib/`. A test
  that counts across every series chooses its series: `test_gather.py` counts records files by
  series, and `tests/test_archive_inventory.py` and the QCMR's held fetch test count the QCMR's
  alone. The owner's go of December 12, 2026 saved the 19 adopted books through Chrome into
  `phillyledger-held/bib-city`, and `datadesk fetch bib --saved` archived them the same day: 19
  index lines, the 16 proposed links rejected as `http_404`.
  `test_the_saved_folder_gives_the_19_adopted_books_once` runs only when
  `DATADESK_HELD_BIB_PDFS` names a saved folder of the books. Counted as design section 12
  counts, `core/fetch.py` holds 229 lines (estimate 230, from 187) and
  `core/listings/titles.py` 51 (190, from 31).
- **The obligation history's parser on the 14 text books** (December 13, 2026, BH-C of
  `docs/plans/bib-obligation-history.md`). `bib_history.parse` reads FY2009, FY2010 and FY2016
  to FY2027 into one table each, keyed by registry ids: `classes.toml` holds the eight classes,
  `departments.toml` the 28 blocks and the two departments that Table P-1 never prints, and
  `aliases/bib_history.toml` 44 aliases. `resolve` and its types landed, and
  `link_departments` moved to `core/tables/common.py`. `blank_cells` and `to_release_rows` pass
  over a heading row. The scans, the checks and the `TABLES` entry wait for BH-D and BH-E.
  The parse corrected the dossier `BIB.md` on the history's pages, its size, its banners,
  BIB-Q20 and BIB-Q52, and settled its question on the column captions, each marked BH-C.
  Counted as design section 12 counts: `bib_history.py` 173 lines (estimate 100),
  `bib_common.py` 38 (60),
  `common.py` 59 (new, counted), `registry/resolve.py` 67 (190, from 22) and
  `registry/model.py` 75 (120, from 60). `bib_history.py` runs 73 past its estimate: its three
  eras, `measures` and the grammar built from the registry's class spellings take about 100.
- **The obligation history's checks and its dataset** (December 13, 2026, BH-D of
  `docs/plans/bib-obligation-history.md`). `bib_history.checks_for` declares
  `sections_add_up` over every column and a row difference for each change, each change's
  neighbours taken from the caption order. `TABLES` and the catalog gain `bib_history` and the
  dataset `bib_obligation_history`, with the ten seams' prior-year cells withheld. A blank
  cell's note names its row where its page prints the label on more than one row. The 14 text
  books pass their gates: three records files hold the eight blank cells' notes, and two
  acknowledgment files the 14 failures of FY2009 and FY2010. Every cell of the old release's
  obligation history in the 14 books is the parse's, and the FY2026 and FY2027 prior budgets
  differ from the earlier books in 69 named rows (`docs/evidence/resolved/bib_history.tsv`).
  The five scans wait for BH-E and stop `datadesk check` until then. Counted as design section
  12 counts: `bib_history.py` 192 lines (estimate 100), `core/records.py` 208 (273),
  `core/tables/catalog.py` 43 (90) and `shell/loaders/records.py` 235 (counted).
  `bib_history.py` runs 92 past its estimate, 19 of them `checks_for`.
- **The obligation history's five scans** (December 13, 2026, BH-E of
  `docs/plans/bib-obligation-history.md`). FY2011 to FY2015 parse from their archived OCR
  envelopes once a page number between dashes and an OCR mark for the title's dash stay out of
  the body (BIB-Q63, Q64). Each of the 351 headings, read on 200 dpi pages, is filed in the
  labeled file, and the names and aliases that only the Budget in Brief prints hold over the
  books that print them. Sixteen readings and the owner's one correction (BIB-Q66, decision 41)
  cover the cells under the floor, nine notes the blank cells of fact 13, and one acknowledgment
  the three failures of FY2012's grand total (BIB-Q65). Every cell is the old release's or one
  of 16 H14 lines of the resolved file, and two records withhold Parks and Recreation's FY2009
  and FY2010 cells (BIB-Q67). `datadesk check` passes the gates of the 19 books and the 76
  editions of Table P-1. Counted as design section 12 counts: `bib_history.py` 195 lines
  (estimate 100) and `bib_common.py` 38 (60). `bib_history.py` runs 95 past its estimate, 3 more
  than BH-D, for the rule of the body's start.
- **The obligation history's release, as tests** (December 14, 2026, BH-F of
  `docs/plans/bib-obligation-history.md`). `docs/evidence/labeled/bib_history.tsv` holds 517
  cells read at 200 dpi: three blocks on the first and the last table page of FY2009, FY2013,
  FY2026 and FY2027, and each last page's grand total. `test_each_labeled_cell_is_the_parsed_cell`
  in `tests/test_bib_history_names.py` holds each one to the parsed cell, withheld cells
  included. `tests/test_bib_history_release_plan.py` plans the release on top of the 76 editions
  of Table P-1 and pins 26,852 rows of `bib_obligation_history`, the shas of its three files and
  Table P-1's files unchanged. `docs/evidence/crops/bib_history.tsv` names for the owner the 17
  pages of the 17 blank-cell notes and the five acknowledgments. No module changed.
- **Release `2026.12.14`** (December 14, 2026, pull request 101). The owner was sent the five
  reading sheets of the scans (16 readings and his correction) and the 17 pages of the blank
  cells and the acknowledged totals, marked. He was shown, with one example from a page each,
  two calls: the 178 withheld cells of the 12 records, 82 of them actuals and estimates no other
  book prints, and the totals that publish as printed with one of five acknowledgments. Then the
  calls the pages settle, the ten filings of December 14 among them, and the dry run: release
  `2026.12.14` on top of `2026.12.12`, 26,852 rows added and none removed or changed, diff
  `a6f11103`. Asked "Accept the calls as recommended and publish release 2026.12.14?", whose first
  choice was "Accept and publish", he answered "Follow your recommendation." The records keep
  the builds' names as readers. `datadesk release 2026.12.14 --publish --accept-diff a6f11103…`
  ran at `bd7ac71` and printed "released 2026.12.14: the pointer names it". Read back: the
  release bucket holds eight files under `releases/2026.12.14/`, `manifest.json` `41da2553`,
  `SHA256SUMS` `f5fc8f4f` and the six data files whose shas the release plan tests pin, and
  `SHA256SUMS` agrees with their bytes. The archive bucket holds the same bytes under
  `releases/2026.12.14/staged/`. `releases/latest.json` names `2026.12.14` and manifest
  `41da2553`, and the five files of `2026.12.02`, `2026.12.11` and `2026.12.12` stay. A plan on
  top of `2026.12.12` at the manifest's `created_at` gives the same manifest, so it differs from
  the dry run's `c02a1814` by `created_at` alone. The release holds `bib_obligation_history`'s
  19 editions in 26,852 rows and `qcmr_positions`' 76 in 46,396.
- **The 40 blank cells of FY2008 Q2** (December 15, 2026, decision 42, `FY08Q2-A` of
  `docs/plans/fy2008-q2-blank-cells.md`). Each of the 40 null readings of FY2008 Q2 takes a
  value: 33 readings with the scan's words and seven corrections in the owner's name. No
  records file holds a null reading now. A corrected cell may be a part of a failing `BLOCK`
  total that an acknowledgment covers (design section 16.4, clause 4), and FY2008 Q2's
  acknowledgment covers the four failures of TOTAL ALL FUNDS. `datadesk check` passes all 95
  gates, and FY2008 Q2 gives "gate passed: results 279, failures 4, covered 4". The plan of the
  76 tables releases 76 editions in 46,396 rows, and `PINNED_76_DATA_FILES` pins its three data
  files at `62d89b82...`, `b1007c77...` and `dde879ce...`. Counted as design section 12 counts,
  `core/checks/run.py` holds 235 lines against its estimate of 150, from 233.
- **Release `2026.12.15`** (December 15, 2026, pull request 103). The owner was sent the reading
  sheet of FY2008 Q2 that `datadesk readings` drew from a clean tree at `8999fad` (113 crops,
  the seven new corrections 104 to 110), the seven in large print, and the row TOTAL ALL FUNDS
  of page 40, whose printed 29,346 and 27,592 miss the sums 29,355 and 27,596. He was shown the
  plan's calls, each with one example from the page, and the dry run: release `2026.12.15` on
  top of `2026.12.14`, 40 values changed and nothing else, diff `0509bdb4`, and 424 more rows
  that change only their proof marks. Asked "Read the seven as shown, accept the calls, and
  publish release 2026.12.15?", with the choices "Yes, publish" and "Not yet", he answered "Yes,
  publish". One sentence he was shown was false: it said the blank-row note falls from 52 to
  12. That note counts 12 in both releases; the note of the 40 rows with no value goes, and the
  corrected-rows note counts 10 for 3. `datadesk release 2026.12.15 --publish --accept-diff
  0509bdb4…` ran at `8999fad` and printed "released 2026.12.15: the pointer names it". Read
  back: the release bucket holds eight files under `releases/2026.12.15/`, `manifest.json`
  `faf7f7fa`, `SHA256SUMS` `a4d03179` and the six data files at the dry run's shas, and
  `SHA256SUMS` agrees with their bytes. The archive bucket holds the same bytes under
  `releases/2026.12.15/staged/`. `releases/latest.json` names `2026.12.15` and manifest
  `faf7f7fa`, and the files of `2026.12.02`, `2026.12.11`, `2026.12.12` and `2026.12.14` stay.
  A plan on top of `2026.12.14` at the manifest's `created_at` gives the same eight files and
  pointer, byte for byte, so the manifest differs from the dry run's `58691844` by `created_at`
  alone. The release holds `qcmr_positions`' 76 editions in 46,396 rows and
  `bib_obligation_history`'s 19 in 26,852, its three files the bytes of `2026.12.14`.
- **Release `2026.12.21`** (December 21, 2026), the first that holds the cash tables, Table O-2
  and Table O-3. Asked "Should I publish release 2026.12.21 as built to the release bucket, and
  start the build that adds the 43 signed cells with a yes to all three questions?", the owner
  answered "Yes" (decision 49). `datadesk release 2026.12.21 --publish --accept-diff ed96fe42…`
  ran at `6cfc661` on top of `2026.12.15` and printed 259,791 rows added and none removed or
  changed, then "released 2026.12.21: the pointer names it". It took 409 seconds and 5.8 GB of
  memory. Read back: the release bucket holds 17 files under `releases/2026.12.21/`,
  `manifest.json` `5e4d16a2`, `SHA256SUMS` `44536aad` and three files for each of five datasets,
  and `SHA256SUMS` agrees with their bytes. The archive bucket holds the same bytes under
  `releases/2026.12.21/staged/`. `releases/latest.json` names `2026.12.21` and manifest
  `5e4d16a2`, and the five earlier releases stay. The release holds `qcmr_positions`' 76 editions
  in 46,396 rows, `bib_obligation_history`'s 19 in 26,852, `qcmr_cash`'s 74 in 48,133,
  `qcmr_obligations`' 74 in 58,164 and `qcmr_personal_services`' 75 in 153,494. It leaves out the
  five FY2008 gates of decision 48, and it counts 12 null readings in Table O-2 and 80 in Table
  O-3. The owner's 43 signed cells are among those, and release `2026.12.22` fills them.
- **Release `2026.12.22`** (December 21, 2026), the first that holds the owner's 43 signed cells of
  Tables O-2 and O-3. After Astra's review of the 43 he was asked "Do you want me to publish
  release `2026.12.22` with the 43 values, or not yet?" and answered "Yes". `datadesk release
  2026.12.22 --publish --accept-diff 5eb5bbac…` ran at `69ad904` on top of `2026.12.21` and
  printed 43 values changed and nothing added or removed, then "released 2026.12.22: the pointer
  names it". It took 548 seconds. Read back: the release bucket holds 17 files under
  `releases/2026.12.22/`, `manifest.json` `a38a085d`, `SHA256SUMS` `89d6d4d5` and three files for
  each of five datasets, and `SHA256SUMS` agrees with their bytes. The archive bucket holds the
  same bytes under `releases/2026.12.22/staged/`. `releases/latest.json` names `2026.12.22` and
  manifest `a38a085d`, and the six earlier releases stay. The nine files of P-1, cash and the
  Budget in Brief are the bytes of `2026.12.21`. The 43 values that differ are the 43 he signed. On
  774 other rows of O-2 and O-3 the proof, the check ids or the acknowledgment ids changed and
  the value did not, since a sum that lacked one of the 43 now runs. The release still leaves out
  the five FY2008 gates of decision 48, and it counts 2 null readings in Table O-2 and 47 in O-3.
- **Release `2026.12.23`** (December 22, 2026), the first that holds the cash tables of FY2008 Q1
  and Q2. The owner got the 167 signed cells as crops cut from the two sheets that `datadesk
  readings` drew. Asked "Have you checked the 167 cells, and may I publish release `2026.12.23`
  with that diff sha?", he answered "Checked, publish". `datadesk release 2026.12.23 --publish
  --accept-diff dca25d00…` ran at `61889334` on top of `2026.12.22` and printed 1,366 rows added,
  none removed and two values changed, then "released 2026.12.23: the pointer names it". It took
  434 seconds. Read back: the release bucket holds 17 files under `releases/2026.12.23/`,
  `manifest.json` `ddc0d983`, `SHA256SUMS` `f275b0ea` and three files for each of five datasets,
  and `SHA256SUMS` agrees with their bytes. The archive bucket holds the same bytes under
  `releases/2026.12.23/staged/`. `releases/latest.json` names `2026.12.23` and manifest
  `ddc0d983`, and the seven earlier releases stay. The nine files of P-1, Table O-2 and the Budget
  in Brief are the bytes of `2026.12.22`. `qcmr_cash` holds 76 editions in 49,499 rows, 683 of
  them in each new edition. 166 of the 167 signed cells are published as signed, with the scan's
  text beside each. The other is P09, whose table was held. The two changed values are P42,
  20,477,836, and P44, 110,066, in Table O-3. The release leaves out three gates: Table O-2 of
  FY2008 Q1 and Q2, and Table O-3 of FY2008 Q2.
- **Release `2026.12.24`** (December 22, 2026), the first that holds readings no sum can test. The
  owner got the three cells as crops, each in its printed row and enlarged beside clear digits of
  its page, with what each reader said. Asked "May I publish release `2026.12.24` to the release
  bucket, with 5.8, 17.6 and 27.6 each marked `untested`", he answered "Yea". `datadesk release
  2026.12.24 --publish --accept-diff 843f7a59…` ran at `d63181e` on top of `2026.12.23` and printed
  three values changed and nothing added or removed, then "released 2026.12.24: the pointer names
  it". It took 520 seconds. Read back: the release bucket holds 17 files under
  `releases/2026.12.24/`, `manifest.json` `3937dcf1`, `SHA256SUMS` `58720fcf` and three files for
  each of five datasets, and `SHA256SUMS` agrees with their bytes. The archive bucket holds the same
  bytes under `releases/2026.12.24/staged/`. `releases/latest.json` names `2026.12.24` and manifest
  `3937dcf1`, and the eight earlier releases stay. The 12 files of P-1, Tables O-2 and O-3 and the
  Budget in Brief are the bytes of `2026.12.23`. `qcmr_cash` holds 49,499 rows, as before, three of
  them `untested` with the proof `unchecked` and the scan's text beside each. The release leaves out
  the three gates that `2026.12.23` left out.
- **The archive bucket from a worktree** (November 24, 2026, step 3, S3-E). The archive bucket
  on R2 holds the 76 QCMR reports from FY2008 Q1 to FY2026 Q4, each under
  `pdf/<sha[:2]>/<sha>.pdf`, and `index.jsonl` lists them. S7-A's run added the 56 before
  FY2022 on December 5, 2026. BH-B's run added the 19 adopted Budget in Brief books, FY2009 to
  FY2027, on December 12, 2026. The 52 Textract envelopes of the 26 scans' P-1 pages were
  archived under `ocr/` on December 10, 2026, and no run pays for them again. git ignores
  `.env`, so a worktree has
  none, and a command that needs the bucket runs as
  `uv run --env-file /Users/nhand/DataProjects/phillyledger/.env ...` from the worktree's root.
  The `aws` CLI reads the bucket with the keys passed through the environment, as "Setting up
  R2" in `docs/plans/step-03.md` shows, and never through a profile (hard rule 8).
- **`shell/cli.py` runs past its estimate** (November 26, 2026, S4-E). Counted as design section
  12 counts, `shell/cli.py` holds 309 lines against an estimate of 246. It held 197 at the head
  of S4-D, and `crops_command` with the `crops` command added 112. `shell/report.py` holds 97
  lines against 140, all of them the crop work of step 4.
- **Registry and row schema modules against their estimates** (November 28, 2026, S5-D).
  Counted as design section 12 counts: `core/registry/load.py` 147 lines (estimate 110),
  `core/registry/model.py` 60 (120), `core/registry/resolve.py` 22 for `labels_for` alone (190)
  and `core/rowschemas.py` 176 (200). `load.py` runs 37 lines past its estimate, since it also
  holds the TOML record readers that `rowschemas` shares. The four hold 405 lines against the
  plan's 620.
- **The parse modules against their estimates** (November 28, 2026, S5-E). Counted as design
  section 12 counts: `core/context.py` 56 lines (estimate 80), `core/records.py` 53 for the
  notes, `TablePages`, `declared_run` and `illegible_pages` (370 for the whole module), and
  `core/tables/qcmr_positions.py` 82 (90), before `measures` (S5-F) and `checks_for` (step 6).
- **The vocabulary modules against their estimates** (November 28, 2026, S5-F). Counted as
  design section 12 counts: `core/vocab.py` 112 lines (estimate 120), `core/measures.py` 173
  (230), `core/periods.py` 40 (200) and `core/tables/catalog.py` 30 (90).
  `core/tables/qcmr_positions.py` holds 102 with `measures`, 12 past its estimate of 90, and
  `checks_for` joins it at step 6. The sketch of design section 5.1, with `checks_for`, counts
  106.
- **The check DSL and the positions checks against their estimates** (November 29, 2026,
  S6-A). Counted as design section 12 counts: `checks/dsl.py` 133 lines (estimate 280) and
  `core/tables/catalog.py` 34 (90). `core/tables/qcmr_positions.py` holds 144, 54 past its
  estimate of 90. `checks_for` is 30 of them, where the sketch of design section 5.1 has 16,
  because ruff's formatter splits each `add` call. Its imports and the two column lists add 12.
- **The check engine and coverage against their estimates** (November 29, 2026, S6-B).
  Counted as design section 12 counts: `checks/engine.py` 373 lines (estimate 270) and
  `checks/coverage.py` 86 (90). `engine.py` runs 103 lines past its estimate. Its imports take
  51 lines, one name to a line as ruff's formatter puts them. The 29 names it takes from
  `checks/dsl.py` take 31, and the 10 it takes from `decimal` take 12. The seven types of
  section 2.1 take 47, its private types 18, its one constant 1, and its functions 256. The kit
  size report prints 2,255 lines.
- **The snapshot, the parse job, `check_all` and provenance against their estimates** (November
  30, 2026, S6-D). Counted as design section 12 counts: `core/context.py` 103 lines (estimate
  80), `core/parse_plan.py` 59 before `ParsePlan`, `plan_parse` and `plan_ocr` (215 for the
  whole module), `core/checks/run.py` 74 (150), `core/release/provenance.py` 81 (90),
  `shell/gather.py` 96 (110) and `core/catalog.py` 107 (160 with `DatasetSpec`).
  `core/context.py` held 56 at the head of S5-E, and runs 23 lines past its estimate with
  `RepoSnapshot`, `ParsedDocument` and the check that a cut holds no word of another file.
  `shell/cli.py` holds 311 against 246, 2 more than at S4-E, for the import of the moved type
  and of `Refused`.
- **Release rows, proof, vintage and the datasets against their estimates** (November 30, 2026,
  S6-E). Counted as design section 12 counts: `core/release/rows.py` 245 lines (estimate 180),
  `core/release/proof.py` 64 (110), `core/vintage.py` 42 (100), `core/catalog.py` 179 (160) and
  `core/checks/run.py` 117 (150). `rows.py` runs 65 lines past its estimate. `ReleaseRow`
  declares 39 fields, one to a line, `to_release_rows` passes 39 by name, one to a line as ruff's
  formatter puts them, the imports take 37, and the decimal context of `_scaled` sets its eight
  fields one to a line. `catalog.py` runs 19 past with `DatasetSpec`, `Withheld` and their
  loader.
- **The encoders and the manifest against their estimates** (November 30, 2026, S6-F. Updated the
  same day, the S6-F fix round). Counted as design section 12 counts: `core/release/encode.py` 293
  lines (estimate 130) and `phillyledger/manifest.py` 279 (240). `encode.py` runs 163 lines past
  its estimate, which was for `encode_parquet` and `encode_csv` alone. It also holds the two
  decoders, `encode_checks` and `release_vocabulary`. Its imports take 51 lines, one name to a line
  as ruff's formatter puts them, and its table of the 39 fields of `ReleaseRow`, with the names and
  the schema built from it, takes 43. The fix round added 57: the packers that build each Parquet
  column from bytes, so no Python code reads the environment, and the CSV reader of its own. `manifest.py` runs 39 past with the reader's own `Sha256` and `ReleaseId` and the strict
  reader of each object of `parse_manifest`. `core/release/rows.py` holds 248 with
  `DERIVED_DEFINITION`.
- **The release diff and plan against their estimates** (December 1, 2026, S6-H). Counted as
  design section 12 counts: `core/release/diff.py` 105 lines (estimate 150) and
  `core/release/plan.py` 275 (210). `plan.py` runs 65 lines past its estimate. Its imports take
  43, one name to a line as ruff's formatter puts them, 14 of them from `phillyledger.manifest`.
  Its ten types and the pointer's union take 57, its constants 4 and its functions 171.
- **The executor, the commands and the canary against their estimates** (December 1, 2026,
  S6-I. Updated December 2, 2026, the step 6 cleanup). Counted as design section 12 counts:
  `core/parse_plan.py` 85 lines (estimate 215), `shell/run_parse.py` 50 (90), `shell/run_release.py` 119 (75), `shell/ports.py` 59 (80),
  `shell/settings.py` 37 (50), `shell/adapters/s3.py` 78 (140), `shell/report.py` 174 (140) and
  `shell/cli.py` 437 (246). `run_release.py` runs 44 lines past its estimate, and its imports take
  36 of its lines, one name to a line as ruff's formatter puts them. `report.py` runs 34 past with
  `render_gates` and `render_plan`. `cli.py` held 311 at the head of S6-H, and `check`,
  `release`, their plain functions and their imports add 126. Each command repeats the settings
  load and the three `except` clauses that print through `hide_keys`. The cleanup's read-back of
  each published file brings `shell/run_release.py` to 121 lines, and `parse_failed` and the
  check of a parse's version bring `core/checks/run.py` to 124 (150).
- **Kit modules against their estimates** (November 23, 2026, step 2. Updated November 25,
  2026, standards sweep B, and November 27, 2026, S5-B and S5-C). The kit size report counts lines that
  are not blank, a comment or a docstring, as design section 12 counts. At the head of sweep B,
  `uv run python packages/checkedtables/tests/test_library_shape.py` prints
  `checkedtables: 753 lines (budget 3,800), 0 public names (budget 140)`. At the head of sweep A
  it printed 735. Against design section 12.1: `refs` 74 (estimate 60), `kinds` 21 (40),
  `words` 67 (90), `labels` 9 (30), `text` 52 (150), `lines` 52 (120), `cells` 50 (90), `lex`
  181 (230), `records` 119 (140) and `testing` 51 (90). `columns` holds 19 lines for two of its
  ten names (330). `table` holds 58 lines (190) for two of the eight names its row lists,
  `RowKey` and `Finding`, and for `Severity`, which the row does not list. `refs` runs 14 lines
  past its estimate. It writes four comparison methods for `WordRef`, and sweep B added `Sha256`
  with its check. Every other module is under its estimate. At the head of S5-B the report
  prints 1,213 lines: `lines` 90 (120), `pages` 61 (130), `columns` 240 (330), `pipeline` 123
  (130), `lex` 176 (230), which gave its raised-digit test to `lines`, and `rows` 13 for
  `RawRow` alone (290). At the head of S5-C it prints 1,663 lines: `table` 144 (190), `rows`
  199 (290), `assemble` 150 (140), `kinds` 31 (40), and `columns` 267, which keeps the caption
  each column prints. `assemble` runs 10 lines past its estimate, most of them the
  formatter's one line for each argument of `Row`.
- **The row grammar is built** (December 12, 2026, BH-A). `checkedtables.grammar` holds
  `Values`, `Style`, `AllSlots`, `RowRule`, `Unique`, `Occurrences`, `RowGrammar` and
  `read_grammar`, built ahead of step 8 for the Budget in Brief obligation history
  (`docs/plans/bib-obligation-history.md`). Design section 3.1.1 holds the rules the build
  settled, and `docs/deviations/step-11.md` says why. Counted as design section 12 counts,
  `grammar.py` holds 221 lines against its estimate of 260. The kit size report prints 3,009
  lines, from 2,788, against its budget of 3,800.
- **S8-A: checks and records take several tables of one file** (December 15, 2026,
  `step-08/a-checks`). Every record but a word source names its table, and a gate counts the
  records of its dataset's tables alone. `docs/deviations/step-08.md` lists each change. Counted
  as design section 12 counts, seven modules run past their estimates: `checks/engine.py` 404
  lines (estimate 270, from 374), `checks/coverage.py` 106 (90, from 86), `assemble.py` 175
  (140, from 169), `pipeline.py` 134 (130, from 123), the kit's `records.py` 215 (210, from 209),
  `core/checks/run.py` 261 (150, from 235) and `shell/loaders/records.py` 255 (97, from 235).
  The kit size report prints 3,127 lines, from 3,013, against its budget of 3,800.
- **S8-B: Table O-2 of the 50 text editions** (December 15, 2026, `step-08/b-obligations`).
  The dataset `qcmr_obligations` parses FY2014 Q3 to FY2026 Q4 with no finding, and every gate
  passes with the six acknowledgments of fact 15. The 26 scans are `not_parsed`, so each is
  withheld by name until S8-G reads their pages. Twelve cells of FY2016 Q1 to Q3 print blank
  and have `blank_cell` notes. The canary serves P-1's pages alone until S8-J gives it O-2's.
  `docs/deviations/step-08.md` lists each change. Counted as design section 12 counts,
  `qcmr_obligations.py` holds 145 lines against its estimate of 120, most of them the nine
  column captions and their meanings; `qcmr_common.py` 40 (60), `tables/catalog.py` 52 (90).
  Two modules run past theirs: the kit's `columns.py` 340 (330, from 327) and
  `shell/loaders/registry.py` 140 (135, from 135). The kit size report prints 3,140 lines, from
  3,127, against its budget of 3,800.
- **S8-C: Table O-3 of the 50 text editions** (December 15, 2026,
  `step-08/c-personal-services`). The dataset `qcmr_personal_services` parses FY2014 Q3 to
  FY2026 Q4 with no finding, and every gate passes with the 44 acknowledgments of fact 21: 14
  citywide sums and 30 printed differences. `parent_is_sub_blocks` warns in 30 of 3,369 sums and
  stops nothing. The 26 scans are `not_parsed` until S8-H. Nine editions have O-3 fixtures, 92
  pages; `test_each_held_report_gives_table_o3` reads the other 41 from the held reports. The
  canary serves no O-3 page until S8-J. `RowMeasure` refuses another column's spec, and the
  catalog rules date each column an override derives (follow-ups 4 and 5 of pull request 105).
  `docs/deviations/step-08.md` lists each change. Counted as design section 12 counts,
  `qcmr_personal_services.py` holds 308 lines against its estimate of 170: the captions, forms
  and meanings of its eleven columns take 57, the typed reader of notes that replaces
  `citywide_end` and `drop_footnotes` 68, `block_schema` 26 and the check of the printed years
  26. `qcmr_common.py` holds 44 (60), `tables/catalog.py` 66 (90) and `measures.py` 205 (230).
  No kit module changes.
- **S8-D: the cash pages of the 50 text editions** (December 16, 2026, `step-08/d-cash`). The
  dataset `qcmr_cash` parses its four tables, `qcmr_cash_revenue`, `qcmr_cash_expense`,
  `qcmr_cash_lifecycle` and `qcmr_cash_balances`, from FY2014 Q3 to FY2026 Q4. One finding remains,
  a WARN: FY2025 Q3's backtick beside Sales Tax is a stray mark. Every gate passes with the 33
  acknowledgments of fact 8. Every printed cutoff is its quarter's end, and a cutoff that is not
  stops its edition unless a CUTOFF note of each table explains it. Page 2 is found by its rows. The
  26 scans are `not_parsed` until S8-G, and the canary serves no cash page until S8-J. The build
  also takes follow-ups 1 to 3 of pull request 105, F076, F081, F082 and 93-11. In the kit a
  children sum leaves out a sparse blank and a lane of marks alone holds no cell, and the rows
  loader lets a row with a parent match where it prints unless it is a breakdown.
  `docs/deviations/step-08.md` lists each change. Counted as design section 12 counts,
  `qcmr_cash.py` holds 465 lines against its estimate of 225: the columns and eras of four tables take about 90, the measures 70, page 2, the cutoff and the heading checks
  90, the four parsers 95 and the checks 105. `tables/catalog.py` holds 103 (90). Modules past their
  estimates: the kit's `columns.py` 357 (330, from 351), `checks/engine.py` 408 (270, from 404),
  `pipeline.py` 141 (130, from 134) and `records.py` 219 (210, from 215); `core/checks/run.py` 290
  (150, from 261), `core/release/plan.py` 316 (210, from 306) and `shell/loaders/records.py` 266
  (97, from 255). The kit size report prints 3,172 lines, from 3,140, against its budget of 3,800.
  The whole suite runs 401 seconds on this machine at the head, from 394 at `3a2ce98`, whose CI took
  6.6 and 8.7 minutes, so the job stays whole (risk 9).
- **S8-E: checks across editions, and `suggest`** (December 16, 2026, `step-08/e-series`).
  `same_subject_agrees` compares each later edition's actual or adopted or proposed budget with the
  earliest edition that prints the same table, row and subject, at WARN, and `datadesk check` prints
  each dataset's counts and each difference after the gates. On the 20 P-1 editions of FY2022 to
  FY2026 it finds the 16 known differences among 5,949 cells. Over every archived edition it
  compares 24,129 cells of P-1 (332 differ), 6,548 of O-2 (228), 30,717 of O-3 (267), 10,087 of the
  cash pages (508) and 553 of the Budget in Brief (6). No comparison reaches a gate or a release
  file. `closing_is_general` checks page 1's closing against page 2's General at WARN and passes in
  all 600 months of the 50 text editions. Its passes add its id to the proofs of 1,200 cash cells,
  so the three cash files change, and every other data file keeps its sha in a dry run of release
  `2026.12.17`. `suggest_checks` finds 17 checks on the cash tables, each failing only where a
  declared check finds a page fault, and no `datadesk` module imports it.
  `docs/deviations/step-08.md` lists each change. Counted as design section 12 counts,
  `checkedtables/suggest.py` holds 129 lines against its estimate of 210 and `core/checks/series.py`
  103 (200). Modules past their estimates: the kit's `checks/engine.py` 427 (270, from 408),
  `core/checks/run.py` 297 (150, from 290), `shell/report.py` 253 (140, from 227), `shell/cli.py`
  628 (246, from 620), `qcmr_cash.py` 481 (225, from 465) and `tables/catalog.py` 109 (90, from
  103). The kit size report prints 3,336 lines, from 3,172, against its budget of 3,800. The whole
  suite ran 429 seconds at the head, from 401 at `8febcab`, on a machine that other work loaded, so
  the job stays whole (risk 9).
- **S8-F: the cash and O-2 pages of the 26 scans wait for Textract** (December 17, 2026,
  `step-08/f-ocr`). Each scan's record file declares Table O-2 and its four cash tables, 104 pages
  in all, the pages of the plan's list. The build drew each page as `run_ocr` will and read its
  title and its turn by eye. The O-2 pages of FY2011 to FY2013 Q4 and every page of FY2008 Q1 and
  Q2 stand upright, and the rest lie on their side. No page has a glyph. `datadesk ocr` lists
  exactly the 104, so the 52 paid responses of Table P-1 and the 39 of the Budget in Brief are not
  planned again. P-1 still parses in the 26 from its own two pages, while O-2 and cash wait with
  `ocr_missing` on their own gates. The paid run, `datadesk ocr --spend`, waits for the owner's go
  (hard rule 8). `extract_words` tries each read of the archive three times (73-10), and `fixture`
  and `crops` print an `IntegrityError` as one line (73-14). The contract test reads P-1's first
  page alone. `docs/deviations/step-08.md` lists each change.
- **S8-G: the scans' cash pages and Table O-2 parse, bind and carry their readings**
  (December 17 and 18, 2026, `step-08/g-scans`). The 104 word fixtures are in. Every cash table of
  the 26 scans parses with the era its captions print, the legacy eras through FY2010 Q4, and all
  26 scans' Table O-2 parse with the form their captions print, FY2013 Q2 by the second lane rule
  of a skewed page. A word that ends past its lane by no more than one of its glyphs is that
  lane's, so 20 rows of the scans' Table O-2, FY2012 Q1's Pension row among them, hold each value
  under its caption. A scan's word that shares no more than a tenth of its height with a line
  opens a line of its own, so FY2008 Q1's Prisons row holds the words printed on its line. Every
  O-2 row of the scans binds through the registry and the rows file but the six shaded rows of
  FY2008 Q1 whose labels OCR reads as no word, and Human Services' divisions under one of them.
  FY2013 Q3 and Q4 print the provision for labor obligations as a line of its own, which TOTAL
  DISBURSEMENTS adds. Eight scans carry CUTOFF notes, 32 in all. The pinned rule of decision 46
  is built for Table O-2 and the four cash tables. On the owner's "Record them all", the cells
  under the floor that no check pins carry 2,315 readings, 682 of them null, and 651 BLANK_CELL
  notes, from blind reads of 105 sheets, and no correction. 86 acknowledgments, reviewed by
  S8-G, cover 122 failures of the City's own sums. Cash passes its gate on 23 of the 26 scans and
  Table O-2 on 24. FY2008 Q1 and Q2 stop on missing operands, missing rows and FY2008 Q2's
  heading. FY2010 Q4's cash stops on ten revenue sums whose Under (Over) prints the opposite sign
  to its caption, and FY2008 Q2's Table O-2 on three sums whose glyphs the scan blurs. Those 13
  wait for the owner. Both balances of a legacy year publish, and `select_canonical`
  marks the monthly one by the `MeasureSpec.repeats` of the annual cell (shape 11).
  `docs/deviations/step-08.md` lists each change. Counted as design section 12 counts,
  `core/vintage.py` holds 64 lines (estimate 100, from 42) and `core/release/plan.py` 337 (210,
  from 316).
- **S8-H, round A: Table O-3 of the scans parses and binds, and is counted** (December 19,
  2026, `step-08/h-scans-o3`). Forty word fixtures are in, written on purpose: FY2008 Q1 (turn
  0), FY2011 Q3 and FY2012 Q4. All 323 declared pages bind every column of their form, and eight
  scans build Table O-3: FY2010 Q2 and Q4, FY2011 Q3 and Q4, FY2012 Q4, FY2013 Q2 and Q3 and
  FY2014 Q1. The other 18 stay blocked by Textract's words, 16 of them on `Hith.` for `Hlth.` in a
  line label of Public Health that no record kind can scope to an edition. No gate of the 26
  passes: no reading, note, correction or acknowledgment of Table O-3 is written yet, and round A
  counts what they need. `test_each_held_report_gives_table_o3` reads all 76 editions, the scans
  from their archived envelopes, with the scans' results as Textract gives them today.
  `docs/deviations/step-08.md` lists each change. `qcmr_personal_services.py` grows by 17 lines,
  most of them comments on the scans' captions, and the kit's `columns.py` by 2.
- **S8-H, round B: every scan's words bind Table O-3** (December 19, 2026,
  `step-08/h-scans-o3`). A row of a rows file takes `[[row.edition_labels]]`, a spelling that
  holds in the files it names alone, and Table O-3 binds `Hith.` with it in the 17 scans that
  print it. Textract's misreadings of the metric labels on FY2008 Q2 and FY2014 Q2 are further
  labels of every block, FY2008 Q1's title reads `30.` as `30,`, and FY2013 Q1's Non-Rep/Exempt
  Compensation Package is a block of Class 100 Total alone that TOTAL GENERAL FUND adds, a call
  the owner may overturn. All 26 scans build Table O-3, and FY2008 Q2 alone stopped on its
  words: `FY 08` for `FY 06` over a prior year on pages 26, 27 and 31. Fourteen word fixtures of
  FY2013 Q1 are in, written on purpose. The 50 text editions parse to the same rows, cells and
  findings as at `d5d8349`. No gate of the 26 passes, since no reading is written yet.
  `qcmr_personal_services.py` grows by 35 lines, 20 of them the metric labels, to 345 against
  an estimate of 170; `rowschemas.py` by 10 and `loaders/rows.py` by 15.
- **S8-H, rounds C and D: the scans' Table O-3 is read and 25 of its gates pass** (December
  19, 2026, `step-08/h-scans-o3`). Haiku readers read 1,712 queued cells of the 25 scans that
  parse, blind, from crops with no OCR text, and an Opus reader took a blind second look at
  each cell they could not settle. The records hold 1,173 readings, 80 null readings and 29
  `BLANK_CELL` notes of Table O-3, and 430 cells take no record, since a passing exact check
  pins Textract's value. No correction is written. 64 failures of the City's own sums take
  acknowledgments, reviewed by S8-H, and the gates of all 25 pass. FY2008 Q2 stopped on
  `FY 08` over a prior year and held no O-3 record. A number read with a point in a comma's
  place is a null reading, and the acknowledgments are a call of the build; both are the
  owner's to overturn. 25 null readings name a number that a check proves, which the pull
  request lists as corrections he may make. `docs/deviations/step-08.md` lists each change. No
  module changes.
- **S8-H2: FY2010 Q4's cash publishes without its Under (Over) column** (December 19, 2026,
  `step-08/h2-fy2010-q4-cash`, decision 47). A withheld record of `qcmr_cash` names the 16 cells
  of Under (Over) in the revenue grid of page 70, and ten `source_arithmetic` acknowledgments
  cover the ten sums the column fails, since decision 23 still checks a withheld cell. The
  edition's cash gate passes, and so do 24 of the 26 scans' cash gates; FY2008 Q1 and Q2 still
  stop. The acknowledgments and the record's 5 blank cells are calls of the build the owner may
  overturn (`docs/deviations/step-08.md`). `datadesk check` passes 318 of 323 gates, and a dry
  run of release 2026.12.19 writes `qcmr_cash` at 74 editions. No module under `src` changes.
- **S8-I: each number of the three tables has its name** (December 20, 2026, `step-08/i-names`).
  P1 holds every cell of cash, O-2 and O-3 to the old release `2026.08.02` through 279 cell lines
  and 100 rules, and L4 settles the 16 provisional descriptions on
  named pages (`docs/evidence/descriptions/qcmr.tsv`). Blind readers, who saw no value, filled
  the lines and rules: Haiku read every crop, and Opus read again the 75 FY2008 Q1 and Q2 cash
  cells where Haiku's read missed a text, and is the record there. The lines are 177
  `null_reading`, 89 `old_misread`, 2 `same_value` and 11 `withheld`, and no read contradicts a
  published number.
  The 63 `old_misread` lines of FY2023 Q1 are a call the owner may overturn, with round B's
  alternative, a sixth kind `other_version`. Every one of the 96 rules with a crop takes a read:
  Opus read five again, `qcmr_cash_expense-subtotal-filed-below`,
  `qcmr_obligations-2014-06-30-columns` and `qcmr_obligations-component-rows`, whose boxes cut
  words and are now fixed, and the two `decimal_mark` rules of balances and lifecycle, which both
  readers read with a point where the OCR words print a comma (the build saw a comma's tail at
  300 dpi; the owner's look settles it). The labeled files of the three tables tie 1,542 cells of
  17 pages read by Sonnet; three cells stay out: FICA's `(2,800.000)` on page 18 of FY2012 Q4,
  where what the point means is the owner's call, and Atwater Kent's Class 100 Total of FY 05 and
  FY 07 on page 25 of FY2008 Q1, whose Opus second read holds ours. The tie found two published
  captions that drop a word the page prints: `31` over `July 31` in eight cash grids of FY2012
  Q3, FY2015 Q3 and FY2022 Q1 (2,113 release rows of 63 cash editions in all), and `Budget
  Revenues` under `Revised` on page 61 of FY2009 Q2. The fix round makes
  `core/tables/qcmr_cash.py` publish both as the page prints them. The owner's table of
  the 177 null readings is the lead's, for the five blocked gates.
- **S8-J: the release of the three tables** (December 20, 2026, `step-08/j-release`). P2 holds
  318 of the index's 323 gates to pass and the five of decision 48 to stop, each named as left
  out: cash and Table O-2 of FY2008 Q1 and Q2, and Table O-3 of FY2008 Q2. Its held test reads
  Table O-3 of all 76 editions from the held reports; its CI tests plan the fixtures, with the
  four held gates of cash and O-2, on top of the plan that stands in for release `2026.12.15`,
  break one edition through a taken-away acknowledgment, and plan twice for the same bytes. The
  canary serves the four datasets of FY2026 Q3 and Q4, with seven new word fixtures of FY2026
  Q4's Table O-3. Each new dataset's catalog note names its held editions, a call the owner may
  overturn. Five of the nine mutants of follow-up 69-12 now fail a test, and no input of the
  corpus tells the other four apart, so they wait (`docs/deviations/step-08.md`). P1 now holds each
  prior-year rule to every cell of its region.
- **What a correction may be** (December 21, 2026, decision 49, `step-08/m-signed-cells`). A
  `[[correction]]` reads one number word, or one glyph alone, as another number with the sign
  the word prints, and never confirms what OCR read (`correction_ok`). It prints the decimals
  its column declares, or `assemble` refuses it. One that keeps every digit OCR saw
  (`keeps_digits`, a point read for a comma or a lone `B`, `D` or `Q`) needs no passing check
  in a column that declares its decimals, and a cash column declares none. Any other needs a
  passing check that fails with the value OCR read, and a failing `WARN` sum stops a corrected
  part that no exact pass proves. A text that reads as the signed value is a `[[reading]]` with
  `source = "ocr"`. The owner's 43 cells of Tables O-2 and O-3 are 38 corrections and 5
  readings, and the eight he did not sign kept their null readings. Counted as design section
  12 counts, `lex.py` holds 274 lines (estimate 265, from 264), `records.py` 250 (210, from
  232), `assemble.py` 184 (140, from 176) and `core/checks/run.py` 368 (150, from 348). The kit
  size report prints 3,416 lines against its budget of 3,800.
- **The cash of FY2008 Q1 and Q2** (December 21, 2026, decision 50, `step-08/n-fy2008-cash`,
  `docs/plans/fy2008-cash.md`). 167 readings the owner signed are records, so both cash gates pass
  and P2 holds 320 of the index's 323 gates to pass and three to stop. Release `2026.12.23` holds
  them. A correction now needs one passing check that refutes the scan's value and reads no other
  correction that needs a sum, and a text that reads as no number needs an exact pass or its kept
  digits. The two cash totals leave out a line that prints nothing, and a line no reader could read
  stops them. Three cash cells keep null readings, and `docs/followups.md` says what each needs.
  `core/checks/run.py` holds 377 lines (from 368), `checks/engine.py` 431 (270, from 427) and
  `core/tables/qcmr_cash.py` 730 (225, from 714).
- **A signed reading that no sum can test** (December 22, 2026, decision 51,
  `step-08/o-untested-readings`, `docs/plans/untested-readings.md`). An `[[untested]]` reads one
  scanned number as another where every sum that reads the cell passes with either (design section
  16.5). `refused_untested_readings` stops any other, and no correction is proven by a sum that
  reads one. Its row has `reading = untested`, the scan's words in `printed` and the proof
  `unchecked`. Three cash cells of FY2008 take one: Materials, Equipment in July of Q1 publishes
  5.8, and in May of Q2 Other Governments-PICA publishes 27.6 and Locally Generated Non-tax 17.6.
  Release `2026.12.24` holds them. 320 of the 323 gates pass, as before, and a pinned
  sha256 holds what each of the three that stopped prints: `FY2008_GATES` in
  `tests/test_obligations_checks.py` for Table O-2 and `O3_GATE` in
  `tests/test_held_reports.py` for Table O-3. The plan of each gate moves its own pin. Counted as
  design section 12 counts, `core/checks/run.py` holds 447 lines (150, from 377), the kit's
  `records.py` 278 (210, from 250), `core/release/plan.py` 347 (210, from 336) and
  `shell/loaders/records.py` 291 (97, from 266). The kit size report prints 3,453 lines, from
  3,420, against its budget of 3,800.
- **The 45 blank cells of Table O-3 of FY2008 Q1** (December 23, 2026, decision 54,
  `step-08/p-o3-fy2008-q1`, `docs/plans/fy2008-q1-o3-cells.md`). Each of the 45 null readings is now
  the reading the owner signed, 29 `[[reading]]` and 16 `[[correction]]`, so the records hold 0 null
  readings of Table O-3. The 38 sums of the edition that missed an operand pass, and its other 784
  results do not change. Release `2026.12.25` publishes the 45 values and adds, removes and re-keys
  no row. `docs/evidence/signed/fy2008_q1_o3_rows.tsv` lists each field of a release row that
  changes. No module changes.
- **The panel reading** (December 23, 2026, decision 52, `panel/b-reads`, `panel/c-rule` and
  `panel/d-release`, `docs/plans/panel-readings.md`). Three models and a digit classifier each read
  the 600 scored cells and the three blank cells of FY2008 Q1 cash, and `datadesk panel` holds the
  commands. The owner approved two changes to the rule after a first score (entries 167 and 168 of
  `docs/deviations/step-08.md`). On the scoring half the rule gives the proven value in 284 of 299
  cells. It was 199 of the 200 it graded `agreed` and 85 of the 99 it graded `uncertain`, and since
  decision 58 it is 184 of 184 and 100 of 115. The three cash cells take `[[panel]]` records, each
  `uncertain`, so no cash table holds a null reading. He approved `docs/evidence/panel/scores.md`
  on December 23, 2026 (decision 55), and release `2026.12.26` publishes the three values.
- **The classifier's say in the rule** (December 24, 2026, decision 58, in
  `panel-fy2008/d-records`). Its second choices stay open at two votes and not three, and a value
  that the models agree on is `agreed` only when its best digits give it too. The owner's yes of the
  same day covers the new page, whose counts he was told before it was written. `DRAWN_BY` in
  `core/panel/rule.py` is the rule as batches 2 and 3 were drawn by it, and a test that draws them
  again uses it.
- **The decimal point of a cash number** (December 28, 2026, decisions 61 and 63, in
  `fy2007/c-reads`). In the cash tables the rule puts the point before the last digit of a read that
  shows no mark for it. No number of `scores.md` moved, and the owner's yes to decision 63 covers the
  page with the sentence as it stands.
- **Tables O-2 and O-3 of FY2008 Q2** (December 24, 2026, `panel-fy2008/b-shape`,
  `panel-fy2008/c-reads` and `panel-fy2008/d-records`, `docs/plans/panel-fy2008.md`). Both gates
  pass. Four notes give the words of the headings that OCR misread. The panel read 855 cells for
  this piece, and its records hold 250 cells of Table O-2 and 568 of Table O-3: 190 `proven`, 373
  `agreed` and 255 `uncertain`. 13 `BLOCK` sums still fail, all in Table O-3. Each reads an
  `uncertain` cell, so the release names it with its residual (decision 57).
  `docs/evidence/panel/batch_2.md` is the page of the piece, which the owner reads.
  What the next panel piece needs to know:
  - `datadesk panel sums` runs three times in a piece: to draw the operands, to take the logs and
    write the next batch, and to print the acknowledgments once the next batch has its records.
    `panel decide` and this last run print files that go in by hand, byte for byte. The last run
    prints a sum only while no acknowledgment covers it, so when a record changes, take the files of
    its edition out of `data/acks/` first.
  - The third batch is decided with the second, from the checkout as it stood before both. So a
    change to either prints every record of both again.
  - A run of `datadesk panel decide` or `datadesk panel sums` parses all 95 files and takes four to
    six minutes.
- **The rows of Table O-2 of FY2008 Q1** (December 26, 2026, `fy2008-q1-o2/b-rows`,
  `docs/plans/fy2008-q1-o2.md`). The table binds its 101 rows, with six `LABEL_UNREAD` notes and 50
  null readings for the cells under the page's gray shade that OCR read no word in. Its gate still
  stops, on 41 findings and four failing sums of Human Services, and the owner left the table
  unpublished on December 27, 2026 (decision 59). `docs/followups.md` says where the panel's reads of
  it are. In a later piece `datadesk panel sums` runs twice: to add the second pass straight from the sums, and
  to print the unfit records and the acknowledgments. Counted as design section 12 counts,
  `core/records.py` holds 401 lines (estimate 273, from 291), 110 of them the unread places and
  their two findings, and `core/parse_plan.py` 137 (215, from 118).
- **The files and the forms of the FY2007 reports** (December 27, 2026, `fy2007/b-pages`,
  `docs/plans/fy2007.md`). The index holds 99 files, so `datadesk check` prints 339 gates. The 36
  envelopes of the two reports of 2006 are archived and paid for.
- **The tables of the two reports of 2006** (December 28, 2026, `fy2007/c-reads`,
  `docs/plans/fy2007.md`). The gates of the cash tables, Table O-2 and Table O-3 of both pass, so
  328 of the 339 do. Those that stop are Table O-2 of FY2008 Q1, Table P-1 of both reports of 2006
  and the four datasets of both reports of 2007. The panel read 865 cells and has a record for 611:
  416 `agreed`, 141 `proven` and 54 `uncertain`, all 54 of them cash. Nine `BLOCK` sums fail on the
  City's own arithmetic, each with an acknowledgment. `docs/evidence/panel/batch_4.md` is the page
  of the piece and `docs/evidence/fy2007/release.md` lists what a release adds.
  What piece 5b needs to know:
  - A failing sum of a piece that has no check is the City's own only when the blind reads hold each
    operand: both of `gpt-6.3-astra`, or both of each of the other two models and OCR's text
    (decision 62). `datadesk panel sums` prints the acknowledgments, or the operand that no such reads
    hold.
- **The report of September 30, 2026** (December 29, 2026, `fy2027-q1/a-report` and
  `fy2027-q1/b-tables`, `docs/plans/fy2027-q1.md`). The index holds 100 files, so `datadesk check`
  prints 343 gates, of which 332 pass. `docs/evidence/fy2027-q1/release.md` counts the 4,035 rows
  that a release adds and the 366 rows of June's Table O-3 that lose `is_canonical`, and
  `differences.md` beside it lists each cell that differs from an earlier report. 64 of them, in
  Table P-1, are withheld. What a later session needs to know:
  - A test that reads a whole report passes the report's `glyph_names` to the reader, or its words
    hold `(cid:N)`. `text_words` in `tests/test_held_reports.py` does it.
  - The next edition goes in `RUNS` of each module of `tests/fixtures/`. `RUNS_TO_FY2026` there, and
    `EDITIONS_TO_FY2026` in `tests/test_positions_checks.py`, are the editions that the pinned
    release files and the comparisons with the old release hold, and they stay as they are.
- **The pages and the forms of the two reports of 2007** (December 29, 2026, `fy2007-q34/a-pages`,
  `docs/plans/fy2007.md`). Their 36 envelopes are archived and paid for, so `datadesk ocr` lists no
  page. What the reading of the cells found:
  - Batch 6 is the first batch whose checkout holds the two reports (`_ARCHIVED_FROM` in
    `core/panel/cells.py`). Drawn as batch 4 was, it holds 2,340 cells of the rule, 877 of March 31
    and 1,463 of June 30, and 167 sure numbers in doubt (entry 260 of
    `docs/deviations/step-08.md`).
  - Of the 459 numbers of cash page 71 of March 31, 2007, 68 show no decimal point in OCR's text,
    and 46 of the 68 read as amounts, such as `1519`, `650` and `4454`. Page 72 has 1 of 120. In the
    report of June 30, 2007 it is 23 of 454 and 2 of 120.
  - A pen circles cells of June's column on page 71 of March 31, 2007. OCR read `13,6` in
    Other Governments-PICA, which is an `unreadable_cell`, `214` in Interfund Transfers and `204.4`
    in Total Current Revenue.
- **The 240 year-old counts of FY2013 leave Table P-1** (December 29, 2026,
  `fy2007-q34/a2-counts`, decision 64). The next release drops them. The diff files each under
  `key_changed`, so its dry run stops until `--accept-diff` names the sha. A test that rebuilds a
  release up to `2026.12.29` takes the catalog through `before_decision_64` of
  `tests/test_fy2013_counts.py`, and the pinned files stay as they are.
- **No word source has a compared source** (December 29, 2026, `fy2007-q34/c-sources`, decision 65).
  `load_records` refuses a `[[word_source]]` with `compare`. The three cells of QCASH-Q22, the annual
  wage tax of June 30, 2007 among them, are cells of the panel's rule (`docs/plan-notes.md`, "The
  FY2007 reports").
- **The tables of the two reports of 2007** (December 29, 2026, `fy2007-q34/b-reads`,
  `docs/plans/fy2007.md`). All eight gates pass, so 340 of the 343 do. Those that stop are Table O-2
  of FY2008 Q1 and Table P-1 of both reports of 2006. The panel has a record for 2,404 cells: 526
  `proven`, 1,174 `agreed` and 704 `uncertain`, 374 of them in Table O-2 of June 30. The owner reads
  one more, 11.0 of Other Funds in the cash table of March 31 (decision 69). 24 `BLOCK` sums
  fail, each with an acknowledgment that `datadesk panel sums` printed, 22 of them because they read
  an `uncertain` number. `docs/evidence/panel/batch_6.md` is the page of the piece, and
  `docs/evidence/fy2007/release.md` lists what a release adds and the rows of 2006 that lose
  `is_canonical`. What a later session needs to know:
  - `release_with_2007` of `tests/test_qcmr_release_plan.py` is the plan of today, and
    `before_the_reports_of_2007` takes the two reports out of a plan that a pinned file is held to.
  - P1 compares every FY2007 edition with the old release, and the rule kind `ours_lacks` is gone
    (`docs/deviations/step-08.md`, entry 269).
- **The monthly collections are in the archive** (December 30, 2026, S9-B). The bucket and the index
  hold the 292 files that the City lists: 147 City reports of July 2014 to October 2026 and 145
  School reports of the same months. Neither series has June 2026, and the School series also lacks
  December 2015 and July 2026. `docs/evidence/inventory/collections_city.tsv` holds the 143 months to
  May 2026 and `collections_school.tsv` the 142, since those are the months of the old repo's copies
  that the step's check counts, and the seven later files are in the index alone.
- **The cut of the collections pages against its estimates** (December 30, 2026, S9-C). Counted as
  design section 12 counts: `core/tables/collections_common.py` 204 lines (estimate 170),
  `columns.py` 409 (330, from 383), `pipeline.py` 183 (130, from 141) and `checks/engine.py` 447
  (270, from 431). The shared module runs over with the three helpers that the design did not list.
- **The City table against its estimate** (December 30, 2026, S9-D). `collections_city.py` holds 276
  lines (estimate 130), most of them the columns, the row keys and the checks, which ruff lays out
  one argument to a line. `collections_common.py` holds 298 (from 204),
  `checks/series.py` 153 (200), `core/acks_migrate.py` 149 (140), `shell/loaders/acks.py` 208 (197)
  and `rows.py` of the kit 261 (290).
- **The School table against its estimate** (December 30, 2026, S9-E). `collections_school.py` holds
  142 lines (estimate 120). `read_statement` came out of `collections_city.py`, which holds 214
  (from 276), and into `collections_common.py`, which holds 363 (from 298).
- **BIRT and sales against their estimates** (December 30, 2026, S10-C). `core/tables/birt.py`
  holds 88 lines (estimate 110), `sales.py` 158 (100), most of them the eleven columns and their
  measures, and `common.py` 151 (59) with `read_annual`.
- **Twenty sums of BIRT and residency have an acknowledgment** (December 30, 2026, S10-C): the 19 of
  fact 14 of `docs/plans/step-10.md` for those two, and the blank total of accounts of 2022. Two
  blind reads by `gpt-6.3-astra` gave each operand as the words do. Every sum of the sales reports
  passes.
- **Wage tax by residency against its estimate** (December 30, 2026, S10-C).
  `core/tables/wage_residency.py` holds 229 lines (estimate 110): two tables with their own
  eras, measures and checks.
- **The realty transfer tables against their estimate** (December 30, 2026, S10-D).
  `core/tables/rtt.py` holds 350 lines (estimate 150): about 95 cut the two zones and their labels,
  70 are the six forms and their measures, 55 hold each caption to its period, 50 are the checks
  and 45 the imports.
- **25 sums of the realty transfer reports have an acknowledgment** (December 30, 2026, S10-D): the
  24 of fact 14 of `docs/plans/step-10.md`, and one that misses by 2 dollars, in seven files under
  `data/acks/rtt/`. Two blind reads by `gpt-6.3-astra` gave each operand as the words do, and both
  called the 2 dollars rounding. All 60 reports pass.
- **Wage by industry against its estimate** (December 30, 2026, S10-E). `core/tables/wage_industry.py`
  holds 221 lines (estimate 130). `period_kind` takes 25 of them, the notes and the years of
  the captions 26, and the heading over the growths 15.
  `core/tables/common.py` holds 205 (estimate 59) with `read_annual` and `dedupe_overprint`, and
  `collections_common.py` 318 (from 363).
- **The shared modules of step 10 against their estimates** (December 30, 2026, S10-B to S10-E).
  `core/catalog.py` holds 140 lines (111 counted), `core/fetch.py` 297 (estimate 230, from 253),
  `shell/loaders/catalog.py` 147 (105, from 132), `core/tables/catalog.py` 211 (90, from 137),
  `core/vintage.py` 115 (100, from 64) and `columns.py` of the kit 440 (330, from 426).
- **The prior years of wage by industry warn on nine cells in ten** (December 30, 2026, S10-E). On the
  108 reports `same_subject_agrees` pairs 42,228 cells, 782 on each of the 54 rows. 4,271 agree and
  37,957 warn. Against the report of the year before, 1,298 cells of the first prior column agree
  and 12,742 differ, 10,519 of them by less than one percent. The City restates
  its taxpayer database (WAGE-Q47). Each table prints all 54 rows, so no line stands under two keys.
- **The panel read 109 growths of the wage report of December 2023, its batch 8** (December 31, 2026,
  S10-E, WAGE-Q15). Every amount of the scan is read, and every sum passes. OCR read the point of 14
  growths of its first page as a comma, and it gave 95 growths of both pages less than 95 percent
  confidence. The rule publishes the 95 as uncertain and leaves the 14 blank, since it takes no value
  from a model's read of a percent (`docs/deviations/step-10.md`).
- **The fund statements of the 14 text Budget in Brief books are read** (December 31, 2026, S11-B).
  The dataset `bib_fund_statements` holds `bib_fund_summary` and `bib_revenue_schedule`. The 14
  books pass. 15 printed sums of the schedules of FY2018, FY2022, FY2023 and FY2026 do not add up,
  listed in `docs/evidence/step-11/failing-sums.tsv`, and five acknowledgments cover them.
- **The fund statements of the five scans are read, and all 19 books pass** (December 31, 2026,
  S11-C). The dataset has 103,062 cells, 27,720 of them in the scans. Batch 9 of the panel held 30:
  11 have a value, two of them uncertain, and 11 print nothing and have a `BLANK_CELL` note. Seven
  count as the two hyphens that they print, which is zero in five (decision 72), and the `-97.4%` of
  FY2015 page 69 has no value. The owner's yes to decision 72 covers `scores.md` as it is now. Nine
  printed sums of FY2012 to FY2015 do not add up, and five acknowledgments cover them.
  `open-cells.tsv` and `failing-sums.tsv` under `docs/evidence/step-11/` list the cells and the sums.
- **The fund statement modules against their estimates** (December 31, 2026, S11-B and S11-C).
  Counted as design section 12 counts: `bib_revenue_schedule.py` 644 lines (estimate 140, 613 before
  the scans), `bib_common.py` 222 (60, from 40 and 191), `bib_fund_summary.py` 233 (100, from 207),
  `core/tables/common.py` 219 (59, from 205), `core/registry/resolve.py` 109 (190, from 72) and
  `grammar.py` of the kit 242 (from 228). `bib_revenue_schedule.py` runs 504 past its estimate. In
  S11-B 209 lines were the rules of its two grammars, 90 the sources that keep one key under two
  labels, and 77 the imports, the banner and the eras. In S11-D `bib_cross.py` holds 31 lines
  (estimate 60), `core/tables/catalog.py` 236 (90, from 234) and `checks/engine.py` of the kit 454
  (270, from 450).
- **The statements of each book are held to each other, and all 19 books pass** (January 1, 2027,
  S11-D). `schedule_feeds_summary` compares each schedule's total with its line of the fund's
  summary, 2,825 times, and `funds_sum_to_all_funds` each line of all funds with the funds, 2,880
  times. 26 of them fail as printed (`docs/evidence/step-11/cross_failures.tsv`). With the 24 of
  S11-B and S11-C, 50 results fail in the dataset, and 16 acknowledgments cover them, one for each
  cause: three are `source_omission` and 13 `source_arithmetic`. The sum of the funds also proves
  one cell of batch 9, the 0 on line 32 of FY2012 page 58.
- **The 23 supplemental reports are archived and listed** (January 1, 2027, S12-B). They print 1,069
  statements that step 12 publishes, 965 operating and 104 capital, and 269 of encumbrances.
  `docs/evidence/step-12/pages.tsv` files each page, and `eras.md` beside it has what the 12 reports
  that the plan had not seen print otherwise. Read it before a layer of S12-D to S12-F. The files as
  a browser saved them, the feed's body and `responses.tsv` are in
  `/Users/nhand/DataProjects/phillyledger-held/supplemental-city`, which `datadesk fetch supplemental
  --saved` reads.
- **The revenue statements of FY2010 are read, and their gate passes** (January 1, 2027,
  S12-C). The archived report gives 14 statements, 502 rows with values and 3,002 printed cells. Each
  cell equals the old release but for the differences of `docs/evidence/step-12/old_release.tsv`.
  Twelve checks fail on ten printed increases, and four acknowledgments cover them. Page 73 prints a
  dash for every budget, so none of its percents can be checked. That is a warning, by the owner's
  decision 73.
- **The revenue modules of step 12 against their estimates** (January 1, 2027, S12-C). Counted as
  design section 12 counts: `supp_revenues.py` 342 lines (estimate 125), of which 112 are the
  grammar's rules and its closed lists, and `supp_common.py` 149 (180). `checks/coverage.py` of the
  kit is 135 (90, from 112), and the kit size report prints 3,789 lines against its budget of 3,800.
- **The kit passes its budget by twelve lines** (January 1, 2027, S12-D). U+2010 as a dash and as a
  minus brings the kit size report to 3,809 lines, from 3,789, against its budget of 3,800, and
  decision 74 to 3,812. No test holds the budget. `lines.py` is 154 lines now (estimate 120),
  `columns.py` 446 (330), `lex.py` 297 (265) and `checks/coverage.py` 138 (90).
- **The revenue statements of all 23 reports are read and pass their gate** (January 1, 2027,
  S12-D). The other 22 reports give 284 statements, 10,677 rows with values and 63,601 printed
  cells. Seven of them pass their gate with no acknowledgment: FY2003, FY2004, FY2005, FY2007,
  FY2008, FY2012 and FY2014. The other 15 have 162 failing checks that block, each on a printed
  total or increase that does not add up or is not printed, and 65 acknowledgments cover them. The
  22 reports have 174 more that only warn, each on a printed percent. The acknowledgments: FY2006 3,
  FY2009 16, FY2011 9, FY2013 3, FY2015 3, FY2016 11, FY2017 9, FY2018 17, FY2019 13, FY2020 16,
  FY2021 33, FY2022 7, FY2023 4, FY2024 11 and FY2025 7. Page 76 of FY2012 prints a dash for every
  actual and every percent beside its budgets (SUPOP-Q94). That is a warning, by the owner's
  decision 74.
- **The revenue statements are compared three ways** (January 1, 2027, S12-D). All in
  `docs/evidence/step-12/`: `old_release.tsv` against the ten reports of release `2026.08.02`,
  `restated.tsv` for each prior actual that the report before prints otherwise, and `old_records.tsv`
  for the records of the old repo. `percents.tsv` has each percent that is not its own ratio. The
  prior column of the Grants Revenue fund in FY2024 holds figures of fiscal 2022 under the caption of
  fiscal 2023 (SUPOP-Q98), and is published under its caption.
- **The revenue modules after S12-D** (January 1, 2027). `supp_revenues.py` is 441 lines (estimate 125,
  from 342) and `supp_common.py` 287 (180, from 149).
- **The other five operating tables are read, and 22 reports pass their gate** (January 2, 2027,
  S12-E). The 23 reports give 667 statements, 17,414 rows with values and 120,083 printed cells:

  | Table | Statements | Rows with values | Printed cells |
  |---|---|---|---|
  | revenues by source | 27 | 791 | 4,746 |
  | summary of net revenues | 23 | 369 | 2,214 |
  | summary of activity | 23 | 367 | 2,425 |
  | fund by class | 297 | 1,965 | 13,674 |
  | agency by class | 297 | 13,922 | 97,024 |

  56 checks block in 11 reports, FY2009 to FY2012, FY2016 to FY2018 and FY2020 to FY2023, each on a
  printed amount that does not add up, and 18 acknowledgments cover them. 142 printed percents of
  16,356 are not their ratio, 92 of them 0.00. The check warns, and `other_percents.tsv` lists them.
- **FY2012 is blocked on pages 77 and 78** (January 2, 2027, S12-E). Nothing was spent in the Parks &
  Recreation programs fund, so every percent of its two activity statements is a dash, and
  `check_all_missing` stops the report. Decision 74 covers the percents of the revenue tables alone,
  and the question is with the owner. `test_each_table_passes_alone_in_every_report` fails for that
  report until he answers.
- **The operating tables are compared four ways** (January 2, 2027, S12-E). All in
  `docs/evidence/step-12/`: `old_release.tsv` against release `2026.08.02`, which has no other amount
  in any cell, `restated.tsv` for the two tables with a prior year, `key_changes.tsv` for the three
  without one, and `fund_totals.tsv` for the 107 amounts that two statements of one report print
  differently (SUPOP-Q117). `old_records.tsv` settles the 28 records of the old repo for these tables.
- **The operating modules after S12-E** (January 2, 2027). `supp_activity.py` is 479 lines (estimate
  120), `supp_summaries.py` 146 (110), `supp_by_source.py` 134 (90), `supp_common.py` 496 (180, from
  287), `supp_columns.py` 197 (200) and `supp_revenues.py` 323 (125, from 445). In `supp_activity.py`
  the closed lists and the two grammars are 140 lines, and the rest mends what the pages print: a
  class on two lines, stray dashes, an agency with no name and a total with the name of a class. The
  kit size report prints 3,821 lines, from 3,809, against its budget of 3,800.
- **The release of the operating tables is planned and not published** (January 2, 2027, S12-E). The
  dry run on top of `2027.01.01` adds 178,995 rows of 22 reports and changes nothing else. FY2012 is
  left out while it is blocked. `docs/evidence/step-12/release-operating.md` has the counts.
  `release/encode.py` holds 313 lines now (estimate 130, from 293), for the value field of seven
  places that this dataset declares (SUPOP-Q120).

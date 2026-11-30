# Step 6: deviations from the design

What step 6 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact, shape and answer numbers refer
to `docs/plans/step-06.md`.

- **Three decisions on the first release** (November 29, 2026, the Plan run). Design section
  4.5 left the release bucket to the step that builds the release, and the note "What step 5
  leaves for the step 6 plan" left it the prior-year columns of `Commerce` and `Office of
  Education`. Read from the 56 word fixtures, 36 prior-year cells print a number that is not
  their row's (fact 5). The owner chose "New private bucket (Recommended)" (answer 1, decision
  22) and "Leave out all 36 (Recommended)" (answer 2, decision 23). One sentence he was shown
  was wrong for Aviation's 12 cells, which the Codex review of the plan found, and shown the
  correction he answered "Answer stands (Recommended)" (answer 3). The design has
  cross-edition checks in the release's report (section 6.4), and `CellSel` cannot name an
  edition. He chose "Step 8, as planned (Recommended)" (answer 4, decision 24). The pull
  requests that build these, S6-D, S6-E and S6-I, change sections 2.2, 3.2, 4, 4.5, 6.4 and
  15. Design section 16.
- **S6-A built the check DSL as given** (November 29, 2026, S6-A). `checks/dsl.py`, `checks_for`
  of Table P-1 and the `checks_for` field of `TableEntry` keep every name, field, default and
  signature of design sections 2.1, 2.2 and 5.1. The design left two points of the catalog rule
  on a check's operands open. Shape 3 settles the first. A `RowDifference` or `Ratio` whose
  result is a derived column reads that column's `of` in order. S6-A chose the second. The rule
  reads a `FirstPresent` operand as the first of its columns that the scope prints, because the
  catalog test has a scope and no table, and section 8.2 resolves it that way on a table. No
  table of the catalog uses `FirstPresent` yet. The test
  `test_a_check_whose_operands_are_not_its_columns_fails_the_catalog_rules` fails on a
  `variance` that reads `prior_total`. Design sections 2.2, 5.1 and 11.2.
- **S6-B built the engine and coverage, and settled what the design left open** (November 29,
  2026, S6-B). `checks/engine.py` and `checks/coverage.py` keep every name, field and signature
  of design sections 2.1 and 3.1, but one. `Operand.cell` is the `StrEnum` `CellKind` and not a
  `str`, since `CLAUDE.md` (Code) gives a closed list a `StrEnum`. Its six values are the
  design's strings, and section 11.4 does not pin it. Shape 2 is built as the plan gives it, for
  an operand's evidence and for a column total with no value over parts that sum to zero. The
  design left five cases open, and the build chose these. A `CellsEqual` runs once in each file
  whose tables hold its cells, since a `CellSel` names no file. Its first left cell is the total
  and the key, its other left cells are taken away, and its scope is the tables its cells name.
  A `Ratio` over a zero denominator is `MISSING_OPERAND`. A column, a total row or a cell that
  the table lacks gives no instance, so coverage reports the check. A parent is never one of its
  own children, and `total_without_parts` reads a row's children the same way. A row that any
  left cell of a `CellsEqual` names is named as a total. The tests of
  `packages/checkedtables/tests/test_check_engine.py` and `test_check_coverage.py` hold each
  rule, and `test_each_positions_check_evaluates_in_every_edition` gives the 5,476 results of
  fact 1. The Codex review of the pull request ran the engine at a caller's precision of 4, and
  the June 2026 TOTAL ALL FUNDS row, where 22,712 and 6,549 make 29,261, failed. The engine now
  computes in decimal contexts it owns, exact but for a `Ratio`'s quotient of 28 digits, and
  `test_the_callers_decimal_context_changes_no_result_and_gains_no_flag` holds it. Follow-ups 4
  and 7 of pull request 64 stay open. Two `CellsEqual` checks of one id with one first left cell
  give two results of one key, and coverage counts the result of either for both. Design sections
  2.1, 3.1, 8.2 and 12.1.
- **S6-C built the gate and the report, and settled what the design left open** (November 30,
  2026, S6-C). `checks/acks.py` and `checks/report.py` keep every name, field and signature of
  design sections 2.1 and 3.1. Section 8.4 said a different residual or total page mismatches,
  and sections 2.1 and 18.1 pin each operand, so the matcher compares the operands too and 8.4
  now says so. `test_operands_that_change_by_amounts_that_cancel_reopen_the_failure` changes 40
  and 50 to 45 and 45 under one residual, and the expectation is `mismatched`. The build chose
  six more rules, and section 8.4 holds each. An operand is the `str` of its row key, its column
  and its printed `Decimal` in fixed point, sign kept, or its `CellKind` value when it has none,
  with the total first and the parts sorted
  (`test_an_operand_with_no_value_is_named_by_its_cell_kind_and_parts_are_sorted`). A
  `FailureKey` may hold a `None` row or column (follow-up 9 of pull request 65), so the gate
  sorts by a key of its own that puts `None` first, and `FailureKey` is unchanged
  (`test_an_expectation_with_no_row_or_column_is_unused_and_sorts_before_keyed_ones`). Scope
  bounds failures, expectations and refusals alike, so one edition's bad record blocks that
  edition alone. A finding names its document by the sha8 that opens its subject, and one that
  names none blocks every gate, since dropping it would let a BLOCK finding pass in silence
  (`test_block_findings_go_to_the_gate_unless_they_name_another_document`). A double-covered
  failure is in no other list, since `covered` holds one acknowledgment id for each failure. Two
  failures in scope with one key raise `ValueError`, since a dictionary index would keep one and
  drop the other. Follow-up 3 of pull request 65 can give a report two results of one key. For
  `report_rows` the header names the fields of `FailureKey`, then `outcome`, `severity`,
  `residual`, `bound`, `page`, `n_parts` and `acknowledgment`. `None` and an uncovered result give
  "" (`test_report_rows_give_the_header_then_one_row_for_each_result`,
  `test_no_report_row_holds_an_operands_value`). Each `Decimal` in an operand, a row or the text
  is written by `format(value, "f")`, since `str` reads the caller's decimal context, where
  `capitals = 0` turned a covered failure into a mismatch
  (`test_the_callers_decimal_context_changes_no_gate_row_or_text`). Design sections 2.1, 3.1, 8.3
  and 8.4.

# Step 6: deviations from the design

What step 6 changed in `docs/design.md`, and why. The design holds each rule as it now stands,
so read this file only to learn why the design says what it says. Each entry: what changed,
why, the run that shows it, and the design section updated. Fact, shape and answer numbers refer
to `docs/plans/step-06.md`.

- **Two decisions on the first release** (November 29, 2026, the Plan run). Design section 4.5
  left the release bucket to the step that builds the release, and the note "What step 5 leaves
  for the step 6 plan" left it the prior-year columns of `Commerce` and `Office of Education`.
  Read from the 56 word fixtures, 36 prior-year cells print the number of another row (fact 5).
  The owner chose "New private bucket (Recommended)" (answer 1, decision 22) and "Leave out all
  36 (Recommended)" (answer 2, decision 23). The pull requests that build them, S6-E and S6-I,
  change sections 2.2, 3.2, 4 and 4.5. Design section 16.

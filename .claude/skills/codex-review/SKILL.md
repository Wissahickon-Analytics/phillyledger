---
name: codex-review
description: Get Codex to review a build step's plan, to verify and review a pull request in one pass, or to read a fix round, then confirm each Codex finding before acting on it. Use after a step plan is written, after a pull request passes the gates, and after its fix round.
argument-hint: "plan <step | plan-name> | pr <step | plan-name> [base-branch] | fix <step | plan-name> <reviewed-head>"
---

Codex is the reviewer from another vendor, and its usage is not the scarce budget. It does the
verification that Claude agents once did. Its findings are leads, not verdicts: keep only the
ones a run or a quote confirms.

## Run

1. Commit the work under review. The script reviews the committed HEAD and refuses a dirty tree.
2. Run `.claude/skills/codex-review/run.sh $ARGUMENTS` in the background and wait for it to
   finish. Do not poll it. The last line it prints is the path of Codex's report under
   `.codex-review/`.
   - `N` is a build step's number, and its plan is `docs/plans/step-NN.md`. In its place, give
     the name of a plan that is not a numbered step, the file name under `docs/plans/` without
     `.md`, such as `standards-sweep-b`. Codex then takes the plan's own check table as the
     check, and the `pr` review reads each `docs/deviations/step-NN.md` that the plan names.
     The reports are `.codex-review/<name>-<kind>-<sha>.md`.
   - `plan N` reads the plan of step N in a read-only sandbox.
   - `pr N <base>` runs the check and the audits of the `verify-step` skill, then the review,
     on `git diff <base>...HEAD`. Codex works in a throwaway worktree with its own environment,
     in a sandbox with no network, so it runs tests and breaks code there to test a claim.
   - `fix N <reviewed-head>` reads only the fix round, `git diff <reviewed-head>..HEAD`. It
     needs the report of the `pr` or `fix` review of that head, and stops without it.
3. If the script stops because `codex` is missing, the tree is dirty, or no `gov-budget-data`
   sits beside the folder that holds the repository's `.git`, which is the main checkout in this
   repository, report that in one line and go on. Never install Codex or change its
   configuration. In a run under the standing go (`CLAUDE.md`), report it and wait instead: no
   pull request lands there without Codex's report.

## Confirm each finding

- For a finding with a command, rerun the command. Keep it when the output shows the failure.
- For a finding with quoted lines, open both files at those lines. Keep it when the quotes are
  exact and they conflict.
- Drop the rest, and merge findings that share a root cause.

## Sort what is kept

`docs/plans/README.md`, "What blocks a pull request", says which confirmed findings block.
Every other one is a follow-up. Codex labels each finding, and its label is a lead too.

## Act

- **Plan review.** Revise the plan for each kept finding, or write why you
  disagree under a `## Codex review` heading at the end of the plan. Show the owner the kept
  findings with the revised plan before the build starts. In a run under the standing go
  (`CLAUDE.md`) the build starts at once, and the pull request's text carries the kept findings.
- **Pull request review.** Give the findings that block to one fresh `pstack:poteto-agent` on
  the feature model, with each finding, its evidence, and the original brief. That is the pull
  request's one fix round. Tell it that a fix for a false sentence cuts the sentence, or
  shortens it to what a signature or a test holds, and adds no claim. The message of its last
  commit lists each finding of the review by its title as fixed, follow-up or dropped, with the
  reason for a drop, so the fix review can account for each. Then run `just gates` on the new
  head and, on the full track, `fix N <reviewed-head>`. The light track has no fix review.
- **Fix review.** Rules 1, 3 and 4 alone block in a fix diff. A finding under rule 2 found
  there is the first of the follow-ups, and a false sentence there is a follow-up. A finding
  that blocks goes to the owner. So does any second round. Do not start one without his go. In
  a run under the standing go the second round starts at once on the full track, for a finding
  under rule 2 as well, Codex reads its diff, and a finding that blocks after it stops the run.
- List the follow-ups under `## Follow-ups` in the pull request's text.
- Add a short summary to the pull request's `## Verification` section: each Codex report's path
  and commit, the findings fixed, and the findings dropped with the reason for each.

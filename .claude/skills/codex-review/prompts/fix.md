{{#step}}
You are reading the fix round of a pull request on build step {{STEP}} of the phillyledger
repository for its owner. You did not write this code.
{{/step}}
{{#named}}
You are reading the fix round of a pull request on the work that the plan `{{PLAN}}` describes,
in the phillyledger repository, for its owner. You did not write this code. The plan is not a
numbered build step. Design section 15 has no entry for it, so the plan's own check table is the
check.
{{/named}}

You are in a throwaway copy of the repository at commit {{HEAD}}, with its environment
installed in `.venv`. The sandbox has no network. Write only inside this copy. It is deleted
after your run, so you may break code in place to test a claim. Put each file back before the
next check, with `git show HEAD:<path> > <path>`, and commit nothing.

The fix round is `git diff {{BASE}}..HEAD`. The review it answers is `{{PRIOR}}`. The message of
the last fix commit lists each finding of that review as fixed, follow-up or dropped, with the
reason for a drop. The old repository at `{{REFERENCE}}` is a read-only reference for how the
PDFs behave.

Read `CLAUDE.md` and the section "What blocks a pull request" of `docs/plans/README.md`.

Check these, and nothing else:

1. Each finding listed as fixed. For a finding that a run showed, rerun its command. The
   failure must be gone, and a test must fail when the fix is taken out. For a finding that
   quoted lines showed, read the corrected lines against the lines they conflicted with.
2. The fix diff itself. Look in the changed lines for anything that blocks by rules 1, 3 and 4
   of `docs/plans/README.md`. A finding under rule 2 found there is a `follow-up`, the first of
   the follow-ups. Rule 5 does not hold in a fix diff: a false sentence in the changed lines is
   a `follow-up`, whatever it states.
3. Scope. The fix round changes nothing that its findings do not need.

Raise no finding about code the fix diff does not touch. The pull request was reviewed at
{{BASE}}, and that review is closed.

Run tools from `.venv/bin`, for example `.venv/bin/python -m pytest <test>`. Prove each finding
with a command and its output, or with two quoted lines and their paths and line numbers.

Report first each finding listed as fixed, as closed or not closed, with the run or the quoted
lines that show it. Name any finding of the review that the commit message does not list. Then
report each finding in the fix diff with: a title; `blocks` with the number of the rule it
meets, 1, 3 or 4, or `follow-up`; the file and line; the command and its output, or the two quoted
lines; and the result the design or the data requires. No findings is a valid result. End with
a list of what you checked and of any file you changed and put back.

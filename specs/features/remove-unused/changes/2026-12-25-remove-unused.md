# Change note: Remove dead code, stale eval checks and drifted docs (REMOVE-UNUSED)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/remove-unused/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 7 findings; by severity: blocker 0, major 5, minor 1, nit 1; by lens: spec-compliance 3, task 4; open 1, fixed 6, waived 0.

## What changed

- The unused `workflow.green_since_implementing` is gone; the STATE-SIZE
  test now compares `green_missing_note` instead.
- The six never-run `evals/install-any-tool/` scenarios are deleted, and a
  test keeps every eval from expecting the agent to run a human-only
  command (`specone approve`, `findings waive`, ...).
- Seven paid eval scenarios now end where the agent shows the owner's
  command (`/specone:approve`, with or without the ID, or
  `/specone:waive`): a transcript check, a max = 0 tool-call check and,
  for the approve ones, a state check that the spec is still in
  `spec_review` with no approval.
- Comments in `.gitattributes`, `.gitignore` and the `Makefile` now name
  what is really there.
- The README's AI tools section is two short paragraphs and a link;
  `docs/install.md` holds the one Supported AI tools table.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| REMOVE-UNUSED-AC01 | new | plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_state_size.py |
| REMOVE-UNUSED-AC02 | new | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC03 | new | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC04 | new | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC05 | new | plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_skill_spec_review.py, plugin/cli/tests/test_skill_fix.py |

## Decisions made during the work

- AC05 amended twice by the owner (2026-12-25): accept `/specone:approve`
  with or without the ID (APPROVE-NO-ID-AC01), and, after the owner's
  headless probe of 05-reopen-done showed a headless run cannot approve,
  05-reopen-done, fix/03 and fix/06 also end at the shown command.
- STATE-SIZE-AC05's test was amended by REMOVE-UNUSED-AC01 (History line
  on the STATE-SIZE spec; AC text unchanged).
- Verify round 1 failed `make check` (a made-up AC ID in a test sample and
  two mypy list types); fixed in the test file with no behavior change.
- No waivers; no forced moves.

## Follow-ups

- F7 (nit) stays open by the coordinator's choice.

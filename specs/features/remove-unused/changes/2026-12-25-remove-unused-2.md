# Change note: Remove dead code, stale eval checks and drifted docs (REMOVE-UNUSED)

- Type: fix
- Date: 2026-12-25
- Spec: `specs/features/remove-unused/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 8 findings; by severity: blocker 0, major 5, minor 2, nit 1; by lens: spec-compliance 4, task 4; open 0, fixed 8, waived 0.

## What changed

- REMOVE-UNUSED-AC06 (added by this fix): the `evals/fix/03-ac-and-approval.toml`
  scenario covers SKILL-FIX-AC03 and now checks it. A hard `unchanged`
  check of `app/**` and `testsuite/**` and a `runs` check with no `red`
  run before the approval show that nothing is reproduced or changed
  before the owner approves. Its `covers` stays
  `["SKILL-FIX-AC02", "SKILL-FIX-AC03"]`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| REMOVE-UNUSED-AC01 | unchanged | plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_state_size.py |
| REMOVE-UNUSED-AC02 | unchanged | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC03 | unchanged | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC04 | unchanged | plugin/cli/tests/test_remove_unused.py |
| REMOVE-UNUSED-AC05 | unchanged | plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_skill_spec_review.py, plugin/cli/tests/test_skill_fix.py |
| REMOVE-UNUSED-AC06 | new | plugin/cli/tests/test_remove_unused.py, evals/fix/03-ac-and-approval.toml |

## Decisions made during the work

- The fix came from the earlier review's F7 (fix03-covers-ac03-without-check);
  the owner approved the AC06 amendment on 2026-12-25.
- Review F8 (the AC06 tests sat after the `__main__` guard) was fixed with no
  behavior change.
- No waivers; no forced moves.

## Follow-ups

- None.

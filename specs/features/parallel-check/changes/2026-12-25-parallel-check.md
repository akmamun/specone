# Change note: Two make check runs in one folder both pass (PARALLEL-CHECK)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/parallel-check/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 4 findings; by severity: blocker 0, major 0, minor 3, nit 1; by lens: spec-compliance 4; open 2, fixed 2, waived 0.

## What changed

CHECK-SPEED-BACK (owner-approved, v0.33) amended PARALLEL-CHECK-AC03. PARALLEL-CHECK-AC03 amended: CHECK-SPEED-BACK (owner-approved): make coverage runs the CLI and review tests in one par_tests.py queue, so a test failure in either suite skips every report; a CLI failure no longer skips only the review part.

The code for the amended text was built, tested and reviewed under CHECK-SPEED-BACK; this note closes PARALLEL-CHECK again on that work, with an end review and spec sync of this spec at the current ACs and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| PARALLEL-CHECK-AC01 | unchanged | plugin/cli/tests/test_parallel_check.py |
| PARALLEL-CHECK-AC02 | unchanged | plugin/cli/tests/test_parallel_check.py |
| PARALLEL-CHECK-AC03 | changed | plugin/cli/tests/test_parallel_check.py |

## Decisions made during the work

- The ACs changed through `specone amend` from CHECK-SPEED-BACK; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-

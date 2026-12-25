# Change note: release-eval keeps failed transcripts, names failed checks and runs scenarios in parallel (RELEASE-EVAL-DEBUG)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/release-eval-debug/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 4 findings; by severity: blocker 0, major 1, minor 1, nit 2; by lens: security 1, spec-compliance 3; open 1, fixed 3, waived 0.

## What changed

EVAL-FLAKY (owner-approved, v0.33) amended RELEASE-EVAL-DEBUG-AC01, RELEASE-EVAL-DEBUG-AC02. RELEASE-EVAL-DEBUG-AC01, RELEASE-EVAL-DEBUG-AC02 amended: EVAL-FLAKY (v0.33): AC01 the second runner call keeps transcripts in build/release-eval/rerun, the printed wall time sums both calls, and the transcript message names both folders and covers a `flaky` row; AC02 a FAIL row lists both runs' failed checks once each, a `flaky` row its first run's.

The code for the amended text was built, tested and reviewed under EVAL-FLAKY; this note closes RELEASE-EVAL-DEBUG again on that work, with an end review and spec sync of this spec at the current ACs and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| RELEASE-EVAL-DEBUG-AC01 | changed | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-DEBUG-AC02 | changed | plugin/cli/tests/test_release_eval.py |

## Decisions made during the work

- The ACs changed through `specone amend` from EVAL-FLAKY; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-

# Change note: release-eval re-runs a failed scenario once and reports flaky results (EVAL-FLAKY)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/eval-flaky/spec.md`
- Commit range: 0fad65b3..HEAD
- Review: 5 findings; by severity: blocker 0, major 0, minor 5, nit 0; by lens: spec-compliance 4, task 1; open 4, fixed 1, waived 0.

## What changed

- When a scenario fails in `make release-eval`, it runs once more in a second runner call. Only the failed scenarios run again, and their failed transcripts go to `build/release-eval/rerun`. If nothing failed, there is no second call.
- A scenario that fails and then passes reads `flaky` in the `### Evals` table. A `flaky` result is never a regression and never fails `make release-check`. A scenario that fails both times reads `FAIL`.
- The table header now says `1 run per scenario, a failed scenario run once more`.
- The wall time the run prints is the sum of both runner calls. It is printed even when a runner report is bad and the run stops.
- A `flaky` row lists the first run's failed checks. A `FAIL` row lists the failed checks of both runs.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| EVAL-FLAKY-AC01 | new | plugin/cli/tests/test_release_eval.py |
| EVAL-FLAKY-AC02 | new | plugin/cli/tests/test_release_eval.py |

## Decisions made during the work

- Task review F1 (minor): a bad runner report stopped the run before the wall time was printed. Fixed with a failing test first: the time is now printed before the error.
- RELEASE-EVAL-AC01, AC02 and RELEASE-EVAL-DEBUG-AC01, AC02 no longer match the code (review findings F2 to F5). This spec's Constraints name them for amendment. They are amended once, after this spec is done, so the owner approves RELEASE-EVAL a single time for both batch changes.
- No waivers and no forced moves.

## Follow-ups

- The owner approves the amended RELEASE-EVAL and RELEASE-EVAL-DEBUG.

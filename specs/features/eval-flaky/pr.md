feat(EVAL-FLAKY): release-eval re-runs a failed scenario once and reports flaky results

## What changed

- A failed scenario runs once more in a second runner call; its failed transcripts go to `build/release-eval/rerun`.
- Fail then pass reads `flaky`, which is never a regression and never fails `make release-check`. Fail twice reads `FAIL`.
- The printed wall time is the sum of both calls, and it is printed before a bad report stops the run.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| EVAL-FLAKY-AC01 | A failed scenario runs once more | plugin/cli/tests/test_release_eval.py |
| EVAL-FLAKY-AC02 | The table shows flaky results, which never count as regressions | plugin/cli/tests/test_release_eval.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=EVAL-FLAKY` | 2 | 2026-12-25T00:35:05Z |
| red (review F1 test) | `make -C ../.. test-spec SPEC=EVAL-FLAKY` | 2 | 2026-12-25T00:41:20Z |
| green | `make -C ../.. test-spec SPEC=EVAL-FLAKY` | 0 | 2026-12-25T00:43:34Z |

## Review

Review: 5 findings; by severity: blocker 0, major 0, minor 5, nit 0; by lens: spec-compliance 4, task 1; open 4, fixed 1, waived 0.

- F1 (minor, task 2.1, fixed): the wall time was not printed when a bad runner report stopped the run.
- F2 to F5 (minor, open): RELEASE-EVAL-AC01, AC02 and RELEASE-EVAL-DEBUG-AC01, AC02 describe the old behavior. They are amended after this spec, as its Constraints say; the owner then approves them again.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-eval-flaky.md](changes/2026-12-25-eval-flaky.md)

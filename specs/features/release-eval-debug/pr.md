feat(RELEASE-EVAL-DEBUG): release-eval keeps failed transcripts, names failed checks and runs scenarios in parallel

## What changed

EVAL-FLAKY (owner-approved, v0.33) amended RELEASE-EVAL-DEBUG-AC01, RELEASE-EVAL-DEBUG-AC02. RELEASE-EVAL-DEBUG-AC01, RELEASE-EVAL-DEBUG-AC02 amended: EVAL-FLAKY (v0.33): AC01 the second runner call keeps transcripts in build/release-eval/rerun, the printed wall time sums both calls, and the transcript message names both folders and covers a `flaky` row; AC02 a FAIL row lists both runs' failed checks once each, a `flaky` row its first run's.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| RELEASE-EVAL-DEBUG-AC01 | The runner keeps failed transcripts and runs 3 scenarios at once | `plugin/cli/tests/test_release_eval.py` |
| RELEASE-EVAL-DEBUG-AC02 | The table names the failed checks | `plugin/cli/tests/test_release_eval.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG` | 2 | 2026-12-24T19:06:01Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:47:21Z |

## Review

Review: 4 findings; by severity: blocker 0, major 1, minor 1, nit 2; by lens: security 1, spec-compliance 3; open 1, fixed 3, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-release-eval-debug-2.md](changes/2026-12-25-release-eval-debug-2.md)

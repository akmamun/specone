feat(RELEASE-EVAL): One paid eval run per release on the built dist, compared with the previous release

## What changed

EVAL-FLAKY and RELEASE-EVAL-DEBUG (owner-approved, v0.33) amended RELEASE-EVAL-AC01, RELEASE-EVAL-AC02, RELEASE-EVAL-AC03, RELEASE-EVAL-AC04. EVAL-FLAKY (with RELEASE-EVAL-DEBUG, v0.33): AC01 adds `--jobs 3 --keep-failed build/release-eval` and a second runner call on the failed scenarios only (`--keep-failed build/release-eval/rerun`); AC02 header names the re-run, adds the `Failed checks` column and the result `flaky`, and sums agent calls of re-run scenarios; AC03 `flaky` is never a regression and a previous `flaky` counts as a pass; AC04 either runner call's failures (cannot start, bad exit, wrong row count, not the expected JSON) leave CHANGELOG.md unchanged. Constraint and Glossary Regression updated; the non-goal "--jobs stays 1" removed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| RELEASE-EVAL-AC01 | changed | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC02 | changed | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC03 | changed | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC04 | changed | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC05 | unchanged | plugin/cli/tests/test_release_check.py, plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC06 | unchanged | plugin/cli/tests/test_release_eval.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=RELEASE-EVAL` | 2 | 2026-12-24T12:06:20Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:47:21Z (proven by EVAL-FLAKY) |

## Review

Review: no findings.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-release-eval.md](changes/2026-12-25-release-eval.md)

# Change note: One paid eval run per release on the built dist, compared with the previous release (RELEASE-EVAL)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/release-eval/spec.md`
- Commit range: 3eca7329..HEAD
- Review: no findings.

## What changed

EVAL-FLAKY and RELEASE-EVAL-DEBUG (owner-approved, v0.33) amended RELEASE-EVAL-AC01, RELEASE-EVAL-AC02, RELEASE-EVAL-AC03, RELEASE-EVAL-AC04. EVAL-FLAKY (with RELEASE-EVAL-DEBUG, v0.33): AC01 adds `--jobs 3 --keep-failed build/release-eval` and a second runner call on the failed scenarios only (`--keep-failed build/release-eval/rerun`); AC02 header names the re-run, adds the `Failed checks` column and the result `flaky`, and sums agent calls of re-run scenarios; AC03 `flaky` is never a regression and a previous `flaky` counts as a pass; AC04 either runner call's failures (cannot start, bad exit, wrong row count, not the expected JSON) leave CHANGELOG.md unchanged. Constraint and Glossary Regression updated; the non-goal "--jobs stays 1" removed.

The code for the amended text was built, tested and reviewed under EVAL-FLAKY; this note closes RELEASE-EVAL again on that work, with an end review of this spec at the current ACs, a spec sync and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| RELEASE-EVAL-AC01 | changed | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC02 | changed | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC03 | changed | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC04 | changed | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC05 | unchanged | plugin/cli/tests/test_release_check.py, plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC06 | unchanged | plugin/cli/tests/test_release_eval.py |

## Decisions made during the work

- The ACs changed through `specone amend` from EVAL-FLAKY; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-

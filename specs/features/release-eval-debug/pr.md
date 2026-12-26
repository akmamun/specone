fix(RELEASE-EVAL-DEBUG): a line break in a failed-check label becomes one space

## What changed

- RELEASE-EVAL-DEBUG-AC02 (changed by this fix): a line break in a failed-check label is written as one space in the `Failed checks` cell, so a label never ends the CHANGELOG Evals table row. A `|` is still written `\|`.
- The fold covers every line boundary `str.splitlines()` knows (`\r\n`, `\n`, `\r` and the rest), as the RELEASE-EVAL Constraints say (review F5 of this fix, and RELEASE-EVAL review F1, which only reworded the code comment and added a History line; AC text unchanged).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| RELEASE-EVAL-DEBUG-AC01 | The runner keeps failed transcripts and runs 3 scenarios at once | `plugin/cli/tests/test_release_eval.py` |
| RELEASE-EVAL-DEBUG-AC02 | The table names the failed checks | `plugin/cli/tests/test_release_eval.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG` | 2 | 2026-12-25T09:04:42Z |
| green | `make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG` | 0 | 2026-12-25T09:05:00Z |

## Review

Review: 5 findings; by severity: blocker 0, major 1, minor 1, nit 3; by lens: security 2, spec-compliance 3; open 0, fixed 5, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-release-eval-debug.md](changes/2026-12-26-release-eval-debug.md)

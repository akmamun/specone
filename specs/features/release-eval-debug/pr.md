fix(RELEASE-EVAL-DEBUG): a line break in a failed-check label becomes one space

## What changed

- RELEASE-EVAL-DEBUG-AC02: a line break in a failed-check label is written as one space in the `Failed checks` cell, so a label never ends the CHANGELOG Evals table row; a `|` is still written `\|`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| RELEASE-EVAL-DEBUG-AC01 | The runner keeps failed transcripts and runs 3 scenarios at once | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-DEBUG-AC02 | The table names the failed checks | plugin/cli/tests/test_release_eval.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG | 2 | 2026-12-25T08:53:17Z |
| green | make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG | 0 | 2026-12-25T08:55:54Z |
| red | make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG | 2 | 2026-12-25T09:04:42Z |
| green | make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG | 0 | 2026-12-25T09:05:00Z |

## Review

Review: 5 findings; by severity: blocker 0, major 1, minor 1, nit 3; by lens: security 2, spec-compliance 3; open 0, fixed 5, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-release-eval-debug-3.md](changes/2026-12-25-release-eval-debug-3.md)

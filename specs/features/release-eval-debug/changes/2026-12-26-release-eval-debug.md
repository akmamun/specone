# Change note: release-eval keeps failed transcripts, names failed checks and runs scenarios in parallel (RELEASE-EVAL-DEBUG)

- Type: fix
- Date: 2026-12-26
- Spec: `specs/features/release-eval-debug/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 5 findings; by severity: blocker 0, major 1, minor 1, nit 3; by lens: security 2, spec-compliance 3; open 0, fixed 5, waived 0.

## What changed

- RELEASE-EVAL-DEBUG-AC02 (changed by this fix): a line break in a failed-check label is written as one space in the `Failed checks` cell, so a label never ends the CHANGELOG Evals table row. A `|` is still written `\|`.
- The fold covers every line boundary `str.splitlines()` knows (`\r\n`, `\n`, `\r` and the rest), as the RELEASE-EVAL Constraints say (review F5 of this fix, and RELEASE-EVAL review F1, which only reworded the code comment and added a History line; AC text unchanged).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| RELEASE-EVAL-DEBUG-AC01 | unchanged | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-DEBUG-AC02 | changed | plugin/cli/tests/test_release_eval.py |

## Decisions made during the work

- The fix came from the earlier review's F1 (table-label-newline-not-escaped); the owner (akmamun) approved the AC02 amendment on 2026-12-25.
- This note replaces the unfinished close of 2026-12-25 (changes/2026-12-25-release-eval-debug-3.md); changes/2026-12-25-release-eval-debug-2.md (the EVAL-FLAKY amendment) stays as written.
- No waivers.
- No forced moves.

## Follow-ups

-

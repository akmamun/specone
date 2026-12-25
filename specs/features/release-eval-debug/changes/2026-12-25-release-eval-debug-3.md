# Change note: release-eval keeps failed transcripts, names failed checks and runs scenarios in parallel (RELEASE-EVAL-DEBUG)

- Type: fix
- Date: 2026-12-25
- Spec: `specs/features/release-eval-debug/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 5 findings; by severity: blocker 0, major 1, minor 1, nit 3; by lens: security 2, spec-compliance 3; open 0, fixed 5, waived 0.

## What changed

- RELEASE-EVAL-DEBUG-AC02 (changed by this fix): a line break in a failed-check
  label (`\r\n`, `\n`, `\r` or any other line boundary) is written as one
  space in the `Failed checks` cell, so a label never ends the CHANGELOG
  Evals table row. A `|` is still written `\|`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| RELEASE-EVAL-DEBUG-AC01 | unchanged | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-DEBUG-AC02 | changed | plugin/cli/tests/test_release_eval.py |

## Decisions made during the work

- The fix came from the earlier review's F1 (table-label-newline-not-escaped);
  the owner approved the AC02 amendment on 2026-12-25.
- Review F5: the fold covers every line boundary `str.splitlines` knows, not
  only `\r\n`, `\n` and `\r`.
- No waivers; no forced moves.

## Follow-ups

- None.

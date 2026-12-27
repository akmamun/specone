fix(RELEASE-EVAL): Constraints name every line boundary the Failed checks cell folds

## What changed

Review finding F1: the `Failed checks` cell folds every `str.splitlines()` boundary into one space, wider than the three RELEASE-EVAL-DEBUG-AC02 names. The behavior stays; the RELEASE-EVAL Constraints, the `LINE_BREAK` comment and the RELEASE-EVAL-DEBUG History now say so. No AC text changed.

## Acceptance criteria

All six ACs unchanged; tests in `plugin/cli/tests/test_release_eval.py` and `plugin/cli/tests/test_release_check.py`.

## Tests

- Verify: `make -C ../.. check` exit 0, recorded by `specone testrun --phase verify`; `make -C ../.. test-spec SPEC=RELEASE-EVAL` exit 0.
- `specone validate RELEASE-EVAL --require-tests`: 0 errors.

## Review

1 finding (minor, spec-compliance), fixed; 0 open, 0 waived. Spec sync clean.

## Change note

`specs/features/release-eval/changes/2026-12-26-release-eval.md`

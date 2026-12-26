# Change note: One paid eval run per release on the built dist, compared with the previous release (RELEASE-EVAL)

- Type: fix
- Date: 2026-12-26
- Spec: `specs/features/release-eval/spec.md`
- Commit range: 7ca9e0cf..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

Review finding F1 (minor, spec-compliance): the `Failed checks` cell folds every line boundary `str.splitlines()` knows into one space, while RELEASE-EVAL-DEBUG-AC02 names only `\r\n`, `\n` and `\r`. The behavior stays as it is (the table is read back with `splitlines()`, so any of those boundaries would end the row). The RELEASE-EVAL Constraints now name the full set, the `LINE_BREAK` comment in `scripts/release_eval.py` points to both specs, and the RELEASE-EVAL-DEBUG History records it. No AC text changed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| RELEASE-EVAL-AC01 | unchanged | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC02 | unchanged | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC03 | unchanged | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC04 | unchanged | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC05 | unchanged | plugin/cli/tests/test_release_check.py, plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-AC06 | unchanged | plugin/cli/tests/test_release_eval.py |

## Decisions made during the work

- F1 was fixed in the docs (Constraints, code comment, History), not in code: the wider set is correct and the approved AC lines stay frozen.
- No waivers and no forced moves.
- Verify: one recorded run of `make -C ../.. check` (exit 0) and `specone validate --require-tests` (0 errors).

## Follow-ups

- None.

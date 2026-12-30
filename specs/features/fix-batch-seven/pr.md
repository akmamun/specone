fix(FIX-BATCH-SEVEN): fix the setup commit line, review sync and Codex check

## What changed

- FIX-BATCH-SEVEN-AC01: the `git add` line at the end of setup names every setup file that is not committed yet, also when an earlier `specone init` wrote it. It leaves out files git ignores, a team's own files, older workflows, and skills or Codex roles someone edited.
- FIX-BATCH-SEVEN-AC02: the team submodule guide also commits the Codex guard and the seven Codex roles.
- FIX-BATCH-SEVEN-AC03: the review step follows the spec sync also when it reuses a review or has nothing to review.
- FIX-BATCH-SEVEN-AC04: the owner's live Codex check fails a needless "go on?" question and a run with no spec sync of the verified code.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FIX-BATCH-SEVEN-AC01 | The commit line names every setup file not committed yet | `plugin/cli/tests/test_fix_batch_seven.py` |
| FIX-BATCH-SEVEN-AC02 | The team guide commits the Codex files | `plugin/cli/tests/test_fix_batch_seven.py` |
| FIX-BATCH-SEVEN-AC03 | The review step never jumps past the spec sync | `plugin/cli/tests/test_fix_batch_seven.py` |
| FIX-BATCH-SEVEN-AC04 | The Codex live check fails a needless question and a missing sync | `plugin/cli/tests/test_fix_batch_seven.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=FIX-BATCH-SEVEN` | 2 | 2026-12-30T07:02:35Z (44.7 s) |
| green | `make -C ../.. test-spec SPEC=FIX-BATCH-SEVEN` | 0 | 2026-12-30T07:03:21Z (45.2 s) |

The verify run is in `state.json`.

## Review

Review: 9 findings; by severity: blocker 0, major 0, minor 7, nit 2; by lens: security 2, spec-compliance 7; open 0, fixed 9, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-30-fix-batch-seven.md](changes/2026-12-30-fix-batch-seven.md)

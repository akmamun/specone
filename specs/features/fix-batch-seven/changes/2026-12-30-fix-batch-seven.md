# Change note: Fix the setup commit line, review sync and Codex check from the v0.34 review (FIX-BATCH-SEVEN)

- Type: fix
- Date: 2026-12-30
- Spec: `specs/features/fix-batch-seven/spec.md`
- Commit range: c9cb443cd..HEAD
- Review: 9 findings; by severity: blocker 0, major 0, minor 7, nit 2; by lens: security 2, spec-compliance 7; open 0, fixed 9, waived 0.

## What changed

- FIX-BATCH-SEVEN-AC01: the `git add` line at the end of setup names every setup file that is not committed yet, also when an earlier `specone init` wrote it. It leaves out files git ignores, a team's own files, older workflows, and skills or Codex roles someone edited.
- FIX-BATCH-SEVEN-AC02: the team submodule guide also commits the Codex guard and the seven Codex roles.
- FIX-BATCH-SEVEN-AC03: the review step follows the spec sync also when it reuses a review or has nothing to review.
- FIX-BATCH-SEVEN-AC04: the owner's live Codex check fails a needless "go on?" question and a run with no spec sync of the verified code.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| FIX-BATCH-SEVEN-AC01 | new | `plugin/cli/tests/test_fix_batch_seven.py` |
| FIX-BATCH-SEVEN-AC02 | new | `plugin/cli/tests/test_fix_batch_seven.py` |
| FIX-BATCH-SEVEN-AC03 | new | `plugin/cli/tests/test_fix_batch_seven.py` |
| FIX-BATCH-SEVEN-AC04 | new | `plugin/cli/tests/test_fix_batch_seven.py` |

## Decisions made during the work

- AC01 was amended on 2026-12-30 with the owner's approval: a skill or Codex role that someone edited after init wrote it stays out of the line.
- Tests of SCHEDULED-AUDIT-AC01, FLOW-SHIP-AC03, STATE-MERGE-AC04 and CLI-INIT-AC03 now expect an uncommitted setup file on a later run. Their AC texts stay the same.
- `skill-releases.json` got the v0.34.0 skill hashes. Without them an upgrade would report the changed review skill as a conflict.
- Waivers: none. Forced moves: none.

## Follow-ups

- Not tested: a real Codex session. The scorer of AC04 is tested offline only.

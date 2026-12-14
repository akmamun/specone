# Change note: Small fixes and improvements found while building v0.22.0 (FIX-BATCH-TWO)

- Type: feature
- Date: 2026-12-14
- Spec: `specs/features/fix-batch-two/spec.md`
- Commit range: 01302d2..HEAD

## What changed

- `specone testrun --skip-proven` with a phase other than `verify` is refused (exit 2) before any "no test command" error, and records nothing.
- No skill (plugin or portable copy) splits an inline code span across lines, so every shown command can be copied whole; a test checks all 22 copies. 30 split spans were joined; the words are unchanged.
- The `specone.testrun/1` schema requires exactly one shape: a `run`, or `skipped` with `proof`. The repo's test schema checker supports `oneOf`.
- Test-only: the HARDENING-AC03 tests run once (shared review helpers live in a helper base class), and the NEXT-HINT "in Claude Code" check reads only the closing Next rule sentence.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| FIX-BATCH-TWO-AC01 | new | `plugin/cli/tests/test_fix_batch_two.py` |
| FIX-BATCH-TWO-AC02 | new | `plugin/cli/tests/test_fix_batch_two.py` |
| FIX-BATCH-TWO-AC03 | new | `plugin/cli/tests/test_fix_batch_two.py` |
| FIX-BATCH-TWO-AC04 | new | `plugin/cli/tests/test_fix_batch_two.py` |
| FIX-BATCH-TWO-AC05 | new | `plugin/cli/tests/test_fix_batch_two.py` |

## Decisions made during the work

- Owner (akmamun), 2026-12-14: v0.23.0 holds FIX-BATCH-TWO only; the six approved feature specs stay on hold under the feature freeze.
- The plan check found split code spans in all 11 skills, not only done; AC02's every-skill test required fixing all 22 copies.
- "Restore a file deleted from a placed skill folder" was dropped before approval: a changed copy is a conflict and is never overwritten (INSTALL-ANY-TOOL), checked in code.
- Two minor review findings stay open: `CLOSING_START` duplication (fixed in the test file; the finding points at the unchanged module) and `plugin/cli/ARCHITECTURE.md` still listing the schema keywords without `oneOf` (outside this change).
- No waivers and no forced moves.

## Follow-ups

- Update `plugin/cli/ARCHITECTURE.md`'s schema keyword list (`oneOf`, `minLength`, `pattern`).

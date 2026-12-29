# Change note: Fix the small CLI and skill bugs from the 2026-12-28 review (FIX-BATCH-SIX)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/fix-batch-six/spec.md`
- Commit range: a156a05a..feat/fix-batch-six (merge base with main; the branch also holds the rest of v0.34)
- Review: 3 findings; by severity: blocker 0, major 0, minor 3, nit 0; by lens: security 1, spec-compliance 2; open 0, fixed 3, waived 0.

## What changed

- FIX-BATCH-SIX-AC01: the `spec` and `fix` skill descriptions are quoted, so their front matter is valid YAML and Claude Code can pick the skills on its own. The portable `specone-spec` and `specone-fix` copies were regenerated.
- FIX-BATCH-SIX-AC02: a failed `specone new` removes the files it wrote and its folder, so the ID can be used again.
- FIX-BATCH-SIX-AC03: `specone audit waive` reads and writes the waiver file under a lock, so two waives at once keep both waivers. When `.specone` or `.specone/state` is a symlink to a folder outside the project, the waive stops with an error and writes no file.
- FIX-BATCH-SIX-AC04: the umask is read once at import, so writing a state file never sets it to 0.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| FIX-BATCH-SIX-AC01 | new | `plugin/cli/tests/test_fix_batch_six.py` |
| FIX-BATCH-SIX-AC02 | new | `plugin/cli/tests/test_fix_batch_six.py` |
| FIX-BATCH-SIX-AC03 | new (amended once) | `plugin/cli/tests/test_fix_batch_six.py` |
| FIX-BATCH-SIX-AC04 | new | `plugin/cli/tests/test_fix_batch_six.py` |

## Decisions made during the work

- Review round 1 found a threaded test that leaked stdout and a waiver lock that could land outside the project; both were fixed, and round 2 was clean.
- A review of the amended AC03 found that only the `.specone` symlink case had a test (minor); a test for the `.specone/state` case was added (test only, no behavior change).
- Spec sync found that the refusal outside the project had no AC. The owner chose to change the spec: AC03 was amended and approved again. The move back to reviewing was marked no behavior change, because the code did not change.
- Verify ran `make check` from a clone whose path has no space (DEV-PORTABLE makes `make` refuse this checkout's path). Waivers: none. Forced moves: none.

## Follow-ups

- None.

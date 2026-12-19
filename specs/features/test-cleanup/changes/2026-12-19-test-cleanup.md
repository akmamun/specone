# Change note: Robust temp folder cleanup in the test suite (TEST-CLEANUP)

- Type: fix
- Date: 2026-12-19
- Spec: `specs/features/test-cleanup/spec.md`
- Commit range: main..feat/test-cleanup

## What changed

- `git_env()` turns off git's background work in tests (`gc.auto=0`, `maintenance.auto=false`, `core.fsmonitor=false`).
- `rmtree_force()` retries once when a folder is "not empty" during removal; a second failure names the folder and the files left.
- The temp git repositories in `test_dist.py` are removed with `rmtree_force()`, and the direct git calls in `test_approve_no_id.py`, `test_hardening.py` and `test_windows.py` use `git_env()`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| TEST-CLEANUP-AC01 | new | `plugin/cli/tests/test_test_cleanup.py` |

## Decisions made during the work

- Owner, 2026-12-19: fix the flaky cleanup in v0.28.0.
- Review: 3 minor (a test overwrote the new git setting, a line-based check, one needless folder change), all fixed; the helper test now parses the code. Security: no findings.

## Follow-ups

- If the error appears again, its message now names the files left, which shows what was still writing.

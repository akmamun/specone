# Change note: The secret guard reads Windows paths like POSIX ones (GUARD-WINDOWS)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/guard-windows/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 8 findings; by severity: blocker 0, major 2, minor 6, nit 0; by lens: security 2, spec-compliance 2, task 4; open 3, fixed 5, waived 0.

## What changed

CI-WINDOWS-PR (owner-approved, v0.33) amended GUARD-WINDOWS-AC03. GUARD-WINDOWS-AC03 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

The code for the amended text was built, tested and reviewed under CI-WINDOWS-PR; this note closes GUARD-WINDOWS again on that work, with an end review and spec sync of this spec at the current ACs and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-WINDOWS-AC01 | unchanged | plugin/cli/tests/test_guard_windows.py |
| GUARD-WINDOWS-AC02 | unchanged | plugin/cli/tests/test_guard_windows.py |
| GUARD-WINDOWS-AC03 | changed | plugin/cli/tests/test_ci_cache.py, plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_ci_speed.py, plugin/cli/tests/test_ci_windows_pr.py, plugin/cli/tests/test_guard_windows.py |

## Decisions made during the work

- The ACs changed through `specone amend` from CI-WINDOWS-PR; the owner (akmamun) re-approved them on 2026-12-25.
- No waivers and no forced moves.

## Follow-ups

-

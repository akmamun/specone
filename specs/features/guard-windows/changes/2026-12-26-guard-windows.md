# Change note: The secret guard reads Windows paths like POSIX ones (GUARD-WINDOWS)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/guard-windows/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 12 findings; by severity: blocker 0, major 4, minor 8, nit 0; by lens: security 4, spec-compliance 4, task 4; open 0, fixed 12, waived 0.

## What changed

The end review after the CI-WINDOWS-PR amendment found gaps in how the guard reads a PowerShell command. They are fixed, with no AC text changed:

- Backtick escapes are read as PowerShell reads them, so `` .`env `` names `.env` and is refused (F8). Where PowerShell 5.1 and 7 differ, the guard keeps the reading that can name a file.
- An escaped quote is a plain character and never joins the words around it into one (F10).
- A backslash is a path separator, never an escape, so `Get-Content x\ .env` names `.env` and is refused (F11). The Constraints now describe this safer reading (F12).
- The escape tests name AC01, and the AC03 tests check each matrix entry and the pull request run (F6, F7, F9).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-WINDOWS-AC01 | unchanged | plugin/cli/tests/test_guard_windows.py |
| GUARD-WINDOWS-AC02 | unchanged | plugin/cli/tests/test_guard_windows.py |
| GUARD-WINDOWS-AC03 | unchanged | plugin/cli/tests/test_ci_cache.py, plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_ci_speed.py, plugin/cli/tests/test_ci_windows_pr.py, plugin/cli/tests/test_guard_windows.py |

## Decisions made during the work

- The review round limit was reached with F12 open. The owner (akmamun) allowed one more fix round, and F12 was fixed with Constraints and History lines only.
- No waivers and no forced moves.

## Follow-ups

-

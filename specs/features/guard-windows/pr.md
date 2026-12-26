feat(GUARD-WINDOWS): The secret guard reads Windows paths like POSIX ones

## What changed

The guard now reads a PowerShell command the way PowerShell does, so an escape cannot hide a secret path. Backtick escapes are read as PowerShell reads them (F8). An escaped quote never joins words (F10). A backslash is a path separator, never an escape, so `Get-Content x\ .env` is refused (F11, F12). The escape tests name AC01, and the AC03 tests check each matrix entry and the pull request run (F6, F7, F9). No AC text changed.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-WINDOWS-AC01 | Drive paths are absolute paths | `plugin/cli/tests/test_guard_windows.py` |
| GUARD-WINDOWS-AC02 | Backslash and slash paths match | `plugin/cli/tests/test_guard_windows.py` |
| GUARD-WINDOWS-AC03 | A manual CI run tests every OS | `plugin/cli/tests/test_ci_cache.py`, `plugin/cli/tests/test_ci_fast.py`, `plugin/cli/tests/test_ci_speed.py`, `plugin/cli/tests/test_ci_windows_pr.py`, `plugin/cli/tests/test_guard_windows.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=GUARD-WINDOWS` | 2 | 2026-12-26T01:39:03Z |
| green | `make -C ../.. test` | 0 | 2026-12-26T05:24:01Z |

## Review

Review: 12 findings; by severity: blocker 0, major 4, minor 8, nit 0; by lens: security 4, spec-compliance 4, task 4; open 0, fixed 12, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-guard-windows.md](changes/2026-12-26-guard-windows.md)

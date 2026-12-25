feat(GUARD-WINDOWS): The secret guard reads Windows paths like POSIX ones

## What changed

CI-WINDOWS-PR (owner-approved, v0.33) amended GUARD-WINDOWS-AC03. GUARD-WINDOWS-AC03 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-WINDOWS-AC01 | Drive paths are absolute paths | `plugin/cli/tests/test_guard_windows.py` |
| GUARD-WINDOWS-AC02 | Backslash and slash paths match | `plugin/cli/tests/test_guard_windows.py` |
| GUARD-WINDOWS-AC03 | A manual CI run tests every OS | `plugin/cli/tests/test_ci_cache.py`, `plugin/cli/tests/test_ci_fast.py`, `plugin/cli/tests/test_ci_speed.py`, `plugin/cli/tests/test_ci_windows_pr.py`, `plugin/cli/tests/test_guard_windows.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=GUARD-WINDOWS` | 2 | 2026-12-24T15:24:53Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:32:57Z |

## Review

Review: 8 findings; by severity: blocker 0, major 2, minor 6, nit 0; by lens: security 2, spec-compliance 2, task 4; open 3, fixed 5, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-guard-windows.md](changes/2026-12-25-guard-windows.md)

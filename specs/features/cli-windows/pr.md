feat(CLI-WINDOWS): specone runs and is tested on Windows and macOS

## What changed

CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved, v0.33) amended CLI-WINDOWS-AC03. CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

Gap audit (2026-12-25): the non-goal now says `review-smoke` stays Linux only, as REVIEW-SMOKE-MAC made it, and the REVIEW-SMOKE-MAC amend line in History names CLI-WINDOWS-AC03. No code change.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CLI-WINDOWS-AC01 | unchanged | - |
| CLI-WINDOWS-AC02 | unchanged | plugin/cli/tests/__init__.py, plugin/cli/tests/test_remove_unused.py, review/tests/__init__.py |
| CLI-WINDOWS-AC03 | changed | plugin/cli/tests/support.py, review/tests/support/real_specone.py |
| CLI-WINDOWS-AC04 | unchanged | - |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `PYTHONPATH=src python3 -m unittest tests.test_windows` | 1 | 2026-12-06T20:05:44Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:32:57Z (proven by CI-WINDOWS-PR) |
| verify | `make -C ../.. check` | 0 | 2026-12-25 (this build, at the final HEAD) |

## Review

Review: no findings.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-cli-windows.md](changes/2026-12-25-cli-windows.md)

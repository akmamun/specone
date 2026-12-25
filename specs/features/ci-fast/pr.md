feat(CI-FAST): Faster CI with no duplicate runs

## What changed

CI-QUEUE-LINUX (owner-approved, v0.33) amended CI-FAST-AC03. CI-QUEUE-LINUX (owner-approved): ci.yml also runs on a push to main, for the real macOS tests.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-FAST-AC01 | unchanged | plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_windows.py |
| CI-FAST-AC02 | unchanged | plugin/cli/tests/test_ci_fast.py |
| CI-FAST-AC03 | changed | plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_dist.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-18T16:39:08Z |
| green | `make -C ../.. check` | 0 | 2026-12-24T19:59:39Z (proven by CI-QUEUE-LINUX) |

## Review

Review: no findings.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-ci-fast.md](changes/2026-12-25-ci-fast.md)

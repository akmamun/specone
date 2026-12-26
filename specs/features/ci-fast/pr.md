feat(CI-FAST): Faster CI with no duplicate runs

## What changed

CI-QUEUE-LINUX (owner-approved, v0.33) amended CI-FAST-AC03: ci.yml also runs on a push to main, for the real macOS tests. CI-SPEED (owner-approved) amended CI-FAST-AC01 and AC02 to drop the removed `changes` job. The review fixes F2 and F3 made the spec text match the amended AC03. Behavior unchanged.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-FAST-AC01 | The OS jobs run the tests in parallel | plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_windows.py |
| CI-FAST-AC02 | pip downloads are cached | plugin/cli/tests/test_ci_fast.py |
| CI-FAST-AC03 | CI runs on pull requests, the merge queue, pushes to main and manual runs | plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_dist.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-18T16:39:08Z |
| green | `make -C ../.. test` | 0 | 2026-12-26T02:05:45Z |
| verify | `make -C ../.. check` (through the slot gate) | 0 | 2026-12-26T07:04:05Z |

## Review

Review: 3 findings; by severity: blocker 0, major 0, minor 3, nit 0; by lens: spec-compliance 3; open 0, fixed 3, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-ci-fast.md](changes/2026-12-26-ci-fast.md)

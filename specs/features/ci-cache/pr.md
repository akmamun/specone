feat(CI-CACHE): Warm the pip cache on main

## What changed

CI-QUEUE-LINUX (owner-approved, v0.33) amended CI-CACHE-AC01. CI-CACHE-AC01 amended: CI-QUEUE-LINUX (owner-approved): ci.yml also runs on a push to main, for the real macOS tests.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-CACHE-AC01 | A cache-only workflow on main | `plugin/cli/tests/test_ci_cache.py` |
| CI-CACHE-AC02 | The warm job saves the keys CI restores | `plugin/cli/tests/test_ci_cache.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-19T08:23:35Z |
| green | `make -C ../.. check` | 0 | 2026-12-24T19:59:39Z |

## Review

Review: 2 findings; by severity: blocker 0, major 0, minor 1, nit 1; by lens: spec-compliance 2; open 2, fixed 0, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-ci-cache.md](changes/2026-12-25-ci-cache.md)

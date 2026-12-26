feat(CI-CACHE): Warm the pip cache on main

## What changed

CI-QUEUE-LINUX (owner-approved, v0.33) amended CI-CACHE-AC01: `ci.yml` also runs on a push to `main`, for the real macOS tests.

The code for the amended text was built, tested and reviewed under CI-QUEUE-LINUX. Review fix F3 (shared with CI-FAST F3 and CI-QUEUE-MACOS F6) made the CI-FAST Precondition say that a direct push to `main` is tested by CI after it lands, as the amended AC says; AC text and behavior unchanged. This note closes CI-CACHE again with an end review at the current ACs, a spec sync and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-CACHE-AC01 | A cache-only workflow on main | `plugin/cli/tests/test_ci_cache.py` |
| CI-CACHE-AC02 | The warm job saves the keys CI restores | `plugin/cli/tests/test_ci_cache.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-19T08:23:35Z |
| green | `make -C ../.. test` | 0 | 2026-12-26T02:05:45Z |

## Review

Review: 3 findings; by severity: blocker 0, major 0, minor 2, nit 1; by lens: spec-compliance 3; open 1, fixed 2, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-ci-cache.md](changes/2026-12-26-ci-cache.md)

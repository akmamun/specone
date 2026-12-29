feat(CI-CACHE): Warm the pip cache on main

## What changed

- CI-CACHE-AC01, CI-CACHE-AC02: `cache-warm.yml` has no macOS entry any more. It warms the pip cache for Ubuntu (Python 3.11 and 3.15) and Windows (3.11).
- Why: the macOS steps of `ci.yml` run only on a push to `main` and on a manual run, and that job saves its own cache. The extra macOS job took a runner from the `os-tests (macos-latest)` run that a release needs (DEV-PORTABLE-AC03).

Known limits:

- Not tested: the workflow on a real GitHub runner. The tests compare `cache-warm.yml` with `ci.yml`. Whether the macOS runner starts sooner is unknown until the next push to `main`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-CACHE-AC01 | A cache-only workflow on main | `plugin/cli/tests/test_ci_cache.py` |
| CI-CACHE-AC02 | The warm job saves the keys CI restores | `plugin/cli/tests/test_ci_cache.py` |

## Red and green

The last red and green runs of this round; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CI-CACHE` | 2 | 2026-12-29T11:52:39Z (2.5 s) |
| green | `make -C ../.. test-spec SPEC=CI-CACHE` | 0 | 2026-12-29T11:52:43Z (1.5 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 5 findings; by severity: blocker 0, major 0, minor 2, nit 3; by lens: spec-compliance 5; open 0, fixed 5, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-29-ci-cache.md](changes/2026-12-29-ci-cache.md)

feat(CI-CACHE): warm the pip cache on main

## What changed

A new cache-only workflow, `.github/workflows/cache-warm.yml`, runs on push to `main` (and on manual dispatch). It installs the hashed development tools once for each Python setup `ci.yml` caches (Linux 3.11 and 3.15, macOS 3.11, Windows 3.11), so the pip cache is saved on `main`, where every pull request and merge-queue run can restore it. It runs no tests or lint; `ci.yml` is unchanged. A test keeps the warm matrix equal to the setups `ci.yml` caches.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-CACHE-AC01 | A cache-only workflow on main | `plugin/cli/tests/test_ci_cache.py` |
| CI-CACHE-AC02 | The warm job saves the keys CI restores | `plugin/cli/tests/test_ci_cache.py` |

## Red and green

| Phase | Command | Exit code |
|---|---|---|
| red | `make -C ../.. test` | 2 (only `test_ci_cache` failed, on assertions) |
| green | `make -C ../.. test` | 0 (115 modules, 3475 tests) |

## Review

Findings: 1 major, 2 minor (all spec-compliance); 0 security. Fixed: 2; open: 1 (F3, fixed in the code but outside the re-review's scope); waived: 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-ci-cache.md](changes/2026-12-19-ci-cache.md)

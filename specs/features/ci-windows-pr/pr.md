feat(CI-WINDOWS-PR): Windows tests on every pull request

## What changed

- Every pull request to `main` runs both Windows shards for real (`--jobs 8 --shard K/2`), with no path filter, so a Windows-only failure shows before the pull request is queued.
- `os-tests (macos-latest)` still reports from Linux with its steps skipped on a pull request and in the merge queue; `mass` still skips its steps on a pull request; the required checks are unchanged.
- The `os-tests` and `mass` comments and CONTRIBUTING say a pull request runs lint, types, the Linux tests and the Windows tests; the manual run is for macOS.
- Owner-accepted cost: a pull request run takes as long as Windows shard 1 (about 6.3 to 9.3 min).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-WINDOWS-PR-AC01 | A pull request runs both Windows shards | plugin/cli/tests/test_ci_windows_pr.py, test_ci_queue_linux.py, test_ci_queue_macos.py, test_ci_docs_fast.py, test_ci_speed.py, test_ci_hygiene.py, test_ci_cache.py, test_upgrade_release.py |
| CI-WINDOWS-PR-AC02 | The docs say a pull request runs Windows | plugin/cli/tests/test_ci_windows_pr.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CI-WINDOWS-PR` | 2 | 1.9 s |
| green | `make -C ../.. test-spec SPEC=CI-WINDOWS-PR` | 0 | 1.7 s |
| green (review fixes, no behavior change) | `make -C ../.. test-spec SPEC=CI-WINDOWS-PR` | 0 | 3.7 s |

## Review

Review: 6 findings; by severity: blocker 0, major 0, minor 3, nit 3; by lens: spec-compliance 6; open 0, fixed 6, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-ci-windows-pr.md](changes/2026-12-25-ci-windows-pr.md)

feat(CI-QUEUE-LINUX): The merge queue runs the macOS check on Linux; real macOS runs on main

## What changed

- In the merge queue, `os-tests (macos-latest)` runs on `ubuntu-latest` with its steps skipped, so the required check reports in seconds and never waits for a macOS runner.
- `ci.yml` runs on every push to `main` (whole workflow); the real macOS tests run there and on the manual run.
- Windows shards, `check` and `mass` run in the queue as before; the 6 required checks are unchanged.
- `ci.yml` comments and CONTRIBUTING say where macOS runs, the residual risk (a macOS-only failure is first seen on `main`), and that a release waits for the push run's macOS check.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-QUEUE-LINUX-AC01 | CI runs on a push to main | plugin/cli/tests/test_ci_queue_linux.py, test_ci_fast.py, test_ci_cache.py, test_ci_speed.py, test_upgrade_release.py |
| CI-QUEUE-LINUX-AC02 | The macOS entry runs on Linux in the merge queue only | plugin/cli/tests/test_ci_queue_linux.py, test_ci_queue_macos.py, test_ci_hygiene.py, test_ci_speed.py, test_ci_docs_fast.py, test_ci_fast.py, test_fetch_release_tag.py |
| CI-QUEUE-LINUX-AC03 | The docs say where macOS runs | plugin/cli/tests/test_ci_queue_linux.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CI-QUEUE-LINUX` | 2 | 8.6 s |
| green | `make -C ../.. test-spec SPEC=CI-QUEUE-LINUX` | 0 | 6.8 s |

## Review

Review: 2 findings; by severity: blocker 0, major 1, minor 1, nit 0; by lens: spec-compliance 1, task 1; open 1, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-ci-queue-linux.md](changes/2026-12-25-ci-queue-linux.md)

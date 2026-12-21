fix(CI-QUEUE-MACOS): the merge queue runs the macOS check on Linux

## What changed

- `.github/workflows/ci.yml`: in merge-queue runs only, the `os-tests (macos-latest)` job runs on `ubuntu-latest`, so the required check reports without waiting for a macOS runner. Pull requests still run the tests on macOS and Windows.
- The CI-FAST-AC01 and CI-CACHE-AC02 tests accept this one `runs-on` expression and still fail on any other (History lines; AC text unchanged).
- Also on this branch: the `docs/PROGRESS.md` update after the v0.30.0 release.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-QUEUE-MACOS-AC01 | The merge queue runs the macOS check on Linux | plugin/cli/tests/test_ci_queue_macos.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T17:44:26Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T17:49:23Z |
| verify | `make -C ../.. check` | 0 | 2026-12-21T17:54:06Z |

## Review

5 findings: 1 blocker, 2 minor, 2 nit (security 1, spec-compliance 4). Open 0, fixed 5, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-ci-queue-macos.md](changes/2026-12-22-ci-queue-macos.md)

# Change note: The merge queue does not wait on macOS runners (CI-QUEUE-MACOS)

- Spec: specs/features/ci-queue-macos/spec.md
- Date: 2026-12-22
- Type: fix
- Commits: 2e5b1cd3..HEAD on feat/ci-queue-macos

## What changed

- AC01: in `.github/workflows/ci.yml`, the `os-tests` job's `runs-on` is `ubuntu-latest` only when the event is `merge_group` and the matrix OS is `macos-latest`, else the matrix OS. The matrix still lists macOS and Windows, so the required `os-tests (macos-latest)` check still reports in the merge queue, from a Linux runner; pull requests still run on macOS and Windows. A job comment gives the reason and the residual risk.
- The CI-FAST-AC01 and CI-CACHE-AC02 tests read `runs-on` too strictly: they now accept this one expression (CI-CACHE counts both runners; Linux with Python 3.11 is already cached by `check`) and still fail on any other. History lines on both specs; their AC text is unchanged.

## Why

During the v0.30.0 release the merge queue's macOS job twice waited 15 minutes for a GitHub macOS runner, was cancelled without running a test and dropped the pull request from the queue. Branch protection requires `os-tests (macos-latest)`, so the job cannot be left out of the queue (review F2 of the first design, which excluded it); AC01 was changed and approved again.

## Review

5 findings (1 blocker, 2 minor, 2 nit), all fixed, none waived: the required check would never report with the first design (exclude), the residual risk wording, a test parser gap and two test-strength points.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-QUEUE-MACOS-AC01 | The merge queue runs the macOS check on Linux | plugin/cli/tests/test_ci_queue_macos.py |

## Runs

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T17:31:38Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T17:36:40Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T17:44:26Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T17:49:23Z |
| verify | `make -C ../.. check` | 0 | 2026-12-21T17:54:06Z |

The first red and green pair proved the first design (exclude), which review F2 found would leave a required check unreported; AC01 was rewritten and approved again, then the second pair proved it.

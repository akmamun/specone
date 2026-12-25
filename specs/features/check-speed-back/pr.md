feat(CHECK-SPEED-BACK): one coverage queue for both suites and 8 workers in check

## What changed

- `par_tests.py --coverage --coverage-dir DIR` runs all projects in one queue, each worker writing to its own project's data file.
- `make coverage` runs the CLI and review tests in one call, then the same reports and floors.
- The CI `check` job runs 8 workers (`SPECONE_TEST_JOBS: "8"`).
- Test fix: the no-SPEC `make test-spec` test no longer inherits `SPEC`/`MAKEFLAGS` (it re-ran the whole set nested).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CHECK-SPEED-BACK-AC01 | One coverage queue across projects | plugin/cli/tests/test_check_speed_back.py |
| CHECK-SPEED-BACK-AC02 | `make coverage` runs both suites at once | test_check_speed_back.py, test_parallel_check.py, test_guard_coverage.py, test_test_fast.py, test_test_hygiene.py |
| CHECK-SPEED-BACK-AC03 | The check job runs 8 workers | test_check_speed_back.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CHECK-SPEED-BACK` | 2 | 2.9 s |
| green | `make -C ../.. test-spec SPEC=CHECK-SPEED-BACK` | 0 | 2.5 s |

## Review

Review: 3 findings; by severity: blocker 0, major 0, minor 1, nit 2; by lens: spec-compliance 3; open 0, fixed 3, waived 0.

## Waivers

Waivers: none

## Before merge (owner)

Run `gh workflow run ci --ref <branch>` with `SPECONE_TEST_JOBS` 4 and 8; keep 8 only if neither `check` job is slower.

## Change note

[changes/2026-12-25-check-speed-back.md](changes/2026-12-25-check-speed-back.md)

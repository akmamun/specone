feat(PARALLEL-CHECK): Two make check runs in one folder both pass

## What changed

CHECK-SPEED-BACK (owner-approved, v0.33) amended PARALLEL-CHECK-AC03. PARALLEL-CHECK-AC03 amended: CHECK-SPEED-BACK (owner-approved): make coverage runs the CLI and review tests in one par_tests.py queue, so a test failure in either suite skips every report; a CLI failure no longer skips only the review part.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| PARALLEL-CHECK-AC01 | Each run uses its own coverage data folder | `plugin/cli/tests/test_parallel_check.py` |
| PARALLEL-CHECK-AC02 | Two runs at once both pass | `plugin/cli/tests/test_parallel_check.py` |
| PARALLEL-CHECK-AC03 | The folder is removed on every exit | `plugin/cli/tests/test_parallel_check.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T17:56:36Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T05:51:17Z |

## Review

Review: 4 findings; by severity: blocker 0, major 0, minor 3, nit 1; by lens: spec-compliance 4; open 2, fixed 2, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-parallel-check.md](changes/2026-12-25-parallel-check.md)

feat(PARALLEL-CHECK): Two make check runs in one folder both pass

## What changed

- Spec sync 2026-12-26: a Constraint says the coverage data folders are
  named after the project folders (`notdir` of `CLI` and `REVIEW` in the
  `Makefile`), as `scripts/par_tests.py --coverage-dir` names them; in this
  repo `cli` and `review`, as AC01 says. No AC text and no code changed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| PARALLEL-CHECK-AC01 | unchanged | `plugin/cli/tests/test_parallel_check.py` |
| PARALLEL-CHECK-AC02 | unchanged | `plugin/cli/tests/test_parallel_check.py` |
| PARALLEL-CHECK-AC03 | unchanged | `plugin/cli/tests/test_parallel_check.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=PARALLEL-CHECK` | 2 | 2026-12-25T11:27:07Z |
| green | `make -C ../.. test-spec SPEC=PARALLEL-CHECK` | 0 | 2026-12-26T11:24:42Z |

## Review

Review: 4 findings; by severity: blocker 0, major 0, minor 3, nit 1; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-parallel-check.md](changes/2026-12-26-parallel-check.md)

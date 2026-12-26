# Change note: Two make check runs in one folder both pass (PARALLEL-CHECK)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/parallel-check/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 4 findings; by severity: blocker 0, major 0, minor 3, nit 1; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## What changed

- Spec sync 2026-12-26: a new Constraint says the two data folders inside
  the run's temporary folder are named after the project folders
  (`notdir` of `CLI` and `REVIEW` in the `Makefile`), as
  `scripts/par_tests.py --coverage-dir` names them, so the recipe and the
  test workers agree on one path. In this repo these are `cli` and
  `review`, the paths AC01 names. One History line records it. No AC text
  and no code changed.
- `map --fill` added `Makefile` to the front matter `code:` list.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| PARALLEL-CHECK-AC01 | unchanged | plugin/cli/tests/test_parallel_check.py |
| PARALLEL-CHECK-AC02 | unchanged | plugin/cli/tests/test_parallel_check.py |
| PARALLEL-CHECK-AC03 | unchanged | plugin/cli/tests/test_parallel_check.py |

## Decisions made during the work

- Owner choice at the 2026-12-26 spec sync: change the spec (one
  Constraint and one History line) to describe the code (`Makefile:66`
  names the data folders with `notdir`); no AC line changed.
- No waivers.
- No forced moves.

## Follow-ups

- The first verify `check` run timed out at the 900 s testrun limit while
  waiting for a test slot under machine load; the next run
  (`--timeout 3600`) is the recorded verify run.

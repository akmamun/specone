# Change note: one coverage queue and 8 workers for check (CHECK-SPEED-BACK)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/check-speed-back/spec.md`
- Commit range: db2f250b..HEAD
- Review: 3 findings; by severity: blocker 0, major 0, minor 1, nit 2; by lens: spec-compliance 3; open 0, fixed 3, waived 0.

## What changed

- `scripts/par_tests.py` has a new `--coverage-dir DIR` option (with `--coverage`). It runs the test files of all projects in one queue and gives each worker `COVERAGE_FILE=DIR/<project>/.coverage` and the project's absolute `COVERAGE_RCFILE`, so each project's data stays apart. Without `--coverage`, or with two projects of the same folder name, it exits 2 before any test runs.
- `make coverage` erases both data files, runs the CLI and review tests in one `par_tests.py` call, then reports the CLI data, the `guard.py` floor and the review data. The review tests no longer wait for the last CLI test. A test failure in either suite now skips every report (PARALLEL-CHECK-AC03 is amended right after this spec is done).
- The CI `check` job sets `SPECONE_TEST_JOBS: "8"`, as the Windows jobs run 8 workers on 4 cores.
- CONTRIBUTING, the TEST-WORKERS Constraint and scenario line, and the SLOW-TESTS "One list per run" Constraint say so.
- Fix found during the build: `test_TEST_FAST_AC01_make_test_spec_without_spec_exits_2` ran `make test-spec` with the parent's environment. Under `make test-spec SPEC=<ID>`, make exports `SPEC` and `MAKEFLAGS` to its recipes, so the inner make ran the whole spec's tests again, nested without end (machine load about 400). The test now drops `SPEC`, `MAKEFLAGS`, `MFLAGS`, `MAKELEVEL` and `MAKEOVERRIDES`; a new test checks it.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CHECK-SPEED-BACK-AC01 | new | plugin/cli/tests/test_check_speed_back.py |
| CHECK-SPEED-BACK-AC02 | new | plugin/cli/tests/test_check_speed_back.py, test_parallel_check.py, test_guard_coverage.py, test_test_fast.py, test_test_hygiene.py |
| CHECK-SPEED-BACK-AC03 | new | plugin/cli/tests/test_check_speed_back.py |

## Decisions made during the work

- Owner (2026-12-25): the measure is "`check (3.15)` no slower than the slowest Windows shard of the same run, and 300 s or less on fast runners", reported per run as the slowest job of a queue run; no change to the three slowest tests in this spec.
- AC03 is built with 8 workers. Before merge the owner runs `gh workflow run ci --ref <branch>` once with `SPECONE_TEST_JOBS` 4 and once with 8, and keeps 8 only if neither `check (3.11)` nor `check (3.15)` is slower; otherwise one line in ci.yml goes back to 4 and AC03 is amended. Local timing was not usable (load 100 to 400 from other builds).
- Red runs: a first red run at 74d70b4a was killed during the nested-make loop and is recorded as exit 2 ("Terminated"); a red run at 88a9e95b ran in the working tree with the code already written and is recorded as not matched (exit 0); the real red run at 88a9e95b, with the code set aside, failed as expected (exit 2, matched).
- Waived review findings: none. Forced moves: none.

## Follow-ups

- Owner: the 4-vs-8 worker comparison above.
- After merge: `gh run view <id> --json jobs` for the next 3 merge-queue runs: `check (3.15)` time against the slowest Windows shard (baseline 456 to 472 s).

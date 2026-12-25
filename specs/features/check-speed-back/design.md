# Design: Merge-queue check (3.15) back at or under 5 minutes (CHECK-SPEED-BACK)

## Host plan

None.

## Approach

- par_tests: new `--coverage-dir DIR`. main checks it: without `--coverage`, or with two projects of the same folder name, it exits 2 with stderr naming `--coverage-dir`. Otherwise it resolves DIR, makes `DIR/<name>/`, and passes it keyword-only into run_all, run_work and run_pool.
- run_pool sets `_worker.cov_dir`, as it does for timing. run_module then sets COVERAGE_FILE and COVERAGE_RCFILE (absolute) in the worker env, and child processes inherit them (GUARD-COVERAGE).
- Makefile `coverage`: erase both data paths, then one `par_tests.py --coverage --coverage-dir "$$dir" <cli> <review>`, then CLI combine/report/guard floor, then review combine/report. Same `mktemp -d` and trap.
- ci.yml `check`: job-level `env: SPECONE_TEST_JOBS: "8"` with a comment.
- Rejected: two runners plus merging artifacts (adds a new required check); two par_tests in parallel under make (same tail, two pools); a stored timing file (CI-SPEED keeps none).

## Files to change

| File | Change | ACs |
|---|---|---|
| scripts/par_tests.py | `--coverage-dir`, env per worker, exit-2 checks, docstring | CHECK-SPEED-BACK-AC01 |
| Makefile | one-call `coverage` recipe, comment | CHECK-SPEED-BACK-AC02 |
| .github/workflows/ci.yml | `check` job env and comment | CHECK-SPEED-BACK-AC03 |
| CONTRIBUTING.md | `check` uses 8 workers; `make coverage` runs one queue | CHECK-SPEED-BACK-AC02, CHECK-SPEED-BACK-AC03 |
| plugin/cli/tests/test_check_speed_back.py | New: AC tests | CHECK-SPEED-BACK-AC01, CHECK-SPEED-BACK-AC02, CHECK-SPEED-BACK-AC03 |
| plugin/cli/tests/test_parallel_check.py, test_test_fast.py (also: clean make env in the no-SPEC test), test_test_hygiene.py, test_guard_coverage.py | tests that pin two runs or a skipped review part: update to the meaning | CHECK-SPEED-BACK-AC02 |
| specs/features/parallel-check/spec.md | amend AC03 | CHECK-SPEED-BACK-AC02 |
| specs/features/test-workers/spec.md | Constraint and scenario line, History line | CHECK-SPEED-BACK-AC03 |
| specs/features/slow-tests/spec.md | "One list per suite" Constraint: `make coverage` now prints one list for both suites; History line | CHECK-SPEED-BACK-AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| coverage CLI (`run --parallel-mode`, `combine`, `erase`, `report`), COVERAGE_FILE / COVERAGE_RCFILE env, `patch = ["subprocess"]` | 7.18.0 | code in requirements-dev.txt:82; already used in Makefile:60-77 |
| Python stdlib (argparse, pathlib, threading.local) | >=3.11 | stack.md |
| GitHub Actions job-level `env` | n/a | code in .github/workflows/ci.yml |

## New dependencies

None.

## Tasks

### Phase 1: tests
- [x] 1.1 Write failing tests for AC01: queue order across `cli`/`review` fixtures with `--coverage-dir`; each worker's COVERAGE_FILE/RCFILE; relative DIR resolved and folders made; plain `--coverage` unchanged; exit 2 cases (covers: CHECK-SPEED-BACK-AC01; reuse: project (plugin/cli/tests/test_ci_windows_fast.py:22), make_fixture (plugin/cli/tests/test_parallel_check.py:136))
- [x] 1.2 Write failing fixture tests for AC02: one par_tests call; report order; a failure in either project gives no report and removes the folder; the `OK: <modules> modules, <tests> tests` count equals the sum of both projects; update the tests that pin the old shape (TwoRunsTest and the TERM test get two fixtures; marker present after a CLI failure but no report; one par_tests run in test_test_fast.py and test_test_hygiene.py; `test_TEST_FAST_AC01_make_test_spec_without_spec_exits_2` drops MAKEFLAGS/MAKELEVEL/MFLAGS/MAKEOVERRIDES from the env it passes to make, so a run under `make test-spec SPEC=<ID>` does not inherit SPEC and re-run the whole set nested (measured: load ~400 on 2026-12-25); review-part order in test_guard_coverage.py) (covers: CHECK-SPEED-BACK-AC02; reuse: FixtureRunCase (plugin/cli/tests/test_parallel_check.py:172), make_recipe (plugin/cli/tests/test_test_hygiene.py:285))
- [x] 1.3 Write a failing test for AC03: `check` job-level env has `SPECONE_TEST_JOBS: "8"`, its comment names CHECK-SPEED-BACK, the steps are unchanged (covers: CHECK-SPEED-BACK-AC03; reuse: job_block (plugin/cli/tests/test_ci_tool_check.py:17))

### Phase 2: code
- [x] 2.1 Add `--coverage-dir` to par_tests (covers: CHECK-SPEED-BACK-AC01; reuse: _worker thread-local (scripts/par_tests.py:46), work_list (scripts/par_tests.py:135))
- [x] 2.2 Rewrite the `coverage` recipe and its comment (covers: CHECK-SPEED-BACK-AC02; reuse: CLI_COV/REVIEW_COV (Makefile:60))
- [x] 2.3 Add the env and comment to ci.yml; update CONTRIBUTING.md (covers: CHECK-SPEED-BACK-AC02, CHECK-SPEED-BACK-AC03; reuse: the Windows 8-worker precedent (.github/workflows/ci.yml os-tests))

### Phase 3: amends
- [ ] 3.1 Amend PARALLEL-CHECK-AC03 via `specone amend`; edit the TEST-WORKERS Constraint and scenario line for the `check` job, with a History line; edit the SLOW-TESTS "One list per suite" Constraint with a History line (covers: CHECK-SPEED-BACK-AC02, CHECK-SPEED-BACK-AC03; reuse: specone amend (plugin/cli/src/specone/amend.py:1))

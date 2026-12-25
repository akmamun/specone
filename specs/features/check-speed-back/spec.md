---
id: CHECK-SPEED-BACK
title: Merge-queue check (3.15) back at or under 5 minutes
status: active
owner: akmamun
app: cli
code: [scripts/par_tests.py, Makefile, .github/workflows/ci.yml, CONTRIBUTING.md]
tests: [plugin/cli/tests/]
depends_on: [CI-SPEED, CI-WINDOWS-FAST, PARALLEL-CHECK, GUARD-COVERAGE, TEST-WORKERS, SLOW-TESTS]
last_reviewed: 2026-12-25
---

# Merge-queue check (3.15) back at or under 5 minutes

## Purpose

The required check `check (3.15)` now takes 7.6 to 7.9 minutes in the merge queue, up from 3.5 to 5.0 in v0.31. The suite grew, runners vary, and the review tests start only after the CLI tests end. This change runs both suites in one coverage queue and gives the `check` job 8 workers. Every test and every coverage floor stays. Expected outcome: `check (3.15)` in the merge queue at or under 5 minutes (300 s), down from 456 to 472 s.

Background (from the run logs):

- Job times: v0.31 queue runs 50840159939, 50887980425 and 51077114236 took 210, 233 and 215 s; v0.32 queue runs 51575885442, 51629023680 and 51631855734 took 472, 456 and 460 s. Almost all of it is one step, `make -j2 typecheck coverage`: 195 s at the end of v0.31, 445 s in 51631855734.
- The suite grew: v0.32 added 65 CLI test files (134 to 199), 1183 CLI tests (3093 to 4276, plus 23 review tests) and 5880 measured statements (13108 to 18988). Every child `specone` process is measured too (GUARD-COVERAGE); locally, coverage doubles the slowest test (SKILL-FIX-AC02, 10.8 s to 19.2 s).
- Runners differ: the same 4276 tests took 291 s in run 51623176181 and 456 s in 51629023680; each of the 10 slowest tests was about 1.6 times slower in the second run. v0.31 had the same spread (186 to 302 s).
- The tail: `make coverage` runs the CLI tests and then, in a second `par_tests.py` call, the review tests, so the slowest review module (`review/tests/test_eval_suite.py`, slowest test 16.4 s) starts only when the last CLI module ends.
- CI-WINDOWS-FAST fixed the same tail for the OS jobs with one queue across both projects, and found that these tests mostly wait on child processes, so 8 workers on 4 cores were faster. The coverage step got neither.

## Users and scenarios

- A maintainer queues a pull request: `check (3.15)` reports in 5 minutes or less, with the same tests, the same coverage report and the same floors as before.
- A CLI test fails in `make check`: the review tests still run in the same queue, the failed module's output is printed, and no coverage report is written; the target fails.
- A developer runs `make coverage` locally: one run, both suites, the CLI report, the `guard.py` floor and the review report, in that order.

## Requirements

- When `par_tests.py` gets `--coverage` and `--coverage-dir DIR` with several projects, the system shall run all their test files as one queue and write each project's coverage data to its own data file under DIR.
- If `--coverage-dir` comes without `--coverage`, or two projects have the same folder name, then the system shall exit 2 before any test runs.
- When `make coverage` runs, the system shall run the CLI and review tests in one `par_tests.py` call, then combine and report each project's data with the same floors as before.
- If any test fails in that call, then the system shall write no coverage report and exit non-zero.
- When the `check` job runs on GitHub Actions, the system shall run the tests with 8 workers.

## Acceptance criteria

### CHECK-SPEED-BACK-AC01: One coverage queue across projects

- **Given** `scripts/par_tests.py --coverage --coverage-dir DIR PROJECT...` with two projects, `cli` and `review` (fixture folders in the test)
- **When** it runs
- **Then** the test files of both projects run in the one queue of CI-WINDOWS-FAST-AC01 (biggest file first, ties by project-relative POSIX path), not one project after the other
- **And** each worker runs with `COVERAGE_FILE` set to `DIR/<project folder name>/.coverage` and `COVERAGE_RCFILE` set to the absolute path of its project's `pyproject.toml`, so after `coverage combine` each project's data holds only its own files
- **And** `--coverage` without `--coverage-dir` behaves as before (the workers inherit the caller's `COVERAGE_FILE`); `--shard`, `--jobs`, `SPECONE_TEST_JOBS` and the slowest-tests list work as before
- **And** DIR is resolved to an absolute path before any worker starts, and `par_tests.py` creates `DIR/<project folder name>/` when it is missing; with a relative DIR, both data files land under the resolved DIR and none in the project folders
- **And** `--coverage-dir` without `--coverage`, or two projects with the same folder name, exits 2 before any test runs, with stderr naming `--coverage-dir`

### CHECK-SPEED-BACK-AC02: `make coverage` runs both suites at once

- **Given** the `Makefile` `coverage` target
- **When** it runs
- **Then** it runs `coverage erase` for the CLI and the review data paths of PARALLEL-CHECK-AC01, then calls `par_tests.py --coverage --coverage-dir <run folder>` once for `plugin/cli` and `review`, inside the run's `mktemp -d` folder and `trap` of PARALLEL-CHECK-AC01, then runs `combine` and `report` for the CLI data, the `guard.py` report with `--fail-under=90`, then `combine` and `report` for the review data
- **And** the floors are unchanged: 90% in each `pyproject.toml` (D0025) and 90% for `guard.py` (GUARD-COVERAGE-AC02); child `specone` processes are still measured (`patch = ["subprocess"]`) and write their data inside the run's folder
- **And** a failing test in either project fails the target with no report written; the folder is removed on every exit, as in PARALLEL-CHECK-AC03 (amended: a CLI test failure no longer skips the review tests, which run in the same queue)
- **And** the number of tests run is the same as the two separate runs gave (the test compares `OK: <modules> modules, <tests> tests` with the sum of the two projects on a fixture)

### CHECK-SPEED-BACK-AC03: The check job runs 8 workers

- **Given** `.github/workflows/ci.yml`
- **When** the `check` job is read
- **Then** it sets `SPECONE_TEST_JOBS: "8"` in its job-level `env`, so `make check` (3.11) and `make coverage` (3.15) start 8 workers on the 4-core runner, as the Windows jobs do (CI-WINDOWS-FAST-AC02)
- **And** its comment says why (the tests mostly wait on child processes) and names CHECK-SPEED-BACK; no step, matrix entry or check name changes (CI-SPEED-AC02 still holds)

## Constraints and non-goals

- No test is dropped, skipped or moved out of `check`, and no coverage floor or measured source changes. GUARD-COVERAGE (child processes measured) stays.
- Amends approved ACs, each through `specone amend` after this spec is approved (D0034), with a History line: PARALLEL-CHECK-AC03 (its And "a CLI test failure skips the review part" changes: both suites run in one queue, and any test failure skips every report). Also changes the TEST-WORKERS Constraint "CI keeps one worker per CPU" and the matching scenario line "CI on GitHub runners keeps one worker per CPU" for the `check` job only (no AC text changes; TEST-WORKERS-AC03's default is unchanged, the job sets `SPECONE_TEST_JOBS`, TEST-WORKERS-AC01).
- Not amended: PARALLEL-CHECK-AC01 and AC02 (one run folder per run, `cli/` and `review/` data paths), CI-WINDOWS-FAST-AC01 (the queue order is reused), SLOW-TESTS (the list now spans both projects in one run, as in `make test`), CI-SPEED.
- Runner speed is outside our control: the same tests took 291 s and 456 s on two runners. The target holds on the slower runners seen in the v0.32 queue runs, not only on a fast one.
- No new dependency; standard library and the approved `coverage` only. Not chosen: splitting the coverage run over 2 runners and merging the data in a later job (a new required check and an artifact step for a gain that one queue and 8 workers may already give); a stored timing file to order the queue (CI-SPEED keeps none).
- Similar tools: pytest-xdist and `coverage combine` run all tests in one pool and merge the parallel data files at the end; this follows the same pattern with `par_tests.py`.
- Tests: 1-2 per Then/And clause; `par_tests.py` and the Makefile recipe run on small fixture projects (as PARALLEL-CHECK's tests do); `ci.yml` is read with the helpers the existing CI tests use.
- Measure, after merge and not by a test: `gh run view <id> --json jobs` for the next 3 merge-queue runs gives the `check (3.15)` job time (target 300 s or less each; baseline 456 to 472 s). One manual run (`gh workflow run ci --ref <branch>`) before the queue gives a first number.

## Glossary

- **Queue (work list)**: the `(project, test file)` pairs `par_tests.py` runs, biggest file first, one worker process per file.
- **Merge queue**: GitHub's queue that tests a pull request on the latest `main` (event `merge_group`) before it merges.
- **Worker**: one process that `par_tests.py` runs at a time, each running one test file.
- **Coverage floor**: the lowest branch coverage a report accepts (`fail_under`, 90%, D0025); below it the report fails.
- **Child process measurement**: coverage also measures the `specone` processes a test starts (`patch = ["subprocess"]`, GUARD-COVERAGE).
- **Run folder**: the `mktemp -d` folder that holds one `make coverage` run's data (PARALLEL-CHECK).

## Open questions

- [x] AC03 uses 8 workers because the Windows jobs measured a gain with 8 on 4 cores; under coverage on Linux the gain is not yet measured (the local machine had a load of 100 to 180, so no local timing was usable, and the CI logs print no per-step time inside `make`). `make check` on 3.11 also runs lint, typecheck and validate-specs beside the coverage workers, which the Windows evidence did not have. Recommended: before approval, two manual `ci` runs on one branch (`SPECONE_TEST_JOBS` 4 and 8, free CI minutes), comparing both `check (3.11)` and `check (3.15)` job times; keep AC03 only if neither job is slower with 8, else drop it. **Answer (owner, 2026-12-25):** measure 4 and 8 workers during the build (manual `ci` runs); AC03 keeps 8 only if neither `check (3.11)` nor `check (3.15)` is slower with 8, else the job stays at 4.
- [x] The share of the 445 s step that the separate review run takes cannot be read from the logs (`--output-sync` prints both parts at the end). If AC01 to AC03 do not reach 300 s on the slow runners, the next step is the tail of the three slowest tests (SKILL-FIX-AC02 35.0 s, SKILL-BUILD-AC02 32.9 s, SKILL-DONE-AC04 22.4 s in 51631855734), each setting up every eval scenario through child `specone` processes. Recommended: measure first, then raise a follow-up; no change to those tests in this spec. **Answer (owner, 2026-12-25):** if AC01 to AC03 do not reach 300 s, speed up the three slowest tests (SKILL-FIX-AC02, SKILL-BUILD-AC02, SKILL-DONE-AC04) in this spec without dropping a test.
## History

- 2026-12-24: Created (v0.33 plan item P6; owner rule: CI speed stays at or under v0.31).
- 2026-12-24: Spec review applied: AC01 resolves a relative DIR and creates its project folders; AC02 keeps `coverage erase`; TEST-WORKERS scenario line named; open question 1 compares both `check` jobs; Purpose shortened with a Background list; Glossary terms added.
- 2026-12-25: Owner answered the open questions: measure 4 vs 8 workers in the build; speed up the three slowest tests here if the target is missed.
- 2026-12-25: Owner answer (supersedes the open-question answers above): the measure is "`check (3.15)` no slower than the slowest Windows shard of the same run, and 300 s or less on fast runners", reported per run as the slowest job of a queue run; no fallback that speeds up the three slowest tests in this spec. AC03 is built with 8 workers; before merge the owner runs `gh workflow run ci --ref <branch>` with 4 and with 8 workers and keeps 8 only if neither `check` job is slower. AC text unchanged.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-check-speed-back.md. The PARALLEL-CHECK-AC03 amend runs right after done (it needs this spec's verify proof).

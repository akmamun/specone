---
id: TEST-SPEC-EVALS
title: make test-spec finds eval tool tests, and drafts name fail-closed rules
status: active
owner: akmamun
app: cli
code: [scripts/test_spec.py, scripts/par_tests.py, Makefile, CONTRIBUTING.md, plugin/skills/spec/new-spec.md, plugin/cli/tests/test_eval_replay.py, plugin/cli/src/specone/templates/skills/specone-spec/new-spec.md]
tests: [plugin/cli/tests/]
depends_on: [TEST-FAST, AGENT-LOOP, EVAL-REPLAY, SKILL-SPEC]
last_reviewed: 2026-12-28
---

# make test-spec finds eval tool tests, and drafts name fail-closed rules

## Purpose

`make test-spec SPEC=<ID>` runs only the tests of one spec while it is
built. Today it looks only in the CLI suite (`plugin/cli/tests`) and the
review suite (`review/tests`). EVAL-REPLAY's tests live in
`evals/agent/tests`, so the command found none of them. A loader module in
the CLI suite (`plugin/cli/tests/test_eval_replay.py`) had to pull them in.
This spec makes `make test-spec` also look in the eval tools' test folders
(`evals/*/tests`). It makes `make check` run the agent and A/B eval tests,
so the loader module can go. It also turns a v0.34 lesson into one skill
rule: a spec for a guard or a parser names its fail-closed rules in its
ACs while it is drafted, not after a review finds the gap.

## Users and scenarios

- A maintainer builds a spec whose tests live in `evals/agent/tests` or
  `evals/ab/tests` and runs `make test-spec SPEC=<ID>` for red and green.
- `make check` (local, verify and CI) runs those eval tests too, with no
  loader module in the CLI suite.
- An author drafts a spec for a guard, a parser or a validator with the spec
  skill and writes what happens on bad input into the ACs from the start.

## Requirements

- When `make test-spec SPEC=<ID>` runs, the system shall also run the test files under `evals/*/tests` that name one of the spec's AC IDs.
- When `make check` runs, the system shall run the `evals/agent` and `evals/ab` tests as one more job, and fail when that job fails.
- When an author drafts a spec for a guard, parser or validator, the system shall tell them, in the spec skill, to name its fail-closed rules in the ACs.

## Acceptance criteria

### TEST-SPEC-EVALS-AC01: make test-spec also finds tests under evals

- **Given** a spec whose AC IDs are named only in a test file under `evals/<tool>/tests/` (for example `evals/agent/tests/test_runner.py`)
- **When** `make test-spec SPEC=<ID>` runs (`scripts/test_spec.py`)
- **Then** it runs that file through the same strict runner and worker count as the CLI and review files, with `evals/<tool>` as the project folder (the working directory), and exits 0 when it passes and 1 when it fails
- **And** a spec named in both a CLI or review test file and an eval test file runs both files in one run
- **And** a folder under `evals/` that has no `tests/` folder is skipped, not an error
- **And** it stays fail-closed: when no test file in the CLI suite, the review suite or any `evals/*/tests` names the spec, it prints `No tests found` and exits 2, as today (RUN-SCOPE-AC02)

### TEST-SPEC-EVALS-AC02: make check runs the agent and A/B eval tests

- **Given** the Makefile `check` target
- **When** it runs
- **Then** `scripts/check_jobs.py` gets five jobs, in this order: lint, typecheck, coverage, validate-specs and `evals`; the `evals` job runs the test files of `evals/agent/tests` and `evals/ab/tests` through `scripts/par_tests.py` (strict runner, no coverage)
- **And** a failing eval test fails the `evals` job, so `make check` exits 1 and its last line names `evals` (`FAILED: ... evals`), as AGENT-LOOP-AC01 does for the other jobs
- **And** it is fail-closed: when `evals/agent/tests` or `evals/ab/tests` is missing or holds no test file, `scripts/par_tests.py` exits non-zero and prints `par_tests: no test files found in <folder>`; it never passes on zero tests from one folder
- **And** the `make check` row of `CONTRIBUTING.md` and the Makefile `check` help text name the `evals` job (the agent and A/B eval tests), and the `make test-spec` row says it also searches `evals/*/tests`

### TEST-SPEC-EVALS-AC03: The EVAL-REPLAY loader module is gone

- **Given** this change is built
- **When** the repository is checked
- **Then** `plugin/cli/tests/test_eval_replay.py` no longer exists
- **And** `make test-spec SPEC=EVAL-REPLAY` runs `evals/agent/tests/test_runner.py` (AC01) and exits 0
- **And** `specone trace EVAL-REPLAY --json` still reports 5 of 5 ACs tested, and `specone validate --require-tests` still passes for EVAL-REPLAY

### TEST-SPEC-EVALS-AC04: The spec skill asks for fail-closed rules up front

- **Given** the spec skill's draft-writing rules (`plugin/skills/spec/new-spec.md`, step 5) and its portable copy (`plugin/cli/src/specone/templates/skills/specone-spec/new-spec.md`)
- **When** an author drafts a spec that adds or changes a guard, a gate, a parser or a validator
- **Then** both files hold one rule that says: name the fail-closed rules in the ACs, that is what happens on missing, empty, malformed or unknown input, and that such input is refused or fails with a message naming it, never passed silently
- **And** the rule lives in `new-spec.md`, not in `SKILL.md`, so the route size checks of SKILL-TRIM-AC01 (`plugin/cli/tests/test_skill_trim.py`) still pass with the route's `SKILL.md` files unchanged

## Constraints and non-goals

- Amends one approved AC, through the owner's approval once this spec is approved (D0034). TEST-FAST-AC01, quoted: "**Then** it runs only the test files (CLI and review suites) that name one of that spec's AC IDs, with the same strict settings as `make test`, and fails when they fail; with no matching file it exits 2 naming the spec". Change: the search also covers `evals/*/tests` (AC01). The strict settings and the exit 2 rule are unchanged.
- Amends one approved AC. AGENT-LOOP-AC01, quoted: "**Given** the Makefile `check` target, which calls `scripts/check_jobs.py` (standard library) with its four jobs (lint, typecheck, coverage, validate-specs) as `name=command` arguments and the tools to look for in `BIN`" and "**And** when every job passes, the output is the four logs in the given order, no `FAILED` line, exit 0". Change: five jobs and five logs, `evals` last (AC02). The output order, the `FAILED:` line and the missing-tool check are unchanged.
- Not amended: TEST-FAST-AC02 (the CLI and review suites still run in parallel, with coverage, inside the `coverage` job; `make test` is unchanged and does not run eval tests). CHECK-SPEED-BACK-AC01 and AC02 and PARALLEL-CHECK (the `coverage` target and its floors are unchanged; eval tests are not measured). RUN-SCOPE-AC02 (the `No tests found` signature and exit 2 stay). EVAL-REPLAY-AC01 to AC05 (only where their tests are loaded from changes). SKILL-SPEC-AC04 (it says what a finished draft has; AC04 here adds a writing rule and changes none of those checks). SKILL-TRIM-AC01 (the route's `SKILL.md` files are not touched).
- Verified before writing: `scripts/test_spec.py` `default_projects()` returns only `plugin/cli` and `review`; without the loader module `find_modules("EVAL-REPLAY", ...)` finds nothing there and finds `tests.test_runner` under `evals/agent`. `scripts/par_tests.py evals/agent evals/ab` passes under the strict runner (3 files, 76 tests, about 18 s). The route's `SKILL.md` files total 53,466 bytes against the 53,531 limit of SKILL-TRIM-AC01, so the skill rule must go in a part.
- `make mass` keeps running all four eval test folders (`evals/mass`, `evals/agent`, `evals/corpus`, `evals/ab`) as today. The `evals` check job covers only `evals/agent` and `evals/ab`: they are fast and hold spec-cited tests. `evals/mass` and `evals/corpus` stay in `make mass` only.
- The project folders of `evals/*` are found by listing `evals/` at run time; no list of tool names is kept in `test_spec.py`. Folder names must stay unique across all projects, as `par_tests.py` names them.
- Test files under `evals/mass/tests` and `evals/corpus/tests` that `make test-spec` selects run under the strict runner like the others; a leak there fails the run. This is intended: red and green use the same strict settings everywhere.
- `make test` and `make coverage` are unchanged. No eval code gets a coverage floor.
- `plugin/cli/tests/test_clear_questions.py` loads `evals/agent/runner.py` itself to test CLEAR-QUESTIONS-AC03; it is not a loader of another file's tests and stays.
- The portable skill copy is regenerated with `make skills`, never edited by hand.
- No new dependency; standard library only.

## Glossary

- **Eval tools:** the scripts under `evals/` (agent scenarios, A/B benchmark, mass tests, corpus) that test specone itself; they are not shipped.
- **Loader module:** a test file whose only job is to import and run tests that live in another file.
- **Fail-closed:** on missing, empty, malformed or unknown input the check refuses or fails, with a message, instead of passing.
- **Strict runner:** `scripts/strict_tests.py`, which fails a test that leaks a resource (TEST-HYGIENE-AC04).
- **Route:** the five `SKILL.md` files of the spec, implement, review, verify and done skills, whose total size SKILL-TRIM-AC01 limits (`plugin/cli/tests/test_skill_trim.py`); the parts they read on demand, such as `new-spec.md`, are not counted.
- **Job:** one command `scripts/check_jobs.py` runs at the same time as the others inside `make check`.

## Open questions

## History

- 2026-12-28: Created.
- 2026-12-28: Spec review applied: AC02 names the folder in the zero-tests message (`scripts/par_tests.py` added to `code:`) and the doc updates; Constraints say mass and corpus tests run strict in `make test-spec`; Glossary explains the route.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-test-spec-evals.md.

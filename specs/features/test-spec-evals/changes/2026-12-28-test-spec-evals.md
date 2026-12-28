# Change note: make test-spec finds eval tool tests, and drafts name fail-closed rules (TEST-SPEC-EVALS)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/test-spec-evals/spec.md`
- Commit range: a156a05a..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 1, fixed 0, waived 0.

## What changed

- `make test-spec SPEC=<ID>` also searches the test folders of the eval tools (`evals/*/tests`). It finds them by listing `evals/` at run time. Each eval test file runs through the same strict runner, with its tool folder as the working directory. A folder with no `tests/` is skipped. With no matching file anywhere, it still prints `No tests found` and exits 2.
- `make check` runs a fifth job, `evals` (`make evals`): the `evals/agent` and `evals/ab` tests, strict, with no coverage. A failing eval test fails `make check` and its last line names `evals`.
- `scripts/par_tests.py` names the folder when one has no test file (`par_tests: no test files found in <folder>`) and never passes on zero tests from one folder.
- The EVAL-REPLAY loader module `plugin/cli/tests/test_eval_replay.py` is gone; `make test-spec SPEC=EVAL-REPLAY` runs `evals/agent/tests/test_runner.py` directly.
- The spec skill's draft rules (`new-spec.md`, step 5, and its portable copy) tell authors of a guard, gate, parser or validator spec to name its fail-closed rules in the ACs.
- `CONTRIBUTING.md` and the Makefile help name the `evals` job and the wider `make test-spec` search.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| TEST-SPEC-EVALS-AC01 | new | `plugin/cli/tests/test_test_spec_evals.py` |
| TEST-SPEC-EVALS-AC02 | new | `plugin/cli/tests/test_test_spec_evals.py`, `plugin/cli/tests/test_agent_loop_check_jobs.py` |
| TEST-SPEC-EVALS-AC03 | new | `plugin/cli/tests/test_test_spec_evals.py` |
| TEST-SPEC-EVALS-AC04 | new | `plugin/cli/tests/test_test_spec_evals.py` |

## Decisions made during the work

- Amends TEST-FAST-AC01 and AGENT-LOOP-AC01, as the approved Constraints say; the AGENT-LOOP-AC01 tests now expect five jobs, `evals` last.
- Built on the track branch `track/v035-test-spec-evals` (maintainer batch workflow), not on `feat/test-spec-evals`.
- No subagents were available in this run: the plan, the tests, the code, both review lenses and the spec sync ran inline, each by its agent file.
- The first verify at the done commit failed on GUARD-SHELL-AC06, a wall-clock timing test, under heavy machine load. The batch fix ca8f2140 (timing tests measure CPU time) was applied to this track as a no-behavior-change fix; green, review and verify then ran again.
- No forced moves, no waivers.

## Follow-ups

- F1 (nit, open): the comment at `.github/workflows/ci.yml:62` still says `make check` runs "all four" jobs. `ci.yml` is not in this spec's files.

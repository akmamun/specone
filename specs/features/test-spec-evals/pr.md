feat(TEST-SPEC-EVALS): make test-spec finds eval tool tests, and drafts name fail-closed rules

## What changed

- `make test-spec SPEC=<ID>` also searches `evals/*/tests` (found by listing `evals/`), running each eval test file strictly with its tool folder as the working directory; no match anywhere still prints `No tests found` and exits 2.
- `make check` runs a fifth job, `evals`: the `evals/agent` and `evals/ab` tests, strict, no coverage. A failure ends with `FAILED: ... evals`.
- `scripts/par_tests.py` names a folder with no test file and fails.
- The EVAL-REPLAY loader module `plugin/cli/tests/test_eval_replay.py` is removed.
- The spec skill's `new-spec.md` (and its portable copy) asks for fail-closed rules in the ACs of a guard, gate, parser or validator spec.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| TEST-SPEC-EVALS-AC01 | make test-spec also finds tests under evals | `plugin/cli/tests/test_test_spec_evals.py` |
| TEST-SPEC-EVALS-AC02 | make check runs the agent and A/B eval tests | `plugin/cli/tests/test_test_spec_evals.py`, `plugin/cli/tests/test_agent_loop_check_jobs.py` |
| TEST-SPEC-EVALS-AC03 | The EVAL-REPLAY loader module is gone | `plugin/cli/tests/test_test_spec_evals.py` |
| TEST-SPEC-EVALS-AC04 | The spec skill asks for fail-closed rules up front | `plugin/cli/tests/test_test_spec_evals.py` |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=TEST-SPEC-EVALS` | 2 | 3.5 s |
| green | `make -C ../.. test-spec SPEC=TEST-SPEC-EVALS` | 0 | 16.9 s |
| verify | `make -C ../.. check` | 0 | 950.4 s |
| verify | `make -C ../.. check` | 2 (GUARD-SHELL-AC06 wall-clock timing under load) | 1096.0 s |
| green | `make -C ../.. test-spec SPEC=TEST-SPEC-EVALS` (after applying ca8f2140, no behavior change) | 0 | see state.json |

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 1, fixed 0, waived 0.

Open: F1 (nit) `.github/workflows/ci.yml:62` comment still says "all four" `make check` jobs.

## Waivers

Waivers: none

## Change note

[changes/2026-12-28-test-spec-evals.md](changes/2026-12-28-test-spec-evals.md)

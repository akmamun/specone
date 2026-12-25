---
id: EVAL-FLAKY
title: release-eval re-runs a failed scenario once and reports flaky results
status: active
owner: akmamun
app: cli
code: [scripts/release_eval.py, CONTRIBUTING.md]
test: make -C ../.. test-spec SPEC=EVAL-FLAKY
tests: [plugin/cli/tests/]
depends_on: [RELEASE-EVAL, RELEASE-EVAL-DEBUG]
last_reviewed: 2026-12-25
---

# release-eval re-runs a failed scenario once and reports flaky results

## Purpose

`make release-eval` (RELEASE-EVAL) runs each release scenario once, to keep the paid cost low (the owner's rule: about 5 scenarios, one run each). A live agent does not answer the same way every time, so one run is noisy: `secure/01-no-spec-needed` read pass, FAIL, pass in the three v0.32 tables (commits `8f249eb0`, `5bf806b9`, `87c3aee5`, the `### Evals` tables of `CHANGELOG.md`). A one-off failure after a pass blocks the release as a regression until the owner re-runs the whole eval or accepts it. This change re-runs only a scenario that fails, once. When the second run passes, the row reads `flaky`, which is not a regression; the row reads `FAIL` only when both runs fail. The extra paid cost is at most one run per failed scenario: 1 extra run in each v0.32 table, at most 6. Expected outcome: across two tables with no plugin change, no scenario flips between pass and FAIL unless it failed twice in a row (plan item P13, docs/proposals/2026-12-24-v033-plan.md).

## Users and scenarios

- The owner runs `make release-eval`. `secure/01-no-spec-needed` fails its first run and passes the second. Its row reads `flaky`, the run exits 0 and `make release-check` passes.
- A scenario that passed in the previous release fails both runs. Its row reads `FAIL (regression)` and the run exits 1, as before.
- Every scenario passes the first time: no second runner call is made, and nothing extra is paid.

## Requirements

- When a release scenario fails its first run, the system shall run it once more.
- When the second run of a failed scenario passes, the system shall report the scenario as `flaky`.
- When both runs of a scenario fail, the system shall report it as `FAIL`, or as `FAIL (regression)` when it passed in the previous table.
- When a scenario is `flaky`, the system shall not count it as a regression.

## Acceptance criteria

### EVAL-FLAKY-AC01: A failed scenario runs once more

- **Given** a first runner call of RELEASE-EVAL-AC01 (with RELEASE-EVAL-DEBUG-AC01's options) that exited 0 or 1, where some scenarios failed (runs above 0, fewer passes than runs)
- **When** `make release-eval` goes on
- **Then** it makes one more runner call with the same options, except `--keep-failed build/release-eval/rerun`, on only the failed scenario files, in RELEASE-EVAL-AC01's order; a passed or `skipped` scenario is not run again (RELEASE-EVAL-AC01, amended)
- **And** when no scenario failed, it makes no second call
- **And** the wall time printed (RELEASE-EVAL-DEBUG-AC01) is the sum of both calls; when a `FAIL` or `flaky` row has a failed check other than `runner_error`, the transcript message names `build/release-eval` (first runs) and `build/release-eval/rerun` (re-runs) (RELEASE-EVAL-DEBUG-AC01, amended)
- **And** when the second call cannot start, exits other than 0 or 1, reports a number of scenarios other than the number of failed scenarios it was given, gives output that is not the expected JSON, or is stopped with Ctrl-C, the run stops as in RELEASE-EVAL-AC04: `CHANGELOG.md` unchanged, exit 2 (130 after Ctrl-C) (RELEASE-EVAL-AC04, amended)

### EVAL-FLAKY-AC02: The table shows flaky results, which never count as regressions

- **Given** the results of both calls of AC01
- **When** `make release-eval` writes the table of RELEASE-EVAL-AC02
- **Then** the header line reads `Built dist from <12-character commit>, 1 run per scenario, a failed scenario run once more, model <model>.`; a scenario's `Result` is `pass` when its first run passed, `flaky` when its first run failed and its second passed, and `FAIL` when both failed; a scenario with 0 runs stays `skipped` as before (RELEASE-EVAL-AC02, amended)
- **And** for a re-run scenario, `Agent calls` is the sum of both runs' calls; `Failed checks` (RELEASE-EVAL-DEBUG-AC02) gives the first run's labels for a `flaky` row, and the labels of both runs, each once, sorted, for a `FAIL` row (RELEASE-EVAL-DEBUG-AC02, amended)
- **And** a `flaky` result is never a regression and does not change the exit code; a previous result `flaky` counts as a pass, so a scenario that failed both runs after a `flaky` gets `FAIL (regression)` (RELEASE-EVAL-AC03, amended)
- **And** `make release-check` (RELEASE-EVAL-AC05) does not fail on a `flaky` row

## Constraints and non-goals

- Common practice followed: re-run only the failed tests, once, and report a pass on the re-run as flaky, not as a pass or a failure, as pytest-rerunfailures (`--reruns 1`), Jest's `retryTimes` and Bazel's `--flaky_test_attempts` do.
- Cost: at most one extra run per failed scenario, so at most 6 extra runs; a table with no `FAIL` costs nothing extra. The runner's `--runs 1` stays; the release eval still never runs a scenario's own `runs` count (for example `runs = 5` in `init/01-confirm-stack`).
- One re-run only. A `flaky` row is shown, not hidden: the owner can see a scenario that keeps showing up as `flaky` and fix it. There is no record of flaky results across releases beyond the tables in `CHANGELOG.md`.
- The second call keeps its transcripts in `build/release-eval/rerun`, so the runner's file names (`<scenario name>-1.json`) do not overwrite the first call's; the folder is removed with `build/release-eval` (RELEASE-EVAL-DEBUG-AC01).
- A plain `FAIL` after a `flaky` would be wrong for a scenario that worked before, so a previous `flaky` counts as a pass; a previous `FAIL`, `FAIL (regression)`, `FAIL (accepted: <reason>)` or `skipped` is still not a pass (RELEASE-EVAL-AC03).
- Docs, with no test of their own: the module docstring of `scripts/release_eval.py` and the `make release-eval` bullet of `CONTRIBUTING.md` say that a failed scenario runs once more and what `flaky` means.
- Amends approved ACs, each through `specone amend` and the owner's approval once this spec is approved (D0034): RELEASE-EVAL-AC01 (a second runner call on the failed scenarios), RELEASE-EVAL-AC02 (the header line and the result `flaky`), RELEASE-EVAL-AC03 (`flaky` is never a regression and a previous `flaky` counts as a pass) and RELEASE-EVAL-AC04 (the second call's failures leave `CHANGELOG.md` unchanged). Also RELEASE-EVAL-DEBUG-AC01 (the printed wall time sums both calls; the transcript message also names `build/release-eval/rerun` and covers a `flaky` row) and RELEASE-EVAL-DEBUG-AC02 (a `flaky` row lists its first run's labels, not `-`); RELEASE-EVAL-DEBUG is built first, in the same batch. RELEASE-EVAL's Constraint "a single flaky failure shows as a regression" no longer holds, and its Glossary entry Regression becomes: a scenario whose previous result was `pass` or `flaky` and whose result is now `FAIL` after both runs. Not amended: RELEASE-EVAL-AC05 (it fails only on `FAIL (regression)`, a missing table, a missing reason or a stale table) and AC06.
- Maintenance on `main`: only a maintainer script and its tests change, the dist does not ship them, so no version bump and no paid eval (v0.33 plan).
- No new dependency; standard library only.
- Tests: 1-2 per Then/And clause; no repeated cases; no layout checks. Tests use a stub runner; no test starts a model.

## Glossary

- **Flaky**: a scenario whose first run failed and whose second run passed, with no change in between.
- **Re-run**: the second runner call of AC01, on only the scenarios that failed.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

- [x] Decided (recommended, owner to confirm): a failed scenario runs once more, not a fixed 2 or 3 runs per scenario, so a table with no failure costs no more than today.
- [x] Decided (recommended, owner to confirm): a previous `flaky` counts as a pass when the scenario now fails both runs, so that case is a regression.

## History

- 2026-12-24: Created from plan item P13 (docs/proposals/2026-12-24-v033-plan.md).
- 2026-12-24: Spec review applied: RELEASE-EVAL-DEBUG-AC01 and AC02 marked amended (wall time sum, rerun transcript folder, `flaky` labels); re-run count compared with the failed scenarios given; `skipped` kept; RELEASE-EVAL Glossary Regression named.
- 2026-12-25: Ships in v0.33.0 with the batch (v0.33 scope); the Constraint "Maintenance on `main` ... no version bump" no longer holds. No AC changed.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-eval-flaky.md.

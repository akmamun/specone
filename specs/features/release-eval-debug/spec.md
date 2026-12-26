---
id: RELEASE-EVAL-DEBUG
title: release-eval keeps failed transcripts, names failed checks and runs scenarios in parallel
status: active
owner: akmamun
app: cli
code: [scripts/release_eval.py, CONTRIBUTING.md]
test: make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG
tests: [plugin/cli/tests/]
depends_on: [RELEASE-EVAL, QA-MASS]
last_reviewed: 2026-12-25
---

# release-eval keeps failed transcripts, names failed checks and runs scenarios in parallel

## Purpose

`make release-eval` (RELEASE-EVAL) runs the six release scenarios with `evals/agent/runner.py`, but it does not pass the runner's `--keep-failed` or `--jobs` options (`scripts/release_eval.py:305-315`; the runner has both, `runner.py:1657` and `runner.py:1664`). So a `FAIL` row in the release notes says nothing about why: in v0.32.0, `init/01-confirm-stack` failed, and finding the cause needs a second paid run (plan item P1). The six scenarios also run one after another, about 20 to 30 minutes for v0.32.0. This change passes `--keep-failed build/release-eval` and `--jobs 3`, adds the runner's failed checks to the table, and prints how long the runner took. The paid calls stay the same. Expected outcome: every `FAIL` row whose failed checks are not only `runner_error` can be read from its kept transcript with no second paid run (v0.32.0: 0 of 1), and the runner's wall time, printed by the run, is at most 15 minutes (v0.32.0: about 20 to 30 minutes, one scenario at a time) (plan item P2, docs/proposals/2026-12-24-v033-plan.md).

## Users and scenarios

- The owner runs `make release-eval`. A scenario fails. Its row reads `FAIL` with the failed checks, such as `3:questions`, and `build/release-eval/<scenario name>-1.json` holds that run's turns. The maintainer reads it to find the cause instead of paying for another run.
- The owner runs `make release-eval` again for the same version. The folder holds only the new run's transcripts, so an old transcript is never taken for a new failure.
- Every scenario passes: the folder is empty or missing, and the `Failed checks` cells read `-`.

## Requirements

- When `make release-eval` starts the runner, the system shall pass `--jobs 3` and `--keep-failed build/release-eval`.
- When `make release-eval` starts the runner, the system shall first remove the transcripts of any earlier run from `build/release-eval`.
- When the runner finishes, the system shall print its wall time.
- When the system writes the `### Evals` table, the system shall name each failed scenario's failed checks in its row.

## Acceptance criteria

### RELEASE-EVAL-DEBUG-AC01: The runner keeps failed transcripts and runs 3 scenarios at once

- **Given** a release commit as in RELEASE-EVAL-AC01, and a folder `build/release-eval` that holds a file from an earlier run
- **When** `make release-eval PY=<p>` runs
- **Then** the runner command is RELEASE-EVAL-AC01's command with `--jobs 3 --keep-failed build/release-eval` added before the scenario files, the scenarios and their order unchanged (RELEASE-EVAL-AC01, amended)
- **And** `build/release-eval` is removed after the dist build and before the runner starts, so after the run it holds only the transcripts the runner wrote for this run's failed runs; if it cannot be removed, the run stops as in RELEASE-EVAL-AC04 (exit 2, `CHANGELOG.md` unchanged) and the message names the folder
- **And** a second runner call of RELEASE-EVAL-AC01 (the failed scenarios, run once more) uses `--keep-failed build/release-eval/rerun`, a folder removed with `build/release-eval`
- **And** after the runner calls exit 0 or 1, the run prints `release-eval: the runner took <m> min <s> s`, the sum of both calls, and when a `FAIL` or `flaky` row has a failed check other than `runner_error`, it also prints `release-eval: transcripts of the failed runs are in build/release-eval (first runs) and build/release-eval/rerun (re-runs)`; a `runner_error` has no transcript, and its cause is the runner's `runner_error <name>: ...` line on stderr

### RELEASE-EVAL-DEBUG-AC02: The table names the failed checks

- **Given** a finished run whose runner JSON gives `failed_checks` (check label to count) for each scenario, for example `{"3:questions": 1}` for `init/01-confirm-stack`
- **When** `make release-eval` writes the table of RELEASE-EVAL-AC02
- **Then** the table has a sixth column, `Failed checks`, after `Previous calls` (RELEASE-EVAL-AC02, amended); a `FAIL` or `FAIL (regression)` row gives the labels of both runs' `failed_checks`, each once, sorted and joined by `, ` (for example `3:questions`), with a `|` in a label written `\|` and each line break in a label (`\r\n`, `\n` or `\r`) written as one space, so a label never ends the table row; a `flaky` row gives its first run's labels; a `pass` or `skipped` row gives `-`
- **And** a previous table without the `Failed checks` column is still read as before (RELEASE-EVAL-AC03), and `make release-check` (RELEASE-EVAL-AC05) reads the new table the same as before
- **And** a runner row with no `failed_checks` object counts as runner output that is not the expected JSON: exit 2, `CHANGELOG.md` unchanged (RELEASE-EVAL-AC04)

## Constraints and non-goals

- Common practice followed: CI test runners keep the logs of failed tests as artifacts and name the failed assertion in the summary (pytest's short test summary, `--junitxml`); promptfoo shows the failed assertion of each test case.
- Same paid calls: `--jobs` only runs scenarios at once (each run already has its own temp folder, QA-MASS); the report keeps the scenario order.
- `--jobs 3` is fixed in `scripts/release_eval.py`, with no new option or make variable. A rate limit shows as `runner_error` in the `Failed checks` cell; lowering the value is a code change.
- The transcripts are the runner's own files (`<scenario name>-<run>.json`, QA-MASS-AC04); this spec adds no format. `build/` is git-ignored, so nothing is committed. Only the run removes the folder; `--check` never touches it.
- A run that ends in `runner_error` (agent exit not 0, timeout, rate limit) keeps no transcript: the runner saves one only after its checks ran (QA-MASS-AC04). Its cause is on stderr.
- The table stays the only committed record (RELEASE-EVAL); the wall time is printed, not written into `CHANGELOG.md`.
- Docs, with no test of their own: the module docstring of `scripts/release_eval.py` and the `make release-eval` bullet of `CONTRIBUTING.md` name `build/release-eval` as the folder of failed transcripts.
- Amends approved ACs, each through `specone amend` and the owner's approval once this spec is approved (D0034): RELEASE-EVAL-AC01 (the runner command adds `--jobs 3 --keep-failed build/release-eval`) and RELEASE-EVAL-AC02 (the table gains the `Failed checks` column). RELEASE-EVAL's non-goal "parallel scenarios (`--jobs` stays 1)" no longer holds. Not amended: RELEASE-EVAL-AC03 to AC06.
- Maintenance on `main`: only a maintainer script and its tests change, the dist does not ship them, so no version bump and no paid eval (v0.33 plan).
- No new dependency; standard library only.
- Tests: 1-2 per Then/And clause; no repeated cases; no layout checks. Tests use a stub runner; no test starts a model.

## Glossary

- **Transcript**: the runner's JSON file of one failed run: its turns, tools and failed checks (QA-MASS-AC04).
- **Failed checks**: the runner's `failed_checks` labels: `<check number>:<kind>` such as `3:questions`, `<check number>:<kind> (<error type>)` when a check itself raised, or `runner_error` when the run stopped with an error.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

- [x] Decided (recommended, owner to confirm): the failed checks go into a new last column, not into the `Result` cell, so `FAIL (regression)` and `FAIL (accepted: <reason>)` keep their exact form for `make release-check`.
- [x] Decided (recommended, owner to confirm): `--jobs 3` is fixed in the script, with no option.

## History

- 2026-12-24: Created from plan item P2 (docs/proposals/2026-12-24-v033-plan.md; P10 merged into it).
- 2026-12-24: Spec review applied: `runner_error` runs keep no transcript (AC01 message, Purpose, Constraint); wall-time target 15 minutes; Glossary lists all failed-check label forms.
- 2026-12-24: Amended by EVAL-FLAKY: RELEASE-EVAL-DEBUG-AC01, RELEASE-EVAL-DEBUG-AC02: the printed wall time sums both runner calls, the transcript message also names `build/release-eval/rerun`, and a `flaky` row lists its first run's failed checks. Applies only through `specone amend` after the owner approves EVAL-FLAKY. AC text unchanged.
- 2026-12-25: Ships in v0.33.0 with the batch (v0.33 scope); the Constraint "Maintenance on `main` ... no version bump" no longer holds. No AC changed.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-release-eval-debug.md.
- 2026-12-25: Amended by EVAL-FLAKY: RELEASE-EVAL-DEBUG-AC01, RELEASE-EVAL-DEBUG-AC02 amended: EVAL-FLAKY (v0.33): AC01 the second runner call keeps transcripts in build/release-eval/rerun, the printed wall time sums both calls, and the transcript message names both folders and covers a `flaky` row; AC02 a FAIL row lists both runs' failed checks once each, a `flaky` row its first run's.
- 2026-12-25: Done (full lane), amended AC01, AC02 (EVAL-FLAKY); change note changes/2026-12-25-release-eval-debug-2.md.
- 2026-12-25: RELEASE-EVAL-DEBUG-AC02 amended: fix: failed_cell escapes a pipe but not a line break in a failed-check label, so a newline would end the CHANGELOG Evals table row (review F1, table-label-newline-not-escaped)
- 2026-12-25: Done (quick lane); change note changes/2026-12-25-release-eval-debug-3.md.
- 2026-12-26: Amended by RELEASE-EVAL: RELEASE-EVAL-DEBUG-AC02: the `Failed checks` cell also writes as one space every other line boundary `str.splitlines()` knows, as the RELEASE-EVAL Constraints say (review F1). AC text unchanged.

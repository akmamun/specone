# Design: release-eval re-runs a failed scenario once and reports flaky results (EVAL-FLAKY)

## Host plan

None.

## Approach

In `run_eval`, the timed runner call moves into one helper that is used
twice. The second call runs only when some scenario failed (runs above 0 and
not `passed(row)`), gets only the failed files in `SCENARIOS` order, and keeps
its transcripts in `build/release-eval/rerun` (`KEEP_DIR + "/rerun"`), with
the same options otherwise. `parse_report` takes the expected row count, so a
re-run that reports another number of scenarios exits 2; exit codes, bad JSON
and Ctrl-C already go through `EvalError` and `KeyboardInterrupt`. The printed
wall time adds both calls, and the transcript message names both folders
when a `FAIL` or `flaky` row has a check other than `runner_error`.

`build_table` merges each re-run row into its first-run row by index: the new
header line, the `flaky` result, summed `Agent calls`, the first run's labels
for a `flaky` row and both runs' labels (each once, sorted) for a `FAIL` row.
A previous `flaky` counts as a pass for the regression check. `check()` needs
no change: it fails only on `FAIL (regression)` or an acceptance with no
reason, so a `flaky` row already passes; a test proves it.

Rejected: running every scenario 2 or 3 times (costs more; the spec turned it
down); a separate rerun script (a second way to start the runner); a flaky
history file (a non-goal).

Risk: the test stub returns one report for every runner call, so tests with
failed rows need a re-run report.

## Files to change

| File | Change | ACs |
|---|---|---|
| `scripts/release_eval.py` | re-run of the failed scenarios, `parse_report` count, summed time, both transcript folders; `flaky` result, header, calls, labels, previous `flaky` counts as a pass; docstring | EVAL-FLAKY-AC01, EVAL-FLAKY-AC02 |
| `CONTRIBUTING.md` | the `make release-eval` bullet: a failed scenario runs once more; what `flaky` means | EVAL-FLAKY-AC01, EVAL-FLAKY-AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (`subprocess.Popen`, `json`, `shutil.rmtree`, `time.monotonic`) | python >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for EVAL-FLAKY-AC01 in `plugin/cli/tests/test_release_eval.py`: give the Eval stub a `rerun` result list (default: the failed rows fail again) and log each runner argv; check that the second call has the same options except `--keep-failed build/release-eval/rerun` and gets only the failed files in order; no second call when nothing fails (passed and skipped rows are not re-run); the wall time is the sum of both calls (clock helper); the transcript message names both folders, also for a `flaky` row; a second call that cannot start, exits 2, reports the wrong count or gives bad JSON exits 2 with the changelog unchanged; Ctrl-C exits 130. Update the existing transcript-line test. (covers: EVAL-FLAKY-AC01)
- [x] 1.2 Write failing tests for EVAL-FLAKY-AC02: the new header line; pass, `flaky`, `FAIL` and `skipped` results; summed Agent calls; `flaky` labels are the first run's, `FAIL` labels are both runs' labels once each, sorted; `flaky` is never a regression and the exit code stays 0; a previous `flaky` followed by two failures gives `FAIL (regression)` and exit 1; release-check passes a `flaky` row. Update the RELEASE-EVAL and RELEASE-EVAL-DEBUG expectations that change (header line, Agent calls of FAIL rows, Failed checks of flaky rows). (covers: EVAL-FLAKY-AC02)
- [x] 2.1 Re-run in `run_eval`: a helper for one timed runner call, `parse_report(out, expected)`, the second call on the failed files with `KEEP_DIR + "/rerun"`, summed wall time, a message that names both folders (covers: EVAL-FLAKY-AC01; reuse: `run` (scripts/release_eval.py:81), `parse_report` (scripts/release_eval.py:234), `passed` (scripts/release_eval.py:261), `has_transcript` (scripts/release_eval.py:301))
- [ ] 2.2 `build_table` takes the re-run rows: header text, `flaky` result, summed calls, labels, regression when the previous result is `pass` or `flaky` (covers: EVAL-FLAKY-AC02; reuse: `build_table` (scripts/release_eval.py:268), `failed_cell` (scripts/release_eval.py:256))
- [ ] 2.3 The module docstring and the CONTRIBUTING.md `make release-eval` bullet say that a failed scenario runs once more and what `flaky` means (covers: EVAL-FLAKY-AC01, EVAL-FLAKY-AC02; reuse: the existing docstring (scripts/release_eval.py:1))

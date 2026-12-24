# Design: release-eval keeps failed transcripts, names failed checks and runs scenarios in parallel (RELEASE-EVAL-DEBUG)

## Host plan

None.

## Approach

Extend `run_eval` in `scripts/release_eval.py`, in its existing style: module
constants (`KEEP_DIR = "build/release-eval"`, `JOBS = "3"`) and module-level
callables that tests can stub (`run`, `head_commit`, new `CLOCK`). The runner
argv gains `--jobs 3 --keep-failed build/release-eval` before the scenario
files. After the dist build, `shutil.rmtree(root / KEEP_DIR)` runs; a
`FileNotFoundError` is fine, and any other `OSError` raises `EvalError` naming
the folder (exit 2, `CHANGELOG.md` unchanged). The runner call is timed with
`CLOCK()` before and after, and the run prints
`release-eval: the runner took <m> min <s> s`. It prints the transcript line
when a row that is not a pass and has runs above 0 has a label other than
`runner_error`. `parse_report` requires `failed_checks` to be a dict.
`build_table` adds the sixth cell through `failed_cell(labels)`: the labels
sorted, a `|` written as `\|`, joined by `, `, and `-` for a pass or a skipped
row. `read_table` and `check` already read cells by header name, so old
5-column tables and `make release-check` keep working.

Rejected: a make variable or option for jobs (the spec fixes 3); putting the
checks in the `Result` cell (it would break release-check); patching `time`
globally in tests (the module is shared); a separate transcript-format module
(the spec adds no format).

EVAL-FLAKY builds on this: the elapsed time is kept in a variable, and
`failed_cell` takes any set of labels, so a second call can add its time and
merge its labels.

## Files to change

| File | Change | ACs |
|---|---|---|
| `scripts/release_eval.py` | argv options, folder removal, CLOCK with the wall-time and transcript prints, `failed_checks` check, `Failed checks` column, docstring | RELEASE-EVAL-DEBUG-AC01, RELEASE-EVAL-DEBUG-AC02 |
| `CONTRIBUTING.md` | the `make release-eval` bullet names `build/release-eval` | RELEASE-EVAL-DEBUG-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `shutil.rmtree`, `time.monotonic` | python >=3.11 | stack.md |
| runner `--jobs`, `--keep-failed`, `failed_checks` | repo code | evals/agent/runner.py:1657, :1664, :1280 |

## New dependencies

None.

## Tasks

- [x] 1.1.1 Write failing tests for RELEASE-EVAL-DEBUG-AC01 in `plugin/cli/tests/test_release_eval.py`: the argv has `--jobs 3 --keep-failed build/release-eval` before the scenarios (update the RELEASE-EVAL-AC01 argv test to the amended form); an old file in `build/release-eval` is gone before the runner call; a file at `build/release-eval` makes the run exit 2 with the changelog unchanged and the folder named; the wall-time line from a stubbed CLOCK; the transcript line shown for `3:questions` but not when the only label is `runner_error`. (covers: RELEASE-EVAL-DEBUG-AC01)
- [x] 1.1.2 Write failing tests for RELEASE-EVAL-DEBUG-AC02 in `plugin/cli/tests/test_release_eval.py`: the sixth column `Failed checks` with sorted, escaped labels, and `-` for pass and skipped (update the 5-column table expectations to the amended form); an old 5-column previous table still read; release-check passes on the new table; a row with no `failed_checks` exits 2 with the changelog unchanged. (covers: RELEASE-EVAL-DEBUG-AC02)
- [x] 2.1 argv options, removal of KEEP_DIR after the build, CLOCK timing and the two prints in `run_eval` (covers: RELEASE-EVAL-DEBUG-AC01; reuse: stub seam `run` (scripts/release_eval.py:67), EvalError exit 2 (scripts/release_eval.py:60))
- [x] 2.2 `failed_checks` check in `parse_report`, `Failed checks` in COLUMNS, `failed_cell` used by `build_table` (covers: RELEASE-EVAL-DEBUG-AC02; reuse: `parse_report` (scripts/release_eval.py:220), `build_table` (scripts/release_eval.py:240), `read_table` by header (scripts/release_eval.py:169))
- [x] 2.3 The module docstring and the CONTRIBUTING.md `make release-eval` bullet name `build/release-eval` (covers: RELEASE-EVAL-DEBUG-AC01; reuse: the existing docstring (scripts/release_eval.py:1))

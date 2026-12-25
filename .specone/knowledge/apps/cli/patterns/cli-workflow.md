## How testrun times out and stops a whole run

- Use: `_execute` in `plugin/cli/src/specone/workflow.py` starts the command in its own session with a random `SPECONE_TESTRUN_<hex>=1` environment entry; `_wait` and `duration_s` use `_run_clock`; at the timeout `_kill_group` stops the group, kills what `_run_processes` finds (descendants from one `ps` snapshot plus marked processes: `ps -E` on macOS, `/proc/<pid>/environ` on Linux), then kills the group
- Helper: `_run_clock` (sleep-counting clock: macOS `CLOCK_MONOTONIC`, Linux `CLOCK_BOOTTIME`); never time a run with `time.monotonic`, which stops while the computer sleeps
- Paths: `plugin/cli/src/specone/workflow.py`, `plugin/cli/tests/test_testrun_timeout.py`
- Why: CLI-WORKFLOW-AC10 needs the run stopped within timeout + 10 s; `KILL_BUDGET_S` (4) plus `OUTPUT_GRACE_S` (5) keep the grace under 10 s, so keep their sum below 10 when changing either.
<!-- source: plugin/cli/src/specone/workflow.py:2111, updated: 2026-12-25 -->

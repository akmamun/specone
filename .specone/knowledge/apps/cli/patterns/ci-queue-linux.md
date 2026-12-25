# Patterns (cli): CI-QUEUE-LINUX

## How a CI test checks the os-tests runner and step condition

- Use: `plugin/cli/tests/test_ci_docs_fast.py:132` (asserts `runs_on(block) == RUNS_ON`, then for each case in `CASES` (OS, event) checks with `evaluate` the runner and that the steps are skipped exactly when the runner is not `matrix.os`)
- Helper: `RUNS_ON` and `runs_on` in `plugin/cli/tests/test_ci_queue_macos.py`; `OS_STEP_IF` in `plugin/cli/tests/test_ci_hygiene.py`; `evaluate` in `plugin/cli/tests/test_ci_docs_fast.py`. When the condition changes, edit these constants once; do not copy the expression into a test.
- Paths: `plugin/cli/tests/test_ci_queue_macos.py`, `plugin/cli/tests/test_ci_hygiene.py`, `plugin/cli/tests/test_ci_docs_fast.py`

<!-- source: plugin/cli/tests/test_ci_queue_macos.py:19, updated: 2026-12-25 -->

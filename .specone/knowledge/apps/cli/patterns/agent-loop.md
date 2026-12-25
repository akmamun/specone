## How we keep the same testrun from running twice at once

- Use: `plugin/cli/src/specone/workflow.py:2561`. A clean-tree green reuse run, or a verify run with `--skip-proven`, first tries `locked(..., wait=False)`; when busy it prints one waiting line, then waits. With the lock held it checks for reuse again before it runs, and keeps the lock until the run record is written.
- Helper: `_run_lock_path` in `plugin/cli/src/specone/workflow.py` (`<git dir>/specone/runs/<sha256 of commit, command_sha256, cwd>`, one lock per worktree) with `locked` in `plugin/cli/src/specone/state.py` (an OS lock, no stale file)
- Paths: `plugin/cli/src/specone/workflow.py`, `plugin/cli/src/specone/state.py`

<!-- source: plugin/cli/src/specone/workflow.py:2629, updated: 2026-12-25 -->

## How we tell whether `check` already runs a spec's test

- Use: `plugin/cli/src/specone/workflow.py:960` (the done gate leaves out the spec `test`; also `plugin/cli/src/specone/context.py:426` and `plugin/cli/src/specone/validate.py:731`)
- Helper: `spec_test_in_check` in `plugin/cli/src/specone/project.py`: true when the app sets a non-blank `check` and the spec's `test` equals the app's `test` after trimming spaces.
- Paths: `plugin/cli/src/specone/project.py`, `plugin/cli/src/specone/workflow.py`, `plugin/cli/src/specone/validate.py`, `plugin/cli/src/specone/context.py`

<!-- source: plugin/cli/src/specone/project.py:219, updated: 2026-12-25 -->

## How we run make check and the commit hook

- Use: `Makefile:84` (`make check` calls `scripts/check_jobs.py`: jobs run at once, failing logs print last, then `FAILED: <jobs>`, so testrun's 4000-character `output_tail` keeps the failure)
- Helper: `scripts/check_jobs.py`; `make setup` runs `scripts/install_hook.py` (`Makefile:18`), which copies the hook into the git hooks folder (a snapshot: a changed hook needs `make setup` again) and keeps another `core.hooksPath` or a foreign `pre-commit`, and `scripts/hooks/pre-commit` runs ruff on staged `.py` content; `make lint` runs `scripts/dup_check.py` as a warning only
- Paths: `Makefile`, `scripts/check_jobs.py`, `scripts/hooks/pre-commit`, `scripts/install_hook.py`, `scripts/dup_check.py`

<!-- source: Makefile:84, updated: 2026-12-25 -->

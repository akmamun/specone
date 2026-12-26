# Patterns (cli, CLEAN-RUN)

## How a clean run holds and frees its checkout lock

<!-- source: plugin/cli/src/specone/checkout.py:116, updated: 2026-12-26 -->
- Use: `plugin/cli/src/specone/checkout.py:116` (`_own_lock`: takes the run's OS lock on `<git common dir>/specone/clean-runs/<name>.lock` without waiting, through `state.locked(wait=False)`; a lock it cannot take, or a file a sweep deleted, falls back at once with "cannot lock the clean checkout: <reason>", no retry)
- Helper: `_drop_lock` deletes the file while the lock is held, then releases it (Windows: release, then delete); `_remove_killed` sweeps `specone-run-*` checkouts whose lock is free before each clean run; a checkout that could not be removed keeps its lock in `_KEPT_LOCKS` until the process ends. Never use a pid file
- Paths: `plugin/cli/src/specone/checkout.py`, `plugin/cli/src/specone/state.py`

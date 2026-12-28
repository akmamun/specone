## How a read-modify-write of a project file stays atomic

<!-- source: plugin/cli/src/specone/audit.py:3081, updated: 2026-12-28 -->
- Use: `plugin/cli/src/specone/audit.py:3081` (`run_waive` reads and writes under `locked(local_file(...))`)
- Helper: the lock sits in `.specone/state/`; `runtime_dir` refuses a symlink out of the root, so the command writes nothing
- Paths: `plugin/cli/src/specone/audit.py`, `plugin/cli/src/specone/state.py`

## How a written file gets its normal mode

<!-- source: plugin/cli/src/specone/state.py:772, updated: 2026-12-28 -->
- Use: `plugin/cli/src/specone/state.py:772` (`_UMASK` read once at import)
- Helper: never call `os.umask` after import; another thread's new files would get mode 0666
- Paths: `plugin/cli/src/specone/state.py`

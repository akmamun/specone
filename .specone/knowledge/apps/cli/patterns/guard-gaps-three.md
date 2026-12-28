## How the guard reads a file a command names

- Use: `plugin/cli/src/specone/guard.py:2579` (patch file); `plugin/cli/src/specone/guard.py:4528` (curl/wget body file)
- Helper: `_read_project_file` in `plugin/cli/src/specone/guard.py` (inside the project, regular file via fstat, non-blocking open, size cap, UTF-8 with replace, None means fail open); share one `BodyBudget` per hook call for the 1 MB total
- Paths: `plugin/cli/src/specone/guard.py`
<!-- source: plugin/cli/src/specone/guard.py:2596, updated: 2026-12-28 -->

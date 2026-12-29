## How the guard reads a file a command names

- Use: `plugin/cli/src/specone/guard.py:2853` (patch file); `plugin/cli/src/specone/guard.py:5208` (curl/wget body file)
- Helper: `_read_project_file` in `plugin/cli/src/specone/guard.py` (project, regular file, size cap; None = fail open); one `BodyBudget` per hook call (1 MB)
- Paths: `plugin/cli/src/specone/guard.py`
<!-- source: plugin/cli/src/specone/guard.py:2873, updated: 2026-12-29 -->

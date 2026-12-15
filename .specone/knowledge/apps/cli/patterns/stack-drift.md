## How CLI output shows names and values from the repo

- Use: `plugin/cli/src/specone/stack/cmd.py` (stack_new_app and stack_changed messages, hints and `file` fields)
- Helper: `escape` (control characters as `\xNN`, no cut), `quote` (escape plus a 200-character cut, for one quoted spec line) and `shell_arg` (an app name as is when it matches `APP_NAME_RE`, else shell-quoted and escaped) in `plugin/cli/src/specone/validate.py`
- Escape each item, never a joined list with `quote` (the cut drops items); put an app name into a suggested command only through `shell_arg`
- Paths: `plugin/cli/src/specone/validate.py`, `plugin/cli/src/specone/stack/cmd.py`, `plugin/cli/src/specone/context.py`
<!-- source: plugin/cli/src/specone/validate.py:593, updated: 2026-12-15 -->

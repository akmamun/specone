## How an app setting becomes a testrun default

- Use: `plugin/cli/src/specone/workflow.py:1567` (`_run_timeout`: `--timeout`, else the app's `timeout_s`, else 900)
- Helper: `load_config` checks the value at load (`plugin/cli/src/specone/project.py:112`) and names the app and key; add a per-app default the same way, with no CLI flag
- Paths: `plugin/cli/src/specone/workflow.py`, `plugin/cli/src/specone/project.py`
<!-- source: plugin/cli/src/specone/workflow.py:1567, updated: 2026-12-28 -->

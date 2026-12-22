## SCHEDULED-AUDIT: specone init` writes GitHub workflows into the user's repo only on req

`specone init` writes GitHub workflows into the user's repo only on request (`--audit-schedule`, `--pr-check`), from `templates/<name>.yml.tmpl` with `{{VERSION}}` filled in, through `_workflow_file`. It never changes an existing file: if the first line is not `# written by specone <version>`, it warns `<prefix>_exists`; if an older version wrote it, it warns `<prefix>_outdated` (delete the file and run again); if the same or a newer version wrote it, it keeps the file and gives no warning (SCHEDULED-AUDIT-AC01).

- Paths: `plugin/cli/src/specone/init.py`
<!-- source: plugin/cli/src/specone/init.py:1147, updated: 2026-12-22 -->

## How we test a workflow file that init writes
- Use: `plugin/cli/tests/test_scheduled_audit.py:291` (`WorkflowSafetyTests.workflow` runs `specone init --audit-schedule` in a temp project and reads the written file; the tests check its keys with the small line-based helpers `blocks`, `child_keys` and `run_scripts`, with no YAML dependency)
- Helper: `blocks`, `child_keys`, `run_scripts` in `plugin/cli/tests/test_scheduled_audit.py`
- Paths: `plugin/cli/src/specone/templates/*.yml.tmpl`, `plugin/cli/tests/test_scheduled_audit.py`
<!-- source: plugin/cli/tests/test_scheduled_audit.py:117, updated: 2026-12-22 -->

## How tests read `specone status --json` rows

- Use: `plugin/cli/tests/test_legacy_specs.py:85`
- Helper: `status_rows` in `plugin/cli/tests/flow_support.py` (runs `status --json`, checks exit 0, the `status-1` schema and the `specone.status/1` tag, returns rows indexed by spec ID)
- Paths: `plugin/cli/tests/flow_support.py`, `plugin/cli/tests/test_legacy_specs.py`
<!-- source: plugin/cli/tests/flow_support.py:211, updated: 2026-12-14 -->

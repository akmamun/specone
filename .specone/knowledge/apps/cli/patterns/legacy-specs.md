## How tests read `specone status --json` rows

- Use: `plugin/cli/tests/test_legacy_specs.py:85`
- Helper: `status_rows` in `plugin/cli/tests/flow_support.py` (runs `status --json`, checks exit 0, the `status-1` schema and the `specone.status/1` tag, returns rows indexed by spec ID)
- Paths: `plugin/cli/tests/flow_support.py`, `plugin/cli/tests/test_legacy_specs.py`
<!-- source: plugin/cli/tests/flow_support.py:211, updated: 2026-12-14 -->

## How we tell a spec that lost its state file from a legacy spec

- Use: `plugin/cli/src/specone/status.py:67`
- Helper: `lost_state` in `plugin/cli/src/specone/state.py`
- Paths: `plugin/cli/src/specone/state.py`, `plugin/cli/src/specone/status.py`, `plugin/cli/src/specone/context.py`

<!-- source: plugin/cli/src/specone/state.py:354, updated: 2026-12-18 -->

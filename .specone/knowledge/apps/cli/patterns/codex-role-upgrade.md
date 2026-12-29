## Where test data that quotes AC IDs lives

- Use: `specs/features/codex-role-upgrade/fixtures/v0.34.0/` (shipped role texts quote example AC IDs such as made-up ones in the test-writer role)
- Helper: files under `plugin/cli/tests/` may not name an unknown AC (TEST-HYGIENE-AC03); a spec folder never counts as tests (CLI-TRACE-AC01), so keep such fixtures there
- Paths: `plugin/cli/tests/test_codex_role_upgrade.py`, `plugin/cli/src/specone/trace.py`
<!-- source: plugin/cli/src/specone/trace.py:572, updated: 2026-12-28 -->

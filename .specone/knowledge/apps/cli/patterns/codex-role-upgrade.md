## How init upgrades a file an older specone wrote

- Use: `plugin/cli/src/specone/codex_agents.py:31` (`SHIPPED_ROLES`: SHA-256 of each released role text, per role; exact bytes, no normalization), like `SHIPPED_LAUNCHERS` (`plugin/cli/src/specone/init.py:118`) for the launcher
- Helper: only a positive hash match plans `update`; `still_shipped` (`plugin/cli/src/specone/codex_agents.py:88`) hashes again in `apply_plan` and a mismatch is kept with the warning. A release that changes a role adds its hash (a test fails until it does)
- Paths: `plugin/cli/src/specone/codex_agents.py`, `plugin/cli/src/specone/init.py`, `plugin/cli/tests/test_codex_role_upgrade.py`
<!-- source: plugin/cli/src/specone/codex_agents.py:31, updated: 2026-12-28 -->

## Where test data that quotes AC IDs lives

- Use: `specs/features/codex-role-upgrade/fixtures/v0.34.0/` (shipped role texts quote example AC IDs such as made-up ones in the test-writer role)
- Helper: files under `plugin/cli/tests/` count as tests and may not name an unknown AC (TEST-HYGIENE-AC03); a spec's own folder never counts as tests (CLI-TRACE-AC01), so keep such fixtures there and read them from the test by repo path
- Paths: `plugin/cli/tests/test_codex_role_upgrade.py`, `plugin/cli/src/specone/trace.py`
<!-- source: plugin/cli/src/specone/trace.py:572, updated: 2026-12-28 -->

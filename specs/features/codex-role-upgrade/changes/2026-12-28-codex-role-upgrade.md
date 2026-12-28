# Change note: init upgrades Codex role files an older specone wrote (CODEX-ROLE-UPGRADE)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/codex-role-upgrade/spec.md`
- Commit range: 7a39f78d..HEAD (the spec's recorded branch base)
- Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

`specone init --tools codex` now rewrites a `.codex/agents/specone-<role>.toml`
file whose exact bytes are a role text an earlier specone release wrote for
that role. The row in `codex_agents` says `update`, the text report says
`updated <path>` (`would update <path>` with `--dry-run`, which writes
nothing), and the `git add` line names the file. Every other differing role
file is kept with the `codex_agent_not_added` warning, as before: an edited
file, another role's text, a link, an unreadable file, a linked `.codex`
folder, a name defined elsewhere or a role whose instructions are missing.
Init hashes the file again right before it writes; a file edited after the
plan is kept with the warning, and init still exits 0. The CLI keeps the
list of shipped role hashes (`SHIPPED_ROLES`, from v0.34.0 on); a test fails
when the current role text is not listed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CODEX-ROLE-UPGRADE-AC01 | new | `plugin/cli/tests/test_codex_role_upgrade.py` |
| CODEX-ROLE-UPGRADE-AC02 | new | `plugin/cli/tests/test_codex_role_upgrade.py` |
| CODEX-ROLE-UPGRADE-AC03 | new | `plugin/cli/tests/test_codex_role_upgrade.py` |

## Decisions made during the work

- The seven v0.34.0 role fixtures were rendered from the release commit
  `4cdfdae7` and live in `specs/features/codex-role-upgrade/fixtures/v0.34.0/`,
  not under `plugin/cli/tests/`: their text quotes example AC IDs, which a
  test file may not name (TEST-HYGIENE-AC03), and a spec's own folder never
  counts as tests (CLI-TRACE-AC01). Found by the first verify run.
- CODEX-AGENTS-AC01 is amended by a History line in CODEX-AGENTS (AC text
  unchanged), as the spec's Constraints say.
- No waivers and no forced moves.

## Follow-ups

- A release that changes a role text adds that role's new hash to
  `SHIPPED_ROLES` in `plugin/cli/src/specone/codex_agents.py`.

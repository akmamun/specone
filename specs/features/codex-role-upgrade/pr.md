feat(CODEX-ROLE-UPGRADE): init upgrades Codex role files an older specone wrote

## What changed

`specone init --tools codex` now rewrites a Codex role file whose exact bytes
are a role text an earlier specone release wrote for that role (row `update`,
text `updated <path>`, `would update <path>` with `--dry-run`). Every other
differing role file is kept with the `codex_agent_not_added` warning, as
before, and a file edited between the plan and the write is kept too (init
hashes it again right before writing). `docs/cli-json.md` and the init schema
list the `update` action.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CODEX-ROLE-UPGRADE-AC01 | init rewrites an unedited older role file | `plugin/cli/tests/test_codex_role_upgrade.py` |
| CODEX-ROLE-UPGRADE-AC02 | every other differing role file is kept (fail closed) | `plugin/cli/tests/test_codex_role_upgrade.py` |
| CODEX-ROLE-UPGRADE-AC03 | the shipped list covers every released role text | `plugin/cli/tests/test_codex_role_upgrade.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CODEX-ROLE-UPGRADE` | 2 | 2026-12-28T13:47:22Z |
| green | `make -C ../.. test-spec SPEC=CODEX-ROLE-UPGRADE` | 0 | 2026-12-28T14:10:24Z |

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-28-codex-role-upgrade.md](changes/2026-12-28-codex-role-upgrade.md)

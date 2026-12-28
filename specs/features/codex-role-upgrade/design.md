# Design: init upgrades Codex role files an older specone wrote (CODEX-ROLE-UPGRADE)

## Host plan

None.

## Approach

Follow the launcher upgrade (GUARD-SELF-AC07, `SHIPPED_LAUNCHERS` in
`init.py`): `codex_agents.py` gets `SHIPPED_ROLES`, one frozenset of SHA-256
hex digests per role. In `codex_agents.plan`, a role file that exists, was
read (so it is a regular, non-linked file in real folders), differs from the
rendered text, has no other definition of its name and whose bytes hash to a
listed value for that role becomes an `update` (content = the rendered text);
everything else stays as today (fail closed). `plan_init` maps that agent to a
`PlannedFile(..., "update", ...)`, so the existing report words (`updated`,
`would update`) and the `git add` command cover it with no new code.
`apply_plan` keeps today's symlink/unsafe-folder refusal (exit 1) and then
re-hashes a planned role `update` right before writing (`codex_agents.
still_shipped`); a mismatch or read error leaves the file unwritten, and
`plan_init` turns it back into a kept file with the `codex_agent_not_added`
warning and row `not_added` (exit 0). Docs (`docs/cli-json.md`, the init
schema) list `update`.

Rejected: normalizing line endings before hashing (spec says exact bytes);
a generic "shipped files" registry shared with launchers (launchers need
placeholder normalization, roles do not; one frozenset per role is simpler);
storing hashes in a data file (the spec puts the list in the CLI next to the
role code).

Risk: a later release that changes a role text must add its hash; the AC03
test fails until it does.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/codex_agents.py | `SHIPPED_ROLES`, `shipped()`, `still_shipped()`, `Agent.update` and the `update` row action; plan marks shipped texts for update | CODEX-ROLE-UPGRADE-AC01, CODEX-ROLE-UPGRADE-AC02, CODEX-ROLE-UPGRADE-AC03 |
| plugin/cli/src/specone/init.py | `update` planned file for a role; re-hash before write in `apply_plan`; a role changed since the plan is kept with the warning | CODEX-ROLE-UPGRADE-AC01, CODEX-ROLE-UPGRADE-AC02 |
| plugin/cli/ARCHITECTURE.md | `codex_agents.py` row names the upgrade | CODEX-ROLE-UPGRADE-AC01 |
| docs/cli-json.md | `codex_agents` actions include `update`; `codex_agent_not_added` wording | CODEX-ROLE-UPGRADE-AC01 |
| docs/schemas/init-1.schema.json | `update` in the `codex_agents` action enum and description | CODEX-ROLE-UPGRADE-AC01 |
| plugin/cli/tests/test_codex_role_upgrade.py | New: tests for the three ACs | CODEX-ROLE-UPGRADE-AC01, CODEX-ROLE-UPGRADE-AC02, CODEX-ROLE-UPGRADE-AC03 |
| specs/features/codex-role-upgrade/fixtures/v0.34.0/ | New: the seven role files v0.34.0 writes (rendered from release commit 4cdfdae7); in the spec's folder because their text quotes example AC IDs that a test file may not name (TEST-HYGIENE-AC03), and spec folders never count as tests (CLI-TRACE-AC01) | CODEX-ROLE-UPGRADE-AC03 |
| CHANGELOG.md | One line in the 0.34.0 section | CODEX-ROLE-UPGRADE-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python `hashlib.sha256` | Python 3.11+ stdlib | stack.md; code in plugin/cli/src/specone/init.py (`_shipped_launcher`) |
| `secrets.read_bounded` / `read_text_bounded` | in repo | code in plugin/cli/src/specone/secrets.py |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for AC01, AC02 and AC03, with the v0.34.0 fixtures (covers: CODEX-ROLE-UPGRADE-AC01, CODEX-ROLE-UPGRADE-AC02, CODEX-ROLE-UPGRADE-AC03)
- [x] 1.2 `SHIPPED_ROLES` and the update decision in `codex_agents.plan` (covers: CODEX-ROLE-UPGRADE-AC01, CODEX-ROLE-UPGRADE-AC02, CODEX-ROLE-UPGRADE-AC03; reuse: `_shipped_launcher` / `SHIPPED_LAUNCHERS` (plugin/cli/src/specone/init.py:118))
- [x] 1.3 `update` planned file, re-hash before write and the kept fallback in `init.py` (covers: CODEX-ROLE-UPGRADE-AC01, CODEX-ROLE-UPGRADE-AC02; reuse: `apply_plan` unwritten list (plugin/cli/src/specone/init.py:1933))
- [x] 1.4 Docs: `docs/cli-json.md` and the init schema list `update` (covers: CODEX-ROLE-UPGRADE-AC01; reuse: the `guard_hooks` `update` wording (docs/cli-json.md:77))

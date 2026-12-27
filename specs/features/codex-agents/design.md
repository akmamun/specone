# Design: Codex agents (CODEX-AGENTS)

## Host plan

None.

## Approach

Render repo-local TOML from the seven portable Markdown references. Preserve
custom definitions and fall back inline when a role is unavailable. Codex
step instructions map existing calls to roles. Exercise the real launcher
in a linked worktree. Keep the paid continuation probe opt-in and score
only recorded evidence from disposable fixtures.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/init.py | Plan and report role files | AC01 AC03 |
| plugin/cli/src/specone/codex_agents.py | Role rendering and conflict checks | AC01 |
| docs/schemas/init-1.schema.json | Role rows | AC01 |
| docs/cli-json.md | Role report contract | AC01 |
| docs/install.md | Linked worktree setup and trust | AC03 |
| plugin/cli/src/specone/templates/AGENTS.md | Dispatch and fallback | AC02 |
| plugin/cli/src/specone/templates/skills/ | Regenerate portable guidance | AC02 |
| plugin/skills/ | Role routing | AC02 |
| scripts/tool_live.py | Opt-in Codex continuation | AC04 |
| scripts/codex_continuation.py | Fixture isolation and scoring | AC04 |
| CONTRIBUTING.md | Live check instructions | AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib | 3.11+ | stack.md |
| Codex project agents | 0.180.0 | Codex CLI and official subagents docs |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for the installer, dispatch, worktree and continuation evidence (covers: CODEX-AGENTS-AC01, CODEX-AGENTS-AC02, CODEX-AGENTS-AC03, CODEX-AGENTS-AC04)
- [x] 1.2 Install roles safely in each checkout, report results and document setup (covers: CODEX-AGENTS-AC01, CODEX-AGENTS-AC03; reuse: plan_init (plugin/cli/src/specone/init.py:1635))
- [x] 1.3 Prefer authorized roles and keep inline fallback and owner gates (covers: CODEX-AGENTS-AC02; reuse: step dispatch (plugin/skills/spec/SKILL.md:144))
- [x] 1.4 Implement the isolated opt-in continuation run and evidence scorer (covers: CODEX-AGENTS-AC04; reuse: live harness (scripts/tool_live.py:206))

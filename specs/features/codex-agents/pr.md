feat(CODEX-AGENTS): native Codex roles and verified continuation across worktrees

## What changed

- `specone init --tools codex` now also writes seven native Codex roles, `.codex/agents/specone-<role>.toml` (architect, implementer, knowledge-curator, reviewer-security, reviewer-spec-compliance, spec-reviewer, test-writer), built from the bundled role references. Preview writes nothing; a repeat run keeps user edits, never duplicates a role and warns on a conflict.
- When `.codex` or `.codex/agents` is a symlink or not a real folder, init writes no role and no guard hook there and warns. The printed `git add` line names each written role file.
- The Codex skills and the generated `AGENTS.md` hand each step to the matching role when delegation is available and authorized, else run its checklist inline. Roles never approve, waive, push or grant trust.
- Setup can be repeated in a linked worktree (also with a space in the path) and leaves the main checkout alone.
- `scripts/tool_live.py --codex-continuation` (owner only, paid) checks that Codex resumes a full, a quick and a stale spec from recorded state; `--codex-skills` is the free skills listing check.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CODEX-AGENTS-AC01 | Install seven native roles safely | plugin/cli/tests/test_codex_agents.py, plugin/cli/tests/test_tool_live.py |
| CODEX-AGENTS-AC02 | Dispatch the right step and preserve human decisions | plugin/cli/tests/test_codex_agents.py |
| CODEX-AGENTS-AC03 | Repeat setup in a linked worktree | plugin/cli/tests/test_codex_agents.py, plugin/cli/tests/test_tool_live.py |
| CODEX-AGENTS-AC04 | Measure continuation in a real Codex session | plugin/cli/tests/test_tool_live.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CODEX-AGENTS` | 2 | 2026-12-27T11:10:44Z |
| green | `make -C ../.. test-spec SPEC=CODEX-AGENTS` | 0 | 2026-12-27T12:13:30Z |
| green (review fix F4 F5, no behavior change) | `make -C ../.. test` | 0 | 2026-12-27T12:17:41Z |

Verify: `make -C ../.. check` passed (exit 0) at 2026-12-27T12:23:12Z.

## Review

Review: 7 findings; by severity: blocker 0, major 2, minor 3, nit 2; by lens: security 2, spec-compliance 5; open 3, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-codex-agents.md](changes/2026-12-27-codex-agents.md)

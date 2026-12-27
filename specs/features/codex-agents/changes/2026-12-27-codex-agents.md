# Change note: Native Codex roles and verified continuation across worktrees (CODEX-AGENTS)

- Type: feature
- Date: 2026-12-27
- Spec: `specs/features/codex-agents/spec.md`
- Commit range: a156a05a82930084cfcc41f75c040c322209ba11..HEAD
- Review: 7 findings; by severity: blocker 0, major 2, minor 3, nit 2; by lens: security 2, spec-compliance 5; open 3, fixed 4, waived 0.

## What changed

- `specone init --tools codex` now also writes seven native Codex roles, `.codex/agents/specone-<role>.toml` (architect, implementer, knowledge-curator, reviewer-security, reviewer-spec-compliance, spec-reviewer, test-writer), built from the bundled role references. Preview writes nothing; a repeat run keeps user edits, never duplicates a role and warns on a conflict.
- When `.codex` or `.codex/agents` is a symlink or not a real folder, init writes no role and no guard hook there and warns. The printed `git add` line names each written role file.
- The Codex skills and the generated `AGENTS.md` hand each step to the matching role when delegation is available and authorized, else run its checklist inline. Roles never approve, waive, push or grant trust.
- Setup can be repeated in a linked worktree (also with a space in the path) and leaves the main checkout alone.
- `scripts/tool_live.py --codex-continuation` (owner only, paid) checks that Codex resumes a full, a quick and a stale spec from recorded state; `--codex-skills` is the free skills listing check.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CODEX-AGENTS-AC01 Install seven native roles safely | new | `plugin/cli/tests/test_codex_agents.py`, `plugin/cli/tests/test_tool_live.py` |
| CODEX-AGENTS-AC02 Dispatch the right step and preserve human decisions | new | `plugin/cli/tests/test_codex_agents.py` |
| CODEX-AGENTS-AC03 Repeat setup in a linked worktree | new | `plugin/cli/tests/test_codex_agents.py`, `plugin/cli/tests/test_tool_live.py` |
| CODEX-AGENTS-AC04 Measure continuation in a real Codex session | new | `plugin/cli/tests/test_tool_live.py` |

## Decisions made during the work

- Owner (2026-12-27): AC01 amended from the spec sync (symlinked `.codex` refusal; role files in the printed `git add`), then re-approved.
- Forced move (specone, 2026-12-27T12:14:35Z, `implementing` -> `reviewing`): "re-entry after AC sync re-approval; green recorded, red ran earlier".
- Owner decisions: the launcher guard gap is documented in `docs/security.md` only; no per-agent Codex sandbox; checking the seven roles in real Codex is an owner live check at release.
- No waived findings. Open: F3 (nit, GIT_* env in `--codex-skills`), F7 (nit, hook write check-then-open), F6 (minor drift: OWNER-INPUT-AC06 does not yet describe the linked Copilot/Gemini hook folder refusal; owner question pending).

## Follow-ups

- Owner: run the seven-role live check in real Codex at release.
- Owner: answer the OWNER-INPUT-AC06 amend-or-revert question (closes F6).

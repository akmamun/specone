# Change note: The owner always knows what to type next, in every tool (OWNER-INPUT)

- Type: feature
- Date: 2026-12-27
- Spec: `specs/features/owner-input/spec.md`
- Commit range: a156a05a82930084cfcc41f75c040c322209ba11..HEAD
- Review: 6 findings; by severity: blocker 0, major 0, minor 5, nit 1; by lens: security 2, spec-compliance 4; open 3, fixed 3, waived 0.

## What changed

- Copied `specone-*` skills show an owner command as `! <command>`, with one line above the `Next:` line: copy only the command starting with `!` in a tool with shell mode, and drop the `!` in a terminal. The Claude Code plugin keeps its slash command.
- Every reply that waits for the owner ends with one `Next:` line holding exactly what to type: a command, the recommended answer, or an answer template with the known values filled in.
- The Claude Code prompt-suggestion mod offers answers and templates as they are, and a `!` or `/` line only when it is a known specone form.
- Security step 5 shows one recommended plan for all eligible items and asks one yes-or-change question; a partial answer changes only the items it names.
- Skills never offer to run `approve` or a waive for the owner, and re-read the target before going on.
- `specone init --tools codex|copilot|gemini` adds a guard hook that runs `specone guard --host <tool>`, so an agent in Codex, Copilot CLI or Gemini CLI that runs an owner-only command is refused in that tool's own deny form. A hooks file with bad JSON, or a hook folder that is a symlink or not a real folder, is left alone with a `guard_hook_not_added` warning, and init still exits 0.
- The docs say what each tool gets.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| OWNER-INPUT-AC01 Copied skills show owner commands as `! <command>` | new | `plugin/cli/tests/test_human_only.py`, `plugin/cli/tests/test_next_suggest_owner.py`, `plugin/cli/tests/test_owner_commands_skills.py`, `plugin/cli/tests/test_owner_input_skills.py` |
| OWNER-INPUT-AC02 Every reply that waits on the owner ends with what to type | new | `plugin/cli/tests/test_owner_input_skills.py`, `plugin/cli/tests/test_skill_agentic.py` |
| OWNER-INPUT-AC03 The mod offers answers and templates, commands only in a known form | new | `plugin/cli/tests/test_next_suggest_mod.py`, `plugin/cli/tests/test_owner_input_mod.py` |
| OWNER-INPUT-AC04 One visible security triage plan, one scoped confirmation | new | `plugin/cli/tests/test_owner_input_skills.py`, `plugin/cli/tests/test_skill_secure.py` |
| OWNER-INPUT-AC05 Skills never offer to run an owner-only command | new | `plugin/cli/tests/test_codex_simple.py`, `plugin/cli/tests/test_owner_input_skills.py` |
| OWNER-INPUT-AC06 The guard works in Codex, Copilot CLI and Gemini CLI | new | `plugin/cli/tests/test_owner_input_guard.py`, `plugin/cli/tests/test_upgrade_release.py` |
| OWNER-INPUT-AC07 Docs say what each tool gets | new | `plugin/cli/tests/test_owner_input_skills.py`, `plugin/cli/tests/test_remove_unused.py` |

## Decisions made during the work

- Owner (2026-12-27): AC06 amended twice from the spec sync (to cover the built hook behavior, then the linked or not-real hook folder refusal), each time re-approved.
- Forced move (specone, 2026-12-27T11:18:15Z, `implementing` -> `reviewing`): "red ran in build tracks, not recorded; green recorded".
- Forced move (specone, 2026-12-27T12:14:35Z, `implementing` -> `reviewing`): "re-entry after AC sync re-approval; green recorded, red ran earlier".
- Forced move (specone, 2026-12-27T12:53:15Z, `implementing` -> `reviewing`): "re-entry after AC06 sync re-approval; code unchanged, green recorded".
- Owner: the launcher guard gap (F4) is documented in `docs/security.md` only.
- Verify fix, no behavior change: the CODEX-AGENTS per-spec pattern file was merged into `patterns.md` and the patterns file was trimmed to fit its token budget (KNOWLEDGE-FRESH-AC03).
- No waived findings. Open: F3 (nit, `--force` and `gh` approval refusals with `--host` always say to use a terminal), F4 (minor, launcher guard gap, owner decision), F6 (minor, the "not a real folder" half of the new AC06 line has no test; the code handles it through `unsafe_directory`).

## Follow-ups

- Optional: a test for a regular file where a hook folder should be (closes F6).
- Proposal `docs/proposals/2026-12-27-sync-amend-path.md`: a clean path when spec sync says "change the spec", so no forced move is needed.

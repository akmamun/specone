feat(OWNER-INPUT): the owner always knows what to type next, in every tool

## What changed

- Copied `specone-*` skills show an owner command as `! <command>`, with one line saying to copy only the command starting with `!` in a tool with shell mode and to drop the `!` in a terminal. The Claude Code plugin keeps its slash command.
- Every reply that waits for the owner ends with one `Next:` line holding exactly what to type: a command, the recommended answer, or a filled-in answer template.
- The Claude Code prompt-suggestion mod offers answers and templates, and a `!` or `/` line only in a known specone form.
- Security step 5 shows one recommended plan and asks one yes-or-change question.
- Skills never offer to run `approve` or a waive for the owner.
- `specone init --tools codex|copilot|gemini` adds a guard hook (`specone guard --host <tool>`) that refuses an agent-run owner-only command in that tool's deny form. Bad JSON or a linked or not-real hook folder is left alone with a `guard_hook_not_added` warning; init still exits 0.
- The docs say what each tool gets.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| OWNER-INPUT-AC01 | Copied skills show owner commands as `! <command>` | plugin/cli/tests/test_human_only.py, plugin/cli/tests/test_next_suggest_owner.py, plugin/cli/tests/test_owner_commands_skills.py, plugin/cli/tests/test_owner_input_skills.py |
| OWNER-INPUT-AC02 | Every reply that waits on the owner ends with what to type | plugin/cli/tests/test_owner_input_skills.py, plugin/cli/tests/test_skill_agentic.py |
| OWNER-INPUT-AC03 | The mod offers answers and templates, commands only in a known form | plugin/cli/tests/test_next_suggest_mod.py, plugin/cli/tests/test_owner_input_mod.py |
| OWNER-INPUT-AC04 | One visible security triage plan, one scoped confirmation | plugin/cli/tests/test_owner_input_skills.py, plugin/cli/tests/test_skill_secure.py |
| OWNER-INPUT-AC05 | Skills never offer to run an owner-only command | plugin/cli/tests/test_codex_simple.py, plugin/cli/tests/test_owner_input_skills.py |
| OWNER-INPUT-AC06 | The guard works in Codex, Copilot CLI and Gemini CLI | plugin/cli/tests/test_owner_input_guard.py, plugin/cli/tests/test_upgrade_release.py |
| OWNER-INPUT-AC07 | Docs say what each tool gets | plugin/cli/tests/test_owner_input_skills.py, plugin/cli/tests/test_remove_unused.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=OWNER-INPUT` | 2 | 2026-12-27T11:47:13Z |
| green | `make -C ../.. test-spec SPEC=OWNER-INPUT` | 0 | 2026-12-27T11:49:00Z |
| green (after the AC06 re-approval) | `PYTHONPATH=src ~/coding_agent/.venv/bin/python -m unittest tests.test_owner_input_guard tests.test_owner_input_mod tests.test_owner_input_skills` | 0 | 2026-12-27T12:53:01Z |
| green (verify fix, no behavior change) | `make -C ../.. test` | 0 | 2026-12-27T13:06:59Z |

Verify: `make -C ../.. check` passed (exit 0) at 2026-12-27T13:11:12Z.

## Review

Review: 6 findings; by severity: blocker 0, major 0, minor 5, nit 1; by lens: security 2, spec-compliance 4; open 3, fixed 3, waived 0.

Open: F3 (nit), F4 (minor, owner decision: documented only), F6 (minor, untested "not a real folder" case).

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-owner-input.md](changes/2026-12-27-owner-input.md)

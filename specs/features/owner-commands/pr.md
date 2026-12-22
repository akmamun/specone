feat(OWNER-COMMANDS): The owner's steps are slash commands too

## What changed

- In Claude Code the owner's steps are slash commands only a person can start: `/specone:approve`, `/specone:waive`, `/specone:accept` (`disable-model-invocation: true`). No `!` and no path.
- New `specone owner approve|waive|accept` reads the owner's words on stdin, never through a shell, and runs the matching command. When the project has a launcher, the step runs through it (not on Windows). Bad words exit 2 and write nothing.
- `specone next --json` gains the optional `owner_command`. Skills, the guard's refusal and the user docs show it in Claude Code. Other tools keep the terminal command. The guard refuses `specone owner` from agents.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| OWNER-COMMANDS-AC01 | specone owner runs the owner's words safely | plugin/cli/tests/test_owner_commands_cli.py |
| OWNER-COMMANDS-AC02 | Three owner skills only a person can start | plugin/cli/tests/test_owner_commands_skills.py, test_owner_commands_cli.py, test_approve_no_id.py, test_human_commands.py, test_human_next_step.py, test_plugin_files.py, test_skill_agentic.py, test_tool_check.py, test_tools.py |
| OWNER-COMMANDS-AC03 | next names the slash command for owner steps | plugin/cli/tests/test_owner_commands_cli.py, test_approve_by_default.py, test_approve_no_id.py, test_context.py, test_skill_help.py |
| OWNER-COMMANDS-AC04 | One form in Claude Code | plugin/cli/tests/test_owner_commands_cli.py, test_owner_commands_skills.py, test_approve_pr.py, test_human_commands.py, test_human_next_step.py, test_human_only.py, test_next_one_step.py, test_plugin_files.py, test_skill_fix.py, test_skill_review.py, test_skill_spec_review.py |

## Red and green

| Run | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` (in plugin/cli) | 2 | 2026-12-22T08:58:05Z |
| green | `make -C ../.. test` (in plugin/cli) | 0 | 2026-12-22T09:03:28Z |

## Review

- By severity: nit 1
- By lens: spec-compliance 1
- Open 0, fixed 1, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-owner-commands.md](changes/2026-12-22-owner-commands.md)

# Change note: The owner's steps are slash commands too (OWNER-COMMANDS)

- Type: feature
- Lane: full
- Date: 2026-12-22
- Spec: `specs/features/owner-commands/spec.md`
- Commit range: ed168da3c32ddb10376c7846316854f0225dcba8..367d2145

## What changed

- In Claude Code the owner's own steps are slash commands: `/specone:approve [<ID>] [--pr <N>]`, `/specone:waive <ID> <finding> <reason>` and `/specone:accept <ID> <finding>...`. Only a person can start them (`disable-model-invocation: true`); no `!`, no path, the same in every project.
- New `specone owner approve|waive|accept` reads the owner's words on stdin, splits them on whitespace only (no shell reads them) and runs the matching command. A waive reason keeps quotes and apostrophes; line breaks become one space. A bad option, a missing word, an empty reason or a `<...>` placeholder exits 2 and writes nothing. When the project has a launcher (`.specone/bin/specone`), the step runs through it; an older launcher without `owner` falls back to the plugin CLI. On Windows the plugin CLI runs it.
- `specone next --json` has a new optional field `owner_command`: the slash command for approval and developer review, `/specone:waive ...` for an open blocker, else null. It is also null in a project with copied Claude Code skills, which have no owner skills.
- Skills, the guard's refusal text and the user docs name the slash command in Claude Code instead of `! specone ...`. With an open blocker the `Next:` line stays the build command. Other tools keep the terminal command. The guard refuses `specone owner` from an agent, as it refuses `specone approve`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| OWNER-COMMANDS-AC01 | new | plugin/cli/tests/test_owner_commands_cli.py |
| OWNER-COMMANDS-AC02 | new | plugin/cli/tests/test_owner_commands_skills.py, plugin/cli/tests/test_owner_commands_cli.py, plugin/cli/tests/test_approve_no_id.py, plugin/cli/tests/test_human_commands.py, plugin/cli/tests/test_human_next_step.py, plugin/cli/tests/test_plugin_files.py, plugin/cli/tests/test_skill_agentic.py, plugin/cli/tests/test_tool_check.py, plugin/cli/tests/test_tools.py |
| OWNER-COMMANDS-AC03 | new | plugin/cli/tests/test_owner_commands_cli.py, plugin/cli/tests/test_approve_by_default.py, plugin/cli/tests/test_approve_no_id.py, plugin/cli/tests/test_context.py, plugin/cli/tests/test_skill_help.py |
| OWNER-COMMANDS-AC04 | new | plugin/cli/tests/test_owner_commands_cli.py, plugin/cli/tests/test_owner_commands_skills.py, plugin/cli/tests/test_approve_pr.py, plugin/cli/tests/test_human_commands.py, plugin/cli/tests/test_human_next_step.py, plugin/cli/tests/test_human_only.py, plugin/cli/tests/test_next_one_step.py, plugin/cli/tests/test_plugin_files.py, plugin/cli/tests/test_skill_fix.py, plugin/cli/tests/test_skill_review.py, plugin/cli/tests/test_skill_spec_review.py |

## Decisions made during the work

- Owner (2026-12-22, spec review): the project launcher runs first; developer review shows `/specone:approve <ID>`; a multi-line waive reason is joined into one line.
- Owner (2026-12-22): Codex and other tools keep the terminal command for owner steps. A Claude Code project with copied skills gets `owner_command` null and runs the `cli_command` in a terminal (docs/cli-json.md). Known limit: a line `SPECONE_OWNER_WORDS_END` in the owner's own words ends the heredoc early; the owner types those words, so there is no permission boundary.
- The owner skills run the plugin CLI, and `specone owner` hands the step to the project launcher itself (not on Windows). With an open blocker the `Next:` line is the build command.
- Amends HUMAN-NEXT-STEP, SIMPLE-NEXT-AC02 and HUMAN-ONLY-AC01's refusal text; `specone.next/1` gains only the optional `owner_command`.
- Later amended by FLOW-TRIM-AC01 (the skills pass `--exit-zero`) and FLOW-SHIP-AC01 (a successful approve without `--pr` goes on with the build); AC text unchanged.
- AC02 and AC03 amended at verify (spec sync) to name behavior the code already had.
- Review: 1 nit, fixed; no waivers, no forced moves.

## Follow-ups

- The knowledge pattern `rules-guard.md` still says skills show the owner `! <cli> ...`; it should name the slash commands.

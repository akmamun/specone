# Design: OWNER-COMMANDS

## Host plan

None.

## Approach

A new `specone owner <approve|waive|accept>` reads the owner's words on stdin, builds the argv of the existing command and runs it through that command's own parser and run function; with a project launcher it hands the step to the launcher first. `specone next` gains `owner_command`; the guard refuses `specone owner` from agents and names the slash commands. Three plugin skills (`approve`, `waive`, `accept`) with `disable-model-invocation: true` run it when they load, with the words in a quoted heredoc. The Next-line rule shows `owner_command` in Claude Code.

## Files to change

- plugin/cli/src/specone/owner.py (AC01)
- plugin/cli/src/specone/context.py (AC03)
- plugin/cli/src/specone/guard.py (AC01, AC04)
- plugin/skills/approve/SKILL.md, plugin/skills/waive/SKILL.md, plugin/skills/accept/SKILL.md (AC02)
- plugin/skills/*/SKILL.md Next-line rules, README.md, docs/*.md (AC04)
- scripts/dist.py (AC02: owner skills are not copied)

## Tasks

- [ ] 1. CLI: tests then `specone owner`, `owner_command`, guard text (OWNER-COMMANDS-AC01, OWNER-COMMANDS-AC03, OWNER-COMMANDS-AC04). reuse: plugin/cli/src/specone/approve.py:558 (approve parser), plugin/cli/src/specone/findings.py:990 (waive parser)
- [ ] 2. Skills and docs: tests then the owner skills and one Next form (OWNER-COMMANDS-AC02, OWNER-COMMANDS-AC04). new pattern: skills that run a CLI command when they load, which only a person can start

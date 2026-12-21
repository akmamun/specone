---
id: OWNER-COMMANDS
title: The owner's steps are slash commands too
status: draft
owner: akmamun
app: cli
code: []
tests: []
depends_on: [HUMAN-ONLY, HUMAN-NEXT-STEP, SIMPLE-NEXT]
last_reviewed: 2026-12-22
---

# The owner's steps are slash commands too

## Purpose

In Claude Code every step is a slash command (`/specone:spec <ID>`) except the owner's own steps, which are shell lines with `!` and a path that differs by project (`! .specone/bin/specone approve <ID>` or `! specone approve <ID>`). The owner asked for one simple, consistent form. The owner's steps become slash commands that only a person can run: `/specone:approve`, `/specone:waive`, `/specone:accept`.

## Users and scenarios

- The owner sees `Next: /specone:approve HANDOFF-SIGNIN-CONFIRM`, presses Tab to fill it and Enter; the spec is approved under their git name. No `!`, no path, the same in every project.
- An agent, or text it read, asks to run `/specone:approve`: Claude Code refuses, as the skill cannot be started by the model.

## Requirements

- When the owner types `/specone:approve`, `/specone:waive` or `/specone:accept` with its words, the system shall run the matching owner command with those words, without a shell reading them.
- When an agent tries to start one of these skills or to run `specone owner`, the system shall refuse.
- When a step is the owner's, the system shall show it in Claude Code as one of these slash commands.

## Acceptance criteria

### OWNER-COMMANDS-AC01: specone owner runs the owner's words safely

- **Given** a project with a spec waiting for approval, and one with an open blocker
- **When** `specone owner approve`, `specone owner waive` or `specone owner accept` reads the owner's words on stdin (one line, split like a shell line; no shell runs it)
- **Then** it does what `specone approve [<ID>] [--pr]`, `specone findings waive <ID> <finding> --reason <the rest of the line>` and `specone findings accept <ID> <finding>...` do, with the same checks, approver name and output; missing or extra words exit 2 with the usage written as the slash command; `$(...)`, backticks and `;` in the words stay plain text; and the guard refuses `specone owner` when an agent runs it, as it refuses `specone approve`

### OWNER-COMMANDS-AC02: Three owner skills only a person can start

- **Given** the Claude Code plugin
- **When** its skills are read
- **Then** `approve`, `waive` and `accept` exist with `disable-model-invocation: true`; each runs `"${CLAUDE_PLUGIN_ROOT}/cli/bin/specone" owner <action>` with `$ARGUMENTS` inside a quoted heredoc, before the model sees the skill; `allowed-tools` names only that command; the skill tells the agent to show the result and run nothing else; the portable copies for other tools have no such skills

### OWNER-COMMANDS-AC03: next names the slash command for owner steps

- **Given** a spec waiting for approval (alone and among others), a spec waiting for a developer review, and a spec with an open blocker
- **When** `specone next --json` runs
- **Then** each result has `owner_command`: `/specone:approve` (with the ID unless the spec waits alone), `/specone:waive <ID> <finding> <reason>` for the blocker; every other step has `owner_command: null`; `cli_command` and the text output are unchanged

### OWNER-COMMANDS-AC04: One form in Claude Code

- **Given** the skills that end with a `Next:` line, and the user docs
- **When** a step is the owner's
- **Then** in Claude Code the `Next:` line is the `owner_command` (no `!`, no path); in other tools it is the bare `cli_command` as before; no skill or user doc tells a Claude Code user to type `! specone approve`, `! .specone/bin/specone approve` or `! specone findings waive`; a test checks the plugin skills, their portable copies and the docs

## Constraints and non-goals

- Amends HUMAN-NEXT-STEP (the `! <cli_command>` form for owner steps in Claude Code) and SIMPLE-NEXT-AC02's Next-line rule for owner steps; both get a History line. HUMAN-ONLY stays: only a person approves, waives or accepts; the plugin's guard still refuses `specone approve`, `findings waive`, `findings accept` and now `specone owner` from an agent.
- Claude Code facts this relies on (checked 2026-12-22 in a real run and in the docs at code.claude.com/docs/en/skills): `disable-model-invocation: true` stops the model from starting the skill; `!` commands run when the skill loads, before the model sees it; `${CLAUDE_PLUGIN_ROOT}` and `$ARGUMENTS` are filled in; a quoted heredoc keeps the words as text.
- Other tools keep the CLI form; the plain CLI commands stay.
- No new dependency; the parsing uses Python's `shlex`.

## Glossary

- **Owner step**: a step only a person may take: approving ACs, waiving or accepting a review finding.
- **Owner command**: the slash command for an owner step in Claude Code, such as `/specone:approve`.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-21: Created.

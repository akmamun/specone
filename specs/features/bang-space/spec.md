---
id: BANG-SPACE
title: The owner-step hint says no space before the !
status: active
owner: akmamun
app: cli
code: [docs/troubleshooting.md, plugin/cli/src/specone/templates/skills/specone-spec/questions.md, plugin/cli/src/specone/templates/skills/specone-status/SKILL.md, plugin/skills/spec/questions.md, plugin/skills/status/SKILL.md]
tests: []
depends_on: [OWNER-INPUT]
last_reviewed: 2026-12-27
---

# The owner-step hint says no space before the !

## Purpose

Copied specone skills show an owner step, such as the approve command, as `! <command>`. In a tool with shell mode, a prompt line that starts with `!` runs as a shell command. The owner typed ` ! .specone/bin/specone approve`, with a space before the `!`, in Claude Code. The line did not start with `!`, so it went to the chat as a message and nothing was approved. Claude Code's docs define shell mode as input prefixed with `!`. The one-line hint above the `Next:` line (OWNER-INPUT-AC01) does not say that the `!` must come first. This spec adds that to the hint and to the troubleshooting page, in as few words as possible.

## Expected outcome

| Measure | Before | After |
|---|---|---|
| Hint lines that say the `!` must be the first character | 0 | every copy of the hint |
| Troubleshooting sections that name the leading-space cause | 0 | 1 |

How measured: the skill and docs tests of AC01 and AC02.

## Users and scenarios

- An owner sees `` Next: `! .specone/bin/specone approve` `` and the hint above it. The hint says to put no space before the `!`. The owner pastes the line with `!` first, and the spec is approved.
- An owner whose approve line went to the chat opens the troubleshooting page. "My approve command went to the chat" names a space before the `!` as one cause.

## Requirements

- When a copied skill shows an owner command that starts with `!`, the system shall say in the hint that no space goes before the `!`.
- When the troubleshooting page explains a command that went to the chat, the system shall name a space before the `!` as a cause.

## Acceptance criteria

### BANG-SPACE-AC01: The hint says no space before the `!`

- **Given** every skill file that holds the OWNER-INPUT-AC01 hint line (today `plugin/skills/spec/questions.md` and `plugin/skills/status/SKILL.md`) and their portable copies under `plugin/cli/src/specone/templates/skills/`
- **When** the skill shows an owner command that starts with `!`
- **Then** the hint line is: "Copy only the command starting with `!` in the local Codex CLI or another tool with shell mode. Put no space before the `!`. In a terminal, drop the `!`."
- **And** no copy keeps the old line, and a test checks the new line in each file (the OWNER-INPUT-AC01 test's expected line changes with it)

### BANG-SPACE-AC02: Troubleshooting names the leading space

- **Given** `docs/troubleshooting.md`, section "My approve command went to the chat"
- **When** a person reads it
- **Then** it says that in Claude Code, the local Codex CLI and Copilot CLI, `!` must be the very first character of the prompt line, with no space before it, or the line goes to the chat as a message
- **And** a docs test checks that sentence's meaning, not its layout

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by BANG-SPACE` History line written now, with no AC rewrite (CLAUDE.md rule 13, D0034):
  - OWNER-INPUT-AC01: 'with one line above the `Next:` line: "Copy only the command starting with `!` in the local Codex CLI or another tool with shell mode. In a terminal, drop the `!`."' The line gains the sentence "Put no space before the `!`." (AC01).
  - OWNER-INPUT-AC07: 'docs/troubleshooting.md has a section "My approve command went to the chat" that says to start the line with `!` (or run it in a terminal) and why'. The section also names the leading space (AC02).
- OWNER-INPUT is being closed on another branch now; its AC text there is the same as here. If its hint line changes before this build, the build adds the same words to the new line.
- Keep the added words minimal: the quick-lane route (the spec, implement, review, verify and done `SKILL.md` files) stays within the SKILL-TRIM-AC01 size limit (`plugin/cli/tests/test_skill_trim.py`). The hint line is not in a route `SKILL.md` today.
- No change to `owner_command`, `cli_command`, the prompt-suggestion mod or the guard. specone cannot strip a space the owner types before `!`.
- No new command, flag or dependency.
- Tests: 1-2 per Then/And clause; no repeated cases.

## Glossary

- **Shell mode**: a tool's prompt feature that runs a line starting with `!` as a shell command.
- **Copied skill (portable copy)**: a specone skill copied into a project as `specone-<name>` (from `plugin/cli/src/specone/templates/skills/`) for tools other than the Claude Code plugin.
- **Owner step**: a step only a person may take, such as approve or waive.
- **Hint line**: the one line above the `Next:` line that says how to use a `!` command (OWNER-INPUT-AC01).

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-27: Created (owner: v0.34 fixes; an approve line typed as ` ! cmd`, with a leading space, went to the chat in Claude Code).
- 2026-12-27: Done (full lane); change note changes/2026-12-27-bang-space.md.

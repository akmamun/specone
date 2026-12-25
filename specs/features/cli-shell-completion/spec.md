---
id: CLI-SHELL-COMPLETION
title: Tool-specific shell completion guidance
status: active
owner: akmamun
app: cli
tests: [plugin/cli/tests/test_init.py]
depends_on: []
last_reviewed: 2026-12-17
code:
  - plugin/cli/src/specone/init.py
  - docs/cli-json.md
  - docs/schemas/init-1.schema.json
  - specs/features/codex-simple/design.md
  - specs/features/codex-simple/spec.md
---

# Tool-specific shell completion guidance

## Purpose

Developers who initialize Specone for Copilot or Codex need to enable each
tool's shell tab completion. Specone shows native setup guidance without
changing the developer's shell configuration.

## Users and scenarios

- A maintainer initializes a project for Copilot or Codex and wants to enable
  completion for that tool's terminal commands.
- A maintainer uses Claude and does not want its existing setup changed.

## Requirements

- When Copilot or Codex is selected for initialization, the system shall show
  that tool's native shell-completion guidance.
- When initialization uses JSON output, the system shall include the same
  completion guidance in its structured result.
- When Copilot and Codex are not selected, the system shall not show their
  completion guidance.
- When completion guidance is shown, the system shall not run completion commands
  or edit shell configuration.

## Acceptance criteria

### CLI-SHELL-COMPLETION-AC01: Show selected tools' native guidance

- **Given** Copilot, Codex, or both are selected for initialization
- **When** `specone init` completes
- **Then** the human-readable report shows one labeled native completion
  command for each selected tool: `copilot completion <shell>` or
  `codex completion <shell>`
- **And** it explains that the tool prints a script the user must source or
  save using that shell's setup

### CLI-SHELL-COMPLETION-AC02: Include guidance in JSON

- **Given** any effective tool selection for initialization
- **When** `specone init --json` completes
- **Then** the `specone.init/1` result includes a `completion_guidance` array
  with one entry per selected Copilot or Codex tool, each containing its tool
  name and native completion command
- **And** the array is empty when neither Copilot nor Codex is selected

### CLI-SHELL-COMPLETION-AC03: Respect the selected tool set

- **Given** only Claude or other tools are selected, or no completion-capable
  tool is selected
- **When** `specone init` completes
- **Then** the report and JSON result contain no Copilot or Codex completion
  guidance, and Claude setup remains unchanged

### CLI-SHELL-COMPLETION-AC04: Leave shell setup under user control

- **Given** Copilot or Codex completion guidance is shown
- **When** `specone init` runs, including with `--dry-run`
- **Then** Specone does not execute the native completion command or modify
  shell startup or completion files

## Constraints and non-goals

- Guidance applies only to tools selected explicitly or already recorded by
  `specone init`; Claude behavior does not change.
- Guidance is a non-blocking report suggestion, not an interactive question.
- Guidance uses the selected tool's native completion generator and does not
  install a tool, detect the active shell, or edit shell configuration.
- This feature covers shell Tab-completion for tool commands and flags, not
  AI-generated prompt suggestions.
- Rejected option: guided installation (it would change user shell files).
- Rejected option: Specone's own shell completion (it would not configure
  Copilot or Codex).

## Glossary

- **Shell completion:** terminal Tab-completion for command names and options.

## Open questions

## History

- 2026-12-16: Created.
- 2026-12-17: Done (full lane); change note changes/2026-12-17-cli-shell-completion.md.
- 2026-12-25: Amended by E2E-FIXES: CLI-SHELL-COMPLETION-AC01: the text guidance shows only on the run that places the tool's skills; the JSON is unchanged (owner decision 2026-12-25). AC text unchanged.

---
id: CODEX-COMMAND-DISCOVERY
title: Discover and use every Specone CLI command in Codex
status: active
owner: akmamun
app: cli
code: [README.md, plugin/cli/src/specone/templates/skills/specone-done/SKILL.md, plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md, plugin/cli/src/specone/templates/skills/specone-help/SKILL.md, plugin/cli/src/specone/templates/skills/specone-implement/SKILL.md, plugin/cli/src/specone/templates/skills/specone-init/SKILL.md, plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md, plugin/cli/src/specone/templates/skills/specone-review/SKILL.md, plugin/cli/src/specone/templates/skills/specone-security/SKILL.md, plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md, plugin/cli/src/specone/templates/skills/specone-status/SKILL.md, plugin/cli/src/specone/templates/skills/specone-verify/SKILL.md, plugin/cli/src/specone/tools.py, plugin/skills/help/SKILL.md]
tests: []
depends_on: []
last_reviewed: 2026-12-17
---

# Discover and use every Specone CLI command in Codex

## Purpose

Codex users need a simple way to start common Specone workflows and discover
the complete CLI when they need a less common operation. This keeps everyday
use short without hiding commands that Codex can run.

## Users and scenarios

Codex users ask for a feature, a bug fix, project status, security review, or
another specific Specone operation in ordinary language. They can ask for the
full command list when they need to explore less common operations.

## Requirements

- When a Codex user asks what Specone can do, the system shall show the common
  workflows and a way to get the complete CLI inventory.
- When a Codex user asks for all commands, the system shall use the CLI help as
  the source of truth and explain how to inspect nested command groups.
- When a Codex user asks for a less common Specone operation, the system shall
  find the relevant CLI command and use its help before running it.

## Acceptance criteria

<!-- One "###" heading per AC: "### CODEX-COMMAND-DISCOVERY-AC01: <short title>", then
     Given, When and Then lines. AC IDs are never reused or renumbered once approved (D0010).
     Every AC must be testable and is covered by at least one test that
     mentions its ID. -->

### CODEX-COMMAND-DISCOVERY-AC01: Keep common help short

- **Given** a Codex user asks what Specone can do
- **When** Codex gives the common command guide
- **Then** it lists the main workflows and a clear way to view the full CLI
  command list
- **And** it keeps internal workflow steps out of the common guide

### CODEX-COMMAND-DISCOVERY-AC02: Show the complete CLI command inventory

- **Given** a Codex user asks for all Specone commands
- **When** Codex shows the advanced command guide
- **Then** it includes every top-level command currently shown by the Specone
  CLI help, grouped by use
- **And** it tells the user how to get syntax help and inspect nested command
  groups

### CODEX-COMMAND-DISCOVERY-AC03: Use less common commands safely

- **Given** a Codex user asks to perform a specific Specone operation outside
  the common workflows
- **When** Codex finds the matching CLI command
- **Then** it reads that command's help and uses the project launcher
- **And** it preserves human-only approval and other existing command gates
- **And** it shows the CLI's error and supported choices when the command is
  unknown

## Constraints and non-goals

Keep the common guide short; show the exhaustive inventory only on request.
Use the CLI's own help as the source of truth so new commands are not omitted.
Do not create one Codex skill for every low-level CLI command. Preserve human
approval gates and the existing skill workflow. No new dependencies or changes
to other AI tools are required.

## Glossary

- **Project launcher:** the `.specone/bin/specone` executable set up for one
  repository.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-17: Created.
- 2026-12-17: Defined concise common help and exhaustive on-request CLI discovery.
- 2026-12-17: Done (full lane); change note changes/2026-12-17-codex-command-discovery.md.

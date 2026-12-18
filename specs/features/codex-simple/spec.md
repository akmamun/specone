---
id: CODEX-SIMPLE
title: Start a feature in Codex with plain language
status: active
owner: akmamun
app: cli
code: []
tests: []
depends_on: []
last_reviewed: 2026-12-18
---

# Start a feature in Codex with plain language

## Purpose

Codex users can request a feature in ordinary language and review a short proposal before implementation.

## Users and scenarios

A developer types “Add CSV export for the current report” in a project configured for Codex.

## Requirements

Codex shall guide feature requests through the existing spec workflow with minimal interaction.

## Acceptance criteria

### CODEX-SIMPLE-AC01: Start from a plain request

- **Given** a project initialized for Codex
- **When** a developer reads the generated AGENTS.md and setup guide
- **Then** both explain that plain feature requests use specone-spec and show an example without a command
- **And** the routing instructions leave questions, reviews and bug reports outside this feature route

### CODEX-SIMPLE-AC02: Ask only for missing decisions

- **Given** a plain feature request
- **When** Codex drafts the spec
- **Then** it asks only about unresolved choices that affect acceptance and lack a safe default, together in one batch
- **And** it states defaults without requesting confirmation for each

### CODEX-SIMPLE-AC03: Show a concise approval summary

- **Given** a validated draft with no unresolved questions
- **When** Codex requests approval
- **Then** it shows the goal, each criterion with its ID, scope exclusions, defaults and required lane details once
- **And** it links the full spec and waits for human approval before implementation

### CODEX-SIMPLE-AC04: Continue without routine prompts

- **Given** recorded human approval for the current criteria
- **When** Codex resumes the feature
- **Then** it follows the selected lane through planning, test-first implementation, review and verification without routine confirmation prompts
- **And** it loads guidance by step, skips optional design detail for quick work and reports check results and blockers
- **And** changed criteria require fresh human approval

## Constraints and non-goals

Keep the existing spec format, required checks and explicit skill invocation. Preserve user-written instructions during setup.
Use the current lane limits. No new dependencies or changes to other tools are required.
Routing relies on Codex following project instructions.

## Glossary

A lane is the quick or full workflow selected for a spec.

## Open questions

None.

## History

- 2026-12-16: Created.
- 2026-12-18: Done (full lane); change note changes/2026-12-18-codex-simple.md.

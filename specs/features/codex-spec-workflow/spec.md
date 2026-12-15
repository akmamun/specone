---
id: CODEX-SPEC-WORKFLOW
title: Supported AI tools can discover and run the specone spec workflow
status: active
owner: akmamun
app: cli
code: [README.md, docs/install.md]
tests: []
depends_on: []
last_reviewed: 2026-12-15
---

# Supported AI tools can discover and run the specone spec workflow

## Purpose

AI tool users need to find and run specone's feature workflow from an idea.
The workflow should guide a feature through drafting, review, approval, and
build steps, pausing when a human decision is required.

## Users and scenarios

Users invoke the spec workflow through their AI tool's native skill interface.
Projects install it for the supported tools selected during `specone init`, or
through the specone plugin in Claude Code.

## Requirements

- When a project selects a supported skill-based tool during setup, the system
  shall install the specone spec workflow for that tool.
- When an AI tool user invokes the skill with an idea or spec ID, the system shall
  guide the spec through the specone workflow and pause at required human
  decisions.
- When a user asks a supported tool to start a feature, the system shall make
  the specone spec workflow discoverable through that tool's native skill
  interface.
- When Claude Code loads the specone plugin, the system shall expose the spec
  workflow through Claude Code's native skill interface.

## Acceptance criteria

<!-- One "###" heading per AC: "### CODEX-SPEC-WORKFLOW-AC01: <short title>", then
     Given, When and Then lines. AC IDs are never reused or renumbered once approved (D0010).
     Every AC must be testable and is covered by at least one test that
     mentions its ID. -->

### CODEX-SPEC-WORKFLOW-AC01: Setup installs the spec workflow for selected tools

- **Given** a project is being configured with a supported skill-based tool
  selected
- **When** the user runs `specone init`
- **Then** the project receives a specone spec workflow skill in a format the
  selected tool can load

### CODEX-SPEC-WORKFLOW-AC02: Skill metadata supports native discovery

- **Given** a project has the installed specone spec workflow skill
- **When** a supported tool reads the installed skill metadata
- **Then** the skill description identifies requests to start a feature from
  an idea and resume a spec by ID
- **And** the skill's name and invocation instructions follow that tool's native
  conventions

### CODEX-SPEC-WORKFLOW-AC03: An idea starts the feature workflow

- **Given** a project has the installed specone spec workflow skill
- **When** a user invokes it with a feature idea in a supported tool
- **Then** it drafts and validates a spec, presents its acceptance criteria for
  human approval, and continues through the build after approval
- **And** it pauses whenever the specone workflow requires a human decision
- **And** it uses the selected tool's native invocation syntax

### CODEX-SPEC-WORKFLOW-AC04: A spec ID resumes its workflow

- **Given** a project has the installed specone spec workflow skill and a spec that
  has not reached `done` or `cancelled`
- **When** a user invokes it with that spec ID in a supported tool
- **Then** it resumes from the next step reported by specone
- **And** it pauses whenever the workflow requires a human decision

### CODEX-SPEC-WORKFLOW-AC05: The Claude plugin exposes the spec workflow

- **Given** Claude Code has loaded the specone plugin
- **When** a user opens its native skill interface
- **Then** `/specone:spec` is available with a description for starting from a
  feature idea or resuming by spec ID

## Constraints and non-goals

The workflow follows the existing specone state machine and approval rules.
It does not change acceptance criteria or approve them on the user's behalf.
Discovery applies to tools with native skill interfaces. Aider has no skill
interface and is outside this spec.

## Glossary

- **Native skill interface**: the skill picker or invocation mechanism provided
  by an AI tool.

## Open questions

- [x] Should Codex setup install the spec workflow skill and run it through
  human approval decisions? Yes.
- [x] Should prompt autofill mean an in-chat hint or better skill discovery in
  each tool's native skill interface? Better skill discovery.
- [x] Should the plugin-distributed Claude skill be included with Codex and
  other skill-based tools? Yes.

## History

- 2026-12-15: Created.
- 2026-12-15: Done (full lane); change note changes/2026-12-15-codex-spec-workflow.md.

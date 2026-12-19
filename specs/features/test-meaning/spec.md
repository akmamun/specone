---
id: TEST-MEANING
title: Tests check meaning, not layout (agent rule)
status: active
owner: akmamun
app: cli
code:
  - plugin/agents/test-writer.md
  - plugin/agents/implementer.md
  - plugin/cli/src/specone/templates/skills/specone-implement/references/test-writer.md
  - plugin/cli/src/specone/templates/skills/specone-implement/references/implementer.md
  - plugin/cli/src/specone/templates/skills/specone-fix/references/test-writer.md
tests: []
depends_on: []
last_reviewed: 2026-12-19
---

# Tests check meaning, not layout (agent rule)

## Purpose

An agent once flattened a correct, readable YAML block into one long line only because a test matched the line layout. specone's test-writer and implementer agents get one short rule each, so tests check facts and correct files are never reshaped to fit a strict test.

## Requirements

- When an agent writes a test of text, config or docs, the system shall tell it to assert facts after normalizing layout.
- When a test fails on a correct file that is laid out differently, the system shall tell the implementer agent to return blocked instead of reshaping the file.

## Acceptance criteria

### TEST-MEANING-AC01: Both agents carry the rule

- **Given** the agent files `plugin/agents/test-writer.md` and `plugin/agents/implementer.md`, and their 3 portable copies (`specone-implement/references/test-writer.md`, `specone-implement/references/implementer.md`, `specone-fix/references/test-writer.md` under `plugin/cli/src/specone/templates/skills/`)
- **When** a test reads their Rules sections after flattening whitespace
- **Then** the test-writer's Rules contain "facts, not layout": a test of text, config or docs normalizes whitespace, line breaks and quoting (or parses the file) before it asserts, unless the AC itself is about layout (length, line breaks, exact format)
- **And** the implementer's existing rule about a test that looks wrong also names this case: when a test fails only because a correct file is "laid out differently", it returns `blocked` with the test and never reshapes the file
- **And** each portable copy is byte-identical to its agent file

## Constraints and non-goals

- Owner decision 2026-12-19: ship in v0.28.0.
- One short rule per agent; no other agent text changes. Portable copies are regenerated with `make skills`, never edited by hand.
- No new dependency.

## Glossary

- **Portable copy:** an agent file that `make skills` copies into a skill's `references/` folder for tools other than Claude Code.
- **Blocked:** the agent return status that stops the step and hands the question to the user or the plan step.
- **Normalize layout:** collapse whitespace, line breaks and quote style (or parse YAML or JSON) before comparing.

## Open questions

## History

- 2026-12-19: Created (owner decision for v0.28.0); spec review applied (4 findings; the fix skill's own text stays unchanged).
- 2026-12-19: Done (full lane); change note changes/2026-12-19-test-meaning.md.

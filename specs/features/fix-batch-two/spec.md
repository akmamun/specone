---
id: FIX-BATCH-TWO
title: Small fixes and improvements found while building v0.22.0
status: draft
owner: akmamun
app: cli
code: [plugin/cli/src/specone/workflow.py, plugin/skills/done/SKILL.md, docs/schemas/testrun-1.schema.json]
test: make -C ../.. test
tests: [plugin/cli/tests/]
depends_on: [INSTALL-ANY-TOOL, DONE-LEAN, NEXT-HINT, SKILL-DONE]
last_reviewed: 2026-12-14
---

# Small fixes and improvements found while building v0.22.0

## Purpose

Building FIX-BATCH, DONE-LEAN and NEXT-HINT (v0.22.0) turned up five small
problems and one improvement that no spec covered. None changes what a user asks specone to do;
each makes an existing behavior correct, clearer or cheaper.

## Requirements

- When `specone testrun --skip-proven` is used with a phase other than
  `verify`, the system shall refuse it before looking for a test command.
- When a skill shows a command in a code span, the system shall keep the
  whole command on one line.
- When a test class reuses another test class's helpers, the system shall not
  run the other class's tests again.
- When the NEXT-HINT test checks that the human step names Claude Code, the
  system shall check the closing Next rule sentence only.
- When a JSON output has two shapes, its schema shall require exactly one.

## Acceptance criteria

### FIX-BATCH-TWO-AC01: The phase rule comes first

- **Given** an app with no test command
- **When** `specone testrun <id> --phase green --skip-proven` runs
- **Then** it exits 2 with the usage error that `--skip-proven` works with
  `--phase verify` only

### FIX-BATCH-TWO-AC02: Shown commands stay on one line

- **Given** the done skill and its portable copy
- **When** they are read
- **Then** no inline code span is broken across lines, and a test checks
  every user and step skill for split code spans

### FIX-BATCH-TWO-AC03: Shared test helpers do not rerun tests

- **Given** the DONE-LEAN AC01 tests that reuse the HARDENING review helpers
- **When** the test suite runs
- **Then** the HARDENING-AC03 tests run once, because the helpers live in a
  base class with no tests

### FIX-BATCH-TWO-AC04: The Claude Code check reads the right sentence

- **Given** the NEXT-HINT test for the human step
- **When** it checks the words "in Claude Code"
- **Then** it checks only the closing Next rule sentence, not the earlier
  sentence in the same paragraph

### FIX-BATCH-TWO-AC05: The testrun schema requires exactly one shape

- **Given** the test schema checker (`plugin/cli/tests/schema_check.py`) and
  `docs/schemas/testrun-1.schema.json`
- **When** a `specone.testrun/1` payload is checked
- **Then** the checker supports `oneOf`, and the schema accepts a payload with
  `run` or with `skipped` and `proof`, and refuses one with both or neither

## Constraints and non-goals

- No new dependency.
- AC01 amends DONE-LEAN-AC02's order of checks only; the rules stay the same.
- Non-goal: restoring a file deleted from a placed skill folder; a changed copy
  is a conflict and is never overwritten (INSTALL-ANY-TOOL), checked 2026-12-14.
- Non-goal: a hint-rate eval (docs/proposals/2026-12-14-hint-eval.md).

## History

- 2026-12-14: Created from the v0.22.0 build follow-ups (owner: "fix those in
  next version").

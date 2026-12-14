---
id: LEGACY-SPECS
title: Specs from before the state machine are not shown as waiting work
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/context.py, plugin/cli/src/specone/status.py, docs/cli-json.md, docs/schemas/status-1.schema.json]
test: make -C ../.. test
tests: [plugin/cli/tests/]
depends_on: [CLI-STATE, NEXT-ONE-STEP, FAST-STATUS]
last_reviewed: 2026-12-14
---

# Specs from before the state machine are not shown as waiting work

## Purpose

Specs written before the state machine have no `state.json`. specone
counts them as `draft`, so in this repository `specone next` (and the prompt
hint built from it) keeps suggesting "review spec" for 40 specs that are long
built and tested. Every spec made with `specone new` gets a `state.json`, so in
practice a spec without one is such an old spec. This change stops specone from
offering them as the next step and labels them clearly.

## Requirements

- When `specone next` picks the next step, the system shall skip a spec that
  has no `state.json`.
- When `specone status` lists specs, the system shall show a spec that has no
  `state.json` as `legacy`, not `draft`.

## Glossary

- **Legacy spec**: a spec folder whose `spec.md` exists, whose `state.json`
  does not, and that is not a generated spec (`generated: specone adopt`).
- **Waiting spec**: a spec for which `specone next` gives a step other than
  `done` or `cancelled`, or whose status row has `waiting_for` other than
  `none`.
- **State machine**: the pipeline of states kept in `state.json` (CLI-STATE).
- **Prompt hint**: the `Next:` line shown to the user, built from
  `specone next`.

## Acceptance criteria

### LEGACY-SPECS-AC01: next skips legacy specs

- **Given** a project whose only specs are legacy specs without open blocker
  findings, with a confirmed stack and no host-tool folders
- **When** `specone next --json` runs
- **Then** `spec_id` is null, `action` is `spec` and the reason is
  `nothing to do` (not `no specs yet`); and for the same project plus one spec
  with a `state.json` in `draft`, the output equals the output for that
  project without the legacy specs

### LEGACY-SPECS-AC02: status labels legacy specs

- **Given** a project with a legacy spec without open blocker findings
- **When** `specone status --json` runs
- **Then** that spec's row has `state` `legacy`, `lane` `full` and
  `waiting_for` `none`, so it is listed after the waiting rows; the text table
  shows `legacy` in the STATE column; rows of other specs are unchanged; and
  the output validates against `status-1.schema.json`

### LEGACY-SPECS-AC03: an explicit ID still works

- **Given** a legacy spec
- **When** `specone next <ID> --json`, `specone state get <ID> --json` or
  `specone state list --json` runs
- **Then** they behave as today (the spec is `draft`, lane `full`), and after
  `specone state set <ID> spec_review --by <name>` the spec has a
  `state.json` and is no longer legacy in `status` or `next`

## Constraints and non-goals

- No new dependency.
- `docs/cli-json.md` gains the `legacy` status value and, in the project rule
  order of `specone next`, the sentence that legacy specs are skipped like
  generated specs; the single-spec rules are unchanged; `specone.next/1`
  keeps its schema (DOCS-MATCH-CLI).
- The `state` enum of `specone.status/1` gains `legacy`; no field is removed
  or renamed (D0011).
- A legacy spec with open blocker findings still shows: `specone next` gives
  `fix blockers` and its status row keeps `waiting_for: open_blockers`.
- A hand-written spec folder with no `state.json` is also legacy; naming it
  (AC03) brings it into the pipeline.
- Non-goal: `specone state get`, `specone state list` and `specone context`
  keep showing a legacy spec as `draft` (CLI-STATE-AC04); `legacy` is a
  label of `specone status` only, not a pipeline state.
- Non-goal: writing or changing any `state.json`; no spec moves.
- Non-goal: `specone validate` and `specone trace` stay as they are.

## History

- 2026-12-14: Created (owner: "legacy version not used anymore"; chose the
  small fix over recording each old spec as done).
- 2026-12-14: Spec review applied: schema enum, exact next and status
  results, blockers still shown, adopted specs excluded, state get/list
  unchanged, Glossary.
- 2026-12-14: Done (full lane); change note changes/2026-12-14-legacy-specs.md.

---
id: STEP-KNOWLEDGE
title: Each build step gets only the knowledge it uses
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/context.py, plugin/skills/, plugin/agents/, docs/cli-json.md, docs/schemas/context-1.schema.json, plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md, plugin/cli/src/specone/templates/skills/specone-fix/references/test-writer.md, plugin/cli/src/specone/templates/skills/specone-implement/full-lane.md, plugin/cli/src/specone/templates/skills/specone-implement/references/implementer.md, plugin/cli/src/specone/templates/skills/specone-implement/references/test-writer.md, plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md, plugin/cli/src/specone/templates/skills/specone-plan/references/architect.md]
test: make -C ../.. test
tests: [plugin/cli/tests/]
depends_on: [CLI-CONTEXT]
last_reviewed: 2026-12-15
---

# Each build step gets only the knowledge it uses

## Purpose

`specone context` sends the same knowledge files to every build step. A test
writer gets the dependency policy and the product notes; an implementer gets
the whole architecture text. Only the reviewer has a smaller bundle
(`--role review`, CLI-CONTEXT-AC08). The 2026-12-11 audit measured 1-2K tokens
per step spent on files the step does not use. This change gives the plan,
test and implement steps their own bundle.

## Requirements

- When `specone context` runs with `--role plan`, `--role test` or
  `--role implement`, the system shall keep in `knowledge` and `files` only
  the knowledge files of that role (see the role table under Constraints).
- When the plan, implement and fix skills or the architect, test-writer and
  implementer agents ask for a build step's context, the system shall pass
  that step's `--role`.

## Acceptance criteria

### STEP-KNOWLEDGE-AC01: Each role gets its own knowledge files

- **Given** a project whose common and app knowledge folders hold every
  file named under Constraints (kept and left out, both `lessons.md`
  files), a module file that matches the spec and one that does not
- **When** `specone context <ID> --role plan|test|implement --json` runs
- **Then** the knowledge rows in `knowledge` and `files` are exactly the
  files the role table lists for that role, and none of the files it leaves
  out; `--role review` gives the same output as before this change;
  `--role verify` or any other value is a usage error (exit 2)

### STEP-KNOWLEDGE-AC02: Only the knowledge rows change

- **Given** the same spec with a `design.md`
- **When** `specone context` runs with `--role plan|test|implement`, with and
  without `--task <n>`
- **Then** `role` is the value passed; `patterns`, `task.files`, the spec,
  design and handoff rows of `files`, `warnings` (also for files the role
  leaves out, as `--role review` today) and every other field equal the
  output without `--role`; `estimated_tokens` and `over_budget` are computed from
  the filtered `files` and `patterns`

### STEP-KNOWLEDGE-AC03: The contract only grows

- **Given** `specone context` without `--role`
- **When** it runs
- **Then** its output is unchanged, so the FAST-STATUS goldens
  (`plugin/cli/tests/test_fast_status.py`) pass as they are; the `role` enum
  in `docs/schemas/context-1.schema.json` lists `plan`, `test`,
  `implement`, `review` and null, and every role's output validates against
  it; `docs/cli-json.md` documents each role's files as in the role table

### STEP-KNOWLEDGE-AC04: Skills and agents ask for their role

- **Given** `plugin/skills/`, `plugin/agents/` and the generated copies under
  `plugin/cli/src/specone/templates/skills/`
- **When** a test reads every `specone context` command in them
- **Then** these pass the role, and every other one passes no `--role`:
  - `--role plan`: in `plan/SKILL.md`, the step 1 call (line 77; its output
    goes to the architect in step 3), the step 3 mention of that output
    (line 109) and the handoff restart under Blocked and handoff (line 175);
    and the caller-input line in `architect.md` (line 14); the step 7
    `design.missing_acs` call (line 154) and the step 8 Report call
    (line 165) pass no `--role`;
  - `--role test`: both calls in `test-writer.md` (with `--task` and, in the
    quick lane, without) and the fix skill's call the test-writer writes the
    reproducing test from;
  - `--role implement`: both calls in `implementer.md` (with and without
    `--task`);
  - in `implement/full-lane.md`, both `--task` commands of Tests (lines 22
    and 29) read `specone context <ID> --task <n> --role <role> --json`,
    followed by "`<role>` is `test` for a test task and `implement` for a
    code task"; the task reviewer's `patterns` call passes no
    `--role`;
  - the review skill and the two reviewer agents (`reviewer-spec-compliance.md`,
    `reviewer-security.md`) keep `--role review`;
  and the generated copies equal `make skills` output

## Constraints and non-goals

- Role table. "Matching module files" are the `modules/` files whose `paths`
  overlap the spec, as without `--role` (`apps` mode only).

  | Role | Knowledge files kept |
  |---|---|
  | `plan` | `stack.md`, `architecture.md`, every `conventions.md`, matching module files |
  | `test` | `stack.md`, every `conventions.md`, matching module files |
  | `implement` | as `test`, plus the app's `lessons.md` |
  | `review` | `stack.md`, every `conventions.md`, matching module files (unchanged, CLI-CONTEXT-AC08) |

  `stack.md`, `architecture.md` and `conventions.md` match by file name in
  the common and the app folder, as `review` does; `lessons.md` is kept only
  from the app folder. Every other knowledge file is left out for these roles: `domain.md`,
  `workflow.md`, `integrations.md`, `product.md`, the common `README.md`,
  `security.md`, `review-checklist.md`, `dependency-policy.md` and
  `lessons.md`, and the app's `lessons.md` for `plan`, `test` and `review`.
  The architect reads only `architecture.md` and `stack.md`; the
  test-writer and implementer read every `conventions.md`
  (`plugin/agents/architect.md`, `test-writer.md`, `implementer.md`).
- Additive (docs/contract.md): `--role` gains values only; no field of
  `specone.context/1` is added, removed or reordered; the output without
  `--role` is unchanged; the schema's `role` enum gains the new values.
- Lessons reach a step only as the app's `lessons.md` file row (implement
  role); DONE-LESSON was cancelled.
- No `verify` role: the verify skill reads no knowledge from `context`.
- `docs/cli-json.md` documents the role table.
- Generated skill copies are regenerated with `make skills`, never edited
  by hand.
- No new dependency.

## History

- 2026-12-12: Created (owner: "add all 4").
- 2026-12-14: Amended after the consistency review against v0.24.0 (owner: "amend, re-approve, build"); needs re-approval.
- 2026-12-15: Spec sync: AC04 names the two reviewer agents that keep
  `--role review` and drops a stale line number (owner: "change the spec"
  pattern). Needs re-approval.
- 2026-12-15: Done (full lane); change note changes/2026-12-15-step-knowledge.md.
- 2026-12-21: Changed by CONTEXT-TRIM (owner decision D0056 item 4): with `--role`, `state.last_run.output_tail` (all roles but `implement`), the plan role's trace line numbers and, with `--task`, `design.tasks` differ from the output without `--role` (CONTEXT-TRIM-AC03); the main-session calls named in CONTEXT-TRIM-AC04 use `specone context <ID> --brief --json`. AC text unchanged.

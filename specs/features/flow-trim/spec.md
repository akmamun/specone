---
id: FLOW-TRIM
title: Fewer steps from setup to a shipped PR
status: draft
owner: akmamun
app: cli
code: []
tests: []
depends_on: [OWNER-COMMANDS, CLI-INIT, SKILL-SPEC, SKILL-FIX]
last_reviewed: 2026-12-22
---

# Fewer steps from setup to a shipped PR

## Purpose

A user goes from setup to a merged PR with as few actions as possible, and every step they see is clear. Today a refused owner command shows a raw failure, setup files are never committed, the owner confirms approval twice, verify repeats test and review work that nothing changed since, and done can end up `done` with uncommitted files.

## Requirements

- When an owner command is refused inside a skill, the system shall show the reason and the next step.
- When setup writes files, the system shall give the one command that commits them.
- When a spec waits for approval, the system shall ask the owner for it once.
- When nothing changed since the green run or the last review, the system shall not run that work again in verify.
- When the done step cannot commit, the system shall keep the spec in `verifying`.

## Glossary

- **Owner command**: `/specone:approve`, `/specone:waive` or `/specone:accept`, which run `specone owner`.
- **Proven run**: a passing recorded run of the same command at the current commit with no later failed run (`--skip-proven`).

## Acceptance criteria

### FLOW-TRIM-AC01: A refused owner command is shown cleanly

- **Given** the `approve`, `waive` and `accept` skills
- **When** `specone owner <action> --exit-zero` is refused (usage error or guard refusal)
- **Then** it prints the same error text, then the line `refused (exit <N>)` with the code it would have exited with, then the next step as `specone next` gives it, and exits 0; with `--json` the payload is the same as without `--exit-zero` plus `exit_code` (the code it would have used)
- **And** the three skills pass `--exit-zero`, so Claude Code shows the skill's reply with the reason and one `Next:` line; without `--exit-zero` exit codes are as before

### FLOW-TRIM-AC02: Setup gives the commit command

- **Given** `specone init`
- **When** it writes or keeps project files
- **Then** its `--json` payload has `commit`: the exact `git add ...` command its text output prints (`null` when nothing is to commit)
- **And** the init skill ends its setup reply with that command, for the user to run, and commits nothing itself

### FLOW-TRIM-AC03: The owner approves once

- **Given** a spec in `spec_review` with no open question
- **When** the spec or fix skill asks for approval
- **Then** it shows the ACs and the `Next:` line with the approve step, and asks no separate "Approve?" question; the run continues when the owner says the command ran and `specone state get` shows `approved`

### FLOW-TRIM-AC04: Verify reuses a proven test run

- **Given** verify with an app `test` (no `check`)
- **When** it runs the test check
- **Then** it passes `--skip-proven`, so a proven run at the current commit counts as a pass without running again; lint and typecheck run as before

### FLOW-TRIM-AC05: Verify reuses the last review

- **Given** verify after a recorded review
- **When** `specone findings scope <ID> --json` reports `reuse` true (nothing changed since the last review) and that review has no open spec-compliance finding
- **Then** verify skips its spec sync and says so in one line; otherwise it runs the sync as before

### FLOW-TRIM-AC06: Done commits before it moves

- **Given** the done step
- **When** it has written its files
- **Then** it commits them while the spec is still `verifying`, then moves the spec to `done`, then adds the state files to that same commit (`git commit --amend --no-edit`)
- **And** when the first commit fails, the spec stays in `verifying`, the step shows the error and stops with status `refused`

## Constraints and non-goals

- No new dependency.
- The owner still runs every owner command; no skill approves, waives or accepts.
- Non-goal: changes to the red and green runs or to the review lenses.

## History

- 2026-12-22: Created from the v0.31 flow audit (owner: fix refused owner output, show the commit line, approve once, all flow changes in v0.31).

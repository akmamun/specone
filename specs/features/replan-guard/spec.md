---
id: REPLAN-GUARD
title: Replan guard: sensitive files and a cap ask the owner; replans are remembered
status: active
owner: akmamun
app: cli
code: [docs/decisions/0027-bounded-agents-and-handoff.md, plugin/cli/src/specone/templates/skills/specone-implement/full-lane.md, plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md, plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md, plugin/skills/implement/full-lane.md, plugin/skills/implement/when-stuck.md, plugin/skills/plan/SKILL.md, specs/features/implementer-wording/spec.md]
tests: []
depends_on: [IMPLEMENTER-WORDING, SKILL-IMPLEMENT]
last_reviewed: 2026-12-12
---

# Replan guard: sensitive files and a cap ask the owner; replans are remembered

## Purpose

Since IMPLEMENTER-WORDING, a full-lane implementer that needs a file outside
the plan gets it added by an automatic replan, with no question to the
owner. A second route does the same when the implementer already changed a
file outside the plan (the change is undone and the plan revised). The
security review found two gaps: any file can be added this way, including
specone's own files, CI, the Makefile, package or lock files and test files,
with no cap; and "once per file" is remembered only by the running session.
This spec keeps automatic replans for ordinary code files, asks the owner
for sensitive files and after a cap, and records each automatic replan in
`design.md`, which is committed, so the limits survive a new session.

## Users and scenarios

- The implementer needs one more code file: the plan is revised without a
  question, as today, and `design.md` records it.
- The implementer needs a sensitive file, a file already replanned once, or
  a fourth extra file: the owner is asked.

## Requirements

- When either automatic replan route would add a sensitive file, the
  implement step shall ask the owner instead.
- When `design.md` already lists three automatic replans, or already lists
  the same file, the implement step shall ask the owner instead.
- When the plan step revises the plan for an automatic replan, it shall add
  the file to an "Auto-replans" list in `design.md`.

## Acceptance criteria

### REPLAN-GUARD-AC01: Sensitive files ask the owner

- **Given** a full-lane implementer that returns `blocked` with `file`, or
  that changed a file outside the plan, where the file is sensitive: any file
  under `.specone/`, `.github/`, `.claude/` or `.agents/`, any file in the
  spec's own folder (such as its `design.md`, `spec.md` and `state.json`), a
  file named `Makefile`, `AGENTS.md` or `CLAUDE.md`, a package or lock
  file named `pyproject.toml`, `setup.py`, `setup.cfg`, `requirements*.txt`,
  `Pipfile`, `package.json`, `go.mod`, `go.sum`, `Cargo.toml`, `Gemfile`,
  `pom.xml`, `build.gradle*`, `*.lock` or `*-lock.*` (matched on the file
  name at any depth), or a test file as defined under Tests in
  `plugin/skills/implement/full-lane.md`
- **When** the implement skill handles it
- **Then** it asks the owner, as for any other `blocked`, and does not return
  `replan`; any other file is not sensitive
- **And** a test file the implementer changed is still undone and the
  implementer restarted ("tests are fixed"), without a question and without
  `replan`

### REPLAN-GUARD-AC02: Once per file and a cap of three

- **Given** a full-lane implementer `blocked` with `file`, or one that changed
  a file outside the plan
- **When** the "Auto-replans" list in `design.md` already names that file, or
  already has three entries
- **Then** the implement skill asks the owner instead of replanning; a
  missing list counts as zero

### REPLAN-GUARD-AC03: design.md records each automatic replan

- **Given** the implement skill returns `replan` for a file without asking
  the owner
- **When** the plan step revises `design.md`
- **Then** it adds the file, as a path relative to the repository root
  without a leading `./`, to an `## Auto-replans` list in `design.md`, one
  `- <file>` line per replan; a replan the owner approved after a question
  adds no line

## Constraints and non-goals

- Skill text only: `plugin/skills/implement/when-stuck.md`,
  `plugin/skills/implement/full-lane.md` and `plugin/skills/plan/SKILL.md`,
  and their portable copies via `make skills`; no CLI change. Tests check
  the text.
- A `file` value with a line break, or one that is not a plain relative path
  (absolute, with a `.` or `..` part, with a colon, or starting with
  `owner approved`), is asked like any other `blocked`.
  Names are compared without regard to letter case.
- An automatic replan adds exactly one file. An implementer that changed more
  than one file outside the plan at once is asked.
- When the owner approves an asked file, the implement step returns `replan`
  with the reason `owner approved: <file>: <answer>`; the plan step adds that
  file and no `## Auto-replans` line, and adds the heading only when a first
  automatic replan needs it.
- The list lives in `design.md`, so it restarts only when the plan is written
  from scratch (a reopened spec that keeps its `design.md` keeps its list).
- Non-goal: CI systems other than GitHub Actions (`.gitlab-ci.yml`,
  `.circleci/`, `Jenkinsfile` and the like).
- Changes IMPLEMENTER-WORDING-AC02 in effect (the automatic replan has
  exceptions); IMPLEMENTER-WORDING and the D0027 amendment get a History or
  amendment line, AC text unchanged, as for earlier amendments.

## Glossary

- **Automatic replan:** the implement step returning `replan` for a file
  outside the plan without asking the owner (IMPLEMENTER-WORDING-AC02, and
  the changed-file route in `full-lane.md`).
- **Sensitive file:** a file listed in AC01.

## Open questions

## History

- 2026-12-12: Created from the v0.21.0 end-of-batch round (owner: limit the
  automatic replan; remember replans in the handoff), from security finding
  F4 and spec-compliance finding F3 of IMPLEMENTER-WORDING.
- 2026-12-12: Spec review applied; owner chose: record in `design.md`, all of `.specone/` sensitive, Makefile sensitive and other CI a non-goal, both replan routes guarded.
- 2026-12-12: Task review (owner): the spec folder and agent files (`.claude/`, `.agents/`, `AGENTS.md`, `CLAUDE.md`) are sensitive; a changed test file keeps undo-and-restart. AC01 changed; re-approval needed.
- 2026-12-12: Task review fix: a `file` with a colon or starting with `owner approved` is not a plain relative path (Constraints only; AC text unchanged).
- 2026-12-12: Done (full lane); change note changes/2026-12-12-replan-guard.md.

---
id: FIX-BATCH
title: Three small bugs from real use
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/findings.py, plugin/cli/src/specone/tools.py, plugin/cli/src/specone/knowledge.py, docs/cli-json.md, docs/schemas/init-1.schema.json, plugin/cli/src/specone/init.py, specs/features/cli-findings/spec.md, specs/features/cli-knowledge/spec.md]
test: make -C ../.. test
tests: [plugin/cli/tests/]
depends_on: [CLI-FINDINGS, INSTALL-ANY-TOOL, CLI-KNOWLEDGE]
last_reviewed: 2026-12-13
---

# Three small bugs from real use

## Purpose

Three bugs cost real time on 2026-12-11 and 2026-12-12. A build recorded its
review under the lens `spec` instead of `spec-compliance`: specone accepted it,
and the done step then failed again and again with a confusing message. Setting
up a project for Claude Code that already uses the specone plugin also wrote 11
copied skills, so every command showed twice. And a finished spec failed
`specone validate` because its old plan cited a line that later moved.

## Requirements

- When a finding names a lens specone does not know, the system shall refuse it
  and list the known lenses.
- When a project already enables the specone plugin for Claude Code, the system
  shall not write copied skills for Claude Code.
- When a finished spec's plan cites a line that no longer exists, the system
  shall warn instead of failing.

## Glossary

- **Lens**: the kind of review a finding comes from, passed as
  `specone findings add <id> --lens <lens>`.
- **specone plugin**: the Claude Code plugin `specone@specone`, which already
  gives Claude Code the specone skills.
- **Copied skills**: the `specone-*` skill folders `specone init` places for a
  tool.
- **Plan citation**: a `reuse: <helper> (<file>:<line>)` line in `design.md`.

## Acceptance criteria

### FIX-BATCH-AC01: An unknown review lens is refused

- **Given** `specone findings add <id> --lens <lens>` where `<lens>` is not one
  of `spec-compliance`, `security`, `task`, `ac-tested`, `ac-implemented`,
  `unrequested-change`, `spec-drift` or `correctness`
- **When** it runs
- **Then** nothing is written and it exits 2 with `specone.error/1`, whose
  message starts with `unknown_lens:` and names the given lens and every known
  lens

### FIX-BATCH-AC02: No copied skills next to the plugin

- **Given** a project whose `.claude/settings.json` has `enabledPlugins` with
  `"specone@specone": true`
- **When** `specone init --tools claude` runs, or `specone init` re-runs with
  `claude` already in `tools`
- **Then**:
  - no skill folder is written under `.claude/skills`;
  - the deny rules and prompt suggestions in `.claude/settings.json` are
    written as without the plugin;
  - `tools` gains no `claude`, and a `claude` already there stays;
  - with `--tools claude` alone, no skills of other recorded tools are placed
    or re-checked;
  - the `--json` output and the text report have the warning
    `plugin_provides_skills`

### FIX-BATCH-AC03: Old plan citations do not fail finished specs

- **Given** a spec in `done` or `cancelled` whose `design.md` has a `reuse:`
  citation whose file no longer exists or whose line is past the end of the
  file
- **When** `specone validate --json` runs
- **Then** each such citation is the warning `plan_source_stale` with the
  design file and line, and validate does not fail because of it; a spec in
  any other state keeps the error `plan_source_missing`

## Constraints and non-goals

- The new codes go in docs/cli-json.md (DOCS-MATCH-CLI).
- No new dependency.
- An unknown `--lens` is a usage error (exit 2), not an invalid finding (exit
  1, CLI-FINDINGS-AC01); the check runs before any finding is read.
- Amends CLI-KNOWLEDGE-AC05: for specs in `done` or `cancelled`, a missing
  `reuse:` citation is the warning `plan_source_stale`.
- Only the project's `.claude/settings.json` counts; `false`, a missing key or
  JSON that cannot be read means not enabled.
- Non-goal: changing findings already stored under an unknown lens; re-run that
  review under the right lens.
- Non-goal: deleting or reporting skill copies an earlier `specone init`
  already wrote.
- Non-goal: plugin settings in `.claude/settings.local.json` or user settings.
- Non-goal: changing the review Action's lens names (REVIEW-CHECKS).

## History

- 2026-12-12: Created (owner: "fix those bugs").
- 2026-12-13: Owner clarified AC01 (no AC text change): the task review's
  `task` lens (plugin/skills/implement/full-lane.md) is also a known lens, so
  the known lenses are `spec-compliance`, `security` and `task`.
- 2026-12-13: Owner widened the AC01 clarification (no AC text change): the
  known lenses are every lens specone really records: `spec-compliance`,
  `security`, `task` and the review Action's `ac-tested`, `ac-implemented`,
  `unrequested-change`, `spec-drift`, `correctness` (REVIEW-CHECKS-AC06 needs
  them). Two older tests that used `quality` as "some other lens" use
  `correctness` instead; their meaning is unchanged.
- 2026-12-13: Reopened at verify (owner): AC01 now lists the known lenses in
  its text; AC02 also covers a re-run with `claude` recorded, and
  `--tools claude` alone touches no other recorded tool (spec sync).
- 2026-12-13: Spec review applied: exact lens source and error form (AC01),
  observable AC02 outcomes, deleted-file case (AC03), amended ACs named,
  Glossary and non-goals.
- 2026-12-13: Done (full lane); change note changes/2026-12-13-fix-batch.md.

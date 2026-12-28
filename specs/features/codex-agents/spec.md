---
id: CODEX-AGENTS
title: Native Codex roles and verified continuation across worktrees
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/codex_agents.py, plugin/cli/src/specone/init.py, plugin/cli/src/specone/templates/, plugin/skills/, scripts/codex_continuation.py, scripts/tool_live.py, CONTRIBUTING.md, docs/cli-json.md, docs/install.md, docs/schemas/init-1.schema.json, plugin/cli/ARCHITECTURE.md]
tests: [plugin/cli/tests/test_codex_agents.py, plugin/cli/tests/test_tool_live.py]
depends_on: []
last_reviewed: 2026-12-27
---

# Native Codex roles and verified continuation across worktrees

## Purpose

Codex finds Specone skills but the seven helper roles are only Markdown
references today. A new worktree can also lack the local launcher and skills.
Give Codex native roles and verify continuation from recorded owner approval.

## Users and scenarios

An owner resumes an approved feature in a linked checkout. Codex runs the
correct build step and reports results without asking for another go-ahead.

## Requirements

When Codex is selected, install project roles and prefer them where available.
Keep an inline path for clients without delegation. Verify the actual workflow
independently of discovery and command help.

## Acceptance criteria

### CODEX-AGENTS-AC01: Install seven native roles safely

- **Given** a new or existing project selecting Codex
- **When** init runs, repeats or previews with --dry-run
- **Then** report seven project-scoped TOML definitions under .codex/agents
  in text and JSON. Generate names prefixed with specone- for architect,
  implementer, knowledge-curator, reviewer-security, reviewer-spec-compliance,
  spec-reviewer and test-writer from the existing role instructions.
- **And** verify valid names, descriptions and instructions with Codex.
  Preserve user edits and unrelated files, warn on conflicts, never duplicate
  roles, never write during preview and leave non-Codex installs unchanged.
- **And** when `.codex` or `.codex/agents` is a symlink or not a real folder,
  write no role and no guard hook there and warn; name each written role file
  in the `git add` command the init report prints.

### CODEX-AGENTS-AC02: Dispatch the right step and preserve human decisions

- **Given** Codex resumes a spec or fix with current recorded approval
- **When** a step needs a helper and delegated execution is available and authorized
- **Then** use its installed role with the step's scoped inputs. Follow the
  selected lane through verification without asking to continue. Preserve
  the test-first order, separate review lenses and read-only reviewer duties.
- **And** fall back to the corresponding inline checklist when unavailable.
  Keep owner questions in the parent session. Stop on stale approval or a
  real blocker. No agent approves, waives, pushes or grants trust for the owner.

### CODEX-AGENTS-AC03: Repeat setup in a linked worktree

- **Given** a fresh linked worktree with tracked project configuration
- **When** the documented local setup command runs twice in that worktree
- **Then** the launcher works, Codex reports the 11 expected skill names
  without an extra namespace, and the seven roles resolve in that checkout.
  Keep project instructions, owner gates and unrelated changes intact.
- **And** test paths with spaces, report missing or untrusted hooks separately,
  and never change sibling checkouts or the user's global Codex configuration.

### CODEX-AGENTS-AC04: Measure continuation in a real Codex session

- **Given** a disposable approved fixture for each lane and a stale control
- **When** the owner starts the opt-in live check with one resume request
- **Then** require evidence of the same spec ID, full-lane planning or quick
  implementation, failing then passing tests, review and successful verification
  without routine confirmation. Record role use separately from inline fallback.
  A plan-only reply, premature success or invented approval fails the check.
- **And** the stale control must stop before implementation. Offline tests
  exercise the scorer, including missing evidence, timeout and authentication
  failure. Never count mocks or a skipped live run as a live pass.

## Constraints and non-goals

Preserve existing approval hashes, hook trust and host permissions. No new
dependencies, automatic paid runs, global role installation or changes to
Claude Code routing. Existing projects opt in through init. New worktrees
require local setup when the install files are ignored.

## Open questions

## History

- 2026-12-27: Created from the Codex compatibility review and owner request.
- 2026-12-27: Done (full lane); change note changes/2026-12-27-codex-agents.md.
- 2026-12-28: Amended by CODEX-ROLE-UPGRADE: CODEX-AGENTS-AC01: init now rewrites a role file whose exact text an older specone release shipped for that role (row action `update`); any other differing file is still kept with the warning. AC text unchanged.

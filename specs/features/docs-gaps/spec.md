---
id: DOCS-GAPS
title: Docs agree with the CLI and cover everyday situations
status: active
owner: akmamun
app: cli
code: [README.md, docs/guide.md, docs/troubleshooting.md, docs/spec-format.md, docs/cli-json.md, docs/install.md, docs/security.md, SECURITY.md, plugin/cli/ARCHITECTURE.md, review/README.md, review/action.yml]
tests: [plugin/cli/tests/test_docs_gaps.py]
depends_on: [SMOKE-DOCS, DOCS-MATCH-CLI, FIX-DEPS-INIT]
last_reviewed: 2026-12-21
---

# Docs agree with the CLI and cover everyday situations

## Purpose

The v0.30.0 docs audit found eleven places where the docs and the CLI
disagree, six everyday situations with no written path, and one rule no doc
states. Examples of the disagreements:

- The README's "No AI tool?" tip fails in a fresh folder.
- Five places say `specone audit` is the only network use, but
  `approve --pr` calls GitHub through `gh`.
- The guide lists a config default that `init` never writes.
- One CLI module is missing from the architecture notes.

The six situations are removing specone, cancelling, renaming or splitting
a spec, reopening a done spec, moving to another machine and a re-tagged
release. The rule is that a spec naming two apps runs only the first app's
commands.

## Users and scenarios

- A new user without an AI tool follows the README and it works.
- A user who wants to remove specone from a project finds what to delete,
  and what to keep.
- A maintainer who adds a CLI module is told by a test to describe it.

## Requirements

- When a user reads the docs named in AC01, the system shall describe each
  audited item as the CLI behaves.
- When a user meets an everyday situation, the system shall say what to do
  in the troubleshooting doc, or for specs with several apps in the spec
  format doc.
- When a CLI module exists, the system shall name it in the architecture
  notes.

## Glossary

- **Everyday situation**: a common task outside the build flow, such as
  removing specone from a project.
- **Smoke job**: the `review-smoke` CI job that runs the review Action in
  `mode: analyze` on pull requests.
- **Handoff note**: `.specone/state/<ID>.handoff.md`, the note a session
  leaves for the next one.
- **Re-tagged release**: a release tag moved to a new commit.
- **Module**: a `.py` file in `plugin/cli/src/specone/`.
- **Subpackage**: a folder in `plugin/cli/src/specone/` with an
  `__init__.py`.

## Acceptance criteria

### DOCS-GAPS-AC01: The docs match the CLI

- **Given** `README.md`, `docs/guide.md`, `docs/cli-json.md`,
  `docs/install.md`, `docs/security.md`, `SECURITY.md`,
  `plugin/cli/ARCHITECTURE.md`, `review/README.md` and `review/action.yml`
- **When** a test reads them
- **Then** each of these holds, and the test fails naming each item not
  met:
  1. the README's "No AI tool?" tip names `specone init` before
     `specone new`;
  2. where `SECURITY.md`, `docs/security.md`, `docs/install.md` (Network
     use), the `specone audit` row of `docs/cli-json.md` and the `audit.py`
     row of `plugin/cli/ARCHITECTURE.md` describe network use, each names
     both `specone audit` (OSV) and `specone approve --pr` (GitHub, through
     `gh`), and none says "only network call", "only network code" or
     "only command that uses the network";
  3. the `specone handoff` row of `docs/cli-json.md` names `--takeover` and
     `--by`;
  4. the `sarif-file` row of `review/README.md` and its description in
     `review/action.yml` say it is empty in `mode: analyze`;
  5. `review/README.md` says the smoke job runs the Action in
     `mode: analyze` on pull requests when the repository variable
     `SPECONE_REVIEW_SMOKE` is `true`;
  6. the guide's list of states has `reviewing`;
  7. the guide's "The files" list has `.specone/reports/` and says it holds
     generated reports, ignored through `.specone/.gitignore`;
  8. the guide's config table gives `[agents] stall_hours` the default
     `6 (not written)`, and its sentence on what the CLI reads names
     `stall_hours`

### DOCS-GAPS-AC02: Troubleshooting covers everyday situations

- **Given** `docs/troubleshooting.md`
- **When** a test reads it
- **Then** it has a section "Everyday situations" with one entry each, and
  the test fails naming each one missing:
  1. remove specone from a project: delete `.specone/` and the skill
     folders; in `CLAUDE.md` (or `.claude/CLAUDE.md`) only the block
     between the `specone:rule` markers; in an `AGENTS.md` the user already
     had only the `## specone` section; in `.claude/settings.json` only the
     specone deny rules; keep `specs/features/` (the specs and their proof)
     unless the user wants them gone; link to the uninstall steps in
     `docs/install.md`;
  2. cancel a spec: `cancelled` is final; write a new spec with a new ID;
  3. rename or split a spec: before approval, rename the folder and ID by
     hand; after approval, cancel it and write new specs; an approved AC ID
     is never reused or renumbered;
  4. reopen a done spec: `specone state set <ID> draft`, then re-approve;
  5. continue on another machine: commit and push, pull, then
     `specone next <ID>`; handoff notes in `.specone/state/` do not travel;
  6. update after a re-tagged release: uninstall and install the plugin
     (and the `uv tool` CLI), or the link to those steps in
     `docs/install.md`
- **And** given an empty temporary git project with one app, when the test
  runs `specone init --dry-run --json --tools claude`, every path it would
  create is equal to, or inside, a path entry 1 names (skill folders by the
  pattern `specone-*`); the test fails naming each path not covered

### DOCS-GAPS-AC03: Specs that name two apps are explained

- **Given** `docs/spec-format.md`
- **When** a test reads it
- **Then** the `app` row, or a paragraph right under the table that names
  `app`, says that with a list of apps, red, green and verify run the first
  listed app's commands, and the other apps' tests run only through a
  spec-level `test` or the first app's `check`

### DOCS-GAPS-AC04: Every CLI module is named in the architecture notes

- **Given** `plugin/cli/ARCHITECTURE.md` and `plugin/cli/src/specone/`
- **When** a test compares them
- **Then** every module but `__init__.py` and `__main__.py` appears as
  `<name>.py`, and every subpackage as `<name>/`, in code formatting in the
  notes; the test fails naming each missing one, and fails when it finds no
  module at all
- **And** the repository passes it: `claims.py` is added to the notes

## Constraints and non-goals

- No change to CLI behavior; docs and the tests that check them only. The
  `.specone/reports/` ignore line itself comes from FIX-DEPS-INIT.
- The tests normalize layout (line breaks, emphasis), so rewording that
  keeps the meaning still passes.
- Files inside a subpackage (such as `stack/cmd.py`) and `templates/` are
  not checked by AC04.
- History and archive files (`docs/archive/`, `docs/history/`, past
  `CHANGELOG.md` entries) and other specs' files are not edited.
  `docs/install.md`, `docs/security.md` and `SECURITY.md` change only in
  their network-use text.

## Spec review

- 2026-12-20: Written from the v0.30.0 docs audit.
- 2026-12-20: Spec review: 13 findings applied (smoke job is opt-in,
  positive network check with ARCHITECTURE.md, numbered items, shared-file
  removal rules, fixed dry-run fixture, exact module names, real
  `depends_on`, glossary).

## History

- 2026-12-20: Draft.
- 2026-12-21: Done (full lane); change note changes/2026-12-21-docs-gaps.md.

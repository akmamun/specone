---
id: ARCH-DOCS
title: Architecture docs and diagrams that match the code, kept true by tests
status: draft
owner: akmamun
app: cli
code: [plugin/cli/ARCHITECTURE.md, review/ARCHITECTURE.md, docs/PROJECT_BRIEF.md, docs/guide.md, docs/install.md, docs/cli-json.md, mkdocs.yml, docs/assets/]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=ARCH-DOCS
depends_on: [DOCS-GAPS, DOCS-SITE, INSTALL-DIST, DOCS-SITE-MORE]
last_reviewed: 2026-12-25
---

# Architecture docs and diagrams that match the code, kept true by tests

## Purpose

The architecture docs no longer match the code. This spec fixes them, adds
six diagrams, and adds tests so they stay true.

What is wrong today:

- `plugin/cli/ARCHITECTURE.md` says "Imports only point down this table",
  but 23 top-level imports point up it (for example `amend.py` imports
  `approve`, `findings.py:58` imports `workflow`, `context.py:69` imports
  `upgrade`, `validate.py` imports `adopt` and `state`, `stack/cmd.py:38`
  imports `state`).
- Its provider paragraph names `trace` and `approve` as the check providers
  and `approve`, `findings` and `workflow` as the guard providers; the code
  also has checks in `knowledge.py` and `stack/cmd.py`, and guards in
  `knowledge.py` and `state.py` itself. "`state.py` never imports a module
  that registers a guard" is false inside functions (`state.py` imports
  `findings` and `workflow` there).
- Its refusal list misses `done_test_missing`, `done_uncommitted`,
  `amend_source_open`, `amend_proof_missing` and `review_round_limit`, and
  repeats the list in `docs/cli-json.md`, which itself misses
  `amend_source_open` and `amend_proof_missing` and leaves
  `review_round_limit` and `amend_source_open` out of its forceable list.
- The mermaid module map puts `tools` among the commands (it has no
  `register`) and leaves out `guard`, `amend`, `owner`, `pr` and
  `superpowers`.
- The denylist is "27 patterns" (the code has 34). "Commands without a
  config" misses `owner` and `state merge`. The `.specone/.gitignore` lines
  are stale (the code writes `*.lock`, `state/`, `*.handoff.md`, `reports/`,
  `backup/`). `audit waive` and the `state` subcommands are not named.
- `review/ARCHITECTURE.md` has the same import rule, broken by `diff.py` and
  `inputs.py`, which import `workspace` above them.
- `docs/PROJECT_BRIEF.md` shows `findings accept` (removed), keeps its own
  full command list next to `docs/commands.md` (DOCS-SITE-MORE-AC05), draws
  `.specone/state/` and `.specone/metrics/` as "one JSON file per spec"
  (both moved to the spec folder in D0045), omits the quick-lane moves and
  direct `cancelled`, and says `planned` and `implementing` need `design.md`
  (only in the full lane).

This change makes those docs true and adds tests that read the code, so
they stay true. It adds six diagrams, each checked by a test against the
code by node and edge names: the CLI module map, the state machine for both
lanes, the build steps and their agents, the done gate, the install paths
and the review Action flow. It extends the DOCS-GAPS approach
(`plugin/cli/tests/test_docs_gaps.py`, `ModulesNamedTest`): plain-text
reads, layout normalized, no new dependency. This is what similar projects
do for design docs: one source per fact, and a test where a doc names code.

## Expected outcome

| Measure | Before (v0.32.0) | After |
|---|---|---|
| Top-level imports that point up the module table | 23 (CLI), 2 (review Action) | 0, by test |
| Refusal codes in the code missing from `docs/cli-json.md` | 2 (and 2 forceable codes missing from its forceable list) | 0, by test; one list, ARCHITECTURE.md links it |
| Stale facts in ARCHITECTURE.md found by the audit (provider sets, the `state.py` import sentence, denylist count, commands without a config, `.gitignore` lines, unnamed subcommands) | 6 | 0, each checked by a test |
| PROJECT_BRIEF section 6: command lists kept by hand next to `docs/commands.md`; removed or hidden subcommands shown | 1 full list, 1 hidden shown (`findings accept`) | links `commands.md`; 0 unregistered (outside Phase 2 and 3 rows) or hidden, by test |
| Diagrams checked against the code | 0 (one module map, wrong) | 6 |
| Mermaid diagrams that render on the docs site | 0 (shown as code) | every one, with no third-party request (if open question 1 is answered (b)) |

How measured: this spec's tests in `make check`, which read the code with
`ast` (no import of command modules) and the docs as text. The "before"
numbers come from the same reads on the v0.33 branch (2026-12-25).

Not checked by a script: that the browser loads no file from `unpkg.com`
on the built site (Material for MkDocs 9.8.2 fetches
`https://unpkg.com/mermaid@11/dist/mermaid.min.js` only when no `mermaid`
object exists yet); it is checked once by hand with the built site and the
browser's network view.

## Users and scenarios

- A contributor reads `plugin/cli/ARCHITECTURE.md` before adding a module
  and places its imports by the table; the test tells them when an import
  points up.
- A contributor adds a guard, a check, a refusal code, a subcommand or a
  denylist pattern; a test names the doc line to update.
- A new user reads the guide on the docs site and sees the state machine,
  the build steps and the done gate as pictures, not code blocks.
- A maintainer reviews the review Action and follows its flow diagram,
  whose nodes are real functions.

## Requirements

- When a module of the CLI or of the review Action imports another at top
  level, the system shall have the imported module below the importer in
  that architecture doc's module table, and shall list each import inside a
  function that points up under the table.
- When `plugin/cli/ARCHITECTURE.md` names guard providers, check providers,
  the denylist size, the commands that run without a config, the
  `.specone/.gitignore` lines or a module's subcommands, the system shall
  name exactly what the code has.
- When the code adds a refusal code, the system shall list it once, in the
  Refusals section of `docs/cli-json.md`, and in its forceable list when it
  is forceable.
- When `docs/PROJECT_BRIEF.md` shows the CLI table, the `.specone/` tree or
  the state moves, the system shall match the code.
- When a doc has a mermaid diagram of the module map, the state machine,
  the build steps, the done gate, the install paths or the review flow, the
  system shall name only nodes and edges that exist in the code.
- Where the docs site shows a page with a mermaid diagram, the system shall
  draw it without a request to a host other than the site's own.

## Acceptance criteria

### ARCH-DOCS-AC01: The import rule in both architecture docs is true

- **Given** the module table of `plugin/cli/ARCHITECTURE.md` (every file
  of a subpackage, such as `stack/cmd.py`, counts as its `stack/` row) and
  of `review/ARCHITECTURE.md`, and the package sources read with `ast`
- **When** the test compares each `specone` (or `specone_review`) import
  with the table order
- **Then** every top-level import goes to a module below the importer, and
  the table is reordered so this holds (the top-level graph has no cycle
  today)
- **And** every import inside a function that goes to a module above the
  importer is listed under the table as `<importer> → <imported>`, and the
  list has no entry the code does not have; the rule sentence says both
- **And** the test fails naming each wrong import, and fails when it finds
  no module

### ARCH-DOCS-AC02: Providers and the module map match the code

- **Given** `plugin/cli/ARCHITECTURE.md` and the CLI sources
- **When** the test reads the provider paragraph and the module map diagram
- **Then** the paragraph names as check providers exactly the modules that
  call `register_check` (today `approve`, `knowledge`, `stack/`, `trace`) and
  as guard providers exactly the modules that call `register_guard` (today
  `approve`, `findings`, `knowledge`, `state`, `workflow`), and says that
  `validate.py` and `state.py` import providers only inside functions
- **And** the module map is a mermaid `flowchart` whose group of command
  modules names exactly the modules with a top-level `register` function
  (today 21, `stack/` included) and whose other group names every other
  module but `cli`, `__init__` and `__main__`; each edge `A --> B` between
  two modules is an import of `B` in `A` (top level or inside a function)

### ARCH-DOCS-AC03: Facts and refusal codes in ARCHITECTURE.md are the code's

- **Given** `plugin/cli/ARCHITECTURE.md`, `docs/cli-json.md` and the CLI
- **When** the test reads them
- **Then** the `DENYLIST` line names the number `len(secrets.DENYLIST)`;
  "Commands without a config" names `--version` and every command or
  subcommand that sets `needs_config=False` (today also `owner` and
  `state merge`); the `.specone/.gitignore` text names each entry of
  `init.GITIGNORE_LINES`; and each module row names every visible
  subcommand its `register` adds (today also `audit waive` and
  `state get|set|list|merge`), hidden ones (`findings accept`,
  `owner accept`) left out
- **And** ARCHITECTURE.md keeps the refusal rules but no code list: it links
  `docs/cli-json.md#refusals-speconemove1-speconeapprove1-speconelane1`
- **And** that Refusals section names every code passed to `Refusal(...)`
  in the CLI sources, and its forceable list names exactly the codes passed
  with `forceable` true (today the Refusals list gains `amend_source_open`
  and `amend_proof_missing`; the forceable list gains `amend_source_open`
  and `review_round_limit`)

### ARCH-DOCS-AC04: PROJECT_BRIEF matches the code

- **Given** `docs/PROJECT_BRIEF.md` and the CLI
- **When** the test reads sections 5, 6 and 8
- **Then** section 6's CLI table links `commands.md` for the full list and
  names no command or subcommand that is not registered, except in rows
  whose Phase is 2 or 3; it names no hidden subcommand (no
  `findings accept`)
- **And** section 5 replaces the state block with a link to
  `guide.md#spec-states` (AC05) and a sentence each for the quick-lane moves and a
  direct move to `cancelled` from any active state; its backward-move table
  gives exactly the pairs of `state.BACKWARD` and `state.QUICK_BACKWARD`
  (plus `blocked` back to `spec_review`); and the `design.md` guard says
  full lane only
- **And** section 8's tree names each file of `init.COMMON_FILES`, each
  folder entry of `init.GITIGNORE_LINES` (`state/`, `reports/`,
  `backup/`) with what it holds today, and no `metrics/` folder

### ARCH-DOCS-AC05: The state machine and the done gate are drawn from the code

- **Given** `docs/guide.md`, which gets a new `### Spec states` heading
  under `## Rules that keep agents honest` (anchor `#spec-states`),
  `specone.state` and the guard functions
- **When** the test reads the mermaid diagram under `### Spec states` and
  the done gate diagram in `## Rules that keep agents honest`
- **Then** the `stateDiagram-v2` names every state of `state.STATES`; its
  unlabelled edges between pipeline states are exactly `FORWARD`,
  `BACKWARD` and (labelled `amend path`) `AMEND_PATH`; its edges labelled
  `quick` are exactly `QUICK_FORWARD` and `QUICK_BACKWARD`; `blocked`
  and `cancelled` carry a note "from any active state", and the edges out
  of `blocked` are to `spec_review` and `cancelled` (back to its origin in
  the note)
- **And** the done gate `flowchart` names exactly the refusal codes a move
  to `done` can get: the codes of `workflow._done_guard`,
  `knowledge._knowledge_guard`, `findings._major_guard`,
  `findings._blocker_guard` (`review_missing`, `open_blockers`) and
  `approve._stale_guard` (`approval_stale`)

### ARCH-DOCS-AC06: Build steps, install paths and the review flow are checked

- **Given** `docs/guide.md` ("What the agent does"), `docs/install.md` and
  `review/ARCHITECTURE.md` ("Flow (`run.py`)")
- **When** the test reads their mermaid diagrams
- **Then** the build-steps diagram has the steps `spec`, `plan`,
  `implement`, `review`, `verify` and `done`, a node for every file in
  `plugin/agents/`, and an edge from a step to an agent only when
  `plugin/skills/<step>/SKILL.md` names that agent
- **And** the install diagram has a node for every `##` heading of
  install.md whose section, its `###` subsections included, has a line with
  `/plugin install`, `claude plugin install`, `uv tool install`,
  `pipx install`, `git submodule add` or `init --tools`, except `## Upgrade`
  and `## Remove` (today Quick install, Claude Code plugin, One person: uv
  or pipx, Team: git submodule, Windows, Supported AI tools); every other
  node is the start or `specone init`
- **And** each node of the review flow diagram names a function of
  `review/src/specone_review/` as `` `name` `` or `` `module.name` `` that
  exists there, in the order of the numbered Flow steps, one node or more
  per step

### ARCH-DOCS-AC07: The docs site draws mermaid with no third-party request

- **Given** `mkdocs.yml` and `docs/assets/`
- **When** the test reads them
- **Then** `pymdownx.superfences` has a `custom_fences` entry for
  `mermaid` (class `mermaid`, `fence_code_format`), and `extra_javascript`
  lists one local file `assets/mermaid-<version>.min.js`, whose SHA-256
  equals the one the test pins, with mermaid's MIT license file next to it
- **And** the DOCS-SITE-AC01 test still passes: `search` is the only
  plugin and `mkdocs.yml` names no host other than `visieai.github.io` and
  `github.com`

## Constraints and non-goals

- Amends no approved AC when open question 1 is answered (b) or (c). Answer
  (a) would amend DOCS-SITE-AC01 ("makes no third-party request") through
  `specone amend DOCS-SITE --source ARCH-DOCS` after approval (D0034,
  AMEND-PROOF), and AC07 would load mermaid from unpkg instead.
- Approved ACs that read these docs keep passing, unamended:
  DOCS-GAPS-AC01 item 2 (the `audit.py` row of ARCHITECTURE.md and the
  `specone.audit/1` row of `docs/cli-json.md` keep naming the network use),
  DOCS-GAPS-AC04 (every module named), DOCS-SITE-MORE-AC05 (`docs/commands.md`
  stays the one full command list; PROJECT_BRIEF links it), SECRET-LIST-AC09 (`[secrets] files`
  and `secret_match` in ARCHITECTURE.md), FIX-BATCH-FIVE-AC04 (the v0.30.0
  words in `review/ARCHITECTURE.md`), FINISH-TOUCHES-AC02 (no removed path in
  ARCHITECTURE.md or PROJECT_BRIEF), DOCS-SITE-AC02 (PROJECT_BRIEF stays off
  the site) and DOCS-SITE-MORE-AC04 (no Use cases section repeats a guide
  block).
- No change to CLI or review Action behavior; docs, `mkdocs.yml`, the
  vendored script and tests only. No module is moved to make the table
  order work: the top-level import graph has no cycle, so a reorder is
  enough.
- Diagrams are written by hand and checked by tests; no generator script
  and no rendering step (an SVG build would need mermaid-cli, a Node
  dependency).
- Shared files: `docs/install.md` belongs to INSTALL-DIST and `mkdocs.yml`
  nav and the new pages to DOCS-SITE-MORE; this spec adds only the install
  diagram, the `custom_fences` entry and `extra_javascript`, after both are
  done. `docs/cli-json.md` and `docs/guide.md` are also changed by
  KNOWLEDGE-FRESH; this spec touches only the Refusals section and the new
  diagrams there, and is built after KNOWLEDGE-FRESH (or rebases on it).
- The guide's four-stage overview flowchart stays as a picture of the
  stages; it names no code, so no test checks it.
- The inner order of `stack/` and internal knowledge files
  (`.specone/knowledge/apps/cli/architecture.md`, KNOWLEDGE-FRESH) are out
  of scope.
- The vendored mermaid file is not in the dist (the dist holds no docs), is
  updated by hand with its pinned hash, and is not installed by any package
  manager.

## Glossary

- **Module table:** the table under "Module map" in an architecture doc;
  its order is the allowed import direction (down only).
- **Top-level import:** an import statement in a module's body, run when
  the module loads; an import inside a function runs only when called.
- **Provider:** a module that adds a guard (`state.register_guard`) or a
  check (`validate.register_check`) when it is imported.
- **Refusal code:** the stable `code` of a `Refusal`, shown when a move or
  approval is refused.
- **Hidden subcommand:** one added with no `help=`, so `--help` does not
  list it (for example `findings accept`, findings.py); every other
  subcommand is visible.
- **Forceable:** a refusal that a move passes with `--force` and a note.
- **Lane:** `quick` or `full`; the quick lane adds its own moves
  (`QUICK_FORWARD`, `QUICK_BACKWARD`), which skip `planned` and `reviewing`.
- **Done gate:** the refusals a move to `done` can get.
- **Pipeline state:** a state of `state.STATES` other than `blocked` and
  `cancelled`.
- **Mermaid:** a text format for diagrams inside a fenced block; GitHub
  draws it, and MkDocs Material draws it with the mermaid script.
- **Vendored:** a third-party file copied into the repository at a pinned
  version, so the site loads it from itself.

## Open questions

- [ ] How should the docs site draw mermaid? Material for MkDocs 9.8.2
  loads `https://unpkg.com/mermaid@11/dist/mermaid.min.js` when a page has
  a diagram and no `mermaid` script is loaded, which breaks DOCS-SITE-AC01
  ("no third-party request"); today `mkdocs.yml` has no `custom_fences`, so
  the guide's diagram shows as code. (a) Amend DOCS-SITE-AC01 to allow
  unpkg: no file in the repository, but every reader's browser calls a
  third-party host, and the version floats inside `@11`. (b) Vendor one
  pinned `mermaid.min.js` (MIT) under `docs/assets/` with its hash checked
  by a test: a new third-party asset (owner approval, CONTRIBUTING item 4)
  of a few MB in the repository, never in the dist, updated by hand.
  (c) Diagrams only in files GitHub draws (both ARCHITECTURE.md files and
  PROJECT_BRIEF); guide.md and install.md get none, and AC05 and AC06 move
  those diagrams to `plugin/cli/ARCHITECTURE.md`; AC07 is dropped, the
  render row of Expected outcome becomes "not applicable", and AC06's
  install diagram moves to `plugin/cli/ARCHITECTURE.md`. Recommended: (b),
  the site keeps its no-third-party rule and every reader sees the
  pictures.
- [ ] Should PROJECT_BRIEF section 6 keep its own full subcommand table, or
  link `docs/commands.md` (DOCS-SITE-MORE-AC05, already the full list,
  checked by a test)? Recommended: link it, keep only the planned Phase 2
  and 3 rows and the slash commands, so each fact has one source (AC04 is
  written this way).

## History

- 2026-12-25: Drafted from the v0.33 architecture and knowledge audit;
  every fact re-checked against the code on the v0.33 branch.
- 2026-12-25: Spec review applied: done gate adds `review_missing` and names
  `_blocker_guard`/`_stale_guard`; PROJECT_BRIEF section 6 links
  `commands.md`; new `### Spec states` heading; exact install-node rule;
  DOCS-GAPS-AC01 item 2 kept; KNOWLEDGE-FRESH shared files; AC03 wording;
  Glossary terms and a plain Purpose; option (c) effects; second open
  question.

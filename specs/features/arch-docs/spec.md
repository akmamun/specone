---
id: ARCH-DOCS
title: Architecture docs and diagrams that match the code, kept true by tests
status: active
owner: akmamun
app: cli
code: [plugin/cli/ARCHITECTURE.md, review/ARCHITECTURE.md, docs/PROJECT_BRIEF.md, docs/cli-json.md, mkdocs.yml, docs/assets/]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=ARCH-DOCS
depends_on: [DOCS-GAPS, DOCS-SITE, DOCS-SITE-MORE]
last_reviewed: 2026-12-25
---

# Architecture docs and diagrams that match the code, kept true by tests

## Purpose

The architecture docs no longer match the code. This spec fixes them, adds
two tested diagrams and one hand-written one, and adds tests so they stay
true.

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
- The denylist is "27 patterns" (the code has 34; 45 after
  SECURITY-HARDEN). "Commands without a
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
they stay true. It keeps diagrams few and in the two ARCHITECTURE.md files,
which GitHub draws: the CLI module layers and the state machine for both
lanes, each checked by a test against the code, and a hand-written review
Action flow. The done gate, the build steps and the install paths stay as
prose in `docs/guide.md` and `docs/install.md` (INSTALL-DIST), which
already cover them. The docs site draws its existing mermaid diagram (the
guide's overview) from one vendored, pinned script. It extends the DOCS-GAPS approach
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
| Diagrams checked against the code | 0 (one module map, wrong) | 2 (module layers, state machine for both lanes), plus 1 hand-written review flow |
| Mermaid diagrams that render on the docs site | 0 of 1 (the guide's overview shows as code) | 1 of 1, with 0 third-party requests |
| Mermaid script version on the site | floats inside `@11` on unpkg (if loaded) | 1 pinned file, its SHA-256 checked by a test |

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
- A contributor changes a move in `state.py`; the state machine test names
  the diagram edge to add or remove.
- A new user reads the guide on the docs site and sees its overview as a
  picture, not a code block.
- A maintainer reviews the review Action and follows its hand-written flow
  diagram next to the numbered Flow steps.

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
- When `plugin/cli/ARCHITECTURE.md` has a mermaid diagram of the module
  layers or the state machine, the system shall name exactly the nodes and
  edges that exist in the code.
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
  `../plugin/cli/ARCHITECTURE.md#state-machine` (AC05) and a sentence each for the quick-lane moves and a
  direct move to `cancelled` from any active state; its backward-move table
  gives exactly the pairs of `state.BACKWARD` and `state.QUICK_BACKWARD`
  (plus `blocked` back to `spec_review`); and the `design.md` guard says
  full lane only
- **And** section 8's tree names each file of `init.COMMON_FILES`, each
  folder entry of `init.GITIGNORE_LINES` (`state/`, `reports/`,
  `backup/`) with what it holds today, and no `metrics/` folder

### ARCH-DOCS-AC05: The state machine is drawn from `state.allowed_moves`

- **Given** `plugin/cli/ARCHITECTURE.md`, which gets a new `### State
  machine` heading (anchor `#state-machine`) under "Step 1.2: state and the
  modules that move it", and `specone.state`
- **When** the test reads the `stateDiagram-v2` under that heading and
  calls `state.allowed_moves` for each state, in each lane
- **Then** the diagram names every state of `state.STATES`; its edges not
  labelled `quick` are exactly the moves `allowed_moves` gives in the full
  lane, and its edges labelled `quick` are exactly the moves it gives in the
  quick lane only; the moves to `blocked` and `cancelled` from every active
  state are one note "from any active state", not edges
- **And** the edges out of `blocked` are to `spec_review` and `cancelled`,
  with a note "or back to the state it came from", and `done` has the one
  edge `allowed_moves` gives it (to `draft`)
- **And** the test fails naming each missing or extra edge

### ARCH-DOCS-AC06: The docs site draws mermaid from one vendored, pinned file

- **Given** `mkdocs.yml` and `docs/assets/`
- **When** the test reads them
- **Then** `pymdownx.superfences` has a `custom_fences` entry for
  `mermaid` (class `mermaid`, `fence_code_format`), and `extra_javascript`
  lists one local file `assets/mermaid-<version>.min.js`, whose SHA-256
  equals the one the test pins, with mermaid's MIT license text next to it
  (`docs/assets/mermaid-LICENSE.txt`) and a note naming its source and
  version
- **And** the DOCS-SITE-AC01 test still passes: `search` is the only
  plugin and `mkdocs.yml` names no host other than `visieai.github.io` and
  `github.com`

## Constraints and non-goals

- Amends no approved AC. The vendored mermaid file (option (b)) keeps
  DOCS-SITE-AC01 ("makes no third-party request") true; the owner approved
  this third-party asset on 2026-12-25 (CONTRIBUTING item 4).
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
- Diagrams are written by hand; no generator script and no rendering step
  (an SVG build would need mermaid-cli, a Node dependency). Only the module
  layers (AC02) and the state machine (AC05) are tested. The review Action
  flow in `review/ARCHITECTURE.md` ("Flow (`run.py`)") is one hand-written
  `flowchart` beside the numbered steps, with no test.
- No diagram of the done gate, the build steps or the install paths, and
  no new site page: `docs/guide.md` and `docs/install.md` (INSTALL-DIST)
  cover them in prose. No site page renders ARCHITECTURE.md today, so none
  is added.
- Shared files: `mkdocs.yml` nav and the new pages belong to
  DOCS-SITE-MORE; this spec adds only the `custom_fences` entry and
  `extra_javascript`, after it is done. `docs/cli-json.md` is also changed
  by KNOWLEDGE-FRESH; this spec touches only its Refusals section, and is
  built before KNOWLEDGE-FRESH, which is last in the batch and adds only
  its `specone.validate/1` row.
- This spec owns the `DENYLIST` line of `plugin/cli/ARCHITECTURE.md`;
  SECURITY-HARDEN does not edit it.
- The guide's four-stage overview flowchart stays as a picture of the
  stages; it names no code, so no test checks it. It is the diagram the
  site draws with the vendored script.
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
- **Mermaid:** a text format for diagrams inside a fenced block; GitHub
  draws it, and MkDocs Material draws it with the mermaid script.
- **Module layers:** the module map diagram: the command modules above the
  shared modules, with import edges.
- **Vendored:** a third-party file copied into the repository at a pinned
  version, so the site loads it from itself.

## Open questions

- [x] How should the docs site draw mermaid? Material for MkDocs 9.8.2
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
  pictures. **Answer (owner, 2026-12-25):** (b): vendor one pinned
  `mermaid.min.js` (MIT) under `docs/assets/` with a SHA-256 test and a
  license note, no third-party request. Diagrams: only two tested ones (the
  state machine for both lanes from `state.allowed_moves`, and the module
  layers) plus a hand-written review Action flow, all in the two
  ARCHITECTURE.md files; no done-gate, build-steps or install-paths
  diagram and no new site page.
- [x] Should PROJECT_BRIEF section 6 keep its own full subcommand table, or
  link `docs/commands.md` (DOCS-SITE-MORE-AC05, already the full list,
  checked by a test)? Recommended: link it, keep only the planned Phase 2
  and 3 rows and the slash commands, so each fact has one source (AC04 is
  written this way). **Answer (owner, 2026-12-25):** yes; section 6 links
  `docs/commands.md` and keeps only the slash commands and the Phase 2 and
  3 rows.

## History

- 2026-12-25: Drafted from the v0.33 architecture and knowledge audit;
  every fact re-checked against the code on the v0.33 branch.
- 2026-12-25: Spec review applied: done gate adds `review_missing` and names
  `_blocker_guard`/`_stale_guard`; PROJECT_BRIEF section 6 links
  `commands.md`; new `### Spec states` heading; exact install-node rule;
  DOCS-GAPS-AC01 item 2 kept; KNOWLEDGE-FRESH shared files; AC03 wording;
  Glossary terms and a plain Purpose; option (c) effects; second open
  question.
- 2026-12-25: Owner answers applied: mermaid option (b) (vendored, pinned,
  hash-tested script; AC07 is now AC06); diagrams cut to two tested ones
  (module layers, state machine from `state.allowed_moves`) plus a
  hand-written review flow, all in the ARCHITECTURE.md files; done-gate,
  build-steps and install-paths diagrams dropped (AC05 and AC06 trimmed);
  PROJECT_BRIEF section 6 links `docs/commands.md`.
- 2026-12-25: Consistency review applied: built before KNOWLEDGE-FRESH
  (last in the batch); owns the ARCHITECTURE.md `DENYLIST` line (45 after
  SECURITY-HARDEN).
- 2026-12-25: Owner answer (build): the vendored script is mermaid 11.17.2
  from the official npm tarball
  (`https://registry.npmjs.org/mermaid/-/mermaid-11.17.2.tgz`), checked
  against the registry's `dist.integrity` (sha512); `mermaid.min.js`, its
  LICENSE and a source note (URL, version, SHA-256) under `docs/assets/`,
  the SHA-256 pinned in the test.
- 2026-12-25: Owner answers to the spec sync (verify): the 7 APPROVE-PR
  refusal codes in the Refusals section stay (AC03's rule requires them;
  the "today" counts were the audit's), the `adopt.py` row keeps its
  importers (review fix), and the hand-written review flow stays (as
  Constraints ask); the state diagram now has one note for the moves to
  `blocked` and `cancelled` (AC05). No AC changed.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-arch-docs.md.

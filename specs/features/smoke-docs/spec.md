---
id: SMOKE-DOCS
title: Smoke job checks its output, repo link check and two docs sections
status: active
owner: akmamun
app: cli
code: [.github/workflows/ci.yml, README.md, docs/guide.md, docs/research/review-product-research.md, CHANGELOG.md]
tests: [plugin/cli/tests/test_smoke_docs.py]
depends_on: [ACTION-IO, CI-HYGIENE]
last_reviewed: 2026-12-20
---

# Smoke job checks its output, repo link check and two docs sections

## Purpose

Four small items the owner chose in the 2026-12-20 proposals audit
(`docs/proposals/2026-12-06-project-review.md` C3 and D5,
`docs/proposals/2026-12-06-simpler-specone.md` item 9, and a README
section). The
review Action's CI smoke job only proves the Action ran; it should also
check what the Action reported. A broken relative link in the repo's
Markdown is not caught by any test today. The `.specone/state/` folder is
not explained anywhere a user reads. The README says why specone exists,
but not why a team would work spec-driven at all.

## Users and scenarios

- A maintainer merges a change that breaks the review Action's outputs:
  the smoke job fails instead of passing.
- A contributor renames or deletes a doc: the link test names every link
  that now points nowhere.
- A user finds `.specone/state/` in their project and wants to know what it
  is and whether to commit it.
- A developer comparing spec tools reads why spec-driven development helps
  with AI agents.

## Requirements

- When the review smoke job runs, the system shall check that the Action
  set its outputs, not only that it ran.
- When a tracked Markdown file has a relative link to a path that does not
  exist, the system shall fail a test that names the file and the link.
- When a user reads the guide's file list, the system shall explain the
  `.specone/state/` folder.
- When a reader opens the README, the system shall offer a short "Why
  spec-driven" section.

## Acceptance criteria

### SMOKE-DOCS-AC01: The smoke job checks the Action's outputs

- **Given** the `review-smoke` job in `.github/workflows/ci.yml`, which runs
  the Action with `mode: analyze` (that mode writes the analyze artifact
  `$RUNNER_TEMP/specone-review-artifact/artifact.json` and never a SARIF
  file)
- **When** a test reads the workflow file
- **Then** the step that runs `./review` has an `id`, and a later step of
  the same job reads `findings-count`, `blockers-count` and `sarif-file`
  from that step's outputs through `env:` (never inside the script text)
- **And** that later step exits non-zero, failing the job on both matrix
  systems, unless `findings-count` and `blockers-count` are whole numbers,
  `sarif-file` is empty, and the analyze artifact under `RUNNER_TEMP`
  exists and parses as a JSON object; an empty count counts as a failure
- **And** it uses only the shell and the runner's Python: no new action and
  no new package

### SMOKE-DOCS-AC02: Broken relative links in the repo's Markdown fail a test

- **Given** the Markdown files `git ls-files` lists, except the eval
  fixtures under `evals/seeds/` (their plans link to a `spec.md` that is
  left out on purpose)
- **When** the test reads every inline link or image `[text](target)` and
  every reference definition `[label]: target`, outside fenced code blocks
  (``` and ~~~) and inline code, dropping an optional `"title"` and
  skipping targets with a scheme (`https:`, `mailto:`), targets that start
  with `#` and empty targets
- **Then** it fails when the target path (the part before `#` or `?`,
  resolved from the file's folder) does not exist, naming each file and
  link
- **And** it fails, not passes, when `git ls-files` cannot run or lists no
  Markdown file
- **And** the repo passes it: the one broken reference link today
  (`docs/research/review-product-research.md` to `docs/cli-json.md`) is
  fixed

### SMOKE-DOCS-AC03: The guide explains `.specone/state/`

- **Given** `docs/guide.md`
- **When** a user reads its "The files" section
- **Then** the file list includes `.specone/state/`
- **And** the section says that the folder holds local working files
  (review diffs, handoff notes and lock files)
- **And** it says the folder is never committed, naming `.gitignore`
- **And** it says deleting the folder loses no proof, naming `state.json`

### SMOKE-DOCS-AC04: The README says why spec-driven

- **Given** `README.md`
- **When** a reader looks for why to work spec-driven
- **Then** a `## Why spec-driven` heading comes right before
  `## How specone fits with other spec tools`
- **And** its body is at most 8 bullet lines, one line each, that say: the
  agent guesses intent without a written target; the approved spec is the
  contract; each AC needs a test seen failing then passing, checked by the
  CLI, not the AI; reviews compare the code with the ACs; the spec stays in
  the repo to explain the code later
- **And** the `**Why:**` line near the top links to `#why-spec-driven`
- **And** the test checks the heading order, the bullet count and the link;
  the review judges the wording

## Constraints and non-goals

- No new dependency and no new GitHub Action.
- The link test checks that the target file or folder exists; it does not
  check `#anchor` headings or web links.
- No other README or guide content changes.
- The smoke job's existing trigger (`SPECONE_REVIEW_SMOKE`, pull requests
  only) and its `fail-on: never` input stay as they are.
- The link test runs on the source branch only; the README links on the
  `dist` branch keep their own rule (INSTALL-ANY-TOOL-AC04).
- Sources: proposals `2026-12-06-project-review.md` (C3, D5) and
  `2026-12-06-simpler-specone.md` (item 9); the README section was the
  owner's request on 2026-12-20.

## Glossary

- **Action**: the spec-aware review GitHub Action in `review/`.
- **SARIF**: the JSON format for code scanning results the Action writes.
- **`state.json`**: each spec's committed state and red/green proof.
- **Smoke job**: the CI job that runs the real review Action on a pull
  request (`review-smoke`).

## Open questions

## History

- 2026-12-20: Created (owner: "yes start with all four").
- 2026-12-20: Spec review applied (8 findings): AC01 states the SARIF
  default, the env outputs and what the test checks; AC02 link forms, git
  missing and the one broken link; AC03 and AC04 split into checkable
  lines; Glossary.
- 2026-12-20: Done (full lane); change note changes/2026-12-20-smoke-docs.md.
- 2026-12-20: fix: AC01 checks the analyze artifact, not a SARIF file: the
  smoke job's `mode: analyze` never writes SARIF (found in the first real
  CI run of PR #143; owner chose this fix).
- 2026-12-20: Done again after the AC01 fix (full lane); change note changes/2026-12-20-smoke-docs.md.
- 2026-12-25: Amended by REVIEW-SMOKE-MAC-AC01: SMOKE-DOCS-AC01: `review-smoke` runs on Linux only, so "failing the job on both matrix systems" now means the one Linux job. AC text unchanged.

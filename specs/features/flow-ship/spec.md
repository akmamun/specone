---
id: FLOW-SHIP
title: From approval to an open PR without extra steps
status: draft
owner: akmamun
app: cli
code: []
tests: []
depends_on: [OWNER-COMMANDS, SCHEDULED-AUDIT, CLI-FINDINGS, SKILL-SPEC]
last_reviewed: 2026-12-22
---

# From approval to an open PR without extra steps

## Purpose

After approval the user types the build command again, and after done they push and open the PR by hand. A project also has no ready CI check that its specs are tested, and fixed findings still show as errors in SARIF reports. This spec removes those steps and gaps; the user still decides every push.

## Requirements

- When the owner approves a spec in Claude Code, the system shall continue its build without a new command.
- When a spec reaches done, the system shall offer to push its branch and open the PR, and do it only on the user's yes.
- When the user asks for it, the system shall add a pull request check workflow that runs `specone validate --require-tests`.
- When a finding is fixed, the system shall not report it as an error in SARIF.

## Glossary

- **PR check workflow**: `.github/workflows/specone-check.yml`, written by `specone init --pr-check`; its first line is `# written by specone <version>`.
- **`pr.md`**: the PR text the done step writes; its first line is the PR title, the rest is the description.

## Acceptance criteria

### FLOW-SHIP-AC01: The build goes on after approval

- **Given** `/specone:approve <ID>` in Claude Code
- **When** the approval succeeds and the next step is `/specone:spec <ID>`
- **Then** the approve skill loads the spec skill and continues the build of `<ID>` in the same reply; on a refusal, or when the next step is anything else, it ends with the `Next:` line as before

### FLOW-SHIP-AC02: Push and PR on the user's yes

- **Given** a spec that reached `done` in this run of the spec or fix skill
- **When** the run finishes
- **Then** it asks "Push `<branch>` and open a PR with pr.md? Suggested: yes"; on yes it runs `git push -u origin <branch>` and `gh pr create --base <main branch> --title "<first line of pr.md>" --body-file <a file with the rest>` and shows the PR link; on no, or without `gh`, it shows those commands for the user and runs nothing
- **And** no skill pushes or opens a PR without that yes in the same run

### FLOW-SHIP-AC03: An optional pull request check

- **Given** `specone init --pr-check`
- **When** it runs
- **Then** it writes the PR check workflow (`pull_request` and `workflow_dispatch` only; `permissions` `contents: read` only; every `uses:` pinned to a full commit SHA; `persist-credentials: false`; specone installed from the `v<version>` tag as in SCHEDULED-AUDIT-AC02; no `${{ }}` inside a `run:` script; a step that runs `specone validate --require-tests` and fails the job when it fails), with the same exists and outdated warnings as SCHEDULED-AUDIT-AC01 (`pr_check_exists`, `pr_check_outdated`) and `--dry-run`; `--no-pr-check` writes `[ci] pr_check = false`
- **And** the init skill asks "Add a pull request check that runs specone validate in GitHub Actions? Suggested: yes" in the same batch as the weekly check question, under the same conditions (with its own config key and file), and it is listed in init's `commit` command when written

### FLOW-SHIP-AC04: Fixed findings are not errors in SARIF

- **Given** a finding with status `fixed` in `review.sarif`, or a code finding in the `specone audit --sarif` input whose `fix` starts with `Fixed by `
- **When** the SARIF file is written
- **Then** its result has `kind` `pass`, `level` `none` and `properties.status` `fixed`; open, waived and accepted findings are written as before

## Constraints and non-goals

- No new dependency; `gh` is optional.
- The owner still runs every owner command; pushing still needs the user's yes.
- Non-goal: merging the PR.

## History

- 2026-12-22: Created from the v0.31 flow audit (owner: all flow changes in v0.31).

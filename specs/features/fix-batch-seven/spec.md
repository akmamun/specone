---
id: FIX-BATCH-SEVEN
title: Fix the setup commit line, review sync and Codex check from the v0.34 review
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/init.py, docs/install.md, plugin/skills/review/SKILL.md, plugin/cli/src/specone/templates/skills/specone-review/SKILL.md, scripts/codex_continuation.py, CHANGELOG.md, docs/cli-json.md, plugin/cli/src/specone/templates/skill-releases.json]
tests: [plugin/cli/tests/test_fix_batch_seven.py]
depends_on: [FLOW-TRIM, E2E-FIXES, DIST-SIZE, EARLY-SYNC, CODEX-AGENTS]
last_reviewed: 2026-12-30
---

# Fix the setup commit line, review sync and Codex check from the v0.34 review

## Purpose

A review of v0.34.0 found four bugs, and each was reproduced. Setup ends with
a `git add` line that names only the files its last step wrote, so a team can
commit a setup without the pull request rules, the weekly check, the Codex
roles or the Codex guard. The team guide has the same gap for Codex. The review
step can jump past the early spec sync when it reuses an old review. And the
owner's live Codex check can pass a run that asked for a needless "go on?" or
never recorded a spec sync.

## Users and scenarios

- A person sets specone up with Codex and says yes to both GitHub workflows.
  The one `git add` line at the end names every setup file.
- A team follows the submodule guide with `--tools codex,cursor`. A teammate's
  clone has the Codex roles and the guard.
- A review is reused, but no clean spec sync is recorded yet. The sync still
  runs right away, not only at verify.
- The owner runs the live Codex check. A run that stops to ask "Do you want me
  to continue?" fails.

## Requirements

- When `specone init` prints its `git add` line, the system shall name every
  setup file it wrote in this run or an earlier one that git still lists as new
  or changed.
- If a file is not specone's or is an older workflow, then the system shall not
  add it to that line, whether or not init warned about it.
- When a person follows the team submodule guide, the system shall give a
  `git add` line that covers what `init --tools codex,cursor` writes.
- When a review is reused or has nothing to review, the system shall still
  follow the spec sync step before the review goes on.
- If a Codex live run asks for a routine confirmation or has no clean spec sync
  for the verified code, then the system shall fail that live check.

## Acceptance criteria

### FIX-BATCH-SEVEN-AC01: The commit line names every setup file not committed yet

- **Given** a git project where `specone init` ran one or more times, for
  example `init --tools codex`, then `init --audit-schedule`, then
  `init --pr-check`, with nothing committed in between
- **When** the last `init` prints its `git add` line and its `--json` `commit`
- **Then** the line also names each setup file an earlier run wrote, whether or
  not this run plans that file, when `git status` lists it as new or changed:
  `CLAUDE.md`, `.claude/settings.json`, `.gitattributes`, the two GitHub
  workflows (also without their flag), the tools' guard hook files and the
  Codex roles; the line runs without an error and leaves none of init's files
  out, except a file git ignores or a launcher that init says to keep out of git
- **And** this rule adds no file that is not specone's and no workflow from an
  older specone version, also when this run gives no warning about it (for
  example a team's own `specone-check.yml` on a plain `init`), no skill or
  Codex role that someone edited after init wrote it (init warns about it when
  it sets up that tool), no file git ignores and no file git lists as
  unchanged; `.specone` and `AGENTS.md` are named as before

### FIX-BATCH-SEVEN-AC02: The team guide commits the Codex files

- **Given** the "Team: git submodule" section of `docs/install.md`, and a git
  project with no `.claude/` folder and no earlier specone setup
- **When** a person runs its lines in order, with
  `init --tools codex,cursor`
- **Then** its `git add` line stages every file init wrote, including
  `.codex/hooks.json` and the seven `.codex/agents/specone-*.toml` files
- **And** the section says to use the line `init` prints when it names more
  files

### FIX-BATCH-SEVEN-AC03: The review step never jumps past the spec sync

- **Given** the review step, and `specone findings scope` gives `reuse` true, or
  an empty `changed_files` with no `last_review`
- **When** the step follows that line of its instructions
- **Then** the line itself says to follow **Spec sync** first and only then to
  go to step 4 (reuse) or step 5 (nothing to review); the plugin skill and its
  copy for other tools say the same
- **And** only `sync_reuse` true skips the sync agent, as today

### FIX-BATCH-SEVEN-AC04: The Codex live check fails a needless question and a missing sync

- **Given** a run of the owner's Codex continuation check that is complete in
  every other way
- **When** the check scores it
- **Then** a full or quick run fails when an agent message is one of the
  phrases it fails today, or "Do you want me to continue?", "Would you like me
  to proceed?" or "Please confirm before I continue."; "I will continue with
  the tests." and "No confirmation is needed to continue." do not fail it
- **And** the stale control does not fail for asking the owner to confirm or
  approve the changed spec before it continues
- **And** a full or quick run fails when `state.json` has no `last_sync`, when
  git cannot compare its commit, or when `counter.py` or `test_counter.py`
  differs between that commit and the commit of the accepted verify run

## Constraints and non-goals

- No new command, flag, question or dependency.
- `init` still commits nothing itself.
- The Codex check stays an owner-only live run; offline tests prove only its
  scoring, never a live pass.
- The verify step's own spec sync does not change.
- Tests of SCHEDULED-AUDIT-AC01, FLOW-SHIP-AC03, STATE-MERGE-AC04 and
  CLI-INIT-AC03 expect an uncommitted setup file to be left out on a later run. AC01 changes that
  expectation; the text of those ACs stays the same.

## Open questions

## History

- 2026-12-30: Created from the external v0.34.0 review; findings 1 to 4 reproduced on v0.34.0. Finding 5 was already fixed.
- 2026-12-30: FIX-BATCH-SEVEN-AC01 amended: AC01: an edited skill or Codex role is left out of the commit line (owner's choice)
- 2026-12-30: Done (full lane); change note changes/2026-12-30-fix-batch-seven.md.

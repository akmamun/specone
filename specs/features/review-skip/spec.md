---
id: REVIEW-SKIP
title: Skip a re-review when nothing of the spec changed
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/findings.py, plugin/cli/src/specone/workflow.py, docs/cli-json.md, specs/features/review-reuse/spec.md]
test: make -C ../.. test-spec SPEC=REVIEW-SKIP
tests: [plugin/cli/tests/]
depends_on: [REVIEW-REUSE, REVIEW-SCOPE, EARLY-SYNC, CLI-FINDINGS, CLI-WORKFLOW, DONE-LEAN, PROOF-INPUTS, HARDENING]
last_reviewed: 2026-12-26
---

# Skip a re-review when nothing of the spec changed

## Purpose

A spec's last review can be reused when later changes do not touch the spec's files (REVIEW-REUSE). Today that only works for a spec that lists `code` or `tests` files. A spec with empty lists is reviewed again after any change anywhere, so in the v0.32 batch every merge of other work started new reviewer and spec sync agents for specs whose own work had not changed. This spec uses REVIEW-SCOPE's kept-file rule for reuse: when no changed file since the last review is one of the spec's kept files, `findings scope` returns `reuse: true` and no reviewer runs. The review models and lenses stay the same (owner decision: CLI reuse only). Expected outcome: a re-review with no change to the spec's files starts no agent. Measure: agent runs per no-change re-review in the next batch (reviewers plus spec sync), counted from the review steps; target 0.

## Users and scenarios

- After other specs' work is merged, spec B (with empty `code` and `tests`) is re-reviewed: none of B's files changed, so the review is reused and no agent starts.
- A later commit of B, or a file that names one of B's AC IDs, changes: B is reviewed again, as today.
- B moves to `done` after such a reuse: the done guard accepts it by the same rule.

## Requirements

- When no changed file since the last review is a kept file of the spec, and no REVIEW-REUSE-AC02 condition other than the empty lists holds, the system shall report `reuse: true`.
- When the done guard or the spec sync checks a reused review, the system shall use the same rule as `findings scope`.

## Acceptance criteria

### REVIEW-SKIP-AC01: Reuse when no kept file changed

- **Given** spec B with an end review at commit C, B's ACs unchanged (`same_review_spec`), and files changed since C (committed or not)
- **When** `specone findings scope B --json` runs (no `--task`, `--full` or `--base`)
- **Then** `reuse` is true when none of those files is a kept file of B by REVIEW-SCOPE-AC02 (with C as the base; uncommitted files as AC02 says), also when B's `code` and `tests` are empty
- **And** `reuse` stays false in every other case of REVIEW-REUSE-AC02 (config changed, a secret file changed or renamed, ACs or entries changed, a bad entry, no last review, a failed `git diff` from C, `--task`, `--full` or `--base`)
- **And** the files REVIEW-REUSE-AC01 exempts (B's `review.sarif`, B's `spec.md` while `same_review_spec` holds, B's `pr.md` and `changes/*.md`) never block reuse, though they are in B's folder
- **And** a kept-file check whose git call fails gives `reuse` false
- **And** the text is REVIEW-REUSE-AC01's: "no change to this spec's files since the last review; reuse its result", or "nothing changed since the last review; reuse its result" when no file changed

### REVIEW-SKIP-AC02: Uncommitted work outside the spec's lists

- **Given** the setup of AC01 and an uncommitted or untracked file
- **When** `findings scope B --json` runs
- **Then** for a spec with `code` or `tests` entries, that file blocks reuse only when another REVIEW-SCOPE-AC02 rule keeps it (under the entries, in B's folder, naming B's AC IDs, named by an open finding, the config), so unrelated uncommitted work blocks no reuse, as today
- **And** for a spec with no entries, any uncommitted or untracked feature file blocks reuse (its owner cannot be told)

### REVIEW-SKIP-AC03: The done guard and the spec sync use the same rule

- **Given** spec B whose `findings scope` gives `reuse` true by AC01
- **When** B moves to `done`, or `findings scope B --full --json` checks `sync_reuse` (EARLY-SYNC-AC01)
- **Then** the done guard raises no `done_review_missing` for those changes, checking each end-review lens's commit to HEAD with the AC01 rule (REVIEW-REUSE-AC03), and the move is still refused while feature files have uncommitted changes (CLI-WORKFLOW-AC03)
- **And** `sync_reuse` is true by the same rule from `last_sync`'s commit, with the same AC hash, so a clean spec sync is reused and no sync agent starts
- **And** `findings scope`, the done guard and the spec sync call one shared function, so they never disagree

### REVIEW-SKIP-AC04: Entries that only grew keep the review

- **Given** spec B with an end review at commit C, B's ACs and `test` unchanged, and B's `code` or `tests` entries at HEAD that keep every entry they had at C and add one or more (as `specone map --fill` does at done)
- **When** `findings scope B --json`, the done guard or the spec sync checks whether B's last review still counts
- **Then** the added entries alone do not block reuse: the rule of AC01 runs with B's entries at HEAD, so a file under an added entry that changed since C is a kept file and blocks reuse
- **And** a removed, renamed or rewritten entry, a bad entry (absolute or with `..`), or a changed `test` field still blocks reuse, as in REVIEW-REUSE-AC02
- **And** the answer depends only on git, `spec.md` and `review.sarif`: no agent's claim is read, and the same tree gives the same answer

## Constraints and non-goals

- Proofs stay at least as strong. Reuse now also needs that no changed file names B's AC IDs or was changed by B's commits, which is stricter than today for specs with entries. For specs with no entries it allows reuse when only other specs' commits changed files that B never touched and that never name B; those changes are reviewed by their own specs, and DRIFT-CHECK lists B's ACs to that review when a changed file names them. Commits with no spec scope, merge conflict fixes and the config still block reuse.
- Known gap, as accepted in REVIEW-REUSE: code B depends on but never touched or named does not force B's review again. Verify's full `check` and the mid-batch and final reviews of the whole diff cover it.
- Amends REVIEW-REUSE-AC01 (reuse also needs no changed file that names B's AC IDs or was changed by B's commits), REVIEW-REUSE-AC02 (its clause "when B lists no `code` and no `tests`, `reuse` is true only when no file changed") and REVIEW-REUSE-AC03 (the done guard uses the new rule), and EARLY-SYNC-AC01 (`sync_reuse` uses the new rule). AC04 also amends REVIEW-REUSE-AC02 and this spec's AC01 ("entries changed" no longer blocks reuse when the entries only grew); REVIEW-REUSE gets an `Amended by REVIEW-SKIP-AC04` History line. Each gets a History line; the amend applies only through `specone amend` after approval (D0034).
- Owner decision: CLI reuse only. No cheaper model, no fewer lenses, no change to the review skill.
- Similar tools: Bazel and pytest caches skip tests whose inputs did not change; GitHub required checks skip by path filter. specone reuses a review the same way, with inputs taken from paths, commit scopes and AC citations.
- AC04 follows the common carry-forward rule of code review tools (Gerrit copies an approval to a new patch set that changes no reviewed content; GitHub dismisses an approval only on a change in the reviewed files): a list that only grew changes no reviewed file. It never trusts an agent's word, because AI agents write both the entries and the code: the CLI checks the entries against git itself.
- Not a duplicate of FILL-KEEPS-APPROVAL: that spec keeps the owner's approval valid by never adding `tests` entries to an approved spec; AC04 keeps the last review valid when `map --fill` adds `code` or `tests` entries (the `tests` list is in the AC hash, so a list that only grew is checked against the hash taken with the list at C).
- No new state field; the rule only reads git, `spec.md` and `review.sarif`, so the same tree gives the same answer.
- No new dependency.
- Tests: 1-2 per Then/And clause; no repeated cases; no layout checks.

## Glossary

- **Reuse**: `findings scope` reports `reuse: true`; the review step starts no reviewer and records nothing (SKILL-REVIEW step 1).
- **Kept file**: a changed file REVIEW-SCOPE-AC02 keeps in a spec's review diff.
- **No-change re-review**: a review round where none of the spec's kept files changed since its last review.

## Open questions

## History

- 2026-12-23: Created (owner: all 8 improvements in v0.32).
- 2026-12-24: Done (full lane); change note changes/2026-12-24-review-skip.md.
- 2026-12-26: Reopened as a fix: `map --fill` at done adds `code:`/`tests:` entries, which made the last review stale although no reviewed file changed (SKILL-INIT, v0.33 close). New REVIEW-SKIP-AC04.
- 2026-12-26: Done (quick lane); change note changes/2026-12-26-review-skip.md.

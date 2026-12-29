---
id: SHARED-TREE
title: Specs closed in one worktree do not mark each other dirty
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/context.py, plugin/cli/src/specone/map.py, plugin/cli/src/specone/workflow.py]
tests: []
depends_on: [CLI-WORKFLOW, CLI-MAP, DONE-SHARED-FILES, VERIFY-ONCE]
last_reviewed: 2026-12-27
---

# Specs closed in one worktree do not mark each other dirty

## Purpose

At the end of a batch, several specs are closed in one worktree, one after the other. Each done step writes record files in its own spec folder: `review.sarif`, `pr.md`, a change note, History lines. Until they are committed, they are uncommitted feature files. specone counts any uncommitted feature file outside the spec's own folder as "dirty". So spec B's review is recorded as dirty because spec A's `review.sarif` is not committed yet. Then B's done guard refuses, and B's verify cannot reuse A's passing run (VERIFY-ONCE). The same files also leak into `map --fill`: it adds another spec's `spec.md` or `review.sarif` to the spec's `code` list. This spec leaves other specs' record files out of the dirty check, and leaves every path under the specs folder out of `map --fill`. Code and test files still count, and the strict "at HEAD" proof rule does not change.

## Expected outcome

| Measure | Before | After |
|---|---|---|
| Reviews marked dirty only by another spec's uncommitted record files | each spec closed after the first | 0 |
| `code` entries that `map --fill` adds under the specs folder | 2 in one v0.33 spec | 0 |
| Done moves allowed while a code or test file is uncommitted | 0 | 0 |

How measured: CLI tests for AC01 to AC03; in the next batch, count `dirty_lenses` caused only by spec record files, and `code` entries under `specs/` after `map --fill`.

## Users and scenarios

- The agent closes A, then B, in one worktree. A's `review.sarif` and `pr.md` are written but not committed yet. B's end review is recorded clean, B's verify reuses A's passing run at HEAD, and B's done guard does not refuse for those files.
- B's own code file is uncommitted: B's review is dirty and done is refused, as today.
- The agent adds an `Amended by B` History line to spec A in one of B's commits. `map --fill B` does not add A's `spec.md` to B's `code` list.

## Requirements

- When the system lists a spec's uncommitted feature files, the system shall leave out other specs' record files.
- When `map --fill` adds a spec's changed files, the system shall leave out every path under the specs folder.

## Acceptance criteria

### SHARED-TREE-AC01: Other specs' record files are not dirty

- **Given** spec B and, uncommitted or untracked in the same worktree, only some of these files of another spec A: `<specs_dir>/<a>/review.sarif`, `<specs_dir>/<a>/pr.md`, `<specs_dir>/<a>/changes/<name>.md`, and `<specs_dir>/<a>/spec.md` whose AC and test-field hashes (HARDENING-AC03) equal those of its HEAD version
- **When** the dirty list of B is computed: for `specone findings add` (`dirty_lenses`), for a `specone testrun` record (`dirty`), for the done guard (`done_uncommitted`) and for `--skip-proven` (VERIFY-ONCE-AC02)
- **Then** none of those files is in the list, so the review lens is not dirty, the run has `dirty` false, done raises no `done_uncommitted`, and reuse is not refused for them
- **And** a test covers each of the four uses with A's uncommitted `review.sarif`

### SHARED-TREE-AC02: Every other uncommitted file still counts

- **Given** the setup of AC01, but one more uncommitted file is one of: a code or test file; a docs file; A's `design.md`; A's `spec.md` whose AC or test-field hash differs from HEAD, or that HEAD does not hold; a nested or non-`.md` file under `changes/`; `.specone/config.toml`; A's `spec.md` whose working copy cannot be read or parsed, so its hashes are unknown; or any path that one of B's own `code` or `tests` entries matches
- **When** the dirty list of B is computed
- **Then** that file is in the list, and each use of AC01 behaves as today (dirty lens, `dirty` true, `done_uncommitted`, no reuse)
- **And** an unknown git state stays dirty (`DIRTY_UNKNOWN`, `DIRTY_OTHER_TREE`), as today

### SHARED-TREE-AC03: `map --fill` leaves out the specs folder

- **Given** spec B on its spec branch, or on the checked-out build branch (CLI-MAP-AC05, AC06, AC07), with own commits or uncommitted changes that touch files under `specs_dir`: another spec's `spec.md`, `review.sarif`, `pr.md` or change note
- **When** `specone map --fill B --json` runs
- **Then** no path under `specs_dir` is added to B's `code` or `tests`, from commits or from uncommitted changes; other files are added as today
- **And** entries already in the front matter are kept, as today

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by SHARED-TREE` History line written now, with no AC rewrite (CLAUDE.md rule 13, D0034):
  - CLI-WORKFLOW-AC03: "a verify run or end review counts only when it was recorded with no uncommitted changes to feature files (CLI-WORKFLOW-AC08), and the move to `done` is refused while feature files have uncommitted changes". Other specs' record files (AC01) are no longer such changes. Also its Glossary "Dirty": "feature files (CLI-WORKFLOW-AC08) had uncommitted changes" now leaves out those files.
  - CLI-MAP-AC05: "`.specone/**`, the spec's own folder and secret files (CLI-PROJECT-AC03) are left out". The whole `specs_dir` is left out (AC03).
  - CLI-MAP-AC06: "when the branch is checked out, uncommitted changes to tracked files count too, as in AC05". They pass the same leave-out, so files under `specs_dir` are not added (AC03). CLI-MAP-AC07 ("it fills from the checked-out branch, as AC05 and AC06 describe") inherits the leave-out with no amendment.
  - VERIFY-ONCE-AC02: "B has uncommitted feature files". Other specs' record files no longer count as such (AC01).
  - DONE-SHARED-FILES' Constraint: "`not_proof_file`, `not_feature_file`, the dirty list, `findings scope` and the quick-lane count are unchanged". The dirty list now leaves out the same record files (AC01).
  - DONE-SHARED-FILES' Constraint: "`dirty_feature_files` and the `done_uncommitted` refusal do not change: uncommitted shared files still block `done` as today. A verify run recorded while a shared file is uncommitted still has `dirty` true and does not count (CLI-WORKFLOW-AC03)." Other specs' record files (AC01) no longer block done or make a run dirty; every other shared file stays as stated.
- Checked for conflicts: D0051 (proof integrity, item A2: count only clean runs; done refuses while feature files are uncommitted) still holds for code, tests, docs and config. DONE-SHARED-FILES-AC01 already treats these record files as shared files for the verify run at HEAD; AC01 uses the same set (`_shared_file`), for uncommitted files compared with HEAD. VERIFY-ONCE-AC01 and AC02 keep the strict rule that the reused run's commit is HEAD (owner decision 2026-12-27: keep "at HEAD"; only the dirty part changes).
- `state.json` and `metrics.json` of any spec are already not feature files (CLI-WORKFLOW-AC08); nothing changes for them.
- The spec's own folder stays left out of the dirty list, as today.
- An uncommitted delete of one of A's record files, a rename whose old and new paths are both record files, and an index-hidden record file that differs from HEAD are also left out. A rename with any other old or new path counts (AC02).
- A new, uncommitted spec folder (its `spec.md` is not at HEAD) still makes B dirty (AC02): a new draft is not a record file.
- Paths match by exact, case-sensitive text, one folder below `specs_dir`, as DONE-SHARED-FILES-AC03 says.
- A `specs_dir` of `.` (the project root) is out of scope for AC03: then only the own folder is left out, as today.
- Task for the build (data fix, no AC): remove the two stray `code` entries `specs/features/clear-questions/spec.md` and `specs/features/codex-agents/review.sarif` from `specs/features/questions-once/spec.md`, which an old `map --fill` added.
- No new command, flag or dependency; no JSON shape changes.
- Tests: 1-2 per Then/And clause; no repeated cases.

## Glossary

- **Record files**: another spec's `review.sarif`, `pr.md`, `changes/<name>.md` (one level, `.md` only), and its `spec.md` when its AC and test-field hashes (HARDENING-AC03) equal those at HEAD; the same set as DONE-SHARED-FILES' shared batch files minus `state.json` and `metrics.json`.
- **`specs_dir`**: the folder with one sub-folder per spec (`specs/features` by default).
- **Index-hidden file**: a tracked file flagged skip-worktree or assume-unchanged whose content differs from HEAD.
- **HEAD**: the current commit.
- **Dirty list**: the uncommitted, untracked and index-hidden feature files that make a review or run dirty (CLI-WORKFLOW Glossary "Dirty").

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-27: Created (owner: v0.34 fixes; closing several v0.33 specs in one worktree marked reviews dirty and blocked verify reuse).
- 2026-12-27: Done (full lane); change note changes/2026-12-27-shared-tree.md.
- 2026-12-29: Constraints, for AC01 with `specs_dir` `.` (review F9): a folder is another spec's folder only when HEAD holds its `spec.md`, because any root folder may hold a `changes/` or `pr.md` of its own; without it the file still counts as dirty (fail closed). The done guard's shared files (DONE-SHARED-FILES-AC01) compare two commits and do not ask this. No code or AC text changed.

# Design: Specs closed in one worktree do not mark each other dirty (SHARED-TREE)

## Host plan

None.

## Approach

`dirty_feature_files` (workflow.py) is the one dirty list behind all four
uses: `findings add` (`dirty_lenses`), `testrun` (`dirty`), the done guard
(`done_uncommitted`) and `--skip-proven`. After it drops the spec's own
folder, it now also drops another spec's record files: `review.sarif`,
`pr.md`, `changes/<name>.md` (one level), and `spec.md` whose working-copy AC
and test-field hashes equal those at HEAD. A path one of the spec's own
`code` or `tests` entries matches is kept. `_status_paths` (context.py) also
lists the old path of a rename, so a rename from a code file to a record path
still counts. The unknown-state sentinels pass through unchanged.
`map --fill`'s `_left_out` (map.py) drops every path under `specs_dir`
unless `specs_dir` is the project root.

Rejected: a filter inside `uncommitted_files`, which FINDINGS-CLOSE also
uses for its feature-state hash; that hash must still see every change.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/workflow.py | Drop other specs' record files from the dirty list | AC01 AC02 |
| plugin/cli/src/specone/context.py | List a rename's old path too | AC02 |
| plugin/cli/src/specone/map.py | Leave out `specs_dir` in `--fill` | AC03 |
| specs/features/questions-once/spec.md | Remove two stray `code` entries (data fix) | none |
| specs/features/cli-workflow/spec.md, cli-map/spec.md, verify-once/spec.md, done-shared-files/spec.md | `Amended by SHARED-TREE` History lines | AC01 AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib, git porcelain `status -z` | 3.11+, git 2.x | stack.md; `context.py` `_status_paths` |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for the dirty list, its four uses and `map --fill` (covers: SHARED-TREE-AC01, SHARED-TREE-AC02, SHARED-TREE-AC03)
- [x] 1.2 Drop other specs' record files from the dirty list; keep own entries, renames and unknown states (covers: SHARED-TREE-AC01, SHARED-TREE-AC02; reuse: `_shared_file` (plugin/cli/src/specone/workflow.py:700))
- [x] 1.3 Leave out `specs_dir` in `map --fill` (covers: SHARED-TREE-AC03; reuse: `_left_out` (plugin/cli/src/specone/map.py:232))
- [x] 1.4 Remove the stray `code` entries of QUESTIONS-ONCE (covers: none, data fix; new pattern: a one-time front matter edit, no code)

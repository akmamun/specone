# Change note: Specs closed in one worktree do not mark each other dirty (SHARED-TREE)

- Type: feature
- Date: 2026-12-27
- Spec: `specs/features/shared-tree/spec.md`
- Commit range: a156a05a..HEAD
- Review: 10 findings; by severity: blocker 0, major 4, minor 4, nit 2; by lens: security 3, spec-compliance 7; open 2, fixed 8, waived 0.

## What changed

- Another spec's uncommitted record files (`review.sarif`, `pr.md`, one-level `changes/*.md`, and `spec.md` with unchanged AC and test-field hashes) no longer make a spec dirty: `findings add` lenses, `testrun` runs, the done guard and `verify --skip-proven` all ignore them.
- Every other uncommitted file still counts: code, tests, docs, `design.md`, a changed or new `spec.md`, nested or non-`.md` change files, the config, a path the spec's own `code` or `tests` entries match, and the old path of a rename (staged or in the work tree).
- `specone map --fill` never adds a path under the specs folder.
- The `git status` parser now skips a rename's old path in either status column, so a work-tree rename no longer hides the next entry.
- Data fix: two stray `code` entries removed from QUESTIONS-ONCE.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SHARED-TREE-AC01 | new | plugin/cli/tests/test_shared_tree.py |
| SHARED-TREE-AC02 | new | plugin/cli/tests/test_shared_tree.py |
| SHARED-TREE-AC03 | new | plugin/cli/tests/test_shared_tree.py |

## Decisions made during the work

- Amends CLI-WORKFLOW-AC03, CLI-MAP-AC05 and AC06, VERIFY-ONCE-AC02 and two DONE-SHARED-FILES Constraints by `Amended by SHARED-TREE` History lines; no AC text changed.
- Review F8 (security): with `specs_dir = "."`, a top-level folder counts as a spec folder for the dirty list only when HEAD holds its `spec.md`. Review F9 (minor, open) notes the spec does not describe this; it is kept because it only makes more files dirty.
- Review F5 (nit, open): `_left_out` keeps its `specs_dir` parameter.

## Follow-ups

- Owner: decide on the open minor F9 (keep the `specs_dir = "."` HEAD rule, or describe it in the spec).

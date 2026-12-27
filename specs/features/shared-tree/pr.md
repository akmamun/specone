feat(SHARED-TREE): Specs closed in one worktree do not mark each other dirty

## What changed

- Another spec's uncommitted record files (`review.sarif`, `pr.md`, one-level `changes/*.md`, and `spec.md` with unchanged AC and test-field hashes) no longer make a spec dirty: `findings add` lenses, `testrun` runs, the done guard and `verify --skip-proven` all ignore them.
- Every other uncommitted file still counts: code, tests, docs, `design.md`, a changed or new `spec.md`, nested or non-`.md` change files, the config, a path the spec's own `code` or `tests` entries match, and the old path of a rename (staged or in the work tree).
- `specone map --fill` never adds a path under the specs folder.
- The `git status` parser now skips a rename's old path in either status column, so a work-tree rename no longer hides the next entry.
- Data fix: two stray `code` entries removed from QUESTIONS-ONCE.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SHARED-TREE-AC01 | Other specs' record files are not dirty | plugin/cli/tests/test_shared_tree.py |
| SHARED-TREE-AC02 | Every other uncommitted file still counts | plugin/cli/tests/test_shared_tree.py |
| SHARED-TREE-AC03 | `map --fill` leaves out the specs folder | plugin/cli/tests/test_shared_tree.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SHARED-TREE` | 2 | 2026-12-27T13:35:02Z |
| green | `make -C ../.. test-spec SPEC=SHARED-TREE` | 0 | 2026-12-27T13:37:46Z |
| red (review F3 F7 F8) | `make -C ../.. test-spec SPEC=SHARED-TREE` | 2 | 2026-12-27T13:42:09Z |
| green | `make -C ../.. test-spec SPEC=SHARED-TREE` | 0 | 2026-12-27T13:44:26Z |
| red (review F10) | `make -C ../.. test-spec SPEC=SHARED-TREE` | 2 | 2026-12-27T13:46:55Z |
| green | `make -C ../.. test-spec SPEC=SHARED-TREE` | 0 | 2026-12-27T13:48:02Z |
| green (verify fix, no behavior change) | `make -C ../.. test` | 0 | 2026-12-27T13:50:09Z |

## Review

Review: 10 findings; by severity: blocker 0, major 4, minor 4, nit 2; by lens: security 3, spec-compliance 7; open 2, fixed 8, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-shared-tree.md](changes/2026-12-27-shared-tree.md)

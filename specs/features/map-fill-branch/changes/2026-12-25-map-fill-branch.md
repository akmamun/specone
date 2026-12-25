# Change note: map --fill uses a spec branch only when it is based on the current base branch (MAP-FILL-BRANCH)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/map-fill-branch/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

CLI-MAP (fix, CLI-MAP-AC06, AC07) amended MAP-FILL-BRANCH-AC01, MAP-FILL-BRANCH-AC03 and MAP-FILL-BRANCH-AC04: `specone map --fill <ID>` uses the checked-out build branch first when it has a commit for the spec, or when no spec branch exists, and adds only the spec's own changes. An old spec branch is still refused from any other branch that has no commit for the spec, and with none of `feat/`, `fix/`, `specone/<id>` it fills from the checked-out branch; on `main`, `master` or a detached HEAD it still exits 1 with "no branch feat/<id>".

The code for the amended text was built, tested and reviewed under CLI-MAP; this note closes MAP-FILL-BRANCH again on that work, with a spec sync of this spec at the current ACs and one verify run of `make -C ../.. check`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| MAP-FILL-BRANCH-AC01 | changed | plugin/cli/tests/test_map.py, plugin/cli/tests/test_map_fill_branch.py, plugin/cli/tests/test_metrics_since.py |
| MAP-FILL-BRANCH-AC02 | unchanged | plugin/cli/tests/test_map_fill_branch.py |
| MAP-FILL-BRANCH-AC03 | changed | plugin/cli/tests/test_map_fill_branch.py |
| MAP-FILL-BRANCH-AC04 | changed | plugin/cli/tests/test_map_fill_branch.py |

## Decisions made during the work

- The ACs changed through `specone amend --source CLI-MAP`; the owner (akmamun) re-approved them on 2026-12-25.
- Waivers: none. Forced moves: none.

## Follow-ups

- None.

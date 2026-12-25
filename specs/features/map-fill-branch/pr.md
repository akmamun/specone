feat(MAP-FILL-BRANCH): map --fill uses a spec branch only when it is based on the current base branch

## What changed

CLI-MAP (fix, CLI-MAP-AC06, AC07) amended MAP-FILL-BRANCH-AC01, MAP-FILL-BRANCH-AC03 and MAP-FILL-BRANCH-AC04: `specone map --fill <ID>` uses the checked-out build branch first when it has a commit for the spec, or when no spec branch exists, and adds only the spec's own changes. An old spec branch is still refused from any other branch that has no commit for the spec, and with none of `feat/`, `fix/`, `specone/<id>` it fills from the checked-out branch; on `main`, `master` or a detached HEAD it still exits 1 with "no branch feat/<id>". The code was built, tested and reviewed under CLI-MAP. Review fixes in this close: `map --fill` and `findings scope` share one commit-listing helper (`branch.commit_files`); a changed path with a control character or a Unicode line break is added as its safe parent folder instead of adding lines to `spec.md` (CLI-MAP-AC05); new AC04 tests; the Users and Requirements sections name the CLI-MAP-AC07 exception.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| MAP-FILL-BRANCH-AC01 | An old branch adds nothing | `plugin/cli/tests/test_map.py`, `plugin/cli/tests/test_map_fill_branch.py`, `plugin/cli/tests/test_metrics_since.py` |
| MAP-FILL-BRANCH-AC02 | Which base the check uses | `plugin/cli/tests/test_map_fill_branch.py` |
| MAP-FILL-BRANCH-AC03 | A fresh branch fills as before | `plugin/cli/tests/test_map_fill_branch.py` |
| MAP-FILL-BRANCH-AC04 | The first usable branch is taken | `plugin/cli/tests/test_map_fill_branch.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=MAP-FILL-BRANCH` | 2 | 2026-12-25T11:04:03Z |
| green | `make -C ../.. test-spec SPEC=MAP-FILL-BRANCH` | 0 | 2026-12-25T11:04:36Z |

## Review

Review: 6 findings; by severity: blocker 0, major 1, minor 5, nit 0; by lens: security 2, spec-compliance 4; open 0, fixed 6, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-map-fill-branch.md](changes/2026-12-25-map-fill-branch.md)

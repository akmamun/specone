fix(CLI-MAP): map --fill adds only the spec's own changes and fills from the build branch

## What changed

`specone map --fill <ID>` adds only the files the spec's own commits changed (scoped `(<id>)`, else first-parent non-merge commits), so files that merges or other specs' commits brought in stay out (CLI-MAP-AC06). On a build or integration branch it fills from the checked-out branch when that branch has a commit for the spec or no spec branch exists (CLI-MAP-AC07). The scope regex is shared in `branch.scope_re`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLI-MAP-AC01 | Files mapped to specs by their globs | plugin/cli/tests/test_map.py |
| CLI-MAP-AC02 | ACs of the matched specs | plugin/cli/tests/test_map.py |
| CLI-MAP-AC03 | Unmapped files and JSON contract | plugin/cli/tests/test_map.py |
| CLI-MAP-AC04 | Read-only and paths outside the root refused | plugin/cli/tests/test_map.py |
| CLI-MAP-AC05 | Fill a spec's files from its branch | plugin/cli/tests/test_map.py, plugin/cli/tests/test_map_fill_branch.py |
| CLI-MAP-AC06 | Fill adds only the spec's own changes | plugin/cli/tests/test_branch_base.py, plugin/cli/tests/test_map.py |
| CLI-MAP-AC07 | Fill from the checked-out build branch | plugin/cli/tests/test_map.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CLI-MAP` | 2 | 2026-12-25T08:53:06Z |
| green | `make -C ../.. test-spec SPEC=CLI-MAP` | 0 | 2026-12-25T09:56:13Z |
| verify | `make -C ../.. check` | 0 | 2026-12-25T10:06:21Z |

## Review

Review: 3 findings; by severity: blocker 0, major 1, minor 2, nit 0; by lens: spec-compliance 3; open 1, fixed 2, waived 0.

F1 (major) and F2 (minor) fixed; F3 (minor, drift with BRANCH-BASE-AC03) open for the owner.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-cli-map.md](changes/2026-12-25-cli-map.md)

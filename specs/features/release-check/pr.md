feat(RELEASE-CHECK): One local release check runs the CI checks that can run before the release push

## What changed

- RELEASE-CHECK-AC05: `make release-check` has a new part, `findings`. It fails while a spec of the release has an open review finding, nits included, and names the spec, the finding and its severity. Fixed and waived findings do not count.
- The part also fails when a `review.sarif` or `state.json` it needs is missing or broken, and when a waived finding has no name or reason.
- CONTRIBUTING.md says that before a release every finding is fixed, or waived by the owner.
- Amended by DIST-SIZE-AC06, AC text unchanged: the part `dist-test` runs after `dist-size` and before `changelog`.

Known limits:

- Not tested: a full `make release-check` run with the new part is not recorded here. The tests use stubs for the other parts.
- Not tested: Windows. `make release-check` is a maintainer command for Linux and macOS (spec Constraints).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| RELEASE-CHECK-AC01 | One target runs every release check | `plugin/cli/tests/test_release_check.py` |
| RELEASE-CHECK-AC02 | A failed part never hides another result | `plugin/cli/tests/test_release_check.py` |
| RELEASE-CHECK-AC03 | A dirty tree is named | `plugin/cli/tests/test_release_check.py` |
| RELEASE-CHECK-AC04 | The release rules name the check | `plugin/cli/tests/test_release_check.py` |
| RELEASE-CHECK-AC05 | No open finding is released | `plugin/cli/tests/test_release_check.py` |

## Red and green

The last red and green runs of this round; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=RELEASE-CHECK` | 2 | 2026-12-29T11:10:47Z (24.6 s) |
| green | `make -C ../.. test-spec SPEC=RELEASE-CHECK` | 0 | 2026-12-29T11:12:29Z (14.7 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 3 findings; by severity: blocker 0, major 0, minor 0, nit 3; by lens: security 1, spec-compliance 2; open 0, fixed 3, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-29-release-check.md](changes/2026-12-29-release-check.md)

feat(SLIM-TAG): Slim pinned install tag

## What changed

INSTALL-DIST (owner-approved, v0.33) amended SLIM-TAG-AC01, SLIM-TAG-AC02, SLIM-TAG-AC04. SLIM-TAG-AC04: CONTRIBUTING says the docs install the plugin from `#dist` and show the `dist-vX.Y.Z` tag in the pin note (the version 1 approval hash covers only the first line of a clause, so `specone amend` did not list it). AC text changed with SLIM-TAG-AC02; decided by the owner (akmamun) in the approved INSTALL-DIST Constraints.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SLIM-TAG-AC01 | The release workflow tags the dist commit | `plugin/cli/tests/test_dist.py`, `plugin/cli/tests/test_slim_tag.py` |
| SLIM-TAG-AC02 | The docs install from `#dist`; the pin note shows the slim tag | `plugin/cli/tests/test_slim_tag.py` |
| SLIM-TAG-AC03 | make release moves the pins | `plugin/cli/tests/test_slim_tag.py` |
| SLIM-TAG-AC04 | The release rules name the slim tag | `plugin/cli/tests/test_slim_tag.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T11:30:48Z |
| green | `make -C ../.. check` | 0 | 2026-12-24T19:41:19Z |

## Review

Review: 7 findings; by severity: blocker 0, major 0, minor 4, nit 3; by lens: security 2, spec-compliance 5; open 0, fixed 6, waived 1. Waived: false-positive 0, accepted-risk 1, wont-fix 0.

## Waivers

- F6 (security/slim-tag-rerun-accepts-older-dist-commit): accepted-risk: accepted in review (akmamun)

## Change note

[changes/2026-12-25-slim-tag.md](changes/2026-12-25-slim-tag.md)

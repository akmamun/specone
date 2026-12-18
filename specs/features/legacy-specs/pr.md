fix(LEGACY-SPECS): preserve specs that lost their state

## What changed

- A spec whose `state.json` is missing is no longer hidden as legacy when its folder still holds a file only specone writes (`metrics.json`, `review.sarif`, `pr.md` or a `changes/` folder) (LEGACY-SPECS-AC04).
- Project-level `specone next` gives that spec with action `review spec` and reason `state.json missing`.
- `specone status` shows that spec as `draft`; a folder with only `spec.md` and `design.md` stays `legacy`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| LEGACY-SPECS-AC01 | next skips legacy specs | `plugin/cli/tests/test_legacy_specs.py`, `plugin/cli/tests/test_context.py` |
| LEGACY-SPECS-AC02 | status labels legacy specs | `plugin/cli/tests/test_legacy_specs.py`, `plugin/cli/tests/test_workflow.py` |
| LEGACY-SPECS-AC03 | an explicit ID still works | `plugin/cli/tests/test_legacy_specs.py` |
| LEGACY-SPECS-AC04 | a spec that lost its state file still shows | `plugin/cli/tests/test_lost_state.py` |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-16T00:23:43Z |
| green | `make -C ../.. test` | 0 | 2026-12-16T00:55:00Z |

Verify: `make -C ../.. check` passed at e8339e96 (2026-12-18, recorded in `state.json`); spec sync has no mismatches.

## Review

7 findings: blocker 0, major 1, minor 1, nit 5. Fixed 6, open 1 (nit F7), waived 0, accepted 0. By lens: task 1, security 1, spec-compliance 5. The review of 2026-12-18 (v0.26.1) found nothing new.

## Waivers

Waivers: none

## Change note

[changes/2026-12-16-legacy-specs.md](changes/2026-12-16-legacy-specs.md)

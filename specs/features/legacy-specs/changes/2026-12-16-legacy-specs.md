# Change note: Specs from before the state machine are not shown as waiting work (LEGACY-SPECS)

- Type: fix
- Date: 2026-12-16
- Spec: `specs/features/legacy-specs/spec.md`
- Commit range: 7603e3a..HEAD (fix commits 62100edd and 32dc1c91, shipped in v0.26.0)

## What changed

- Fixed with LEGACY-SPECS-AC04: a spec whose `state.json` is missing is no longer hidden as legacy when its folder still holds a file only specone writes (`metrics.json`, `review.sarif`, `pr.md` or a `changes/` folder).
- Project-level `specone next` gives that spec with action `review spec` and reason `state.json missing`.
- `specone status` shows that spec as `draft`; a folder with only `spec.md` and `design.md` stays `legacy`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| LEGACY-SPECS-AC01 | unchanged | `plugin/cli/tests/test_legacy_specs.py`, `plugin/cli/tests/test_context.py` |
| LEGACY-SPECS-AC02 | unchanged | `plugin/cli/tests/test_legacy_specs.py`, `plugin/cli/tests/test_workflow.py` |
| LEGACY-SPECS-AC03 | unchanged | `plugin/cli/tests/test_legacy_specs.py` |
| LEGACY-SPECS-AC04 | new | `plugin/cli/tests/test_lost_state.py` |

## Decisions made during the work

- Owner (akmamun), 2026-12-16: a lost state is detected from specone-written files in the spec folder, not from git history; no new `next` action or `status` state (no schema change).
- A `review.sarif` with open blocker findings stays a blocker case (`fix blockers`, `waiting_for` `open_blockers`), not a lost-state draft.
- No waivers and no forced moves.

## Follow-ups

- One nit stays open (F7): the second AC01 test builds its projects without a confirmed stack. It does not block done.

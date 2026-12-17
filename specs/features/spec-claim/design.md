# Design: Shared build claims

## Host plan

None.

## Approach

Store a locked JSON file per spec under the Git common directory. Keep the current owner until explicit takeover. Show advisory warnings and compute stalled status on read. Ignore unavailable storage. Retire completed or cancelled claims while keeping handoff history.

## Files to change

| File | Change | ACs |
|---|---|---|
| `plugin/cli/tests/test_claims.py` | Linked worktree scenarios | SPEC-CLAIM-AC01, SPEC-CLAIM-AC02, SPEC-CLAIM-AC03, SPEC-CLAIM-AC04 |
| `plugin/cli/src/specone/claims.py` | Shared records and rendering | SPEC-CLAIM-AC01, SPEC-CLAIM-AC02, SPEC-CLAIM-AC03, SPEC-CLAIM-AC04 |
| `plugin/cli/src/specone/state.py` | Move activity | SPEC-CLAIM-AC01 |
| `plugin/cli/src/specone/workflow.py` | Test activity | SPEC-CLAIM-AC01 |
| `plugin/cli/src/specone/status.py` | Display | SPEC-CLAIM-AC03 |
| `plugin/cli/src/specone/context.py` | Next and takeover | SPEC-CLAIM-AC02, SPEC-CLAIM-AC04 |
| `docs/cli-json.md` | Output fields | SPEC-CLAIM-AC02 |
| `docs/guide.md` | Settings | SPEC-CLAIM-AC03 |
| `docs/schemas/` | Optional fields | SPEC-CLAIM-AC01 |

## Stack check

Python 3.11+ standard library and existing Git helpers per stack.md.

## New dependencies

None.

## Tasks

- [ ] 1.1 Write failing worktree tests (covers: SPEC-CLAIM-AC01, SPEC-CLAIM-AC02, SPEC-CLAIM-AC03, SPEC-CLAIM-AC04; reuse: WorkflowCase (`plugin/cli/tests/test_workflow.py:144`))
- [ ] 1.2 Implement shared claims, reporting, handoff and contracts (covers: SPEC-CLAIM-AC01, SPEC-CLAIM-AC02, SPEC-CLAIM-AC03, SPEC-CLAIM-AC04; reuse: locked and write_json_atomic at `plugin/cli/src/specone/state.py:591`)

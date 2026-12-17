# Change note: Shared build activity (SPEC-CLAIM)

- Type: feature
- Date: 2026-12-17
- Spec: `specs/features/spec-claim/spec.md`
- Commit range: 73f9a7b..2f13965a

## What changed

Specone tracks build activity across linked Git worktrees.
Status and next show the folder, branch, tool and time. A warning
identifies a build elsewhere. Explicit takeover records the previous
owner and writes a handoff note. Stalled builds remain visible.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SPEC-CLAIM-AC01 | new | `plugin/cli/tests/test_claims.py` |
| SPEC-CLAIM-AC02 | new | `plugin/cli/tests/test_claims.py` |
| SPEC-CLAIM-AC03 | new | `plugin/cli/tests/test_claims.py` |
| SPEC-CLAIM-AC04 | new | `plugin/cli/tests/test_claims.py` |

## Decisions made during the work

Use the Git common directory for advisory records. Separate clones have independent records.
No waivers or forced moves.

## Follow-ups

None.

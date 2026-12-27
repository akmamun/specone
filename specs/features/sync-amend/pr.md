feat(SYNC-AMEND): An amend from blocked or by the spec itself skips the rebuild

## What changed

- `specone amend` accepts a `blocked` spec whose `blocked_from` is `approved`, `planned`, `implementing`, `reviewing` or `verifying`, in one move to `spec_review`; the reason is the move note.
- `specone amend X --source X` is allowed for a spec in `verifying` (or blocked from it) with its own proof run since its last `spec_review`; a VERIFY-ONCE copy counts while the run it copied still meets the proof rule. After approval X goes straight to `verifying` with a `proven_by: X` green run, with no red run and no `--force`.
- The spec skill's reopen step 3 and the verify skill's Mismatches take this path after a spec-sync "change the spec" answer, and retry without `--source` when the CLI says to rebuild.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SYNC-AMEND-AC01 | amend accepts a blocked spec | plugin/cli/tests/test_sync_amend.py |
| SYNC-AMEND-AC02 | `--source` may name the amended spec itself | plugin/cli/tests/test_sync_amend.py |
| SYNC-AMEND-AC03 | The skills take this path after "change the spec" | plugin/cli/tests/test_sync_amend.py, plugin/cli/tests/test_agent_loop_skills.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SYNC-AMEND` | 2 | 2026-12-27T13:54:43Z |
| green | `make -C ../.. test-spec SPEC=SYNC-AMEND` | 0 | 2026-12-27T13:59:22Z |
| red (review F1 F2 F3) | `make -C ../.. test-spec SPEC=SYNC-AMEND` | 2 | 2026-12-27T14:01:49Z |
| green | `make -C ../.. test-spec SPEC=SYNC-AMEND` | 0 | 2026-12-27T14:02:32Z |

## Review

Review: 6 findings; by severity: blocker 0, major 3, minor 2, nit 1; by lens: security 1, spec-compliance 5; open 1, fixed 5, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-sync-amend.md](changes/2026-12-27-sync-amend.md)

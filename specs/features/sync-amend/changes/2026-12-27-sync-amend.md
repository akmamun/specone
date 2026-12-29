# Change note: An amend from blocked or by the spec itself skips the rebuild (SYNC-AMEND)

- Type: feature
- Date: 2026-12-27
- Spec: `specs/features/sync-amend/spec.md`
- Commit range: a156a05a..HEAD
- Review: 6 findings; by severity: blocker 0, major 3, minor 2, nit 1; by lens: security 1, spec-compliance 5; open 1, fixed 5, waived 0.

## What changed

- `specone amend` accepts a `blocked` spec whose `blocked_from` is `approved`, `planned`, `implementing`, `reviewing` or `verifying`, in one move to `spec_review`; the reason is the move note.
- `specone amend X --source X` is allowed for a spec in `verifying` (or blocked from it) with its own proof run since its last `spec_review`; a VERIFY-ONCE copy counts while the run it copied still meets the proof rule. After approval X goes straight to `verifying` with a `proven_by: X` green run, with no red run and no `--force`.
- The spec skill's reopen step 3 and the verify skill's Mismatches take this path after a spec-sync "change the spec" answer, and retry without `--source` when the CLI says to rebuild.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SYNC-AMEND-AC01 | new | plugin/cli/tests/test_sync_amend.py |
| SYNC-AMEND-AC02 | new | plugin/cli/tests/test_sync_amend.py |
| SYNC-AMEND-AC03 | new | plugin/cli/tests/test_sync_amend.py, plugin/cli/tests/test_agent_loop_skills.py |

## Decisions made during the work

- Amends SPEC-AMEND-AC01 and AC02 and AMEND-PROOF-AC01 plus their Constraints by `Amended by SYNC-AMEND` History lines; no AC text changed.
- The AGENT-LOOP-AC07 test no longer refuses every `--source` in reopen step 3; it allows only `--source <ID>` (the spec itself), so its AC (skills never use `--source` for another spec's change) still holds.
- Review F6 (nit, open): the spec-sync bullet comes after the general bullet in reopen step 3, so SKILL-SPEC-REVIEW-AC03's pinned text stays first.

## Follow-ups

- None.

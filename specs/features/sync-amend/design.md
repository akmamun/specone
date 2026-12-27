# Design: An amend from blocked or by the spec itself skips the rebuild (SYNC-AMEND)

## Host plan

None.

## Approach

`specone amend` (amend.py) accepts a `blocked` spec whose `blocked_from` is
one of the first five amendable states and makes the one existing
`blocked -> spec_review` move with the reason as its note; `apply_move`
already clears `blocked_from`, `question` and the approval. A blocked
baselined draft or `spec_review` origin is still refused.
`amend_proof` (shared_proof.py) accepts SRC = X: at amend time X must be in
`verifying` (or `blocked` from it), and X's own runs count from the later of
its last entry into `implementing` and its last move into `spec_review`
before the amend. A VERIFY-ONCE copy counts when the run it copied, in S's
state, still meets the rule. After approval the existing amend path
(`_amend_path`, `amend_mutate`) moves X to `verifying` with a `proven_by: X`
green run; the done guard (AMEND-PROOF-AC04) reads the same proof. The
spec skill's reopen step 3 and the verify skill's **Mismatches** name the
self-source path; portable copies are regenerated with `make skills`.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/amend.py | Accept `blocked` from an amendable state | AC01 |
| plugin/cli/src/specone/shared_proof.py | `--source` may name X itself | AC02 |
| plugin/skills/spec/reopen.md | Self-source path after "change the spec" | AC03 |
| plugin/skills/verify/failures.md | Mismatches hand over as a spec-sync change | AC03 |
| plugin/cli/src/specone/templates/skills/ | Regenerated portable copies | AC03 |
| specs/features/spec-amend/spec.md, amend-proof/spec.md | `Amended by SYNC-AMEND` History lines | AC01 AC02 AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib | 3.11+ | stack.md |

## New dependencies

None.

## Tasks

- [ ] 1.1 Write failing tests for amend from blocked, the self source and the skill texts (covers: SYNC-AMEND-AC01, SYNC-AMEND-AC02, SYNC-AMEND-AC03)
- [ ] 1.2 Accept a blocked spec in `specone amend` (covers: SYNC-AMEND-AC01; reuse: `allowed_moves` (plugin/cli/src/specone/state.py:673))
- [ ] 1.3 Let `--source` name the amended spec itself (covers: SYNC-AMEND-AC02; reuse: `amend_proof` (plugin/cli/src/specone/shared_proof.py:287))
- [ ] 1.4 Update reopen step 3 and Mismatches, regenerate copies (covers: SYNC-AMEND-AC03; reuse: reopen step 3 (plugin/skills/spec/reopen.md:28))

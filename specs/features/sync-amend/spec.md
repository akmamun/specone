---
id: SYNC-AMEND
title: An amend from blocked or by the spec itself skips the rebuild
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/amend.py, plugin/cli/src/specone/shared_proof.py, plugin/cli/src/specone/templates/skills/specone-spec/reopen.md, plugin/cli/src/specone/templates/skills/specone-verify/failures.md, plugin/skills/spec/reopen.md, plugin/skills/verify/failures.md]
tests: []
depends_on: [SPEC-AMEND, AMEND-PROOF, CLI-STATE]
last_reviewed: 2026-12-27
---

# An amend from blocked or by the spec itself skips the rebuild

## Purpose

In verify, the spec sync compares the code with the ACs. When they differ, the owner picks "change the code" or "change the spec". "Change the spec" means the code is right and the AC text is wrong. Today two things go wrong on that path. First, when the spec was put in `blocked` while the owner thought about it, `specone amend` refuses it, so the agent must move it back by hand first. Second, after the owner approves the new AC text, the spec goes back to `implementing`. There it needs a new red run, which cannot fail because no code changes. The owner then has to force the move (this happened 3 times in the v0.33 batch). This spec lets amend start from `blocked`, and lets a spec name itself as the source of its proof (the `--source` path from AMEND-PROOF). After approval it goes straight to `verifying`, and verify runs again as usual.

## Expected outcome

| Measure | Before | After |
|---|---|---|
| Hand moves before amend when the spec is `blocked` | 1 (back to the state it came from) | 0 |
| Forced moves after a spec-sync "change the spec" answer | 1 per spec (the red run that cannot fail) | 0 |
| Specs that reach `done` without a verify run at HEAD and an end review | 0 | 0 |

How measured: CLI tests for AC01 to AC03; in the next batch, count `--force` moves after an amend in `state.json`.

## Users and scenarios

- Verify finds that ABC-AC02 says "exit 2" but the code exits 1, and the code is right. The owner answers "change the spec". The agent edits ABC-AC02 and runs `specone amend ABC --source ABC`. The owner approves; ABC is in `verifying`, and verify runs again. No red run, no `--force`.
- The owner could not answer at once, so ABC went to `blocked` from `verifying`. Later the owner answers "change the spec". The agent edits the AC and runs `specone amend ABC --source ABC` straight from `blocked`.
- ABC has no clean passing full-suite run since it last entered `implementing`: `--source ABC` is refused, and the agent amends without `--source` (the normal path).

## Requirements

- When `specone amend` runs on a `blocked` spec that came from a state amend accepts, the system shall move it to `spec_review` in one move.
- When `specone amend` gets `--source` naming the amended spec itself, the system shall accept it when that spec has its own proof run.
- When the spec sync's mismatch is answered "change the spec", the system shall have the spec and verify skills amend the spec with itself as the source.

## Acceptance criteria

### SYNC-AMEND-AC01: amend accepts a blocked spec

- **Given** a spec in `blocked` whose `blocked_from` is `approved`, `planned`, `implementing`, `reviewing` or `verifying`, with ACs that differ from the approved `ac_hashes`
- **When** `specone amend <ID> --note - --json` runs with the reason on stdin (with or without `--source`)
- **Then** it does what SPEC-AMEND-AC01 does, with one move from `blocked` to `spec_review` (allowed by CLI-STATE-AC02) whose note is the reason, so the reason is also the answer to the blocked question; the state file then has `state` `spec_review`, `blocked_from` null and `question` null, and the approval is cleared, as for any move from `blocked` to `spec_review` (CLI-STATE-AC02, CLI-APPROVE-AC02)
- **And** a `blocked` spec whose `blocked_from` is any other state (`draft`, also a baselined draft, or `spec_review`) is refused as today ("amend needs an approved spec"), and nothing is written

### SYNC-AMEND-AC02: `--source` may name the amended spec itself

- **Given** a spec X in `verifying`, or in `blocked` with `blocked_from` `verifying`, with changed ACs, and a proof run of X itself: the proof rule of AMEND-PROOF (Constraints, "Proof rule") applied to X's own runs since X last entered `implementing` and after X's last move into `spec_review`; a `verify` run of X copied from spec S (VERIFY-ONCE, `proven_by: "S"`) also counts when S's run it copied still meets that rule
- **When** `specone amend X --source X --note - --json` runs
- **Then** it does what AMEND-PROOF-AC01 does: the History line is `- <today>: Amended by X: <AC IDs> amended: <reason>`, the move has `amend_source: "X"`, and the result has `source` and `proof`
- **And** without such a run, or from any other state, it exits 1, writes nothing, and the message names the case and says "amend without --source to rebuild"
- **And** after the owner's approval X moves from `approved` to `verifying` with a green run `proven_by: "X"`, as AMEND-PROOF-AC02 says, and never enters `planned` or `implementing`; verify, the end review and the done guard (with AMEND-PROOF-AC04) then run as for any spec

### SYNC-AMEND-AC03: The skills take this path after "change the spec"

- **Given** the spec skill's reopen part (`plugin/skills/spec/reopen.md`) and the verify skill's failures part (`plugin/skills/verify/failures.md`, **Mismatches**), and their portable copies
- **When** the owner answers a spec-sync mismatch with "change the spec", now or later from `blocked`
- **Then** reopen step 3 says: when the hand-over is a spec-sync "change the spec" answer, for a spec in `verifying` or in `blocked` with `blocked_from` `verifying`, edit the ACs, validate, and run `specone amend <ID> --source <ID> --note -`; when it exits 1 with "amend without --source to rebuild", run it once more without `--source`; on any other error show its `error` and go to **Finish**, as today
- **And** any other reopen of an approved spec (in `blocked` from an amendable state too) runs `specone amend <ID> --note -` as today, with `--source` only as AMEND-PROOF's Constraint allows
- **And** **Mismatches** says "Change the spec" hands over to `/specone:spec <ID>` as a spec-sync change, also for a spec that is `blocked` after "No answer now"
- **And** a test checks both texts and their copies

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by SYNC-AMEND` History line written now, with no AC rewrite (CLAUDE.md rule 13, D0034):
  - SPEC-AMEND-AC01: "a spec in `approved`, `planned`, `implementing`, `reviewing`, `verifying` or `done`, or a `draft` spec whose only record is a baseline approval". A `blocked` spec from one of the first five states is also accepted (AC01).
  - SPEC-AMEND-AC02: "the spec cannot leave `implementing` until a new red run and a later green run are recorded". With `--source` naming the spec itself, the spec skips `implementing` (AC02). Also SPEC-AMEND's Constraint: "After approval the build resumes from `implementing` and needs a new red run, then green (CLI-WORKFLOW-AC05)."
  - AMEND-PROOF-AC01: "it exits 1 and writes nothing when SRC is not a spec of the project, is X itself, is `cancelled`, or has no proof run". "is X itself" is dropped (AC02). Also AMEND-PROOF's Constraint: "The spec skill's reopen step ... passes `--source <SRC>` only when the AC edit describes behavior SRC already built and proved, as SRC's spec names in its "Amends" line". A spec-sync "change the spec" answer also allows `--source <ID>` (AC03).
- AMEND-PROOF's proof rule (Constraints): "no `proven_by`". For X's own proof only, a VERIFY-ONCE copy counts when the run it copied meets the rule (AC02), because `verify --skip-proven` often records X's verify run as a copy.
- A mismatch found by the review step's early sync (EARLY-SYNC-AC03), in `reviewing`, has no full-suite run of X yet, so it takes the normal path. `Amended by X:` in X's own History ties nothing in trace: a spec never amends itself (AMENDED-BY-AC01).
- Not amended: CLI-STATE-AC02 already allows `blocked` to `spec_review` with a note. AMEND-PROOF-AC02 to AC04 apply as written, with SRC = X.
- Proof strength: X's own proof run follows the same rule as any source (clean, passing, full app command, not spoiled, no `proven_by`, no `scope`). A spec-scoped green run never counts, so in practice the proof is X's last passing verify run. Verify at HEAD, the spec sync, the end review and every done check still run. An AC edit that needs a code or test change takes the normal path; if `--source` was used anyway, the spec sync or the end review sends X back to `implementing` (AMEND-PROOF-AC04, last clause).
- `--force` is never needed on this path; this spec adds no forced move.
- `specone amend` stays internal; the owner sees only the changed ACs and the approve command (SPEC-AMEND-AC02).
- No new command, flag or dependency. The JSON shapes of `specone.amend/1` and `specone.approve/1` do not change.
- Tests: 1-2 per Then/And clause; no repeated cases.

## Glossary

- **Spec sync**: the verify step that compares the code with the ACs and asks the owner about each mismatch.
- **Proof run**: a run that counts as proof under AMEND-PROOF's proof rule.
- **Amend**: change an approved AC and send the spec back for approval (SPEC-AMEND).
- **`blocked_from`**: the state a `blocked` spec came from and may return to.
- **Red run**: a recorded test run that must fail before the code is written.
- **Portable copies**: the skill copies under `plugin/cli/src/specone/templates/skills/`.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-27: Created (owner: v0.34 fixes; the forced red run after a spec-sync amend happened 3 times in the v0.33 batch).
- 2026-12-27: Done (full lane); change note changes/2026-12-27-sync-amend.md.

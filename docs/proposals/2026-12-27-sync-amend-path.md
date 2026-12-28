# Proposal: a clean path when spec sync says "change the spec"

Status: accepted (owner, 2026-12-27); built in v0.34 as SYNC-AMEND.

## Problem

Verify's spec sync can find code that an approved AC doesn't describe yet.
When the owner answers "change the spec", there's no clean way back:

1. The spec is `blocked` with the sync question.
2. `specone amend <ID> --source <ID>` refuses it: "amend needs an approved
   spec".
3. So the spec takes the long way: `blocked` -> `spec_review` -> approve ->
   `planned` -> `implementing`.
4. Code and tests haven't changed, but the spec has to go back through the
   red-run gate on its way to `reviewing`. There's no new red run to show,
   so the owner has to use `--force` to get past it.

This happened 3 times in this batch (CODEX-AGENTS AC01 and OWNER-INPUT
AC06 among them). Each time, the forced move shows up as a `forced_move`
warning in `validate` and in the change note, though nothing was wrong.

## Proposed change

- Allow `specone amend <ID> --source <ID>` (or an equivalent) from
  `blocked` when the block is a spec-sync question. The amend records
  which AC changed and why, the same as it does today for an approved spec.
- After the owner re-approves, the spec goes straight back to `verifying`,
  with its own passing runs as proof. This is the AMEND-PROOF path
  (`--source` names the spec that built the behavior, here the spec
  itself), just allowed from one more state. No `--force`.
- Verify, the end review of the spec change and the done guard still run
  as for any spec.
- Blocks for any other reason still use today's path.

## Measure

Rerun one sync "change the spec" case: the spec goes from `blocked` back
to `verifying` after one approval, with no forced move in `state.json` and
no `forced_move` warning from `validate`.

## Amends

The `amend` command's state rule (approved specs only) and the verify
skill's **Mismatches** step in `failures.md`. Name the approved ACs this
touches when the spec is written.

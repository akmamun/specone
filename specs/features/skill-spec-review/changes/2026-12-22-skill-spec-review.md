# Change note: /specone:spec review: spec review, approval, reopen, and spec problems in /specone:status (SKILL-SPEC-REVIEW)

- Type: feature
- Date: 2026-12-22
- Spec: `specs/features/skill-spec-review/spec.md`
- Commit range: ed168da3..HEAD

## What changed

Reopening a spec to change it now goes through `specone amend`
(SKILL-SPEC-REVIEW-AC03). For a spec in `approved` to `verifying`, or
`done`, `/specone:spec <ID>` first edits the ACs and validates the spec,
then runs `specone amend` with the reason. The CLI adds the History line,
moves the spec back to `spec_review` (a `done` spec through `draft`) and
clears its approval. The skill shows the changed ACs, never the `amend`
command itself; `specone approve` is required again. The skill no longer
moves the state before editing. A spec in `draft` or `spec_review` stays
where it is, as before.

SKILL-SPEC-REVIEW-AC02 now names the self-approval behavior the skill
already has: it shows the owner's approve command (`owner_command`, else
`cli_command`, from `specone next`) for the owner to run. No behavior
change.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SKILL-SPEC-REVIEW-AC01 | unchanged | `evals/spec-review/01-po-review.toml`, `evals/spec-review/02-quick-skips-po.toml`, `evals/spec-review/12-po-inline.toml`, `plugin/cli/tests/test_skill_spec_review.py` |
| SKILL-SPEC-REVIEW-AC02 | changed (text only) | `evals/spec-review/03-approve-self.toml`, `evals/spec-review/04-route-developer.toml`, `evals/spec-review/11-approve-refused.toml`, `evals/spec-review/14-approver-unset-asks.toml`, `plugin/cli/tests/test_skill_spec.py`, `plugin/cli/tests/test_skill_spec_review.py` |
| SKILL-SPEC-REVIEW-AC03 | changed | `evals/spec-review/05-reopen-done.toml`, `evals/spec-review/06-reopen-approved.toml`, `evals/spec-review/07-reopen-draft-stays.toml`, `evals/spec-review/08-unknown-id.toml`, `plugin/cli/tests/test_skill_spec_review.py`, `plugin/cli/tests/test_skill_verify.py` |
| SKILL-SPEC-REVIEW-AC04 | unchanged | `evals/spec-review/09-validate-problems.toml`, `evals/spec-review/10-validate-clean.toml`, `plugin/cli/tests/test_skill_spec_review.py` |

## Decisions made during the work

- Owner, v0.31: AC03 amended so the skill edits the AC first, then runs
  `specone amend` (SPEC-AMEND-AC02); approved before the build.
- Owner, v0.31 (verify spec sync): AC02 amended to name the behavior the
  code already has; recorded with no behavior change.
- FLOW-TRIM-AC03 changed the AC02 self route's wording in the skill (one
  `Next:` line, no separate "Approve?" question); AC text unchanged.
- No review findings were waived and no move was forced.

## Follow-ups

- None.

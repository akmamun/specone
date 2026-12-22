feat(SKILL-SPEC-REVIEW): /specone:spec review: spec review, approval, reopen, and spec problems in /specone:status

## What changed

Reopening an approved or done spec to change it now goes through
`specone amend` (AC03): the skill edits and validates the ACs first, then
`specone amend` adds the History line, moves the spec back to
`spec_review` (`done` through `draft`) and clears the approval. The skill
shows the changed ACs, not the command; `specone approve` is required
again. AC02 now names the existing self-approval behavior (the owner's
approve command from `specone next`); no behavior change.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SKILL-SPEC-REVIEW-AC01 | Spec review | `evals/spec-review/01-po-review.toml`, `evals/spec-review/02-quick-skips-po.toml`, `evals/spec-review/12-po-inline.toml`, `plugin/cli/tests/test_skill_spec_review.py` |
| SKILL-SPEC-REVIEW-AC02 | Approval | `evals/spec-review/03-approve-self.toml`, `evals/spec-review/04-route-developer.toml`, `evals/spec-review/11-approve-refused.toml`, `evals/spec-review/14-approver-unset-asks.toml`, `plugin/cli/tests/test_skill_spec.py`, `plugin/cli/tests/test_skill_spec_review.py` |
| SKILL-SPEC-REVIEW-AC03 | Reopen a spec | `evals/spec-review/05-reopen-done.toml`, `evals/spec-review/06-reopen-approved.toml`, `evals/spec-review/07-reopen-draft-stays.toml`, `evals/spec-review/08-unknown-id.toml`, `plugin/cli/tests/test_skill_spec_review.py`, `plugin/cli/tests/test_skill_verify.py` |
| SKILL-SPEC-REVIEW-AC04 | Spec problems in /specone:status | `evals/spec-review/09-validate-problems.toml`, `evals/spec-review/10-validate-clean.toml`, `plugin/cli/tests/test_skill_spec_review.py` |

## Red and green

| Phase | Command | Exit code | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T07:28:43Z |
| green | `make -C ../.. test` | 0 | 2026-12-22T08:41:17Z |

## Review

- By severity: minor 1
- By lens: spec-compliance 1
- Open 0, fixed 1, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-skill-spec-review.md](changes/2026-12-22-skill-spec-review.md)

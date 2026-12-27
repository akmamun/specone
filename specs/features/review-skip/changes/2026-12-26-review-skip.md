# Change note: Skip a re-review when nothing of the spec changed (REVIEW-SKIP)

- Type: fix
- Date: 2026-12-26
- Spec: `specs/features/review-skip/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 4 findings; by severity: blocker 0, major 4, minor 0, nit 0; by lens: security 1, spec-compliance 3; open 0, fixed 4, waived 0.

## What changed

Fix, REVIEW-SKIP-AC04 (new): a `code` or `tests` list that only grew since the last review (as `specone map --fill` does at done) no longer makes the review stale. `findings scope`, the done guard and the spec sync check that every entry at the review commit is still there, then run the kept-file rule with the entries at HEAD, so a changed file under an added entry still blocks reuse. A removed, renamed or rewritten entry, a bad entry (absolute or with `..`) or a changed `test` field still blocks reuse. The answer comes from git, `spec.md` and `review.sarif` only. REVIEW-REUSE-AC02 gets an `Amended by REVIEW-SKIP-AC04` History line (AC text unchanged).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| REVIEW-SKIP-AC01 | unchanged | plugin/cli/tests/test_done_shared_files.py, plugin/cli/tests/test_review_reuse.py, plugin/cli/tests/test_review_skip.py |
| REVIEW-SKIP-AC02 | unchanged | plugin/cli/tests/test_review_skip.py |
| REVIEW-SKIP-AC03 | unchanged | plugin/cli/tests/test_early_sync.py, plugin/cli/tests/test_review_skip.py |
| REVIEW-SKIP-AC04 | new | plugin/cli/tests/test_review_skip.py |

## Decisions made during the work

- Owner approved REVIEW-SKIP-AC04 as a quick-lane fix (reopened from done, 2026-12-26).
- Four major review findings (3 spec-compliance, 1 security) were fixed across rounds: a grown `tests` list, a bad entry, a bad review commit, and a lost or rewritten entry when only `spec.md` changed. No waivers, no forced moves.

## Follow-ups

- None.

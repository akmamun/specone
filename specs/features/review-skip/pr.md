fix(REVIEW-SKIP): Entries that only grew keep the review

## What changed

Fix, REVIEW-SKIP-AC04 (new): a `code` or `tests` list that only grew since the last review (as `specone map --fill` does at done) no longer makes the review stale. `findings scope`, the done guard and the spec sync check that every entry at the review commit is still there, then run the kept-file rule with the entries at HEAD, so a changed file under an added entry still blocks reuse. A removed, renamed or rewritten entry, a bad entry (absolute or with `..`) or a changed `test` field still blocks reuse. The answer comes from git, `spec.md` and `review.sarif` only. REVIEW-REUSE-AC02 gets an `Amended by REVIEW-SKIP-AC04` History line (AC text unchanged).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| REVIEW-SKIP-AC01 | Reuse when no kept file changed | plugin/cli/tests/test_done_shared_files.py, plugin/cli/tests/test_review_reuse.py, plugin/cli/tests/test_review_skip.py |
| REVIEW-SKIP-AC02 | Uncommitted work outside the spec's lists | plugin/cli/tests/test_review_skip.py |
| REVIEW-SKIP-AC03 | The done guard and the spec sync use the same rule | plugin/cli/tests/test_early_sync.py, plugin/cli/tests/test_review_skip.py |
| REVIEW-SKIP-AC04 | Entries that only grew keep the review | plugin/cli/tests/test_review_skip.py |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=REVIEW-SKIP` (in `plugin/cli`) | 2 | 2026-12-26T14:06:03Z |
| green | `make -C ../.. test-spec SPEC=REVIEW-SKIP` (in `plugin/cli`) | 0 | 2026-12-26T14:07:15Z |
| verify | `make -C ../.. check` (in `plugin/cli`) | 0 | 2026-12-26T14:42:20Z |
| verify | `make -C ../.. test-spec SPEC=REVIEW-SKIP` (in `plugin/cli`) | 0 | 2026-12-26T14:25:32Z |

## Review

Review: 4 findings; by severity: blocker 0, major 4, minor 0, nit 0; by lens: security 1, spec-compliance 3; open 0, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-review-skip.md](changes/2026-12-26-review-skip.md)

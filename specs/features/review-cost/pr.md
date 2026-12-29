feat(REVIEW-COST): Cheaper review-fix loop with the same proof

## What changed

- `specone findings scope <ID> --task N --fixes` reviews only task N's
  fix commits since its last task review, and falls back to the whole
  task, naming the reason, when that cannot be checked.
- `open_findings` items name their plan `task`; a task re-review gets
  only task N's open findings.
- New `specone findings fixcheck <ID> --since <commit>` checks a small
  fix's proof order and size, fails closed and changes no file.
- Fix mode lets one fresh implementer write a small fix's failing test,
  commit it and run red, then write the fix; the fresh re-reviewer stays.
- The route-skill size test counts the secret-file list at a fixed 837
  bytes.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| REVIEW-COST-AC01 | A task re-review can read only the fix commits | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC02 | The narrow scope falls back to the whole task (fail closed) | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC03 | The task review loop uses the narrow scope | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC04 | The CLI checks a small fix's proof order and size (fail closed) | plugin/cli/tests/test_review_cost.py, plugin/cli/tests/test_json_contract.py |
| REVIEW-COST-AC05 | Fix mode lets one agent write a small fix's test, then the fix | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC06 | The implementer's small-fix mode writes the test first | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC07 | The route size counts the secret-file list at a fixed size | plugin/cli/tests/test_review_cost.py, plugin/cli/tests/test_skill_trim.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=REVIEW-COST` | 2 | 2026-12-28T15:34:04Z |
| green | `make -C ../.. test-spec SPEC=REVIEW-COST` | 0 | 2026-12-28T15:58:25Z |
| verify | `make -C ../.. check` | 0 | 2026-12-29T00:04:58Z |

## Review

16 findings; by severity: blocker 0, major 3, minor 11, nit 2; by lens: security 3, spec-compliance 3, task 10; open 1, fixed 15, waived 0.

## Waivers

Waivers: none.

## Change note

[changes/2026-12-29-review-cost.md](changes/2026-12-29-review-cost.md)

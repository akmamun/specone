# Change note: Cheaper review-fix loop with the same proof (REVIEW-COST)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/review-cost/spec.md`
- Commit range: a156a05a..HEAD
- Review: 16 findings; by severity: blocker 0, major 3, minor 11, nit 2; by lens: security 3, spec-compliance 3, task 10; open 1, fixed 15, waived 0.

## What changed

- `specone findings scope <ID> --task N --fixes` reviews only task N's
  commits made after its last task review, each diffed against its own
  parent. When that cannot be checked (no stored review, a rewritten or
  merge commit, no fix commit, a failed `git` call), it falls back to the
  whole task and names the reason in `fix_scope_fallback`.
- Each `open_findings` item now names its plan `task`, so a task
  re-review gets only task N's open findings.
- New `specone findings fixcheck <ID> --since <commit>` checks a small
  fix's proof: one `test(<ID>):` commit with one test file, a valid red
  run of the app's test command at that commit, then an uncommitted fix
  of at most 2 files and 40 lines that leaves the tests alone. It fails
  closed and changes no file.
- Fix mode can now let one fresh implementer write a small fix's failing
  test, commit it and run red, then write the fix. The CLI checks the
  order and size, and the fresh re-reviewer still runs.
- The route-skill size test counts the generated secret-file list at a
  fixed 837 bytes, so a new secret pattern no longer pushes the route
  over its limit.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| REVIEW-COST-AC01 | new | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC02 | new | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC03 | new | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC04 | new | plugin/cli/tests/test_review_cost.py, plugin/cli/tests/test_json_contract.py |
| REVIEW-COST-AC05 | new | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC06 | new | plugin/cli/tests/test_review_cost.py |
| REVIEW-COST-AC07 | new | plugin/cli/tests/test_review_cost.py, plugin/cli/tests/test_skill_trim.py |

## Decisions made during the work

- Forced move `reviewing -> implementing` by akmamun at
  2026-12-28T16:39:24Z: "Owner: round 4 to add the task field so AC03
  re-reviews get only task N findings". The owner also allowed the end
  review's fourth round and the `task` field on `open_findings`.
- After verify failed 3 rounds (Codex role hashes, moved knowledge
  citations, a timeout under load), the owner answered "keep fixing" and
  moved the spec back to `implementing`.
- The owner accepted, with no AC text change: an empty small fix goes to
  a fresh implementer; every undo keeps `state.json` and `metrics.json`;
  small-fix mode returns `task: "small-fix"`; only `[[apps]].test` counts
  for fixcheck, so a spec with its own `test` falls back to today's fix
  route.
- The v0.34.0 Codex role hashes and fixtures for the implementer and
  spec-compliance reviewer were rendered again from this spec's agent
  texts (CODEX-ROLE-UPGRADE-AC03).
- Waivers: none.

## Follow-ups

- F16 (nit, open): `findings fixcheck` opens every untracked file in the
  repo to count lines; only line counts are kept.

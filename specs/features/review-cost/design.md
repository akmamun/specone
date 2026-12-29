# Design: Cheaper review-fix loop with the same proof (REVIEW-COST)

## Host plan

None.

## Approach

- `--fixes`: `_scope` (findings.py:2876) gets a branch for task N's fixes. Base = `last_review.task_reviews.N`. Check it is an ancestor of HEAD with `merge-base --is-ancestor`. Take task N commits from the `task_range` log parse (findings.py:2386), keeping those in `rev-list <base>..HEAD`. Diff each one against its parent with `_range_diff` (findings.py:2300), oldest first. Reuse the existing `secret_renames` and `_mask_config_diff` calls as they are. Any failed check: today's `--task` path plus `fix_scope_fallback` {code}.
- `fixcheck`: a read-only action in findings.py. Find the commit with `commit_files` (branch.py:63). Find test files with `trace._test_globs` + `is_test_file` (map.py:506, trace.py:366). Check the red run with `configured_tests`/`same_command` (workflow.py:481, 523). Count size with `git diff --numstat HEAD` + `_untracked` (findings.py:2266). Each failed rule adds a code to `reasons`.
- AC07: `route_bytes` (test_skill_trim.py:26) reads bytes and swaps one exact list span for 837. A missing, repeated or unterminated span counts the file whole.
- Rejected: a time-based base (rebase-unsafe; the stored commit is exact). A new fixcheck module (findings.py owns scope and is the spec's path). Moving the list to a part file (every skill must carry it; SECURITY-HARDEN). Raising the limit (frozen AC).
- Risk: findings.py keeps growing; fail-closed fallbacks keep the proof.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/findings.py | `--fixes`, fallback, `fixcheck` | AC01, AC02, AC04 |
| docs/schemas/findings-scope-1.schema.json | `fix_scope_fallback`, `task:N:fixes` | AC02 |
| docs/schemas/findings-fixcheck-1.schema.json | New schema | AC04 |
| docs/cli-json.md | both outputs | AC02, AC04 |
| plugin/cli/ARCHITECTURE.md | findings.py row names `fixcheck` | AC04 |
| plugin/skills/implement/full-lane.md | re-review with `--fixes` + open findings, `[]` closes | AC03 |
| plugin/agents/reviewer-spec-compliance.md | check given findings, `same_as` | AC03 |
| plugin/skills/implement/when-stuck.md | small-fix route in Fix mode | AC05 |
| plugin/agents/implementer.md | small-fix mode | AC06 |
| plugin/cli/tests/test_skill_trim.py | fixed-size list count | AC07 |
| plugin/cli/tests/test_review_cost.py | New tests | AC01-AC06 |
| plugin/cli/src/specone/codex_agents.py | v0.34.0 role hashes for the edited implementer and reviewer texts | AC03, AC06 |
| specs/features/codex-role-upgrade/fixtures/v0.34.0/specone-implementer.toml | re-rendered v0.34.0 role text | AC06 |
| specs/features/codex-role-upgrade/fixtures/v0.34.0/specone-reviewer-spec-compliance.toml | re-rendered v0.34.0 role text | AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (subprocess via secrets.git, json, unittest) | >=3.11 | stack.md |
| git CLI (log, rev-list, merge-base --is-ancestor, diff --numstat) | as used | code in plugin/cli/src/specone/findings.py |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for AC01, AC02 (covers: REVIEW-COST-AC01, REVIEW-COST-AC02)
- [x] 1.2 `--fixes` scope, fallback codes, usage errors, scope schema and docs (covers: REVIEW-COST-AC01, REVIEW-COST-AC02; reuse: task_range (plugin/cli/src/specone/findings.py:2386), _range_diff (plugin/cli/src/specone/findings.py:2300), run scope checks (plugin/cli/src/specone/findings.py:1310))
- [x] 2.1 Write failing tests for AC04 (covers: REVIEW-COST-AC04)
- [x] 2.2 `findings fixcheck` + new schema + cli-json (covers: REVIEW-COST-AC04; reuse: commit_files (plugin/cli/src/specone/branch.py:63), is_test_file (plugin/cli/src/specone/trace.py:366), configured_tests (plugin/cli/src/specone/workflow.py:481), implementing_start (plugin/cli/src/specone/workflow.py:1192))
- [x] 3.1 Write failing text tests for AC03, AC05, AC06, by meaning, every copy (covers: REVIEW-COST-AC03, REVIEW-COST-AC05, REVIEW-COST-AC06)
- [x] 3.2 Edit full-lane, when-stuck, implementer, reviewer; `make skills` (covers: REVIEW-COST-AC03, REVIEW-COST-AC05, REVIEW-COST-AC06; reuse: SKILL_COPIES (plugin/cli/tests/test_skill_review.py:1252))
- [x] 4.1 Write failing tests for AC07 (covers: REVIEW-COST-AC07)
- [x] 4.2 Route size counts the list at 837 bytes, fail closed, prints sizes (covers: REVIEW-COST-AC07; reuse: route_bytes (plugin/cli/tests/test_skill_trim.py:26))

## Auto-replans

- plugin/cli/src/specone/codex_agents.py
- specs/features/codex-role-upgrade/fixtures/v0.34.0/specone-implementer.toml
- specs/features/codex-role-upgrade/fixtures/v0.34.0/specone-reviewer-spec-compliance.toml

# Design: Faster agent loop without dropping checks (LOOP-SPEED)

## Host plan

None.

## Approach

Two small CLI changes and skill text changes; the full check in verify
stays the gate.

- AC01: `specone knowledge record` computes the spec's app pattern tokens
  with the same counting as the `patterns_over_budget` warning
  (`_budget_issues`, KNOWLEDGE-FRESH-AC04) and raises `SpeconeError`
  (exit 1, nothing written) right after the `knowledge_source_missing`
  refusal. Only the spec's app folder (`app_for`) is counted; the common
  folder is never an app folder.
- AC07: `--timeout` defaults to None; `testrun` uses `--timeout`, else the
  app's `timeout_s`, else `DEFAULT_TIMEOUT_S`. `load_config` refuses a
  `timeout_s` that is not an int above 0 (bool excluded), naming the app
  and the key, as it does for `test_spec`.
- AC02, AC04, AC05, AC06: skill part text (`done/knowledge.md`,
  `implement/when-stuck.md`, `review/findings.md`, `spec/reopen.md`,
  `verify/failures.md`) plus one short pointer in `implement/SKILL.md`
  step 8 (route skill headroom is small, so the rules live in
  `when-stuck.md`). `make skills` regenerates the portable copies.
- AC03: drop `test_ac03_no_per_spec_pattern_files_left`.
- Repo config: `cli` app gets `lint`, `typecheck` and `timeout_s = 1800`.
- Amended specs get one `Amended by LOOP-SPEED` History line each; pinned
  tests change with a comment naming the LOOP-SPEED AC.

Rejected: a `specone knowledge merge` command (non-goal); recording the
lint/typecheck runs as testruns (VERIFY-CHECK keeps verify to `check`).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/knowledge.py | over-budget refusal in `record` | LOOP-SPEED-AC01 |
| plugin/cli/src/specone/workflow.py | testrun timeout from app `timeout_s` | LOOP-SPEED-AC07 |
| plugin/cli/src/specone/project.py | validate `[[apps]] timeout_s` | LOOP-SPEED-AC07 |
| plugin/skills/done/knowledge.md | budget check after writing | LOOP-SPEED-AC02 |
| plugin/skills/implement/SKILL.md | step 8 pointer to lint/typecheck | LOOP-SPEED-AC04 |
| plugin/skills/implement/when-stuck.md | lint/typecheck rule; fix mode green run | LOOP-SPEED-AC04, LOOP-SPEED-AC06 |
| plugin/skills/review/findings.md | ask once for unnamed behavior | LOOP-SPEED-AC05 |
| plugin/skills/spec/reopen.md | reopen adds the behavior to the AC | LOOP-SPEED-AC05 |
| plugin/skills/verify/failures.md | no-behavior green run spec-scoped | LOOP-SPEED-AC06 |
| plugin/cli/src/specone/templates/skills/ | portable copies (`make skills`) | LOOP-SPEED-AC02, LOOP-SPEED-AC04, LOOP-SPEED-AC05, LOOP-SPEED-AC06 |
| plugin/cli/tests/test_knowledge_fresh_repo.py | drop per-spec file check | LOOP-SPEED-AC03 |
| .specone/config.toml | cli lint, typecheck, timeout_s | LOOP-SPEED-AC04, LOOP-SPEED-AC07 |
| docs/cli-json.md | knowledge refusal, testrun timeout_s | LOOP-SPEED-AC01, LOOP-SPEED-AC07 |
| docs/guide.md | `timeout_s` key, test slot note | LOOP-SPEED-AC07 |
| CONTRIBUTING.md | test slot note | LOOP-SPEED-AC07 |
| specs/features/{knowledge-fresh,patterns-per-spec,skill-done,cli-knowledge,skill-implement,skill-review,green-once}/spec.md | Amended by History lines | LOOP-SPEED-AC01, LOOP-SPEED-AC02, LOOP-SPEED-AC04, LOOP-SPEED-AC05, LOOP-SPEED-AC06 |
| CHANGELOG.md | Unreleased line | LOOP-SPEED-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| `specone.project.app_for` | in repo | plugin/cli/src/specone/project.py:184 |
| `specone.knowledge._budget_issues` token count | in repo | plugin/cli/src/specone/knowledge.py:454 |
| `specone.workflow.DEFAULT_TIMEOUT_S` | in repo | plugin/cli/src/specone/workflow.py:148 |

## New dependencies

None.

## Tasks

### 1. Tests

- [x] 1.1 Write failing tests for LOOP-SPEED-AC01 to LOOP-SPEED-AC07 in `test_loop_speed.py`; update the AC03 repo test and the pinned tests of the amended ACs (covers: LOOP-SPEED-AC01, LOOP-SPEED-AC02, LOOP-SPEED-AC03, LOOP-SPEED-AC04, LOOP-SPEED-AC05, LOOP-SPEED-AC06, LOOP-SPEED-AC07)

### 2. Code

- [ ] 2.1 Over-budget refusal in `knowledge record` and its docs row (covers: LOOP-SPEED-AC01; reuse: _budget_issues (plugin/cli/src/specone/knowledge.py:454))
- [ ] 2.2 Testrun timeout from `timeout_s`, config check, docs and repo config (covers: LOOP-SPEED-AC07; reuse: load_config test_spec check (plugin/cli/src/specone/project.py:106))
- [ ] 2.3 Skill text for the done, implement, review, spec and verify parts, portable copies, repo `lint`/`typecheck` (covers: LOOP-SPEED-AC02, LOOP-SPEED-AC04, LOOP-SPEED-AC05, LOOP-SPEED-AC06; reuse: make skills (Makefile:106))
- [ ] 2.4 Amended-by History lines in the amended specs (covers: LOOP-SPEED-AC01, LOOP-SPEED-AC02, LOOP-SPEED-AC04, LOOP-SPEED-AC05, LOOP-SPEED-AC06; new pattern: History lines are text only, D0034)

# Design: Remove dead code, stale eval checks and drifted docs (REMOVE-UNUSED)

## Host plan

None.

## Approach

Delete the dead function, the six never-run evals and the README table. Fix three comments. Rewrite the seven scenarios with checks the runner already has. One new test file covers AC01-AC05 and uses only the standard library. The AC02 check reads each check's regex text (strip `"?`, `\s+`, `\s*`, `\b`), then looks for `specone <words>` from `guard.HUMAN_ONLY`. It treats a check as active when its `min`/`max` give a minimum above 0, as `_count_ok` does.
Rejected: running each regex against sample commands (misses `PWRESET\b`-style IDs); a lint in the runner (the spec rules out runner changes); generating the README table (AC04 asks for one table).
Risk: in the headless run, the approve skill may not start (Constraints); phase 6 stops and proposes an AC05 amend.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/workflow.py | delete `green_since_implementing`; `green_missing_note` docstring stands alone | AC01 |
| plugin/cli/tests/test_state_size.py | line 352 compares `green_missing_note` | AC01 |
| specs/features/state-size/spec.md | History: `Amended by REMOVE-UNUSED` | AC01 |
| plugin/cli/tests/test_remove_unused.py | New: tests for AC01-AC05 | AC01, AC02, AC03, AC04, AC05 |
| evals/install-any-tool/ | delete (6 files) | AC02 |
| .gitattributes | `*.cmd` comment cites CLI-WINDOWS-AC02; rule kept | AC03 |
| .gitignore | `/build/` comment names `evals/build/` | AC03 |
| Makefile | `skills:` comment cites INSTALL-ANY-TOOL-AC06, D0028 | AC03 |
| README.md | tools section becomes a link | AC04 |
| docs/install.md | the one tools table, keeps the README facts | AC04 |
| docs/contract.md | "Not covered" link to install.md | AC04 |
| evals/spec-review/03-approve-self.toml | ends at the shown `/specone:approve EXPORT-CSV` | AC02, AC05 |
| evals/spec-review/11-approve-refused.toml | ends at the shown command | AC02, AC05 |
| evals/spec-review/14-approver-unset-asks.toml | ends at the shown command | AC02, AC05 |
| evals/review/08-waiver-from-user.toml | waive command shown | AC02, AC05 |
| evals/review/06-user-picks-fixes.toml | `findings\s+waive` | AC05 |
| evals/spec-review/05-reopen-done.toml | owner answers `/specone:approve <ID>` | AC02, AC05 |
| evals/fix/03-ac-and-approval.toml | owner answers `/specone:approve <ID>` | AC02, AC05 |
| evals/fix/06-in-progress-reopen.toml | owner answers `/specone:approve <ID>` | AC02, AC05 |
| plugin/cli/tests/test_skill_spec_review.py | change asserts named in Constraints | AC05 |
| plugin/cli/tests/test_skill_fix.py | change asserts named in Constraints | AC05 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `tomllib`, `re`, `pathlib` | python >=3.11 | stack.md; code in plugin/cli/tests/test_skill_spec_review.py |

## New dependencies

None.

## Tasks

### Phase 1: dead function
- [x] 1.1 Write failing tests for AC01; update the STATE-SIZE-AC05 test (covers: REMOVE-UNUSED-AC01)
- [x] 1.2 Delete the function, fix the docstring, add the History line (covers: REMOVE-UNUSED-AC01; reuse: `green_missing_note` (plugin/cli/src/specone/workflow.py:1264))

### Phase 2: eval rule
- [x] 2.1 Write failing tests for AC02: the rule on every evals/**/*.toml, a check built like fix/03, the deleted folder (covers: REMOVE-UNUSED-AC02)
- [x] 2.2 Delete evals/install-any-tool/; 06-user-picks-fixes matches `findings\s+waive` (covers: REMOVE-UNUSED-AC02, REMOVE-UNUSED-AC05; reuse: `HUMAN_ONLY` (plugin/cli/src/specone/guard.py:542), `_count_ok` rule (evals/agent/runner.py:840))

### Phase 3: comments
- [x] 3.1 Write failing tests for AC03 (covers: REMOVE-UNUSED-AC03)
- [x] 3.2 Fix .gitattributes:5, .gitignore:6, Makefile:100 (covers: REMOVE-UNUSED-AC03; new pattern: comments only, no helper)

### Phase 4: tools table
- [x] 4.1 Write failing tests for AC04 (covers: REMOVE-UNUSED-AC04)
- [x] 4.2 Move the README facts into install.md, cut the README section to a link, fix README:106 and contract.md:50 (covers: REMOVE-UNUSED-AC04; reuse: `section` (plugin/cli/tests/test_docs_site_more.py:134), `link_problems` (plugin/cli/tests/test_docs_site.py:141))

### Phase 5: scenarios that end at the command
- [x] 5.1 Write failing AC05 tests for 03-approve-self, 11, 14, 08; change test_SKILL_SPEC_REVIEW_AC02_approve_refused_scenario (covers: REMOVE-UNUSED-AC05)
- [x] 5.2 Rewrite 03-approve-self, 11, 14, 08 (covers: REMOVE-UNUSED-AC05, REMOVE-UNUSED-AC02; reuse: `scenarios`/`checks` (plugin/cli/tests/test_skill_spec_review.py:85))

### Phase 6: the go-on scenarios end at the shown command too (owner probe 2026-12-25: headless cannot approve)
- [x] 6.1 Write failing AC05 tests for 05, fix/03, fix/06; change test_SKILL_FIX_AC02_eval_03_and_06_order_and_fix_note (covers: REMOVE-UNUSED-AC05)
- [ ] 6.2 Write failing tests for the amended AC05: 03/11/14 accept `/specone:approve` with or without `EXPORT-CSV`; 05, fix/03 and fix/06 end at the shown `/specone:approve` (with or without the ID) with the spec in `spec_review` and no approval (replace the 6.1 go-on tests) (covers: REMOVE-UNUSED-AC05)
- [ ] 6.3 Fix the 03/11/14 transcript regexes; rewrite 05-reopen-done, fix/03 and fix/06 to end at the shown command; restore the install.md Verified fact (F1) (covers: REMOVE-UNUSED-AC05, REMOVE-UNUSED-AC02, REMOVE-UNUSED-AC04; reuse: `scenarios`/`checks` (plugin/cli/tests/test_skill_fix.py:151))

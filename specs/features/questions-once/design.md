# Design: Ship the question rules once, not in every skill (QUESTIONS-ONCE)

## Host plan

None.

## Approach

Keep `plugin/skills/spec/questions.md` as the one rule file. Delete the other
eight copies and point each asking file at it: plugin skills name
`${CLAUDE_PLUGIN_ROOT}/skills/spec/questions.md`; the portable render in
`plugin/cli/src/specone/tools.py` rewrites that reference to `../specone-spec/questions.md`
for the `specone-*` copies, so `make skills` writes one copy in
`specone-spec/`. Init already writes every `specone-*` skill together; a test
proves the link resolves after `specone init --tools codex`. Rejected: a
`_shared/` skill folder (a folder with no SKILL.md in `skills/` may fail
`plugin validate`); rendering copies at install time (out of scope).

## Tasks

- [ ] T1 one rule file and links in both trees, CLEAR-QUESTIONS-AC01 test and History line (QUESTIONS-ONCE-AC01); reuse: dist.py portable render
- [ ] T2 init link test and plugin validate (QUESTIONS-ONCE-AC02); reuse: tests.support make_project and run_cli
- [ ] T3 dist under budget (QUESTIONS-ONCE-AC03); reuse: dist.py size check and DIST-SIZE tests

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/skills/{fix,security,init,implement,plan,review,verify,done}/questions.md | deleted | AC01 |
| plugin/skills/**/*.md | point to the one file | AC01 |
| plugin/cli/src/specone/tools.py | rewrite the reference for portable copies (`make skills` calls it) | AC01 |
| plugin/cli/src/specone/templates/skills/specone-*/ | regenerated | AC01 |
| plugin/cli/tests/test_questions_once.py | New | AC01, AC02, AC03 |
| plugin/cli/tests/test_clear_questions.py | one-file form | AC01 |
| specs/features/clear-questions/spec.md | Amended by QUESTIONS-ONCE | AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Claude Code skills, `${CLAUDE_PLUGIN_ROOT}` | current | https://code.claude.com/docs/en/skills, read 2026-12-27 |

# Change note: Ship the question rules once, not in every skill (QUESTIONS-ONCE)

- Type: feature
- Date: 2026-12-27
- Spec: `specs/features/questions-once/spec.md`
- Commit range: a156a05a82930084cfcc41f75c040c322209ba11..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 1, fixed 0, waived 0.

## What changed

- The question rules now live in one file per skill tree: `plugin/skills/spec/questions.md` in the plugin and `specone-spec/questions.md` in the portable copies. The eight other asking skills no longer carry their own copy.
- Plugin skills name `${CLAUDE_PLUGIN_ROOT}/skills/spec/questions.md`; the copies `make skills` and `specone init` write link `../specone-spec/questions.md`, so the rules are found wherever the skills are installed.
- The dist is back under its 2250 KB budget.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| QUESTIONS-ONCE-AC01 One question-rules file per skill tree | new | `plugin/cli/tests/test_questions_once.py`, `plugin/cli/tests/test_clear_questions.py`, `plugin/cli/tests/test_owner_input_skills.py`, `plugin/cli/tests/test_skill_secure.py` |
| QUESTIONS-ONCE-AC02 The link works wherever skills are installed | new | `plugin/cli/tests/test_questions_once.py` |
| QUESTIONS-ONCE-AC03 The dist is back under its budget | new | `plugin/cli/tests/test_questions_once.py` |

## Decisions made during the work

- Owner (2026-12-27): forced the move from `implementing` to `reviewing` ("red ran in build tracks, not recorded; green recorded"): the red run happened in the build worktree and was not recorded on the integration branch.
- The link rewrite for the copies is in `plugin/cli/src/specone/tools.py` (`_sibling_links`), not `scripts/dist.py` as the design said; nit F1 stays open.
- No waived findings.

## Follow-ups

- None.

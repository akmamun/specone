feat(QUESTIONS-ONCE): ship the question rules once, not in every skill

## What changed

- The question rules now live in one file per skill tree: `plugin/skills/spec/questions.md` in the plugin and `specone-spec/questions.md` in the portable copies. The eight other asking skills no longer carry their own copy.
- Plugin skills name `${CLAUDE_PLUGIN_ROOT}/skills/spec/questions.md`; the copies `make skills` and `specone init` write link `../specone-spec/questions.md`, so the rules are found wherever the skills are installed.
- The dist is back under its 2250 KB budget.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| QUESTIONS-ONCE-AC01 | One question-rules file per skill tree | plugin/cli/tests/test_questions_once.py, plugin/cli/tests/test_clear_questions.py, plugin/cli/tests/test_owner_input_skills.py, plugin/cli/tests/test_skill_secure.py |
| QUESTIONS-ONCE-AC02 | The link works wherever skills are installed | plugin/cli/tests/test_questions_once.py |
| QUESTIONS-ONCE-AC03 | The dist is back under its budget | plugin/cli/tests/test_questions_once.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | not recorded on this branch (ran in the build worktree; owner forced the move to `reviewing`) | - | - |
| green | `PYTHONPATH=src ~/coding_agent/.venv/bin/python -m unittest tests.test_questions_once` | 0 | 2026-12-27T11:05:27Z |

Verify: `make -C ../.. check` passed (exit 0) at 2026-12-27T11:38:26Z.

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 1, fixed 0, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-questions-once.md](changes/2026-12-27-questions-once.md)

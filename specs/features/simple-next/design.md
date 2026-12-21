# Design: The next step is one short command (SIMPLE-NEXT)

## Host plan

None.

## Approach

Two independent tracks with disjoint files, built in parallel in separate git worktrees and merged after both are green:

- Track A (AC01, CLI): `next_text` in `plugin/cli/src/specone/context.py` keeps the human-only early return (`you run:`), and otherwise prints `run: <command>`, or `run: <cli_command>` when `command` is null, or only the reason when both are null. The `cli:` line and the "(Claude Code; other tools: ...)" note go. `--json` is untouched. The tests that pinned the old text follow it: `test_human_next_step.py` (HUMAN-NEXT-STEP-AC01 "other steps") and `test_context.py` (the CLI-CONTEXT-AC03 text test), each with a History line on its spec.
- Track B (AC02, skills): the "Tell the human the next step" section of the six user-facing skills gets one sentence: at most one command per reply, the next one in a later reply, batched questions (D0023) still allowed. Portable copies via `make skills`. The SKILL-TRIM budget (183 bytes left on the route) binds the spec skill: the sentence is short and may replace words in the same section.

Rejected: plain `specone` instead of the launcher (owner 2026-12-22: keep the launcher); a terminal-runnable CLI command for AI steps (owner: `/specone:spec <ID>`).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/context.py | `next_text`: one command line | SIMPLE-NEXT-AC01 |
| plugin/cli/tests/test_simple_next.py | AC01 tests | SIMPLE-NEXT-AC01 |
| plugin/cli/tests/test_simple_next_skills.py | AC02 tests (own file, so the two tracks never edit one file) | SIMPLE-NEXT-AC02 |
| plugin/cli/tests/test_human_next_step.py | AC01 "other steps" test follows the new text | SIMPLE-NEXT-AC01 |
| plugin/cli/tests/test_context.py | AC03 text test follows the new text | SIMPLE-NEXT-AC01 |
| specs/features/human-next-step/spec.md | History line | SIMPLE-NEXT-AC01 |
| specs/features/cli-context/spec.md | History line | SIMPLE-NEXT-AC01 |
| plugin/skills/{spec,fix,status,help,init,security}/SKILL.md | One-command-per-reply sentence | SIMPLE-NEXT-AC02 |
| plugin/cli/src/specone/templates/skills/specone-*/SKILL.md | Regenerated copies | SIMPLE-NEXT-AC02 |

## New dependencies

None.

## Tasks

- [x] 1.1 Test: AC01 text cases in `plugin/cli/tests/test_simple_next.py` (covers: SIMPLE-NEXT-AC01; reuse: `payload` (plugin/cli/tests/test_human_next_step.py:31))
- [x] 1.2 Code: `next_text` and the two older text tests with History lines (covers: SIMPLE-NEXT-AC01; reuse: `HUMAN_ONLY_ACTIONS` (plugin/cli/src/specone/context.py:1746))
- [x] 2.1 Test: AC02 sentence in the six skills and copies, in `plugin/cli/tests/test_simple_next_skills.py` (covers: SIMPLE-NEXT-AC02; reuse: `skill_texts` (plugin/cli/tests/test_human_next_step.py:23))
- [x] 2.2 Code: the skill sentence and `make skills` (covers: SIMPLE-NEXT-AC02; new pattern: none, one sentence)

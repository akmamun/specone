# Design: A human step is shown as one copy-ready command (HUMAN-NEXT-STEP)

## Host plan

None.

## Approach

`next_text` returns early for the human-only actions (the same three as the
`GROUPS` tuple in `context.py`) with the reason and one `you run:` line; the
JSON payload is untouched. Each user-facing skill gets one short section,
"Tell the human the next step", appended to its `SKILL.md`; the portable
copies are regenerated with `make skills` so they stay identical. One test
file reads the text in all twelve copies. Rejected: a new CLI flag (the
payload is a stable contract).

Fix (AC04): the shared "Find the CLI" line becomes one sentence: "Write that path out in full in commands you run, never in a variable; show the user the `cli_command` from `specone next`, not this path." It stays short for the SKILL-TRIM budget and names no `specone approve` (SKILL-SECURE-AC01). All eleven skills, copies regenerated.

Risks: the section must not clash with the shared "Find the CLI" block
(PLUGIN-BASE); it is a separate section, so the block is unchanged.

## Files to change

| File | Change | ACs |
|---|---|---|
| `plugin/cli/src/specone/context.py` | `HUMAN_ONLY_ACTIONS`, early return in `next_text` | HUMAN-NEXT-STEP-AC01 |
| `plugin/skills/{spec,fix,status,help,init,security}/SKILL.md` | New section | HUMAN-NEXT-STEP-AC02, HUMAN-NEXT-STEP-AC03 |
| `plugin/cli/src/specone/templates/skills/specone-{spec,fix,status,help,init,security}/SKILL.md` | Regenerated copies | HUMAN-NEXT-STEP-AC02, HUMAN-NEXT-STEP-AC03 |
| `plugin/cli/tests/test_human_next_step.py` | Tests | HUMAN-NEXT-STEP-AC01, HUMAN-NEXT-STEP-AC02, HUMAN-NEXT-STEP-AC03, HUMAN-NEXT-STEP-AC04 |
| `plugin/skills/*/SKILL.md` (all 11) | "Find the CLI": the full path is for commands the agent runs; a shown command is the `cli_command` | HUMAN-NEXT-STEP-AC04 |
| `plugin/cli/src/specone/templates/skills/specone-*/SKILL.md` (all 11) | Regenerated copies (`make skills`) | HUMAN-NEXT-STEP-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| `unittest`, `re`, `pathlib` | Python 3.11+ stdlib | existing tests |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests, then the `next_text` change and the skill section with regenerated copies (covers: HUMAN-NEXT-STEP-AC01, HUMAN-NEXT-STEP-AC02, HUMAN-NEXT-STEP-AC03; reuse: `GROUPS` (plugin/cli/src/specone/context.py:833))
- [x] 2.1 Test: AC04 sentence in all 22 skill copies (covers: HUMAN-NEXT-STEP-AC04; new pattern: loops over all eleven skills, `skill_texts` covers only the six user skills)
- [x] 2.2 Change the "Find the CLI" line in the 11 skills, regenerate the copies (covers: HUMAN-NEXT-STEP-AC04; new pattern: none, one sentence)

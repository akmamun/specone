# Change note: A human step is shown as one copy-ready command (HUMAN-NEXT-STEP)

- Spec: specs/features/human-next-step/spec.md
- Date: 2026-12-22
- Type: fix
- Commits: b1c3f0ef..HEAD on fix/human-next-step

## What changed

- HUMAN-NEXT-STEP-AC04: the "Find the CLI" block of all eleven skills (and their portable copies) now says in one sentence: "Write that path out in full in commands you run, never in a variable; show the user the `cli_command` from `specone next`, not this path."
- The HUMAN-COMMANDS constraint that quoted the old sentence follows the new wording (History line; meaning unchanged).

## Why

An agent showed the owner `! <full plugin path>/cli/bin/specone approve <ID>`, and Claude Code's prompt suggestion copied it: the old line "Write that path out in full in every command" read as covering shown commands too, and the rule to show the short `cli_command` sat in another section.

## Review

4 findings (1 minor, 3 nit), all fixed, none waived: "instead" was ambiguous (now "not this path"), plan wording and reuse claim, and the HUMAN-COMMANDS quote. The sentence stays within the SKILL-TRIM budget and names no `specone approve` (SKILL-SECURE-AC01).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| HUMAN-NEXT-STEP-AC04 | The full CLI path is only for the agent's own commands | plugin/cli/tests/test_human_next_step.py |

## Runs

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T18:28:16Z |
| green | `make -C ../.. test` | 2 | 2026-12-21T18:32:31Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T18:42:43Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T18:48:53Z |

The first green run failed on the skill size budget and on the security skill naming `specone approve`; the sentence was shortened.

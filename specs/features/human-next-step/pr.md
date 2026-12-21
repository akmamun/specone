fix(HUMAN-NEXT-STEP): the full CLI path is only for the agent's own commands

## What changed

- All eleven skills and their portable copies: "Write that path out in full in commands you run, never in a variable; show the user the `cli_command` from `specone next`, not this path." An agent no longer shows the owner its own full plugin path as the command to type.
- HUMAN-COMMANDS constraint wording follows (History line).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| HUMAN-NEXT-STEP-AC04 | The full CLI path is only for the agent's own commands | plugin/cli/tests/test_human_next_step.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T18:28:16Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T18:48:53Z |

## Review

4 findings: 1 minor, 3 nit (spec-compliance 4). Open 0, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-human-next-step.md](changes/2026-12-22-human-next-step.md)

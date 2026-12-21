feat(SIMPLE-NEXT): the next step is one short command

## What changed

- `specone next` prints the reason and one command line (`you run:` for the owner's step, else `run: /specone:spec <ID>`); no `cli:` line; `--json` unchanged.
- Skills ask for at most one command per reply, in the closing `Next:` line, so Claude Code can fill the prompt.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SIMPLE-NEXT-AC01 | next prints one command line | plugin/cli/tests/test_simple_next.py |
| SIMPLE-NEXT-AC02 | Skills ask for one command per reply | plugin/cli/tests/test_simple_next_skills.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T19:24:19Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T19:28:22Z |

## Review

Review: no findings

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-simple-next.md](changes/2026-12-22-simple-next.md)

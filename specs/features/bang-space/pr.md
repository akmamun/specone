feat(BANG-SPACE): The owner-step hint says no space before the !

## What changed

- The hint line above a `!` owner command in the copied `specone-*` skills now also says "Put no space before the `!`." (the spec questions part and the status skill, with their portable copies).
- `docs/troubleshooting.md`, "My approve command went to the chat", now says that in Claude Code, the local Codex CLI and Copilot CLI, `!` must be the very first character of the prompt line, or the line goes to the chat as a message.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| BANG-SPACE-AC01 | The hint says no space before the `!` | plugin/cli/tests/test_owner_input_skills.py |
| BANG-SPACE-AC02 | Troubleshooting names the leading space | plugin/cli/tests/test_owner_input_skills.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=BANG-SPACE` | 2 | 2026-12-27T13:27:18Z |
| green | `make -C ../.. test-spec SPEC=BANG-SPACE` | 0 | 2026-12-27T13:30:47Z |

## Review

Review: no findings.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-bang-space.md](changes/2026-12-27-bang-space.md)

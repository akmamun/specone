# Change note: The owner-step hint says no space before the ! (BANG-SPACE)

- Type: feature
- Date: 2026-12-27
- Spec: `specs/features/bang-space/spec.md`
- Commit range: a156a05a..HEAD
- Review: no findings.

## What changed

- The hint line above a `!` owner command in the copied `specone-*` skills now also says "Put no space before the `!`." (the spec questions part and the status skill, with their portable copies).
- `docs/troubleshooting.md`, "My approve command went to the chat", now says that in Claude Code, the local Codex CLI and Copilot CLI, `!` must be the very first character of the prompt line, or the line goes to the chat as a message.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| BANG-SPACE-AC01 | changed | plugin/cli/tests/test_owner_input_skills.py |
| BANG-SPACE-AC02 | new | plugin/cli/tests/test_owner_input_skills.py |

## Decisions made during the work

- Amends OWNER-INPUT-AC01 and AC07 by an `Amended by BANG-SPACE` History line; no AC text changed.
- The OWNER-INPUT test constant for the old line is named `OLD_HINT_LINE`, so TEST-HYGIENE-AC03 sees no made-up AC ID.

## Follow-ups

- None.

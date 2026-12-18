fix(NEXT-HINT): continue approved Codex builds without resume prompts

## What changed

Codex continues an approved spec or fix through the selected lane.
Progress updates omit resume commands. A paused run keeps the same spec ID.
Human decisions, changed criteria and blockers still stop the run.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| NEXT-HINT-AC01 | Show a command only when control returns to the user | `plugin/cli/tests/test_next_hint.py` |

## Red and green

- red `make -C ../.. test` exited 2 at 2026-12-18T00:56:07Z (135.939s).
- green `make -C ../.. test` exited 0 at 2026-12-18T01:02:05Z (125.954s).
- verify `make -C ../.. check` exited 0 at 2026-12-18T01:04:28Z (154.943s).

## Review

Review: no findings

## Waivers

Waivers: none

## Change note

[Command handoffs](changes/2026-12-18-next-hint.md)

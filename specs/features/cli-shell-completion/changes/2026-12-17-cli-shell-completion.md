# Change note: Tool-specific shell completion guidance (CLI-SHELL-COMPLETION)

- Type: feature
- Date: 2026-12-17
- Spec: `specs/features/cli-shell-completion/spec.md`
- Commit range: b2858ff..d968503

## What changed

When you select Codex or Copilot, `specone init` shows the shell completion command for each selected tool.
Replace `<shell>` with your shell name, then save or source the script the command prints.
JSON clients receive the same commands in `completion_guidance`. Specone leaves shell setup to you.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CLI-SHELL-COMPLETION-AC01 | new | `plugin/cli/tests/test_init.py` |
| CLI-SHELL-COMPLETION-AC02 | new | `plugin/cli/tests/test_init.py` |
| CLI-SHELL-COMPLETION-AC03 | new | `plugin/cli/tests/test_init.py` |
| CLI-SHELL-COMPLETION-AC04 | new | `plugin/cli/tests/test_init.py` |

## Decisions made during the work

Use the effective tool selection for both output formats. No waivers or forced moves.

## Follow-ups

The branch also restores the Codex spec missing from the release candidate.

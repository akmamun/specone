feat(CLI-SHELL-COMPLETION): show native shell completion commands during init

## What changed

When you select Codex or Copilot, `specone init` shows the shell completion command for each selected tool.
Replace `<shell>` with your shell name, then save or source the script the command prints.
JSON clients receive the same commands in `completion_guidance`. Specone leaves shell setup to you.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLI-SHELL-COMPLETION-AC01 | Show selected tools' native guidance | `plugin/cli/tests/test_init.py` |
| CLI-SHELL-COMPLETION-AC02 | Include guidance in JSON | `plugin/cli/tests/test_init.py` |
| CLI-SHELL-COMPLETION-AC03 | Respect the selected tool set | `plugin/cli/tests/test_init.py` |
| CLI-SHELL-COMPLETION-AC04 | Leave shell setup under user control | `plugin/cli/tests/test_init.py` |

## Red and green

- red at 2026-12-17T00:45:24Z ran `make -C ../.. test` with exit 2 in 148.809s.
- green at 2026-12-17T00:48:20Z ran `make -C ../.. test` with exit 2 in 151.556s.
- green at 2026-12-17T00:51:03Z ran `make -C ../.. test` with exit 2 in 153.194s.
- green at 2026-12-17T00:53:43Z ran `make -C ../.. test` with exit 0 in 147.993s.
- verify at 2026-12-17T01:02:13Z ran `make -C ../.. check` with exit 0 in 179.201s.

The first green attempt exposed missing CODEX-SIMPLE spec files. A later retry encountered a temporary Git directory cleanup error.

## Review

No findings.

## Waivers

None.

## Change note

[Shell completion](changes/2026-12-17-cli-shell-completion.md)

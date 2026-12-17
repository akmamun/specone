feat(CODEX-COMMAND-DISCOVERY): simplify Codex commands in v0.26.1

## What changed

Codex shows a single dollar sign before each chat skill. Use `$specone-help` for
common tasks and `$specone-help all` for the full inventory. The latter asks
for the next step and grouped CLI help in parallel. Specific requests use the
project launcher and keep human approval gates.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CODEX-COMMAND-DISCOVERY-AC01 | Keep common help short | `plugin/cli/tests/test_codex_command_discovery.py` |
| CODEX-COMMAND-DISCOVERY-AC02 | Show the complete CLI command inventory | `plugin/cli/tests/test_codex_command_discovery.py` |
| CODEX-COMMAND-DISCOVERY-AC03 | Use less common commands safely | `plugin/cli/tests/test_codex_command_discovery.py` |

## Red and green

- red `make -C ../.. test` exited 2 at 2026-12-17T11:42:24Z (144.551s).
- green `make -C ../.. test` exited 0 at 2026-12-17T11:45:14Z (144.928s).

## Review

Review: no findings

## Waivers

Waivers: none

## Change note

[Command discovery](changes/2026-12-17-codex-command-discovery.md)

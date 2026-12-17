# Change note: Discover and use every Specone CLI command in Codex (CODEX-COMMAND-DISCOVERY)

- Type: feature
- Date: 2026-12-17
- Spec: `specs/features/codex-command-discovery/spec.md`
- Commit range: 0e564415..7107064e

## What changed

Codex shows a single dollar sign before each chat skill. Use `$specone-help` for
common tasks and `$specone-help all` for the full inventory. The latter asks
for the next step and grouped CLI help in parallel. Specific requests use the
project launcher and keep human approval gates.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CODEX-COMMAND-DISCOVERY-AC01 | new | `plugin/cli/tests/test_codex_command_discovery.py` |
| CODEX-COMMAND-DISCOVERY-AC02 | new | `plugin/cli/tests/test_codex_command_discovery.py` |
| CODEX-COMMAND-DISCOVERY-AC03 | new | `plugin/cli/tests/test_codex_command_discovery.py` |

## Decisions made during the work

Use the installed CLI inventory to avoid a second command list. No dependencies or waivers.

## Follow-ups

Measure live Codex usage separately from the template and CLI checks.

---
id: INIT-TEST-COMMAND
title: init checks the real program of a test command
status: active
owner: akmamun
app: cli
code:
  - plugin/cli/src/specone/init.py
  - docs/cli-json.md
tests: []
depends_on: []
last_reviewed: 2026-12-19
---

# init checks the real program of a test command

## Purpose

`specone init` warns `test_command_not_found` when an app's test command names a program that is not on PATH. For a command that starts with environment settings, such as `PYTHONPATH=src python3 -m unittest`, it took `PYTHONPATH=src` as the program, so the warning was always wrong; it must check the first real program instead.

## Users and scenarios

- A developer runs `specone init` in a project whose test command sets an environment variable first; they see no false warning.

## Requirements

- When a test command starts with one or more `NAME=value` words, the system shall check the first word after them as the program.

## Acceptance criteria

### INIT-TEST-COMMAND-AC01: Leading environment settings are not the program

- **Given** an app whose test command is `PYTHONPATH=src FOO=1 <program> -m unittest`
- **When** `specone init` plans the setup
- **Then** there is no `test_command_not_found` warning when `<program>` is on PATH; when `<program>` is not on PATH, the warning names `<program>` (not `PYTHONPATH=src`); and a command made only of `NAME=value` words gets no warning

## Constraints and non-goals

- A `NAME=value` word is a shell variable name (a letter or `_`, then letters, digits or `_`) followed by `=`; other words are never skipped.
- No other shell parsing (no `env`, `sudo` or subshell handling).

## Glossary

## Open questions

## History

- 2026-12-19: Created (fix: `init` warned `test_command_not_found` for `PYTHONPATH=src python3 -m unittest`).
- 2026-12-19: Done (quick lane); change note changes/2026-12-19-init-test-command.md.

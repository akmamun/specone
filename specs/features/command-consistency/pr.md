feat(COMMAND-CONSISTENCY): Every command shown to the user has one form per tool; fewer repeated calls

## What changed

- One command form per tool: `/specone:<name>` in Claude Code
  (`/specone-<name>` for copied skills), `$specone-<name>` in Codex, the
  skill `specone-<name>` in other tools, `specone ...` in a terminal.
  `specone init`, `specone --help` and every portable skill use it.
- `/specone:help` starts with the reason and ends with one `Next:` line.
- CLI messages name the step you take: a stale approval of an active spec
  says `run: <spec skill> <ID>`; the no-config error and the upgrade reason
  name the skill, or `specone init` in a terminal; `specone adopt` ends with
  `next: specone validate --require-tests <IDs>`.
- `specone --help`, help, README and docs/install.md share three groups:
  "you use", "you decide", "used by the skills".
- Done makes one `specone context` call where it made four; verify, spec and
  status reuse data they already have.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| COMMAND-CONSISTENCY-AC01 | Help ends with one Next line | `plugin/cli/tests/test_command_consistency_skills.py`, `plugin/cli/tests/test_skill_help.py`, `evals/help/02-first-line-next.toml`, `evals/help/04-returning-user.toml` |
| COMMAND-CONSISTENCY-AC02 | One skill name per tool | `plugin/cli/tests/test_command_consistency_cli.py`, `plugin/cli/tests/test_command_consistency_skills.py`, `plugin/cli/tests/test_init.py` |
| COMMAND-CONSISTENCY-AC03 | CLI messages name the step the user takes | `plugin/cli/tests/test_command_consistency_cli.py`, `plugin/cli/tests/test_adopt.py`, `plugin/cli/tests/test_human_next_step.py`, `plugin/cli/tests/test_simple_next.py` |
| COMMAND-CONSISTENCY-AC04 | CLI help and docs agree | `plugin/cli/tests/test_command_consistency_cli.py`, `plugin/cli/tests/test_command_consistency_skills.py`, `plugin/cli/tests/test_cli_core.py` |
| COMMAND-CONSISTENCY-AC05 | Skills make no repeated CLI calls | `plugin/cli/tests/test_command_consistency_cli.py`, `plugin/cli/tests/test_command_consistency_skills.py`, `plugin/cli/tests/test_context_trim.py`, `plugin/cli/tests/test_host_superpowers.py`, `plugin/cli/tests/test_skill_build.py`, `plugin/cli/tests/test_skill_done.py` |

## Red and green

| Phase | Command | Exit code | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` (in `plugin/cli`) | 2 | 2026-12-22 05:21:34 |
| green | `make -C ../.. test` (in `plugin/cli`) | 0 | 2026-12-22 08:42:58 |

## Review

- By severity: minor 1, nit 1
- By lens: spec-compliance 2
- Open 0, fixed 2, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-command-consistency.md](changes/2026-12-22-command-consistency.md)

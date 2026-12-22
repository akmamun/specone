# Change note: Every command shown to the user has one form per tool; fewer repeated calls (COMMAND-CONSISTENCY)

- Type: feature
- Date: 2026-12-22
- Spec: `specs/features/command-consistency/spec.md`
- Commit range: ed168da3c32ddb10376c7846316854f0225dcba8..HEAD

## What changed

- Every command shown to you has one form per tool: `/specone:<name>` in
  Claude Code (`/specone-<name>` for copied skills), `$specone-<name>` in
  Codex, the skill `specone-<name>` in other tools, and `specone ...` in a
  terminal. `specone init` and `specone --help` name each form once; no
  output says "skill specone-spec in codex" any more.
- `/specone:help` starts with the reason and ends with exactly one `Next:`
  line, so Claude Code can fill your prompt. For an owner step it is the
  slash command in Claude Code and the plain terminal command elsewhere.
- CLI messages name the step you take: a stale approval of an active spec
  says `run: <spec skill> <ID>` (the agent sends it back for approval); a
  missing config says to start with the spec skill, or `specone init` in a
  terminal; the upgrade reason names the init skill. `specone adopt` ends
  with `next: specone validate --require-tests <IDs>`, with no launcher
  path.
- `specone --help` groups commands into "you use", "you decide" and "used
  by the skills"; help, README and docs/install.md list the same groups and
  say the same update and prompt-suggestion sentences.
- Skills make fewer CLI calls: done reads state, lane and trace from one
  `specone context` call where it made four; verify and spec reuse the
  context they already have; status runs `specone trace` once for all
  specs.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| COMMAND-CONSISTENCY-AC01 Help ends with one Next line | new | `plugin/cli/tests/test_command_consistency_skills.py`, `plugin/cli/tests/test_skill_help.py`, `evals/help/02-first-line-next.toml`, `evals/help/04-returning-user.toml` |
| COMMAND-CONSISTENCY-AC02 One skill name per tool | new | `plugin/cli/tests/test_command_consistency_cli.py`, `plugin/cli/tests/test_command_consistency_skills.py`, `plugin/cli/tests/test_init.py` |
| COMMAND-CONSISTENCY-AC03 CLI messages name the step the user takes | new | `plugin/cli/tests/test_command_consistency_cli.py`, `plugin/cli/tests/test_adopt.py`, `plugin/cli/tests/test_human_next_step.py`, `plugin/cli/tests/test_simple_next.py` |
| COMMAND-CONSISTENCY-AC04 CLI help and docs agree | new | `plugin/cli/tests/test_command_consistency_cli.py`, `plugin/cli/tests/test_command_consistency_skills.py`, `plugin/cli/tests/test_cli_core.py` |
| COMMAND-CONSISTENCY-AC05 Skills make no repeated CLI calls | new | `plugin/cli/tests/test_command_consistency_cli.py`, `plugin/cli/tests/test_command_consistency_skills.py`, `plugin/cli/tests/test_context_trim.py`, `plugin/cli/tests/test_host_superpowers.py`, `plugin/cli/tests/test_skill_build.py`, `plugin/cli/tests/test_skill_done.py` |

## Decisions made during the work

- Spec review (owner, 2026-12-22): the no-config error points to the spec
  skill; each portable skill rewrites the command form (the CLI keeps one
  `command`); the adopt step keeps `specone adopt` (there is no adopt
  skill); CI and test speed-ups moved to CI-DEDUP.
- AC01 amended (owner, 2026-12-22): outside Claude Code an owner step ends
  help with the bare terminal `cli_command`, as in every other skill;
  re-approved, then a new red run.
- AC03 amended (owner, 2026-12-22, verify spec sync): the AC now names
  behavior the code already had; re-approved, no behavior change.
- Amends earlier ACs, each with a History line: CLI-CORE-AC05,
  SKILL-HELP-AC01, PLUGIN-BASE, CLI-CONTEXT-AC02, SIMPLE-NEXT-AC01 and
  HUMAN-NEXT-STEP.
- No waived findings and no forced moves.

## Follow-ups

- None.

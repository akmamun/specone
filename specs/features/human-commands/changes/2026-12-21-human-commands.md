# Change note: Short human commands: git name default and no full CLI path (HUMAN-COMMANDS)

- Type: feature
- Date: 2026-12-21
- Spec: `specs/features/human-commands/spec.md`
- Commit range: 75e250e3..HEAD

## What changed

- `specone findings waive` and `specone findings accept` no longer need
  `--by`: a missing or blank `--by` takes the trimmed `git config user.name`,
  as `specone approve` does. With no usable git name (unset, only spaces, no
  git repository, git not found) the command exits 2 and names `--by` with an
  example; `review.sarif` is unchanged. A non-blank `--by` still wins.
- Every waive or accept command the CLI prints (the `fix blockers`
  `cli_command` of `specone next` and the `open_blockers` / `open_majors`
  refusal hints) has no `--by`.
- The spec, fix and review skills (and their portable copies) no longer tell
  the agent to write the CLI path in full for the owner: they show the
  `cli_command` from `specone next`, or build the command with the launcher
  `.specone/bin/specone`. The waive example has no `--by`.
- `specone next <ID>` for a cancelled spec now says "start a new spec", with
  command `/specone:spec <idea>` and `cli_command`
  `specone new <NEW-ID> --title "<title>"` (launcher inside a project). A
  refused `specone state set` on a cancelled spec prints one
  `next: <launcher> new <NEW-ID> --title "<title>"` line.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| HUMAN-COMMANDS-AC01 | new | plugin/cli/tests/test_human_commands.py, plugin/cli/tests/test_human_only.py, plugin/cli/tests/test_skill_review.py |
| HUMAN-COMMANDS-AC02 | new | plugin/cli/tests/test_human_commands.py |
| HUMAN-COMMANDS-AC03 | new | plugin/cli/tests/test_human_commands.py, plugin/cli/tests/test_context.py, plugin/cli/tests/test_skill_build.py |

## Decisions made during the work

- HUMAN-ONLY-AC05 is amended as the spec says (History line in
  `specs/features/human-only/spec.md`).
- Four older tests asserted the behavior this spec changes and were updated
  to the approved ACs: `test_context.py` and `test_skill_build.py` (cancelled
  had no command), `test_human_only.py` and `test_skill_review.py` (waive
  example with `--by`; `accept` without `--by` now runs with no git name only).
- The cancelled `command` uses the placed portable skill entry point when
  one is placed (CLI-CONTEXT-AC02), else `/specone:spec <idea>`.
- No waivers, no forced moves.

## Follow-ups

- Review nit F1: `plugin/skills/spec/SKILL.md` Finish still says a cancelled
  spec has no `command` (outside this plan; open).

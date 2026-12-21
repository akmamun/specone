feat(HUMAN-COMMANDS): Short human commands: git name default and no full CLI path

## What changed

- `specone findings waive` / `findings accept` take the name from
  `git config user.name` when `--by` is missing or blank (exit 2 naming
  `--by` with an example when there is no usable git name; `review.sarif`
  unchanged). A non-blank `--by` wins.
- The CLI's printed waive/accept commands (`specone next` `fix blockers`
  and the `open_blockers` / `open_majors` refusal hints) have no `--by`.
- The spec, fix and review skills (and portable copies) show the
  `cli_command` from `specone next` or a launcher command
  (`.specone/bin/specone`), never "write the CLI path in full".
- `specone next` on a cancelled spec names starting a new spec
  (`/specone:spec <idea>`, `specone new <NEW-ID> --title "<title>"`); a
  refused `state set` on it prints one `next:` line.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| HUMAN-COMMANDS-AC01 | waive and accept take the name from git | plugin/cli/tests/test_human_commands.py, plugin/cli/tests/test_human_only.py, plugin/cli/tests/test_skill_review.py |
| HUMAN-COMMANDS-AC02 | Skills never show a full CLI path to the human | plugin/cli/tests/test_human_commands.py |
| HUMAN-COMMANDS-AC03 | A cancelled spec names the next step | plugin/cli/tests/test_human_commands.py, plugin/cli/tests/test_context.py, plugin/cli/tests/test_skill_build.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 395 s |
| green | `make -C ../.. test` | 0 | 525 s (an earlier green attempt failed in test_skill_build: an old cancelled-has-no-command assertion, updated to AC03) |
| verify | `make -C ../.. check` | 0 | 700 s |

## Review

- spec-compliance: 1 nit (open); security: none.
- Open 1, fixed 0, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-21-human-commands.md](changes/2026-12-21-human-commands.md)

# Change note: init checks the real program of a test command (INIT-TEST-COMMAND)

- Type: fix
- Date: 2026-12-19
- Spec: `specs/features/init-test-command/spec.md`
- Commit range: 9113904fcff5ceb40bc26197f3c203d5dd7d4967..HEAD

## What changed

INIT-TEST-COMMAND-AC01: `specone init` no longer warns `test_command_not_found` for a test command that starts with environment settings, such as `PYTHONPATH=src python3 -m unittest`. It skips the leading `NAME=value` words and checks the first real program; when that program is missing, the warning names it; a command made only of `NAME=value` words gets no warning. `docs/cli-json.md` describes the warning the same way.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| INIT-TEST-COMMAND-AC01 | new | `plugin/cli/tests/test_init_test_command.py` |

## Decisions made during the work

- The PATH check is inside legacy CLI-INIT, whose ACs do not describe it, so the fix got its own spec (fix rules: a spec that says nothing about the behavior does not own it).
- Review finding `ac01-tests-skip-plan-init` (minor): fixed with a test that goes through `plan_init`.
- An uncommitted `.specone/config.toml` workaround (`env PYTHONPATH=src ...` for the `action` app) left by another session was dropped by the owner: the fix makes it unnecessary.
- No waivers, no forced moves.

## Follow-ups

- `guard` was checked for the same pattern: it already refuses human-only commands after `NAME=value` words or `env`. No other code takes a command's first word as the program.
- The test file is not in the spec's `tests:` list (an approved spec's `tests:` changes only with a new approval); its tests cite the AC, so trace covers it.

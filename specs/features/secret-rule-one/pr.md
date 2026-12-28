feat(SECRET-RULE-ONE): One source for the secret-file rule in agents and skills

## What changed

- The secret-file list in agents and skills comes from one file,
  `scripts/blocks/secret-files.md`; `make skills` writes it into the 7
  agents and 11 skills and their portable copies.
- `dist.py skills --check`, the unit tests and `make dist` fail and name
  the file when a copy differs; an unclear or missing list refuses and
  writes nothing.
- `CONTRIBUTING.md` and `plugin/cli/ARCHITECTURE.md` say where the list
  lives. The text the agents read does not change.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECRET-RULE-ONE-AC01 | One source file holds the list and matches DENYLIST | `plugin/cli/tests/test_secret_rule_one.py`, `plugin/cli/tests/test_plugin_files.py` |
| SECRET-RULE-ONE-AC02 | make skills writes the list into every target file | `plugin/cli/tests/test_secret_rule_one.py` |
| SECRET-RULE-ONE-AC03 | A copy that differs fails the check (fail closed) | `plugin/cli/tests/test_secret_rule_one.py` |
| SECRET-RULE-ONE-AC04 | A missing or unclear list refuses and writes nothing (fail closed) | `plugin/cli/tests/test_secret_rule_one.py` |
| SECRET-RULE-ONE-AC05 | Contributors are told where the list lives | `plugin/cli/tests/test_secret_rule_one.py` |

## Red and green

- Red: `red`, `make -C ../.. test-spec SPEC=SECRET-RULE-ONE`, exit 2, 5.9 s (2026-12-28T13:48:26Z)
- Green: `green`, `make -C ../.. test-spec SPEC=SECRET-RULE-ONE`, exit 0, 5.0 s (2026-12-28T13:52:17Z)
- Review fix F1: red exit 2, 10.0 s; green exit 0, 8.1 s
- Verify: `make -C ../.. check`, exit 0, 1554.8 s (2026-12-28T14:23:44Z), after a first run failed on a wall-clock timing test of another spec

## Review

3 findings; by severity: blocker 0, major 0, minor 2, nit 1; by lens: spec-compliance 3; open 2, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-28-secret-rule-one.md](changes/2026-12-28-secret-rule-one.md)

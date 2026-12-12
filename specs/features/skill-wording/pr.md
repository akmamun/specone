feat(SKILL-WORDING): Skill wording: portable references, stdin rule, verify and done text, requirement check

## What changed

The portable `fix` skill ships `references/test-writer.md`. All nine skills share one free-text rule (literal notes may stay inline; user, file, agent or `<placeholder>` text goes on stdin), and four placeholder notes moved to stdin. Verify names both test commands. Done step 0 stops early on open majors. The spec reviewer checks every Requirement has an AC. Stacked on IMPLEMENTER-WORDING: merge that one first.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SKILL-WORDING-AC01 | Portable references exist | plugin/cli/tests/test_skill_wording.py |
| SKILL-WORDING-AC02 | One stdin rule | plugin/cli/tests/test_skill_wording.py and three updated test files |
| SKILL-WORDING-AC03 | Verify names both test commands | plugin/cli/tests/test_skill_wording.py |
| SKILL-WORDING-AC04 | Done stops early on open majors | plugin/cli/tests/test_skill_wording.py |
| SKILL-WORDING-AC05 | Requirements covered | plugin/cli/tests/test_skill_wording.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-12T13:13:26Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-12T13:24:43Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 0 blocker, 1 major, 0 minor, 0 nit.
- By lens: spec-compliance 1; security: no findings.
- 1 fixed, 0 open, 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-12-skill-wording.md](changes/2026-12-12-skill-wording.md)

feat(IMPLEMENTER-WORDING): Implementer: lane scope, replan route, no second way, focused tests, turn cap

## What changed

The implementer reads `design.md` only when there is one (quick lane: any non-test file; full lane: Files to change lock). A full-lane `blocked` naming a file outside the plan replans once without a question (D0027 amendment); otherwise it is asked. A `patterns` entry that does not fit stops the implementer (`"pattern"`) instead of a second way. The implementer runs only its ACs' test files while coding. Every agent's `maxTurns` is 80. Portable copies regenerated with `make skills`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| IMPLEMENTER-WORDING-AC01 | Implementer scope by lane | plugin/cli/tests/test_skill_implement.py |
| IMPLEMENTER-WORDING-AC02 | One route for a file outside the plan | plugin/cli/tests/test_skill_implement.py |
| IMPLEMENTER-WORDING-AC03 | No second way | plugin/cli/tests/test_skill_implement.py |
| IMPLEMENTER-WORDING-AC04 | Focused tests while coding | plugin/cli/tests/test_skill_implement.py |
| IMPLEMENTER-WORDING-AC05 | Turn cap above the tool-call budget | plugin/cli/tests/test_skill_implement.py and four other test_skill_*.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-12T12:47:08Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-12T12:59:06Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 0 blocker, 0 major, 4 minor, 0 nit.
- By lens: task 1, spec-compliance 2, security 1.
- 1 fixed, 3 open (owner decisions: SKILL-IMPLEMENT-AC04 text, replan-once record, auto-replan scope limit), 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-12-implementer-wording.md](changes/2026-12-12-implementer-wording.md)

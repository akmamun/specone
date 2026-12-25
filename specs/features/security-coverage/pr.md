feat(SECURITY-COVERAGE): Wider security review checklist, more seeded cases and a plain coverage list

## What changed

The security reviewer (used by `/specone:security` and the spec review) now checks five more problem classes: weak login and session handling, untrusted text that steers an AI model, predictable random tokens, missing or leaky security logs, and race conditions on money or limits. Bench set 2 has one planted case per new class (16 targets, 5 decoys), scored by `make security-bench SET=more`. `docs/security.md` has a new "What specone checks and what it does not" section, and the README security section links it in plain words.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SECURITY-COVERAGE-AC01 | The security reviewer checks five more problem classes | `plugin/cli/tests/test_security_coverage.py` |
| SECURITY-COVERAGE-AC02 | Bench set 2 has one planted case per new line | `plugin/cli/tests/test_security_coverage.py` |
| SECURITY-COVERAGE-AC03 | docs/security.md says what specone checks and what it does not | `plugin/cli/tests/test_security_coverage.py` |
| SECURITY-COVERAGE-AC04 | The README security section links the coverage list in plain words | `plugin/cli/tests/test_security_coverage.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SECURITY-COVERAGE` | 2 | 2026-12-25T14:45:36Z |
| green | `make -C ../.. test-spec SPEC=SECURITY-COVERAGE` | 0 | 2026-12-25T17:01:59Z |

## Review

Review: 4 findings; by severity: blocker 0, major 0, minor 2, nit 2; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-security-coverage.md](changes/2026-12-26-security-coverage.md)

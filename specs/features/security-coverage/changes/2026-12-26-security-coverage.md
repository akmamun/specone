# Change note: Wider security review checklist, more seeded cases and a plain coverage list (SECURITY-COVERAGE)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/security-coverage/spec.md`
- Commit range: 3eca7329..18f79734
- Review: 4 findings; by severity: blocker 0, major 0, minor 2, nit 2; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## What changed

The security reviewer (used by `/specone:security` and the spec review) now checks five more problem classes: weak login and session handling, untrusted text that steers an AI model, predictable random tokens, missing or leaky security logs, and race conditions on money or limits. Bench set 2 has one planted case per new class (16 targets, 5 decoys), scored by `make security-bench SET=more`. `docs/security.md` has a new "What specone checks and what it does not" section, and the README security section links it in plain words.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECURITY-COVERAGE-AC01 | new | `plugin/cli/tests/test_security_coverage.py` |
| SECURITY-COVERAGE-AC02 | new | `plugin/cli/tests/test_security_coverage.py` |
| SECURITY-COVERAGE-AC03 | new | `plugin/cli/tests/test_security_coverage.py` |
| SECURITY-COVERAGE-AC04 | new | `plugin/cli/tests/test_security_coverage.py` |

## Decisions made during the work

- Waivers: none.
- Every review finding was fixed; none waived.
- Verify found a mypy error in the spec's test file; fixed with a type annotation (no behavior change).

## Follow-ups

- None.

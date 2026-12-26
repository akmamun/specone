fix(SECURITY-COVERAGE): Wider security review checklist, more seeded cases and a plain coverage list

## What changed

Bench set 2 now matches SECURITY-COVERAGE-AC02 (no AC change). The decoy `app/session_check.py` reads its signing key with `os.environ["SESSION_SIGNING_KEY"]`, with no empty-key fallback, and the decoy `app/payouts.py` refuses an amount of 0 or less before the balance update. The ground truth slugs for the two workflow classes now also match the audit's rule IDs `checks/workflow/pr-target-checkout` and `checks/workflow/template-injection`; scored against the v0.33 set 2 report, the audit finds 16 of 16 targets. The bench numbers in `docs/security.md` wait for the owner's rerun.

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
| red | `make -C ../.. test-spec SPEC=SECURITY-COVERAGE` | 2 | 2026-12-26T15:47:08Z |
| green | `make -C ../.. test-spec SPEC=SECURITY-COVERAGE` | 0 | 2026-12-26T15:47:29Z |

## Review

Review: 4 findings; by severity: blocker 0, major 0, minor 2, nit 2; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-security-coverage-2.md](changes/2026-12-26-security-coverage-2.md)

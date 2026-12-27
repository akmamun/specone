# Change note: Wider security review checklist, more seeded cases and a plain coverage list (SECURITY-COVERAGE)

- Type: fix
- Date: 2026-12-26
- Spec: `specs/features/security-coverage/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 4 findings; by severity: blocker 0, major 0, minor 2, nit 2; by lens: spec-compliance 4; open 0, fixed 4, waived 0.

## What changed

Bench set 2 now matches SECURITY-COVERAGE-AC02 (no AC change). The decoy `app/session_check.py` reads its signing key with `os.environ["SESSION_SIGNING_KEY"]`, with no empty-key fallback, and the decoy `app/payouts.py` refuses an amount of 0 or less before the balance update, so neither decoy has a real flaw. The ground truth slugs for the two workflow classes now also match the audit's rule IDs `checks/workflow/pr-target-checkout` and `checks/workflow/template-injection`. Scored against the v0.33 set 2 report, the audit finds 16 of 16 targets; the decoy count needs the owner's rerun (that report predates the decoy fix). The bench numbers in `docs/security.md` are left for that rerun.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECURITY-COVERAGE-AC01 | unchanged | `plugin/cli/tests/test_security_coverage.py` |
| SECURITY-COVERAGE-AC02 | fixed (data) | `plugin/cli/tests/test_security_coverage.py` |
| SECURITY-COVERAGE-AC03 | unchanged | `plugin/cli/tests/test_security_coverage.py` |
| SECURITY-COVERAGE-AC04 | unchanged | `plugin/cli/tests/test_security_coverage.py` |

## Decisions made during the work

- Waivers: none.
- Forced moves: none.
- Reopened from done as a fix with the owner's re-approval; no AC line changed.

## Follow-ups

- Owner reruns `make security-bench SET=more` and writes the new numbers into `docs/security.md`.

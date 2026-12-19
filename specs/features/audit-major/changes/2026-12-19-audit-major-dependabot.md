# Change note: Major-version upgrades and a CI recipe for the audit (AUDIT-MAJOR)

- Type: fix
- Date: 2026-12-19
- Spec: `specs/features/audit-major/spec.md`
- Commit range: c9a2846a..HEAD

## What changed

- The CI recipe in `docs/security.md` now skips the SARIF upload on pull requests opened by Dependabot (`github.actor != 'dependabot[bot]'`). Those pull requests get a read-only token, so the upload failed there. The audit step still runs.
- `docs/security.md` says what the audit checks per lockfile: for npm and Python, every locked package with an npm v2 or v3 `package-lock.json`, a `uv.lock` or a `poetry.lock`, else the direct dependencies only (the transitive check itself is AUDIT-TRANSITIVE, same release).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AUDIT-MAJOR-AC03 | changed | `plugin/cli/tests/test_audit.py` |
| AUDIT-MAJOR-AC04 | new (fix) | `plugin/cli/tests/test_audit.py` |

## Decisions made during the work

- Owner, 2026-12-19: skip the upload for Dependabot instead of documenting the failure; reword AC03 in the same reopen for AUDIT-TRANSITIVE.
- Owner, 2026-12-19: tests check meaning, not layout. The recipe keeps the folded `if: >-` form; the test normalizes whitespace before it checks the condition.
- Review: 2 minors and 1 nit (test checks tied to line layout, missing lockfile qualifiers, a Constraints line that read against AC03), all fixed. Security: no findings.
- Verify: one run failed on the known flaky temp `.git` cleanup in the test suite; the re-run passed.

## Follow-ups

- The flaky temp `.git` cleanup error (`OSError: Directory not empty`) hit two runs today; fix the test cleanup.

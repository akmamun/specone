# Change note: The review smoke job runs on Linux only (REVIEW-SMOKE-MAC)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/review-smoke-mac/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

The `review-smoke` CI job, which runs the review Action for real on pull requests when the repository variable `SPECONE_REVIEW_SMOKE` is `true`, now runs on Linux only. Its macOS leg is gone: the Action needs a pull request event, and a macOS job on pull requests waited for a runner and was cancelled. The comment above the job in `.github/workflows/ci.yml` and the `review-smoke` paragraph of `review/README.md` say where the job runs and that the review tests still run on macOS in `os-tests` on every push to `main` and on the manual run. SMOKE-DOCS-AC01 and the CLI-WINDOWS non-goal got an `Amended by REVIEW-SMOKE-MAC-AC01` History line (AC text unchanged).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| REVIEW-SMOKE-MAC-AC01 | new | plugin/cli/tests/test_review_smoke_mac.py, plugin/cli/tests/test_smoke_docs.py |
| REVIEW-SMOKE-MAC-AC02 | new | plugin/cli/tests/test_review_smoke_mac.py |

## Decisions made during the work

- The owner (akmamun) chose to drop the macOS leg instead of moving it to `push` (the Action needs a pull request event).
- Changing approved ACs of other specs only by History lines: SMOKE-DOCS-AC01 and CLI-WINDOWS (non-goal), `Amended by REVIEW-SMOKE-MAC-AC01`.
- No waivers and no forced moves.

## Follow-ups

-

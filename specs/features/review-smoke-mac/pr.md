feat(REVIEW-SMOKE-MAC): The review smoke job runs on Linux only

## What changed

The `review-smoke` CI job, which runs the review Action for real on pull requests when the repository variable `SPECONE_REVIEW_SMOKE` is `true`, now runs on Linux only. Its macOS leg is gone: the Action needs a pull request event, and a macOS job on pull requests waited for a runner and was cancelled. The comment above the job in `.github/workflows/ci.yml` and the `review-smoke` paragraph of `review/README.md` say where the job runs and that the review tests still run on macOS in `os-tests` on every push to `main` and on the manual run. SMOKE-DOCS-AC01 and the CLI-WINDOWS non-goal got an `Amended by REVIEW-SMOKE-MAC-AC01` History line (AC text unchanged).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| REVIEW-SMOKE-MAC-AC01 | review-smoke runs on Linux only | `plugin/cli/tests/test_review_smoke_mac.py`, `plugin/cli/tests/test_smoke_docs.py` |
| REVIEW-SMOKE-MAC-AC02 | The docs say where the smoke job runs | `plugin/cli/tests/test_review_smoke_mac.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=REVIEW-SMOKE-MAC` | 2 | 2026-12-25T09:07:10Z |
| green | `make -C ../.. test-spec SPEC=REVIEW-SMOKE-MAC` | 0 | 2026-12-25T09:56:32Z |

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-review-smoke-mac.md](changes/2026-12-25-review-smoke-mac.md)

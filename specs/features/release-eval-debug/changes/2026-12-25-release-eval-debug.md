# Change note: release-eval keeps failed transcripts, names failed checks and runs scenarios in parallel (RELEASE-EVAL-DEBUG)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/release-eval-debug/spec.md`
- Commit range: 81846b2a..HEAD
- Review: 4 findings; by severity: blocker 0, major 1, minor 1, nit 2; by lens: security 1, spec-compliance 3; open 1, fixed 3, waived 0.

## What changed

- `make release-eval` now runs three release scenarios at once (`--jobs 3`), so the paid run takes less wall time. The paid calls are the same.
- The runner keeps the transcript of each failed run in `build/release-eval`. The folder is emptied after the dist build, so it only holds this run's failures. When a failure has a transcript, the run says where it is. A `runner_error` has no transcript; its cause is on the runner's stderr.
- The run prints how long the runner took: `release-eval: the runner took <m> min <s> s`.
- The `### Evals` table has a new last column, `Failed checks`. A failed row lists its failed checks (for example `3:questions`), and a passed or skipped row shows `-`. Old tables without the column are still read, and `make release-check` works as before.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| RELEASE-EVAL-DEBUG-AC01 | new | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-DEBUG-AC02 | new | plugin/cli/tests/test_release_eval.py |

## Decisions made during the work

- RELEASE-EVAL-AC01 and AC02 change as this spec's Constraints say. Their `specone amend` waits for EVAL-FLAKY, which changes the same ACs again in this batch, so RELEASE-EVAL is amended once, with both changes (`specone amend` refuses a spec that is already in `spec_review`).
- Verify found a mypy `no-any-return` in the `passed(row)` helper added by review fix F3; fixed with typed locals (no behavior change).
- No waivers and no forced moves.

## Follow-ups

- Review finding F1 (nit, security): `failed_cell` escapes only `|`; a newline in a check label would break the table row. Labels come from the repo's own scenario files, so it stays open as a nit.

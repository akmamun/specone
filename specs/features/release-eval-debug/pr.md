feat(RELEASE-EVAL-DEBUG): release-eval keeps failed transcripts, names failed checks and runs scenarios in parallel

## What changed

- `make release-eval` runs three release scenarios at once (`--jobs 3`); the paid calls are the same.
- Failed runs keep their transcripts in `build/release-eval`, which is removed after the dist build so it holds only this run's failures; the run says where they are and prints the runner's wall time.
- The `### Evals` table gains a last column, `Failed checks`, listing each failed scenario's failed checks (`-` for pass or skipped). Old tables still read; `make release-check` is unchanged.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| RELEASE-EVAL-DEBUG-AC01 | The runner keeps failed transcripts and runs 3 scenarios at once | plugin/cli/tests/test_release_eval.py |
| RELEASE-EVAL-DEBUG-AC02 | The table names the failed checks | plugin/cli/tests/test_release_eval.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG` | 2 | 2026-12-24T19:06:01Z |
| green | `make -C ../.. test-spec SPEC=RELEASE-EVAL-DEBUG` | 0 | 2026-12-24T19:09:51Z |
| green (review fixes, no behavior change) | `make -C ../.. test` | 0 | 2026-12-24T19:13:20Z |
| green (verify fix: mypy, no behavior change) | `make -C ../.. test` | 0 | after a timing-test flake under machine load |

## Review

Review: 4 findings; by severity: blocker 0, major 1, minor 1, nit 2; by lens: security 1, spec-compliance 3; open 1, fixed 3, waived 0.

- F2 (major, fixed): the tests had a copy of the script's table-cell parser; they now reuse the script's `cells`.
- F3 (minor, fixed): `has_transcript` and `build_table` now share one `passed(row)` test.
- F4 (nit, fixed): pr.md said when the transcript folder is removed in other words than AC01.
- F1 (nit, open): a newline in a check label is not escaped in the table cell.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-release-eval-debug.md](changes/2026-12-25-release-eval-debug.md)

fix(FIX-BATCH-FOUR): build-flow fixes from the v0.30.0 release audit

## What changed

- Reopened fix: the pytest summary line is found with CRLF line ends (Windows CI).

- Build claims follow `specone branch` and end at `done`/`cancelled` from any folder or branch (no more "build elsewhere, stalled" for finished specs).
- `metrics add` refuses values above 10^15 and masks secrets in question and finding text.
- `map --fill` turns a one-value `code:`/`tests:` into a list; `[a, b] # comment` reads as a list.
- "No tests ran" outputs are collection errors; a shell "command not found" phrase means "never ran" only with a non-zero exit and no runner summary.
- `approve --pr` works below the git root; `specone branch` never resets a branch mid-build.
- The `--force` guard checks only the specone command word (incl. `python -Im specone`).
- Skill text fixes (done reads the branch first, verify names `spec.acs`, `[models]` comment).
- No-behavior clean-up (~30 duplicate lines gone, cached reads); `validate`/`trace`/`context` output byte-identical. Hook matcher uses `|`; the guard hook stays in shell form.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FIX-BATCH-FOUR-AC01 | A build claim follows the spec's branch and ends at done | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC02 | metrics add refuses numbers above 10^15 | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC03 | map --fill turns a one-value field into a list | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC04 | Test runs are classified by what really ran | `plugin/cli/tests/test_fix_batch_four.py`, `plugin/cli/tests/test_workflow.py` |
| FIX-BATCH-FOUR-AC05 | approve --pr works below the git root | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC06 | specone branch never resets a branch mid-build | `plugin/cli/tests/test_fix_batch_four.py` |
| FIX-BATCH-FOUR-AC07 | The --force guard checks only the specone command | `plugin/cli/tests/test_fix_batch_four.py`, `plugin/cli/tests/test_guard.py` |
| FIX-BATCH-FOUR-AC08 | Skill and config texts match the CLI | `plugin/cli/tests/test_fix_batch_four.py` |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-20T14:28:50Z |
| green | `make -C ../.. test` | 0 | 2026-12-20T14:47:57Z |
| red (review fixes) | `make -C ../.. test` | 2 | 2026-12-20T16:06:33Z |
| green (review fixes) | `make -C ../.. test` | 0 | 2026-12-20T16:13:18Z |
| verify | `make -C ../.. check` | 0 | 2026-12-20T16:18:33Z |
| red (CRLF fix) | `make -C ../.. test` | 2 | 2026-12-21T00:23:38Z |
| green (CRLF fix) | `make -C ../.. test` | 0 | 2026-12-21T00:28:39Z |

## Review

Findings: 2 major, 5 minor (security 4, spec-compliance 3). Fixed 3, open 4 (all minor: F1, F3, F6, F7). F3 is raised as `docs/proposals/2026-12-20-force-guard-unknown-prefix.md`.

## Waivers

Waivers: none

## Change note

[changes/2026-12-20-fix-batch-four.md](changes/2026-12-20-fix-batch-four.md)

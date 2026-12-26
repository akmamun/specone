fix(DONE-LEAN): The done step needs no second review and verify runs tests once

## What changed

DONE-LEAN-AC03 (new): the done step's own edits no longer make the passing verify run stale. When only done-step files changed since the run's commit, including the spec's own `spec.md` with the same AC and test-field hashes and a `code` list that keeps every earlier entry (as `specone map --fill` adds them), the done guard and `specone testrun --skip-proven` count that run as if it ran at HEAD. So done no longer runs the full check a second time (about 12 minutes per build). Any other change, a removed, rewritten or bad `code` entry, a changed `tests` or `test` field, or an AC change still makes the run stale. CLI-WORKFLOW and VERIFY-CHECK carry an "Amended by DONE-LEAN-AC03" History line.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DONE-LEAN-AC01 | Done-step files do not make the review stale | plugin/cli/tests/test_done_shared_files.py, plugin/cli/tests/test_hardening_batch.py |
| DONE-LEAN-AC02 | Verify runs the spec's test only when needed | plugin/cli/tests/test_done_lean.py, plugin/cli/tests/test_skill_verify.py, plugin/cli/tests/test_verify_once.py |
| DONE-LEAN-AC03 | Done-step files do not make the verify run stale | plugin/cli/tests/test_done_lean.py, plugin/cli/tests/test_done_shared_files.py |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` (in `plugin/cli`) | 2 | 2026-12-26T18:15:27Z |
| green | `make -C ../.. test` (in `plugin/cli`) | 0 | 2026-12-26T18:35:12Z |
| verify | `make -C ../.. check` (in `plugin/cli`) | 0 | 2026-12-26T19:13:56Z |

## Review

Review: no findings.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-done-lean.md](changes/2026-12-27-done-lean.md)

# Patterns from FIX-BATCH-FOUR

## How a build claim follows the build

- Use: A build claim follows the build: `Claims.move` after `specone branch` switches this folder; `record(finish=True)` at `done`/`cancelled` from any folder or branch (FIX-BATCH-FOUR-AC01).
- Paths: `plugin/cli/src/specone/claims.py`

<!-- source: plugin/cli/src/specone/claims.py:113, updated: 2026-12-20 -->

## How a test run is classified

- Use: A run is classified by what really ran: no-tests outputs are collection errors; shell "not found" phrases count only with a non-zero exit and no `RUNNER_SUMMARY_RE` line; add a runner there (FIX-BATCH-FOUR-AC04).
- Paths: `plugin/cli/src/specone/workflow.py`

<!-- source: plugin/cli/src/specone/workflow.py:1881, updated: 2026-12-20 -->

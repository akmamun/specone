# Patterns (cli): RUN-HASH

## How we hash a command so runs can be matched to it

- Use: `plugin/cli/src/specone/workflow.py:2037` (testrun stores `command_sha256` next to the masked `command`)
- Helper: `command_sha256` in `plugin/cli/src/specone/workflow.py` (SHA-256 of the raw command with only space, tab and newline stripped, UTF-8 with `surrogateescape`). For configured commands, use `_command_pairs` / `configured_tests` in the same file. They return `(masked, sha256)` pairs with duplicates removed by hash, not by masked text.
- Paths: `plugin/cli/src/specone/workflow.py`

<!-- source: plugin/cli/src/specone/workflow.py:1980, updated: 2026-12-12 -->

## How we tell whether a recorded run used a command

- Use: `plugin/cli/src/specone/workflow.py:1092` (red-to-green guard). Also `plugin/cli/src/specone/workflow.py:1883` (the testrun note compares the green run with the last red run).
- Helper: `same_command(run, masked, sha)` compares a run with a configured command. `same_run(first, second)` compares two runs. `run_key(run, index, commands)` groups runs for "the last run of each command passed", as in `plugin/cli/src/specone/workflow.py:787`. All three are in `plugin/cli/src/specone/workflow.py`. They match on a valid hash; a malformed hash never matches and gets its own `invalid:<index>` key. Only a run with no hash (from an older CLI) falls back to masked text. Never compare `run["command"]` strings directly.
- Paths: `plugin/cli/src/specone/workflow.py`

<!-- source: plugin/cli/src/specone/workflow.py:520, updated: 2026-12-12 -->

## How a guard lists the green runs it counts

- Use: `plugin/cli/src/specone/workflow.py:1039` (counts only green runs of a configured test command, by `same_command`)
- Helper: `green_runs(state)` in `plugin/cli/src/specone/workflow.py` (green runs since implementing began, with an int `move_index` and `dirty` not true, oldest first)
- Paths: `plugin/cli/src/specone/workflow.py`

<!-- source: plugin/cli/src/specone/workflow.py:1045, updated: 2026-12-12 -->

## How a refusal hints that a run used another command with the same masked text

- Use: `plugin/cli/src/specone/workflow.py:770` (the done guard adds `MASKED_MISMATCH` only when there are already problems)
- Helper: `masked_mismatch(runs, commands)` in `plugin/cli/src/specone/workflow.py` (true when a run has a configured command's masked text but matches none of them by hash). The hint is best-effort help only and never part of the decision to refuse (RUN-HASH-AC02).
- Paths: `plugin/cli/src/specone/workflow.py`

<!-- source: plugin/cli/src/specone/workflow.py:793, updated: 2026-12-12 -->

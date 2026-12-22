## FLOW-TRIM: testrun --phase verify --skip-proven` looks for a proven run

`testrun --phase verify --skip-proven` looks for a proven run (`test_proven`) of the spec's `test`, else the app's `test`, with or without `check`, and only when the command run is that same command (by `command_sha256`); a proven run returns `"skipped": "proven"` and records nothing (FLOW-TRIM-AC04). This replaces the older entry that limited `--skip-proven` to apps with `check`.

- Paths: `plugin/cli/src/specone/workflow.py`
<!-- source: plugin/cli/src/specone/workflow.py:2100, updated: 2026-12-22 -->

## FLOW-TRIM: specone owner <action> --exit-zero` is applied last in this CLI

`specone owner <action> --exit-zero` is applied last in this CLI (after any launcher hand-over, never passed on): any `SpeconeError`, including the no-config refusal (`owner` registers with `needs_config=False` and `run` checks the config), becomes exit 0 with the error text, `refused (exit <N>)` and `Next:` from `specone next`; JSON keeps the payload plus `ok` false and `exit_code` N (FLOW-TRIM-AC01).

- Paths: `plugin/cli/src/specone/owner.py`
<!-- source: plugin/cli/src/specone/owner.py:163, updated: 2026-12-22 -->

## FLOW-TRIM: Each end-review lens records `last_review.base_from

Each end-review lens records `last_review.base_from` (where its diff started; a lens of the same round keeps the earlier value); verify skips its spec sync only when it starts `merge_base:`, `findings scope` gives `reuse` true and no spec-compliance finding is open (FLOW-TRIM-AC05).

- Paths: `plugin/cli/src/specone/findings.py`
<!-- source: plugin/cli/src/specone/findings.py:1479, updated: 2026-12-22 -->

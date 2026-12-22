## How a command takes several spec IDs

- Use: `plugin/cli/src/specone/approve.py:713` (`_run_many`, the canonical example): first check usage once for the whole list (repeated ID, blank `--by`, a single-ID-only flag such as `--pr`) and raise `UsageError` (exit 2) before any write; then run each ID through the same single-ID checks and writer (`_refusals`, `record`) in the order given; turn a per-ID `SpeconeError` into a refusal whose code names the step that failed (`unknown_spec`, `state_unreadable`, `approve_failed`) so one bad ID never stops the others; print one line per ID; exit 1 when any ID was refused; `--json` wraps the single-ID payloads in `results`.
- Helper: `_run_many` in `plugin/cli/src/specone/approve.py`
- Paths: `plugin/cli/src/specone/approve.py`, `plugin/cli/tests/test_approve_many.py`
<!-- source: plugin/cli/src/specone/approve.py:713, updated: 2026-12-22 -->

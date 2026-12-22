## How we make a multi-step state move all or nothing

- Use: `plugin/cli/src/specone/amend.py:103` (check each step with `allowed_moves` on a copy of the state, then run the target guard, before any `apply_move` or file write)
- Helper: `allowed_moves` in `plugin/cli/src/specone/state.py`, `review_ready_guard` in `plugin/cli/src/specone/workflow.py`
- Paths: `plugin/cli/src/specone/amend.py`
<!-- source: plugin/cli/src/specone/amend.py:103, updated: 2026-12-22 -->

## SPEC-AMEND: specone amend

`specone amend` (internal, skills only) takes the changed and added AC IDs from `approve.changed_acs`, needs a state in `AMENDABLE` (approved or later), checks every move (`done` -> `draft` -> `spec_review`) and `review_ready_guard` before any write, then adds a masked History line. It never approves (SPEC-AMEND-AC01).

- Paths: `plugin/cli/src/specone/amend.py`
<!-- source: plugin/cli/src/specone/amend.py:98, updated: 2026-12-22 -->

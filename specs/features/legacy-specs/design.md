# Design: Specs from before the state machine are not shown as waiting work (LEGACY-SPECS)

## Host plan

None.

## Approach

A spec is legacy when it is not generated and `state_path(project, id, spec=spec)` does not exist. `legacy` is a label in the status row only; `load_state` still returns the draft default.

- `next_for_project`: keep a legacy spec's step only when its action is `fix blockers`; choose `nothing to do` vs `no specs yet` from `own`, not `steps`.
- `spec_status`: row `state` is `legacy` for a legacy spec; `waiting_for` still uses the loaded state, so the sort and the text table need no change.
- `specone next <ID>`, `state get/list`, `context`: not touched.

Rejected:
- Write a `done` state.json for each old spec: the spec's non-goal (no state file written).
- New `legacy` pipeline state in `STATES`: changes CLI-STATE; AC03 needs `draft`.
- Shared `is_legacy` helper in `state.py`: one line at two call sites; no AC needs a new function.
- Change `load_state`: would break AC03 (explicit ID stays `draft`).

Risk: existing tests that use a state-less spec as `draft` change result (task 3.1).

AC04 (fix): a spec without `state.json` whose folder still holds `metrics.json`, `review.sarif`, `pr.md` or a `changes/` folder lost its state; it is not legacy. One helper, `lost_state(project, spec)` in `state.py` next to `state_path`, is used by both call sites (the AC01 rejection of a shared helper no longer holds: the check is now several lines). `next_for_project` keeps such a spec's step and gives it the reason `state.json missing`; `spec_status` shows it as `draft`. Rejected: asking git whether `state.json` was tracked (owner chose the file signal, 2026-12-16); a new `next` action or `status` state (owner: no schema change).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/context.py | `next_for_project`: skip legacy steps except `fix blockers`; reason from `own`; keep a lost-state spec with reason `state.json missing` | LEGACY-SPECS-AC01, LEGACY-SPECS-AC03, LEGACY-SPECS-AC04 |
| plugin/cli/src/specone/status.py | `spec_status`: `state` `legacy` when no state file and not adopted; `draft` for a lost-state spec | LEGACY-SPECS-AC02, LEGACY-SPECS-AC03, LEGACY-SPECS-AC04 |
| docs/schemas/status-1.schema.json | add `legacy` to the `state` enum | LEGACY-SPECS-AC02 |
| docs/cli-json.md | `legacy` in the `specone.status/1` row; project rule order: legacy specs skipped like generated specs; a lost-state spec is not legacy | LEGACY-SPECS-AC01, LEGACY-SPECS-AC02, LEGACY-SPECS-AC04 |
| plugin/cli/tests/test_legacy_specs.py | New: tests for all three ACs | LEGACY-SPECS-AC01, LEGACY-SPECS-AC02, LEGACY-SPECS-AC03 |
| plugin/cli/tests/test_workflow.py | only where a state-less spec was used as `draft`: write a draft state.json in the setup | LEGACY-SPECS-AC02 |
| plugin/cli/tests/test_context.py | only where a state-less spec was used as `draft`: write a draft state.json in the setup | LEGACY-SPECS-AC01 |
| plugin/cli/tests/test_fast_status.py | only where a state-less spec was used as `draft` | LEGACY-SPECS-AC02 |
| plugin/cli/src/specone/state.py | `lost_state(project, spec)`: no state file, but a specone-written file in the spec folder | LEGACY-SPECS-AC04 |
| plugin/cli/tests/test_lost_state.py | New: tests for AC04 | LEGACY-SPECS-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (`pathlib.Path.exists`, `unittest`) | python >=3.11 | stack.md |
| `state_path(project, spec_id, *, spec=)` | in repo | code in plugin/cli/src/specone/state.py:337 |
| `check`, `load_schema` (schema checker, `enum`) | in repo | code in plugin/cli/tests/schema_check.py |

## New dependencies

None.

## Tasks

### Phase 1: tests first (all in plugin/cli/tests/test_legacy_specs.py)

- [x] 1.1 Write failing tests for LEGACY-SPECS-AC01: only legacy specs gives `spec_id` null, `action` `spec`, reason `nothing to do`; plus one draft spec with state.json, output equals the project without the legacy specs; a legacy spec with an open blocker gives `fix blockers` (covers: LEGACY-SPECS-AC01; reuse: `make_project` and `run_cli` (plugin/cli/tests/support.py:108), `write_state` (plugin/cli/tests/test_context.py:806))
- [x] 1.2 Write failing tests for LEGACY-SPECS-AC02: row `state` `legacy`, `lane` `full`, `waiting_for` `none`, listed after waiting rows; text STATE column shows `legacy`; other rows unchanged; payload validates against status-1; with an open blocker `waiting_for` is `open_blockers`; an adopted spec without state.json is not `legacy` (covers: LEGACY-SPECS-AC02; reuse: `check` and `load_schema` (plugin/cli/tests/test_workflow.py:2232))
- [x] 1.3 Write tests for LEGACY-SPECS-AC03: `next <ID>`, `state get <ID>`, `state list` give `draft`, lane `full`; after `state set <ID> spec_review --by <name>` a state.json exists and `status` and `next` no longer treat the spec as legacy (covers: LEGACY-SPECS-AC03; reuse: `run_cli` (plugin/cli/tests/support.py:88))

### Phase 2: code

- [x] 2.1 context.py `next_for_project`: drop the step of a spec whose state file does not exist unless its action is `fix blockers`; use `not own` for the `no specs yet` reason (covers: LEGACY-SPECS-AC01, LEGACY-SPECS-AC03; reuse: `state_path` (plugin/cli/src/specone/state.py:337))
- [x] 2.2 status.py `spec_status`: set row `state` to `legacy` when the spec is not generated and its state file does not exist; keep `waiting_for(spec, state)` on the loaded state (covers: LEGACY-SPECS-AC02, LEGACY-SPECS-AC03; reuse: `state_path` (plugin/cli/src/specone/state.py:337), `generated_tool` (plugin/cli/src/specone/status.py:75))
- [x] 2.3 Add `legacy` to the `state` enum in docs/schemas/status-1.schema.json and document it in docs/cli-json.md (the `specone.status/1` row and the project rule order) (covers: LEGACY-SPECS-AC01, LEGACY-SPECS-AC02; reuse: the generated-specs sentence (docs/cli-json.md:559))

### Phase 3: existing tests

- [x] 3.1 Run `make -C ../.. test`; where an existing test fails only because a state-less spec was used as `draft`, write a draft state.json in its setup; change no assertion of another spec's AC (covers: LEGACY-SPECS-AC01, LEGACY-SPECS-AC02; reuse: `write_state` (plugin/cli/tests/test_workflow.py:2215))

### Phase 4: lost state file (fix, AC04)

- [ ] 4.1 Write failing tests in plugin/cli/tests/test_lost_state.py: a spec without state.json but with each of `metrics.json`, `review.sarif`, `pr.md`, `changes/` gives `next` action `review spec`, reason `state.json missing`, and status row `state` `draft`; a folder with only `spec.md` and `design.md` stays `legacy` and skipped (covers: LEGACY-SPECS-AC04; reuse: `make_project` (plugin/cli/tests/support.py:108), `run_cli` (plugin/cli/tests/support.py:88), `status_rows` (plugin/cli/tests/flow_support.py:211))
- [ ] 4.2 Add `lost_state` to state.py; use it in context.py `next_for_project` (keep the step, reason `state.json missing`) and status.py `spec_status` (not legacy); one sentence in docs/cli-json.md at the legacy definitions (covers: LEGACY-SPECS-AC04; reuse: `record_file` (plugin/cli/src/specone/state.py:354), `_step` (plugin/cli/src/specone/context.py:643))

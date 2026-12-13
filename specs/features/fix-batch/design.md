# Design: Three small bugs from real use (FIX-BATCH)

## Host plan

None.

## Approach

- AC01: the `add` branch (findings.py:1027) refuses a `--lens` that is not a known lens: `END_REVIEW_LENSES` (workflow.py:865), `task`, and the review Action's lenses `ac-tested`, `ac-implemented`, `unrequested-change`, `spec-drift`, `correctness` (owner clarification 2026-12-13, see spec History; REVIEW-CHECKS-AC06). One tuple `KNOWN_LENSES` in findings.py; a test checks it covers the review Action's `Lens` literal (review/src/specone_review/findings.py:9). It raises `UsageError("unknown_lens: ...")` (exit 2, command.py:40) before `find_spec`/`_add`, so nothing is recorded. Each item's lens must already equal `--lens` (findings.py:176).
- AC02: new `claude_plugin_enabled(root)` in init.py reads `.claude/settings.json` the same way as init.py:773. When it is true, `claude` is dropped from `given`/`names` before `record` (init.py:1236) and `plan_tools` (init.py:1269). `claude_settings_file` still runs. Adds warning `plugin_provides_skills`, shown by `_report` (init.py:1129).
- AC02 (amended 2026-12-13, spec sync): when `--tools` is given, `names` comes only from `given`, so `--tools claude` alone with the plugin on places nothing; only a bare re-run uses the recorded tools.
- AC03: `_plan_check` puts the warning `plan_source_stale` in place of the error when `ctx.state(spec)` is `done`/`cancelled`. The guard (knowledge.py:403) is unchanged.
- Rejected: a second lens list in findings.py (it would drift from workflow); removing an already recorded `claude` from config (no AC needs it); changing tools.py (not needed).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/findings.py | lens check in `add` | FIX-BATCH-AC01 |
| plugin/cli/src/specone/init.py | plugin check, warning | FIX-BATCH-AC02 |
| docs/schemas/init-1.schema.json | `plugin_provides_skills` in the warnings code enum (replan: the init JSON is checked against it) | FIX-BATCH-AC02 |
| plugin/cli/src/specone/knowledge.py | stale warning | FIX-BATCH-AC03 |
| docs/cli-json.md | 3 new codes | FIX-BATCH-AC01, FIX-BATCH-AC02, FIX-BATCH-AC03 |
| plugin/cli/tests/test_fix_batch.py | New tests | FIX-BATCH-AC01, FIX-BATCH-AC02, FIX-BATCH-AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| python `json`, `re` (stdlib) | >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for FIX-BATCH-AC01 (covers: FIX-BATCH-AC01)
- [x] 1.2 Refuse unknown lens in `add` (covers: FIX-BATCH-AC01; reuse: END_REVIEW_LENSES (plugin/cli/src/specone/workflow.py:865), UsageError (plugin/cli/src/specone/command.py:40))
- [x] 2.1 Write failing tests for FIX-BATCH-AC02 (covers: FIX-BATCH-AC02)
- [x] 2.2 Skip claude copies when plugin enabled; add warning and its schema enum value (covers: FIX-BATCH-AC02; reuse: claude_settings_file read (plugin/cli/src/specone/init.py:773))
- [ ] 2.3 Write failing tests for FIX-BATCH-AC02: with the plugin enabled, `--tools claude` alone places and re-checks no other recorded tool (covers: FIX-BATCH-AC02)
- [ ] 2.4 When `--tools` is given, never fall back to the recorded tools: an empty tool list after dropping claude places nothing (covers: FIX-BATCH-AC02; reuse: tool selection in run (plugin/cli/src/specone/init.py:1272))
- [x] 3.1 Write failing tests for FIX-BATCH-AC03 (covers: FIX-BATCH-AC03)
- [x] 3.2 `plan_source_stale` for done/cancelled (covers: FIX-BATCH-AC03; reuse: CheckContext.state (plugin/cli/src/specone/knowledge.py:332))
- [x] 4.1 Document `unknown_lens`, `plugin_provides_skills`, `plan_source_stale` in docs/cli-json.md (covers: FIX-BATCH-AC01, FIX-BATCH-AC02, FIX-BATCH-AC03; reuse: bad_same_as doc (docs/cli-json.md:441))

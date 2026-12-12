# Design: Measure every build the same way (METRICS-BASELINE)

## Host plan

None.

## Approach

Extend `metrics.py` only. AC01: `--agents` on `add`, checked in `_entry_args`, stored on tokens entries. AC02: new keys in `summarize`. The from/to/note test in `state.verify_rounds` becomes `is_verify_failure`, shared by both. `_same_summary` already rewrites an old summary once. AC03: a `metrics summary` action. It reads only (`load_specs`, `load_state(spec=)`, `load_metrics`) and takes the median with `statistics.median`.

- Rejected: a new `metrics_summary.py` module (one action of an existing command, no AC needs it). Reusing `verify_rounds` unchanged (it counts only since the last approval; AC02 needs the lifetime count). Caching summaries (no AC needs it).
- Amended spec: CLI-METRICS gets a History line only; its AC text stays as approved (precedent: PROOF-INPUTS, HARDENING).
- Risk: the skill line keeps the exact substring tested by SKILL-BUILD-AC03 (`test_skill_build.py:65`) and appends the `--agents` clause. The eval regex and the skill size ceiling are unchecked.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/metrics.py | `--agents`; new summary keys; `summary` action | METRICS-BASELINE-AC01, METRICS-BASELINE-AC02, METRICS-BASELINE-AC03 |
| plugin/cli/src/specone/state.py | extract `is_verify_failure` | METRICS-BASELINE-AC02 |
| plugin/skills/spec/SKILL.md | tokens line names `--agents <k>` | METRICS-BASELINE-AC01 |
| plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md | tokens line names `--agents <k>` | METRICS-BASELINE-AC01 |
| docs/schemas/metrics-1.schema.json | entry `agents`; summary keys | METRICS-BASELINE-AC01, METRICS-BASELINE-AC02 |
| docs/schemas/metrics-summary-1.schema.json | New | METRICS-BASELINE-AC03 |
| docs/cli-json.md | metrics row; new summary row | METRICS-BASELINE-AC01, METRICS-BASELINE-AC03 |
| plugin/cli/ARCHITECTURE.md | metrics.py row adds `summary` | METRICS-BASELINE-AC03 |
| specs/features/cli-metrics/spec.md | History line only | METRICS-BASELINE-AC01, METRICS-BASELINE-AC02, METRICS-BASELINE-AC03 |
| plugin/cli/tests/test_metrics.py | CLI-METRICS-AC01 test expects the `agents` key on tokens entries | METRICS-BASELINE-AC01 |
| plugin/cli/tests/test_metrics_baseline.py | New: tests | METRICS-BASELINE-AC01, METRICS-BASELINE-AC02, METRICS-BASELINE-AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `statistics.median` | python >=3.11 | stack.md |
| `argparse` subparsers, `datetime` | python >=3.11 | stack.md; code in plugin/cli/src/specone/metrics.py |

## New dependencies

None.

## Tasks

Phase 1: agent runs
- [x] 1.1 Write failing tests for `--agents` (stored, null, exit 2, nothing written) and for the skill line in both copies (covers: METRICS-BASELINE-AC01)
- [x] 1.1.1 Update the CLI-METRICS-AC01 entry-shape test in plugin/cli/tests/test_metrics.py: a tokens entry also has `agents` (covers: METRICS-BASELINE-AC01; reuse: test_CLI_METRICS_AC01_each_kind_appends_entry (plugin/cli/tests/test_metrics.py:202))
- [x] 1.2 Add `--agents` to `register`/`_entry_args`/`add_entry`; schema entry `agents` (covers: METRICS-BASELINE-AC01; reuse: `_entry_args` (plugin/cli/src/specone/metrics.py:231), `add_entry` (plugin/cli/src/specone/metrics.py:96))
- [x] 1.3 Spec skill tokens line in both copies: keep the current command and add `--agents <k>`, left out when not shown (covers: METRICS-BASELINE-AC01; reuse: the per-copy check in plugin/cli/tests/test_skill_review.py:1294)

Phase 2: per-spec summary
- [x] 2.1 Write failing tests for `lane`, `tokens_by_step`, `agent_runs`, `build_seconds`, `findings.by_status`, `verify_rounds_total`, old fields unchanged, second run byte-identical (covers: METRICS-BASELINE-AC02)
- [x] 2.2 Extract `is_verify_failure` from `verify_rounds` (covers: METRICS-BASELINE-AC02; reuse: plugin/cli/src/specone/state.py:797)
- [ ] 2.3 New keys in `summarize`; summary schema (covers: METRICS-BASELINE-AC02; reuse: `summarize` (plugin/cli/src/specone/metrics.py:147), `parse_time` (plugin/cli/src/specone/state.py:757), `STATUSES` (plugin/cli/src/specone/findings.py:75), `_same_summary` (plugin/cli/src/specone/metrics.py:189))

Phase 3: summary across specs
- [x] 3.1 Write failing tests for `metrics summary`: lanes, `missing_summary`, median/min/max, nulls, no specs exit 0, `unreadable` exit 1, no file written, text line per lane (covers: METRICS-BASELINE-AC03)
- [ ] 3.2 Add the `summary` action and `metrics-summary-1` schema (covers: METRICS-BASELINE-AC03; reuse: `load_specs` (plugin/cli/src/specone/spec.py:306), `load_state(spec=)` (plugin/cli/src/specone/status.py:59), `load_metrics` (plugin/cli/src/specone/metrics.py:56))

Phase 4: docs
- [ ] 4.1 cli-json.md rows, ARCHITECTURE.md row, CLI-METRICS History line (covers: METRICS-BASELINE-AC01, METRICS-BASELINE-AC02, METRICS-BASELINE-AC03; new pattern: docs only)

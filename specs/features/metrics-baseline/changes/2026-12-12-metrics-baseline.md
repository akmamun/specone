# Change note: Measure every build the same way (METRICS-BASELINE)

- Type: feature
- Date: 2026-12-12
- Spec: `specs/features/metrics-baseline/spec.md`
- Commit range: 6e893cb..HEAD

## What changed

`specone metrics add --tokens <n> --agents <k>` now records how many agents a
step ran (null when not given; tokens and agents are never estimated). The
spec skill's tokens line names `--agents <k>`. `specone metrics record` adds
to each spec's summary: its lane, tokens per step, agent runs, build time
(from the last approval to the last move), findings by status and the
lifetime count of failed verify rounds; existing fields are unchanged.
The new `specone metrics summary` gives, per lane, the number of finished
specs, how many have tokens, and the median, minimum and maximum of tokens,
agent runs, build time, verify rounds and waived findings. It writes
nothing. A spec whose state or metrics file cannot be read, or whose stored
summary is malformed, is listed under `unreadable` (exit 1) instead of
stopping the command. State and metrics files are now read through the
project's bounded reader (no file over 1 MB, no symlink).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| METRICS-BASELINE-AC01: Agent runs with tokens | new | plugin/cli/tests/test_metrics_baseline.py, plugin/cli/tests/test_metrics.py |
| METRICS-BASELINE-AC02: More in the per-spec summary | new | plugin/cli/tests/test_metrics_baseline.py |
| METRICS-BASELINE-AC03: Summary across specs | new | plugin/cli/tests/test_metrics_baseline.py |

## Decisions made during the work

- CLI-METRICS (amended, owner-approved with this spec): History line only,
  AC text unchanged. Its AC01 entry-shape test now expects `agents` on
  tokens entries (task 1.1.1, added to the plan when the implementer
  stopped on the conflict).
- Review fixes (security and spec compliance, all minor): stored summary
  values must be finite numbers of 0 or more (integers up to 10^15); read
  and parse errors (including deep nesting and over-long numbers) are
  isolated per spec; reads use the bounded reader shared with findings.
- Owner, verify spec sync: Constraints for the bounded reader, a non-object
  summary listed as unreadable (code fix) and unloadable `spec.md` files
  left out; `build_seconds` is null when a history time cannot be parsed.
- No waivers and no forced moves.

## Follow-ups

- The one-time format migration in `plugin/cli/src/specone/upgrade.py`
  still reads `state.json` and `metrics.json` without the bounded reader.
- Large finite floats in a hand-edited summary are not range-checked (no
  crash; a median can print as `Infinity`).
- Baseline (token plan step 2): collect 5 comparable builds per lane with
  `specone metrics summary` before any token cut (D0050 gate).

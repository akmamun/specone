feat(METRICS-BASELINE): Measure every build the same way

## What changed

`metrics add` records agent runs with tokens (`--agents <k>`, never estimated). `metrics record` adds lane, tokens per step, agent runs, build time, findings by status and lifetime verify rounds to each spec's summary. New `specone metrics summary` gives median, min and max per lane across finished specs, writes nothing, and lists a spec with an unreadable or malformed file under `unreadable` (exit 1). State and metrics files are read through the bounded reader. The spec skill names `--agents <k>`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| METRICS-BASELINE-AC01 | Agent runs with tokens | plugin/cli/tests/test_metrics_baseline.py, plugin/cli/tests/test_metrics.py |
| METRICS-BASELINE-AC02 | More in the per-spec summary | plugin/cli/tests/test_metrics_baseline.py |
| METRICS-BASELINE-AC03 | Summary across specs | plugin/cli/tests/test_metrics_baseline.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red (first) | `make -C ../.. test` | 2 | 2026-12-12T11:28:50Z |
| green (last) | `make -C ../.. test` | 0 | 2026-12-12T12:32:42Z |

Verify: `make -C ../.. check` passed (exit 0).

## Review

- By severity: 0 blocker, 0 major, 6 minor, 0 nit.
- By lens: task 1, spec-compliance 2, security 3.
- 6 fixed, 0 open, 0 waived.

## Waivers

Waivers: none

## Change note

[changes/2026-12-12-metrics-baseline.md](changes/2026-12-12-metrics-baseline.md)

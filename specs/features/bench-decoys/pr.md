feat(BENCH-DECOYS): measure false alarms of the security audit with more decoys and a clean app

## What changed

- The two sample apps of the security benchmark have 9 decoys each instead of 5: harmless code that looks risky. The answer key says for each one why it is correct.
- A third, small sample app has no planted problem. Every code finding there counts as a false alarm. `make security-bench SET=clean` runs it and writes its own block in `docs/security.md`.
- That run writes a result only when the security reviewer read every app file and returned a finished answer. A scan that stops early is never shown as 0 false alarms.
- `CONTRIBUTING.md` says what to do when a run finds a real weakness that we did not plan: keep the measured number, fix the app for the next run and add a dated note. `docs/security.md` lists these notes.
- Weaknesses that were in the sample apps by accident are fixed. The planted problems and the scoring rules did not change.

Known limits:

- One run on one small app is noisy. The docs claim no general rate of false alarms.
- The second app was not run again: its published table is from 2026-12-26, with 5 decoys.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| BENCH-DECOYS-AC01 | new | `plugin/cli/tests/test_bench_decoys.py` |
| BENCH-DECOYS-AC02 | new | `plugin/cli/tests/test_bench_decoys.py` |
| BENCH-DECOYS-AC03 | new | `plugin/cli/tests/test_bench_decoys.py`, `evals/agent/tests/test_runner.py` |
| BENCH-DECOYS-AC04 | new | `plugin/cli/tests/test_bench_decoys.py` |

## Red and green

See `state.json`.

## Waivers

Waivers: none

## Change note

[changes/2026-12-29-bench-decoys.md](changes/2026-12-29-bench-decoys.md)

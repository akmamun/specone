# Change note: Measure false alarms of the security audit with more decoys and a clean app (BENCH-DECOYS)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/bench-decoys/spec.md`
- Review: see `review.sarif`.

## What changed

- The two sample apps of the security benchmark have 9 decoys each instead of 5: harmless code that looks risky. The answer key says for each one why it is correct.
- A third, small sample app has no planted problem. Every code finding there counts as a false alarm. `make security-bench SET=clean` runs it and writes its own block in `docs/security.md`.
- That run writes a result only when the security reviewer read every app file and returned a finished answer. A scan that stops early is never shown as 0 false alarms.
- `CONTRIBUTING.md` says what to do when a run finds a real weakness that we did not plan: keep the measured number, fix the app for the next run and add a dated note. `docs/security.md` lists these notes.
- Weaknesses that were in the sample apps by accident are fixed. The planted problems and the scoring rules did not change.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| BENCH-DECOYS-AC01 | new | `plugin/cli/tests/test_bench_decoys.py` |
| BENCH-DECOYS-AC02 | new | `plugin/cli/tests/test_bench_decoys.py` |
| BENCH-DECOYS-AC03 | new | `plugin/cli/tests/test_bench_decoys.py`, `evals/agent/tests/test_runner.py` |
| BENCH-DECOYS-AC04 | new | `plugin/cli/tests/test_bench_decoys.py` |

## Decisions made during the work

- Approval: akmamun approved the spec on 2026-12-29 and accepted the three recommended answers.
- Amended by History lines: SECURITY-BENCH-AC01, SECURITY-BENCH-AC03, SECURITY-COVERAGE-AC02 and SECURITY-HARDEN-AC08 (the decoy count).
- A security review read the sample apps before the first run, and its points were fixed first.
- First results (2026-12-29): 12 of 12 found, 100% precision, 0 of 9 decoys flagged; 0 false alarms on the clean app.

## Follow-ups

- One run on one small app is noisy. The docs claim no general rate of false alarms.
- The second app was not run again: its published table is from 2026-12-26, with 5 decoys.

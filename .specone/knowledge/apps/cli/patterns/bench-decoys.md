# Security benchmark sample apps (BENCH-DECOYS)

- Paths: `evals/seeds/security-bench*/`, `evals/security-bench/`, `scripts/security_bench.py`
- Pattern: `SETS` in `scripts/security_bench.py` has one entry per sample app. A ground truth with `"clean": true` is scored as false alarms only; a `strict` set writes a result only when every check of its scenario passed.
- Rule: every new seed file is read once for real weaknesses before the first paid run. A weakness we did not plan is fixed for the next run and noted in `docs/security.md`; the ground truth never changes to raise a score.

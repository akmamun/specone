# Design: Measure false alarms of the security audit with more decoys and a clean app (BENCH-DECOYS)

## Host plan

None.

## Approach

- Seeds: 4 new decoy files in each sample app, and a new seed `security-bench-clean` of plain functions over `sqlite3` (standard library only). It is copied over the same fixture, so the `pytest` advisory makes the skill write a report.
- Ground truth: every decoy gets a `why`; `ground-truth-clean.json` has `"clean": true` and empty lists.
- Scorer: `score` returns a clean result when `clean` is true; `render` prints the findings and `False alarms: <n>`. Nothing changes for the other two sets.
- Run: `SETS` gets a `clean` entry marked strict: the runner's JSON must name one scenario that ran, with no failed check, before anything is written.
- Scenario: one `subagent` check with a new `result_match` key (the reviewer must return `"status": "ok"`) and one `Read` check per app file of the clean seed.
- Rejected: labels in the seed (`# ok:`), because the agent would see them.
- Risk: a seed file with a real weakness. A second reviewer reads every new file before the first paid run.

## Files to change

| File | Change | ACs |
|---|---|---|
| evals/seeds/security-bench/app/ | 4 decoys | AC01 |
| evals/seeds/security-bench-more/ | 4 decoys; `USER` line; amount check in `wallet.py` | AC01, AC04 |
| evals/seeds/security-bench-clean/ | new clean app | AC02 |
| evals/security-bench/ | `why` fields, clean ground truth, scenario 03 | AC01, AC02, AC03 |
| scripts/security_bench.py | clean scoring, `--set clean`, strict run | AC03 |
| Makefile | the comment of the target names `SET=clean` | AC03 |
| CONTRIBUTING.md | the rule for accidental weaknesses, the release bullet | AC04 |
| docs/security.md | the clean app, its block, the dated notes | AC03, AC04 |
| evals/agent/runner.py | `result_match` on the `subagent` check | AC03 |
| evals/README.md | the new seed and scenario | AC03 |
| plugin/cli/tests/ | new tests; the decoy count in the existing ones | AC01, AC02, AC03, AC04 |

## Test plan

- AC01, AC02: read the seeds and ground truths as text; one regex per guard.
- AC03: small hand-written SARIF files; a stub runner with a failed check, unreadable JSON and no report.
- AC04: the text of the two documents.

## Tasks

1. [x] Decoys and their reasons in both sample apps (BENCH-DECOYS-AC01).
2. [x] The clean app and its ground truth (BENCH-DECOYS-AC02).
3. [x] Clean scoring, the strict run and scenario 03 (BENCH-DECOYS-AC03).
4. [x] The rule in CONTRIBUTING.md and the notes in docs/security.md (BENCH-DECOYS-AC04).

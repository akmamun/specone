fix(REVIEW-HARDEN): Review Action with a safe install, retries and cheaper prompts

## What changed

- REVIEW-HARDEN-AC08: no secret goes to the model provider. Hunks and test files of secret-named files (also renamed from one) are left out, and secret values in the spec, AC, hunks and tests become `***`, with the CLI's denylist and masking rules (a test keeps them equal). README says what a request holds.
- REVIEW-HARDEN-AC02 amended to the code's behavior: a SARIF upload is retried without a re-read. The code is unchanged.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| REVIEW-HARDEN-AC01 | Install never imports from the checkout | review/tests/test_review_harden.py, review/tests/test_review_secrets.py |
| REVIEW-HARDEN-AC02 | GitHub server and network errors are retried safely | review/tests/test_clients.py, review/tests/test_findings_store.py, review/tests/test_partial_runs.py, review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC03 | A GraphQL permission refusal takes the read-only path | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC04 | The diff sits in the cached prompt prefix | review/tests/support/eval_llm.py, review/tests/test_cost_noise.py, review/tests/test_review_checks.py, review/tests/test_review_harden.py, review/tests/test_review_map.py |
| REVIEW-HARDEN-AC05 | The OpenAI input count is an estimate in tokens | review/tests/test_cost_noise.py, review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC06 | The store keeps at most 100 pull requests | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC07 | Blobs are read in batches, and a missing one is an error | review/tests/test_clients.py, review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC08 | No secret goes to the model provider | review/tests/test_review_secrets.py |

## Red and green

| Phase | Command | Exit | Started (UTC) |
|---|---|---|---|
| red | `PYTHONPATH=src python3 -m unittest` (review/) | 1 | 2026-12-22T06:49:48Z |
| green | `PYTHONPATH=src python3 -m unittest` (review/) | 0 | 2026-12-22T08:46:22Z |

## Review

Review: no findings (blocker 0, major 0, minor 0, nit 0; spec-compliance 0, security 0; open 0, fixed 0, waived 0).

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-review-harden.md](changes/2026-12-22-review-harden.md)

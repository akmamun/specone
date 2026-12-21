feat(REVIEW-HARDEN): Review Action with a safe install, retries and cheaper prompts

## What changed

- Install step uses `python -P -m pip`: nothing from the pull request's checkout is imported.
- GitHub 5xx, dropped connections and timeouts are retried 3 times (2, 4, 8 s) for idempotent calls; a review, reply or SARIF upload is resent only after a re-read shows it is missing, so a review is never posted twice. At most 7 sends per call.
- A call that keeps failing gives a `github_error` partial: summary with all findings and the failed call, all outputs, no store move, fail closed unless `fail-on: never`.
- A GraphQL `FORBIDDEN` / "Resource not accessible" reply takes the read-only path, like a REST 403.
- The diff hunks moved into the cached prompt prefix (same for every AC, both passes and correctness); `PROMPT_VERSION` 4; a one-call spec sends no cache marker.
- `llm-provider: openai` counts input tokens as ceil(bytes / 3); README rows updated.
- The findings store keeps at most 100 pull request states; entries are never pruned.
- Tree blobs are read in batches of at most 64 MB; a missing blob is a named review error.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| REVIEW-HARDEN-AC01 | Install never imports from the checkout | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC02 | GitHub server and network errors are retried safely | review/tests/test_review_harden.py, review/tests/test_clients.py, review/tests/test_findings_store.py, review/tests/test_partial_runs.py |
| REVIEW-HARDEN-AC03 | A GraphQL permission refusal takes the read-only path | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC04 | The diff sits in the cached prompt prefix | review/tests/test_review_harden.py, review/tests/test_cost_noise.py, review/tests/test_review_checks.py, review/tests/test_review_map.py, review/tests/support/eval_llm.py |
| REVIEW-HARDEN-AC05 | The OpenAI input count is an estimate in tokens | review/tests/test_review_harden.py, review/tests/test_cost_noise.py |
| REVIEW-HARDEN-AC06 | The store keeps at most 100 pull requests | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC07 | Blobs are read in batches, and a missing one is an error | review/tests/test_review_harden.py, review/tests/test_clients.py |

## Red and green

| Phase | Command | Exit | Started (UTC) |
|---|---|---|---|
| red | `PYTHONPATH=src python3 -m unittest` (review/) | 1 | 2026-12-21T00:47:43Z |
| green | `PYTHONPATH=src python3 -m unittest` (review/) | 0 | 2026-12-21T01:08:50Z |
| verify | `make -C .. check` (review/) | 0 | 2026-12-21T01:18:02Z |

## Review

- By severity: blocker 0, major 0, minor 1, nit 0.
- By lens: spec-compliance 1, security 0.
- Status: open 1 (F1, minor), fixed 0, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-21-review-harden.md](changes/2026-12-21-review-harden.md)

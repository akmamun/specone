# Change note: Review Action with a safe install, retries and cheaper prompts (REVIEW-HARDEN)

- Type: feature
- Date: 2026-12-21
- Spec: `specs/features/review-harden/spec.md`
- Commit range: 525e8e8a2e0a9a3ecb98d61cb6b7e61c096a53d8..HEAD

## What changed

- The install step runs `python -P -m pip`, so a `pip.py` or `pip/` in the pull request's checkout is never imported.
- GitHub server errors (500 to 599), dropped connections and timeouts are retried up to 3 times after 2, 4 and 8 seconds for GET, PUT, PATCH, GraphQL and the git blob, tree and commit POSTs. Creating a review, replying and uploading SARIF are sent again only after a re-read of the pull request shows they did not land, so a review is never posted twice. Rate-limit retries count separately: a call is sent at most 7 times.
- A call that still fails ends the GitHub phase with a new `github_error` partial: the summary lists every finding and names the call and its status (or "no response"), all eight outputs are set, the store is not moved, and the job fails unless `fail-on: never`. Before the LLM step it ends the run like a rate limit; a store save that still fails keeps the "store not updated" note.
- A GraphQL `FORBIDDEN` or "Resource not accessible" reply is treated like a REST 403: the run takes the read-only path, in trusted runs too, and a refused thread resolve keeps the posted review link.
- Prompts: one system text; the cached prefix now holds both task instructions, the spec without its ACs and every hunk `H1..Hn`, identical for each AC, both passes and the correctness call. `PROMPT_VERSION` is `specone-review-prompt/4`, so earlier results are not reused. A spec with a single call sends no cache marker.
- With `llm-provider: openai`, input tokens are estimated as ceil(bytes / 3); the README rows for `budget-usd` and `max-input-tokens` say so.
- The findings store keeps the state of at most 100 pull requests (this run's and the 99 highest others), also after a merge retry; finding entries are never pruned.
- Tree blobs are read in `git cat-file --batch` calls of at most 64 MB, sizes first from `--batch-check`; a missing or odd object is a review error naming it.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| REVIEW-HARDEN-AC01 | new | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC02 | new | review/tests/test_review_harden.py, review/tests/test_clients.py, review/tests/test_findings_store.py, review/tests/test_partial_runs.py |
| REVIEW-HARDEN-AC03 | new | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC04 | new | review/tests/test_review_harden.py, review/tests/test_cost_noise.py, review/tests/test_review_checks.py, review/tests/test_review_map.py, review/tests/support/eval_llm.py |
| REVIEW-HARDEN-AC05 | new | review/tests/test_review_harden.py, review/tests/test_cost_noise.py |
| REVIEW-HARDEN-AC06 | new | review/tests/test_review_harden.py |
| REVIEW-HARDEN-AC07 | new | review/tests/test_review_harden.py, review/tests/test_clients.py |

## Decisions made during the work

- D0056 item 5 changes COST-NOISE-AC05 (the stable prefix now holds the hunks) and COST-NOISE-AC04 for `llm-provider: openai` (an estimate); a History line in the COST-NOISE spec records it.
- Older tests that asserted the old behavior were updated where they contradict the new ACs (no AC text changed): a 5xx is now retried (test_clients, test_partial_runs), the FINDINGS-STORE-AC06 "unreadable ref" example is now a 403 because a 5xx that stays ends the run (test_findings_store), and prompt-layout checks read the hunks and instructions from the prefix and the task from the user text (test_cost_noise, test_review_checks, test_review_map, the eval oracle).
- No waivers and no forced moves.

## Follow-ups

- F1 (minor, fixed 2026-12-21 after done): `run._one_call_prefixes` repeated the rule of when `checks.AcReviewer` makes its correctness call; run.py now asks `AcReviewer.calls()`.

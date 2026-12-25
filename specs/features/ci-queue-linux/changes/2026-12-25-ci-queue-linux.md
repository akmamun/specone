# Change note: The merge queue runs the macOS check on Linux; real macOS runs on main (CI-QUEUE-LINUX)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/ci-queue-linux/spec.md`
- Commit range: 81846b2a..HEAD
- Review: 2 findings; by severity: blocker 0, major 1, minor 1, nit 0; by lens: spec-compliance 1, task 1; open 1, fixed 1, waived 0.

## What changed

- In the merge queue, `os-tests (macos-latest)` now runs on `ubuntu-latest` with every step after checkout skipped. The required check reports in seconds and never waits for a macOS runner, so a queued pull request is no longer dropped when no macOS runner is free.
- `ci.yml` runs on every push to `main` (whole workflow, `branches: [main]` only, no tags). The real macOS tests run there and on the manual run (`gh workflow run ci --ref <branch>`).
- The Windows shards, `check` and `mass` run in the merge queue as before. The 6 required checks do not change.
- The `ci.yml` comments and CONTRIBUTING say where macOS runs and name the residual risk: a macOS-only failure is first seen on `main` after the merge. CONTRIBUTING's release steps say to wait for the push run on `main` to pass `os-tests (macos-latest)` before tagging.
- The old CI tests that pinned the step condition and the triggers now read one shared `RUNS_ON` and `OS_STEP_IF`; CI-FAST-AC01 and CI-CACHE-AC02 got History lines (AC text unchanged).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-QUEUE-LINUX-AC01 | new | plugin/cli/tests/test_ci_queue_linux.py, test_ci_fast.py, test_ci_cache.py, test_ci_speed.py, test_upgrade_release.py |
| CI-QUEUE-LINUX-AC02 | new | plugin/cli/tests/test_ci_queue_linux.py, test_ci_queue_macos.py, test_ci_hygiene.py, test_ci_speed.py, test_ci_docs_fast.py, test_ci_fast.py, test_fetch_release_tag.py |
| CI-QUEUE-LINUX-AC03 | new | plugin/cli/tests/test_ci_queue_linux.py |

## Decisions made during the work

- Owner answers (2026-12-25): wait for macOS on the push run before tagging; keep `cache-warm.yml`; a push runs the whole workflow.
- The amends of the approved ACs in Constraints are run once per spec, with the combined CI-QUEUE-LINUX and CI-WINDOWS-PR wording, during CI-WINDOWS-PR's build (batch audit: fewer owner re-approvals).
- Waived review findings: none. Forced moves: none.
- Open minor finding: CI-FAST-AC01's test change needed a History line; the line was added in this commit (the end review at HEAD closes it).

## Follow-ups

- Only provable after the merge: that a push to `main` starts `ci` and runs the real macOS tests, and that no merge-queue run is cancelled for lack of a macOS runner. Check with `gh run list --workflow ci.yml --event push --branch main` and `gh run list --workflow ci.yml --event merge_group --limit 20`.
- 5 queue runs (not 3) were cancelled on 2026-12-24: 51575885442, 51629023680, 51631855734, 51635702723, 51635634287.
- Owner: `review-smoke (macos-latest)` is cancelled the same way for lack of a macOS runner (pull request runs 51627587498, 51637338050). No AC of this spec covers `review-smoke`; it is off now (`SPECONE_REVIEW_SMOKE=false`). Before turning it on again, drop or move its macOS entry in its own spec.
- `make check` verify runs failed twice under a local load of 160 to 290 (the coverage part; `make test` passed, 5386 tests); see the verify records.

# Change note: Windows tests on every pull request (CI-WINDOWS-PR)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/ci-windows-pr/spec.md`
- Commit range: 52973bd8..HEAD
- Review: 6 findings; by severity: blocker 0, major 0, minor 3, nit 3; by lens: spec-compliance 6; open 0, fixed 6, waived 0.

## What changed

- Every pull request to `main` now runs both Windows shards for real (`os-tests (windows-latest, 1)` and `(windows-latest, 2)`, `--jobs 8 --shard K/2`), with no path filter. A Windows-only failure shows on the pull request, before it is queued.
- `os-tests (macos-latest)` still reports from Linux with its steps skipped on a pull request and in the merge queue (CI-QUEUE-LINUX); `mass` still skips its steps on a pull request. The required checks do not change.
- The `os-tests` and `mass` comments, CONTRIBUTING's "Where CI runs each check" item and its manual-run note say a pull request runs lint, types, the Linux tests and the Windows tests, and that the manual run is for macOS.
- The tests that pinned the old `runs-on` and step condition read the shared `RUNS_ON` and `OS_STEP_IF` constants; the two CI-QUEUE-LINUX-AC02 runner tests also cite CI-WINDOWS-PR-AC01.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-WINDOWS-PR-AC01 | new | plugin/cli/tests/test_ci_windows_pr.py, test_ci_queue_linux.py, test_ci_queue_macos.py, test_ci_docs_fast.py, test_ci_speed.py, test_ci_hygiene.py, test_ci_cache.py, test_upgrade_release.py |
| CI-WINDOWS-PR-AC02 | new | plugin/cli/tests/test_ci_windows_pr.py |

## Decisions made during the work

- Owner (2026-12-25): a pull request run may take as long as Windows shard 1. The spec's Purpose said the shards took 3 to 7 minutes; shard 1 actually took 377 to 555 s (6.3 to 9.3 min) in runs 51575885442, 51629023680, 51631855734, 51635702723, 51635634287, 51623176181 and 51616724015, so a pull request run gets as long as shard 1, longer than `check` (about 7 min). The measure "the slower Windows shard ends no later than the slower `check` job" is replaced by "a pull request run ends when Windows shard 1 ends (about 6.5 to 9.3 min)".
- The amends of the approved ACs that both CI specs name run once per spec, with the combined CI-QUEUE-LINUX and CI-WINDOWS-PR wording, right after this spec is done (batch audit: fewer owner re-approvals); each amended spec goes back to the owner for approval.
- One `make check` verify run timed out at 900 s while other builds were loading the machine; the run recorded no output, so no load figure. The run at the done commit is the one that counts; see the verify records.
- Reverses the GUARD-WINDOWS open-question decision (manual run instead of Windows on every pull request); the manual run stays, for macOS.
- Waived review findings: none. Forced moves: none.

## Follow-ups

- After the merge: `gh run view <id> --json jobs` on the next 10 pull request runs for the shard and `check` times, and the next batch's merge-queue failures by OS.

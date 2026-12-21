# Design: The merge queue does not wait on macOS runners (CI-QUEUE-MACOS)

## Host plan

None.

## Approach

- `.github/workflows/ci.yml`, job `os-tests`: keep `os: [macos-latest, windows-latest]` with no `exclude`; set `runs-on: ${{ github.event_name == 'merge_group' && matrix.os == 'macos-latest' && 'ubuntu-latest' || matrix.os }}`. The job name stays `os-tests (macos-latest)` (it comes from the matrix value), so the required check reports; its steps and their `if:` are unchanged, so in the merge queue they run the suites on Linux. A comment says why and names the residual risk.
- Undo the earlier `exclude` and the CI-CACHE matrix parser change (no exclude left), with its History line.

Rejected: `exclude` in the merge queue (branch protection requires `os-tests (macos-latest)`, review F2); skipping steps (changes the CI-HYGIENE-AC02 step conditions); dropping the required check (macOS would no longer block pull requests).

## Files to change

| File | Change | ACs |
|---|---|---|
| .github/workflows/ci.yml | `os-tests` `runs-on` expression, comment | CI-QUEUE-MACOS-AC01 |

## New dependencies

None.

## Tasks

- [ ] 1.1 Test: `plugin/cli/tests/test_ci_queue_macos.py` (CI-QUEUE-MACOS-AC01); reuse: plugin/cli/tests/test_ci_tool_check.py:17 (`job_block`)
- [ ] 2.1 Code: the `os-tests` `runs-on` and comment (CI-QUEUE-MACOS-AC01); new pattern: no job chooses its runner by event yet

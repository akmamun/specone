# Design: Windows tests on every pull request (CI-WINDOWS-PR)

## Host plan

None.

## Approach

Start from the ci.yml that CI-QUEUE-LINUX leaves (all its ACs assumed to hold). Set os-tests `runs-on` to `${{ matrix.os == 'macos-latest' && (github.event_name == 'pull_request' || github.event_name == 'merge_group') && 'ubuntu-latest' || matrix.os }}`. Give every step after checkout the same `if: matrix.os != 'macos-latest' || (github.event_name != 'pull_request' && github.event_name != 'merge_group')`: no leading `!`, so YAML needs no `${{ }}`. A matrix value in a step `if:` already exists at ci.yml:57. `mass`, the triggers and the concurrency rule stay as they are.
Rejected: a path filter (spec: a skipped check stays pending, and a job-level filter needs a dependency); a job-level `if:` (the matrix names would never report); a separate Windows job (changes the required check names).
Risk: other tests pin the old expression or pass a context without `matrix.os`; task 2.2 fixes them.

## Files to change

| File | Change | ACs |
|---|---|---|
| .github/workflows/ci.yml | os-tests `runs-on`, the step `if:` lines, the job comment | CI-WINDOWS-PR-AC01, CI-WINDOWS-PR-AC02 |
| CONTRIBUTING.md | the "Where CI runs each check" item and the manual-run note | CI-WINDOWS-PR-AC02 |
| plugin/cli/tests/test_ci_windows_pr.py | New: tests for AC01 and AC02 | CI-WINDOWS-PR-AC01, CI-WINDOWS-PR-AC02 |
| plugin/cli/tests/test_ci_queue_macos.py, test_ci_queue_linux.py, test_ci_docs_fast.py, test_ci_speed.py, test_ci_cache.py, test_ci_hygiene.py, test_ci_fast.py, test_fetch_release_tag.py, test_upgrade_release.py, test_guard_windows.py | Pin the combined expression instead of the old one | CI-WINDOWS-PR-AC01 |
| specs/features/{ci-speed,ci-queue-macos,ci-docs-fast,ci-hygiene,cli-hardening,ci-fetch-tags,cli-windows,upgrade-test,guard-windows}/spec.md | Amend edits, once per spec with the combined CI-QUEUE-LINUX and CI-WINDOWS-PR wording; GUARD-WINDOWS gets a History line | CI-WINDOWS-PR-AC01, CI-WINDOWS-PR-AC02 |
| specs/features/{ci-fast,ci-cache}/spec.md | CI-QUEUE-LINUX's own amends (CI-FAST-AC03, CI-CACHE-AC01), run in the same batch | CI-WINDOWS-PR-AC01 |
| specs/features/ci-queue-linux/spec.md | History line: its amends ran in this batch | CI-WINDOWS-PR-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (unittest, re) | >=3.11 | stack.md |
| GitHub Actions expressions (`&&`, `\|\|`, `matrix` in a step `if:`) | not versioned | code in .github/workflows/ci.yml |

## New dependencies

None.

## Tasks

- [ ] 1.1 Write failing tests for AC01 in test_ci_windows_pr.py: runner and step result for each entry and event (pull_request, merge_group, push, workflow_dispatch, schedule); one shared `if:`; steps run exactly when the runner equals `matrix.os`; the Windows test command is `--jobs 8 --shard K/2`; `pull_request` has `branches: [main]` and no `paths`; no `needs` and no job-level `if:`; `mass` is skipped on a pull request (covers: CI-WINDOWS-PR-AC01; reuse: evaluate (plugin/cli/tests/test_ci_docs_fast.py:34), render (plugin/cli/tests/test_ci_speed.py:63), os_tests/runs_on (plugin/cli/tests/test_ci_queue_macos.py:21), steps (plugin/cli/tests/test_ci_tool_check.py:37))
- [ ] 1.2 Write failing tests for AC02: the os-tests comment and the CONTRIBUTING item say a pull request runs Windows (2 shards) and skips macOS, the fixture matrix, the tool check and the benchmark, and name CI-WINDOWS-PR; the manual-run note says macOS and names GUARD-WINDOWS-AC03 (covers: CI-WINDOWS-PR-AC02; reuse: comments (plugin/cli/tests/test_ci_speed.py:87), job_block (plugin/cli/tests/test_ci_tool_check.py:17))
- [ ] 1.3 Update the tests that pin the CI-QUEUE-LINUX expression to the combined one (test_ci_queue_macos.py RUNS_ON, test_ci_docs_fast.py CASES, test_ci_speed.py, test_ci_cache.py EVENT_RUNNER, test_ci_hygiene.py, test_fetch_release_tag.py, test_upgrade_release.py, test_guard_windows.py, test_ci_queue_linux.py) (covers: CI-WINDOWS-PR-AC01; reuse: evaluate (plugin/cli/tests/test_ci_docs_fast.py:34))
- [ ] 2.1 ci.yml: the combined `runs-on` and the shared step `if:` on every os-tests step after checkout (covers: CI-WINDOWS-PR-AC01; reuse: step-skip pattern (.github/workflows/ci.yml:82))
- [ ] 2.2 Update the os-tests job comment, the CONTRIBUTING "Where CI runs each check" item and the manual-run note (covers: CI-WINDOWS-PR-AC02; reuse: existing text)
- [ ] 3.1 After verify, edit the ACs named in this spec's and CI-QUEUE-LINUX's Constraints to the combined final wording and run `specone amend <ID> --source CI-WINDOWS-PR` once per spec (`--source CI-QUEUE-LINUX` for CI-FAST and CI-CACHE, which only it changes); add the GUARD-WINDOWS History line for the reversed decision and a CI-QUEUE-LINUX History line (covers: CI-WINDOWS-PR-AC01, CI-WINDOWS-PR-AC02; reuse: specone amend)

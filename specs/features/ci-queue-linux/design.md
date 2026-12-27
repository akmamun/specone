# Design: The merge queue runs the macOS check on Linux; real macOS runs on main (CI-QUEUE-LINUX)

## Host plan

None.

## Approach

Keep the CI-DOCS-FAST pattern (`.github/workflows/ci.yml:82`, :102-123): one event expression for `runs-on`, the matching condition on every `os-tests` step after checkout, no job-level `if:`.
- runs-on: `${{ (github.event_name == 'pull_request' || (github.event_name == 'merge_group' && matrix.os == 'macos-latest')) && 'ubuntu-latest' || matrix.os }}`
- each step after checkout: `if: github.event_name != 'pull_request' && (github.event_name != 'merge_group' || matrix.os != 'macos-latest')`. No leading `!`, so YAML needs no `${{ }}`. Steps can already read `matrix` (ci.yml:57).
- `on:` gets `push: branches: [main]` after `merge_group:`. Concurrency, mass, check and matrix stay unchanged.
- Docs: the os-tests, mass and workflow_dispatch comments, plus the CONTRIBUTING item and the release-wait line in its release steps.

Rejected:
- a job-level `if:` (the matrix name would never report);
- a separate push-only macOS job (a second way; needs a new name);
- a macOS-only push trigger condition (the owner chose the whole workflow).

Risk: a macOS-only bug is first seen on `main` (accepted in the spec).

## Files to change

| File | Change | ACs |
|---|---|---|
| .github/workflows/ci.yml | push trigger, runs-on, os-tests step ifs, comments | CI-QUEUE-LINUX-AC01, CI-QUEUE-LINUX-AC02, CI-QUEUE-LINUX-AC03 |
| CONTRIBUTING.md | "Where CI runs each check" item; release wait before tagging | CI-QUEUE-LINUX-AC03 |
| plugin/cli/tests/test_ci_queue_linux.py | New: tests for AC01-AC03 | CI-QUEUE-LINUX-AC01, CI-QUEUE-LINUX-AC02, CI-QUEUE-LINUX-AC03 |
| plugin/cli/tests/test_ci_queue_macos.py, test_ci_hygiene.py, test_ci_speed.py, test_ci_docs_fast.py, test_ci_fast.py, test_ci_cache.py, test_fetch_release_tag.py, test_upgrade_release.py | old pins of the triggers, `runs-on` and the step condition move to the new text | CI-QUEUE-LINUX-AC01, CI-QUEUE-LINUX-AC02 |
| specs/features/ci-speed/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC02 |
| specs/features/ci-fast/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC01 |
| specs/features/ci-queue-macos/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC02 |
| specs/features/ci-docs-fast/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC02 |
| specs/features/ci-hygiene/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC02 |
| specs/features/cli-hardening/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC02 |
| specs/features/ci-fetch-tags/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC02 |
| specs/features/cli-windows/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC02 |
| specs/features/upgrade-test/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC02 |
| specs/features/guard-windows/spec.md | amend (Constraints) | CI-QUEUE-LINUX-AC03 |
| specs/features/ci-cache/spec.md | amend AC01; AC02 History line (Constraints) | CI-QUEUE-LINUX-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| GitHub Actions expressions (`==`, `!=`, `&&`, `\|\|`, `()`; `matrix` in runs-on and step if) | hosted runner service, no version | code in .github/workflows/ci.yml:57, :82 |
| `on: push: branches` trigger | hosted runner service, no version | code in .github/workflows/cache-warm.yml |
| Python unittest | python >=3.11 | stack.md |

## New dependencies

None.

## Tasks

### Phase 1: tests
- [x] 1.1 Write failing tests for AC01: exact `on:` set, push has only `branches: [main]`, concurrency group/cancel unchanged (covers: CI-QUEUE-LINUX-AC01; reuse: on_events/on_block (plugin/cli/tests/test_ci_fast.py:52, :47), render/context (plugin/cli/tests/test_ci_speed.py:50, :63))
- [x] 1.2 Write failing tests for AC02: per entry x event (pull_request, merge_group, push, workflow_dispatch, schedule), the runner, steps run iff runner == matrix.os, one shared `if` on every step after checkout; the matrix/keys (no exclude, name, needs or job if; timeout 30). Do not pin Windows on pull_request (covers: CI-QUEUE-LINUX-AC02; reuse: evaluate (plugin/cli/tests/test_ci_docs_fast.py:34), job_block/steps (plugin/cli/tests/test_ci_tool_check.py:17, :37), step_if/job_keys (plugin/cli/tests/test_ci_hygiene.py:45, :36))
- [x] 1.3 Write failing tests for AC03: os-tests comment and CONTRIBUTING item say Linux runner, steps skipped, never waits for a macOS runner, push to main and manual run, CI-QUEUE-LINUX, residual risk; no comment says the queue runs macOS; no "as in the merge queue"; release wait line; same 6 required checks (covers: CI-QUEUE-LINUX-AC03; reuse: comments (plugin/cli/tests/test_ci_speed.py:87), REQUIRED (:38))
- [x] 1.4 Update the old pins listed in Files to change: one shared RUNS_ON in test_ci_queue_macos.py and OS_STEP_IF in test_ci_hygiene.py; STEP_IF stays for mass (covers: CI-QUEUE-LINUX-AC01, CI-QUEUE-LINUX-AC02; reuse: RUNS_ON (plugin/cli/tests/test_ci_queue_macos.py:18), STEP_IF (plugin/cli/tests/test_ci_hygiene.py:26))

### Phase 2: workflow and docs
- [x] 2.1 ci.yml: the push trigger, the new runs-on and the shared step if on every os-tests step after checkout; the os-tests, mass and workflow_dispatch comments; CONTRIBUTING "Where CI runs each check" item and the release wait (covers: CI-QUEUE-LINUX-AC01, CI-QUEUE-LINUX-AC02, CI-QUEUE-LINUX-AC03; reuse: CI-DOCS-FAST pattern (.github/workflows/ci.yml:82))

### Phase 3: amends (after verify, no code)
- [ ] 3.1 Edit the ACs named in Constraints and run `specone amend <ID>`, once per spec with the combined CI-QUEUE-LINUX and CI-WINDOWS-PR wording, in CI-WINDOWS-PR's build (fewer owner re-approvals); CI-CACHE-AC02 and CI-FAST-AC01 get History lines only (done here) (covers: CI-QUEUE-LINUX-AC02; reuse: specone amend (plugin/cli/src/specone/amend.py:1))

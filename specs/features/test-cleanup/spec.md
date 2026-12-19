---
id: TEST-CLEANUP
title: Robust temp folder cleanup in the test suite
status: active
owner: akmamun
app: cli
code:
  - plugin/cli/tests/git_support.py
  - plugin/cli/tests/support.py
  - plugin/cli/tests/test_dist.py
  - plugin/cli/tests/test_approve_no_id.py
  - plugin/cli/tests/test_hardening.py
  - plugin/cli/tests/test_windows.py
  - plugin/cli/tests/test_test_cleanup.py
tests: []
depends_on: []
last_reviewed: 2026-12-19
---

# Robust temp folder cleanup in the test suite

## Purpose

Two full test runs on 2026-12-19 failed with `OSError: [Errno 66] Directory not empty` while a test deleted its temporary folder holding a `.git` folder. A re-run passed each time, so it is most likely a race in test cleanup (inferred; the failing module was not recorded). Flaky runs waste CI time and hide real failures.

## Requirements

- When a test removes a temporary project that holds a git repository, the system shall not fail on files git writes in the background.

## Acceptance criteria

### TEST-CLEANUP-AC01: Temporary git projects are removed reliably

- **Given** the CLI test suite's shared helpers `git_env()` (`plugin/cli/tests/git_support.py`) and `rmtree_force()` (`plugin/cli/tests/support.py`)
- **When** a test runs git or specone in a temporary project and then removes it
- **Then** `git_env()` also sets `gc.auto=0`, `maintenance.auto=false` and `core.fsmonitor=false` through `GIT_CONFIG_COUNT`
- **And** when removal raises `OSError` with `errno.ENOTEMPTY`, `rmtree_force()` waits briefly and removes the folder once more; if that also fails, it raises an error that names the folder and the files left in it
- **And** the temporary git repositories in `test_dist.py` are removed through `rmtree_force()`, and the direct git subprocess calls in `test_approve_no_id.py`, `test_hardening.py` and `test_windows.py` use `git_env()`

## Constraints and non-goals

- Owner decision 2026-12-19: fix in v0.28.0.
- Test code only; no change to the CLI's own git calls.
- Extend `git_env()` and `rmtree_force()`; add no new helper module. A unit test proves the retry with a patched removal that fails once.
- No new dependency.

## Glossary

- **git gc / maintenance:** housekeeping git may start by itself in the background.
- **File-system monitor (`core.fsmonitor`):** a git helper process that watches the folder.
- **ENOTEMPTY:** "directory not empty" (errno 66 on macOS, 39 on Linux), raised when a file appears while a folder is deleted.

## Open questions

## History

- 2026-12-19: Created (owner decision for v0.28.0); spec review applied (5 findings).
- 2026-12-19: Done (full lane); change note changes/2026-12-19-test-cleanup.md.

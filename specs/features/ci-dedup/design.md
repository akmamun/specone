# Design: CI-DEDUP

## Host plan

None.

## Approach

The `check` job runs `make check` once on 3.11 and only typecheck and coverage, in parallel, on 3.15. `mass` waits for `changes` and skips its steps for docs-only changes, failing closed like `os-tests`; `evals/` counts as code. The clone tests build their source repo once per class.

## Files to change

- .github/workflows/ci.yml (AC01, AC02)
- scripts/ci_changes.py (AC02)
- plugin/cli/tests/test_tools.py (AC03)

## Tasks

- [ ] 1. CI and tests: tests then each check once, mass after changes, one clone fixture (CI-DEDUP-AC01, CI-DEDUP-AC02, CI-DEDUP-AC03). reuse: Makefile:68 (check recipe), scripts/ci_changes.py:24 (is_docs)

# Design: CI-WINDOWS-FAST

## Host plan

None.

## Approach

`scripts/par_tests.py` gets `work_list(projects)`: every project's `discover()` modules as `(project, module)` pairs, sorted by file size (biggest first), ties by project-relative POSIX path. `run_all` uses it through a new `run_work` that takes the ordered pairs; `run_modules` keeps its dict form for `scripts/test_spec.py`. `discover` is unchanged. The `os-tests` step passes `--jobs 8` only on `windows-latest` with a matrix expression.

## Files to change

- scripts/par_tests.py (AC01)
- .github/workflows/ci.yml (AC02)
- specs/features/ci-fast/spec.md (History line, AC02)
- plugin/cli/tests/test_ci_windows_fast.py (AC01, AC02)

## Tasks

- [x] 1. Tests for CI-WINDOWS-FAST-AC01 and CI-WINDOWS-FAST-AC02 in plugin/cli/tests/test_ci_windows_fast.py. reuse: plugin/cli/tests/test_test_fast.py:55 (load), plugin/cli/tests/test_ci_fast.py:38 (suite_step)
- [x] 2. work_list in scripts/par_tests.py (CI-WINDOWS-FAST-AC01). reuse: scripts/par_tests.py:45 (discover)
- [x] 3. Windows-only --jobs 8 in .github/workflows/ci.yml and the CI-FAST History line (CI-WINDOWS-FAST-AC02). reuse: .github/workflows/ci.yml:114

## How par_tests orders test modules across suites

- Use: `scripts/par_tests.py:52` (`work_list(projects)` puts every project's `discover()` modules into one queue of `(project, module)` pairs, biggest file first across all projects, ties by project-relative POSIX path; `run_all` and `run_modules` both run through `run_work`, each module in its own project folder with that project's `src` on `PYTHONPATH`)
- Helper: `work_list` and `run_work` in `scripts/par_tests.py`
- Paths: `scripts/par_tests.py`
<!-- source: scripts/par_tests.py:52, updated: 2026-12-22 -->

## Worker count per OS in CI

The `os-tests` step passes `--jobs 8` only on `windows-latest` through a matrix expression (`${{ matrix.os == 'windows-latest' && '--jobs 8' || '' }}`); macOS and `make test` keep par_tests' default of one worker per CPU. The tests mostly wait on child processes, so Windows runs more workers than its 4 cores. Tests that check the os-tests command must allow this expression before `plugin/cli review`.

- Paths: `.github/workflows/ci.yml`, `plugin/cli/tests/test_ci_windows_fast.py`, `plugin/cli/tests/test_windows.py`
<!-- source: .github/workflows/ci.yml:122, updated: 2026-12-22 -->

# Patterns (cli): CI-HYGIENE

## How CI skips slow jobs on a pull request and still reports the checks

- Use: `.github/workflows/ci.yml:88` (os-tests `runs-on` is `ubuntu-latest` on a pull request and for the macOS entry in the merge queue, else `matrix.os`; every step after checkout has the same `if:` (`.github/workflows/ci.yml:108`), true exactly when the runner equals `matrix.os`; no `needs` and no job-level `if:`, so the required check names still report; `mass` keeps `if: github.event_name != 'pull_request'`)
- Paths: `.github/workflows/ci.yml`

<!-- source: .github/workflows/ci.yml:88, updated: 2026-12-25 -->

## Parallel OS checks

The macOS and Windows jobs run `python scripts/par_tests.py plugin/cli review` from the repository root; each Windows job adds `--jobs 8 --shard <n>/2` (CI-SPEED). The merge queue runs both Windows shards for real and reports `os-tests (macos-latest)` from a Linux runner with its steps skipped; real macOS tests run on every push to `main` and on the manual run (CI-QUEUE-LINUX). Before tagging a release, wait until the push run on `main` passes `os-tests (macos-latest)`.

<!-- source: .github/workflows/ci.yml:128, updated: 2026-12-25 -->

## How a test loads a repo script

- Use: `plugin/cli/tests/test_ci_hygiene.py:201` (`load("release")` to take `VERSION_PLACES`/`DOC_FILES` from the script, not a copy)
- Helper: `load` in `plugin/cli/tests/test_test_fast.py` (imports `scripts/<name>.py` from its file with `importlib.util.spec_from_file_location`; fails with `scripts/<name>.py missing`)
- Paths: `plugin/cli/tests/test_test_fast.py`, `plugin/cli/tests/test_ci_hygiene.py`

<!-- source: plugin/cli/tests/test_test_fast.py:57, updated: 2026-12-12 -->

## How a test reads a CI job from ci.yml

- Use: `plugin/cli/tests/test_ci_hygiene.py:116` (`job_block(self.text, "os-tests")`, then `steps(block)` to check each step)
- Helper: `job_block` and `steps` in `plugin/cli/tests/test_ci_tool_check.py` (plain text by indentation, no YAML dependency)
- Paths: `plugin/cli/tests/test_ci_tool_check.py`, `plugin/cli/tests/test_ci_hygiene.py`

<!-- source: plugin/cli/tests/test_ci_tool_check.py:17, updated: 2026-12-12 -->

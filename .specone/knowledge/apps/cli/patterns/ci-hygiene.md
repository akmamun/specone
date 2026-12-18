# Patterns (cli): CI-HYGIENE

## How CI skips slow jobs on a docs-only pull request

- Use: `.github/workflows/ci.yml:88` (each `os-tests` step after checkout has `if: needs.changes.outputs.code != 'false'`; the job has `needs: changes` and no job-level `if:`, so its required check names still report)
- Helper: `decide` in `scripts/ci_changes.py` (the `changes` job at `.github/workflows/ci.yml:42` runs it with `fetch-depth: 0` and passes EVENT/BASE/HEAD through `env`, never inline; `code=false` only for a `pull_request` whose `git diff --name-status` paths are all docs (`is_docs`); any other event, a bad SHA or a git error gives `code=true` and one stderr line)
- Paths: `scripts/ci_changes.py`, `.github/workflows/ci.yml`

<!-- source: scripts/ci_changes.py:74, updated: 2026-12-12 -->

## Parallel OS checks

The macOS and Windows jobs run `python scripts/par_tests.py plugin/cli review`
from the repository root. The runner sets each suite's working directory
and import path. Check both job logs for module, test and worker counts.
Pull requests and merge groups run CI. Tag releases run independent checks.

<!-- source: .github/workflows/ci.yml:107, updated: 2026-12-18 -->

## How a test loads a repo script

- Use: `plugin/cli/tests/test_ci_hygiene.py:108` (`mod = load("ci_changes")`; also `load("release")` at `plugin/cli/tests/test_ci_hygiene.py:453` to take `VERSION_PLACES`/`DOC_FILES` from the script, not a copy)
- Helper: `load` in `plugin/cli/tests/test_test_fast.py` (imports `scripts/<name>.py` from its file with `importlib.util.spec_from_file_location`; fails with `scripts/<name>.py missing`)
- Paths: `plugin/cli/tests/test_test_fast.py`, `plugin/cli/tests/test_ci_hygiene.py`

<!-- source: plugin/cli/tests/test_test_fast.py:57, updated: 2026-12-12 -->

## How a test reads a CI job from ci.yml

- Use: `plugin/cli/tests/test_ci_hygiene.py:351` (`job_block(self.text, "os-tests")`, then `steps(block)` to check each step)
- Helper: `job_block` and `steps` in `plugin/cli/tests/test_ci_tool_check.py` (plain text by indentation, no YAML dependency)
- Paths: `plugin/cli/tests/test_ci_tool_check.py`, `plugin/cli/tests/test_ci_hygiene.py`

<!-- source: plugin/cli/tests/test_ci_tool_check.py:17, updated: 2026-12-12 -->

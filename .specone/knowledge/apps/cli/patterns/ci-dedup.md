## How a CI job skips its slow steps on a docs-only pull request and still fails closed

- Use: `.github/workflows/ci.yml:132` (`mass`: `needs: changes` plus job-level `if: ${{ !cancelled() }}`, so the job runs even when `changes` fails; each step after checkout has `if: needs.changes.outputs.code != 'false'`, so only an explicit `false` skips them and the required check still reports)
- Helper: `is_docs` in `scripts/ci_changes.py` (Markdown under `plugin/`, `review/src/` and `evals/` counts as code; `evals/` Markdown feeds the mass fixtures and eval seeds)
- Paths: `.github/workflows/ci.yml`, `scripts/ci_changes.py`
<!-- source: .github/workflows/ci.yml:132, updated: 2026-12-22 -->

## How a slow end-to-end test class shares one built fixture

- Use: `plugin/cli/tests/test_tools.py:299` (`setUpClass` builds the source repo and project once in `cls.enterClassContext(tempfile.TemporaryDirectory())`; each test clones into its own subfolder of `cls.tmp`)
- Helper: `dist_project` in `plugin/cli/tests/test_tools.py` (a `@staticmethod` taking the temp folder; asserts through a plain `unittest.TestCase()` because no test instance exists yet)
- Paths: `plugin/cli/tests/test_tools.py`
<!-- source: plugin/cli/tests/test_tools.py:299, updated: 2026-12-22 -->

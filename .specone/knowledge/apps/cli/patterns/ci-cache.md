## How CI fills the pip cache on main

- Use: `.github/workflows/cache-warm.yml:16` (job `warm` runs on push to main and workflow_dispatch; `setup-python` with `cache: pip` and `cache-dependency-path: requirements-dev.txt`, then only `pip install --require-hashes -r requirements-dev.txt`; no tests, no lint)
- Helper: `cached_setups` and `all_cached_setups` in `plugin/cli/tests/test_ci_cache.py` read the runner and Python pairs that `ci.yml` caches and that the warm job lists, with small text helpers and no YAML library; CI-CACHE-AC02 keeps the two lists equal, so add a new cached Python setup to both files
- Paths: `.github/workflows/cache-warm.yml`, `.github/workflows/ci.yml`, `plugin/cli/tests/test_ci_cache.py`
- Why: `ci.yml` runs only on pull requests and the merge queue, so its saved caches sit on refs no other run can read. The warm job sets `timeout-minutes: 10` and `fail-fast: false`, as `ci.yml` does.
<!-- source: .github/workflows/cache-warm.yml:16, updated: 2026-12-19 -->

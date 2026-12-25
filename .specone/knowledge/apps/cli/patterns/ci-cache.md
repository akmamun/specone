## How CI fills the pip cache on main

- Use: `.github/workflows/cache-warm.yml:16` (job `warm` runs on push to main and workflow_dispatch; `setup-python` with `cache: pip` and `cache-dependency-path: requirements-dev.txt`, then only `pip install --require-hashes -r requirements-dev.txt`; no tests, no lint)
- Helper: `cached_setups` and `all_cached_setups` in `plugin/cli/tests/test_ci_cache.py` read the runner and Python pairs that `ci.yml` caches and that the warm job lists, with small text helpers and no YAML library; CI-CACHE-AC02 keeps the two lists equal, so add a new cached Python setup to both files
- Paths: `.github/workflows/cache-warm.yml`, `.github/workflows/ci.yml`, `plugin/cli/tests/test_ci_cache.py`
- Why: `ci.yml` runs on pull requests, the merge queue, push to `main` and the manual run (CI-QUEUE-LINUX-AC01); its pull-request and merge-queue caches sit on refs no other run can read. The owner kept the warm job on 2026-12-25; it may be dropped in its own spec once a push run's cache save is seen working. The warm job sets `timeout-minutes: 10` and `fail-fast: false`, as `ci.yml` does.
<!-- source: .github/workflows/ci.yml:9, updated: 2026-12-25 -->

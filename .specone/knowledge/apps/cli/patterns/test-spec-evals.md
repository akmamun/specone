## How make test-spec finds a spec's eval tool tests

- Use: `scripts/test_spec.py:27` (`default_projects`: the CLI and review suites, then each `evals/<tool>` with a `tests/` folder, listed at run time)
- Helper: tests under `evals/<tool>/tests` run with `evals/<tool>` as the working directory; no loader modules in `plugin/cli/tests`; `make evals` is a `make check` job
- Paths: `scripts/test_spec.py`, `scripts/par_tests.py`, `Makefile`
<!-- source: scripts/test_spec.py:27, updated: 2026-12-28 -->

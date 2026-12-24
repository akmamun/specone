## INSTALL-DIST: a maintainer check that runs external tools without touching the real HOME

- Use: `Box.env` builds each child env from the `KEEP_ENV` allowlist plus `LC_*`, with a fresh empty `HOME` per path and `SPECONE_NO_UPDATE_CHECK=1`; `check()` gives each path its own `tempfile.TemporaryDirectory`; `main()` refuses to run (exit 1) when the temp folder is under the real `HOME`; `run()` has a time limit and no shell. Missing `claude` or network gives `skipped (...)` rows.
- Helper: `run`, `Box`, `KEEP_ENV` in `scripts/install_check.py`. Tests swap the module-level `run`, `have_claude` and `have_network` with `mock.patch.object` and a recording fake (`plugin/cli/tests/test_install_check.py`).
- Paths: `scripts/install_check.py`, `plugin/cli/tests/test_install_check.py`
<!-- source: scripts/install_check.py:170, updated: 2026-12-25 -->

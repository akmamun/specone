## How a test stays portable to Windows

<!-- source: plugin/cli/tests/test_agent_loop_lock.py:58, updated: 2026-12-27 -->
- Use: `plugin/cli/tests/test_agent_loop_lock.py:58` (a multi-line program goes to a file, run as `python <file>`, since `cmd.exe` cannot carry a multi-line `python -c`)
- Helper: a fake home sets both `HOME` and `USERPROFILE` (`Path.home()` reads `USERPROFILE` on Windows, `plugin/cli/tests/test_install_check.py:164`); a test that leaves a lock open in-process releases it in `addCleanup` before the temp folder goes (`plugin/cli/tests/test_clean_run.py:338`)
- Paths: `plugin/cli/tests/test_agent_loop_lock.py`, `plugin/cli/tests/test_install_check.py`, `plugin/cli/tests/test_clean_run.py`

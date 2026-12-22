## UPDATE-NOTICE: Only `specone next` asks GitHub

Only `specone next` asks GitHub (`GET https://api.github.com/repos/visieai/specone/releases/latest`, `User-Agent` only) for the latest release: at most once a day, 2-second timeout, response capped at 1 MiB, result cached in `specone/latest-release.json` in the user cache folder; any failure is silent. Off with `SPECONE_NO_UPDATE_CHECK`, `CI` or `[updates] check = false`; owner steps call `run_next` with `update=False` (UPDATE-NOTICE).

- Paths: `plugin/cli/src/specone/update.py`
<!-- source: plugin/cli/src/specone/update.py:21, updated: 2026-12-22 -->

## UPDATE-NOTICE: The CLI test package sets `SPECONE_NO_UPDATE_CHECK=1` by default so no

The CLI test package sets `SPECONE_NO_UPDATE_CHECK=1` by default so no test reaches the network; tests of the update check turn it back on themselves (UPDATE-NOTICE-AC02).

- Paths: `plugin/cli/tests/__init__.py`
<!-- source: plugin/cli/tests/__init__.py:25, updated: 2026-12-22 -->

## CLI-INIT: App detection

App detection (`find_apps`): the root app is always named after the project folder; a sub-folder app takes its `package.json` `name` as a slug, else its folder name. A no-manifest package folder (`__init__.py` + `tests/`) inside a folder with a Python marker is part of that app, not an app of its own (CLI-INIT-AC01, CLI-INIT-AC08).

- Paths: `plugin/cli/src/specone/stack/apps.py`
<!-- source: plugin/cli/src/specone/stack/apps.py:271, updated: 2026-12-22 -->

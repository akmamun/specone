## FLOW-SHIP: specone pr` pushes only a `done` spec, only from the branch `specone b

`specone pr` pushes only a `done` spec, only from the branch `specone branch <ID> --dry-run` names (never the main branch), then reuses an open PR (`gh pr list --head`) before `gh pr create` with the body in a temp file; git and `gh` run as argument lists, never `--force` (FLOW-SHIP-AC02).

- Paths: `plugin/cli/src/specone/pr.py`
<!-- source: plugin/cli/src/specone/pr.py:110, updated: 2026-12-22 -->

## How init writes an optional GitHub workflow

- Use: `plugin/cli/src/specone/init.py:1139` (the canonical example): `_check_workflow_file` calls `_workflow_file(root, path, template name, code prefix)`, which renders `templates/<name>.yml.tmpl` with `{{VERSION}}`, never changes an existing file and warns `<prefix>_exists` (not written by specone) or `<prefix>_outdated` (older specone first line). Add the new prefix to the flag map in `_workflow_file`.
- Helper: `_workflow_file` in `plugin/cli/src/specone/init.py`
- Paths: `plugin/cli/src/specone/init.py`, `plugin/cli/src/specone/templates/specone-check.yml.tmpl`, `plugin/cli/src/specone/templates/specone-audit.yml.tmpl`
<!-- source: plugin/cli/src/specone/init.py:1147, updated: 2026-12-22 -->

## FLOW-SHIP: branch.is_fix` reads the current round of moves; for a spec whose last

`branch.is_fix` reads the current round of moves; for a spec whose last move is to `done` it reads the round that move ended, so a done fix spec keeps its `fix/` branch (FLOW-SHIP-AC02).

- Paths: `plugin/cli/src/specone/branch.py`
<!-- source: plugin/cli/src/specone/branch.py:121, updated: 2026-12-22 -->

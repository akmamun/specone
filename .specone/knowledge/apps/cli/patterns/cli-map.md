## How we find a spec's own commits

- Use: `plugin/cli/src/specone/map.py:176` (`_own_files`: the non-merge commits whose subject has the scope `(<id>)`, else the first-parent non-merge commits); also `findings.task_range` and `workflow._task_trailers` for task commits
- Helper: `scope_re` in `plugin/cli/src/specone/branch.py` (the one Conventional Commits scope regex, case ignored); never inline the regex again
- Paths: `plugin/cli/src/specone/branch.py`, `plugin/cli/src/specone/map.py`, `plugin/cli/src/specone/findings.py`, `plugin/cli/src/specone/workflow.py`

<!-- source: plugin/cli/src/specone/branch.py:53, updated: 2026-12-25 -->

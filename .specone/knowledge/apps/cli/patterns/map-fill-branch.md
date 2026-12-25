## How we list commits with their changed files

- Use: `commit_files(root, *args)` in `plugin/cli/src/specone/branch.py:63`: one `git log -z --name-only --no-renames --relative` parse that returns (is a merge, subject, files) per commit, or None when git fails; `findings scope` and `map --fill` (`map._commits`) both call it; never parse `git log` output again
- Paths: `plugin/cli/src/specone/branch.py`, `plugin/cli/src/specone/map.py`, `plugin/cli/src/specone/findings.py`

<!-- source: plugin/cli/src/specone/branch.py:63, updated: 2026-12-25 -->

## How a path becomes a front matter entry

- Use: `_safe_entry` in `plugin/cli/src/specone/map.py:244`: a path with a character in `_UNSAFE_ENTRY` (list syntax, control characters, U+0085, U+2028, U+2029: every break `str.splitlines` splits at) becomes its nearest safe parent folder, so no path adds lines to `spec.md`
- Paths: `plugin/cli/src/specone/map.py`

<!-- source: plugin/cli/src/specone/map.py:152, updated: 2026-12-25 -->

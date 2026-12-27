## How init plans and writes Codex roles

<!-- source: plugin/cli/src/specone/codex_agents.py:91, updated: 2026-12-27 -->
- Use: `plugin/cli/src/specone/codex_agents.py:91` (`plan`: seven `specone-<role>` TOML files in `.codex/agents/`, rendered from the bundled portable `references/<role>.md` (`_render`). It keeps an existing file and reserves a name already defined in another file. A differing file, a taken name or a missing reference is `not_added` with a reason, never a write)
- Helper: `unsafe_directory` (`plugin/cli/src/specone/codex_agents.py:74`, lstat, refuses links, junctions and non-folders) is the one real-folder check, used by `_unsafe_hook_folder` (`plugin/cli/src/specone/init.py:1156`). `apply_plan` refuses a `.codex/` or hook path under a link and creates new files with mode `x` (`plugin/cli/src/specone/init.py:1793`). `_commit_command` names each written role file (`plugin/cli/src/specone/init.py:1881`)
- Paths: `plugin/cli/src/specone/codex_agents.py`, `plugin/cli/src/specone/init.py`, `plugin/cli/tests/test_codex_agents.py`

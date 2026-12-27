## How skills share one file across a skill tree

<!-- source: plugin/cli/src/specone/tools.py:562, updated: 2026-12-27 -->
- Use: `plugin/cli/src/specone/tools.py:562` (`_sibling_links`: `SKILL_FILE_RE` turns `${CLAUDE_PLUGIN_ROOT}/skills/<skill>/<f>` into `../specone-<skill>/<f>`; `SIBLING_CODE_RE` makes a code-span mention a Markdown link)
- Helper: keep one copy (the question rules: `plugin/skills/spec/questions.md`) and name it in code form, never as a `]( ... )` link; the copies resolve because init writes every `specone-*` copy side by side. `refs`/`resolve` (`plugin/cli/tests/test_questions_once.py:78`) check that every reference in both trees resolves
- Paths: `plugin/cli/src/specone/tools.py`, `plugin/skills/spec/questions.md`, `plugin/cli/tests/test_questions_once.py`

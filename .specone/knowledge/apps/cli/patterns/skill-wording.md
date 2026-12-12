# Patterns (cli): SKILL-WORDING

## How a skill names an agent file so the portable copy ships it

- Use: `plugin/skills/fix/SKILL.md:180` (in prose: agent file `${CLAUDE_PLUGIN_ROOT}/agents/test-writer.md`, or `${CLAUDE_SKILL_DIR}/references/test-writer.md`; in other tools, `references/test-writer.md` in this skill's folder)
- Helper: `render_portable` in `plugin/cli/src/specone/tools.py` (run through `make skills`; only `SKILL.md` is scanned, and only `${CLAUDE_PLUGIN_ROOT}/agents|templates/<file>` mentions ship a file)
- Paths: `plugin/cli/src/specone/tools.py`, `plugin/skills/fix/SKILL.md`

<!-- source: plugin/cli/src/specone/tools.py:390, updated: 2026-12-12 -->

## How a step asks for only the knowledge it uses

- Use: `plugin/skills/implement/full-lane.md` (`specone context <ID> --task <n> --role <role> --json`)
- Helper: `ROLE_KNOWLEDGE` and `_role_keeps` in `plugin/cli/src/specone/context.py` (one table: role -> file names kept, plus app-only files); `--role` choices come from its keys
- A new role is one table row plus its schema enum value and its row in docs/cli-json.md
- Paths: `plugin/cli/src/specone/context.py`
<!-- source: plugin/cli/src/specone/context.py:84, updated: 2026-12-15 -->

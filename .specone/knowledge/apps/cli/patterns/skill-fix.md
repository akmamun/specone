## How a fix keeps its change type through specone amend

- Use: the fix skill edits the AC first, then runs `specone amend <ID> --note - --json` with stdin `fix: <bug>`; only a `blocked` spec moves before the edit (to `spec_review`, note `fix: <bug>; answer: <answer>`). amend passes the raw note to every state move it makes (`draft`, `spec_review`), so `is_fix` in `branch.py` finds a `fix:` note in the current round and `specone context` reports `change_type: fix` for the done step's `- Type: fix` and the `fix/` branch. A reopen that skips the `fix:` prefix is typed `feature`.
- Paths: `plugin/skills/fix/SKILL.md`, `plugin/cli/src/specone/amend.py`, `plugin/cli/src/specone/branch.py`
<!-- source: plugin/cli/src/specone/amend.py:112, updated: 2026-12-22 -->

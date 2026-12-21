# Patterns from FIX-DEPS-INIT

## Where shared spec helpers live

- Use: `validate` must load no command module (a CLI test checks it): shared spec helpers such as `app_for` and `spec_test` live in project.py, not workflow.py (FIX-DEPS-INIT-AC06).
- Paths: `plugin/cli/src/specone/project.py`, `plugin/cli/src/specone/validate.py`

<!-- source: plugin/cli/src/specone/project.py:149, updated: 2026-12-21 -->

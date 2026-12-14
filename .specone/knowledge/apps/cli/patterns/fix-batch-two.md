## How test classes share helpers

- Use: `plugin/cli/tests/test_hardening_batch.py:211` (`ReviewHelpers`, a base class with helper methods and no `test_` methods; `ReviewHashAC03Test`, `ReviewHashMoreAC03Test` and `DoneFilesAC01Test` derive from it)
- Helper: `ReviewHelpers` in `plugin/cli/tests/test_hardening_batch.py` (never derive from another test class to reuse its helpers: its `test_` methods are then collected again under the subclass)
- Paths: `plugin/cli/tests/test_hardening_batch.py`
<!-- source: plugin/cli/tests/test_hardening_batch.py:211, updated: 2026-12-14 -->

## How we write inline code in a skill

- Use: `plugin/cli/tests/test_fix_batch_two.py:235` (the test reads every `plugin/skills/*/SKILL.md` and every portable `specone-*/SKILL.md` and fails on a code span that opens on one line and closes on another)
- Helper: `split_spans` in `plugin/cli/tests/test_fix_batch_two.py` (keep each inline code span, such as a shown command, on one line; break the line before or after the span)
- Paths: `plugin/cli/tests/test_fix_batch_two.py`
<!-- source: plugin/cli/tests/test_fix_batch_two.py:190, updated: 2026-12-14 -->

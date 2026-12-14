## How a user skill ends its reply (closing Next rule)

- Use: `plugin/skills/spec/SKILL.md:237` (the paragraph starting "Always end every reply with exactly one `Next:` line"; the same text is in all 6 user skills and their `specone-*` portable copies)
- Helper: `closing_rule` in `plugin/cli/tests/test_next_hint.py` (finds the paragraph by `RULE_START`; the test checks all 12 copies)
- Paths: `plugin/skills/spec/SKILL.md`, `plugin/cli/tests/test_next_hint.py`
<!-- source: plugin/skills/spec/SKILL.md:237, updated: 2026-12-14 -->

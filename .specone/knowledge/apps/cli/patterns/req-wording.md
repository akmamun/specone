## How validate quotes spec text in a message

- Use: `plugin/cli/src/specone/validate.py:596` (the `requirement_form` message)
- Helper: `_quote` in `plugin/cli/src/specone/validate.py` (cuts to 200 characters plus `...`; writes each control character 0x00-0x1f, 0x7f-0x9f as `\xNN`, so a spec cannot send terminal control sequences)
- Paths: `plugin/cli/src/specone/validate.py`
<!-- source: plugin/cli/src/specone/validate.py:563, updated: 2026-12-15 -->

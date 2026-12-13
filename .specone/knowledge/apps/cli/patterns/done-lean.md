## How we document a JSON output with two shapes

- Use: `docs/schemas/testrun-1.schema.json:4` (`run` or `skipped` + `proof` in one object; top-level `required` lists only the shared fields)
- Helper: `_SUPPORTED` in `plugin/cli/tests/schema_check.py` (no `oneOf`/`anyOf`; put every shape's properties in one `properties` and say which shape applies in each `description`)
- Paths: `docs/schemas/testrun-1.schema.json`, `plugin/cli/tests/schema_check.py`
<!-- source: plugin/cli/tests/schema_check.py:17, updated: 2026-12-14 -->

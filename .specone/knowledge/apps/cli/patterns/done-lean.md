## How we document a JSON output with two shapes

- Use: `docs/schemas/testrun-1.schema.json:199` (top-level `oneOf`: one branch requires `run`, the other requires `skipped` and `proof`; each branch lists its allowed keys as empty schemas under `properties` and sets `additionalProperties: false`, so a mixed payload matches no branch. The full property schemas stay in the top-level `properties`, and the top-level `required` lists only the shared fields)
- Helper: `check` in `plugin/cli/tests/schema_check.py` (supports `oneOf`: exactly one branch must match; `anyOf` and any keyword outside `_SUPPORTED` raise `ValueError`)
- Paths: `docs/schemas/testrun-1.schema.json`, `plugin/cli/tests/schema_check.py`
<!-- source: plugin/cli/tests/schema_check.py:117, updated: 2026-12-14 -->

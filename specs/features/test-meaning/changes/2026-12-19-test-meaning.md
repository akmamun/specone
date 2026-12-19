# Change note: Tests check meaning, not layout (agent rule) (TEST-MEANING)

- Type: feature
- Date: 2026-12-19
- Spec: `specs/features/test-meaning/spec.md`
- Commit range: main..feat/test-meaning

## What changed

- The test-writer agent's Rules: a test checks facts, not layout; for text, config or docs it normalizes whitespace, line breaks and quoting first, unless the AC is about layout.
- The implementer agent's test-looks-wrong rule: when a test fails only because a correct file is laid out differently, it returns `blocked` and never reshapes the file.
- The 3 portable copies were regenerated with `make skills`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| TEST-MEANING-AC01 | new | `plugin/cli/tests/test_test_meaning.py` |

## Decisions made during the work

- Owner, 2026-12-19: add the rule in v0.28.0, after an agent reshaped a correct YAML block to fit a strict test.
- Review: no findings.

## Follow-ups

-

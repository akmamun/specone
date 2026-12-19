feat(TEST-MEANING): agents check facts, not layout

## What changed

- test-writer: tests of text, config or docs normalize layout before asserting (unless the AC is about layout).
- implementer: a test failing only on a correct, differently laid out file means `blocked`, never reshaping the file.
- Portable copies regenerated.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| TEST-MEANING-AC01 | Both agents carry the rule | `plugin/cli/tests/test_test_meaning.py` |

## Red and green

| Phase | Command | Exit code |
|---|---|---|
| red | `make -C ../.. test` | 2 |
| green | `make -C ../.. test` | 0 |

## Review

Review: no findings

## Waivers

Waivers: none

## Change note

[changes/2026-12-19-test-meaning.md](changes/2026-12-19-test-meaning.md)

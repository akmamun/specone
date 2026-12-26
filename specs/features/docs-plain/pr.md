fix(DOCS-PLAIN): AC05 self-check runs only when the spec is done

## What changed

- The DOCS-PLAIN-AC05 test of this spec's own review state now runs only
  once the spec is `done`. Before, it read the live `review.sarif` in
  every state, so an open DOCS-PLAIN finding failed `make check` for every
  other spec.
- A new test checks that the self-check skips for a state that is not
  `done`, even with an open finding. No AC was added or changed.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DOCS-PLAIN-AC01 | CONTRIBUTING has a short writing guide | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC02 | make check fails on filler and British spelling | plugin/cli/tests/test_docs_plain.py, plugin/cli/tests/test_security_coverage.py |
| DOCS-PLAIN-AC03 | Each repeated fact has one home | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC04 | The docs are rewritten in plain US English | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC05 | A fresh review, then a final review | plugin/cli/tests/test_docs_plain.py |

## Red and green

- Red: phase red, `make -C ../.. test-spec SPEC=DOCS-PLAIN`, exit 2, 2026-12-26T18:13:45Z (1.6 s).
- Green: phase green, `make -C ../.. test-spec SPEC=DOCS-PLAIN`, exit 0, 2026-12-26T18:14:18Z (0.9 s).

## Review

Review: 24 findings; by severity: blocker 0, major 4, minor 11, nit 9; by lens: spec-compliance 13, task 11; open 0, fixed 24, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-docs-plain.md](changes/2026-12-27-docs-plain.md)

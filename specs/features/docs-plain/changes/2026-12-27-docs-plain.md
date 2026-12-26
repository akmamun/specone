# Change note: Plain, consistent user docs, checked in make check (DOCS-PLAIN)

- Type: fix
- Date: 2026-12-27
- Spec: `specs/features/docs-plain/spec.md`
- Commit range: 3eca7329..75456dc5
- Review: 24 findings; by severity: blocker 0, major 4, minor 11, nit 9; by lens: spec-compliance 13, task 11; open 0, fixed 24, waived 0.

## What changed

- The DOCS-PLAIN-AC05 test of this spec's own review state now runs only
  once the spec is `done`. Before, it read the live `review.sarif` in
  every state, so an open DOCS-PLAIN finding failed `make check` for every
  other spec.
- A new test checks that the self-check skips for a state that is not
  `done`, even with an open finding. No AC was added or changed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| DOCS-PLAIN-AC01 | unchanged | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC02 | unchanged | plugin/cli/tests/test_docs_plain.py, plugin/cli/tests/test_security_coverage.py |
| DOCS-PLAIN-AC03 | unchanged | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC04 | unchanged | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC05 | unchanged (test fix) | plugin/cli/tests/test_docs_plain.py |

## Decisions made during the work

- No waived findings and no forced moves.
- The owner reopened the spec as a fix with no AC change (2026-12-27).
  The earlier change note `changes/2026-12-26-docs-plain.md` stays as it is.

## Follow-ups

- None.

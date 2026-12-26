# Change note: Plain, consistent user docs, checked in make check (DOCS-PLAIN)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/docs-plain/spec.md`
- Commit range: 3eca7329..53838668
- Review: 24 findings; by severity: blocker 0, major 4, minor 11, nit 9; by lens: spec-compliance 13, task 11; fixed 21, open 3 (F22, F23 and F24, fixed and waiting for the next review), waived 0.

## What changed

- CONTRIBUTING.md has a short "Writing docs" guide: US English, short
  sentences, active voice, one home per fact.
- `make check` runs a doc check. It fails on a filler word, a British
  spelling, an em dash or a sentence over 40 words, and names the file and
  line.
- Each repeated fact (install line, Python and Claude Code versions, tool
  list, spec states) has one home page; other pages link to it.
- The README and user docs are rewritten in plain US English without
  changing what they say. The README is 2,500 words or fewer.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| DOCS-PLAIN-AC01 | new | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC02 | new | plugin/cli/tests/test_docs_plain.py, plugin/cli/tests/test_security_coverage.py |
| DOCS-PLAIN-AC03 | new | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC04 | new | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC05 | new | plugin/cli/tests/test_docs_plain.py |

## Decisions made during the work

- No waived findings and no forced moves.
- Owner answers (2026-12-25): README 2,500 words or fewer; guide in
  CONTRIBUTING; the doc check fails `make check`; record the rules as
  D0061 at done.
- Build decisions with no AC change are listed in the spec's History.

## Follow-ups

- None. D0061 (writing rules) is written in this change, and nits F13
  and F14 (task 3.2) are fixed and closed by a fresh task 3.2 review.

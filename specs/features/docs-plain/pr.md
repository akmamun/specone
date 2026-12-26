feat(DOCS-PLAIN): Plain, consistent user docs, checked in make check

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

| AC | Title | Tests |
|---|---|---|
| DOCS-PLAIN-AC01 | CONTRIBUTING has a short writing guide | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC02 | make check fails on filler and British spelling | plugin/cli/tests/test_docs_plain.py, plugin/cli/tests/test_security_coverage.py |
| DOCS-PLAIN-AC03 | Each repeated fact has one home | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC04 | The docs are rewritten in plain US English | plugin/cli/tests/test_docs_plain.py |
| DOCS-PLAIN-AC05 | A fresh review, then a final review | plugin/cli/tests/test_docs_plain.py |

## Red and green

- Red: phase red, `make -C ../.. test-spec SPEC=DOCS-PLAIN`, exit 2, 2026-12-25T08:35:22Z (1.0 s).
- Green: phase green, `make -C ../.. test-spec SPEC=DOCS-PLAIN`, exit 0, 2026-12-26T09:30:48Z (2.0 s).

## Review

Review: 24 findings; by severity: blocker 0, major 4, minor 11, nit 9; by lens: spec-compliance 13, task 11; open 0, fixed 24, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-docs-plain.md](changes/2026-12-26-docs-plain.md)

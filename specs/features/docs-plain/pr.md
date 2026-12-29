feat(DOCS-PLAIN): Plain, consistent user docs, checked in make check

## What changed

- DOCS-PLAIN-AC04: the links in `docs/install.md` to the weekly dependency check and the pull request check go straight to `review-pull-requests.md`, which holds that text now. The link test allows this move.
- Repeated facts have one home again: three task pages now link `docs/commands.md` for a terminal that does not find `specone`, instead of repeating it.
- Two facts are corrected: the size limit of knowledge files, and the list of what the review Action sends to the LLM provider.

Known limits:

- Not tested: the published site. The tests read the files in the repository.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DOCS-PLAIN-AC01 | CONTRIBUTING has a short writing guide | `plugin/cli/tests/test_docs_plain.py` |
| DOCS-PLAIN-AC02 | make check fails on filler and British spelling | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_security_coverage.py` |
| DOCS-PLAIN-AC03 | Each repeated fact has one home | `plugin/cli/tests/test_docs_plain.py` |
| DOCS-PLAIN-AC04 | The docs are rewritten in plain US English | `plugin/cli/tests/test_docs_plain.py` |
| DOCS-PLAIN-AC05 | A fresh review, then a final review | `plugin/cli/tests/test_docs_plain.py` |

## Red and green

The last red and green runs of this round; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=DOCS-PLAIN` | 2 | 2026-12-29T12:15:48Z (1.5 s) |
| green | `make -C ../.. test-spec SPEC=DOCS-PLAIN` | 0 | 2026-12-29T12:24:33Z (6.4 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 27 findings; by severity: blocker 0, major 4, minor 14, nit 9; by lens: spec-compliance 16, task 11; open 0, fixed 27, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-29-docs-plain.md](changes/2026-12-29-docs-plain.md)

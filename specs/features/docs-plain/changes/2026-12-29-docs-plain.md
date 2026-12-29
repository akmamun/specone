# Change note: Plain, consistent user docs, checked in make check (DOCS-PLAIN)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/docs-plain/spec.md`
- Commit range: f825bfab..HEAD (merge base with `origin/main`; the branch also holds the other v0.34 work)
- Review: 27 findings; by severity: blocker 0, major 4, minor 14, nit 9; by lens: spec-compliance 16, task 11; open 0, fixed 27, waived 0.

## What changed

This note covers the change after the earlier note `2026-12-27-docs-plain.md`.

- DOCS-PLAIN-AC04: the links in `docs/install.md` to the weekly dependency check and the pull request check go straight to `review-pull-requests.md`, which holds that text now. The link test allows this move.
- Repeated facts have one home again: three task pages now link `docs/commands.md` for a terminal that does not find `specone`, instead of repeating it.
- Two facts are corrected: the size limit of knowledge files, and the list of what the review Action sends to the LLM provider.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| DOCS-PLAIN-AC01 | unchanged | `plugin/cli/tests/test_docs_plain.py` |
| DOCS-PLAIN-AC02 | unchanged | `plugin/cli/tests/test_docs_plain.py`, `plugin/cli/tests/test_security_coverage.py` |
| DOCS-PLAIN-AC03 | unchanged | `plugin/cli/tests/test_docs_plain.py` |
| DOCS-PLAIN-AC04 | changed | `plugin/cli/tests/test_docs_plain.py` |
| DOCS-PLAIN-AC05 | unchanged | `plugin/cli/tests/test_docs_plain.py` |

## Decisions made during the work

- Approval: akmamun approved the amended AC04 on 2026-12-29 (12:15Z).
- The review of this round found F25, F26 and F27 (minor); all are fixed. Waivers: none. Forced moves: none.
- Two moves back to review were marked no behavior change: they fixed review findings in the text.
- Test runs: the red and green runs of this round are in `state.json`; verify: see `state.json` (not run when this text was written).

## Follow-ups

- Not tested: the published site. The tests read the files in the repository.

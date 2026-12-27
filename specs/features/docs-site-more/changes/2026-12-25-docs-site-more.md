# Change note: More docs site pages for new users (DOCS-SITE-MORE)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/docs-site-more/spec.md`
- Commit range: 27027386..HEAD
- Review: 9 findings; by severity: blocker 0, major 0, minor 8, nit 1; by lens: task 6, spec-compliance 3; open 0, fixed 9, waived 0.

## What changed

- The docs site menu has five new pages: Quick start, Concepts, Commands,
  FAQ and Comparison. `docs/index.md` now sends a new user to Quick start
  first and links every menu page.
- **Quick start** (`docs/quickstart.md`) walks from an installed plugin to a
  done spec in five steps, with at most one command per step. Its example
  output is copied from a real recorded CLI run,
  `docs/examples/quickstart-run.txt`, and each block is labelled as CLI
  output. The recorded run stops at approval, which only a person gives, so
  the done result is described in words.
- **Concepts** defines the states, lanes, severities and other terms the CLI
  prints, checked against the code.
- **Commands** lists every skill and every CLI command in the CLI's own help
  groups, checked against the code by a test.
- **FAQ** answers eight common questions in a few lines each, with a link.
- **Comparison** gives sourced, dated facts about similar tools and links the
  README's comparison section instead of copying it.
- `docs/USE_CASES.md` describes nine jobs in one shape: When, Steps,
  Command, More.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| DOCS-SITE-MORE-AC01 | new | plugin/cli/tests/test_docs_site_more.py, plugin/cli/tests/test_docs_site.py |
| DOCS-SITE-MORE-AC02 | new | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC03 | new | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC04 | new | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC05 | new | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC06 | new | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC07 | new | plugin/cli/tests/test_docs_site_more.py |

## Decisions made during the work

- DOCS-SITE-AC02 (the menu list) is amended through
  `specone amend DOCS-SITE --source DOCS-SITE-MORE`, as the approved
  Constraints say; the owner approves it again.
- From the owner's final audit: Quick start shows only real recorded CLI
  lines, labelled as CLI output. The recorded run stops before approval
  (only a person approves), so the done result is described in words.
- Waived review findings: none. Forced moves: none.

## Follow-ups

- The Comparison facts about other tools were read on 2026-12-25; recheck
  them when a tool changes.

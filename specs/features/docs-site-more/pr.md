feat(DOCS-SITE-MORE): More docs site pages for new users

## What changed

- Five new docs site pages: Quick start, Concepts, Commands, FAQ and
  Comparison. The index sends new users to Quick start first.
- Quick start goes from an installed plugin to a done spec, with at most one
  command per step and output copied from a real recorded CLI run
  (`docs/examples/quickstart-run.txt`). That run stops at approval, so the
  done result is described in words.
- Commands and Concepts are checked against the code by tests, so they stay
  in step with the CLI.
- Comparison has sourced, dated facts and links the README's comparison
  section.
- `docs/USE_CASES.md` describes nine jobs in one shape.
- DOCS-SITE-AC02 (menu list) is amended
  (`specone amend DOCS-SITE --source DOCS-SITE-MORE`); it waits for the
  owner's approval.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DOCS-SITE-MORE-AC01 | The menu and the index show the five new pages | plugin/cli/tests/test_docs_site_more.py, plugin/cli/tests/test_docs_site.py |
| DOCS-SITE-MORE-AC02 | Quick start goes from installed to a done spec | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC03 | Concepts define every term the CLI shows | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC04 | Use cases describe each job in the same shape | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC05 | The Commands page lists every command, checked against the code | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC06 | FAQ answers common questions; Comparison is fair and sourced | plugin/cli/tests/test_docs_site_more.py |
| DOCS-SITE-MORE-AC07 | New pages show real commands, working links and no install commands | plugin/cli/tests/test_docs_site_more.py |

## Red and green

| Phase | Command | Exit code | Commit |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=DOCS-SITE-MORE` | 2 | e3189023 |
| green | `make -C ../.. test-spec SPEC=DOCS-SITE-MORE` | 0 | eb3493c3 |
| red (review fix) | `make -C ../.. test-spec SPEC=DOCS-SITE-MORE` | 2 | 49f6f1a4 |
| green (review fix) | `make -C ../.. test-spec SPEC=DOCS-SITE-MORE` | 0 | 2987e904 |

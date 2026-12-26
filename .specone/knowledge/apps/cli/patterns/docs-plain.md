# Patterns: DOCS-PLAIN

## How the doc check reads user docs

<!-- source: plugin/cli/tests/test_docs_plain.py:184, updated: 2026-12-26 -->
- Use: `plugin/cli/tests/test_docs_plain.py:184` (`phrase_problems`: filler words, British spelling and em dashes, one `<file>:<line>: <phrase> -> <form to use>` line each)
- Helper: the checked files are `ROOT_FILES` plus the mkdocs nav (`checked_files`); a sentence over 40 words fails unless `pinned` (another spec's test pins it); add a new user page to the nav and it is checked
- Paths: `plugin/cli/tests/test_docs_plain.py`, `CONTRIBUTING.md`

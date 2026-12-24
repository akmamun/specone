## DOCS-SITE-MORE: doc example output quoted from a recorded run, links checked by one helper

- Use: example CLI output in a docs page sits in a fenced block whose first line names a file under `docs/examples/` (`// CLI output, from docs/examples/<file>`); a test checks every other line of the block appears in that recorded file, so docs never show made-up output. Any docs page's links and anchors are checked with `link_problems(page)`.
- Helper: `link_problems` in `plugin/cli/tests/test_docs_site.py`; `fenced_blocks`, `section` and `inline_code` in `plugin/cli/tests/test_docs_site_more.py`.
- Paths: `docs/examples/quickstart-run.txt`, `plugin/cli/tests/test_docs_site_more.py`, `plugin/cli/tests/test_docs_site.py`
<!-- source: plugin/cli/tests/test_docs_site.py:141, updated: 2026-12-25 -->

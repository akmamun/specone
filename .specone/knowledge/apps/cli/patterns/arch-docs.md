## How the architecture docs are checked against the code

- Use: `plugin/cli/tests/test_arch_docs.py:141` (`imports`: top-level vs in-function imports read with `ast`; a top-level import must point down the doc's module table, and an in-function import that points up must be listed as `` `a` → `b` `` under the table)
- Helper: `refusal_codes` and `_code_passers` in `plugin/cli/tests/test_arch_docs.py` (the codes that reach `Refusal(...)`, including through `approval._refuse` and `PrRefusedError`); `commands` (add_command/add_parser, a subcommand with `help=` is visible); `callers` (provider modules); `StateMachineTest.moves` (diagram edges from `state.allowed_moves`)
- Never import a command module, and never keep a hand list. A new module, command, refusal code or state move means updating the doc (ARCHITECTURE.md module table and diagrams, `docs/cli-json.md` Refusals, PROJECT_BRIEF sections 5, 6 and 8) in the same change.
- Paths: `plugin/cli/tests/test_arch_docs.py`, `plugin/cli/ARCHITECTURE.md`, `review/ARCHITECTURE.md`
<!-- source: plugin/cli/tests/test_arch_docs.py:141, updated: 2026-12-25 -->

## How we update the vendored mermaid script

- Use: `docs/assets/mermaid-SOURCE.txt:13` (download the npm tarball, check its dist.integrity, copy `mermaid.min.js` and `LICENSE` unchanged, rename the script to `mermaid-<version>.min.js`)
- Change the version and SHA-256 in four places: `mermaid-SOURCE.txt`, `mkdocs.yml` `extra_javascript`, and `MERMAID_VERSION`/`MERMAID_SHA256` in `plugin/cli/tests/test_arch_docs.py:41`. The test requires exactly three `docs/assets/mermaid*` files. Not part of the dist.
- Paths: `docs/assets/mermaid-SOURCE.txt`, `docs/assets/mermaid-LICENSE.txt`, `mkdocs.yml`
<!-- source: docs/assets/mermaid-SOURCE.txt:13, updated: 2026-12-25 -->

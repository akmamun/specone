# Design: Architecture docs and diagrams that match the code, kept true by tests (ARCH-DOCS)

## Host plan

None.

## Approach

One new test file, `plugin/cli/tests/test_arch_docs.py`, in the DOCS-GAPS style: docs read as plain text (`section`, `squash` from test_smoke_docs.py), code read with `ast` or as source text (`command.modules_calling`, `command.module_source`), never importing command modules; only `secrets.DENYLIST`, `init` constants and `state.allowed_moves` are read from imported shared modules. Then the doc edits: reorder both module tables so every top-level import points down (a topological order of the import graph), list function-level imports that point up under each table, rewrite the provider paragraph, the module map (`flowchart` with a `commands` and a `shared` subgraph and real import edges), the DENYLIST/config/gitignore/subcommand facts, a new `### State machine` (`stateDiagram-v2`), a link to the cli-json Refusals section in place of the code list; cli-json Refusals gains the missing codes; PROJECT_BRIEF sections 5, 6, 8; a hand-written review flow flowchart in review/ARCHITECTURE.md; mkdocs `custom_fences` + `extra_javascript` with a vendored pinned `docs/assets/mermaid-<version>.min.js`, its license and a source note.
Rejected: a Markdown or YAML parser (new dependency); generating diagrams (spec: hand-written); importing command modules (spec: `ast` only).
Vendored file: mermaid 11.17.2 from the official npm tarball, integrity checked (owner answer 2026-12-25).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/test_arch_docs.py | New: tests for AC01-AC06 | AC01, AC02, AC03, AC04, AC05, AC06 |
| plugin/cli/ARCHITECTURE.md | Table order, up-import list, rule sentence, providers, module map, DENYLIST, config-less commands, gitignore, subcommands, refusal link, state machine | AC01, AC02, AC03, AC05 |
| review/ARCHITECTURE.md | Table order, rule sentence, up-import list, Flow flowchart | AC01 |
| docs/cli-json.md | Refusals section: missing codes and forceable list | AC03 |
| docs/PROJECT_BRIEF.md | Sections 5, 6, 8 | AC04 |
| mkdocs.yml | `custom_fences` for mermaid, `extra_javascript` | AC06 |
| docs/assets/mermaid-11.17.2.min.js | New: vendored, pinned (owner: 11.17.2, npm tarball) | AC06 |
| docs/assets/mermaid-LICENSE.txt | New: MIT text | AC06 |
| docs/assets/mermaid-SOURCE.txt | New: source URL, version, integrity and SHA-256 note | AC06 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| python stdlib (unittest, ast, re, hashlib, pathlib) | >=3.11 | plugin/cli/pyproject.toml |
| pymdownx.superfences custom_fences, mkdocs extra_javascript | mkdocs-material 9.8.2 | docs/requirements.txt |

## New dependencies

None. (The vendored mermaid script is a third-party asset the owner approved on 2026-12-25, not a package.)

## Tasks

### 1. Failing tests

- [x] 1.1 Write failing tests for AC01-AC06 in one file: import rule in both docs, providers and module map, facts and refusal codes, PROJECT_BRIEF sections 5, 6, 8, the state machine diagram, the mermaid fence, script, SHA and license (covers: ARCH-DOCS-AC01, ARCH-DOCS-AC02, ARCH-DOCS-AC03, ARCH-DOCS-AC04, ARCH-DOCS-AC05, ARCH-DOCS-AC06; reuse: section (plugin/cli/tests/test_smoke_docs.py:243), modules_calling (plugin/cli/src/specone/command.py:179), allowed_moves (plugin/cli/src/specone/state.py:659))

### 2. Docs

- [x] 2.1 Edit the docs and add the vendored script: reorder both tables, list up-imports, rule sentences, review Flow flowchart; provider paragraph and module map; facts, refusal link and cli-json Refusals; PROJECT_BRIEF sections 5, 6, 8; the State machine section; mkdocs.yml fence and script, vendored file, license, note (covers: ARCH-DOCS-AC01, ARCH-DOCS-AC02, ARCH-DOCS-AC03, ARCH-DOCS-AC04, ARCH-DOCS-AC05, ARCH-DOCS-AC06; reuse: module table (plugin/cli/ARCHITECTURE.md:36), Refusals section (docs/cli-json.md:768), section 5 table (docs/PROJECT_BRIEF.md:141), markdown_extensions (mkdocs.yml:31))

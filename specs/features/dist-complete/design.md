# Design: Both install units carry the license, and dist READMEs keep their links (DIST-COMPLETE)

## Host plan

None.

## Approach

- AC01: copy the root `LICENSE` to `plugin/LICENSE` and `plugin/cli/LICENSE`. Both are under `plugin/`, so `in_dist` (scripts/dist.py:156) already ships them; no dist.py change. `plugin/cli/pyproject.toml` `[project]` gets `license-files = ["LICENSE"]` (PEP 639, setuptools 77+, already required at pyproject.toml:4), so the wheel carries it under `.dist-info/licenses/`.
- AC02: `dist_markdown` (scripts/dist.py:612) replaces the label fallback with a GitHub link `https://github.com/visieai/specone/blob/main/<P>[#anchor]` when the resolved path P stays inside the repository; a path starting with `../` keeps the label fallback. `DIST_MARKDOWN` (scripts/dist.py:99) gains `plugin/cli/README.md`. A constant `GITHUB_BLOB` holds the URL prefix.
- AC02 (package README): `plugin/cli/README.md:25` `../../docs/contract.md#which-version-to-install` becomes the GitHub link in the repository.
- Rejected: linking the release tag (owner chose `main`); rewriting every shipped Markdown file (out of scope).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/LICENSE | New: copy of root LICENSE | DIST-COMPLETE-AC01 |
| plugin/cli/LICENSE | New: copy of root LICENSE | DIST-COMPLETE-AC01 |
| plugin/cli/pyproject.toml | `license-files = ["LICENSE"]` | DIST-COMPLETE-AC01 |
| scripts/dist.py | GitHub links instead of labels; `plugin/cli/README.md` in DIST_MARKDOWN | DIST-COMPLETE-AC02 |
| plugin/cli/README.md | contract.md link as a GitHub link | DIST-COMPLETE-AC02 |
| plugin/cli/tests/test_dist_complete.py | New: tests for both ACs | DIST-COMPLETE-AC01, DIST-COMPLETE-AC02 |
| plugin/cli/tests/test_dist.py | INSTALL-ANY-TOOL-AC04 README test expects a GitHub link | DIST-COMPLETE-AC02 |
| plugin/cli/tests/test_dist_size.py | DIST-SIZE-AC03 root README test expects GitHub links | DIST-COMPLETE-AC02 |
| specs/features/dist-size/spec.md | History: Amended by DIST-COMPLETE (AC03) | DIST-COMPLETE-AC02 |
| specs/features/install-any-tool/spec.md | History: Amended by DIST-COMPLETE (AC04 test) | DIST-COMPLETE-AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (re, posixpath, tomllib) | >=3.11 | stack.md |
| unittest | >=3.11 | stack.md |
| setuptools `license-files` (PEP 639) | >=77 | plugin/cli/pyproject.toml:4 build requirement |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for AC01 in test_dist_complete.py: both LICENSE copies byte-identical to root, pyproject `license-files` lists LICENSE, both on dist (covers: DIST-COMPLETE-AC01; reuse: specone_repo and run_dist helpers (plugin/cli/tests/test_dist.py:140))
- [x] 1.2 Write failing tests for AC02 in test_dist_complete.py, and update the INSTALL-ANY-TOOL-AC04 and DIST-SIZE-AC03 README tests (covers: DIST-COMPLETE-AC02; reuse: test_INSTALL_ANY_TOOL_AC04_dist_readme_has_no_dead_links (plugin/cli/tests/test_dist.py:810))
- [x] 2.1 Add the two LICENSE copies and `license-files` (covers: DIST-COMPLETE-AC01; reuse: in_dist (scripts/dist.py:156))
- [x] 2.2 GitHub links in dist_markdown, plugin/cli/README.md in DIST_MARKDOWN, fix plugin/cli/README.md:25 (covers: DIST-COMPLETE-AC02; reuse: dist_markdown (scripts/dist.py:612))
- [x] 2.3 Add the Amended by DIST-COMPLETE History lines to dist-size and install-any-tool specs (covers: DIST-COMPLETE-AC02; reuse: the amend line form (docs/spec-format.md:89))

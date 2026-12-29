# Design: A small install that stays small (DIST-SIZE)

## Host plan

None.

## Approach

- `dist.py size`: split `build()` (scripts/dist.py:738) into `dist_entries(repo, commit)` (source_entries + stale check + README overrides + `_with_blobs`). `build` and `size` both use it, so the measured tree is exactly what `make dist` builds. `size` runs `make_tree` and then a new `tree_size(repo, treeish)` (`git ls-tree -r -l -z --full-tree`) to get files and bytes, with K = ceil(B/1024). It compares against `dist-v<pick>` only when `refs/tags/dist-v<prev>` resolves locally. No fetch. No commit, or stale skills: exit 1 with make dist's message.
- Budget: `DIST_MAX_FILES = 185`, `DIST_MAX_KB = 2250` in dist.py.
- AC03: `plugin/README.md` goes into DROP_FILES (dist.py:77); DIST_MARKDOWN (dist.py:88) becomes `{"README.md"}`.
- AC06: `dist_python(path, data)` in dist.py removes the comments (`tokenize`) and puts `"."` in place of each function or class docstring (`ast`), then parses the source bytes and the new bytes and compares both trees with every line number. Any difference or read error is a `DistError` that names the file. `_checked_entries` returns these forms with the README forms, so `build` and `size` use one tree.
- AC06 `dist-test`: `scripts/dist_test.py` makes a `git clone --shared` of the repository in a temporary folder at `HEAD`, writes the dist forms there and runs `scripts/par_tests.py plugin/cli`. `SKIP` maps each left-out test to its reason; the copy of its test file gets a `unittest.skip` line, so a test that is gone fails the run.
- AC06 rejected: a minifier package (new dependency, moves lines); `python -OO` at run time (needs a flag in every launcher and saves no download); a `git worktree` for `dist-test` (writes into the maintainer's `.git`).
- Rejected: measuring `build/dist/` on disk (writes files and moves the branch); a separate script (would duplicate the entry logic); fetching the tag (owner: no network).

## Files to change

| File | Change | ACs |
|---|---|---|
| scripts/dist.py | `size` action, constants, `dist_entries`, `tree_size`; drop plugin/README.md | DIST-SIZE-AC01, DIST-SIZE-AC03 |
| scripts/dist.py | `dist_python` and its use in `_checked_entries` | DIST-SIZE-AC06 |
| scripts/dist_test.py | New: `make dist-test` with the `SKIP` list | DIST-SIZE-AC06 |
| scripts/release_check.py, Makefile, CONTRIBUTING.md | part and target `dist-test` | DIST-SIZE-AC06 |
| plugin/cli/tests/test_dist_python.py | New: tests for AC06 | DIST-SIZE-AC06 |
| scripts/release_check.py | part `dist-size` after releases-stale; "seven" becomes "eight" | DIST-SIZE-AC01 |
| Makefile | release-check help text names the size part | DIST-SIZE-AC01 |
| CONTRIBUTING.md | release-check paragraph names `dist-size` | DIST-SIZE-AC01 |
| docs/install.md | submodule: shallow clone, then submodule add, then shallow config line; local-folder lines use `file:///` | DIST-SIZE-AC05 |
| plugin/cli/tests/test_dist_size.py | New: tests for all ACs | DIST-SIZE-AC01, DIST-SIZE-AC03, DIST-SIZE-AC05 |
| plugin/cli/tests/test_release_check.py | part list gains `dist-size` | DIST-SIZE-AC01 |
| plugin/cli/tests/test_dist.py | drop the plugin/README.md part of the INSTALL-ANY-TOOL-AC04 test | DIST-SIZE-AC03 |
| specs/features/release-check/spec.md | History: Amended by DIST-SIZE (AC01, AC02) | DIST-SIZE-AC01 |
| specs/features/install-any-tool/spec.md | History: Amended by DIST-SIZE (AC04 test) | DIST-SIZE-AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (math.ceil, subprocess, importlib, pathlib.Path.as_uri) | >=3.11 | stack.md |
| unittest | >=3.11 | stack.md |
| git ls-tree -r -l -z, rev-parse --verify | system git (not pinned) | already used in scripts/dist.py |
| git submodule add --depth, submodule.<name>.shallow | system git (not pinned) | proven by the AC05 test |

## New dependencies

None.

## Tasks

- [x] 1.1.1 Write failing tests for AC01 in test_dist_size.py (size line, budget boundaries, missing tag, no release, exits) and add `dist-size` to the part list in test_release_check.py (covers: DIST-SIZE-AC01; reuse: specone_repo and run_dist helpers (plugin/cli/tests/test_dist.py:810))
- [x] 1.1.2 Write failing tests for AC03 in test_dist_size.py, and drop the plugin/README.md part of the INSTALL-ANY-TOOL-AC04 test in test_dist.py (covers: DIST-SIZE-AC03; reuse: specone_repo and run_dist helpers (plugin/cli/tests/test_dist.py:810))
- [x] 1.1.3 Write failing tests for AC05 in test_dist_size.py: the docs lines and a local shallow submodule round trip (covers: DIST-SIZE-AC05; new pattern: a local file:// submodule test, none exists yet)
- [x] 1.2 Write failing tests for the amended AC05 (clone shallow, submodule add, shallow config; local-folder file:// lines) in test_dist_size_submodule.py (covers: DIST-SIZE-AC05; reuse: the AC05 round-trip test (plugin/cli/tests/test_dist_size_submodule.py:1))
- [x] 1.3 Write failing tests for the AC01 clause: an unreadable version file or a non-X.Y.Z `__version__` exits 1 with the reason and no size line (covers: DIST-SIZE-AC01; reuse: run_size and specone_repo helpers (plugin/cli/tests/test_dist_size.py:30))
- [x] 2.1 Leave plugin/README.md off dist (covers: DIST-SIZE-AC03; reuse: DROP_FILES / in_dist (scripts/dist.py:77, scripts/dist.py:141))
- [x] 2.2 `dist.py size`: dist_entries, tree_size, budget, delta, missing-tag and no-release text, exits 2/1 (covers: DIST-SIZE-AC01; reuse: build (scripts/dist.py:738), make_tree (scripts/dist.py:314), pick (scripts/fetch_release_tag.py:49) loaded as in _tag_rule (scripts/release_check.py:88))
- [x] 2.3 Add part `dist-size` to parts(), plus docstrings, Makefile help and CONTRIBUTING (covers: DIST-SIZE-AC01; reuse: parts (scripts/release_check.py:45))
- [x] 2.4 Change the submodule lines in docs/install.md (covers: DIST-SIZE-AC05; reuse: docs/install.md:87)
- [x] 2.5 Add the Amended by DIST-SIZE History lines to the release-check and install-any-tool specs (covers: DIST-SIZE-AC01, DIST-SIZE-AC03; reuse: the amend line form (docs/spec-format.md:89))
- [ ] 1.4 Write failing tests for AC06 in test_dist_python.py and add `dist-test` to the part list in test_release_check.py (covers: DIST-SIZE-AC06; reuse: DistTestCase, run_dist and run_size (plugin/cli/tests/test_dist.py:120))
- [ ] 2.6 `dist_python` in the tree that `build` and `size` use (covers: DIST-SIZE-AC06; reuse: _checked_entries and _with_blobs (scripts/dist.py:770))
- [ ] 2.7 `scripts/dist_test.py`, target `dist-test`, the release-check part, CONTRIBUTING and the RELEASE-CHECK History line (covers: DIST-SIZE-AC06; reuse: scripts/par_tests.py, parts (scripts/release_check.py:51))

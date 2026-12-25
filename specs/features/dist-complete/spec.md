---
id: DIST-COMPLETE
title: Both install units carry the license, and dist READMEs keep their links
status: active
owner: akmamun
app: cli
code: [scripts/dist.py, plugin/LICENSE, plugin/cli/LICENSE, plugin/cli/pyproject.toml]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=DIST-COMPLETE
depends_on: [DIST-SIZE, INSTALL-ANY-TOOL]
last_reviewed: 2026-12-25
---

# Both install units carry the license, and dist READMEs keep their links

## Purpose

specone reaches people as two install units. The Claude Code plugin cache
copies only the `plugin/` folder of the `dist` branch, and uv or pipx build
the CLI package from `plugin/cli/`. Neither folder has a `LICENSE` today:
the MIT text sits only at the repository root, so an installed copy carries
no license. Separately, `make dist` replaces each README link to a file that
does not ship with its bare label. The root README on `dist` loses 46 of its
49 relative links and shows bare text such as "(details)", "(how)" and
"(fix)" in 6 places. `plugin/cli/README.md` links `../../docs/contract.md`,
which is not on `dist`, and `make dist` does not process that README. This
change puts the MIT text in both install units and turns those links into
GitHub links, so every link in these two READMEs works where they ship.

## Expected outcome

| Measure | Before (HEAD of v033, 2026-12-25) | After |
|---|---|---|
| `LICENSE` in the plugin install (`plugin/`) | no | yes (AC01) |
| `LICENSE` in the uv/pipx package (`plugin/cli/`, and the wheel) | no | yes (AC01) |
| Root README relative links that lose their target on `dist` | 46 of 49 | 0 (AC02) |
| Dead links in `plugin/cli/README.md` on `dist` | 1 | 0 (AC02) |
| `dist` total | 167 files, 2,100 KB | 169 files, about 2,105 KB (budget 185 files, 2,250 KB) |

How measured: `scripts/dist.py size --repo .` on the HEAD of the v033
branch (2026-12-25), and the links of the root README counted by
`LINK_RE` in `scripts/dist.py`. The after row is measured the same way at
verify.

## Users and scenarios

- A company checks the license of an installed tool. It finds the MIT text
  in the plugin cache folder and in the installed package's metadata.
- A person reads the README of an installed plugin or a submodule. Each
  link opens: links to shipped files open locally, others open on GitHub.

## Requirements

- When `make dist` builds the `dist` branch, the system shall ship
  `plugin/LICENSE` and `plugin/cli/LICENSE`, each byte-identical to the
  root `LICENSE`.
- When the CLI package is built from `plugin/cli/`, the system shall
  include `LICENSE` as the package's license file.
- When `make dist` writes the root `README.md` or `plugin/cli/README.md`,
  the system shall turn each relative link to a repository file that does
  not ship into a GitHub link, and keep links to shipped files as they are.

## Acceptance criteria

### DIST-COMPLETE-AC01: Both install units carry the MIT license

- **Given** the repository
- **When** its files are compared
- **Then** `plugin/LICENSE` and `plugin/cli/LICENSE` exist and are
  byte-identical to the root `LICENSE`
- **And** `plugin/cli/pyproject.toml` lists `LICENSE` in `[project]`
  `license-files`, so the built wheel carries it
- **And** `make dist` ships both files on the `dist` branch

### DIST-COMPLETE-AC02: Links to files that do not ship become GitHub links

- **Given** a root `README.md` or `plugin/cli/README.md` with a relative
  Markdown link `[label](target)` whose file, resolved from the README's
  folder, is a repository path P that is not on `dist`
- **When** `make dist` builds the `dist` branch
- **Then** that README on `dist` has the link
  `[label](https://github.com/visieai/specone/blob/main/P)`, with the
  target's `#anchor` kept when it has one
- **And** links to shipped files, `#anchor`-only links and links with a
  scheme (such as `https:`) are unchanged
- **And** a link whose path resolves outside the repository (starts with
  `../` after resolving) is still replaced by its label
- **And** `dist:skip` blocks are still left out, and a README that does not
  change is not rewritten
- **And** `plugin/cli/README.md` in the repository links no file outside
  `plugin/cli/` by a relative path (its `../../docs/contract.md` link
  becomes a GitHub link), because uv and pipx build the package and its
  README from the source tag, not from `dist`

## Constraints and non-goals

- Changes approved behavior of other specs, recorded by an `Amended by
  DIST-COMPLETE` History line in each (docs/spec-format.md), with no AC
  rewrite and no re-approval: DIST-SIZE-AC03 (the root README's dead links
  become GitHub links instead of being removed) and the test
  `test_INSTALL_ANY_TOOL_AC04_dist_readme_has_no_dead_links`
  (INSTALL-ANY-TOOL-AC04), which then expects a GitHub link.
- GitHub links point at `main`, not at the release tag: one fixed form,
  and `main` is where the docs are kept current.
- Only the root `README.md` and `plugin/cli/README.md` are rewritten.
  Other Markdown on `dist` is not changed.
- The links in the repository itself stay relative; only the `dist` copy
  changes. The one exception is `plugin/cli/README.md`, which is also the
  package README (`readme` in `plugin/cli/pyproject.toml`).
- A relative link to a path that does not exist in the repository is
  already a failing test (SMOKE-DOCS-AC02, `test_smoke_docs.py`), so the
  rewrite never meets one. A link to a folder uses the same `blob/main/`
  form; GitHub redirects it to the folder view.
- Images and reference-style links are not handled: none of the two
  READMEs links a non-shipped file that way.
- The `dist` size budget (185 files, 2,250 KB) is unchanged.
- No new dependency; no package is installed to test the wheel. The
  setuptools docs (PEP 639 `license-files`, setuptools 77+) are the source.

## Glossary

- **`dist`:** the release-only branch that plugin installs and submodules
  download (D0029).
- **Install unit:** what one install method copies: `plugin/` for the
  Claude Code plugin, `plugin/cli/` for uv and pipx.
- **Relative link:** a Markdown link whose target is a path in this
  repository, not a URL.
- **Anchor:** the `#section` part of a link.
- **Wheel:** the built Python package file that uv and pipx install.
- **`license-files`:** the `pyproject.toml` field (PEP 639) that names the
  license files copied into the package.
- **GitHub link:** `https://github.com/visieai/specone/blob/main/<path>`,
  plus the anchor when there is one.

## Open questions

## History

- 2026-12-25: Created from the owner's request after the Fable dist audit.
- 2026-12-25: Spec review applied: the package README (built from the
  source tag) gets its one outside link as a GitHub link in the repository;
  missing paths and folder links stated; Purpose scoped to the two
  READMEs; Glossary terms added.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-dist-complete.md.

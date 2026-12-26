---
id: SLIM-TAG
title: Slim pinned install tag
status: active
owner: akmamun
app: cli
code: [scripts/slim_tag.sh, .github/workflows/release.yml, README.md, docs/install.md, docs/contract.md, docs/troubleshooting.md, CONTRIBUTING.md]
test: make -C ../.. test
tests: [plugin/cli/tests/test_slim_tag.py]
depends_on: []
last_reviewed: 2026-12-26
---

# Slim pinned install tag

## Purpose

A Claude Code plugin install copies the whole `plugin/` folder of the ref it
installs from. The `dist` branch is slim (no tests, docs or dev files,
D0029), but the docs pin a release with the `vX.Y.Z` tag, which sits on
`main`, so a pinned install also copies the CLI's 132 test files (about
3.2 MB of 4.6 MB). This spec has the release workflow also tag the `dist`
commit it builds as `dist-vX.Y.Z`, and the docs pin that tag, so a pinned
install is as small as a `#dist` install.

## Users and scenarios

- A user pins a release: `/plugin install specone --marketplace
  visieai/specone#dist-v0.30.0` installs only the plugin and the CLI, with no
  tests.
- The maintainer releases as before: pushing the `vX.Y.Z` tag on `main`
  builds `dist`, and the workflow pushes `dist` and the `dist-vX.Y.Z` tag
  together.
- The maintainer runs `make release`: the pinned commands in the docs move
  to the new `dist-vX.Y.Z` tag.

## Requirements

- When the release workflow publishes `dist`, the system shall tag that
  `dist` commit `dist-<tag>` with an annotated tag that names the source
  tag and commit, and push the branch and the tag in one atomic push.
- When a `dist-<tag>` tag already exists, the system shall never move it:
  a re-run of the same build goes on without pushing; a tag this release did
  not make fails.
- When `make release VERSION=<new>` runs, the system shall move every
  `dist-v<old>` pin in the docs to `dist-v<new>`.
- When the docs show a pinned plugin install, the system shall pin the
  `dist-vX.Y.Z` tag.

## Acceptance criteria

### SLIM-TAG-AC01: The release workflow tags the dist commit

- **Given** `.github/workflows/release.yml`
- **When** its publish job runs after `make dist`
- **Then** it creates an annotated tag `dist-$TAG` on the `dist` branch, with
  `github-actions[bot]` as the tagger and a message that names `$TAG` and the
  source commit (`github.sha`), and pushes `dist` and `refs/tags/dist-$TAG`
  with one `git push --atomic`, with no `--force` and no `+` refspec; when
  `dist-$TAG` already exists on the remote, is annotated, has
  `github-actions[bot]` as the tagger, names the same `github.sha` and points
  to a commit of the published `dist` branch, it skips tagging and pushing
  and goes on to create the GitHub Release; any other existing `dist-$TAG`
  fails the job with an error that names `dist-$TAG`, and nothing is pushed; the workflow's tag trigger
  (`v*`) does not match a `dist-` tag, so it starts no second release.

### SLIM-TAG-AC02: The docs install from `#dist`; the pin note shows the slim tag

- **Given** README.md, docs/install.md, docs/contract.md and
  docs/troubleshooting.md
- **When** a line holds a `/plugin install`, `/plugin marketplace add` or
  `claude plugin` command with a `visieai/specone#` ref, or tells a person
  in prose to install or upgrade the plugin from a ref
- **Then** that ref is `#dist`, except inside the section `### Pin a version`
  of docs/install.md, which shows `#dist-v<version>` of the CLI's
  `__version__`; no such line holds `#v<version>`, and docs/contract.md says
  the `dist-vX.Y.Z` tag holds the same files as the `dist` branch at that
  release (no tests, docs or dev files); the `uv tool install` and
  `pipx install` `@vX.Y.Z` refs and the review Action's `uses: ...@vX.Y.Z`
  stay as they are.

### SLIM-TAG-AC03: make release moves the pins

- **Given** docs that pin `#dist-v<old>`
- **When** `make release VERSION=<new>` runs
- **Then** each pin reads `#dist-v<new>`.

### SLIM-TAG-AC04: The release rules name the slim tag

- **Given** CONTRIBUTING.md
- **When** a maintainer reads how to cut a release and which tag the docs name
- **Then** it says the workflow pushes a `dist-vX.Y.Z` tag on the `dist`
  commit, that the docs install the plugin from `#dist` and show the
  `dist-vX.Y.Z` tag in the pin note, and that the
  owner can extend the tag ruleset to `dist-v*` (no deleting, moving or
  force-pushing).

## Constraints and non-goals

- `vX.Y.Z` tags stay on `main` (RELEASE-GUARD); published tags are never
  deleted or moved, `dist-` tags included.
- No change to `scripts/dist.py` or to what the `dist` branch holds.
- Releases before v0.30.0 get no `dist-` tag.
- `scripts/release.py` already replaces `v<old>` inside `dist-v<old>`; AC03
  needs only a test.
- Repository settings (the tag ruleset) are the owner's; this spec only
  documents them. Without a `dist-v*` rule, someone with write access could
  plant a bot-named tag on an older `dist` commit before the release; the
  rule closes that.

## Glossary

- **pinned install**: a plugin install from a fixed tag; it does not move on
  `claude plugin update`.
- **`dist` branch**: the slim release-only branch the release workflow
  builds (D0029).
- **annotated tag**: a git tag object with a tagger, a date and a message.
- **atomic push**: `git push --atomic`: every ref updates, or none does.
- **marketplace ref**: the `#<ref>` after `visieai/specone` in a plugin
  install or marketplace-add command.

## Open questions

## History
- 2026-12-21: AC01 re-run rule made stricter after review F5/F7 (owner re-approval).
- 2026-12-21: Done (full lane); change note changes/2026-12-21-slim-tag.md.
- 2026-12-25: Amended by INSTALL-DIST: SLIM-TAG-AC02 amended: INSTALL-DIST makes `#dist` the one plugin source in the docs; the `dist-vX.Y.Z` tag stays only in the pin note of docs/install.md, and CONTRIBUTING says so (INSTALL-DIST Constraints, approved by the owner)
- 2026-12-25: Amended by INSTALL-DIST: SLIM-TAG-AC04: CONTRIBUTING says the docs install the plugin from `#dist` and show the `dist-vX.Y.Z` tag in the pin note (the version 1 approval hash covers only the first line of a clause, so `specone amend` did not list it). AC text changed with SLIM-TAG-AC02; decided by the owner (akmamun) in the approved INSTALL-DIST Constraints.
- 2026-12-26: Done (full lane), amended AC01, AC02, AC04 (INSTALL-DIST); change note changes/2026-12-26-slim-tag.md.

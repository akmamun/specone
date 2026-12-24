---
id: DIST-SIZE
title: A small install that stays small: a size budget, fewer shipped bytes, a shallow submodule
status: draft
owner: akmamun
app: cli
code: [scripts/dist.py, scripts/release_check.py, Makefile, plugin/cli/src/specone/templates/skill-releases.json, review/pyproject.toml, .github/workflows/ci.yml, docs/install.md, CONTRIBUTING.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=DIST-SIZE
depends_on: [RELEASE-CHECK, SKILL-UPGRADE, SKILL-CLEANUP, INSTALL-DIST]
last_reviewed: 2026-12-25
---

# A small install that stays small: a size budget, fewer shipped bytes, a shallow submodule

## Purpose

Every plugin install and every team submodule downloads the `dist` branch.
It grew from 1,540 KB at v0.31.0 to 2,069 KB (168 files) at v0.32.0, and
nothing notices growth: no check, no number in the release output. Some
shipped bytes are not needed. `skill-releases.json` (49 KB, 176 hash maps)
keeps every earlier release since v0.1.0, though a project that upgrades
comes from a recent one. `plugin/README.md` is a developer layout note that
an install never reads. The review Action pip-installs its own package on
every run, including `specone_review/evalsuite/`, a maintainer-only
evaluation runner the Action never imports. The documented team submodule
clones the whole repository history, though it only needs one commit of
`dist`.

This change adds a size budget that `make release-check` enforces and that
prints the size change at each release, and removes those bytes. It follows
common practice: a size budget checked before a release (as bundle-size
checks do for web packages), dev-only code left out of the built package
(setuptools `packages.find` `exclude`), and a shallow submodule (git
`--depth 1` and `submodule.<name>.shallow`). One bigger idea was checked
and left out; see Constraints and non-goals.

## Expected outcome

| Measure | Before (v0.32.0) | After |
|---|---|---|
| `dist` size checked before a release | no | yes: `make release-check` fails over the budget (AC01) |
| Size change shown at a release | no | files and KB, and the change since the previous `dist-v` tag (AC01) |
| `skill-releases.json` | 49 KB, 176 maps, 34 releases | about 19 KB, about 61 maps, the last 10 releases (AC02) |
| `plugin/README.md` on `dist` | shipped (4.3 KB) | not shipped (AC03) |
| `specone_review/evalsuite/` installed by the Action | 11 files, 93 KB of source, plus bytecode | 0 files (AC04) |
| Team submodule download | full repository history (a local bare clone is 14.8 MB) | one commit of `dist` (0.7 MB of `.git`) (AC05) |
| `dist` total | 168 files, 2,069 KB | about 167 files, about 2,035 KB |

How measured: `git ls-tree -r --long dist` (files and bytes) at v0.32.0;
`scripts/dist.py` `release_hashes` limited to the last 10 tags (18.8 KB,
61 maps on 2026-12-25; no skill name is retired yet, so the kept retired
maps add 0 KB today); `git ls-tree -r --long HEAD
review/src/specone_review/evalsuite` (93 KB; the 308 KB from `du` counts
local `__pycache__` files); `git clone --depth 1 -b dist` against
`git clone --bare` of the repository; and this spec's tests.

## Users and scenarios

- A maintainer runs `make release-check` before a release and reads one
  line: `dist: 167 files, 2035 KB (budget 185 files, 2250 KB); since
  dist-v0.32.0: -1 files, -34 KB`. A release that grows past the budget
  fails the check until the growth is removed or the budget is raised in a
  reviewed change.
- A user who upgrades from a release of the last 10 runs `specone init`; the
  untouched skill copies update as before.
- A user who skipped more than 10 releases runs `specone init`; the old
  untouched copies of skills specone still ships are reported as conflicts,
  and `--replace-skills` backs them up and replaces them
  (INIT-CONFLICT-HELP), as for an edited copy. This holds for every install
  (plugin, uv, pipx, submodule): they all read the same list. An untouched
  copy of a retired skill is still removed (SKILL-CLEANUP).
- A pull request runs the review Action; pip installs `specone_review`
  without `evalsuite`. A maintainer still runs `python -m
  specone_review.evalsuite` from the checkout.
- A team adds specone as a submodule with the documented lines; the
  submodule and every teammate's `git clone --recursive` fetch one commit of
  `dist`.

## Requirements

- When `make release-check` runs, the system shall measure the `dist` tree
  that `make dist` builds from `HEAD`, print its files and KB, the budget
  and the change since the previous release's `dist-v` tag, and fail when
  the files or the KB are over the budget.
- If the previous release's `dist-v` tag is not local, the system shall
  print the `git fetch` line that gets it and still check the budget.
- When `make skill-releases` writes `skill-releases.json`, the system shall
  keep, for each skill `HEAD` ships, the hash maps of the last 10 earlier
  release tags, and for each skill name `HEAD` no longer ships, every map
  from every earlier release tag.
- When `make dist` builds the `dist` branch, the system shall leave out
  `plugin/README.md`.
- When the review Action installs its package, the system shall not install
  `specone_review.evalsuite`.
- Where docs/install.md shows the team submodule, the system shall add it
  with `--depth 1` and record `shallow = true` in `.gitmodules`.

## Acceptance criteria

### DIST-SIZE-AC01: Release check enforces a size budget and prints the change

- **Given** a commit whose `make dist` tree (after the README rewrite) has
  F files and B bytes, and a local tag `dist-v<prev>`, where `<prev>` is the
  previous release picked by the rule of `scripts/fetch_release_tag.py`
  (`pick`) from the local `v*` tags
- **When** `scripts/dist.py size --repo .` runs
- **Then** it prints one line:
  `dist: F files, K KB (budget 185 files, 2250 KB); since dist-v<prev>: <+/-files> files, <+/-kb> KB`,
  where K is ceil(B / 1024), and the change is F and K minus the same
  values of the `dist-v<prev>` tree, with a sign (`+0` when equal)
- **And** it exits 1 with `dist is over its size budget` when F > 185 or
  K > 2250 (`DIST_MAX_FILES`, `DIST_MAX_KB` in scripts/dist.py); at exactly
  185 files or 2250 KB it exits 0
- **And** when `dist-v<prev>` is not a local tag, the part after `;` reads
  `no local dist-v<prev> tag; run git fetch origin tag dist-v<prev>`, and
  with no previous release it reads `no previous release`; the budget
  check and exit code are the same
- **And** outside a git repository or with git missing it exits 2; with no
  commit, or when `make dist` would refuse (stale portable skills), it
  exits 1 with `make dist`'s own message and prints no size line
- **And** `make release-check` runs it as the part `dist-size`, after
  `releases-stale` and before `changelog`, with the same log and summary
  rules as every other part (RELEASE-CHECK-AC02)

### DIST-SIZE-AC02: The release hash list keeps only the releases an upgrade needs

- **Given** a repository with more than 10 earlier release tags (as listed
  by `release_tags`: `v*` merged into `HEAD`, not at `HEAD`, in version
  order)
- **When** `make skill-releases` (`scripts/dist.py releases`) runs
- **Then** each skill `HEAD` ships holds only the distinct hash maps of the
  10 highest of those tags, in tag order
- **And** each skill name `HEAD` no longer ships keeps every distinct map
  from every earlier tag, so an untouched retired copy of any age is still
  removed (SKILL-CLEANUP-AC01) and the conflict text of SKILL-CLEANUP-AC02
  stays true
- **And** with 10 or fewer earlier release tags, every tag is kept, as
  before
- **And** `releases --check` compares against the same rule, so a list
  built from all tags is reported stale
- **And** an untouched copy from one of the last 10 releases is still
  `update` on `specone init` (SKILL-UPGRADE-AC01)

### DIST-SIZE-AC03: The plugin's developer README is not on dist

- **Given** a commit with `plugin/README.md`
- **When** `make dist` builds the `dist` branch
- **Then** the branch has no `plugin/README.md`, and `plugin/README.md`
  stays in the repository
- **And** the root `README.md` is still on `dist` with its dead links and
  `dist:skip` blocks removed, as before

### DIST-SIZE-AC04: The review Action does not install the eval suite

- **Given** `review/pyproject.toml`
- **When** the review package is built (as the Action's
  `pip install "$GITHUB_ACTION_PATH"` does)
- **Then** `review/pyproject.toml`, read with `tomllib`, has
  `[tool.setuptools.packages.find]` with `where = ["src"]` and
  `exclude = ["specone_review.evalsuite*"]`
- **And** no module under `review/src/specone_review` outside `evalsuite/`
  imports `specone_review.evalsuite` (checked with `ast`); these two checks
  need no setuptools and run in `make check`
- **And** the `review-smoke` job in .github/workflows/ci.yml, after the
  Action step, runs
  `python -c "import importlib.util,sys; sys.exit(importlib.util.find_spec('specone_review.evalsuite') is not None)"`
  with the Action's Python, so the installed package is checked where it is
  really built
- **And** the Action's install lines in `review/action.yml` are unchanged

### DIST-SIZE-AC05: The team submodule is shallow

- **Given** the `## Team: git submodule` section of docs/install.md
- **When** a person adds specone as a submodule
- **Then** the add line is
  `git submodule add --depth 1 -b dist https://github.com/visieai/specone.git tools/specone`,
  followed by `git config -f .gitmodules submodule.tools/specone.shallow true`,
  before the `git add` line that adds `.gitmodules`
- **And** the local-folder line is
  `git -c protocol.file.allow=always submodule add --depth 1 -b dist file:///path/to/specone tools/specone`,
  because git ignores `--depth` for a plain local path
- **And** a test with a local `dist` repository proves the lines: the
  submodule is shallow, and a teammate's `git clone --recursive` after
  `dist` moved on is shallow and checks out the recorded commit; the test
  builds the URL with `Path.as_uri()` and sets `protocol.file.allow=always`,
  so it runs on Linux, macOS and Windows

## Constraints and non-goals

- Amends approved ACs, each through `specone amend <ID> --source DIST-SIZE`
  after this spec is approved (D0034, AMEND-PROOF): RELEASE-CHECK-AC01 and
  RELEASE-CHECK-AC02 (the part `dist-size` between `releases-stale` and
  `changelog`, in the run order and the summary order), SKILL-UPGRADE-AC01
  (an earlier release is one of the last 10 earlier release tags).
- Changes, with a History line after approval: the SKILL-UPGRADE constraint
  that the list is built "at every earlier release tag". SKILL-CLEANUP-AC01
  and AC02 and its constraint that the list "keeps every name from every
  earlier release tag" stay true and are not amended: retired names keep
  every map.
- The test `test_INSTALL_ANY_TOOL_AC04_dist_readme_has_no_dead_links`
  (INSTALL-ANY-TOOL is cancelled) drops its `plugin/README.md` part; its
  root README part is unchanged.
- INSTALL-DIST owns every plugin install, upgrade and remove command in the
  docs and `make install-check`; this spec owns only the submodule lines of
  docs/install.md. The submodule update line
  (`git submodule update --remote tools/specone`) is unchanged.
- No change to how `specone init` decides or writes, to the shipped
  other-tool skill copies, or to the CLI package contents other than a
  shorter `skill-releases.json` (AC02). The shorter list affects plugin,
  uv, pipx and submodule installs alike.
- Not done: render the other-tool skill copies
  (`plugin/cli/src/specone/templates/skills/`, 311 KB) at `specone init`
  instead of shipping them. Why: uv and pipx installs get only the
  `plugin/cli` package (`package-data` is `templates/**/*`), so
  `plugin/skills/` is not there; submodule links point at the shipped
  copies (`init.py` `skills_source`, `tools.py` method `link`); the hash
  list is built from them at each tag; over 40 test files read them.
- `dist.py size` does not fetch: it reads local tags only and prints the
  fetch line when the `dist-v` tag is missing (no network in a local
  check).
- The budget is changed only by editing the two constants in a reviewed
  change. CI does not run the size check; `make release-check` does.
- No new dependency. `tomllib` and `ast` are standard library.

## Glossary

- **`dist`:** the release-only branch that plugin installs and submodules
  download (D0029).
- **Size budget:** the most files and KB the `dist` tree may have.
- **Release hash list:** `plugin/cli/src/specone/templates/skill-releases.json`,
  per-release file hashes of each portable skill, used by `specone init` to
  tell an untouched copy from an edited one (SKILL-UPGRADE).
- **Eval suite:** `review/src/specone_review/evalsuite/`, the maintainer's
  quality runner for the review Action (EVAL-SUITE).
- **Shallow submodule:** a submodule cloned with one commit of history.
- **Hash map:** one release's {file path: SHA-256} for one skill.
- **`dist-v<version>` tag:** the tag the release workflow puts on that
  release's `dist` commit (CONTRIBUTING.md, `scripts/slim_tag.sh`).
- **README rewrite:** `make dist` dropping dead links and `dist:skip`
  blocks from the root `README.md`.

## Open questions

- [ ] Is the budget 185 files and 2,250 KB (about 10% over 168 files and
  2,069 KB)? Recommended: yes; growth past it is a reviewed decision.
- [ ] Is the release window 10 releases (about one week at the current pace,
  18.8 KB)? Recommended: yes; an older copy becomes a conflict that
  `--replace-skills` backs up and replaces, so nothing is lost.
- [ ] Retired skills: keep every map of a retired name, or only the newest?
  Recommended: every map; untouched old retired copies are still removed,
  SKILL-CLEANUP needs no amend, and it costs 0 KB today (no name is
  retired).
- [ ] Should `dist.py size` fetch the previous `dist-v` tag, or use local
  tags and print the fetch line? Recommended: local tags and the fetch
  line; the size line is information, the budget check needs no tag, and
  a local check should not need the network.

## History

- 2026-12-25: Drafted from the v0.33 plan row DIST-SIZE. Rendering the
  other-tool skill copies at init was checked and left out (see Purpose).
  The eval suite is 93 KB of tracked source, not 308 KB.
- 2026-12-25: Spec review applied: non-goal reworded (the shorter list
  ships to every install); retired names keep every map (no SKILL-CLEANUP
  amend); AC02 states 10-or-fewer tags and version order; AC01 gets an
  exact start state, boundaries, missing-tag fetch line and failure exits;
  AC04 checks run without setuptools, installed check in `review-smoke`;
  AC05 gives the exact local-folder line and a cross-OS URL; rejected idea
  moved to non-goals; glossary entries added.

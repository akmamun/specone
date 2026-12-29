---
id: DIST-SIZE
title: A small install that stays small: a size budget, fewer shipped bytes, a shallow submodule
status: active
owner: akmamun
app: cli
code: [scripts/dist.py, scripts/dist_test.py, scripts/release_check.py, Makefile, docs/install.md, CONTRIBUTING.md, CHANGELOG.md, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/templates/skill-releases.json, plugin/cli/src/specone/tools.py]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=DIST-SIZE
depends_on: [RELEASE-CHECK, INSTALL-DIST]
last_reviewed: 2026-12-29
---

# A small install that stays small: a size budget, fewer shipped bytes, a shallow submodule

## Purpose

Every plugin install and every team submodule downloads the `dist` branch.
It grew from 1,540 KB at v0.31.0 to 2,069 KB (168 files) at v0.32.0, and
nothing notices growth: no check, no number in the release output.
`plugin/README.md` is a developer layout note that an install never reads,
yet it ships on `dist`. The documented team submodule clones the whole
repository history, though it only needs one commit of `dist`.

This change adds a size budget that `make release-check` enforces and that
prints the size change at each release, stops shipping the developer
README, and makes the submodule shallow. It follows common practice: a size
budget checked before a release (as bundle-size checks do for web
packages) and a shallow submodule (a `git clone --depth 1` that the
submodule adopts, and `submodule.<name>.shallow`). Ideas checked and left out are listed under
Constraints and non-goals.

Comments and docstrings in the shipped Python files are about 500 KB that an
install never uses, so `dist` leaves them out (AC06).

## Expected outcome

| Measure | Before (v0.32.0) | After |
|---|---|---|
| `dist` size checked before a release | no | yes: `make release-check` fails over the budget (AC01) |
| Size change shown at a release | no | files and KB, and the change since the previous `dist-v` tag (AC01) |
| `plugin/README.md` on `dist` | shipped (4.3 KB) | not shipped (AC03) |
| Team submodule download | full repository history (a local bare clone is 15.9 MB) | the person who adds it: one commit of `dist` (0.7 MB of `.git`); a teammate's `git clone --recursive`: one commit of each branch tip (7.3 MB packed) (AC05); a teammate now follows SUBMODULE-SLIM: only `dist` (about 0.7 MB) |
| `dist` total | 168 files, 2,069 KB | 167 files, about 2,065 KB |

How measured: `git ls-tree -r --long dist` (files and bytes) at v0.32.0
(168 files, 2,119,053 bytes; `plugin/README.md` is 4,339 bytes);
the AC05 lines against `git clone --bare` of the repository (remeasured
2026-12-25 with every branch of the repository: the teammate's clone held
one commit per branch tip, not one commit in all); and this spec's tests.

## Users and scenarios

- A maintainer runs `make release-check` before a release and reads one
  line: `dist: 167 files, 2066 KB (budget 185 files, 2250 KB); since
  dist-v0.32.0: -1 files, -4 KB`. A release that grows past the budget
  fails the check until the growth is removed or the budget is raised in a
  reviewed change.
- A maintainer whose clone lacks the previous `dist-v` tag still gets the
  budget check, plus the `git fetch` line that gets the tag; the check
  never uses the network.
- A team adds specone as a submodule with the documented lines; the
  submodule and every teammate's `git clone --recursive` are shallow (one
  commit of `dist` for the person who adds it, one commit of each branch
  tip for a teammate). Teammates now follow SUBMODULE-SLIM instead, which
  fetches only `dist` (about 0.7 MB).

## Requirements

- When `make release-check` runs, the system shall measure the `dist` tree
  that `make dist` builds from `HEAD`, print its files and KB, the budget
  and the change since the previous release's `dist-v` tag, and fail when
  the files or the KB are over the budget.
- If the previous release's `dist-v` tag is not local, the system shall
  print the `git fetch` line that gets it and still check the budget.
- When `make dist` builds the `dist` branch, the system shall leave out
  `plugin/README.md`.
- When `make dist` builds the `dist` branch, the system shall leave comments
  and docstrings out of the Python files, and stop when that would change
  the program.
- Where docs/install.md shows the team submodule, the system shall clone
  `dist` with `--depth 1`, add that clone as the submodule and record
  `shallow = true` in `.gitmodules`.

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
  check and exit code are the same, and it makes no network call
- **And** outside a git repository or with git missing it exits 2; with no
  commit, or when `make dist` would refuse (stale portable skills), it
  exits 1 with `make dist`'s own message and prints no size line
- **And** when the version file `plugin/cli/src/specone/__init__.py` cannot
  be read, or its `__version__` is not `X.Y.Z`, it exits 1 with the reason
  and prints no size line, like the no-commit case
- **And** `make release-check` runs it as the part `dist-size`, after
  `releases-stale` and before `changelog`, with the same log and summary
  rules as every other part (RELEASE-CHECK-AC02)

### DIST-SIZE-AC03: The plugin's developer README is not on dist

- **Given** a commit with `plugin/README.md`
- **When** `make dist` builds the `dist` branch
- **Then** the branch has no `plugin/README.md`, and `plugin/README.md`
  stays in the repository
- **And** the root `README.md` is still on `dist` with its dead links and
  `dist:skip` blocks removed, as before

### DIST-SIZE-AC05: The team submodule is shallow

- **Given** the `## Team: git submodule` section of docs/install.md
- **When** a person adds specone as a submodule
- **Then** the add lines are, in order,
  `git clone --depth 1 -b dist https://github.com/visieai/specone.git tools/specone`,
  `git submodule add -b dist https://github.com/visieai/specone.git tools/specone`
  and `git config -f .gitmodules submodule.tools/specone.shallow true`,
  before the `git add` line that adds `.gitmodules`, because git refuses
  `git submodule add --depth 1 -b dist` when the remote's default branch is
  not `dist`
- **And** the local-folder lines are
  `git clone --depth 1 -b dist file:///path/to/specone tools/specone` and
  `git -c protocol.file.allow=always submodule add -b dist file:///path/to/specone tools/specone`,
  because git ignores `--depth` for a plain local path
- **And** a test with a local `dist` repository proves the lines: the
  submodule is shallow, and a teammate's `git clone --recursive` after
  `dist` moved on is shallow and checks out the recorded commit; the test
  builds the URL with `Path.as_uri()` and sets `protocol.file.allow=always`,
  so it runs on Linux, macOS and Windows

### DIST-SIZE-AC06: Shipped Python has no developer text

- **Given** a commit whose `*.py` files under `plugin/` that ship have
  comments and docstrings
- **When** `make dist` builds the `dist` tree
- **Then** in each of these files on `dist`, comments are removed and each
  docstring of a function or class is the one-character text `"."`, with
  its line breaks kept as blank lines; a `#!` line and the docstring at the
  top of the file stay
- **And** every statement keeps its line number, so an error message points
  to the same line as in the repository
- **And** before it writes a file, the build compares the program (the
  Python syntax tree, docstring texts left out) and the line number of every
  statement with the source file; when they differ or the file cannot be
  read as Python, it exits 1, names the file and makes no `dist` commit
- **And** `scripts/dist.py size` measures this tree, and the source files in
  the repository and on a release tag stay as they are
- **And** `make dist-test` copies the repository at `HEAD` to a temporary
  folder, puts the `dist` form of these files there, runs the CLI test suite
  in it and exits 1 when a test fails; the working tree is not changed.
  Tests that read the text of source files are left out by one list that
  gives a reason for each
- **And** `make release-check` runs it as the part `dist-test`, after
  `dist-size` and before `changelog`, in the run order and the summary order

## Constraints and non-goals

- Changes approved ACs of other specs by an `Amended by DIST-SIZE` History line
  in each spec (docs/spec-format.md; owner decision 2026-12-25), written by
  the build, with no AC rewrite and no re-approval: RELEASE-CHECK-AC01 and
  RELEASE-CHECK-AC02 (the part `dist-size` between `releases-stale` and
  `changelog`, in the run order and the summary order).
- AC IDs are stable: AC02 and AC04 were dropped by the owner and are not
  reused.
- The test `test_INSTALL_ANY_TOOL_AC04_dist_readme_has_no_dead_links`
  (INSTALL-ANY-TOOL, draft; an `Amended by DIST-SIZE` History line
  records it) drops its `plugin/README.md` part; its
  root README part is unchanged.
- INSTALL-DIST owns every plugin install, upgrade and remove command in the
  docs and `make install-check`; this spec owns only the submodule lines of
  docs/install.md. The submodule update line
  (`git submodule update --remote tools/specone`) is unchanged.
- No change to how `specone init` decides or writes, to the shipped
  other-tool skill copies, or to the CLI package that uv and pipx build
  from a tag.
- AC06 amends RELEASE-CHECK-AC01 and AC02 (the part `dist-test`) by an
  `Amended by DIST-SIZE` History line, written by the build.
- AC06: files without a `.py` name, such as `plugin/cli/bin/specone` and
  `launcher.tmpl`, ship as they are. The docstring is not empty, because
  Python builds a text of its own for a dataclass with an empty one.
- AC06 changes no prompt: skills, agents, templates and other text files
  ship as they are. The full Python source is on the release tag, and each
  `dist` commit names the commit it was built from. The budget stays 185
  files and 2400 KB.
- Not done (owner, 2026-12-25): trim `skill-releases.json` to a window of
  recent releases, and leave `specone_review/evalsuite/` out of the review
  Action's install. Both stay as they are.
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
- No new dependency.

## Glossary

- **`dist`:** the release-only branch that plugin installs and submodules
  download (D0029).
- **Size budget:** the most files and KB the `dist` tree may have.
- **Shallow submodule:** a submodule cloned with one commit of history.
- **`dist-v<version>` tag:** the tag the release workflow puts on that
  release's `dist` commit (CONTRIBUTING.md, `scripts/slim_tag.sh`).
- **README rewrite:** `make dist` dropping dead links and `dist:skip`
  blocks from the root `README.md`.

## Open questions

- [x] Is the budget 185 files and 2,250 KB (about 10% over 168 files and
  2,069 KB)? Recommended: yes; growth past it is a reviewed decision.
  **Answer (owner, 2026-12-25):** Yes, 185 files and 2,250 KB.
- [x] Is the release window 10 releases (about one week at the current pace,
  18.8 KB)? Recommended: yes; an older copy becomes a conflict that
  `--replace-skills` backs up and replaces, so nothing is lost.
  **Answer (owner, 2026-12-25):** No; drop AC02. `skill-releases.json`
  keeps every release.
- [x] Retired skills: keep every map of a retired name, or only the newest?
  Recommended: every map; untouched old retired copies are still removed,
  SKILL-CLEANUP needs no amend, and it costs 0 KB today (no name is
  retired).
  **Answer (owner, 2026-12-25):** Moot after dropping AC02; nothing changes.
- [x] Should `dist.py size` fetch the previous `dist-v` tag, or use local
  tags and print the fetch line? Recommended: local tags and the fetch
  line; the size line is information, the budget check needs no tag, and
  a local check should not need the network.
  **Answer (owner, 2026-12-25):** Local tags plus the fetch hint, no
  network.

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
- 2026-12-25: Owner answers applied: budget 185 files / 2,250 KB kept;
  AC02 (release window for `skill-releases.json`) and AC04 (Action skips
  the eval suite) dropped, IDs not reused; retired-skill question moot;
  size line uses local tags plus the fetch hint, no network. SKILL-UPGRADE
  amend and constraint change removed; outcome table remeasured (167 files,
  about 2,065 KB).
- 2026-12-25: Consistency review applied: the specone amend sentence
  replaced by Amended by lines (owner decision); INSTALL-ANY-TOOL is a
  draft again, not cancelled.
- 2026-12-25: Owner decision during the build: AC05 changed to clone
  `dist` shallow, then add that clone as the submodule, then set
  `shallow = true`; git 2.54 refuses `git submodule add --depth 1 -b dist`
  when the remote's default branch is `main` (exit 128, reproduced). The
  outcome row is remeasured: one commit of `dist` (0.7 MB) for the person
  who adds it, one commit per branch tip (7.3 MB packed) for a teammate's
  recursive clone, against 15.9 MB for a full bare clone.
- 2026-12-25: Owner decision after the spec sync: AC01 gets an And clause
  for an unreadable version file or a `__version__` that is not `X.Y.Z`
  (exit 1 with the reason, no size line, like the no-commit case).
- 2026-12-25: Done (full lane); change note changes/2026-12-25-dist-size.md.
- 2026-12-25: Amended by DIST-COMPLETE-AC02: DIST-SIZE-AC03: on dist, root README links to repository files that do not ship become GitHub links (`https://github.com/visieai/specone/blob/main/<path>`) instead of being removed. AC text unchanged.
- 2026-12-25: Amended by SUBMODULE-SLIM-AC01: DIST-SIZE-AC05: docs/install.md now shows teammates a shallow clone of dist plus git submodule update --init --depth 1 instead of git clone --recursive, which still works but fetches one commit of every branch tip. The teammate part of the outcome row and the third scenario now point to SUBMODULE-SLIM (only `dist`, about 0.7 MB). AC text unchanged.
- 2026-12-28: Amended by owner decision 2026-12-28 (docs/proposals/2026-12-28-dist-budget.md): `DIST_MAX_KB` is 2400 KB (was 2250), for the v0.34 guard code; AC text unchanged otherwise.
- 2026-12-29: DIST-SIZE-AC06 amended: AC06 new: dist ships Python without comments and docstrings, proven to be the same program (about 507 KB less)
- 2026-12-29: Done (full lane); change note changes/2026-12-29-dist-size.md.

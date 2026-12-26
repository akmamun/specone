---
id: SUBMODULE-SLIM
title: Teammates' submodule clone fetches only the dist branch
status: active
owner: akmamun
app: cli
code: [docs/install.md, specs/features/dist-size/spec.md, plugin/cli/src/specone/templates/launcher.tmpl]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=SUBMODULE-SLIM
depends_on: [DIST-SIZE]
last_reviewed: 2026-12-26
---

# Teammates' submodule clone fetches only the dist branch

## Purpose

A team can add specone to its project as a git submodule on the slim `dist`
branch (docs/install.md, "Team: git submodule"). DIST-SIZE made the person
who adds it download one commit of `dist` (684 KB of `.git`). A teammate who
runs `git clone --recursive` downloads one commit of every specone branch
(7.2 MiB packed, measured below), not just `dist`. Git cannot be told to
clone only one branch for a submodule (see Constraints and non-goals). So
the docs show teammates two lines instead: clone `dist` shallow into
`tools/specone`, as the person who adds it does, then run
`git submodule update --init --depth 1`, which adopts that clone. A test
runs these lines against a local repository with several branches.

## Expected outcome

| Measure | Before (v0.33 `dist-size`) | After |
|---|---|---|
| A teammate's first `tools/specone` download (`.git` size) | 7,504 KB, 7.18 MiB packed, 13 refs (`git clone --recursive`) | 708 KB, 558 KiB packed, 2 refs: only `dist` (AC01) |
| A teammate's first download after `dist` moved on | 8,440 KB, 8.08 MiB packed | 708 KB, 558 KiB packed (AC01) |
| A teammate's update after a pull | not documented as slim | 708 KB, still only `dist` (AC02) |
| The person who adds it | 684 KB | 684 KB, unchanged |

How measured: on 2026-12-25 with git 2.54, a local bare repository with 11
branch tips of the specone repository (`main`, `dist`, `v032`,
`v032-fixes`, a Dependabot branch and six build branches), its default
branch `main`; a superproject made with the docs lines of DIST-SIZE-AC05;
`du -sk` of the submodule's git folder, `git count-objects -vH`
(`size-pack`) and `git for-each-ref | wc -l`. Every git call set
`protocol.file.allow=always`.

## Users and scenarios

- A teammate clones the team's project, then runs the two documented lines.
  `tools/specone` checks out the commit the project recorded and holds
  only commits of `dist` (the `dist` tip and the recorded commit), no other
  specone branch.
- The team updates specone and commits the new submodule commit. The
  teammate pulls and runs `git submodule update --init --depth 1`; the
  submodule moves to the new commit and still holds only `dist`.
- A teammate who runs `git clone --recursive` anyway still gets a working
  submodule; the docs say it downloads one commit of every specone branch.

## Requirements

- Where docs/install.md tells teammates how to get the submodule, the
  system shall show a shallow clone of `dist` into `tools/specone`
  followed by `git submodule update --init --depth 1`.
- Where docs/install.md tells teammates how to update after a pull, the
  system shall show `git submodule update --init --depth 1`.

## Acceptance criteria

### SUBMODULE-SLIM-AC01: Teammates fetch only dist on their first clone

- **Given** the `## Team: git submodule` section of docs/install.md
- **When** a teammate reads how to get the submodule in a fresh clone of the
  team's project
- **Then** the section shows, in this order and after the person-who-adds
  lines of DIST-SIZE-AC05, the lines
  `git clone --depth 1 -b dist https://github.com/visieai/specone.git tools/specone`
  and `git submodule update --init --depth 1`, run in the project's folder
- **And** for specone in a local folder it shows
  `git clone --depth 1 -b dist file:///path/to/specone tools/specone` and
  `git -c protocol.file.allow=always submodule update --init --depth 1`
- **And** it says `git clone --recursive` also works but downloads one
  commit of every specone branch
- **And** it says the two lines are for a fresh clone, where
  `tools/specone` is empty; a teammate whose `tools/specone` is already
  filled keeps it and runs only `git submodule update --init --depth 1`
- **And** a test with a local specone repository (default branch `main`,
  plus `dist` and one more branch) and a superproject made with the
  DIST-SIZE-AC05 lines runs the two teammate lines, read from the docs,
  after `dist` moved on: the teammate's submodule checks out the recorded
  commit, is shallow, has `origin/dist` as its only remote-tracking ref,
  and does not hold the commit at the tip of `main` or of the other branch
- **And** the test builds the URL with `Path.as_uri()` and sets
  `protocol.file.allow=always`, so it runs on Linux, macOS and Windows

### SUBMODULE-SLIM-AC02: Teammates stay on dist after a pull

- **Given** a teammate's submodule made with the AC01 lines
- **When** the team commits a newer `dist` commit and the teammate pulls and
  runs `git submodule update --init --depth 1`, the update line the
  section shows for teammates
- **Then** the submodule checks out the newly recorded commit and still has
  `origin/dist` as its only remote-tracking ref and no commit of `main`
  or of the other branch
- **And** the same test proves it, with the same URL and `protocol.file`
  rules as AC01

## Constraints and non-goals

- Changes DIST-SIZE-AC05 by an `Amended by SUBMODULE-SLIM` History line in
  that spec, written by the build, with no AC rewrite and no re-approval:
  the docs now show teammates the AC01 lines instead of
  `git clone --recursive`, and its outcome row and scenario point to this
  spec. DIST-SIZE-AC05's lines and its round-trip test stay as they are;
  `git clone --recursive` still gives a shallow submodule on the recorded
  commit.
- The teammate bullet of docs/install.md ("Teammates run
  `git clone --recursive <your repo>`, or `git submodule update --init` in
  a clone they already have") is replaced by the AC01 lines and the
  already-filled case; every teammate `git submodule update` line in that
  section gains `--depth 1`. No steps to slim an existing, larger
  `tools/specone`: the one-time larger download stays.
- Why git cannot do it alone: `git clone --recursive` runs
  `git submodule update --no-single-branch`, and git's submodule clone
  never passes the submodule's branch, so it fetches every branch tip, or
  with `--single-branch` only the remote's default branch.
- Standard git ways checked with git 2.54 and left out, because each still
  fetches more than `dist`:
  - Rejected option: `git clone --recurse-submodules --shallow-submodules`
    (same as `--recursive` with `shallow = true`: every branch tip,
    7.17 MiB).
  - Rejected option: `git submodule update --init --depth 1 --single-branch`
    or `git clone --recursive --single-branch` (the submodule clone takes the
    remote's default branch `main`, then fetches the recorded commit:
    5.65 to 6.55 MiB).
  - Rejected option: `submodule.<name>.branch` with
    `git submodule update --init --remote` (the clone ignores the branch and
    then fails: `Unable to find refs/remotes/origin/dist revision`).
  - Rejected option: `submodule.<name>.fetchRecurseSubmodules` and
    `clone.defaultRemoteName` (they change fetch recursion and the remote's
    name, not which branches a clone fetches).
  - Rejected option: `git clone --revision=<commit>` (git 2.49 and newer
    only, and the teammate would first have to look up the commit).
- The person-who-adds lines, the `shallow = true` line and the
  `git submodule update --remote tools/specone` update line of
  DIST-SIZE-AC05 are unchanged; that clone is single-branch, so its later
  updates fetch only `dist` (716 KB after one update, measured).
- The launcher's hint for an empty submodule
  (`plugin/cli/src/specone/templates/launcher.tmpl`) gives the AC01
  teammate lines (and the local-folder pair) in place of
  `git submodule update --init --recursive` (fix, 2026-12-25). No change to
  the CI example that checks out submodules with `actions/checkout`
  (`submodules: recursive`); it still works, with the larger download.
- The submodule fetches a recorded commit by its ID when it is not the tip
  of `dist`; GitHub allows this (protocol v2), as the test's local
  repository does.
- Only docs/install.md, the launcher hint and their tests change; no new
  dependency.

## Glossary

- **`dist`:** the release-only branch that plugin installs and submodules
  download (D0029).
- **Submodule:** another git repository pinned at one commit inside a
  project's folder (here `tools/specone`).
- **Superproject:** the team's project that contains the submodule.
- **Remote-tracking ref:** a local copy of a branch of the remote, such as
  `origin/dist`.
- **Adopt:** `git submodule update` uses the repository already cloned at
  the path instead of cloning again.
- **Branch tip:** the newest commit of a branch.
- **Recorded commit:** the specone commit the team's project stores for
  `tools/specone`.
- **Shallow:** holding only the newest commit, not the history.

## Open questions

## History

- 2026-12-25: Created.
- 2026-12-25: Drafted from the owner's v0.33 request after DIST-SIZE's
  measurement; the git options were tried on a local bare copy with 11
  branch tips (see Expected outcome).
- 2026-12-25: Spec review applied: scenario no longer says one commit
  after `dist` moved on; AC01 covers an already-filled `tools/specone`;
  the replaced teammate bullet and `--depth 1` on every teammate update
  line stated; git internals moved from Purpose to Constraints; glossary
  entries added.
- 2026-12-25: Done (quick lane); change note changes/2026-12-25-submodule-slim.md.
- 2026-12-25: Reopened (fix, gap audit): the launcher's hint for an empty
  submodule still gave `git submodule update --init --recursive`, which
  fetches every specone branch; it now gives the AC01 teammate lines and
  the local-folder pair. Constraints and `code` updated; ACs unchanged.
- 2026-12-26: Done (quick lane); change note changes/2026-12-26-submodule-slim.md.
- 2026-12-26: Done again (quick lane) after the end review: F3 fixed (the
  `code` list no longer names another spec's plan) and DIST-SIZE's outcome
  row and scenario point here; change note changes/2026-12-26-submodule-slim.md.

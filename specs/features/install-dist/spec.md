---
id: INSTALL-DIST
title: One install source for the plugin, every install command correct
status: active
owner: akmamun
app: cli
code: [scripts/install_check.py, Makefile, README.md, docs/install.md, docs/contract.md, docs/troubleshooting.md, CONTRIBUTING.md, plugin/cli/src/specone/update.py, specs/features/slim-tag/spec.md, specs/features/update-notice/spec.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=INSTALL-DIST
depends_on: [SLIM-TAG, UPDATE-NOTICE, DOCS-SITE]
last_reviewed: 2026-12-25
---

# One install source for the plugin, every install command correct

## Purpose

The docs install the Claude Code plugin from a pinned tag
(`/plugin install specone --marketplace visieai/specone#dist-v0.32.0`), and
say to upgrade by removing the marketplace and installing the next tag. Claude
Code stores the source a person typed (in user settings, and in the
repository's `.claude/settings.json` for a project install) and refuses to
add the same marketplace from another source: "Cannot add marketplace
"specone": its source doesn't match its extraKnownMarketplaces entry". On
2026-12-25 the owner hit this in a fresh project, because the user settings
already held specone from `#dist`; and three repositories with a project
install stayed on 0.31.0 after the user install moved to 0.32.0, because the
docs name no project-scope update. The same pinned line is in the README, the
docs site (built from `docs/install.md`) and the CLI's update notice.

This change makes `visieai/specone#dist` the one plugin source in every
install line. The upgrade becomes one update command, also for a project
install. The pinned tag stays as one optional note, with the way back to
`#dist`. Every install command is checked against the commands Claude Code
2.1.352 really has. This follows the other spec tools (Spec Kit, OpenSpec):
one install line, then one update command.

## Expected outcome

| Measure | Before (v0.32.0) | After |
|---|---|---|
| Install lines or prose that pin a plugin tag (outside the pin note) | 9 (README 2, install.md 4, update notice 1, contract.md 1, troubleshooting 1) | 0 |
| Steps to upgrade a plugin install | 3 (remove, install with the new tag, restart) | 2 (update, restart) |
| Install commands that do not match `claude plugin help` | not checked | 0, by test |

How measured: this spec's tests, and `make install-check` (AC06) before each
release. Evidence before the change (2026-12-25, Claude Code 2.1.352, empty
`HOME` per path): the `#dist` line installs 0.32.0; the pinned README line on
the same machine is refused ("source doesn't match"); a teammate in a
repository with a project install gets "Plugin specone not found"; the
teammate's own `--marketplace visieai/specone#dist --scope project` line
installs 0.32.0; the CLI git URL, `specone init --tools codex` and the
submodule block work.

Not checked by a script: the folder-trust prompt that offers the plugin from
a committed `.claude/settings.json` is interactive; it is checked once by
hand.

## Users and scenarios

- A new user copies the install line from the README or the docs site; the
  plugin installs from `#dist`.
- A user who added specone earlier from `#dist` copies the same line in a new
  project; there is no "source doesn't match" refusal.
- A user upgrades: `claude plugin marketplace update specone`, then
  `claude plugin update specone@specone`, then restarts Claude Code. A
  project install adds `--scope project`, run inside that project.
- A team that must stay on one release reads the pin note and uses
  `#dist-v<version>`, knowing it gets no updates and cannot sit next to a
  `#dist` entry.
- The CLI sees a newer release and prints the update command for a plugin
  install, the same as the docs.

## Requirements

- Where the docs, the README or the update notice show a Claude Code plugin
  install, marketplace or upgrade command with a `visieai/specone` source, the
  system shall use `visieai/specone#dist`, except in the one pin note of
  `docs/install.md`.
- When a person looks up how to upgrade the plugin, the system shall give
  `claude plugin marketplace update specone` and
  `claude plugin update specone@specone`, with `--scope project` for a
  project install.
- When a person hits the "source doesn't match" refusal or a project install
  that stays on an older release, the system shall name the cause and the fix
  in `docs/troubleshooting.md`.
- Where the docs or the update notice show a `claude plugin` or `/plugin`
  command, the system shall use only the subcommands and options AC04 lists
  (all in Claude Code 2.1.352 `claude plugin help`), with the same names for
  `/plugin`.

## Acceptance criteria

### INSTALL-DIST-AC01: One plugin source in the docs

- **Given** README.md, docs/install.md, docs/contract.md,
  docs/troubleshooting.md and CONTRIBUTING.md
- **When** a line holds a `/plugin install`, `/plugin marketplace add` or
  `claude plugin` command with a `visieai/specone` source
- **Then** that source is `visieai/specone#dist`, except inside the section
  `### Pin a version` of docs/install.md, which shows
  `visieai/specone#dist-v<version>` of the CLI's `__version__`
- **And** that section says a pinned install gets no updates and that the
  marketplace must be removed (`claude plugin marketplace remove specone`)
  before it is added from another source
- **And** no prose outside the pin note tells a person to install or upgrade
  the plugin from a `#dist-v` tag: docs/contract.md's "A tag" bullet says
  plugin installs use `#dist` (the pin note for a fixed release), the
  troubleshooting entry for missing or old commands after an update gives the
  update command, and the README's upgrade bullet links the upgrade in
  docs/install.md
- **And** the `uv tool install` and `pipx install` `@v<version>` lines and the
  review Action's `uses: ...@v<version>` are unchanged

### INSTALL-DIST-AC02: Upgrade and troubleshooting name the real commands

- **Given** docs/install.md and docs/troubleshooting.md
- **When** a person looks up how to upgrade the plugin
- **Then** docs/install.md gives `claude plugin marketplace update specone`,
  then `claude plugin update specone@specone`, then a restart, then
  `/specone:init` (or `specone init`) once in each project, and says a project
  install runs the update with `--scope project` inside that project
- **And** it says a pinned install (`#dist-v...`) moves to `#dist` once:
  `claude plugin marketplace remove specone`, then the install line
- **And** docs/install.md has a `## Upgrade` section (these steps, and the uv,
  pipx and submodule upgrades) and a `## Remove` section
  (`claude plugin uninstall specone@specone`, then
  `claude plugin marketplace remove specone`; `uv tool uninstall specone` or
  `pipx uninstall specone`), so other pages can link `install.md#upgrade` and
  `install.md#remove`
- **And** docs/troubleshooting.md has one entry for the "source doesn't match
  its extraKnownMarketplaces entry" refusal (cause: the marketplace is already
  known from another source; fix: install from that source, or remove the
  marketplace first) and one for a project install that stays on an older
  release (fix: the update with `--scope project` inside that project; if the
  project's `.claude/settings.json` names a `#dist-v...` source, remove the
  marketplace there, install from `#dist` with `--scope project`, and commit
  the settings file)

### INSTALL-DIST-AC03: The update notice gives the same upgrade

- **Given** a newer release `<new>` and a CLI running as a Claude Code plugin
  install
- **When** the update notice is built
- **Then** its `<how>` is
  `` `claude plugin marketplace update specone`, then `claude plugin update specone@specone` (`--scope project` for a project install), restart, then `/specone:init` ``
- **And** it ends with
  `` (pinned `#dist-v...` install: `claude plugin marketplace remove specone`, then `/plugin install specone --marketplace visieai/specone#dist`) ``;
  the notice prints both paths and does not read Claude Code's settings
- **And** the project-copy and uv or pipx `<how>` texts are unchanged

### INSTALL-DIST-AC04: Every install command exists in Claude Code

- **Given** every `claude plugin` and `/plugin` command in the files of AC01
  and in the update notice texts
- **When** the test reads them
- **Then** each uses a subcommand from `install`, `uninstall`, `update`,
  `marketplace add`, `marketplace update`, `marketplace remove` and `list`;
  every plugin source is the short GitHub form `visieai/specone#<ref>`, never
  a `https://github.com/visieai/specone.git` address (Claude Code stores that
  as another source type and refuses it next to a `visieai/specone` entry);
  `--marketplace` only follows a bare plugin name (`specone`), a
  `plugin@marketplace` name never has `--marketplace`, and `--scope` is only
  `user`, `project` or `local`
- **And** docs/install.md names the lowest Claude Code version each form
  needs, as it does today (2.1.275 for `/plugin install --marketplace`,
  2.1.292 for `claude plugin install --marketplace`)

### INSTALL-DIST-AC05: The team section works for a teammate

- **Given** docs/install.md
- **When** a person looks up how a team shares the plugin
- **Then** it says that `--scope project` records only `enabledPlugins` in
  the repository and the marketplace in the installer's user settings, so a
  teammate also runs the same install line,
  `claude plugin install specone --marketplace visieai/specone#dist --scope project`
  (or `/plugin install ...` in Claude Code), inside the repository
- **And** it shows the `.claude/settings.json` block to commit
  (`extraKnownMarketplaces` with the `specone` GitHub source `visieai/specone`,
  ref `dist`, and `enabledPlugins` `specone@specone`), so Claude Code offers
  the plugin when a teammate trusts the folder

### INSTALL-DIST-AC06: A fresh-install check runs every documented path

- **Given** `make install-check` (scripts/install_check.py)
- **When** a maintainer runs it before a release
- **Then** it runs, each with an empty `HOME` in a temporary folder, the
  documented install line, the upgrade line, the project install plus a
  teammate install in a fresh git repository, the CLI install from the
  documented git URL in a temporary virtual environment, and `specone init`
  in a fresh git repository, and prints one row per path: `pass`, `FAIL`
  with the last output line, or `skipped (<reason>)` when `claude` or the
  network is missing
- **And** it exits 1 when a path fails, never touches the real `HOME`, and
  CONTRIBUTING's release steps list it next to `make tool-live`

## Constraints and non-goals

- Amends approved ACs, each through `specone amend <ID> --source INSTALL-DIST`
  after this spec is approved (D0034, AMEND-PROOF): SLIM-TAG-AC02 (amended
  in full: the ref is `#dist`, except `#dist-v<version>` of `__version__` in
  the pin note; docs/contract.md still says the `dist-vX.Y.Z` tag holds the
  same files as `dist` at that release; the uv, pipx and Action `@vX.Y.Z`
  refs are unchanged), SLIM-TAG-AC04
  (CONTRIBUTING says the docs install from `#dist` and show the `dist-vX.Y.Z`
  tag in the pin note), UPDATE-NOTICE-AC04 (the plugin `<how>` text).
- SLIM-TAG-AC01 and AC03 stay as approved: the release still pushes the
  `dist-vX.Y.Z` tag, and `make release` still moves the one pin.
- No change to the `dist` branch, the release workflow, the marketplace file
  or what `specone init` writes.
- The uv and pipx CLI installs keep their `@vX.Y.Z` tag: a git tag install
  does not have the marketplace conflict.
- The docs site needs no change of its own: it is built from docs/install.md
  (DOCS-SITE).
- Decisions and the archive keep their history; only the live docs change.

## Glossary

- **`#dist`:** the release-only branch of the repository; it moves only when
  a release is published.
- **Pin note:** the `### Pin a version` section of docs/install.md.
- **Marketplace:** the `specone` source entry Claude Code installs the plugin
  from, kept in `extraKnownMarketplaces` of its settings.
- **Project install:** a plugin install recorded in the project's
  `.claude/settings.json` (`--scope project`).
- **Update notice:** the line the CLI prints when a newer release is out
  (UPDATE-NOTICE).

## Open questions

None.

## History

- 2026-12-25: Drafted from the owner's "source doesn't match" refusal in a
  fresh project and the three project installs left on 0.31.0.
- 2026-12-25: Spec review applied: a way off the pin in AC02 and AC03, prose
  pins in AC01, `/specone:init` in the upgrade, the full SLIM-TAG-AC02 amend,
  requirement wording, glossary. The three repositories on 0.31.0 hold
  `#dist`, so the `--scope project` update moves them.
- 2026-12-25: Added AC05 and AC06 from a fresh-install test run: a project
  install leaves teammates with "Plugin not found", and the paths need a
  repeatable check.
- 2026-12-25: AC02 names the `## Upgrade` and `## Remove` sections that
  DOCS-SITE-MORE links to.
- 2026-12-25: AC04 forbids the https address form: the owner's
  `/plugin marketplace add https://github.com/visieai/specone.git#dist-v0.32.0`
  was refused next to a `visieai/specone` entry for the same tag.
- 2026-12-25: Build notes (final audit, inside the approved ACs): README.md
  and docs/install.md keep COMMAND-CONSISTENCY-AC04's sentence "update with
  `/specone:init`, or `specone init` in a terminal" word for word; `## Remove`
  gives `--scope project` for a project install (checked: the uninstall
  without it is refused) and links the troubleshooting entry for removing
  specone from a project; the team section also shows the two-command form
  (`marketplace add ... --scope project`, then `install specone@specone
  --scope project`), checked to write the same settings block;
  `make install-check` adds rows for the source switch from `#dist-v`, the
  Remove commands and the team two-command form, and says Windows and uv or
  pipx are not covered; each command has a 10-minute limit (a
  timeout is a `FAIL` row), and the check refuses to start (exit 1) when the
  temporary folder lies under the real `HOME`.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-install-dist.md.
- 2026-12-29: Amended by UPDATE-NOTICE: INSTALL-DIST-AC03: the plugin notice names `specone upgrade`; the two `claude plugin` commands stay for a project without a plugin launcher, and the pinned-install commands move to `specone upgrade` (UPGRADE-CMD). AC text unchanged.

# Change note: One install source for the plugin, every install command correct (INSTALL-DIST)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/install-dist/spec.md`
- Commit range: 81846b2a..HEAD
- Review: 11 findings; by severity: blocker 0, major 2, minor 6, nit 3; by lens: spec-compliance 5, task 6; open 0, fixed 11, waived 0.

## What changed

- Every Claude Code plugin install line in the README and the docs now uses
  `visieai/specone#dist`. Copying the line in a new project no longer hits
  "source doesn't match its extraKnownMarketplaces entry".
- A pinned release (`#dist-v<version>`) is shown only in one place: the new
  "Pin a version" note in `docs/install.md`. It says a pinned install gets no
  updates and how to switch back to `#dist`.
- `docs/install.md` has new **Upgrade** and **Remove** sections. Upgrading
  the plugin is now two commands and a restart: `claude plugin marketplace update specone`,
  then `claude plugin update specone@specone` (with `--scope project` for a
  project install), then a restart.
- A new "Share the plugin with a team" section explains that a teammate runs
  the same install line, and shows the `.claude/settings.json` block to
  commit and the two commands that write it.
- `docs/troubleshooting.md` covers the "source doesn't match" refusal and a
  project install that stays on an older release.
- The CLI's update notice for a plugin install gives the same upgrade steps
  as the docs.
- New `make install-check` (maintainer, before `make release`): runs every
  documented install, upgrade, team, source-switch and remove path with an
  empty temporary `HOME` each and prints one row per path. Windows and
  uv or pipx are not covered (pip from the git URL stands in).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| INSTALL-DIST-AC01 | new | plugin/cli/tests/test_install_dist.py, plugin/cli/tests/test_slim_tag.py |
| INSTALL-DIST-AC02 | new | plugin/cli/tests/test_install_dist.py |
| INSTALL-DIST-AC03 | new | plugin/cli/tests/test_install_dist.py, plugin/cli/tests/test_update_notice.py |
| INSTALL-DIST-AC04 | new | plugin/cli/tests/test_install_dist.py |
| INSTALL-DIST-AC05 | new | plugin/cli/tests/test_install_dist.py |
| INSTALL-DIST-AC06 | new | plugin/cli/tests/test_install_check.py |

## Decisions made during the work

- SLIM-TAG-AC02, SLIM-TAG-AC04 and UPDATE-NOTICE-AC04 are amended through
  `specone amend <ID> --source INSTALL-DIST`, as the approved Constraints
  say; the owner approves them again.
- From the owner's final audit, inside the approved ACs: the COMMAND-CONSISTENCY
  sentence stays word for word, Remove gives `--scope project`, the team
  section shows the two-command form, and install-check has the source-switch,
  remove and team rows (spec History, 2026-12-25 build notes).
- The draft specs KNOWLEDGE-FRESH and REMOVE-UNUSED were brought from the plan
  branch (coordinator's choice), so `make check` validates on this branch.
- Waived review findings: none. Forced moves: none.

## Follow-ups

- The folder-trust prompt for a committed `.claude/settings.json` is
  interactive; check it once by hand before the release.

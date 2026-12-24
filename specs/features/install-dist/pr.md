feat(INSTALL-DIST): One install source for the plugin, every install command correct

## What changed

- Every Claude Code plugin install line in the README and the docs uses
  `visieai/specone#dist`, so the same line works in every project (no more
  "source doesn't match its extraKnownMarketplaces entry").
- A pinned release appears only in the new "Pin a version" note of
  `docs/install.md`, with the way back to `#dist`.
- `docs/install.md` has new **Upgrade** and **Remove** sections and a
  "Share the plugin with a team" section; upgrading the plugin is
  `claude plugin marketplace update specone`, then
  `claude plugin update specone@specone` (`--scope project` for a project
  install), then a restart.
- `docs/troubleshooting.md` covers the "source doesn't match" refusal and a
  project install left on an older release.
- The CLI's update notice for a plugin install gives the same steps.
- New `make install-check` (maintainer, before `make release`) runs every
  documented install path with a fresh temporary `HOME` and prints one row
  per path. Windows and uv or pipx are not covered.
- SLIM-TAG-AC02, SLIM-TAG-AC04 and UPDATE-NOTICE-AC04 are amended
  (`specone amend --source INSTALL-DIST`); they wait for the owner's approval.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| INSTALL-DIST-AC01 | One plugin source in the docs | plugin/cli/tests/test_install_dist.py, plugin/cli/tests/test_slim_tag.py |
| INSTALL-DIST-AC02 | Upgrade and troubleshooting name the real commands | plugin/cli/tests/test_install_dist.py |
| INSTALL-DIST-AC03 | The update notice gives the same upgrade | plugin/cli/tests/test_install_dist.py, plugin/cli/tests/test_update_notice.py |
| INSTALL-DIST-AC04 | Every install command exists in Claude Code | plugin/cli/tests/test_install_dist.py |
| INSTALL-DIST-AC05 | The team section works for a teammate | plugin/cli/tests/test_install_dist.py |
| INSTALL-DIST-AC06 | A fresh-install check runs every documented path | plugin/cli/tests/test_install_check.py |

## Red and green

| Phase | Command | Exit code | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=INSTALL-DIST` | 2 | 2026-12-24T19:07:08Z |
| green | `make -C ../.. test-spec SPEC=INSTALL-DIST` | 0 | 2026-12-24T19:14:16Z |
| red (review fixes) | `make -C ../.. test-spec SPEC=INSTALL-DIST` | 2 | 2026-12-24T19:24:07Z |
| green (review fixes) | `make -C ../.. test-spec SPEC=INSTALL-DIST` | 0 | 2026-12-24T19:24:22Z |

## Review

Review: 11 findings; by severity: blocker 0, major 2, minor 6, nit 3; by lens: spec-compliance 5, task 6; open 0, fixed 11, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-install-dist.md](changes/2026-12-25-install-dist.md)

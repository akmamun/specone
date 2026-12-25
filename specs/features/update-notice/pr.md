feat(UPDATE-NOTICE): specone tells the user when a newer release is out

## What changed

INSTALL-DIST (owner-approved, v0.33) amended UPDATE-NOTICE-AC04. UPDATE-NOTICE-AC04 amended: INSTALL-DIST: the plugin update notice gives `claude plugin marketplace update specone`, then `claude plugin update specone@specone` (`--scope project` for a project install), with the way off a pinned `#dist-v...` install (INSTALL-DIST-AC03, approved by the owner)

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| UPDATE-NOTICE-AC01 | Check GitHub at most once a day | `plugin/cli/tests/test_update_notice.py` |
| UPDATE-NOTICE-AC02 | The user or CI can turn it off | `plugin/cli/tests/__init__.py`, `plugin/cli/tests/test_update_notice.py` |
| UPDATE-NOTICE-AC03 | One notice line; the next step is unchanged | `plugin/cli/tests/test_update_notice.py`, `plugin/cli/tests/test_update_notice_skills.py` |
| UPDATE-NOTICE-AC04 | The update command fits the install | `plugin/cli/tests/test_update_notice.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T08:59:55Z |
| green | `make -C ../.. check` | 0 | 2026-12-24T19:41:19Z |

## Review

Review: 2 findings; by severity: blocker 0, major 0, minor 0, nit 2; by lens: security 1, spec-compliance 1; open 2, fixed 0, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-update-notice.md](changes/2026-12-25-update-notice.md)

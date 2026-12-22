feat(UPDATE-NOTICE): specone tells the user when a newer release is out

## What changed

`specone next` shows one line when a newer specone release is out, with the
new version and the update command for this install (plugin, project copy or
uv/pipx tool), and adds `update` to its JSON. help, status and the end of a
spec run show it right before `Next:`; the next step is unchanged. GitHub is
asked at most once a day with a 2-second timeout and no project or user data;
any failure shows nothing. `SPECONE_NO_UPDATE_CHECK=1`, `CI` or
`[updates] check = false` turns it off.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| UPDATE-NOTICE-AC01 | Check GitHub at most once a day | plugin/cli/tests/test_update_notice.py |
| UPDATE-NOTICE-AC02 | The user or CI can turn it off | plugin/cli/tests/test_update_notice.py, plugin/cli/tests/__init__.py |
| UPDATE-NOTICE-AC03 | One notice line; the next step is unchanged | plugin/cli/tests/test_update_notice.py, plugin/cli/tests/test_update_notice_skills.py |
| UPDATE-NOTICE-AC04 | The update command fits the install | plugin/cli/tests/test_update_notice.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-22T08:59:55Z |
| green | `make -C ../.. test` | 0 | 2026-12-22T09:05:10Z |

## Review

- By severity: minor 3, nit 1
- By lens: spec-compliance 3, security 1
- Open 0, fixed 4, waived 0, accepted 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-update-notice.md](changes/2026-12-22-update-notice.md)

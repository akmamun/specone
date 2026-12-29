feat(UPGRADE-CMD): specone upgrade updates specone the way it was installed

## What changed

- New command `specone upgrade`. It finds out how specone was installed (Claude Code plugin, uv, pipx or git submodule), asks GitHub for the latest release, prints the commands and runs them. At the end it says what is left to do, such as restarting Claude Code or running `specone init`. It never commits.
- `specone upgrade --dry-run` prints the same and runs none of the update commands. When this version is the newest, it says so and changes nothing.
- It stops at the first command that fails, cannot start or runs longer than 10 minutes, and names the commands that did not run.
- When it is not sure, it changes nothing, names the case and shows the commands to run by hand. Examples are a pinned plugin, a submodule with local changes and an unknown install.
- On Windows, uv and pipx installs are updated by hand, because a running program cannot be replaced; specone prints the one command.
- Only a person runs it: the guard hook refuses an agent's call, also with `--dry-run`. `--json` prints one `specone.upgrade/1` object.

Known limits:

- Not tested: a real upgrade with `uv`, `pipx` or `claude`. The tests use fake tools on `PATH` and no network.
- Not tested: Windows. No run on Windows is recorded for this change. The Windows rules (AC04, `claude.cmd`, stopping a timed-out tool) have tests with stubs.
- One real upgrade per install type should be tried after the release; until then its result is unknown.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| UPGRADE-CMD-AC01 | One command updates this install | `plugin/cli/tests/test_upgrade_cmd.py` |
| UPGRADE-CMD-AC02 | It stops at the first failure | `plugin/cli/tests/test_upgrade_cmd.py` |
| UPGRADE-CMD-AC03 | When it is not sure, it changes nothing | `plugin/cli/tests/test_upgrade_cmd.py` |
| UPGRADE-CMD-AC04 | On Windows, uv and pipx installs are done by hand | `plugin/cli/tests/test_upgrade_cmd.py` |
| UPGRADE-CMD-AC05 | Only a person runs it | `plugin/cli/tests/test_upgrade_cmd.py` |

## Red and green

The last red and green runs of this round; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=UPGRADE-CMD` | 2 | 2026-12-29T12:33:30Z (61.4 s) |
| green | `make -C ../.. test-spec SPEC=UPGRADE-CMD` | 0 | 2026-12-29T12:34:33Z (56.5 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: 26 findings; by severity: blocker 0, major 4, minor 18, nit 4; by lens: security 10, spec-compliance 16; open 0, fixed 26, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-29-upgrade-cmd.md](changes/2026-12-29-upgrade-cmd.md)

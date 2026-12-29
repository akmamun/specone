# Change note: specone upgrade updates specone the way it was installed (UPGRADE-CMD)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/upgrade-cmd/spec.md`
- Commit range: f825bfab..HEAD (merge base with `origin/main`; the branch also holds the other v0.34 work)
- Review: 26 findings; by severity: blocker 0, major 4, minor 18, nit 4; by lens: security 10, spec-compliance 16; open 0, fixed 26, waived 0.

## What changed

- New command `specone upgrade`. It finds out how specone was installed (Claude Code plugin, uv, pipx or git submodule), asks GitHub for the latest release, prints the commands and runs them. At the end it says what is left to do, such as restarting Claude Code or running `specone init`. It never commits.
- `specone upgrade --dry-run` prints the same and runs none of the update commands. When this version is the newest, it says so and changes nothing.
- It stops at the first command that fails, cannot start or runs longer than 10 minutes, and names the commands that did not run.
- When it is not sure, it changes nothing, names the case and shows the commands to run by hand. Examples are a pinned plugin, a submodule with local changes and an unknown install.
- On Windows, uv and pipx installs are updated by hand, because a running program cannot be replaced; specone prints the one command.
- Only a person runs it: the guard hook refuses an agent's call, also with `--dry-run`. `--json` prints one `specone.upgrade/1` object.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| UPGRADE-CMD-AC01 | new | `plugin/cli/tests/test_upgrade_cmd.py` |
| UPGRADE-CMD-AC02 | new | `plugin/cli/tests/test_upgrade_cmd.py` |
| UPGRADE-CMD-AC03 | new | `plugin/cli/tests/test_upgrade_cmd.py` |
| UPGRADE-CMD-AC04 | new | `plugin/cli/tests/test_upgrade_cmd.py` |
| UPGRADE-CMD-AC05 | new | `plugin/cli/tests/test_upgrade_cmd.py` |

## Decisions made during the work

- Approval: akmamun approved the spec on 2026-12-29 (10:24Z).
- Three review rounds found 26 findings; all are fixed. A final audit then found one more problem, fixed the same day with a failing test first. Waivers: none. Forced moves: none.
- Programs are started by their full path. A tool inside the project, or a link to one there, counts as missing, so a repository cannot supply `git`, `claude`, `uv` or `pipx`.
- That last fix: specone inside another tool's uv or pipx folder is not treated as a specone install.
- Amended by History lines: HUMAN-ONLY-AC01 (the guard's list of commands that only a person runs).
- Test runs: the red and green runs of this round are in `state.json`; verify: see `state.json` (not run when this text was written).

## Follow-ups

- Not tested: a real upgrade with `uv`, `pipx` or `claude`. The tests use fake tools on `PATH` and no network.
- Not tested: Windows. No run on Windows is recorded for this change. The Windows rules (AC04, `claude.cmd`, stopping a timed-out tool) have tests with stubs.
- One real upgrade per install type should be tried after the release; until then its result is unknown.

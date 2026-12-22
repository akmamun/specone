feat(FLOW-SHIP): From approval to an open PR without extra steps

## What changed

- `/specone:approve` in Claude Code goes on with the build of the approved
  spec in the same reply (not with `--pr`, a refusal or another next step).
- New `specone pr <ID>`: pushes a done spec's branch and opens its PR from
  `pr.md` (git and `gh` as argument lists, never `--force`); reuses an open
  PR; refuses with nothing pushed on a wrong branch, no git or no `pr.md`;
  prints the manual commands when `gh`, `origin` or a command fails. The
  spec and fix skills run it only after the user's yes.
- New `specone init --pr-check` / `--no-pr-check`: an optional, pinned,
  read-only `.github/workflows/specone-check.yml` that runs
  `specone validate --require-tests`; asked by `/specone:init`, never in
  the first-run setup.
- Fixed findings are written to SARIF as `kind: pass`, `level: none`
  (`review.sarif` and `specone audit --sarif`).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FLOW-SHIP-AC01 | The build goes on after approval | plugin/cli/tests/test_flow_ship.py |
| FLOW-SHIP-AC02 | Push and PR on the user's yes | plugin/cli/tests/test_flow_ship.py |
| FLOW-SHIP-AC03 | An optional pull request check | plugin/cli/tests/test_flow_ship.py |
| FLOW-SHIP-AC04 | Fixed findings are not errors in SARIF | plugin/cli/tests/test_flow_ship.py |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` (in `plugin/cli`) | 2 | 2026-12-22T08:56:01Z |
| green | same | 0 | 2026-12-22T09:01:48Z |

Latest round (final review fix, `fix/` branch for `specone pr`). Earlier
rounds: red 06:15:05Z / green 07:46:27Z, red 08:19:03Z / green 08:28:38Z.

## Review

Review: no findings (open 0, fixed 0, waived 0).

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-flow-ship.md](changes/2026-12-22-flow-ship.md)

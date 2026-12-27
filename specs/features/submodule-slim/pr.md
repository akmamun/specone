fix(SUBMODULE-SLIM): the launcher hint for an empty submodule gives the slim teammate lines

## What changed

- SUBMODULE-SLIM-AC01 (its teammate lines, now also in the launcher): when specone is a git submodule in `tools/specone` and that folder is empty, the launcher's hint gives the slim teammate lines, `git clone --depth 1 -b dist https://github.com/visieai/specone.git tools/specone` then `git submodule update --init --depth 1`, plus the local-folder pair with `protocol.file.allow=always`. Before, it gave `git submodule update --init --recursive`, which fetches every specone branch. AC text unchanged; the spec's Constraints and `code` name the launcher.
- End review: the spec's `code` list no longer names another spec's plan (F3), and DIST-SIZE's History says its teammate outcome row and third scenario point to SUBMODULE-SLIM. No behavior change.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SUBMODULE-SLIM-AC01 | Teammates fetch only dist on their first clone | `plugin/cli/tests/test_submodule_slim.py` |
| SUBMODULE-SLIM-AC02 | Teammates stay on dist after a pull | `plugin/cli/tests/test_submodule_slim.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SUBMODULE-SLIM` | 2 | 2026-12-26T00:05:44Z |
| green | `make -C ../.. test-spec SPEC=SUBMODULE-SLIM` | 0 | 2026-12-26T00:06:01Z |

## Review

Review: 3 findings; by severity: blocker 0, major 0, minor 2, nit 1; by lens: spec-compliance 3; open 0, fixed 3, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-submodule-slim.md](changes/2026-12-26-submodule-slim.md)

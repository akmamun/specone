feat(SUBMODULE-SLIM): Teammates' submodule clone fetches only the dist branch

## What changed

A teammate who gets a team project that holds specone as a git submodule now downloads only the slim `dist` branch. The "Team: git submodule" section of `docs/install.md` shows two lines for a fresh clone: `git clone --depth 1 -b dist https://github.com/visieai/specone.git tools/specone`, then `git submodule update --init --depth 1` (with the `file://` and `-c protocol.file.allow=always` forms for specone in a local folder). A teammate whose `tools/specone` is already filled runs only the update line, also after a pull. `git clone --recursive` still works but downloads one commit of every specone branch (about 7.2 MiB instead of about 0.7 MB). DIST-SIZE-AC05 got an `Amended by SUBMODULE-SLIM-AC01` History line (AC text unchanged).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SUBMODULE-SLIM-AC01 | Teammates fetch only dist on their first clone | `plugin/cli/tests/test_submodule_slim.py` |
| SUBMODULE-SLIM-AC02 | Teammates stay on dist after a pull | `plugin/cli/tests/test_submodule_slim.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=SUBMODULE-SLIM` | 2 | 2026-12-25T09:06:29Z |
| green | `make -C ../.. test-spec SPEC=SUBMODULE-SLIM` | 0 | 2026-12-25T09:56:20Z |

## Review

Review: 2 findings; by severity: blocker 0, major 0, minor 2, nit 0; by lens: spec-compliance 2; open 0, fixed 2, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-submodule-slim.md](changes/2026-12-25-submodule-slim.md)

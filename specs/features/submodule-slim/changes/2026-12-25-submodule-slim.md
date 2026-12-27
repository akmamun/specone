# Change note: Teammates' submodule clone fetches only the dist branch (SUBMODULE-SLIM)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/submodule-slim/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 2 findings; by severity: blocker 0, major 0, minor 2, nit 0; by lens: spec-compliance 2; open 0, fixed 2, waived 0.

## What changed

A teammate who gets a team project that holds specone as a git submodule now downloads only the slim `dist` branch. The "Team: git submodule" section of `docs/install.md` shows two lines for a fresh clone: `git clone --depth 1 -b dist https://github.com/visieai/specone.git tools/specone`, then `git submodule update --init --depth 1` (with the `file://` and `-c protocol.file.allow=always` forms for specone in a local folder). A teammate whose `tools/specone` is already filled runs only the update line, also after a pull. `git clone --recursive` still works but downloads one commit of every specone branch (about 7.2 MiB instead of about 0.7 MB). DIST-SIZE-AC05 got an `Amended by SUBMODULE-SLIM-AC01` History line (AC text unchanged).

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SUBMODULE-SLIM-AC01 | new | plugin/cli/tests/test_submodule_slim.py |
| SUBMODULE-SLIM-AC02 | new | plugin/cli/tests/test_submodule_slim.py |

## Decisions made during the work

- Changing DIST-SIZE's approved AC05 only by a History line: `Amended by SUBMODULE-SLIM-AC01`; the teammate part of its outcome row and third scenario now point to this spec.
- No waivers and no forced moves.

## Follow-ups

-

# Change note: Teammates' submodule clone fetches only the dist branch (SUBMODULE-SLIM)

- Type: fix
- Date: 2026-12-26
- Spec: `specs/features/submodule-slim/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 3 findings; by severity: blocker 0, major 0, minor 2, nit 1; by lens: spec-compliance 3; open 0, fixed 3, waived 0.

## What changed

- SUBMODULE-SLIM-AC01 (its teammate lines, now also in the launcher): when specone is a git submodule in `tools/specone` and that folder is empty, the launcher's hint gives the slim teammate lines, `git clone --depth 1 -b dist https://github.com/visieai/specone.git tools/specone` then `git submodule update --init --depth 1`, plus the local-folder pair with `protocol.file.allow=always`. Before, it gave `git submodule update --init --recursive`, which fetches every specone branch. AC text unchanged; the spec's Constraints and `code` name the launcher.
- End review: the spec's `code` list no longer names another spec's plan (F3), and DIST-SIZE's History says its teammate outcome row and third scenario point to SUBMODULE-SLIM. No behavior change.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SUBMODULE-SLIM-AC01 | unchanged | plugin/cli/tests/test_submodule_slim.py |
| SUBMODULE-SLIM-AC02 | unchanged | plugin/cli/tests/test_submodule_slim.py |

## Decisions made during the work

- Reopened as a fix from the v0.33 gap audit; ACs unchanged, the owner (akmamun) re-approved the spec on 2026-12-26.
- No waivers.
- No forced moves.

## Follow-ups

-

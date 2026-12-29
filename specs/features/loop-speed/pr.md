feat(LOOP-SPEED): Faster agent loop without dropping checks

## What changed

`specone knowledge record` refuses while the spec's app pattern files are over `patterns_token_budget`, and the done step merges or shortens them right after writing. The repo pattern test allows per-spec pattern files. Implement runs the app's `lint` and `typecheck` before the green run. The review asks once when a fix would add a behavior no AC names. A no-behavior fix records a spec-scoped green run instead of the full suite. `[[apps]].timeout_s` sets the testrun limit (this repo: 1800). Verify's one full check stays the gate.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| LOOP-SPEED-AC01 | The knowledge record is refused while the patterns are over budget | plugin/cli/tests/test_loop_speed.py |
| LOOP-SPEED-AC02 | The done step checks the pattern budget after writing | plugin/cli/tests/test_loop_speed.py |
| LOOP-SPEED-AC03 | The repo pattern test matches KNOWLEDGE-FRESH-AC03 | plugin/cli/tests/test_loop_speed.py, plugin/cli/tests/test_knowledge_fresh_repo.py |
| LOOP-SPEED-AC04 | Lint and typecheck run before the green run | plugin/cli/tests/test_loop_speed.py |
| LOOP-SPEED-AC05 | A review fix that adds behavior asks once | plugin/cli/tests/test_loop_speed.py |
| LOOP-SPEED-AC06 | A no-behavior fix runs only the spec's own tests | plugin/cli/tests/test_loop_speed.py, plugin/cli/tests/test_green_once.py, plugin/cli/tests/test_skill_verify.py |
| LOOP-SPEED-AC07 | The app sets the test run timeout | plugin/cli/tests/test_loop_speed.py |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=LOOP-SPEED` (in `plugin/cli`) | 2 | 2026-12-27T17:42:45Z |
| red | `make -C ../.. test-spec SPEC=LOOP-SPEED` (in `plugin/cli`) | 2 | 2026-12-27T17:43:16Z |
| green | `make -C ../.. test-spec SPEC=LOOP-SPEED` (in `plugin/cli`) | 0 | 2026-12-27T18:31:01Z |
| green | `make -C ../.. test-spec SPEC=LOOP-SPEED` (in `plugin/cli`) | 0 | 2026-12-27T18:35:26Z |
| verify | `make -C ../.. check` (in `plugin/cli`) | timed out | 2026-12-27T18:36:46Z |
| verify | `make -C ../.. check` (in `plugin/cli`) | 0 | 2026-12-28T00:02:47Z |

## Review

Review: 3 findings; by severity: blocker 0, major 2, minor 0, nit 1; by lens: spec-compliance 3; open 0, fixed 3, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-28-loop-speed.md](changes/2026-12-28-loop-speed.md)

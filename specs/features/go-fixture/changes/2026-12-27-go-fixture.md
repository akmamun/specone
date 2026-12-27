# Change note: Go end to end: a Go fixture in the matrix and one live Go scenario (GO-FIXTURE)

- Type: fix
- Date: 2026-12-27
- Spec: `specs/features/go-fixture/spec.md`
- Commit range: 3eca73295cf46909e9ec878e321dbef74493eb08..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

- The GO-FIXTURE-AC03 test now puts its sample spec GREET in `implementing` before its red run. E2E-FIXES refuses a red run outside `implementing`, so the old test got no `run` back and failed under `make mass`.
- Test-only fix: no AC was added or changed, and no product file changed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GO-FIXTURE-AC01 Two Go fixtures in the fixture matrix | unchanged | `evals/mass/tests/test_go_fixture.py` |
| GO-FIXTURE-AC02 init and validate work on the Go fixture | unchanged | `evals/mass/tests/test_go_fixture.py` |
| GO-FIXTURE-AC03 A spec-scoped Go test run names the right packages | test fixed | `evals/mass/tests/test_go_fixture.py` |
| GO-FIXTURE-AC04 audit reads the Go fixtures offline | unchanged | `evals/mass/tests/test_go_fixture.py` |
| GO-FIXTURE-AC05 One live Go scenario in the release eval | unchanged | `evals/build/13-go-quick-lane.toml`, `plugin/cli/tests/test_release_eval.py`, `plugin/cli/tests/test_skill_build.py` |
| GO-FIXTURE-AC06 The docs name Go as covered | unchanged | `plugin/cli/tests/test_go_fixture_docs.py` |

## Decisions made during the work

- Owner (2026-12-27): reopened as a fix in the full lane with no AC change.
- The test writes the copy's state file the way `write_state` in `plugin/cli/tests/flow_support.py` does, without importing that module (it needs the CLI test package on the path).
- Moved to `reviewing` with `--no-behavior-change` (test fix, no product change). No waived findings and no forced moves.

## Follow-ups

- None.

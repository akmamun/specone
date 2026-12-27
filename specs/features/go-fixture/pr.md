fix(GO-FIXTURE): put the AC03 sample spec in implementing before its red run

## What changed

- The GO-FIXTURE-AC03 test now puts its sample spec GREET in `implementing` before its red run. E2E-FIXES refuses a red run outside `implementing`, so the old test got no `run` back and failed under `make mass`.
- Test-only fix: no AC was added or changed, and no product file changed.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GO-FIXTURE-AC01 | Two Go fixtures in the fixture matrix | evals/mass/tests/test_go_fixture.py |
| GO-FIXTURE-AC02 | init and validate work on the Go fixture | evals/mass/tests/test_go_fixture.py |
| GO-FIXTURE-AC03 | A spec-scoped Go test run names the right packages | evals/mass/tests/test_go_fixture.py |
| GO-FIXTURE-AC04 | audit reads the Go fixtures offline | evals/mass/tests/test_go_fixture.py |
| GO-FIXTURE-AC05 | One live Go scenario in the release eval | evals/build/13-go-quick-lane.toml, plugin/cli/tests/test_release_eval.py, plugin/cli/tests/test_skill_build.py |
| GO-FIXTURE-AC06 | The docs name Go as covered | plugin/cli/tests/test_go_fixture_docs.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=GO-FIXTURE && cd ../.. && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -q evals.mass.tests.test_go_fixture` | 1 | 2026-12-27T05:00:38Z |
| green | `make -C ../.. test-spec SPEC=GO-FIXTURE && cd ../.. && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -q evals.mass.tests.test_go_fixture` | 0 | 2026-12-27T05:03:32Z |

Verify: `make -C ../.. check` passed (exit 0); the spec test passed (exit 0).

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-go-fixture.md](changes/2026-12-27-go-fixture.md)

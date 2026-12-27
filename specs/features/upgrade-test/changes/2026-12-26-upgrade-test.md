# Change note: CI proves an upgrade from the previous release keeps skills, specs and state (UPGRADE-TEST)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/upgrade-test/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

- Spec sync 2026-12-26: a new Constraint says every other workflow job
  that runs the CLI suite, such as `release.yml`'s `check` job, also
  fetches the previous release tag with `scripts/fetch_release_tag.py`
  before the tests, and that a test checks every workflow job, beyond
  AC04's `ci.yml` jobs. One History line records it. No AC text and no
  code changed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| UPGRADE-TEST-AC01 | unchanged | plugin/cli/tests/test_upgrade_release.py |
| UPGRADE-TEST-AC02 | unchanged | plugin/cli/tests/test_upgrade_release.py |
| UPGRADE-TEST-AC03 | unchanged | - |
| UPGRADE-TEST-AC04 | unchanged | plugin/cli/tests/test_upgrade_release.py |

## Decisions made during the work

- Owner choice at the 2026-12-26 spec sync: change the spec (one
  Constraint and one History line) to describe the code
  (`release.yml` fetches the tag; `test_fetch_release_tag.py` checks every
  workflow); no AC line changed.
- No waivers.
- No forced moves.

## Follow-ups

- The first verify `check` run timed out at the 900 s testrun limit while
  waiting for a test slot under machine load; the next run
  (`--timeout 3600`) is the recorded verify run.

# Change note: CI fetches only the previous release tag for the upgrade tests (CI-FETCH-TAGS)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/ci-fetch-tags/spec.md`
- Commit range: 3eca7329..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

- Spec sync 2026-12-26: the spec's Constraints now describe four details
  the ACs leave open, as built: the 5 s wait between retries, the
  `user:token@` mask in git's stderr, the other version-file errors (exit 1)
  and the `fetch_release_tag:` stderr prefix. The Constraint on the
  `changes` job now says CI-SPEED removed it. No AC text and no code
  changed.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-FETCH-TAGS-AC01 | unchanged | plugin/cli/tests/test_fetch_release_tag.py |
| CI-FETCH-TAGS-AC02 | unchanged | plugin/cli/tests/test_fetch_release_tag.py |
| CI-FETCH-TAGS-AC03 | unchanged | plugin/cli/tests/test_fetch_release_tag.py |
| CI-FETCH-TAGS-AC04 | unchanged | plugin/cli/tests/test_upgrade_release.py |

## Decisions made during the work

- Owner choice at the 2026-12-26 spec sync: change the spec (Constraints and
  one History line) to describe the code; no AC line changed.
- No waivers.
- No forced moves.

## Follow-ups

- The first verify `check` run timed out at the 900 s testrun limit while
  waiting for a test slot under machine load; the next run
  (`--timeout 3600`) passed at the same commit.

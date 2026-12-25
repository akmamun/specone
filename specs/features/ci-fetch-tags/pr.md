feat(CI-FETCH-TAGS): CI fetches only the previous release tag for the upgrade tests

## What changed

CI-WINDOWS-PR (owner-approved, v0.33) amended CI-FETCH-TAGS-AC01. CI-FETCH-TAGS-AC01 amended: CI-QUEUE-LINUX and CI-WINDOWS-PR (owner-approved v0.33 CI specs): a pull request runs both Windows shards; the macOS entry reports from Linux on pull requests and in the merge queue and runs for real on a push to main and the manual run; ci.yml also runs on a push to main. Combined wording, one amend per spec.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-FETCH-TAGS-AC01 | The two jobs clone one commit and fetch one tag | `plugin/cli/tests/test_fetch_release_tag.py` |
| CI-FETCH-TAGS-AC02 | The script fetches the previous release tag | `plugin/cli/tests/test_fetch_release_tag.py` |
| CI-FETCH-TAGS-AC03 | The script fails closed | `plugin/cli/tests/test_fetch_release_tag.py` |
| CI-FETCH-TAGS-AC04 | The upgrade tests choose the tag without history | `plugin/cli/tests/test_upgrade_release.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CI-FETCH-TAGS` | 2 | 2026-12-23T07:05:32Z |
| green | `make -C ../.. check` | 0 | 2026-12-25T00:32:57Z |

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 1, fixed 0, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-ci-fetch-tags.md](changes/2026-12-25-ci-fetch-tags.md)

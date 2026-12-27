feat(CI-FETCH-TAGS): Constraints describe the fetch script as built

## What changed

- Spec sync 2026-12-26: the Constraints describe four details the ACs leave
  open, as built (5 s retry wait, credential mask in git's stderr, other
  version-file errors, `fetch_release_tag:` stderr prefix); the `changes`
  job is gone (CI-SPEED). No AC text and no code changed.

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
| green | `make -C ../.. test-spec SPEC=CI-FETCH-TAGS` | 0 | 2026-12-26T08:30:12Z |

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 0, nit 1; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-ci-fetch-tags.md](changes/2026-12-26-ci-fetch-tags.md)

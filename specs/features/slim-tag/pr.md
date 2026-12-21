feat(SLIM-TAG): slim pinned install tag

## What changed

- AC01: `scripts/slim_tag.sh`, called by the release workflow, tags the `dist` commit `dist-vX.Y.Z` (annotated, tagger `github-actions[bot]`, message names the source tag and commit) and pushes `dist` and the tag in one `git push --atomic`, never forced. A re-run keeps an existing tag only when it is annotated, made by the bot, names this commit and sits on published `dist`; any other existing tag fails and nothing is pushed. The auth header reaches git only through `GIT_CONFIG_*` env.
- AC02: plugin installs in README.md, docs/install.md, docs/contract.md and docs/troubleshooting.md pin `#dist-v0.30.0`; contract.md says the tag holds what `dist` holds (no tests, docs or dev files). uv, pipx and the review Action keep `@v0.30.0`.
- AC03: `make release` already moves `dist-v<old>` pins; a test proves it.
- AC04: CONTRIBUTING.md names the slim tag, the docs pin and the `dist-v*` tag rule.
- The INSTALL-ANY-TOOL-AC04 and RELEASE-GUARD-AC02 tests read the `dist` push in the script (History lines on both).

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SLIM-TAG-AC01 | The release workflow tags the dist commit | plugin/cli/tests/test_dist.py, plugin/cli/tests/test_slim_tag.py |
| SLIM-TAG-AC02 | The docs pin the slim tag | plugin/cli/tests/test_slim_tag.py |
| SLIM-TAG-AC03 | make release moves the pins | plugin/cli/tests/test_slim_tag.py |
| SLIM-TAG-AC04 | The release rules name the slim tag | plugin/cli/tests/test_slim_tag.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T11:02:45Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T11:06:11Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T11:10:15Z |
| green | `make -C ../.. test` | 2 | 2026-12-21T11:14:44Z |
| green | `make -C ../.. test` | 2 | 2026-12-21T11:19:03Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T11:24:03Z |
| red | `make -C ../.. test` | 2 | 2026-12-21T11:30:48Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T11:35:09Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T11:40:47Z |

## Review

7 findings (spec-compliance 5, security 2): 6 fixed, 1 nit open (F6). Waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-21-slim-tag.md](changes/2026-12-21-slim-tag.md)

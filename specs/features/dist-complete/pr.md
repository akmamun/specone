feat(DIST-COMPLETE): Both install units carry the license, and dist READMEs keep their links

## What changed

- `plugin/LICENSE` and `plugin/cli/LICENSE` (byte-identical to the root MIT `LICENSE`) ship in the plugin install and the uv/pipx package; `plugin/cli/pyproject.toml` sets `license-files = ["LICENSE"]`, so the wheel carries it.
- `make dist` turns README links to non-shipped repo files into `https://github.com/visieai/specone/blob/main/<path>[#anchor]` links (root `README.md` and `plugin/cli/README.md`) instead of stripping them to bare labels.
- `plugin/cli/README.md` links `docs/contract.md` by its GitHub URL in the repository (the package README is built from the source tag).
- Measured: `dist` 167 files / 2,100 KB → 169 files / 2,106 KB (budget 185 / 2,250). Root README on dist: 46 of 49 links stripped → 0.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DIST-COMPLETE-AC01 | Both install units carry the MIT license | plugin/cli/tests/test_dist_complete.py |
| DIST-COMPLETE-AC02 | Links to files that do not ship become GitHub links | plugin/cli/tests/test_dist_complete.py, plugin/cli/tests/test_dist.py, plugin/cli/tests/test_dist_size.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | make -C ../.. test-spec SPEC=DIST-COMPLETE | 2 | 2026-12-25T07:56:44Z |
| green | make -C ../.. test-spec SPEC=DIST-COMPLETE | 0 | 2026-12-25T07:58:04Z |
| green (review fix F1) | make -C ../.. test-spec SPEC=DIST-COMPLETE | 0 | 2026-12-25T08:01:39Z |
| green (skip-proven, clean checkout) | make -C ../.. test | 0 | 2026-12-25T08:02:31Z |

The review fix (F1, test only) left implementing with `--no-behavior-change`.

## Review

Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-dist-complete.md](changes/2026-12-25-dist-complete.md)

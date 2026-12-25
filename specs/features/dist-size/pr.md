feat(DIST-SIZE): A small install that stays small: a size budget, fewer shipped bytes, a shallow submodule

## What changed

- `make release-check` runs a new part, `dist-size` (`scripts/dist.py size`), between `releases-stale` and `changelog`. It prints the dist files and KB, the budget (185 files, 2,250 KB) and the change since the local `dist-v<prev>` tag, and fails over the budget. A missing tag prints the `git fetch` line; nothing uses the network.
- `plugin/README.md` no longer ships on `dist`; the root README still does, rewritten as before.
- The team submodule in docs/install.md is a shallow clone of `dist` that `git submodule add` adopts, with `shallow = true` in `.gitmodules`.
- Measured: `dist` goes from 168 files / 2,069 KB (`dist-v0.32.0`) to 167 files / 2,066 KB. The submodule download is one commit of `dist` (684 KB of `.git`) for the person who adds it, and one commit per branch tip (7.3 MB packed) for a teammate's recursive clone, against 15.9 MB for a full clone.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DIST-SIZE-AC01 | Release check enforces a size budget and prints the change | plugin/cli/tests/test_dist_size.py, plugin/cli/tests/test_release_check.py |
| DIST-SIZE-AC03 | The plugin's developer README is not on dist | plugin/cli/tests/test_dist_size.py, plugin/cli/tests/test_dist.py |
| DIST-SIZE-AC05 | The team submodule is shallow | plugin/cli/tests/test_dist_size_submodule.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | make -C ../.. test-spec SPEC=DIST-SIZE | 2 | 2026-12-24T21:36:03Z |
| red | make -C ../.. test-spec SPEC=DIST-SIZE | 2 | 2026-12-25T01:10:00Z |
| green | make -C ../.. test-spec SPEC=DIST-SIZE | 0 | 2026-12-25T02:05:28Z |
| red | make -C ../.. test-spec SPEC=DIST-SIZE | 0 (not matched: the new AC01 clause was already built) | 2026-12-25T05:04:34Z |
| green | make -C ../.. test-spec SPEC=DIST-SIZE | 0 | 2026-12-25 |

The last round left implementing with `--no-behavior-change`: the AC01 clause added after the spec sync describes behavior the code already had.

## Review

Review: no findings.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-dist-size.md](changes/2026-12-25-dist-size.md)

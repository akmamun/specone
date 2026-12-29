feat(DIST-SIZE): A small install that stays small: a size budget, fewer shipped bytes, a shallow submodule

## What changed

- DIST-SIZE-AC06: the `dist` branch ships the Python files without comments and docstrings. The text at the top of a file and a `#!` line stay, and every statement keeps its line number, so error messages point to the same line as in the repository.
- Before the build uses a file, it compares the program and its line numbers with the source. When they differ, or the file cannot be read as UTF-8 Python, the build stops, names the file and makes no `dist` commit.
- New `make dist-test`: it runs the CLI tests on the shipped files in a temporary copy of the repository. It is also the part `dist-test` of `make release-check`, after `dist-size`.
- Size: `scripts/dist.py size` gives 160 files and 1,905 KB of a budget of 185 files and 2,400 KB, 303 KB less than `dist-v0.33.0`. Leaving out comments and docstrings saves about 500 KB.
- The list of earlier skill releases is stored in a shorter form. This changes no AC.

Known limits:

- `make dist-test` on the whole repository is not recorded in this spec's `state.json`; its result is unknown here.
- Not tested: a real install of the smaller `dist` with `claude`, `uv` or `pipx`. Not tested: Windows. No run on Windows is recorded for this change.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DIST-SIZE-AC01 | Release check enforces a size budget and prints the change | `plugin/cli/tests/test_dist_size.py`, `plugin/cli/tests/test_release_check.py` |
| DIST-SIZE-AC03 | The plugin's developer README is not on dist | `plugin/cli/tests/test_dist_size.py` |
| DIST-SIZE-AC05 | The team submodule is shallow | `plugin/cli/tests/test_dist_size_submodule.py`, `plugin/cli/tests/test_submodule_slim.py` |
| DIST-SIZE-AC06 | Shipped Python has no developer text | `plugin/cli/tests/test_dist_python.py`, `plugin/cli/tests/test_release_check.py`, `scripts/dist_test.py` |

## Red and green

The last red and green runs of this round; earlier ones are in `state.json`.

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=DIST-SIZE` | 2 | 2026-12-29T11:45:57Z (70.2 s) |
| green | `make -C ../.. test-spec SPEC=DIST-SIZE` | 0 | 2026-12-29T12:03:48Z (119.4 s) |
| verify | see `state.json` | see `state.json` | see `state.json` |

## Review

Review: no findings.

## Waivers

Waivers: none

## Change note

[changes/2026-12-29-dist-size.md](changes/2026-12-29-dist-size.md)

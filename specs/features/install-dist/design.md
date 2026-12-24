# Design: One install source for the plugin, every install command correct (INSTALL-DIST)

## Host plan

None.

## Approach

Change the docs and the plugin notice text to `visieai/specone#dist`. Keep `#dist-v<__version__>` only in install.md `### Pin a version`, so `make release` still moves that one pin (SLIM-TAG-AC03 unchanged, no release.py change). Add `## Upgrade` and `## Remove` sections, two troubleshooting entries and the team block. New script `scripts/install_check.py`, built like `scripts/tool_live.py`. It sends every command through one `run(argv, env, cwd)` so the tests can swap in a fake. Each path gets its own `tempfile` HOME, and the CLI install uses a temporary `venv`.
Rejected: reading Claude Code's settings to choose the notice text (AC03 forbids it); fake `claude` binaries on PATH like test_tool_live (more setup than swapping out one function); a CI job for install-check (it needs `claude` and the network).
Risk: the docs-site build reads install.md headings. Add only new headings, rename none.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/update.py | plugin `how` text in `notice_text` | INSTALL-DIST-AC03, INSTALL-DIST-AC04 |
| README.md | `#dist` install line; upgrade bullet links install.md#upgrade | INSTALL-DIST-AC01 |
| docs/install.md | `#dist` lines; `## Upgrade`, `## Remove`, `### Pin a version`, team block; keep 2.1.275/2.1.292 | INSTALL-DIST-AC01, INSTALL-DIST-AC02, INSTALL-DIST-AC04, INSTALL-DIST-AC05 |
| docs/contract.md | "A tag" bullet: plugin uses `#dist` | INSTALL-DIST-AC01 |
| docs/troubleshooting.md | update-command entry; source-mismatch and stale-project entries | INSTALL-DIST-AC01, INSTALL-DIST-AC02 |
| CONTRIBUTING.md | docs use `#dist`, pin note shows `dist-vX.Y.Z`; release steps list `make install-check` | INSTALL-DIST-AC01, INSTALL-DIST-AC06 |
| scripts/install_check.py | New: fresh-install check | INSTALL-DIST-AC06 |
| Makefile | New `install-check` target | INSTALL-DIST-AC06 |
| plugin/cli/tests/test_install_dist.py | New: tests | INSTALL-DIST-AC01..AC06 |
| plugin/cli/tests/test_slim_tag.py, test_update_notice.py | AC02/AC04 tests to amended text | INSTALL-DIST-AC01, INSTALL-DIST-AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (unittest, subprocess, tempfile, venv, importlib.util) | >=3.11 | stack.md |
| Claude Code `claude plugin` / `/plugin` subcommands | 2.1.352 | spec.md AC04 (owner's `claude plugin help`); no versioned docs found |
| Existing script-test helper | n/a | code in plugin/cli/tests/test_test_fast.py:58 |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for AC01-AC05 in test_install_dist.py: plugin lines in the 5 docs use `#dist` outside the pin note; pin note text; Upgrade/Remove/troubleshooting/team text; AC04 subcommand, source, `--marketplace` and `--scope` rules over the docs and the `notice_text` output; the exact AC03 notice text. Move SLIM-TAG-AC02/AC04 (test_slim_tag.py:170,236) and UPDATE-NOTICE-AC04 (test_update_notice.py:198) to the new text. Doc tests check meaning, not layout (covers: INSTALL-DIST-AC01, INSTALL-DIST-AC02, INSTALL-DIST-AC03, INSTALL-DIST-AC04, INSTALL-DIST-AC05)
- [x] 1.2 Write failing tests for AC06: load the script, swap in a fake `run`; check the rows pass / FAIL+last line / skipped (no claude, no network); exit 1 on FAIL; every HOME is a temp dir, never the real one; Makefile target; CONTRIBUTING lists it beside tool-live (covers: INSTALL-DIST-AC06)
- [x] 2.1 Change the plugin `how` text in update.py; other texts unchanged (covers: INSTALL-DIST-AC03, INSTALL-DIST-AC04; reuse: notice_text (plugin/cli/src/specone/update.py:192))
- [ ] 2.2 Edit README, install.md, contract.md, troubleshooting.md, CONTRIBUTING release-tag text (covers: INSTALL-DIST-AC01, INSTALL-DIST-AC02, INSTALL-DIST-AC04, INSTALL-DIST-AC05; reuse: PLUGIN_LINE matcher (plugin/cli/tests/test_slim_tag.py:166))
- [ ] 2.3 Add scripts/install_check.py, `install-check` Makefile target, CONTRIBUTING release step (covers: INSTALL-DIST-AC06; reuse: result_cell row format (scripts/tool_live.py:523), owner target layout (Makefile:137), load (plugin/cli/tests/test_test_fast.py:58))

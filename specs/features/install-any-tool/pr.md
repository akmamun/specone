feat(INSTALL-ANY-TOOL): Use specone from any AI tool: pull into the repo, place skills

## What changed

Baseline build, no behavior change. The shipped code already does what AC01 to AC06 say: a team pulls specone into its repo (for example as a git submodule) and runs the root launcher `specone init --tools <list>`; init places the specone skills in the folder each AI tool reads, is safe to run again, never overwrites a file it did not write, ships a slim `dist` branch and a portable launcher, and the portable skills name their own `specone-<name>` commands. The spec's tests now prove this, and the spec moves from draft to active.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| INSTALL-ANY-TOOL-AC01 | Pull into the repo | plugin/cli/tests/git_support.py, plugin/cli/tests/test_ci_dedup.py, plugin/cli/tests/test_dist.py, plugin/cli/tests/test_init.py, plugin/cli/tests/test_packaging.py, plugin/cli/tests/test_tools.py |
| INSTALL-ANY-TOOL-AC02 | Skills placed for each tool | plugin/cli/tests/test_dist.py, plugin/cli/tests/test_skill_contract.py, plugin/cli/tests/test_tool_check.py, plugin/cli/tests/test_tools.py |
| INSTALL-ANY-TOOL-AC03 | Safe to run again | plugin/cli/tests/test_tools.py |
| INSTALL-ANY-TOOL-AC04 | Slim dist branch | plugin/cli/tests/test_dist.py |
| INSTALL-ANY-TOOL-AC05 | Portable launcher | plugin/cli/tests/test_dist.py, plugin/cli/tests/test_init.py |
| INSTALL-ANY-TOOL-AC06 | Portable skills name their own commands | plugin/cli/tests/flow_support.py, plugin/cli/tests/test_next_hint.py, plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_security_clarity.py, plugin/cli/tests/test_skill_help.py, plugin/cli/tests/test_tools.py |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=INSTALL-ANY-TOOL` | 0 (behavior already exists) | 74.4 s |
| green | `make -C ../.. test` | none (timed out) | 900.1 s |
| green | `make -C ../.. test-spec SPEC=INSTALL-ANY-TOOL` | 0 | 79.6 s |
| verify | `make -C ../.. check` | 0 | 1323.1 s |

## Review

Review: 2 findings; by severity: blocker 0, major 0, minor 0, nit 2; by lens: spec-compliance 2; open 0, fixed 2, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-install-any-tool.md](changes/2026-12-26-install-any-tool.md)

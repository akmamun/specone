# Change note: Use specone from any AI tool: pull into the repo, place skills (INSTALL-ANY-TOOL)

- Type: feature
- Date: 2026-12-26
- Spec: `specs/features/install-any-tool/spec.md`
- Commit range: 3eca73295cf4..HEAD (full lane)
- Review: 2 findings; by severity: blocker 0, major 0, minor 0, nit 2; by lens: spec-compliance 2; open 0, fixed 2, waived 0.

## What changed

Baseline build, no behavior change. The shipped code already does what AC01 to AC06 say: a team pulls specone into its repo (for example as a git submodule) and runs the root launcher `specone init --tools <list>`; init places the specone skills in the folder each AI tool reads, is safe to run again, never overwrites a file it did not write, ships a slim `dist` branch and a portable launcher, and the portable skills name their own `specone-<name>` commands. The spec's tests now prove this, and the spec moves from draft to active.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| INSTALL-ANY-TOOL-AC01: Pull into the repo | baseline | plugin/cli/tests/git_support.py, plugin/cli/tests/test_ci_dedup.py, plugin/cli/tests/test_dist.py, plugin/cli/tests/test_init.py, plugin/cli/tests/test_packaging.py, plugin/cli/tests/test_tools.py |
| INSTALL-ANY-TOOL-AC02: Skills placed for each tool | baseline | plugin/cli/tests/test_dist.py, plugin/cli/tests/test_skill_contract.py, plugin/cli/tests/test_tool_check.py, plugin/cli/tests/test_tools.py |
| INSTALL-ANY-TOOL-AC03: Safe to run again | baseline | plugin/cli/tests/test_tools.py |
| INSTALL-ANY-TOOL-AC04: Slim dist branch | baseline | plugin/cli/tests/test_dist.py |
| INSTALL-ANY-TOOL-AC05: Portable launcher | baseline | plugin/cli/tests/test_dist.py, plugin/cli/tests/test_init.py |
| INSTALL-ANY-TOOL-AC06: Portable skills name their own commands | baseline | plugin/cli/tests/flow_support.py, plugin/cli/tests/test_next_hint.py, plugin/cli/tests/test_remove_unused.py, plugin/cli/tests/test_security_clarity.py, plugin/cli/tests/test_skill_help.py, plugin/cli/tests/test_tools.py |

## Decisions made during the work

- Owner decision (2026-12-25): `tests:` drops `evals/install-any-tool/` (deleted by REMOVE-UNUSED-AC05) and names `test_init.py` and `test_packaging.py`; no AC changed.
- Review fixes (Constraints only, no AC text changed): the Constraints name the other specs that own nearby behavior in this spec's files (commit 364b19b2), give the spec's real `app: cli` (commit 3aece060) and the current reason it stays one spec (commit 41f6cd59).
- No waivers, no forced moves, no new dependency.

## Follow-ups

- None.

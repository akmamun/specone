# Change note: One source for the secret-file rule in agents and skills (SECRET-RULE-ONE)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/secret-rule-one/spec.md`
- Commit range: a156a05a..HEAD
- Review: 3 findings; by severity: blocker 0, major 0, minor 2, nit 1; by lens: spec-compliance 3; open 2, fixed 1, waived 0.

## What changed

- The secret-file list that every agent and skill shows now lives in one
  file, `scripts/blocks/secret-files.md`. `make skills` writes it into the
  7 agents and 11 skills (each keeps its own words before and after the
  list and its own indent), then renders the portable skills as before.
- `dist.py skills --check`, the unit tests and `make dist` fail and name
  the file when a copy differs from the source by one character, pattern
  or line break.
- A missing, empty or non-UTF-8 source, a target with no list, a list
  start that appears twice, a list with no end or a one-line list makes
  `make skills` exit 1 with the file and the reason, and write no file.
- `CONTRIBUTING.md` and `plugin/cli/ARCHITECTURE.md` say where the list
  lives and which copies a list change edits.
- Agents and skills read the same words as before: on the starting tree
  `make skills` changes no byte.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECRET-RULE-ONE-AC01 | new | `plugin/cli/tests/test_secret_rule_one.py`, `plugin/cli/tests/test_plugin_files.py` |
| SECRET-RULE-ONE-AC02 | new | `plugin/cli/tests/test_secret_rule_one.py` |
| SECRET-RULE-ONE-AC03 | new | `plugin/cli/tests/test_secret_rule_one.py` |
| SECRET-RULE-ONE-AC04 | new | `plugin/cli/tests/test_secret_rule_one.py` |
| SECRET-RULE-ONE-AC05 | new | `plugin/cli/tests/test_secret_rule_one.py` |

## Decisions made during the work

- PLUGIN-BASE-AC06's tests are amended as the spec's Constraints say: the
  `secret-files` block is compared with the list part masked, and the
  pattern check reads the source file. SECURITY-HARDEN-AC04 tests are
  unchanged.
- `copy_specone` (test helper) also copies the source file, so the
  existing dist fixtures keep building.
- The first verify run failed on a wall-clock timing test of another spec
  (`test_guard_shell`) under machine load; the batch's CPU-time fix
  (`test: CI fixes for timing, /tmp target and Windows modes`) was
  cherry-picked as a no-behavior-change fix, and verify passed.
- No waivers and no forced moves.

## Follow-ups

- Open review findings for the owner: F2 (nit: `skills --check` adds "run
  make skills" also to unclear-list errors that `make skills` cannot fix),
  F3 (minor: the PLUGIN-BASE History amendment line says the spec block is
  checked equal to the source file; the final spec says its list part is
  no longer checked).

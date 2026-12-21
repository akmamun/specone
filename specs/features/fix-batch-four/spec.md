---
id: FIX-BATCH-FOUR
title: Build-flow fixes from the v0.30.0 release audit
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/claims.py, plugin/cli/src/specone/branch.py, plugin/cli/src/specone/state.py, plugin/cli/src/specone/metrics.py, plugin/cli/src/specone/map.py, plugin/cli/src/specone/workflow.py, plugin/cli/src/specone/approval.py, plugin/cli/src/specone/guard.py, plugin/cli/src/specone/init.py, plugin/cli/src/specone/validate.py, plugin/cli/src/specone/trace.py, plugin/cli/src/specone/knowledge.py, plugin/cli/src/specone/approve.py, plugin/cli/src/specone/findings.py, plugin/cli/src/specone/secrets.py, plugin/cli/src/specone/adopt.py, plugin/cli/src/specone/cli.py, plugin/cli/src/specone/stack/stackmd.py, plugin/skills/done/SKILL.md, plugin/skills/verify/SKILL.md, plugin/cli/src/specone/templates/skills/, plugin/hooks/hooks.json, docs/proposals/2026-12-20-force-guard-unknown-prefix.md, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/frontmatter.py, specs/features/branch-base/spec.md, specs/features/cli-metrics/spec.md, specs/features/cli-workflow/spec.md, specs/features/human-only/spec.md, specs/features/spec-claim/spec.md]
test: make -C ../.. test
tests: [plugin/cli/tests/test_fix_batch_four.py]
depends_on: [SPEC-CLAIM, CLI-METRICS, CLI-MAP, CLI-WORKFLOW, APPROVE-PR, BRANCH-BASE, HUMAN-ONLY, CLI-INIT]
last_reviewed: 2026-12-20
---

# Build-flow fixes from the v0.30.0 release audit

## Purpose

Six read-only audits of v0.29.0 found real defects in the CLI's build flow.
Each was reproduced or confirmed in the code before it was listed here:

- **Build claims:** a claim made on `main` stays behind when the build
  moves to its branch, so `specone status` reports done specs as "build
  elsewhere, stalled" (five in the specone repository itself).
- **Test runs:** a test run that finds no tests counts as a valid red run.
- **Metrics:** `metrics add` writes a number it then refuses to read, which
  breaks `state get`.
- **Branches:** `specone branch` from a detached HEAD recreates the spec's
  branch mid-build.
- **Guard:** the `--force` guard refuses unrelated commands such as
  `git -C ../specone push --force`.

The same batch removes about 30 lines of unused or copied code and two
repeated file reads, with no behavior change. FIX-DEPS-INIT holds the
dependency audit and init fixes.

## Users and scenarios

- A developer who switched to the spec's branch is never told their own
  build runs elsewhere, and a done spec shows no build activity.
- A test command that finds no tests never counts as the failing-first run.
- A developer runs `git -C ../specone push --force` without the guard
  refusing it.

## Requirements

- When a build moves to its spec's branch in the same folder, the system
  shall move the build claim with it.
- When a spec moves to `done` or `cancelled`, the system shall finish its
  build claim.
- When a test command reports that no tests ran, the system shall not count
  the run as red.
- When a hook reads a command with `--force`, the system shall refuse it
  only when `specone` is the command being run.

## Glossary

- **Build claim**: the record in `.git/specone/claims/<ID>.json` of which
  folder and branch is building a spec (SPEC-CLAIM).
- **Red run**: the recorded failing test run before code (CLI-WORKFLOW).
- **Collection error**: a run that stopped before the tests ran, for
  example at import (CLI-WORKFLOW-AC04).
- **branch_base**: the commit a spec's branch started from (BRANCH-BASE).
- **Command guard hook**: the plugin's PreToolUse hook that refuses
  human-only commands and `--force` (HUMAN-ONLY).
- **Portable copies**: the skill copies for other AI tools, in
  `plugin/cli/src/specone/templates/skills/`.

## Acceptance criteria

### FIX-BATCH-FOUR-AC01: The build claim follows the spec's branch and ends at done

- **Given** a spec moved to `implementing` on `main`, so its claim names
  `main`
- **When** `specone branch <ID>` switches the same folder to the spec's
  branch
- **Then** the claim names the spec's branch, and while that folder stays on
  it, `specone next <ID>` and `specone testrun <ID>` give no
  `build_elsewhere` warning; after the folder switches to another branch
  they warn as SPEC-CLAIM-AC02 says
- **And** a move to `done` or `cancelled` finishes the claim from any folder
  or branch, and `specone status` shows no build activity for a finished
  claim
- **And** with `--dry-run`, or when the claim names another folder,
  `specone branch` does not change the claim; with no claim it creates none

### FIX-BATCH-FOUR-AC02: metrics add refuses numbers it cannot read back

- **Given** a spec
- **When** `specone metrics add <ID>` runs with `--tokens` or `--agents`
  above 10^15
- **Then** it exits 2 with a message naming 10^15, and `metrics.json` is
  byte-identical; exactly 10^15 is accepted, and `metrics record` and
  `state get` keep working

### FIX-BATCH-FOUR-AC03: map --fill keeps a one-value list field valid

- **Given** a spec whose front matter has `code: src/app.py` (one value, no
  brackets)
- **When** `specone map --fill <ID>` adds a file to `code`
- **Then** the field becomes `code: [src/app.py, <added>]` and `specone
  validate <ID>` reports no `frontmatter_syntax` error
- **And** the same holds for `tests`; a quoted value keeps its quotes inside
  the brackets; a trailing `# comment` stays after the closing bracket; a
  block list (`code:` then `- item` lines) still gets a new `- item` line

### FIX-BATCH-FOUR-AC04: Test runs are classified by what really ran

- **Given** a red run with a failing exit code whose output has `NO TESTS
  RAN` (unittest), `No tests found` (jest) or `No test files found` (vitest)
- **When** `specone testrun <ID> --phase red` records it
- **Then** the run is a collection error and does not count as red
- **And** the shell phrases of CLI-WORKFLOW-AC04 (such as `command not
  found`) mark a run as "could not run" only when the exit code is not 0
  and the output has none of these summary lines: pytest `=== ... in
  <n>s ===`, unittest `Ran <n> tests in`, jest or vitest `Tests:` or `Test
  Files`, go `ok` or `FAIL` followed by a tab and a package; exit 126, 127
  and 9009 always are

### FIX-BATCH-FOUR-AC05: approve --pr works in a project below the git root

- **Given** a project folder `sub/` inside a git repository
- **When** the owner runs `specone approve <ID> --pr <n>` for a pull request
  that changes `sub/specs/features/<id>/spec.md`
- **Then** the approval is recorded as APPROVE-PR-AC01 says, with no
  `pr_not_for_spec` refusal
- **And** a pull request that changes only `specs/features/<id>/spec.md` at
  the git root, or `other/specs/features/<id>/spec.md`, is refused with
  `pr_not_for_spec`

### FIX-BATCH-FOUR-AC06: branch never resets a spec's branch mid-build

- **Given** a spec whose history has no move to `done` after it last entered
  `planned` or `implementing`, and whose branch exists and is not merged
  into `main` or `master`
- **When** `specone branch <ID>` runs, also from a detached HEAD or another
  branch at or after the spec branch's tip
- **Then** it switches to the spec's branch without recreating it, and
  `branch_base` is unchanged; `--dry-run` reports `switch`
- **And** when the branch is already merged into `main` or `master` (a fix
  or a reopened spec after done), it is recreated from the current commit
  and `branch_base` is recorded, as CLI-WORKFLOW-AC09 says

### FIX-BATCH-FOUR-AC07: The --force guard checks only the specone command

- **Given** the command guard hook
- **When** it reads a command with `--force`
- **Then** it refuses only when a word whose last path part is `specone` is
  the command word of its simple command, after variable assignments and
  the wrappers `env`, `command`, `exec`, `sudo`, `nohup`, `time`,
  `timeout`, `nice`, `xargs`, `uv run`, `uvx`, `pipx run` and `poetry run`,
  or follows `python -m` (or `python3 -m`)
- **And** `git -C ../specone push --force` and `rm -rf build/specone
  --force` are allowed; `specone state set A done --force`, `env X=1
  specone state set A done --force`, `uv run specone state set A done
  --force` and `.specone/bin/specone state set A done --force` are refused;
  a command that cannot be split into words is checked on its raw text
- **And** the wider match for `approve`, `findings waive` and `findings
  accept` is unchanged

### FIX-BATCH-FOUR-AC08: Skill texts match the CLI

- **Given** the done and verify skills and their portable copies, and the
  `[models]` comment `specone init` writes
- **When** a test reads them
- **Then** the done skill runs `specone branch <ID> --dry-run --json` before
  the move to `done`, and its commit step compares `git branch
  --show-current` with that branch; the verify skill names `spec.acs` from
  `specone context <ID> --json`; and the `[models]` comment says that
  `light` is used by the knowledge step (done and init) and that `default`
  is not read by any step yet (agents use the main model)

## Constraints and non-goals

- Amends, with the owner's approval of this spec (D0034): SPEC-CLAIM-AC01
  and AC04 (AC01), CLI-METRICS-AC01 (AC02 and the masking below),
  CLI-WORKFLOW-AC04 (AC04), CLI-WORKFLOW-AC09 and BRANCH-BASE-AC01 (AC06),
  and HUMAN-ONLY-AC01 for `--force` (AC07). Each amended spec gets a
  History line.
- `metrics add` stores `--question` and `--spec-finding` text with secret
  values masked as state notes are (for example `token ghp_<36 chars>` is
  stored as `token ***`).
- A zero-test run with exit 0 is already not red; no change there.
- No other behavior change. The same batch also does these, and the outputs
  of `specone validate --json` and `specone knowledge check --json` on this
  repository are byte-identical before and after:
  - removes unused or copied code: the approve patterns copied from
    validate, one shared helper for the three bare-line copies, one
    `_TEST_TASK_RE`, `git_files` through `git()`, one `today()`, the
    test-only `build_parser`, a repeated root check, and exception tuples
    with a member their base already covers;
  - caches line counts per file in `knowledge` source checks;
  - lists the repository once per `validate` run.
  - writes the hook matcher in `plugin/hooks/hooks.json` with `|`
    (`Read|Grep|...`); the guard command stays in shell form (see the
    History line of review F2); `claude plugin validate --strict` still
    passes.
- The dependency audit, init and validate fixes are in FIX-DEPS-INIT; the
  review Action's fixes in REVIEW-HARDEN; skill command wording and the
  cancelled next step in HUMAN-COMMANDS; the docs in DOCS-GAPS.
- No new dependency.

## Spec review

- 2026-12-20: Written from the v0.30.0 release audit (CLI core, CLI
  modules, review Action and skills, unneeded code).
- 2026-12-20: Spec review: 20 findings applied (amended ACs named, an exact
  `--force` rule with wrappers, a history-based branch rule, claims finished
  at done from anywhere, runner summary lines, `map --fill` shapes, exact
  skill facts); split into this spec and FIX-DEPS-INIT for size. Owner's
  standard answers taken (D0056).

## History

- 2026-12-21: Done again (full lane, fix: CRLF summary line on Windows); change note changes/2026-12-20-fix-batch-four.md.

- 2026-12-20: Draft.
- 2026-12-20: Review F2: the guard hook stays in shell form (quoted path plus `guard`); only the `|` matcher changed. The hooks docs give no minimum Claude Code version for exec-form `args`, and a version that ignores it would run `specone` with no subcommand, which exits 0 and turns the guard off.
- 2026-12-20: Done (full lane); change note changes/2026-12-20-fix-batch-four.md.
- 2026-12-21: FIX-BATCH-FOUR-AC07 widened by GUARD-GAPS-AC01: `specone <command> ... --force` is also refused after any prefix (owner approval of GUARD-GAPS, D0057).
- 2026-12-21: FIX-BATCH-FOUR-AC08 amended by FIX-BATCH-FIVE-AC03 (owner approval of FIX-BATCH-FIVE, D0034): the `[models]` comment says `light` is used by the spec review and the knowledge step (done and init).

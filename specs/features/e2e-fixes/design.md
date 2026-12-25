# Design: Fixes from the end-to-end sweep of the v0.32.0 CLI (E2E-FIXES)

## Host plan

None.

## Approach

Fix each finding in the module that already owns it; no new module, command or dependency.
- AC01: in `_bash_secret_words` (guard.py:313), for a heredoc whose simple command's first word is cat/tee/git/gh/specone and whose pipe targets are only those, drop the body's words and add back only names written as a path (after `/`, a quote or a backtick, the `secret_named` rule, evals/agent/runner.py:803). Other bodies and the command line stay as they are; `quoted_substitutions` (guard.py:1133) still runs.
- AC02/03: `_commit_command` (init.py:1711) names `CLAUDE_SETTINGS_PATH` when it was written; `_next_lines` (init.py:1742) and `data["commit"]` (init.py:2146) print or set the step only inside git when `git status --porcelain -- <paths>` is not empty. `_report` (init.py:1809) shows kept files and skills as counts, prints the driver line only for set or kept, and prints prompt and completion text only when that tool's skills were linked or copied. The JSON stays the same.
- AC04/06: `skill_ref` (project.py:157) checks every `tools.TOOLS` folder; `_run_next` (context.py:1796) adds the terminal line and `merge_driver_missing`. `prove_step` (context.py:862) and the host block (context.py:1141) give prove plus the status skill when there is no host folder.
- AC05: the `not_allowed` text (state.py:1463) is built from `next_for_spec` plus `human_step` (lazy import of context, as context.py:1178 does with stack). `next_step` (audit.py:2674) takes the upgrade target from `packages()` (audit.py:2449).
- AC07: `run_testrun` (workflow.py:2494) refuses red or green outside implementing before it runs; `run_new` (workflow.py:1613) refuses an unknown `--app`.
- AC08: `main` (cli.py:369) rewrites `help [cmd]` to `[cmd] --help` before parsing; the stack text, the template and the status table change.
Each test task also updates the existing tests that assert the old text it changes (test files only).
Rejected: a full bash parser for heredocs (too big; AC01 needs only the first word and the pipe targets); importing init.py from context.py for the driver check (it loads a command module, which breaks the fast-start test); a new `help` command (Constraints forbid it).
Risk: concurrent NEXT-SUGGEST edits to context.py and cli-json.md (keep hunks out of `owner_command`).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/guard.py | prose heredoc rule | AC01 |
| plugin/cli/src/specone/init.py | commit step, short re-run report | AC02, AC03 |
| plugin/cli/src/specone/tools.py | kept-skill count from report_lines (tools.py:1484) | AC03 |
| plugin/cli/src/specone/project.py | skill_ref for all tool folders | AC04 |
| plugin/cli/src/specone/context.py | terminal line, merge_driver_missing, prove without host | AC04, AC06 |
| plugin/cli/src/specone/state.py | refusal names the next step | AC05 |
| plugin/cli/src/specone/audit.py | next_step uses upgrade_to | AC05 |
| plugin/cli/src/specone/adopt.py | next line with launcher (adopt.py:1736) | AC06 |
| plugin/cli/src/specone/workflow.py | testrun and new refusals; template without D-refs, local date (workflow.py:79, :1669) | AC07, AC08 |
| plugin/cli/src/specone/cli.py | help alias | AC08 |
| plugin/cli/src/specone/status.py | drop SPEC STATUS (status.py:147) | AC08 |
| plugin/cli/src/specone/stack/stackmd.py | framework constraint or unpinned; 1 dependency (stackmd.py:52, :96) | AC08 |
| plugin/cli/src/specone/stack/cmd.py | same in detect text (cmd.py:127, :129) | AC08 |
| docs/schemas/next-1.schema.json | add merge_driver_missing to the enum (line 47) | AC04 |
| docs/cli-json.md | --help with --json, merge_driver_missing, status text row (narrow) | AC04, AC08 |
| docs/examples/quickstart-run.txt | re-record | AC03, AC04, AC08 |
| docs/quickstart.md | matching blocks | AC03, AC04, AC08 |
| .specone/knowledge/apps/cli/stack.md | `0 dependencies` line regenerated | AC08 |
| specs/features/cli-prompt-suggestions/spec.md | Amended by line | AC03 |
| specs/features/cli-shell-completion/spec.md | Amended by line | AC03 |
| specs/features/flow-trim/spec.md | Amended by line | AC02 |
| specs/features/simple-next/spec.md | Amended by line | AC04 |
| specs/features/cli-state/spec.md | Amended by line | AC05 |
| specs/features/security-next/spec.md | Amended by line | AC05 |
| specs/features/cli-context/spec.md | Amended by line | AC06 |
| specs/features/command-consistency/spec.md | Amended by line | AC06 |
| specs/features/cli-workflow/spec.md | Amended by lines (AC01, AC04, AC06) | AC07, AC08 |
| plugin/cli/tests/test_e2e_fixes.py | New: tests per clause | AC01, AC02, AC03, AC04, AC05, AC06, AC07, AC08 |
| plugin/cli/tests/fixtures/fast_status/status.json | golden without the column | AC08 |
| plugin/cli/tests/fixtures/fast_status/sequence.json | golden without the column | AC08 |
| plugin/cli/tests/fixtures/fast_status/odd_folder_status.json | golden without the column | AC08 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (argparse, sys.stdout.isatty, datetime.date.today, shlex) | python >=3.11 | stack.md |
| git CLI (`status --porcelain`, `config --local --get`) | system git | code in plugin/cli/src/specone/init.py:910 |

## New dependencies

None.

## Tasks

### 1 Guard
- [x] 1.1 Write failing tests for E2E-FIXES-AC01 (allowed prose; the refused cases listed in the AC) (covers: E2E-FIXES-AC01)
- [x] 1.2 Prose-heredoc filter in `_bash_secret_words` (covers: E2E-FIXES-AC01; reuse: `_heredocs` (plugin/cli/src/specone/guard.py:941), `quoted_substitutions` (plugin/cli/src/specone/guard.py:1133))

### 2 Init
- [x] 2.1 Write failing tests for E2E-FIXES-AC02 and E2E-FIXES-AC03; update old init-text tests (covers: E2E-FIXES-AC02, E2E-FIXES-AC03)
- [x] 2.2 settings.json in git add; porcelain gate for text and JSON `commit` (covers: E2E-FIXES-AC02; reuse: `_commit_command` (plugin/cli/src/specone/init.py:1711))
- [ ] 2.3 Kept counts, driver line, guidance only on placing run (covers: E2E-FIXES-AC03; reuse: `_report` (plugin/cli/src/specone/init.py:1809), `report_lines` (plugin/cli/src/specone/tools.py:1484))

### 3 next
- [x] 3.1 Write failing tests for E2E-FIXES-AC04 and E2E-FIXES-AC06; update old next/prove/adopt-text tests (covers: E2E-FIXES-AC04, E2E-FIXES-AC06)
- [x] 3.2 skill_ref checks every tools.TOOLS folder (covers: E2E-FIXES-AC04; reuse: `skill_ref` (plugin/cli/src/specone/project.py:157), `TOOLS` (plugin/cli/src/specone/tools.py:83))
- [x] 3.3 Terminal line and merge_driver_missing in `_run_next`; schema enum; cli-json row (covers: E2E-FIXES-AC04; reuse: `warning_lines` (plugin/cli/src/specone/state.py:324), `cli_launcher` (plugin/cli/src/specone/state.py:219); new pattern: small local git-config read in context.py, because importing init would break fast start)
- [x] 3.4 Prove without host folder; adopt next line via launcher (covers: E2E-FIXES-AC06; reuse: `prove_step` (plugin/cli/src/specone/context.py:862), `cli_launcher` (plugin/cli/src/specone/state.py:219))

### 4 Refusals and audit
- [x] 4.1 Write failing tests for E2E-FIXES-AC05; update old refusal/audit-text tests (covers: E2E-FIXES-AC05)
- [x] 4.2 not_allowed names the next step (covers: E2E-FIXES-AC05; reuse: `next_for_spec` (plugin/cli/src/specone/context.py:893), `human_step` (plugin/cli/src/specone/context.py:1863))
- [x] 4.3 audit next uses the package's upgrade_to (covers: E2E-FIXES-AC05; reuse: `packages` (plugin/cli/src/specone/audit.py:2449), `fix_text` (plugin/cli/src/specone/audit.py:2657))

### 5 Input checks
- [x] 5.1 Write failing tests for E2E-FIXES-AC07; update old testrun/new tests (covers: E2E-FIXES-AC07)
- [x] 5.2 testrun red/green state check; new --app check (covers: E2E-FIXES-AC07; reuse: `_check_app` wording (plugin/cli/src/specone/adopt.py:1465))

### 6 Text
- [x] 6.1 Write failing tests for E2E-FIXES-AC08; update old help/stack/template/status-text tests and the fast_status goldens (covers: E2E-FIXES-AC08)
- [x] 6.2 help alias in main; cli-json.md --help note (covers: E2E-FIXES-AC08; reuse: `main` (plugin/cli/src/specone/cli.py:369))
- [x] 6.3 Framework constraint or unpinned; singular dependency (covers: E2E-FIXES-AC08; reuse: `cell` (plugin/cli/src/specone/stack/stackmd.py:28))
- [x] 6.4 Template without D-refs; local date (covers: E2E-FIXES-AC08; reuse: date as plugin/cli/src/specone/amend.py:142)
- [x] 6.5 Drop SPEC STATUS; cli-json status row (covers: E2E-FIXES-AC08; reuse: `spec_status` (plugin/cli/src/specone/status.py:56))

### 7 Docs and amendments
- [ ] 7.1 Re-record docs/examples/quickstart-run.txt and docs/quickstart.md blocks; refresh stack.md (covers: E2E-FIXES-AC03, E2E-FIXES-AC04, E2E-FIXES-AC08; new pattern: re-run the commands, no helper)
- [x] 7.2 Amended by History lines on the 11 ACs (covers: E2E-FIXES-AC02, E2E-FIXES-AC03, E2E-FIXES-AC04, E2E-FIXES-AC05, E2E-FIXES-AC06, E2E-FIXES-AC07, E2E-FIXES-AC08; reuse: the History line form (docs/spec-format.md:89))

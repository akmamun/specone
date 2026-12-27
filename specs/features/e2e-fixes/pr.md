feat(E2E-FIXES): Fixes from the end-to-end sweep of the v0.32.0 CLI

## What changed

Fixes from the end-to-end sweep of the v0.32.0 CLI:

- The guard lets a heredoc through when its body is only prose read by
  `cat`, `tee`, `git commit`, `gh pr` and the like, such as a commit
  message that says "Never commit credentials". A secret name written as
  a path, a body fed to a shell or another program, and any call outside
  the limits AC01 lists stay refused. A flag before the `git` or `gh`
  subcommand that could hide the real subcommand also keeps the body
  checked.
- `specone init` names `.claude/settings.json` in its `git add` step,
  prints no `commit:` step outside git or with nothing to commit, and
  reports kept files and skills as one count line.
- `specone next` names the skill form a Cline-style folder can run, adds an
  `in a terminal:` line in a terminal, and warns `merge_driver_missing`
  in a clone without the state merge driver.
- A refused `specone state set` names the step `specone next` gives; with
  copied Claude Code skills it prints the plain `cli_command`, never the
  `! ` prompt form. `specone audit` names the version that fixes every
  advisory of a package.
- Adopted specs get the prove step without a host folder; `testrun` red
  and green refuse a spec outside `implementing`; `new --app` refuses an
  unknown app; `specone help` works; the status table drops `SPEC STATUS`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| E2E-FIXES-AC01 | Prose in a heredoc is not a secret file | plugin/cli/tests/test_e2e_fixes_guard.py |
| E2E-FIXES-AC02 | The commit step names what init wrote, and only when there is something to commit | plugin/cli/tests/test_e2e_fixes_init.py, plugin/cli/tests/test_flow_ship.py, plugin/cli/tests/test_init.py, plugin/cli/tests/test_init_nudge.py, plugin/cli/tests/test_scheduled_audit.py |
| E2E-FIXES-AC03 | A re-run of init is short | plugin/cli/tests/test_e2e_fixes_init.py, plugin/cli/tests/test_init.py, plugin/cli/tests/test_init_nudge.py, plugin/cli/tests/test_tools.py |
| E2E-FIXES-AC04 | specone next names a step every user can run | plugin/cli/tests/test_e2e_fixes_next.py, plugin/cli/tests/test_json_contract.py, plugin/cli/tests/test_testrun_timeout.py |
| E2E-FIXES-AC05 | Refusals and audit point to the right step | plugin/cli/tests/test_e2e_fixes_refusal.py, plugin/cli/tests/test_security_next.py |
| E2E-FIXES-AC06 | Adopted specs get the prove step and the launcher | plugin/cli/tests/test_context.py, plugin/cli/tests/test_e2e_fixes_next.py |
| E2E-FIXES-AC07 | testrun and new refuse input that cannot be right | plugin/cli/tests/test_adopt.py, plugin/cli/tests/test_claims.py, plugin/cli/tests/test_cli_hardening.py, plugin/cli/tests/test_e2e_fixes_input.py, plugin/cli/tests/test_green_once.py, plugin/cli/tests/test_hardening.py, plugin/cli/tests/test_json_contract.py, plugin/cli/tests/test_run_hash.py, plugin/cli/tests/test_workflow.py |
| E2E-FIXES-AC08 | Help, docs and reports say what they mean | plugin/cli/tests/test_e2e_fixes_text.py, plugin/cli/tests/test_workflow.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=E2E-FIXES` | 2 | 2026-12-25T06:41:02Z (37 s) |
| green | `make -C ../.. test-spec SPEC=E2E-FIXES` | 0 | 2026-12-25T08:34:17Z (53 s) |
| red (fix F19-F21) | `make -C ../.. test-spec SPEC=E2E-FIXES` | 2 | 2026-12-25T13:52:26Z (70 s) |
| green (fix F19-F21) | `make -C ../.. test-spec SPEC=E2E-FIXES` | 0 | 2026-12-25T13:54:40Z (56 s) |
| red (fix F22) | `make -C ../.. test-spec SPEC=E2E-FIXES` | 2 | 2026-12-25T13:56:58Z (90 s) |
| green (fix F22) | `make -C ../.. test-spec SPEC=E2E-FIXES` | 0 | 2026-12-25T13:58:34Z (55 s) |
| verify | `make -C ../.. check` | 0 | 2026-12-25T14:02:47Z (778 s) |

## Review

Review: 22 findings; by severity: blocker 1, major 8, minor 9, nit 4; by lens: security 6, spec-compliance 5, task 11; open 0, fixed 22, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-25-e2e-fixes.md](changes/2026-12-25-e2e-fixes.md)

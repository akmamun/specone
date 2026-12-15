feat(STACK-DRIFT): specone notices a new app or language the stack file does not cover

## What changed

- `specone validate` warns `stack_new_app` (an app folder no `[[apps]]` entry covers) and `stack_changed` (detected runtime or package manager differs from a confirmed stack.md); exit code unchanged, nothing written.
- `specone next` gives an `init` step for new app folders with `cli_command` `specone stack detect --write`.
- `specone stack detect --write` appends `[[apps]]` blocks for new folders (safe names), writes them unconfirmed, keeps an existing confirmed date when only dependencies changed, and refuses a bad result or a `.specone` outside the project.
- `ignore_apps` declines folders (`ignore_apps_invalid` for a bad value); this repo ignores its root.
- The init skill runs the new-apps step, then confirms each new app. Repo names and values in output are escaped.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| STACK-DRIFT-AC01 | A new app folder is warned about | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC02 | A changed runtime or package manager is warned about | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC03 | Nothing changes by itself | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC04 | next suggests adding the new apps | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC05 | detect --write adds the new apps | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC06 | confirmed apps stay confirmed | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC07 | The owner declines a folder | `plugin/cli/tests/test_stack_drift.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-15T06:56:22Z |
| green | `make -C ../.. test` | 0 | 2026-12-15T08:20:09Z |

## Review

Findings: major 6, minor 18, nit 3 (task 18, spec-compliance 6, security 3). Fixed 18, open 9 (minor and nit only; most fixed in code, task-lens records not re-run). Accepted 0, waived 0.

## Waivers

Waivers: none

## Change note

[specs/features/stack-drift/changes/2026-12-15-stack-drift.md](changes/2026-12-15-stack-drift.md)

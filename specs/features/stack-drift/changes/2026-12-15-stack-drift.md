# Change note: specone notices a new app or language the stack file does not cover (STACK-DRIFT)

- Type: feature
- Date: 2026-12-15
- Spec: `specs/features/stack-drift/spec.md`
- Commit range: b967816..HEAD

## What changed

- `specone validate` (no spec IDs) warns `stack_new_app` for each app folder that no `[[apps]]` entry covers, and `stack_changed` when an app's detected runtime or package manager differs from its confirmed stack.md. Neither changes the exit code; neither writes a file.
- `specone next` gives an `init` step for new app folders (after the unconfirmed-stack step) with `cli_command` `specone stack detect --write`.
- `specone stack detect --write` (no `--app`) appends an `[[apps]]` block for each new folder (safe names only; unsafe folder names are slugged), writes new apps unconfirmed, and keeps an existing app's confirmed date when only dependencies changed. It refuses (exit 1, nothing written) a bad config result or a `.specone` folder outside the project.
- `ignore_apps = [...]` in `.specone/config.toml` declines folders; an invalid value is ignored with `ignore_apps_invalid`. This repo ignores its root (dev tooling only).
- The init skill runs the new-apps step, then confirms each new app. Output that shows repo names and values escapes control characters.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| STACK-DRIFT-AC01 | changed | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC02 | changed | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC03 | changed | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC04 | changed | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC05 | changed | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC06 | changed | `plugin/cli/tests/test_stack_drift.py` |
| STACK-DRIFT-AC07 | changed | `plugin/cli/tests/test_stack_drift.py` |

## Decisions made during the work

- Owner (akmamun), 2026-12-14: amended after the consistency review (fix command, confirmed apps stay confirmed, `ignore_apps`), re-approved.
- Owner, 2026-12-15: `stack/apps.py`, `validate.py` and `knowledge.py` added to the plan for the shared-helper refactor; `init.py` added as an auto-replan (shared `APP_NAME_RE`).
- Owner, 2026-12-15: this repo sets `ignore_apps = ["."]`.
- Owner, 2026-12-15: build speed rules (loop only on blockers and real majors; targeted tests between fixes).
- Review fixes: shared helpers (`names_in`, `package_inits`, `ReadCache.project_files`, the config parse check), safe app names in written config and suggested commands (CWE-78), escaped output (CWE-150), config containment (CWE-59), no list cut in messages.
- Owner, 2026-12-15, review sync "change the spec": AC05 safe-name rule and containment refusal; AC07 no-ID `ignore_apps_invalid`; re-approved.
- Open, non-blocking: F5 (a dependency named like a runtime), F17/F18 (cleaned up but recorded under task lens), F6, F7, F13-F16 (fixed in code; task-lens records not re-run).
- No waivers and no forced moves. CLI-STACK has a History line for the CLI-STACK-AC04 amendment.

## Follow-ups

- docs/cli-json.md `specone.stack/1` row: name the safe-name rule and the containment refusal (v0.25.0 docs pass).

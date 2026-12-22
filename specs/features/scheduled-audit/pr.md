feat(SCHEDULED-AUDIT): A weekly dependency check in GitHub Actions

## What changed

- `specone init --audit-schedule` writes `.github/workflows/specone-audit.yml`, a weekly and on-demand `specone audit` run; an existing file is never changed (`audit_workflow_exists`, `audit_workflow_outdated`).
- The workflow is safe by default (minimal permissions, SHA-pinned actions, no persisted token, pinned specone release) and keeps one `specone-audit` issue with the advisories, closed with the counts when a real check finds none.
- `specone audit --issue` prints the issue text as escaped Markdown (`issue` in `--json`).
- The init skill asks once in GitHub projects; no is saved as `[audit] schedule = false`. The automatic first-run setup asks nothing about CI. Docs say how to turn it on.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| SCHEDULED-AUDIT-AC01 | init adds the workflow only when asked | `plugin/cli/tests/test_scheduled_audit.py` |
| SCHEDULED-AUDIT-AC02 | The workflow is safe by default | `plugin/cli/tests/test_scheduled_audit.py`, `plugin/cli/tests/test_flow_ship.py` |
| SCHEDULED-AUDIT-AC03 | `specone audit --issue` writes the issue text | `plugin/cli/tests/test_scheduled_audit.py` |
| SCHEDULED-AUDIT-AC04 | Setup offers it once | `plugin/cli/tests/test_scheduled_audit.py`, `plugin/cli/tests/test_flow_ship.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` (in `plugin/cli`) | 2 | 2026-12-22T08:20:44Z |
| green | `make -C ../.. test` (in `plugin/cli`) | 0 | 2026-12-22T08:30:26Z |

## Review

Review: no findings (open 0, fixed 0, waived 0).

## Waivers

Waivers: none.

## Change note

[changes/2026-12-22-scheduled-audit.md](changes/2026-12-22-scheduled-audit.md)

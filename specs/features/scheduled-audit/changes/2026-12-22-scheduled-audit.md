# Change note: A weekly dependency check in GitHub Actions (SCHEDULED-AUDIT)

- Type: feature
- Date: 2026-12-22
- Spec: `specs/features/scheduled-audit/spec.md`
- Lane: full
- Commit range: ed168da3..HEAD

## What changed

- `specone init --audit-schedule` writes `.github/workflows/specone-audit.yml`
  (making `.github/workflows/` when missing) and lists it in its planned
  files; `--dry-run` writes nothing. An existing file is never changed: one
  not written by specone gets the warning `audit_workflow_exists`, one
  written by an older specone gets `audit_workflow_outdated` (delete it and
  run the command again). Plain `specone init` never touches the file.
- The workflow runs `specone audit` every Monday and on demand. It is safe
  by default: read-only contents and issue write only, actions pinned to
  full commit SHAs, no persisted token, no expressions inside scripts, and
  specone installed from the release tag that wrote it.
- It keeps one open issue (label `specone-audit`, opened by
  `github-actions[bot]`) that lists the advisories, and closes it with the
  counts when a real check finds none. A failed audit, or one that checked
  nothing, changes no issue.
- `specone audit --issue` prints that issue text as Markdown (counts line,
  one escaped table row per advisory, cut above 60,000 characters); with
  `--json` the payload has `issue`. The exit code is unchanged.
- The init skill asks once in a GitHub project "Add a weekly dependency
  check in GitHub Actions?"; no is saved as `[audit] schedule = false`
  (`specone init --no-audit-schedule`). The automatic first-run setup asks
  nothing about CI and names the init skill instead. docs/install.md and
  README say how to turn it on and that GitHub pauses scheduled workflows
  in a public repository after 60 days without activity.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SCHEDULED-AUDIT-AC01: init adds the workflow only when asked | new | `plugin/cli/tests/test_scheduled_audit.py` |
| SCHEDULED-AUDIT-AC02: The workflow is safe by default | new | `plugin/cli/tests/test_scheduled_audit.py`, `plugin/cli/tests/test_flow_ship.py` |
| SCHEDULED-AUDIT-AC03: `specone audit --issue` writes the issue text | new | `plugin/cli/tests/test_scheduled_audit.py` |
| SCHEDULED-AUDIT-AC04: Setup offers it once | new | `plugin/cli/tests/test_scheduled_audit.py`, `plugin/cli/tests/test_flow_ship.py` |

## Decisions made during the work

- Scope (owner, 2026-12-22): a dependency check only, offered by init as
  an optional CI workflow; scheduled AI code scans are left to the
  separate security product.
- AC02 amended in the final check (owner approval): the issue is closed
  only when at least one package was checked, and the close comment holds
  the counts line.
- AC04 amended in the final check (owner approval): the automatic
  first-run setup asks no CI question and ends with one line naming the
  init skill, so a first feature has fewer questions.
- AC01 amended in the verify spec sync (owner approval, v0.31): the AC
  now names behavior the code already had.
- No review findings were waived and no state move was forced.

## Follow-ups

- None.

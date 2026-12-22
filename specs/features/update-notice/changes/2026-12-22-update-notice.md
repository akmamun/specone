# Change note: specone tells the user when a newer release is out (UPDATE-NOTICE)

- Type: feature
- Date: 2026-12-22
- Spec: `specs/features/update-notice/spec.md`
- Commit range: ed168da3..HEAD

## What changed

`specone next` now says when a newer specone release is out: one line with
the new version and the update command for how this specone was installed
(Claude Code plugin, project copy through `.specone/bin/specone`, or a uv or
pipx tool). The `--json` output has a new `update` field (an object or null).
help, status and the end of a spec run show the line right before `Next:`.
The next step itself does not change.

It asks GitHub at most once a day, waits at most 2 seconds, sends no project,
user or path data, and keeps the answer in the user cache folder. When the
network is slow or down, or the cache cannot be read or written, nothing is
shown and nothing else changes. `SPECONE_NO_UPDATE_CHECK=1`, `CI` or
`[updates] check = false` turns it off; then no request is made. Only
`specone next` checks; hooks, `specone context` and the owner steps never do.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| UPDATE-NOTICE-AC01: Check GitHub at most once a day | new | plugin/cli/tests/test_update_notice.py |
| UPDATE-NOTICE-AC02: The user or CI can turn it off | new | plugin/cli/tests/test_update_notice.py, plugin/cli/tests/__init__.py |
| UPDATE-NOTICE-AC03: One notice line; the next step is unchanged | new | plugin/cli/tests/test_update_notice.py, plugin/cli/tests/test_update_notice_skills.py |
| UPDATE-NOTICE-AC04: The update command fits the install | new | plugin/cli/tests/test_update_notice.py |

## Decisions made during the work

- The owner (akmamun) amended and re-approved UPDATE-NOTICE-AC04 in the
  final check: the plugin install is found the way `specone init` finds it,
  a `#dist` plugin install updates with `claude plugin update`, and the
  project-copy text takes the submodule path from `.gitmodules` and runs
  init through the launcher.
- Final review fixes F1-F4 (no home folder, a venv install, a quiet cache
  failure, a response size limit) and a later fix so owner steps make no
  update request were made before the spec returned to verifying; no
  finding was waived and no state move was forced.

## Follow-ups

- None.

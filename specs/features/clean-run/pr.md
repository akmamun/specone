fix(CLEAN-RUN): Verify runs in a clean checkout of HEAD

## What changed

- New CLEAN-RUN-AC04: each clean run holds an OS lock on its lock file in the git folder while its checkout exists; the next clean run removes `specone-run-*` checkouts whose lock is free (killed runs), and checkouts from an older specone once missing or 24 hours old.
- A run that cannot create or lock its own lock file falls back to the work tree with "clean checkout not used: cannot lock the clean checkout: <reason>", with no retry.
- A run that cannot remove its own checkout keeps its lock until its process ends; the next clean run then removes the checkout.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CLEAN-RUN-AC01 | A verify run uses a clean checkout of HEAD | plugin/cli/tests/test_clean_run.py |
| CLEAN-RUN-AC02 | The work tree is the fallback | plugin/cli/tests/test_clean_run.py |
| CLEAN-RUN-AC03 | The setting is checked and off by default | plugin/cli/tests/test_clean_run.py |
| CLEAN-RUN-AC04 | The next clean run removes a killed run's checkout | plugin/cli/tests/test_clean_run.py |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test-spec SPEC=CLEAN-RUN` (in `plugin/cli`) | 2 | 2026-12-26T00:39:44Z |
| green | `make -C ../.. test-spec SPEC=CLEAN-RUN` (in `plugin/cli`) | 0 | 2026-12-26T09:09:08Z |

## Review

Review: 7 findings; by severity: blocker 0, major 1, minor 5, nit 1; by lens: security 1, spec-compliance 6; open 0, fixed 7, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-26-clean-run.md](changes/2026-12-26-clean-run.md)

feat(GUARD-HINT): fail closed on PowerShell `=#`, chained `!` hints and an earlier `PATHSPECS`; tell the owner to message the agent

## What changed

- PowerShell: `=#` never starts a comment. Any `#` that is not right after
  a word break (also the `#` of `<#` and `#>`) makes every later runner
  read as code, so a human-only command hidden after `+#` is refused.
- The `! <command>` hint (Codex, Copilot) is offered only for one simple
  command. A line with `;`, `&&`, `||`, `|`, `&`, a line break, a backtick,
  `$(`, `<(` or `>(` gets only the terminal form.
- A rollback from a revision is refused with the proof-file reason when
  `PATHSPECS` (any case, raw or decoded: split, built, backtick or
  `u{hex}` names) appears before it or in it. For a nested rollback, it
  counts anywhere in the call.
- A successful `specone approve` or `specone findings waive` now ends with
  `Next: tell your agent "continue <IDs>"`.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-HINT-AC01 | `=#` in PowerShell never starts a comment | plugin/cli/tests/test_guard_hint.py, plugin/cli/tests/test_minor_cleanup.py |
| GUARD-HINT-AC02 | The `!` form is offered only for one simple command | plugin/cli/tests/test_guard_hint.py |
| GUARD-HINT-AC03 | `PATHSPECS` in the call refuses a rollback | plugin/cli/tests/test_guard_hint.py |
| GUARD-HINT-AC04 | A successful approve or waive tells the owner to message the agent | plugin/cli/tests/test_guard_hint.py |
| GUARD-HINT-AC05 | A runner after an unclear PowerShell `#` is read as code | plugin/cli/tests/test_guard_hint.py |

## Red and green

- Red: `make -C ../.. test-spec SPEC=GUARD-HINT`, exit 2, 4.6 s (2026-12-29T03:12:56Z)
- Green: `make -C ../.. test-spec SPEC=GUARD-HINT`, exit 0, 4.4 s (2026-12-29T03:14:39Z)

## Review

Review: 23 findings; by severity: blocker 1, major 9, minor 11, nit 2; by lens: security 11, spec-compliance 12; open 0, fixed 23, waived 0.

## Waivers

Waivers: none.

## Change note

[changes/2026-12-29-guard-hint.md](changes/2026-12-29-guard-hint.md)

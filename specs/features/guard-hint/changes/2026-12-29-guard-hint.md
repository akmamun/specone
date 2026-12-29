# Change note: Fail closed on PowerShell `=#`, chained `!` hints and an earlier `PATHSPECS`; tell the owner to message the agent (GUARD-HINT)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/guard-hint/spec.md`
- Commit range: a156a05a..HEAD
- Review: 23 findings; by severity: blocker 1, major 9, minor 11, nit 2; by lens: security 11, spec-compliance 12; open 0, fixed 23, waived 0.

## What changed

- PowerShell: `=#` never starts a comment, also after a `$name`. Any
  `#` that is not right after a word break (also the `#` of `<#` and
  `#>`) makes the guard read every later runner (`iex`, `&`,
  `powershell -Command` ...) as code. So a human-only command hidden
  after `+#`, `-#` or `*#` is refused.
- The Codex and Copilot `! <command>` hint is offered only for one simple
  command. A line with `;`, `&&`, `||`, `|`, `&`, a line break, a
  backtick, `$(`, `<(` or `>(` gets only the terminal form.
- A rollback from a revision (`git checkout <rev> -- <path>`,
  `git restore -s <rev>`) is refused with the proof-file reason when the
  text `PATHSPECS` appears, in any case, before it or in it. This covers
  split, built, backtick-escaped and `u{hex}` names. For a rollback in a
  nested string, the text counts anywhere in the call.
- A successful `specone approve` or `specone findings waive` (text output)
  now ends with `Next: tell your agent "continue <IDs>"`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-HINT-AC01 | new | plugin/cli/tests/test_guard_hint.py, plugin/cli/tests/test_minor_cleanup.py |
| GUARD-HINT-AC02 | new | plugin/cli/tests/test_guard_hint.py |
| GUARD-HINT-AC03 | new | plugin/cli/tests/test_guard_hint.py |
| GUARD-HINT-AC04 | new | plugin/cli/tests/test_guard_hint.py |
| GUARD-HINT-AC05 | new | plugin/cli/tests/test_guard_hint.py |

## Decisions made during the work

- The owner added AC03 (from GUARD-GAPS-THREE review F7), AC04 and AC05
  (review F6), and amended AC03 and AC05 in rounds 4 to 7. In round 7 the
  owner dropped the `<#`/`#>` exceptions: the guard tracks no block
  comments, and it accepts refusing quoted runner text after a real
  `<# ... #>` comment. AC03's decoded text drops backticks in every call
  and decodes `` `u{hex} ``.
- This spec amends frozen ACs with an "Amended by GUARD-HINT" History
  line and no AC text change: MINOR-CLEANUP-AC02 and AC09,
  GUARD-GAPS-THREE-AC02, CLI-APPROVE-AC06 and the OWNER-NEXT Constraints.
- The spec sync found that the decoded `PATHSPECS` check missed a split
  name in the rollback's own part (`env GIT_ICASE_PATH``SPECS=1 git
  checkout ...`, review F23). It was fixed within AC03, with tests first.
  The redundant icase wiring in the hook-file check was removed as a fix
  with no behavior change (`--no-behavior-change`).
- The track branch merged `track/integrate` twice: once by the owner's
  request, and once to take the v0.34.0 Codex role hashes that `make
  check` needs.
- The patterns budget (8,000 tokens) was reached, so the new knowledge is
  one short entry, and test files were dropped from some `Paths` lines.
- Waivers: none.

## Follow-ups

- `map --fill` cannot add `plugin/cli/tests/test_guard_hint.py` and
  `plugin/cli/tests/test_minor_cleanup.py` to the spec's `tests:` without
  a new approval.

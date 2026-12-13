# Change note: CLI hardening from the v0.21.0 audit (CLI-HARDENING)

- Type: fix
- Date: 2026-12-13
- Spec: `specs/features/cli-hardening/spec.md`
- Commit range: 8792482..HEAD (on batch/v021)

## What changed

- `specone audit --sarif` refuses a spec's files, the specs folder, `.git/`
  and `.specone/` (except `.specone/reports/`), so an audit report can no
  longer overwrite `review.sarif` and hide open blockers.
- Damaged `metrics.json`, `state.json` or `review.sarif` (wrong shapes,
  deep nesting, NaN or Infinity, numbers over 10^15) give exit 1 with a
  message naming the file, never `internal error`; nothing writes
  `Infinity` or `NaN`.
- User-named input files, stdin (counted in bytes), the upgrade step,
  `map --fill` and `.gitmodules` go through the bounded reader, which now
  refuses a symlink on every OS; `map --fill` keeps CRLF.
- `specone new` refuses line breaks in the title, owner and app.
- Duplicate spec IDs are refused by state-changing commands.
- `stack detect --test-command` writes the line after the app table's last
  key, keeps CRLF and refuses a result that is not valid TOML.
- Stored run `command` and `output_tail` mask the project root as
  `<project>` and the home folder as `~`.
- CI runs the macOS/Windows tests unless the change check says docs only.
- The test fixture copies only git-tracked files (no flaky copies).
- A go.mod `go` value that is not a version is dropped with a warning.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CLI-HARDENING-AC01 to AC08, AC10, AC11 | new | plugin/cli/tests/test_cli_hardening.py |
| CLI-HARDENING-AC09 | new | plugin/cli/tests/test_ci_hygiene.py |

## Decisions made during the work

- Older tests follow the new ACs (masked command; clean error for a bad
  history or runs item); CLI-METRICS, SKILL-REVIEW, CI-HYGIENE and CLI-TRACE
  get History lines (owner precedent).
- `context.py` joined the plan (`next <ID>` on a damaged record).
- No waivers and no forced moves.

## Follow-ups

- F12: the owner scrubs local paths from the committed `state.json` files;
  runs recorded by the installed v0.20.0 CLI are not masked.
- F1 (nit): `--sarif` path parts compare case-folded on every file system.
- Below the bar: a Windows drive path right after `/` is not masked.

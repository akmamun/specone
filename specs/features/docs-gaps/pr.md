feat(DOCS-GAPS): Docs agree with the CLI and cover everyday situations

## What changed

- README "No AI tool?" tip runs `specone init` before `specone new`.
- Network-use text (SECURITY.md, docs/security.md, docs/install.md,
  docs/cli-json.md, plugin/cli/ARCHITECTURE.md) names both `specone audit`
  (OSV) and `specone approve --pr` (GitHub, through `gh`).
- `specone handoff` row names `--takeover` and `--by`.
- `sarif-file` is documented as empty in `mode: analyze`; review/README.md
  explains the opt-in `review-smoke` job.
- Guide: full state list with `reviewing`, `.specone/reports/` in "The
  files", `[agents] stall_hours` default `6 (not written)` and listed as
  read by the CLI.
- docs/troubleshooting.md: new "Everyday situations" section (remove
  specone, cancel, rename or split, reopen, another machine, re-tagged
  release).
- docs/spec-format.md: specs with several apps run the first app's
  commands.
- plugin/cli/ARCHITECTURE.md names `claims.py`; a test checks every module.

No CLI behavior changed.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| DOCS-GAPS-AC01 | The docs match the CLI | plugin/cli/tests/test_docs_gaps.py |
| DOCS-GAPS-AC02 | Troubleshooting covers everyday situations | plugin/cli/tests/test_docs_gaps.py |
| DOCS-GAPS-AC03 | Specs that name two apps are explained | plugin/cli/tests/test_docs_gaps.py |
| DOCS-GAPS-AC04 | Every CLI module is named in the architecture notes | plugin/cli/tests/test_docs_gaps.py |

## Red and green

| Phase | Command | Exit | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-21T00:42:01Z |
| green | `make -C ../.. test` | 0 | 2026-12-21T01:04:48Z |
| red (review fix) | `make -C ../.. test` | 2 | 2026-12-21T01:22:44Z |
| green (review fix) | `make -C ../.. test` | 0 | 2026-12-21T09:26:07Z |
| verify | `make -C ../.. check` | 0 | 2026-12-21T09:51:39Z |

## Review

- By severity: 0 blocker, 1 major, 1 minor, 0 nit.
- By lens: spec-compliance 2, security 0.
- Open 0, fixed 2, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-21-docs-gaps.md](changes/2026-12-21-docs-gaps.md)

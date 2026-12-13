feat(FIX-BATCH): three small bugs from real use

## What changed

- `specone findings add --lens <lens>` refuses an unknown lens with a usage error (exit 2, `unknown_lens:`) naming the wrong lens and all 8 known lenses (`spec-compliance`, `security`, `task`, and the review Action's `ac-tested`, `ac-implemented`, `unrequested-change`, `spec-drift`, `correctness`). Nothing is written.
- `specone init` writes no copied Claude skills when `.claude/settings.json` enables `specone@specone`. Settings work still runs, `claude` is not added to `tools`, `--tools claude` alone touches no other recorded tool, and the report warns `plugin_provides_skills`.
- `specone validate` reports a missing `reuse:` plan citation in a `done` or `cancelled` spec as the warning `plan_source_stale`; other specs keep the error `plan_source_missing`.
- Amends CLI-FINDINGS (exit 2 for an unknown lens) and CLI-KNOWLEDGE-AC05 (History lines added). The three new codes are in `docs/cli-json.md` and the init schema.

Based on `specs/stack-drift` (specs PR #93); merge #93 first.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| FIX-BATCH-AC01 | An unknown review lens is refused | `plugin/cli/tests/test_fix_batch.py`, `plugin/cli/tests/test_findings.py`, `plugin/cli/tests/test_finding_same_as.py` |
| FIX-BATCH-AC02 | No copied skills next to the plugin | `plugin/cli/tests/test_fix_batch.py` |
| FIX-BATCH-AC03 | Old plan citations do not fail finished specs | `plugin/cli/tests/test_fix_batch.py`, `plugin/cli/tests/test_knowledge.py` |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-13T16:07:15Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T16:31:45Z |
| red (spec-sync fix, AC02) | `make -C ../.. test` | 2 | 2026-12-13T17:04:52Z |
| green | `make -C ../.. test` | 0 | 2026-12-13T17:09:39Z |

Verify: `make -C ../.. check` and `make -C ../.. test` pass (3,214 tests); `specone validate --require-tests` clean; spec sync: no mismatches.

## Review

5 findings, all fixed: major 2, minor 2, nit 1; by lens: task 3, spec-compliance 2; security: none. Open 0, fixed 5, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-13-fix-batch.md](changes/2026-12-13-fix-batch.md)

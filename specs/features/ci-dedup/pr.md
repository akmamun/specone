feat(CI-DEDUP): CI runs each check once; clone tests build their fixture once

## What changed

- `check` job: Python 3.11 runs `make check BIN=` (lint, typecheck,
  coverage, validate-specs in parallel); Python 3.15 runs only typecheck
  and coverage. The coverage floor applies on both.
- `mass` job: `needs: changes`, runs unless cancelled, and skips its steps
  only when `code` is exactly `false`, so docs-only pull requests skip the
  slow steps while the check still reports (fails closed). `evals/` counts
  as code.
- The end-to-end clone tests build their source repo with its submodule
  once per test class.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| CI-DEDUP-AC01 | The check job runs each check once | plugin/cli/tests/test_ci_dedup.py |
| CI-DEDUP-AC02 | mass skips docs-only changes | plugin/cli/tests/test_ci_dedup.py, plugin/cli/tests/test_ci_hygiene.py |
| CI-DEDUP-AC03 | The clone tests build their fixture once | plugin/cli/tests/test_ci_dedup.py, plugin/cli/tests/test_tools.py |

## Red and green

| Phase | Command | Exit | Time (UTC) |
|---|---|---|---|
| red | `make -C ../.. test` (in `plugin/cli`) | 2 | 2026-12-22T00:41:06Z |
| green | same | 0 | 2026-12-22T04:34:44Z |

## Review

Review: no findings (open 0, fixed 0, waived 0).

## Waivers

Waivers: none

## Change note

[changes/2026-12-22-ci-dedup.md](changes/2026-12-22-ci-dedup.md)

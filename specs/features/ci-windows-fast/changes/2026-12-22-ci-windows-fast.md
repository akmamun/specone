# Change note: Faster Windows CI: one queue, biggest first, more workers (CI-WINDOWS-FAST)

- Type: feature
- Date: 2026-12-22
- Spec: `specs/features/ci-windows-fast/spec.md`
- Commit range: ed168da..HEAD

## What changed

`scripts/par_tests.py` now puts the test modules of every project it is
given into one queue, biggest file first across all projects (ties by
project-relative POSIX path), so the slowest module starts first instead of
last. Each module still runs in its own project folder with that project's
`src` on `PYTHONPATH`, and a project with no test files still exits 1.
The `os-tests` job in `.github/workflows/ci.yml` passes `--jobs 8` on
`windows-latest` only; macOS and `make test` keep one worker per CPU. Every
test still runs on Windows.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CI-WINDOWS-FAST-AC01: One queue across projects, biggest first | new | plugin/cli/tests/test_ci_windows_fast.py |
| CI-WINDOWS-FAST-AC02: The Windows test job uses 8 workers | new | plugin/cli/tests/test_ci_windows_fast.py, plugin/cli/tests/test_windows.py |

## Decisions made during the work

- Owner, 2026-12-22: more workers plus biggest first; 8 workers on the
  Windows job; no test is skipped or moved off Windows.
- For the Windows `os-tests` job only, this replaces CI-FAST's "worker
  count is par_tests.py's default"; CI-FAST has a History line for it. The
  CI-FAST AC01 test (`plugin/cli/tests/test_windows.py`) now accepts the
  Windows-only `--jobs` expression before the folders.
- `run_modules` keeps its dict form for `scripts/test_spec.py`; both it and
  `run_all` go through the new `run_work`. Review finding F1 (the design did
  not name `run_work`) was fixed in `design.md`, no behavior change.
- No waivers and no forced moves.

## Follow-ups

- Write the measured Windows test-step time from this PR's CI run here,
  against the CI-FAST baseline (558 s, run 50878659020); not measured yet,
  the branch is not pushed.

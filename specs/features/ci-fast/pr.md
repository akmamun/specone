feat(CI-FAST): parallelize OS tests and skip duplicate CI

## What changed

The OS jobs use the parallel test runner. CI caches pip downloads and runs
for pull requests and merge groups. Tag publication retains its own checks.

## Acceptance criteria

| AC | Criterion | Tests |
|---|---|---|
| CI-FAST-AC01 | The OS jobs run the tests in parallel | plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_windows.py |
| CI-FAST-AC02 | pip downloads are cached | plugin/cli/tests/test_ci_fast.py |
| CI-FAST-AC03 | No CI run on a push to main | plugin/cli/tests/test_ci_fast.py, plugin/cli/tests/test_dist.py |

[PR #116 CI](https://github.com/visieai/specone/actions/runs/50343477696)
verified 113 modules and 3,456 tests on both platforms at `27df5964`.
[Windows](https://github.com/visieai/specone/actions/runs/50343477696/job/155301997672)
used four workers in 9m51s.
[macOS](https://github.com/visieai/specone/actions/runs/50343477696/job/155312085600)
used three workers in 4m36s after a runner queue timeout.

## Red and green

- red `make -C ../.. test` exited 2 at 2026-12-18T16:39:08Z.
- green `make -C ../.. test` exited 2 at 2026-12-18T16:41:59Z.
- green `make -C ../.. test` exited 0 at 2026-12-18T16:46:44Z.
- verify `make -C ../.. check` exited 0 at 2026-12-18T16:55:06Z.

## Review

No findings.

## Waivers

None.

## Change note

[CI-FAST](changes/2026-12-18-ci-fast.md)

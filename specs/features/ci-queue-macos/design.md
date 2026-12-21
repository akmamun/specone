# Design: The merge queue does not wait on macOS runners (CI-QUEUE-MACOS)

## Host plan

None.

## Approach

- `.github/workflows/ci.yml`, job `os-tests`: keep `os: [macos-latest, windows-latest]` and add `exclude: - os: ${{ github.event_name == 'merge_group' && 'macos-latest' || 'none' }}`. `strategy.matrix` may use the `github` context; on a pull request the value is `none`, which matches no entry, so both jobs stay. A comment in the job says why.
- `plugin/cli/tests/test_ci_cache.py`: its matrix parser skips an `exclude:` made of `${{ }}` expressions (pull request runs keep every entry, so the cached setups do not change); a literal exclude still fails the test. History line on CI-CACHE.

Rejected: skipping the steps of the macOS job in the merge queue (the job would still wait for a runner); `continue-on-error` (a real macOS failure could pass the queue); a ruleset change (its check limit is already 60 minutes; the 15-minute cancel happens while no runner is assigned).

## Files to change

| File | Change | ACs |
|---|---|---|
| .github/workflows/ci.yml | `os-tests` matrix `exclude` for `merge_group`, comment | CI-QUEUE-MACOS-AC01 |
| plugin/cli/tests/test_ci_cache.py | matrix parser skips an expression `exclude` | CI-QUEUE-MACOS-AC01 |
| specs/features/ci-cache/spec.md | History line | CI-QUEUE-MACOS-AC01 |

## New dependencies

None.

## Tasks

- [x] 1.1 Test: `plugin/cli/tests/test_ci_queue_macos.py` (CI-QUEUE-MACOS-AC01)
- [x] 2.1 Code: the `os-tests` exclude and the CI-CACHE parser (CI-QUEUE-MACOS-AC01)

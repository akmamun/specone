feat(RELEASE-GUARD): run release checks in parallel

## What changed

After checking the tag against main and the package version, the release
workflow runs `make check` and `make mass PY=python` independently on the
same commit. Only the publish job has write access. Both checks must pass
before it builds and pushes dist and creates the GitHub Release.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| RELEASE-GUARD-AC01 | The release script refuses a tag not on main | `plugin/cli/tests/test_dist.py` |
| RELEASE-GUARD-AC02 | Run independent checks in parallel before publishing | `plugin/cli/tests/test_dist.py` |
| RELEASE-GUARD-AC03 | The release rules say to tag main | `plugin/cli/tests/test_dist.py` |

## Red and green

- red `make -C ../.. test` exited 2 at 2026-12-17T17:15:38Z (120.509s).
- green `make -C ../.. test` exited 0 at 2026-12-18T00:41:38Z (130.264s).
- verify `make -C ../.. check` exited 0 at 2026-12-18T00:44:16Z (148.917s).

## Review

Review: no findings

## Waivers

Waivers: none

## Change note

[Parallel release checks](changes/2026-12-18-release-guard.md)
